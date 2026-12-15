"""নতুন হোম পেজ (তিন বাজার: ইলেকট্রনিক্স, ওষুধ, বিউটি) আর ক্যাটাগরি অনুযায়ী চলমান দামের লাইন।

config/home.json:
  "version": "old" | "new"  — সাইটের মূল হোম (/) কোনটা। "old" হলে নতুনটা ডেমো ঠিকানায় (/new-home/, noindex)।
  "ticker_pages": true/false — ক্যাটাগরি/প্রোডাক্ট/ওষুধ পাতায় চলমান লাইন।
পুরনো হোম মোছা হয় না: "new" হলে সেটা ইলেকট্রনিক্সের হাব (/electronics/) হয়ে থাকে, আর "old" করলেই আগের মতো।

চলমান লাইনের ডাটা: dist/tk/<key>.json (প্রতিটা ১–২ KB), পাতা খোলার পর static/tk.js আনে — পাতার HTML বাড়ে না,
সব পাতায় একই লেখা জমে না। key: "all" (হোম), "<leaf>" (ক্যাটাগরি/প্রোডাক্ট), "g-<group>", "osudh-<cat>", "osudh"।
কোনো ক্যাটাগরিতে আজ ৪টার কম বদল হলে বড় গ্রুপের বদল; তাতেও কম হলে ফাইলই নয় (লাইন দেখায় না)।
"""
import json
import re
from collections import defaultdict
from pathlib import Path

TK_MIN = 4
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
MED_BEAUTY = {"Beauty"}
BEAUTY_SUB_BN = {"Skin Care": "স্কিনকেয়ার", "Make Up": "মেকআপ", "Makeup": "মেকআপ", "Hair Care": "হেয়ার কেয়ার", "Personal Care": "পার্সোনাল কেয়ার",
                 "Fragrance & Perfume": "সুগন্ধি", "Men's Grooming": "পুরুষের গ্রুমিং", "Beauty Tools & Device": "বিউটি টুলস",
                 "Organic Beauty": "অর্গানিক বিউটি", "Oral Care": "ওরাল কেয়ার", "Bath & Body": "বাথ ও বডি", "Feminine Care": "ফেমিনিন কেয়ার"}


def load_conf(root):
    f = Path(root) / "config/home.json"
    c = json.loads(f.read_text()) if f.exists() else {}
    return {"version": c.get("version", "old"), "ticker_pages": bool(c.get("ticker_pages", False))}


def _med_drops(ix, today):
    """ওষুধ/বিউটি: আজ যে দোকানে দাম কমেছে (আগের রেকর্ডের চেয়ে ৩%+)।"""
    out = []
    for it in ix["live"]:
        best = None
        for s, h in (it.get("hist") or {}).items():
            if len(h) < 2 or h[-1][0] != today:
                continue
            old, new = h[-2][1], h[-1][1]
            if old and new and new <= old * 0.97 and new >= 30:
                pct = round((1 - new / old) * 100)
                if not best or pct > best["pct"]:
                    best = {"m": it, "store": s, "old": old, "new": new, "pct": pct}
        if best and it["page"]:
            out.append(best)
    out.sort(key=lambda d: (-(d["m"].get("n_in") or 1), -d["pct"]))
    return out


