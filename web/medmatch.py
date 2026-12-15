"""ওষুধ: তিন দোকানের (Arogga, MedEasy, ePharma) একই প্রোডাক্ট মেলানো।

নিয়ম — ভুল জোড়ার চেয়ে না-মেলানো ভালো:
- কোম্পানি, ব্র্যান্ড নাম, ধরন (ট্যাবলেট/সিরাপ…) একই হতে হবে।
- শক্তি (mg/ml) দুই দিকে জানা থাকলে হুবহু এক; বোতল/টিউবের পরিমাণ জানা থাকলে এক।
- বাংলাদেশে ওষুধের MRP কোম্পানি ঠিক করে, তাই প্রতি পিসের MRP দুই দোকানে প্রায় সমান (±৬%) হতে হবে।
  MRP না থাকলে প্রতি পিসের দাম ±৩৫%-এর মধ্যে।
- একাধিক প্রার্থী টিকলে মেলানো হয় না। প্রতিটা দোকানের একটা প্রোডাক্ট শুধু একটা পাতায় যায়।
"""
import gzip
import json
import re
from collections import defaultdict

OTHER = ("medeasy", "epharma")
_FORMS = [("chew", "tablet"), ("tab", "tablet"), ("cap", "capsule"), ("syr", "syrup"), ("susp", "suspension"),
          ("drop", "drops"), ("inj", "injection"), ("infus", "injection"), ("vial", "injection"), ("ampoule", "injection"),
          ("cream", "cream"), ("oint", "ointment"), ("gel", "gel"), ("sach", "powder"), ("powder", "powder"),
          ("inhal", "inhaler"), ("spray", "spray"), ("supp", "suppository"), ("lotion", "lotion"),
          ("solution", "solution"), ("soln", "solution"), ("shampoo", "shampoo"), ("soap", "soap")]
_CO_STOP = {"the", "ltd", "limited", "pharmaceuticals", "pharmaceutical", "pharma", "laboratories", "laboratory", "labs",
            "plc", "bd", "bangladesh", "co", "and", "industries", "company", "pvt", "private", "inc"}
_COUNT = re.compile(r"(\d+)\s*(?:'\s*s|’s|s)?\s*(?:x\s*)?(?:tablets?|tabs?|capsules?|caps?|pcs?|pieces?|sachets?|strip)\b", re.I)
_VOL = re.compile(r"(\d+(?:\.\d+)?)\s*(ml|gm|g|mg)\b\s*(?:bot|bottle|drop|tube|jar|container|pack|$|\))", re.I)


def _form(*t):
    s = " ".join(x or "" for x in t).lower()
    for k, v in _FORMS:
        if k in s:
            return v
    return ""


def _nums(s):
    return frozenset(re.sub(r"\.0+$", "", n) for n in re.findall(r"\d+(?:\.\d+)?", s or ""))


def _co(s):
    w = [x for x in re.sub(r"[^a-z ]", " ", (s or "").lower()).split() if x not in _CO_STOP]
    return w[0] if w else ""


def _bkey(n):
    n = re.split(r"\d", (n or "").lower())[0]
    w = re.findall(r"[a-z]+", n)
    return " ".join(w[:2])


def _count(r):
    p = (r.get("pack") or "").lower()
    if p in ("piece", "1 pc", "1 pc not available") or p.startswith("1 x 1's"):
        return 1
    m = _COUNT.search(p)
    if m and 0 < int(m.group(1)) <= 1000:
        return int(m.group(1))
    return r.get("per") or None


def _vol(r):
    for s in (r.get("pack"), r.get("name")):
        m = _VOL.search(s or "")
        if m and m.group(2).lower() != "mg":
            return f"{float(m.group(1)):g}{m.group(2).lower().replace('gm', 'g')}"
    return None


def norm(r, store):
    """দোকানের রেকর্ড → মেলানোর চাবি।"""
    name = r.get("name") or ""
    if store == "arogga":
        g = r.get("generic") or ""
        b = name[:name.index(g)] if g and g in name else name
        st = _nums(r.get("strength"))
    elif store == "medeasy":
        b, st = r.get("brand") or name, _nums(r.get("strength"))
    else:
        b, st = name, None  # ePharma-র নামেই শক্তি থাকে (না-ও থাকতে পারে)
    form = _form(r.get("form"), name)
    n = _count(r) if form in ("tablet", "capsule", "powder", "suppository", "") else 1
    price = r.get("price") if (r.get("price") or 0) > 0 else None
    mrp = r.get("mrp") if (r.get("mrp") or 0) > 0 else None
    return {"key": (_co(r.get("company")), _bkey(b), form), "st": st, "nnums": _nums(name), "vol": _vol(r), "n": n,
            "umrp": mrp / (n or 1) if mrp else None, "uprice": price / (n or 1) if price else None, "r": r}


def _ok(a, o, store):
    if store == "epharma":
        if o["nnums"] and a["st"] and not a["st"] <= o["nnums"]:
            return False
    elif a["st"] and o["st"] and a["st"] != o["st"]:
        return False
    if a["vol"] and o["vol"] and a["vol"] != o["vol"]:
        return False
    if a["umrp"] and o["umrp"]:
        return abs(a["umrp"] - o["umrp"]) <= 0.06 * a["umrp"]
    if a["uprice"] and o["uprice"]:
        return abs(a["uprice"] - o["uprice"]) <= 0.35 * a["uprice"]
    return False


def load_store(root, store):
    f = root / "data/med" / store / "current.jsonl.gz"
    if not f.exists():
        return []
    with gzip.open(f, "rt") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def match(root, arogga_rows, base="arogga", others=OTHER):
    """মূল দোকানের (সাধারণত Arogga) প্রতিটা রেকর্ডের id → {দোকান: অন্য দোকানের রেকর্ড}।"""
    A = [norm(r, base) for r in arogga_rows if r.get("name")]
    byk = defaultdict(list)
    for a in A:
        if a["key"][1]:
            byk[a["key"]].append(a)
    out = defaultdict(dict)
    for store in others:
        pairs = defaultdict(list)  # arogga id → [(score, other)]
        for r in load_store(root, store):
            o = norm(r, store)
            cands = [a for a in byk.get(o["key"], []) if _ok(a, o, store)] if o["key"][1] else []
            if len(cands) != 1:
                continue
            a = cands[0]
            sc = (bool(r.get("in_stock")), -abs((a["umrp"] or 0) - (o["umrp"] or 0)))
            pairs[str(a["r"]["id"])].append((sc, r))
        for aid, l in pairs.items():
            out[aid][store] = max(l, key=lambda x: x[0])[1]
    return out


def history(root, store):
    """দোকানের history.csv → id → [(তারিখ, দাম, স্টকে)]।"""
    f = root / "data/med" / store / "history.csv"
    h = defaultdict(list)
    if not f.exists():
        return h
    with open(f, encoding="utf-8") as fh:
        next(fh, None)
        for line in fh:
            p = line.rstrip("\n").split(",")
            if len(p) >= 4:
                try:
                    h[p[1]].append((p[0], float(p[2]) if p[2] else None, p[3] == "1"))
                except ValueError:
                    pass
    return h
