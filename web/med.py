"""ওষুধ ও স্বাস্থ্যপণ্যের অংশ (/osudh/) — হালকা পাতা, দোকানের দাম data/med/ থেকে।

সাইটের নিয়ম (মালিকের সিদ্ধান্ত):
- স্টকে আছে এমন প্রোডাক্টের পাতা হয় আর Google-এ থাকে (১টা দোকানের দাম থাকলেও)।
- কখনো স্টকে দেখা যায়নি এমন প্রোডাক্টের পাতা হয় না; জেনেরিক/তালিকায় লিংক ছাড়া "স্টকে নেই" লেখা থাকে।
- একই ঠিকানা (slug) দুটো প্রোডাক্টে থাকলে একটাই পাতা (স্টকে থাকা ও কম দামেরটা) — -2/-3 ঠিকানা নয়।
- ছবি দোকানের, nofollow ক্রেডিটসহ; দোকানের বিবরণ কপি করা হয় না।
"""
import gzip
import json
import re
from collections import Counter, defaultdict

PATH = "osudh"
PER_PAGE = 60
CAT_BN = {
    "Medicine": "ওষুধ", "Beauty": "বিউটি ও পার্সোনাল কেয়ার", "Food and Nutrition": "খাদ্য ও পুষ্টি",
    "Baby & Mom Care": "মা ও শিশুর যত্ন", "Healthcare": "হেলথকেয়ার পণ্য", "Home Care": "হোম কেয়ার",
    "Supplement": "সাপ্লিমেন্ট", "Veterinary": "পশুর ওষুধ", "Homeopathy": "হোমিওপ্যাথি",
    "Pet Care": "পোষা প্রাণীর যত্ন", "Herbal": "হারবাল", "Sexual Wellness": "সেক্সুয়াল ওয়েলনেস",
}
STORES = {"arogga": {"name": "Arogga", "site": "https://www.arogga.com/"}}
_PACK_RX = re.compile(r"^\s*(\d+)\s*(tablets?|capsules?)\b", re.I)


def slugify(s):
    s = s.lower().replace("+", " plus ").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "x"


def taka2(n):
    """ওষুধের দাম পয়সাসহ (৳2.73), পূর্ণ সংখ্যা হলে পয়সা ছাড়া।"""
    if n is None:
        return "—"
    n = round(float(n), 2)
    return "৳" + (f"{int(n):,}" if n == int(n) else f"{n:,.2f}")


def load(root):
    rows = []
    for f in sorted((root / "data/med/arogga").glob("part_*.jsonl.gz")):
        with gzip.open(f, "rt") as fh:
            rows += [json.loads(l) for l in fh if l.strip()]
    meta_f = root / "data/med/arogga/meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    return rows, meta


def prep(rows):
    """দোকানের রেকর্ড → আমাদের প্রোডাক্ট (slug ধরে এক পাতা)।"""
    by_slug = defaultdict(list)
    for r in rows:
        if not r.get("name") or not r.get("url"):
            continue
        by_slug[r["url"].rstrip("/").rsplit("/", 1)[-1]].append(r)
    items = []
    for slug, rs in by_slug.items():
        rs.sort(key=lambda r: (not r.get("in_stock"), not (r.get("price") or 0) > 0, r.get("price") or 1e12, int(r["id"])))
        r = rs[0]
        cp = r.get("category_path") or ["Other"]
        price = r.get("price") if (r.get("price") or 0) > 0 else None
        m = _PACK_RX.match(r.get("pack") or "")
        n = int(m.group(1)) if m else 1
        unit = (r.get("form") or "").strip()
        items.append({
            "slug": slug, "name": r["name"].strip(), "company": (r.get("company") or "").strip(),
            "generic": (r.get("generic") or "").strip(), "strength": (r.get("strength") or "").strip(),
            "form": unit[:1].upper() + unit[1:] if unit else "", "pack": (r.get("pack") or "").strip(),
            "mrp": r.get("mrp") if (r.get("mrp") or 0) > 0 else None, "price": price,
            "disc": r.get("discount_pct") or 0, "rx": bool(r.get("rx")), "img": r.get("image") or "",
            "in": bool(r.get("in_stock")) and price is not None, "url": r["url"], "store": "arogga",
            "cat": cp[0], "sub": cp[1] if len(cp) > 1 else "", "path": cp,
            "per": n if m else None, "unit_price": round(price / n, 2) if price and n > 1 else price,
        })
    return items