def build(ctx):
    """ctx: build.py থেকে — items, listed, M, leaves, group_of, groups, PRIORITY, stores, enabled, med_ix, today, med_stores"""
    items, M, leaves, med_ix, today = ctx["items"], ctx["M"], ctx["leaves"], ctx["med_ix"], ctx["today"]
    listed = ctx["listed"]
    live = med_ix["live"] if med_ix else []
    for i in live:  # কয়টা দোকানে এখন স্টকে (n_in কখনো ফাঁকা থাকে)
        i["nst"] = max(i.get("n_in") or 0, sum(1 for o in i.get("offers") or [] if o.get("in")), 1)
    beauty = [i for i in live if i["cat"] in MED_BEAUTY]
    meds = [i for i in live if i["cat"] not in MED_BEAUTY]
    mdrops = _med_drops(med_ix, today) if med_ix else []
    b_drops = [d for d in mdrops if d["m"]["cat"] in MED_BEAUTY]
    m_drops = [d for d in mdrops if d["m"]["cat"] not in MED_BEAUTY]
    e_dn = (M.get("movers") or {}).get("dn", []) if M.get("ready") else []

    # আজকের বড় দাম কমা, তিন বাজার মিলিয়ে (প্রতিটা বাজার থেকে ভাগ করে, যাতে এক বাজার পুরোটা না নেয়)
    def e_row(m):
        it = m["it"]
        return {"mk": "e", "href": f"p/{it['id']}/", "name": it["name"], "sub": it["cat_name"], "store": m["store"],
                "old": m["old"], "new": m["new"], "pct": m["pct"], "img": it["imgs"][0][0] if it.get("imgs") else "", "cat": it["category"],
                "n": it["live_count"]}

    def m_row(d, mk):
        it = d["m"]
        return {"mk": mk, "href": f"osudh/{it['slug']}/", "name": it["name"], "sub": it["company"] or "", "store": d["store"],
                "old": d["old"], "new": d["new"], "pct": d["pct"], "img": it.get("img") or "", "cat": "", "n": it.get("n_in") or 1, "med": True}
    drops = {"e": [e_row(m) for m in e_dn[:12]], "m": [m_row(d, "m") for d in m_drops[:12]], "b": [m_row(d, "b") for d in b_drops[:12]]}
    mixed = []
    for k in range(12):
        for mk in ("e", "b", "m"):
            if k < len(drops[mk]):
                mixed.append(drops[mk][k])
    drops["all"] = mixed[:12]

    # তিন বাজারের কার্ড
    e_multi = sum(1 for i in listed.values() if i["live_count"] > 1)
    markets = [
        {"k": "e", "icon": "💻", "name": "ইলেকট্রনিক্স", "href": "electronics/", "count": len(listed), "drops": M.get("n_dn") if M.get("ready") else len(drops["e"]),
         "line": "ফোন, ল্যাপটপ, পিসি পার্টস, গ্যাজেট", "promise": f"{e_multi:,}টির দাম একাধিক দোকানে পাশাপাশি".translate(BN)},
        {"k": "m", "icon": "💊", "name": "ওষুধ ও স্বাস্থ্য", "href": "osudh/", "count": len(meds), "drops": len(m_drops),
         "line": "ওষুধ, সাপ্লিমেন্ট, বেবি কেয়ার, হেলথকেয়ার", "promise": "একই ওষুধের কম দামের ব্র্যান্ড"},
        {"k": "b", "icon": "🧴", "name": "বিউটি ও পার্সোনাল কেয়ার", "href": "osudh/c/beauty/", "count": len(beauty), "drops": len(b_drops),
         "line": "স্কিনকেয়ার, মেকআপ, হেয়ার কেয়ার, সুগন্ধি", "promise": "কোন দোকানে কত কম, এক নজরে"},
    ]

    # ইলেকট্রনিক্স: জনপ্রিয় + ক্যাটাগরি চিপ
    trending = [items[p] for p in ctx["PRIORITY"] if p in items and items[p].get("best") and not items[p].get("sus")][:12]
    cnt = defaultdict(int)
    for i in listed.values():
        cnt[i["category"]] += 1
    e_chips = [(leaves[c]["name_bn"], f"c/{c}/") for c, n in sorted(cnt.items(), key=lambda x: -x[1])[:14]]

    # ওষুধ: পরিচিত ব্র্যান্ড বনাম কম দামের একই ওষুধ, জেনেরিক চিপ, দোকানভেদে ফারাক
    from web import med as _med
    msum = _med.home_summary(ctx["root"]) or {}
    m_cmp = [i for i in meds if i.get("cmp") and i["cmp"]["diff"] > 0 and i["cmp"]["pct"] >= 5 and i["page"] and i["cat"] == "Medicine"]
    m_cmp.sort(key=lambda i: (-i["nst"], -i["cmp"]["pct"]))

    # বিউটি: দোকানভেদে ফারাক বেশি এমন জনপ্রিয় প্রোডাক্ট, উপ-ক্যাটাগরি চিপ
    b_cmp = [i for i in beauty if i.get("cmp") and i["cmp"]["diff"] > 0 and i["cmp"]["pct"] >= 3 and i["page"] and i.get("img")]
    b_cmp.sort(key=lambda i: (-i["nst"], -i["cmp"]["pct"]))
    if len(b_cmp) < 40:  # তুলনা কম হলে বেশি দোকানে থাকা প্রোডাক্ট
        seen = {i["slug"] for i in b_cmp}
        b_cmp += sorted((i for i in beauty if i["slug"] not in seen and i["page"] and i.get("img") and i["price"]),
                        key=lambda i: (-i["nst"], -i["price"]))[:40 - len(b_cmp)]
    bsub = defaultdict(int)
    for i in beauty:
        if i["sub"]:
            bsub[(i["sub"], i["sslug"])] += 1
    b_chips = [(BEAUTY_SUB_BN.get(s, s), f"osudh/c/beauty/{ss}/") for (s, ss), n in sorted(bsub.items(), key=lambda x: -x[1])[:10]]

    n_stores = len(ctx["enabled"]) + len(ctx.get("med_stores") or {})
    def spread(lst, k, per=1):  # এক কোম্পানির প্রোডাক্ট যেন পুরো সারি না নেয়
        out, n = [], defaultdict(int)
        for i in lst:
            c = (i.get("company") or i["name"].split()[0]).lower()
            if n[c] < per:
                out.append(i)
                n[c] += 1
            if len(out) == k:
                break
        return out
    m_cmp, b_cmp = spread(m_cmp, 6, 1), spread(b_cmp, 8, 1)

    # পাতার নিচে: বেশি প্রোডাক্টের কোম্পানি ও ব্র্যান্ড (লোগো থাকলে আগে)
    cos = list((med_ix or {}).get("companies", {}).values())
    def co_row(c):
        return {"name": c["name"], "href": f"osudh/company/{c['slug']}/", "n": len(c["items"]),
                "logo": f"static/medlogos/{c['logo']}" if c.get("logo") else "", "init": c["name"][:2]}
    pharma = sorted((c for c in cos if c["pharma"]), key=lambda c: (not c.get("logo"), -len(c["items"])))[:12]
    pharma.sort(key=lambda c: -len(c["items"]))
    _skip = re.compile(r"^(no|non|without|generic|other|others)\s*brand|pharma|laborator|^unknown", re.I)  # "No Brand" আর ওষুধ কোম্পানি বিউটি তালিকায় নয়
    health = sorted((c for c in cos if not c["pharma"] and not _skip.search(c["name"])), key=lambda c: -len(c["items"]))[:12]
    blogo = ctx.get("brand_logo") or (lambda s_: "")
    ebr = sorted((ctx.get("brand_pages") or [])[:40], key=lambda b: (not blogo(b["slug"]), -b["count"]))[:12]
    ebr.sort(key=lambda b: -b["count"])
    brands = {"e": [{"name": b["name"], "href": f"brand/{b['slug']}/", "n": b["count"], "logo": blogo(b["slug"]), "init": b["name"][:2]} for b in ebr],
              "m": [co_row(c) for c in pharma], "b": [co_row(c) for c in health],
              "e_total": len(ctx.get("brand_pages") or []), "co_total": len(cos)}
    return {"brands": brands, "markets": markets, "drops": drops, "trending": trending, "e_chips": e_chips, "msum": msum, "m_cmp": m_cmp[:6],
            "b_cmp": b_cmp[:8], "b_chips": b_chips, "n_stores": n_stores,
            "n_total": len(listed) + len(live), "n_drops_today": (M.get("n_dn") or 0 if M.get("ready") else 0) + len(mdrops),
            "quick": ["iPhone 17 Pro Max", "Napa Extend", "1TB SSD", "CeraVe", "Redmi Note 15", "Sunscreen", "16GB RAM", "Seclo 20"]}


