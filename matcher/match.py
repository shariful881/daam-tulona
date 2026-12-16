"""বিভিন্ন স্টোরের একই প্রোডাক্টকে এক জায়গায় জোড়া লাগায় আর দামের ইতিহাস জমা রাখে।

ইনপুট:  data/raw/latest.json (স্ক্র্যাপারের আজকের ফল)
আউটপুট: data/products.json  (মাস্টার প্রোডাক্ট তালিকা)
         data/offers.json    (প্রতিটা প্রোডাক্টের প্রতিটা স্টোরের সর্বশেষ দাম)
         data/history.csv    (প্রতিদিনের দাম)
         data/suggestions.json (সম্ভাব্য মিল, মানুষের যাচাই দরকার)

চালানো: python -m matcher.match
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

STOP = {
    "laptop", "desktop", "ram", "memory", "module", "sodimm", "udimm", "dimm", "so", "mhz", "bus",
    "notebook", "for", "with", "the", "and", "internal", "solid", "state", "drive", "processor",
    "cpu", "bd", "price", "in", "single", "retail", "pc", "pcs", "ssd", "nvme", "m2", "m",
    "2280", "gaming", "series", "gen", "only", "tray", "box", "desktop's", "lifetime", "warranty",
    "year", "years", "new", "edition", "graphics", "with", "radeon", "inch",
}
BRAND_ALIAS = {"g.skill": "gskill", "g skill": "gskill", "western digital": "wd", "teamgroup": "team"}


def normalize(name: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", name.lower())  # বন্ধনীর ভেতরের কোড/ওয়ারেন্টি বাদ
    for a, b in BRAND_ALIAS.items():
        s = s.replace(a, b)
    s = re.sub(r"so[\s-]?dimm", " sodimm ", s)
    s = re.sub(r"ddr(\d)l\b", r"ddr\1", s)
    s = re.sub(r"(\d+)\s*(gb|tb)\b", r" \1\2 ", s)
    s = re.sub(r"\b(\d{4})\s*(mhz|bus)\b", r" \1 ", s)
    s = re.sub(r"\bc(?:l)?(\d{2})\b", r" cl\1 ", s)
    s = re.sub(r"[^a-z0-9.]+", " ", s).replace(" .", " ").replace(". ", " ")
    return s


def tokens(name: str) -> list[str]:
    return [t for t in normalize(name).split() if t and t not in STOP]


def specs(name: str, category: str) -> dict:
    n = name.lower()
    out = {}
    cap = re.search(r"(\d+)\s*(gb|tb)\b", n)
    if cap:
        out["capacity"] = f"{cap.group(1)}{cap.group(2).upper()}"
    if "ram" in category:
        ddr = re.search(r"ddr\s?(\d)(l?)", n)
        if ddr:
            out["type"] = f"DDR{ddr.group(1)}{'L' if ddr.group(2) else ''}"
        sp = re.search(r"\b(\d{4})\s*(mhz|bus)?\b", n)
        if sp and 1066 <= int(sp.group(1)) <= 9600:
            out["speed"] = f"{sp.group(1)}MHz"
        out["form"] = "SO-DIMM" if category == "laptop-ram" else "DIMM"
    if category == "ssd":
        if "nvme" in n or "pcie" in n or "gen4" in n or "gen 4" in n or "gen3" in n or "gen5" in n:
            out["interface"] = "NVMe PCIe"
        elif "sata" in n or "2.5" in n:
            out["interface"] = "SATA"
        if "m.2" in n or "m2" in n:
            out["form"] = "M.2"
        elif "2.5" in n:
            out["form"] = '2.5"'
    if category == "processor":
        out["brand_cpu"] = "AMD" if ("amd" in n or "ryzen" in n or "athlon" in n) else ("Intel" if ("intel" in n or "core" in n) else None)
        m = re.search(r"(ryzen\s?\d\s?\d{4}\w*|i[3579][\s-]?\d{4,5}\w*|ultra\s?\d\s?\d{3}\w*|athlon\s?\w+|pentium\s?\w+|celeron\s?\w+)", n)
        if m:
            mdl = m.group(1).upper().replace("RYZEN", "Ryzen").replace("ULTRA", "Ultra").replace("ATHLON", "Athlon")
            out["model"] = re.sub(r"^I([3579])", r"i\1", mdl)
    return {k: v for k, v in out.items() if v}


def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:80].rstrip("-") or "product"


# সাইটের নিয়ম: একই প্রোডাক্টের একটাই পাতা, আর লিংকের শেষে কখনো -2, -3 ধরনের সংখ্যা নয়।
def full_slug(name: str) -> str:
    """পুরো নাম (কাটা ছাড়া) — দুই প্রোডাক্টের এটা এক হলে তারা একই প্রোডাক্ট।"""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "product"


def suffix_id(pid: str, name: str) -> bool:
    """আইডিটা কি নামের শেষে মিল এড়াতে বসানো সংখ্যা (-2, -3) দিয়ে তৈরি? (নামেরই অংশ হলে নয়)"""
    full = full_slug(name)
    return pid != slugify(name) and bool(re.fullmatch(re.escape(slugify(name)) + r"-\d+", pid)) \
        and not (full == pid or full.startswith(pid + "-"))


def ends_with_number(pid: str) -> bool:
    return bool(re.search(r"-\d+$", pid))


def bad_id(pid: str, name: str) -> bool:
    """নিয়ম ভাঙা আইডি: মিলের সংখ্যা (-2) বা নামের মাঝখানে সংখ্যায় কাটা (…-202)। নামের শেষটাই সংখ্যা হলে (Pro 4) ঠিক আছে।"""
    return suffix_id(pid, name) or (ends_with_number(pid) and pid != full_slug(name))


def unique_slug(name: str, taken) -> str:
    """নাম থেকে আইডি; ৮০ অক্ষরে অন্য প্রোডাক্টের সাথে মিলে গেলে নামের পরের শব্দ যোগ হয় (সংখ্যা নয়)।"""
    full = full_slug(name)
    words = full.split("-")
    n = 1  # পুরো শব্দ ধরে ৮০ অক্ষর পর্যন্ত (শব্দের মাঝখানে কাটা নয়)
    while n < len(words) and len("-".join(words[:n + 1])) <= 80:
        n += 1
    cand = "-".join(words[:n])
    # অন্য প্রোডাক্টের সাথে মিললে, বা শেষ শব্দটা সংখ্যা হলে (লিংক দেখতে -2/-3-এর মতো) নামের পরের শব্দ যোগ
    while (cand in taken or (cand != full and ends_with_number(cand))) and n < len(words):
        n += 1
        cand = "-".join(words[:n])
    if cand in taken:  # পুরো নামও নেওয়া (অন্য প্রোডাক্টের পুরো নাম এটার শুরু) — নামের শেষে "item"
        cand = full + "-item"
    return cand


def jaccard(a: set, b: set) -> float:
    return len(a & b) / max(1, len(a | b))


def load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _accessory(name):
    """নামটা কি অন্য কোনো প্রোডাক্টের আনুষঙ্গিক জিনিস ("... for MSI GF63", "Charger", "Case")?"""
    return bool(re.search(r"\bfor\b", name, re.I)) or bool(re.search(r"\b(charger|adapter|case|cover|protector|strap)\b", name, re.I))


PHONE_CATS = {"smartphone", "tablet", "feature-phone"}
_CHIP = {"mediatek", "helio", "unisoc", "snapdragon", "dimensity", "exynos", "tiger", "kirin", "tensor", "bionic", "octa", "core",
         "processor", "chip", "chipset"}
_VAR = {"pro", "max", "plus", "ultra", "lite", "neo", "prime", "fe", "mini", "edge", "5g", "4g", "s", "x", "e", "t", "go", "power",
        "play", "turbo", "fold", "flip", "air", "se", "c", "a", "note", "z"}


_MAKERS = {"samsung", "galaxy", "apple", "xiaomi", "mi", "vivo", "oppo", "realme", "oneplus", "nokia", "tecno", "infinix", "itel",
           "symphony", "walton", "honor", "huawei", "motorola", "moto", "google", "nothing", "zte", "lava", "benco", "lenovo",
           "mobile", "the", "new"}


def phone_key(name, brand=None):
    """ফোন/ট্যাবলেট: (ব্র্যান্ড, মডেলের নাম, র‍্যাম+স্টোরেজ)। "Vivo Y05 4GB RAM, 64GB ROM Haze Blue" আর
    "Vivo Y05 4/64GB Haze Blue" একই। মডেলের নাম = শুরু থেকে প্রথম চিপ/ক্যাপাসিটি শব্দের আগ পর্যন্ত, শেষের
    রং/বর্ণনার শব্দ বাদ (শেষ সংখ্যাওয়ালা শব্দ বা Pro/Max/5G পর্যন্ত)।"""
    n = name.lower().replace("+", " plus ")
    n = re.sub(r"\b(\d{1,2})\s*(?:gb)?\s*(?:ram)?\s*[/+]\s*(\d{2,4})\s*(gb|tb)\b", r" \1gb \2\3 ", n)
    caps = tuple(sorted(f"{a}{b}" for a, b in re.findall(r"\b(\d{1,4})\s*(gb|tb)\b", n)))
    head = []
    for t in re.findall(r"[a-z0-9]+", re.split(r"[(,|#]", n)[0]):
        if t in _CHIP or re.fullmatch(r"\d{1,4}(gb|tb)", t) or t in ("ram", "rom", "storage", "smartphone", "phone", "tablet"):
            break
        head.append(t)
    last = max((i for i, t in enumerate(head) if re.search(r"\d", t) or t in _VAR), default=-1)
    words = frozenset(t for t in head[:last + 1] if t not in _MAKERS)
    if not caps or not words or not any(re.search(r"\d", t) for t in words):
        return None
    return words, caps


class MatchOnly:
    """শুধু-মিল দোকান (stores.json-এ "match_only": true): এদের প্রোডাক্ট আমাদের তালিকার কোনো প্রোডাক্টের সাথে
    নিশ্চিতভাবে মিললে সেই প্রোডাক্টে দাম যোগ হয়; না মিললে বাদ (নতুন প্রোডাক্ট তৈরি হয় না)।
    মিল: (১) হুবহু অর্থবহ শব্দের সেট, নয়তো (২) একই ব্র্যান্ড + একই মডেল কোড + ক্যাপাসিটি/রং/সংখ্যায় অমিল নেই;
    ল্যাপটপ/ফোনের মতো ক্যাটাগরিতে সব মডেল কোড আর ক্যাপাসিটি হুবহু। দুটো ভিন্ন প্রোডাক্ট সমান মিললে বাদ।"""

    def __init__(self, products, live_ids):
        from web import automatch as A
        self.A, self.products = A, products
        self.by_sig, self.by_model, self.by_phone = defaultdict(set), defaultdict(set), defaultdict(set)
        for pid in live_ids:
            p = products.get(pid)
            if not p:
                continue
            if p["category"] in PHONE_CATS:
                k = phone_key(p["name"], p.get("brand"))
                if k:
                    self.by_phone[k].add(pid)
            self.by_sig[A.signature(p["name"])].add(pid)
            for m in A.models(p["name"], p.get("brand")):
                self.by_model[m].add(pid)

    def find(self, name, brand):
        A = self.A
        hit = self.by_sig.get(A.signature(name)) or set()
        if len(hit) == 1:
            return next(iter(hit))
        k = phone_key(name, brand) if not _accessory(name) else None
        if k:
            bk = A.brand_key(brand)
            cands = {c for c in self.by_phone.get(k, ()) if A.same_brand(self.products[c].get("brand"), brand)
                     or (len(bk) >= 3 and bk in A.brand_key(self.products[c]["name"]))}  # Woo-তে ব্র্যান্ড না থাকলে নামের প্রথম শব্দ (iPhone)
            if cands:
                ca = A.colors(name)
                same_col = [c for c in cands if ca and A.colors(self.products[c]["name"]) & ca]
                pick = same_col or [c for c in cands if not ca or not A.colors(self.products[c]["name"])] or sorted(cands)
                return sorted(pick)[0]
        ms = A.models(name, brand)
        cands = set()
        for m in ms:
            if len(self.by_model.get(m, ())) <= 12:  # অনেক প্রোডাক্টে থাকা কোড আসলে সিরিজের নাম
                cands |= self.by_model.get(m, set())
        best, best_sc, tie = None, 0, False
        for pid in cands:
            p = self.products[pid]
            pn = p["name"]
            if not A.same_brand(p.get("brand"), brand) or not A.compatible(name, pn):
                continue
            if _accessory(name) != _accessory(pn):  # "MSI GF63 ল্যাপটপ" আর "MSI GF63-এর চার্জার" এক নয়
                continue
            ca, cb = A.colors(name), A.colors(pn)
            if ca and cb and not (ca & cb):
                continue
            if p["category"] in A.STRICT_CATS:
                ua, ub = A.units(name), A.units(pn)
                if A.models(pn, p.get("brand")) != ms or {k: v for k, v in ua.items() if k in A.STRICT} != {k: v for k, v in ub.items() if k in A.STRICT}:
                    continue
            sc = A._score(name, pn)
            if sc > best_sc + 1e-9:
                best, best_sc, tie = pid, sc, False
            elif abs(sc - best_sc) < 1e-9:
                tie = True
        return None if tie or best_sc < 0.3 else best


def main():
    raw = load(DATA / "raw/latest.json", None)
    if not raw:
        raise SystemExit("data/raw/latest.json নেই — আগে স্ক্র্যাপার চালান")
    today = raw["date"]
    products = load(DATA / "products.json", {})
    old_offers = load(DATA / "offers.json", {})
    manual = load(DATA / "manual_matches.json", {"merge": [], "ignore": []})

    redirect = {}
    for m in manual.get("merge", []):
        for pid in m.get("merge", []):
            redirect[pid] = m["keep"]
    ignored = set(manual.get("ignore", []))

    # নিয়ম বদলালে পুরনো প্রোডাক্টের key নতুন নিয়মে আবার হিসাব করা
    for pid, p in products.items():
        if "#" not in p["key"]:
            p["key"] = p["category"] + "|" + " ".join(sorted(set(tokens(p["name"]))))
    key_to_id = {}
    for pid, p in sorted(products.items(), key=lambda x: x[1]["created"]):
        key_to_id.setdefault(p["key"], pid)
    # হুবহু একই নাম = একই প্রোডাক্ট (নিয়ম: একই প্রোডাক্টের দুই পাতা নয়)
    name_to_id = {}
    for pid, p in sorted(products.items(), key=lambda x: x[1]["created"]):
        name_to_id.setdefault(full_slug(p["name"]), pid)
    url_to_id = {}
    for pid, stores in old_offers.items():
        for o in stores.values():
            url_to_id[o["url"]] = pid

    # একই দোকানে একই প্রোডাক্ট দুইবার থাকলে একটাই প্রোডাক্ট (কম দামেরটা থাকে) — আলাদা পাতা নয়
    for o in raw["offers"]:
        o["_key"] = o["category"] + "|" + " ".join(sorted(set(tokens(o["name"]))))

    stores_conf = load(ROOT / "config/stores.json", {}).get("stores", {})
    match_only = {k for k, v in stores_conf.items() if v.get("match_only")}
    # "add_new": শুধু-মিল দোকানের যে প্রোডাক্ট আমাদের তালিকায় নেই, ক্যাটাগরি নিশ্চিত হলে নতুন প্রোডাক্ট হয়
    add_new = {k for k in match_only if stores_conf[k].get("add_new")}
    strict_mo = match_only - add_new  # এদের প্রোডাক্ট কখনো নিজে নিজে নতুন পাতা নয়
    mo = MatchOnly(products, [pid for pid, st in old_offers.items() if set(st) - strict_mo]) if match_only else None
    mo_stats = defaultdict(lambda: [0, 0, 0, 0])  # দোকান: [মোট, মিলেছে, দামে অমিল বলে বাদ, নতুন প্রোডাক্ট]
    cz = None
    if add_new:
        from matcher.categorize import Categorizer, clean_name
        from matcher.categorize import DupGuard
        cz = Categorizer([(products[pid]["name"], products[pid]["category"]) for pid, st in old_offers.items()
                          if pid in products and set(st) - match_only and products[pid].get("category")])
        dg = DupGuard(products, [pid for pid in old_offers if pid in products])
    cz_cache = {}

    offers: dict[str, dict] = defaultdict(dict)
    for o in raw["offers"]:
        if o["store"] in match_only:  # শুধু-মিল দোকান: নতুন প্রোডাক্ট নয় (add_new দোকান ছাড়া)
            mo_stats[o["store"]][0] += 1
            pid = url_to_id.get(o["url"])
            if pid and pid in old_offers and not (set(old_offers[pid]) - strict_mo):
                pid = None  # আগে ভুল করে শুধু এই দোকানেই থাকা প্রোডাক্ট
            pid = pid or mo.find(o["name"], o.get("brand") or o["name"].split()[0])
            if not pid and o["store"] in add_new:
                # আমাদের তালিকায় নেই: আগেই এই দোকান থেকে তৈরি হয়ে থাকলে সেটাই, নইলে ক্যাটাগরি নিশ্চিত হলে নতুন প্রোডাক্ট
                pid0 = url_to_id.get(o["url"])
                cat = products[pid0]["category"] if pid0 in products else None
                if not cat and o.get("price") and o.get("in_stock"):
                    nm = clean_name(o["name"])
                    if nm not in cz_cache:
                        c_ = cz.classify(nm)[0]
                        # আমাদের আগের কোনো প্রোডাক্টের কাছাকাছি নাম: ডুপ্লিকেট পাতার ঝুঁকি — যোগ নয়
                        cz_cache[nm] = None if c_ and dg.near(nm, c_, o.get("brand")) else c_
                    cat = cz_cache[nm]
                    o["name"] = nm
                if cat:
                    o["category"] = cat
                    o["_key"] = cat + "|" + " ".join(sorted(set(tokens(o["name"]))))
                    mo_stats[o["store"]][3] += 1
                    o["_new"] = True
            if not pid and not o.get("_new"):
                continue
        if o.get("_new"):
            pass  # নিচের সাধারণ পথে (পুরো দোকানের মতো) নতুন প্রোডাক্ট/অফার
        elif o["store"] in match_only:
            pid = redirect.get(pid, pid)
            if pid in ignored:
                continue
            if stores_conf[o["store"]].get("price_guard") and o.get("price"):
                # নতুন দোকান: অন্য দোকানের দামের চেয়ে অনেক বেশি/কম হলে মিলটা ভুল ভ্যারিয়েন্টের (৮GB বনাম ১৬GB) হতে পারে
                ref = sorted(x["price"] for s_, x in old_offers.get(pid, {}).items() if s_ != o["store"] and x.get("price"))
                if ref and not (0.6 * ref[len(ref) // 2] <= o["price"] <= 1.5 * ref[len(ref) // 2]):
                    mo_stats[o["store"]][2] += 1
                    continue
            mo_stats[o["store"]][1] += 1
            cur = offers[pid].get(o["store"])
            if cur is None or (o["price"] or 10**9) < (cur["price"] or 10**9):
                offers[pid][o["store"]] = {k: o[k] for k in ("name", "url", "price", "regular", "in_stock", "status")} | {"seen": today}
            continue
        key = o["_key"]
        pid = url_to_id.get(o["url"]) or key_to_id.get(key) or name_to_id.get(full_slug(o["name"]))
        if pid is None:
            pid = unique_slug(o["name"], products)  # কখনো -2/-3 নয়
            name_to_id[full_slug(o["name"])] = pid
            products[pid] = {
                "name": o["name"], "category": o["category"], "key": key,
                "brand": (o.get("brand") or o["name"].split()[0]).strip(),
                "specs": specs(o["name"], o["category"]), "created": today,
                "store_image": o.get("image"),
            }
            key_to_id[key] = pid
        pid = redirect.get(pid, pid)
        if pid in ignored:
            continue
        if o.get("features") and pid in products:  # তালিকা থেকে পাওয়া মূল ফিচার, প্রতিদিন নতুন করে
            products[pid]["features"] = o["features"]
        cur = offers[pid].get(o["store"])
        if cur is None or (o["in_stock"], -(o["price"] or 10**9)) > (cur["in_stock"], -(cur["price"] or 10**9)):
            offers[pid][o["store"]] = {k: o[k] for k in ("name", "url", "price", "regular", "in_stock", "status")} | {"seen": today} \
                | ({"img": o["image"]} if o.get("image") else {})

    # আজ যে স্টোর ব্যর্থ হয়েছে, তার আগের দাম রেখে দাও (পুরনো চিহ্নসহ)
    failed = {s for s, h in raw["health"].items() if h["enabled"] and h["items"] == 0 and not h.get("skipped")}
    # আংশিক ব্যর্থ: আগের রানের অর্ধেকের কম প্রোডাক্ট এলে (সাইট ব্লক/ভাঙা পাতা) ব্যর্থ ধরে আগের দাম রাখো,
    # নইলে হাজার হাজার প্রোডাক্ট ভুল করে "স্টক শেষ" হয়ে তালিকা থেকে লুকিয়ে যায়
    _hp = DATA / "health.json"
    prev_items = {s: (h or {}).get("items", 0) for s, h in (json.loads(_hp.read_text()).get("stores", {}) if _hp.exists() else {}).items()}
    for s, h in raw["health"].items():
        if h.get("enabled") and not h.get("skipped") and prev_items.get(s, 0) >= 100 and 0 < h["items"] < prev_items[s] * 0.5:
            failed.add(s)
            h["partial_fail"] = f"আজ {h['items']}টি, আগের রানে {prev_items[s]}টি — আগের দাম রাখা হয়েছে"
            h["items"] = prev_items[s]  # পরের দিনের তুলনার জন্য স্বাভাবিক সংখ্যাটাই রাখা
    # আজ ইচ্ছা করে চালানো হয়নি (শুধু কিছু স্টোরের রান): আগের দাম হুবহু থাকে, পুরনো চিহ্ন ছাড়া
    skipped = {s for s, h in raw["health"].items() if h.get("skipped")}
    # কিছু ক্যাটাগরি ব্যর্থ হলে (ব্লক/সার্ভার ভুল) শুধু সেই ক্যাটাগরির আগের দাম রাখো
    part = {s: set(h.get("failed_cats") or []) for s, h in raw["health"].items()}
    for pid in list(offers):  # আংশিক ব্যর্থ দোকানের আজকের অসম্পূর্ণ তালিকা বাদ, নিচে আগেরটা ফেরে
        for s in [s_ for s_ in offers[pid] if raw["health"].get(s_, {}).get("partial_fail")]:
            del offers[pid][s]
    for pid, stores in old_offers.items():
        cat = (products.get(redirect.get(pid, pid)) or {}).get("category")
        for s, o in stores.items():
            if (s in failed or cat in part.get(s, ())) and s not in offers.get(redirect.get(pid, pid), {}):
                offers[redirect.get(pid, pid)][s] = o | {"stale": True}
            elif s in skipped and s not in offers.get(redirect.get(pid, pid), {}):
                offers.setdefault(redirect.get(pid, pid), {})[s] = o

    # দামের ইতিহাস: শুধু দাম বা স্টক বদলালে নতুন সারি (ফাইল ছোট রাখতে)
    hist_path = DATA / "history.csv"
    rows, last = [], {}
    if hist_path.exists():
        with hist_path.open() as f:
            for r in csv.DictReader(f):
                if r["date"] == today:
                    continue
                rows.append(r)
                last[(r["product"], r["store"])] = (int(r["price"]), int(r["in_stock"]))
    for pid, stores in offers.items():
        for s, o in stores.items():
            if o.get("price") and not o.get("stale"):
                state = (o["price"], int(o["in_stock"]))
                if last.get((pid, s)) != state:
                    rows.append({"date": today, "product": pid, "store": s, "price": state[0], "in_stock": state[1]})
    with hist_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "product", "store", "price", "in_stock"])
        w.writeheader()
        w.writerows(rows)

    # সম্ভাব্য মিল: একই ক্যাটাগরি, একই ব্র্যান্ড, একই ক্যাপাসিটি, কাছাকাছি নাম, আলাদা স্টোর
    sugg = []
    live = [pid for pid in offers if pid in products]
    by_bucket = defaultdict(list)
    for pid in live:
        p = products[pid]
        by_bucket[(p["category"], p["brand"].lower(), p["specs"].get("capacity"))].append(pid)
    for group in by_bucket.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if set(offers[a]) & set(offers[b]):
                    continue
                score = jaccard(set(tokens(products[a]["name"])), set(tokens(products[b]["name"])))
                if score >= 0.6:
                    sugg.append({"a": a, "b": b, "score": round(score, 2),
                                 "a_name": products[a]["name"], "b_name": products[b]["name"]})
    sugg.sort(key=lambda x: -x["score"])

    (DATA / "products.json").write_text(json.dumps(products, ensure_ascii=False, indent=1, sort_keys=True))
    (DATA / "offers.json").write_text(json.dumps(offers, ensure_ascii=False, indent=1, sort_keys=True))
    (DATA / "suggestions.json").write_text(json.dumps(sugg[:200], ensure_ascii=False, indent=1))
    # স্টকের অবস্থা: প্রতিটা প্রোডাক্ট শেষবার কবে কোনো দোকানে স্টকে ছিল আর তখন দাম কত
    # (দামের ইতিহাসে স্টক শেষের দিন সবসময় ধরা পড়ে না, কারণ অনেক দোকান স্টক শেষ হলে দাম লুকায়)
    _sp = DATA / "stock_state.json"
    sstate = json.loads(_sp.read_text()) if _sp.exists() else {}
    if not sstate:  # প্রথমবার: দামের ইতিহাস থেকে শুরু
        for r in rows:
            if r["in_stock"] in (1, "1") and (r["product"] not in sstate or str(r["date"]) >= sstate[r["product"]][0]):
                sstate[r["product"]] = [str(r["date"]), int(r["price"])]
    for pid, stores in offers.items():
        live = [o["price"] for o in stores.values() if o.get("in_stock") and o.get("price")]
        if live:
            sstate[pid] = [today, min(live)]
    sstate = {k: v for k, v in sstate.items() if k in offers}
    _sp.write_text(json.dumps(sstate, separators=(",", ":"), sort_keys=True))
    for st, (n_all, n_hit, n_odd, n_new) in mo_stats.items():  # শুধু-মিল দোকান: কতগুলো তোলা হলো, কতগুলো মিলল
        if st in raw["health"]:
            raw["health"][st]["matched"] = n_hit
            raw["health"][st]["scraped"] = n_all
            if n_odd:
                raw["health"][st]["price_mismatch"] = n_odd
            if n_new:
                raw["health"][st]["own_products"] = n_new  # আমাদের তালিকায় ছিল না, নিজের ক্যাটাগরিতে যোগ
    (DATA / "health.json").write_text(json.dumps({"date": today, "scraped_at": raw["scraped_at"], "stores": raw["health"]}, ensure_ascii=False, indent=1))
    multi = sum(1 for s in offers.values() if len([o for o in s.values() if o.get("price")]) > 1)
    print(f"প্রোডাক্ট: {len(offers)} | একাধিক স্টোরে দাম আছে: {multi} | আজ নতুন: {sum(1 for p in products.values() if p['created'] == today)} | সম্ভাব্য মিল: {len(sugg)}")


if __name__ == "__main__":
    main()