def build(env, common, write, DIST, SITE_URL, BASE, root, crumbs_ld, bn_date):
    rows, meta = load(root)
    if not rows:
        return [], []
    env.filters["taka2"] = taka2
    items = prep(rows)
    date = meta.get("date") or ""
    for it in items:
        it["page"] = it["in"]
        it["cslug"], it["sslug"] = slugify(it["cat"]), slugify(it["sub"]) if it["sub"] else ""
        it["gslug"] = slugify(it["generic"]) if it["generic"] else ""
    live = [i for i in items if i["page"]]
    # জেনেরিক → (শক্তি+ধরন) দল
    gen = defaultdict(list)
    for it in items:
        if it["generic"]:
            gen[it["gslug"]].append(it)
    gen = {g: l for g, l in gen.items() if any(i["page"] for i in l)}
    gname = {g: Counter(i["generic"] for i in l).most_common(1)[0][0] for g, l in gen.items()}
    for it in items:
        if it["gslug"] not in gen:
            it["gslug"] = ""

    def gkey(i):
        return (i["strength"].lower().replace(" ", ""), i["form"].lower())

    def by_unit(l):
        return sorted(l, key=lambda i: (not i["page"], i["unit_price"] if i["unit_price"] is not None else 1e12, i["name"]))

    ctx = dict(med_date=bn_date(date) if date else "", med_stores=STORES, med_path=PATH)
    home = (f"{PATH}", "ওষুধ ও স্বাস্থ্যপণ্য")

    def ldjson(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

    # ---- প্রোডাক্ট পাতা
    for it in live:
        same = []
        if it["gslug"]:
            same = by_unit([x for x in gen[it["gslug"]] if gkey(x) == gkey(it) and x["slug"] != it["slug"]])
        cheaper = [x for x in same if x["page"] and x["unit_price"] is not None and it["unit_price"] is not None
                   and x["unit_price"] < it["unit_price"] - 0.004]
        crumbs = [("হোম", ""), (home[1], f"{PATH}/"), (CAT_BN.get(it["cat"], it["cat"]), f"{PATH}/c/{it['cslug']}/")]
        if it["sub"]:
            crumbs.append((it["sub"], f"{PATH}/c/{it['cslug']}/{it['sslug']}/"))
        save = round(it["mrp"] - it["price"], 2) if it["mrp"] and it["price"] and it["mrp"] > it["price"] else 0
        desc = f"{it['name']}"
        if it["company"]:
            desc += f" ({it['company']})"
        desc += f" — আজকের দাম {taka2(it['price'])}"
        if save:
            desc += f", MRP {taka2(it['mrp'])} থেকে {taka2(save)} কম"
        desc += "।"
        if same:
            desc += f" একই জেনেরিক ও শক্তির আরও {len(same)}টি ব্র্যান্ডের দাম মিলিয়ে দেখুন।"
        prod_ld = {"@context": "https://schema.org", "@type": "Product", "name": it["name"],
                   "url": f"{SITE_URL}/{PATH}/{it['slug']}/",
                   "offers": {"@type": "Offer", "price": f"{it['price']:.2f}", "priceCurrency": "BDT",
                              "availability": "https://schema.org/InStock", "url": f"{SITE_URL}/{PATH}/{it['slug']}/",
                              "seller": {"@type": "Organization", "name": STORES[it["store"]]["name"]}}}
        if it["img"]:
            prod_ld["image"] = it["img"]
        if it["company"]:
            prod_ld["brand"] = {"@type": "Brand", "name": it["company"]}
        write(f"{PATH}/{it['slug']}", "med_product.html", **ctx, m=it, same=same[:12], same_n=len(same), cheaper=cheaper,
              save=save, gname=gname.get(it["gslug"], ""), crumbs_l=crumbs,
              title=f"{it['name'][:60]} দাম | {taka2(it['price'])}", description=desc,
              canonical=f"{SITE_URL}/{PATH}/{it['slug']}/", og_type="product",
              crumbs=crumbs_ld(*[(n, p) for n, p in crumbs[1:]] + [(it["name"], f"{PATH}/{it['slug']}/")]),
              lds=[ldjson(prod_ld)], noads=True)

    # ---- জেনেরিক পাতা
    gens_list = []
    for g, l in gen.items():
        groups = defaultdict(list)
        for i in l:
            groups[gkey(i)].append(i)
        gl = sorted(((by_unit(v), v[0]) for v in groups.values()), key=lambda x: (-sum(i["page"] for i in x[0]), x[1]["strength"]))
        gl = [(f"{v0['strength']} {v0['form']}".strip() or "অন্যান্য", v) for v, v0 in gl]
        n_live = sum(i["page"] for i in l)
        lo = min((i["unit_price"] for i in l if i["page"] and i["unit_price"]), default=None)
        gens_list.append((gname[g], g, n_live, len({i["company"] for i in l})))
        name = gname[g]
        write(f"{PATH}/generic/{g}", "med_list.html", **ctx, kind="generic", heading=f"{name} — সব ব্র্যান্ডের দাম",
              groups=gl, lead=(f"{name} জেনেরিকের {n_live}টি ব্র্যান্ড এখন স্টকে আছে, {len({i['company'] for i in l})}টি কোম্পানির। "
                               "একই শক্তি ও ধরনের ওষুধ পাশাপাশি সাজানো, প্রতি পিস/প্যাকের দাম কম থেকে বেশি। "
                               "ব্র্যান্ড বদলানোর আগে ডাক্তারের সাথে কথা বলুন।"),
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), ("জেনেরিক", f"{PATH}/generic/")],
              title=f"{name[:50]} — সব ব্র্যান্ডের দাম বাংলাদেশে",
              description=f"{name} জেনেরিকের {n_live}টি ব্র্যান্ডের আজকের দাম পাশাপাশি" + (f", শুরু {taka2(lo)} থেকে" if lo else "") + "। কোন কোম্পানির কোনটা কম দামে, এক নজরে দেখুন।",
              canonical=f"{SITE_URL}/{PATH}/generic/{g}/",
              crumbs=crumbs_ld((home[1], f"{PATH}/"), ("জেনেরিক", f"{PATH}/generic/"), (name, f"{PATH}/generic/{g}/")), noads=True)
    gens_list.sort(key=lambda x: x[0].lower())
    letters = defaultdict(list)
    for x in gens_list:
        letters[(x[0][:1].upper() if x[0][:1].isalpha() else "#")].append(x)
    write(f"{PATH}/generic", "med_list.html", **ctx, kind="generics", heading="জেনেরিক অনুযায়ী ওষুধের দাম", letters=sorted(letters.items()),
          lead=f"{len(gens_list)}টি জেনেরিক। জেনেরিকে ক্লিক করলে সেই ওষুধের সব ব্র্যান্ডের দাম পাশাপাশি দেখবেন।",
          crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title="জেনেরিক অনুযায়ী ওষুধের দাম বাংলাদেশে | সব ব্র্যান্ড এক জায়গায়",
          description=f"{len(gens_list)}টি জেনেরিকের প্রতিটির সব ব্র্যান্ডের দাম পাশাপাশি — কোন কোম্পানির ওষুধ কত টাকা, এক নজরে।",
          canonical=f"{SITE_URL}/{PATH}/generic/", crumbs=crumbs_ld((home[1], f"{PATH}/"), ("জেনেরিক", f"{PATH}/generic/")), noads=True)

    # ---- ক্যাটাগরি পাতা
    cats = defaultdict(lambda: defaultdict(list))
    for it in live:
        cats[it["cat"]][it["sub"]].append(it)
    cat_rows = []
    for c, subs in sorted(cats.items(), key=lambda x: -sum(len(v) for v in x[1].values())):
        cs, cbn = slugify(c), CAT_BN.get(c, c)
        n_c = sum(len(v) for v in subs.values())
        cat_rows.append((cbn, cs, n_c))
        sub_rows = []
        for s, l in sorted(subs.items(), key=lambda x: -len(x[1])):
            if not s:
                continue
            ss = slugify(s)
            sub_rows.append((s, ss, len(l)))
            l = sorted(l, key=lambda i: i["name"].lower())
            pages = max(1, -(-len(l) // PER_PAGE))
            for pg in range(1, pages + 1):
                chunk = l[(pg - 1) * PER_PAGE: pg * PER_PAGE]
                path = f"{PATH}/c/{cs}/{ss}" + (f"/{pg}" if pg > 1 else "")
                write(path, "med_list.html", **ctx, kind="products", heading=f"{s} — {cbn}", plist=chunk, page=pg, pages=pages,
                      pager_base=f"{PATH}/c/{cs}/{ss}/",
                      lead=f"{cbn} › {s}: {len(l)}টি প্রোডাক্ট এখন স্টকে আছে।",
                      crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/")],
                      title=f"{s} দাম বাংলাদেশে | {cbn}" + (f" (পাতা {pg})" if pg > 1 else ""),
                      description=f"{s} ({cbn}) — {len(l)}টি প্রোডাক্টের আজকের দাম, MRP আর ছাড় এক জায়গায়।",
                      canonical=f"{SITE_URL}/{path}/",
                      crumbs=crumbs_ld((home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/"), (s, f"{PATH}/c/{cs}/{ss}/")), noads=True)
        loose = sorted(subs.get("", []), key=lambda i: i["name"].lower())
        write(f"{PATH}/c/{cs}", "med_list.html", **ctx, kind="cat", heading=f"{cbn}-এর দাম", subs=sub_rows, cslug=cs, plist=loose[:PER_PAGE],
              lead=f"{n_c}টি প্রোডাক্ট এখন স্টকে আছে, {len(sub_rows)}টি ভাগে।",
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title=f"{cbn}-এর দাম বাংলাদেশে | {c} Price in BD",
              description=f"{cbn}: {n_c}টি প্রোডাক্টের আজকের দাম, MRP আর ছাড় — ভাগ অনুযায়ী সাজানো।",
              canonical=f"{SITE_URL}/{PATH}/c/{cs}/", crumbs=crumbs_ld((home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/")), noads=True)
    top_gen = sorted(gens_list, key=lambda x: -x[2])[:40]
    write(PATH, "med_list.html", **ctx, kind="hub", heading="ওষুধ ও স্বাস্থ্যপণ্যের দাম", cats=cat_rows, top_gen=top_gen,
          lead=(f"{len(live):,}টি ওষুধ ও স্বাস্থ্যপণ্যের দাম, MRP আর ছাড় এক জায়গায়। "
                "একই জেনেরিকের কোন ব্র্যান্ড কম দামে, তাও দেখতে পাবেন।").translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
          crumbs_l=[("হোম", "")], title="ওষুধের দাম বাংলাদেশে | জেনেরিক অনুযায়ী সব ব্র্যান্ডের দাম",
          description="বাংলাদেশে ওষুধ ও স্বাস্থ্যপণ্যের আজকের দাম, MRP আর ছাড়। একই জেনেরিকের সব ব্র্যান্ডের দাম পাশাপাশি দেখে কম দামেরটা বেছে নিন।",
          canonical=f"{SITE_URL}/{PATH}/", crumbs=crumbs_ld((home[1], f"{PATH}/")), noads=True)

    # খোঁজার জন্য: [ঠিকানা, নাম, ক্যাটাগরি, দাম, খোঁজার লেখা]
    search = [[f"/{PATH}/{i['slug']}/", i["name"], CAT_BN.get(i["cat"], i["cat"]), i["price"],
               f"{i['name']} {i['generic']} {i['company']}"] for i in sorted(live, key=lambda i: i["name"].lower())]
    return search, live