# ---------------------------------------------------------------- চলমান লাইন
def _short(n, k=40):
    n = " ".join(n.split())
    return n if len(n) <= k else n[:k - 1].rstrip() + "…"


def write_ticker(DIST, ctx, h2):
    """প্রতিটা ক্যাটাগরি/গ্রুপ/বাজারের জন্য ছোট JSON। ফেরত: কয়টা ফাইল।"""
    M, leaves, group_of = ctx["M"], ctx["leaves"], ctx["group_of"]
    out_dir = Path(DIST) / "tk"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.json"):
        f.unlink()

    def e_item(m, up):
        return {"h": f"p/{m['it']['id']}/", "l": _short(m["it"]["name"]), "p": m["new"], "c": m["pct"], "u": up}
    by_leaf, by_group = defaultdict(list), defaultdict(list)
    if M.get("ready"):
        mv = M["movers"]
        for up, lst in ((False, mv["dn"]), (True, mv["up"])):
            for m in lst:
                by_leaf[m["it"]["category"]].append(e_item(m, up))
                by_group[group_of[m["it"]["category"]]["slug"]].append(e_item(m, up))
    cat_today = M.get("cat_today") or {}

    def pack(rows, head=None):
        dn = [r for r in rows if not r["u"]][:10]
        up = [r for r in rows if r["u"]][:4]
        res = ([head] if head else []) + dn + up
        return res

    files = 0

    def put(key, rows):
        nonlocal files
        (out_dir / f"{key}.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
        files += 1
    for g, rows in by_group.items():
        if len(rows) >= TK_MIN:
            put(f"g-{g}", pack(rows))
    for leaf, L in leaves.items():
        rows = by_leaf.get(leaf, [])
        g = group_of[leaf]["slug"]
        if len(rows) >= TK_MIN:
            v = cat_today.get(leaf)
            head = {"h": f"c/{leaf}/", "l": f"{L['name_bn']} আজ", "c": abs(round(v, 1)), "u": v > 0, "cat": 1} if v and abs(v) >= 0.1 else None
            put(leaf, pack(rows, head))
        elif len(by_group.get(g, [])) >= TK_MIN:
            put(leaf, pack(by_group[g]))
    # ওষুধ/বিউটি
    med_rows = defaultdict(list)
    for d in h2["drops"]["m"] + h2["drops"]["b"]:
        r = {"h": d["href"], "l": _short(d["name"]), "p": d["new"], "c": d["pct"], "u": False}
        med_rows["osudh"].append(r)
        med_rows["osudh-beauty" if d["mk"] == "b" else "osudh-medicine"].append(r)
    for k, rows in med_rows.items():
        if len(rows) >= TK_MIN:
            put(k, rows[:12])
    # হোম: তিন বাজার মিলিয়ে
    allr = [{"h": d["href"], "l": _short(d["name"]), "p": d["new"], "c": d["pct"], "u": False,
             "m": {"e": "💻", "m": "💊", "b": "🧴"}[d["mk"]]} for d in h2["drops"]["all"]]
    if M.get("ready"):
        allr += [{"h": f"p/{m['it']['id']}/", "l": _short(m["it"]["name"]), "p": m["new"], "c": m["pct"], "u": True, "m": "💻"} for m in M["movers"]["up"][:3]]
    if len(allr) >= TK_MIN:
        put("all", allr)
    return files
