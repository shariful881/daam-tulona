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
CAT_ICON = {"Medicine": "pill", "Beauty": "sparkles", "Food and Nutrition": "apple", "Baby & Mom Care": "baby-bottle",
            "Healthcare": "first-aid-kit", "Home Care": "home", "Supplement": "bottle", "Veterinary": "stethoscope",
            "Homeopathy": "droplet", "Pet Care": "paw", "Herbal": "leaf", "Sexual Wellness": "heart"}
SUB_BN = {
    # ওষুধ
    "Antimicrobial": "অ্যান্টিবায়োটিক ও জীবাণুনাশক", "Dermatological Preparations": "চর্মরোগের ওষুধ",
    "Endocrine & Metabolic System": "ডায়াবেটিস, থাইরয়েড ও হরমোন", "Miscellaneous": "অন্যান্য ওষুধ",
    "Central Nervous System": "স্নায়ু ও মানসিক স্বাস্থ্যের ওষুধ", "Gastrointestinal System": "গ্যাস্ট্রিক ও হজমের ওষুধ",
    "Cardiovascular System": "হৃদরোগ ও রক্তচাপের ওষুধ", "Vitamin, Mineral & Nutritional Deficiency": "ভিটামিন ও মিনারেল",
    "Musculoskeletal Systems": "হাড়, জোড়া ও মাংসপেশির ওষুধ", "Respiratory System": "শ্বাসতন্ত্র, কাশি ও হাঁপানির ওষুধ",
    "Allergy & Immune System": "অ্যালার্জি ও রোগ প্রতিরোধ", "Eye Preparations": "চোখের ওষুধ",
    "Bone Formation & Disorders": "হাড় গঠন ও ক্যালসিয়াম", "Cerebrovascular System": "মস্তিষ্কের রক্তসঞ্চালনের ওষুধ",
    "Genitourinary System": "কিডনি, মূত্রনালি ও প্রজননতন্ত্র", "Anemia & Other Blood Disorders": "রক্তস্বল্পতা ও রক্তের রোগ",
    "E.N.T Preparations": "নাক, কান ও গলার ওষুধ", "Chemotherapy & Immunosuppressants": "ক্যান্সার ও ইমিউনোসাপ্রেস্যান্ট",
    "Anesthetics & Neuromuscular Blocking": "অ্যানেসথেটিক ও ব্যথানাশক", "Analgesic & Antipyretic": "ব্যথা ও জ্বরের ওষুধ",
    # খাদ্য
    "Snacks & Beverages": "স্ন্যাকস ও পানীয়", "Cooking & Baking": "রান্না ও বেকিং", "Breakfast, Diet & Nutrition": "নাশতা, ডায়েট ও পুষ্টি",
    "Dairy & Desserts": "দুগ্ধজাত ও ডেজার্ট", "Sauces & Pickles": "সস ও আচার",
    # হেলথকেয়ার
    "Medical Devices": "মেডিকেল যন্ত্র", "Surgical & Mobility Aids": "সার্জিক্যাল ও চলাফেরার সহায়ক", "First Aid": "প্রাথমিক চিকিৎসা",
    "Elderly Care": "বয়স্কদের যত্ন", "Health Hygiene Products": "স্বাস্থ্যবিধি পণ্য", "Sleep Aids & Wellness": "ঘুম ও সুস্থতা",
    # সেক্সুয়াল ওয়েলনেস
    "Condoms": "কনডম", "Lubricants & Gels": "লুব্রিকেন্ট ও জেল", "Wellness Supplements": "ওয়েলনেস সাপ্লিমেন্ট",
    "Vitality Boosters": "শক্তিবর্ধক", "Contraceptive & Pregnancy Test Kits": "জন্মনিয়ন্ত্রণ ও প্রেগন্যান্সি টেস্ট",
    "Combo Deals": "কম্বো অফার", "Accessories & Others": "অ্যাকসেসরিজ ও অন্যান্য", "Delay Sprays": "ডিলে স্প্রে",
    # বিউটি
    "Skincare": "ত্বকের যত্ন", "Personal Care": "পার্সোনাল কেয়ার", "Haircare": "চুলের যত্ন", "Makeup": "মেকআপ",
    "Fragrance & Perfume": "সুগন্ধি ও পারফিউম", "Men's Grooming": "পুরুষের গ্রুমিং", "Beauty Tools & Device": "বিউটি টুলস ও ডিভাইস",
    "Organic Beauty": "অর্গানিক বিউটি",
    # হোম কেয়ার
    "Household Cleaning & Laundry Essentials": "ঘর পরিষ্কার ও কাপড় ধোয়া", "Pest Control": "পোকামাকড় দমন",
    "Home & Kitchen Accessories": "ঘর ও রান্নাঘরের জিনিস", "Electronic Accessories": "ইলেকট্রনিক অ্যাকসেসরিজ",
    "Napkins & Paper Products": "ন্যাপকিন ও টিস্যু", "Cleaning Accessories": "পরিষ্কারের সরঞ্জাম", "Rain Coats & Trenches": "রেইনকোট",
    "Religious Items": "ধর্মীয় সামগ্রী", "Iron & Garment Steamer": "ইস্ত্রি ও গার্মেন্ট স্টিমার", "Water Purifier Accessories": "পানি বিশুদ্ধকরণ সামগ্রী",
    # সাপ্লিমেন্ট
    "Vitamins and Mineral Supplements": "ভিটামিন ও মিনারেল সাপ্লিমেন্ট", "Multibiotin and Collagen": "বায়োটিন ও কোলাজেন",
    "Fitness Supplements": "ফিটনেস সাপ্লিমেন্ট", "Digestive Probiotic": "হজমের প্রোবায়োটিক", "Gym Supplements": "জিম সাপ্লিমেন্ট",
    "Personal Wellness": "ব্যক্তিগত সুস্থতা",
    # মা ও শিশু
    "Baby Personal Care": "শিশুর যত্ন", "Baby Feeding": "শিশুর খাবার ও ফিডিং", "Baby Diapers & Clothing": "ডায়াপার ও শিশুর পোশাক",
    "Baby Healthcare": "শিশুর স্বাস্থ্যসেবা", "Mother Care": "মায়ের যত্ন", "Baby Gifts & Toys": "শিশুর উপহার ও খেলনা",
    # হারবাল
    "Natural Care & Wellness": "প্রাকৃতিক যত্ন", "Health & Immunity Boosters": "স্বাস্থ্য ও রোগ প্রতিরোধ",
    "Digestive & Vitality Support": "হজম ও শক্তি", "Relaxation & Aromatherapy": "রিল্যাক্সেশন ও অ্যারোমাথেরাপি",
    # হোমিওপ্যাথি
    "Homeopathic Dilutions": "হোমিওপ্যাথিক ডাইলিউশন", "Ayurvedic": "আয়ুর্বেদিক", "Sexual & Reproductive Health": "যৌন ও প্রজনন স্বাস্থ্য",
    "Digestive & Gut Health": "হজম ও পেটের স্বাস্থ্য", "Anemia & Blood Disorders": "রক্তস্বল্পতা ও রক্তের রোগ",
    "Bone & Joint Health": "হাড় ও জোড়ার স্বাস্থ্য", "Diabetes & Blood Sugar Control": "ডায়াবেটিস ও রক্তে শর্করা",
    "Chronic Gastrointestinal Disorders": "দীর্ঘমেয়াদি পেটের সমস্যা", "Mental Health & Neurology": "মানসিক ও স্নায়ুর স্বাস্থ্য",
    "Heart & Blood Pressure Care": "হৃদরোগ ও রক্তচাপ", "General Health": "সাধারণ স্বাস্থ্য", "Fever & Flu": "জ্বর ও ফ্লু",
    "Skin & Dermatology": "ত্বক ও চর্মরোগ", "Tumor and Glandular Affections": "টিউমার ও গ্রন্থির সমস্যা",
    "Respiratory & Allergy Care": "শ্বাসতন্ত্র ও অ্যালার্জি", "Dental & Oral Care": "দাঁত ও মুখের যত্ন", "ENT & Eye Care": "নাক-কান-গলা ও চোখ",
    # পশুর ওষুধ
    "Nutritional Preparations": "পশুর পুষ্টি", "Anti-Infective Preparations": "পশুর অ্যান্টিবায়োটিক ও সংক্রমণরোধী",
    "Probiotics & Immunomodulators Preparations": "প্রোবায়োটিক ও রোগ প্রতিরোধ", "Feed Additives & Premix Preparations": "ফিড অ্যাডিটিভ ও প্রিমিক্স",
    "Anti-Inflammatory Preparations": "প্রদাহরোধী", "Anti-Allergy Preparations": "অ্যালার্জিরোধী",
    "Disinfectant & Sanitizer": "জীবাণুনাশক ও স্যানিটাইজার", "Gastrointestinal Preparations": "পশুর হজমের ওষুধ",
    "Antipyretic/Analgesic Preparations": "জ্বর ও ব্যথার ওষুধ",
    # পোষা প্রাণী
    "Pet Food": "পোষা প্রাণীর খাবার", "Pet Grooming & Hygiene": "গ্রুমিং ও পরিচ্ছন্নতা", "Pet Accessories": "পোষা প্রাণীর অ্যাকসেসরিজ",
    "Pet Supplement & Nutrition": "সাপ্লিমেন্ট ও পুষ্টি", "Pet Toys": "পোষা প্রাণীর খেলনা",
}
STORES = {"arogga": {"name": "Arogga", "site": "https://www.arogga.com/"},
          "medeasy": {"name": "MedEasy", "site": "https://medeasy.health/"},
          "epharma": {"name": "ePharma", "site": "https://epharma.com.bd/"}}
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


DISPLAY_STORE = "arogga"  # দোকান মেলানো (তুলনা) তৈরি না হওয়া পর্যন্ত পাতা এই দোকানের তালিকা থেকে
STALE_DAYS = 3    # এত দিন পড়া না গেলে "স্টকে আছে" ধরা হয় না
OUT_KEEP = 7      # সদ্য স্টক শেষ: শেষবার স্টকে থাকার পর এত দিন পুরো পাতা ("স্টকে নেই" লেখা) — সাইটের নিয়ম


def load(root):
    d = root / "data/med" / DISPLAY_STORE
    rows = []
    f = d / "current.jsonl.gz"
    if f.exists():
        with gzip.open(f, "rt") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
    meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else {}
    if rows and not meta.get("date"):
        meta["date"] = max(r.get("last_seen") or "" for r in rows)
    return rows, meta


def _days(a, b):
    from datetime import date as _d
    try:
        return (_d.fromisoformat(a) - _d.fromisoformat(b)).days
    except Exception:
        return 9999


def prep(rows, today=""):
    """দোকানের রেকর্ড → আমাদের প্রোডাক্ট (slug ধরে এক পাতা)।"""
    by_slug = defaultdict(list)
    for r in rows:
        if not r.get("name") or not r.get("url"):
            continue
        by_slug[r["url"].rstrip("/").rsplit("/", 1)[-1]].append(r)
    items = []
    for slug, rs in by_slug.items():
        rs.sort(key=lambda r: (not r.get("in_stock"), not (r.get("price") or 0) > 0, r.get("price") or 1e12, str(r["id"])))
        r = rs[0]
        cp = r.get("category_path") or ["Other"]
        price = r.get("price") if (r.get("price") or 0) > 0 else None
        n = r.get("per") or 1
        unit = (r.get("form") or "").strip()
        mrp = r.get("mrp") if (r.get("mrp") or 0) > 0 else None
        fresh = _days(today, r.get("last_seen") or "") <= STALE_DAYS if today else True
        last_in = max((x.get("last_in") or "" for x in rs), default="") or None
        inn = bool(r.get("in_stock")) and price is not None and fresh
        items.append({
            "slug": slug, "name": " ".join(r["name"].split()), "company": (r.get("company") or "").strip(),
            "generic": (r.get("generic") or "").strip(), "strength": (r.get("strength") or "").strip(),
            "form": unit[:1].upper() + unit[1:] if unit else "", "pack": (r.get("pack") or "").strip(),
            "mrp": mrp, "price": price, "disc": round((mrp - price) / mrp * 100) if mrp and price and mrp > price else 0,
            "rx": bool(r.get("rx")), "img": r.get("image") or "",
            "in": inn, "url": r["url"], "store": r.get("store") or DISPLAY_STORE,
            "cat": cp[0], "sub": cp[1] if len(cp) > 1 else "", "path": cp,
            "per": n if n >= 1 and r.get("per") else None, "unit_price": round(price / n, 2) if price and n > 1 else price,
            "last_in": last_in, "aid": str(r["id"]), "_r": r, "src_store": r.get("store") or DISPLAY_STORE, "src_url": r["url"],
            "recent_out": (not inn) and bool(last_in) and today and _days(today, last_in) <= OUT_KEEP,
            "stub": (not inn) and bool(last_in) and not (today and _days(today, last_in) <= OUT_KEEP),
        })
    return items


def _store_only(root, items, today):
    """শুধু MedEasy বা ePharma-য় আছে, Arogga-য় একেবারেই নেই — এমন ওষুধের পাতা।
    শুধু ওষুধ (জেনেরিক জানা, আমাদের তালিকায় সেই জেনেরিক আছে), স্টকে আছে; Arogga-য় একই কোম্পানি+ব্র্যান্ড+ধরন
    থাকলে (মেলেনি এমন হলেও) নতুন পাতা নয় — একই প্রোডাক্টের দুই পাতা যাতে না হয়।"""
    from web import medmatch as MM
    matched = {(o["store"], o["id"]) for it in items for o in it.get("offers", [])}
    akeys = {MM.norm(it["_r"], "arogga")["key"] for it in items}
    slugs = {it["slug"] for it in items}
    gcat = defaultdict(Counter)
    gname_of = {}
    for it in items:
        if it["generic"] and it["cat"] == "Medicine":
            g = it["generic"].lower()
            gcat[g][(it["cat"], it["sub"], tuple(it["path"]))] += 1
            gname_of[g] = it["generic"]
    groups = {}
    for s in MM.OTHER:
        out = []
        for r in MM.load_store(root, s):
            g = (r.get("generic") or "").strip().lower()
            price = r.get("price") if (r.get("price") or 0) > 0 else None
            fresh = _days(today, r.get("last_seen") or "") <= STALE_DAYS if today else True
            if (s, str(r["id"])) in matched or not r.get("in_stock") or not price or not fresh or g not in gcat:
                continue
            nm = MM.norm(r, s)
            if not nm["key"][1] or nm["key"] in akeys:
                continue
            name = " ".join((r.get("name") or "").replace("|", " ").split())
            slug = slugify(name)
            if not name or slug in slugs:
                continue
            slugs.add(slug)
            akeys.add(nm["key"])  # MedEasy-র পরে ePharma-র একই প্রোডাক্ট আবার নতুন পাতা নয়
            cat, sub, path = gcat[g].most_common(1)[0][0]
            mrp = r.get("mrp") if (r.get("mrp") or 0) > 0 else None
            form = (r.get("form") or "").strip()
            out.append({"slug": slug, "name": name, "company": (r.get("company") or "").strip(), "generic": gname_of[g],
                        "strength": (r.get("strength") or "").strip(), "form": form[:1].upper() + form[1:] if form else "",
                        "pack": (r.get("pack") or "").replace("Not Available", "").strip(), "mrp": mrp, "price": price,
                        "disc": round((mrp - price) / mrp * 100) if mrp and mrp > price else 0, "rx": bool(r.get("rx")),
                        "img": r.get("image") or "", "in": True, "url": r["url"], "store": s, "cat": cat, "sub": sub,
                        "path": list(path), "per": None, "unit_price": price, "last_in": r.get("last_in") or today,
                        "aid": str(r["id"]), "_r": r, "src_store": s, "src_url": r["url"], "recent_out": False, "stub": False})
        groups[s] = out
    return groups


HIST_MIN_DAYS = 14  # এর কম দিনের দামের রেকর্ড থাকলে চার্ট দেখানো হয় না


def _compare(root, items, today, base="arogga", others=None):
    """তিন দোকান মেলানো: প্রতিটা প্রোডাক্টে দোকানভেদে দাম (offers), সবচেয়ে কম দামের দোকান, দামের ধারা।"""
    from web import medmatch as MM
    m = MM.match(root, [it["_r"] for it in items], base, MM.OTHER if others is None else others)
    hist = {s: MM.history(root, s) for s in ("arogga",) + MM.OTHER}
    for it in items:
        recs = [(it["src_store"], it["_r"])] + list(m.get(it["aid"], {}).items())
        offs = []
        for s, r in recs:
            nm = MM.norm(r, s)
            price = r.get("price") if (r.get("price") or 0) > 0 else None
            fresh = _days(today, r.get("last_seen") or "") <= STALE_DAYS if today else True
            offs.append({"store": s, "price": price, "mrp": r.get("mrp") if (r.get("mrp") or 0) > 0 else None,
                         "n": nm["n"], "pack": (r.get("pack") or "").replace("Not Available", "").strip(),
                         "in": bool(r.get("in_stock")) and price is not None and fresh, "url": r["url"], "id": str(r["id"]),
                         "first": r.get("first_seen") or ""})
        # মেলানোর সময় প্রতি পিসের MRP মিলেছে (প্যাকের সংখ্যা অজানা হলে ১ ধরে), তাই তুলনাও একই হিসাবে
        piece = MM._form(it["form"], it["name"]) in ("tablet", "capsule", "powder", "suppository") or any((o["n"] or 1) > 1 for o in offs)
        for o in offs:
            o["k"] = (o["n"] or 1) if piece else 1
            o["unit"] = round(o["price"] / o["k"], 2) if o["price"] else None
        # নিজের দোকানের দামের চেয়ে ৩০%-এর বেশি ফারাক হলে সম্ভবত প্যাক বা পণ্য আলাদা — তুলনায় দেখানো হয় না
        ref = offs[0]["unit"]
        if ref:
            offs = offs[:1] + [o for o in offs[1:] if not o["unit"] or abs(o["unit"] - ref) <= 0.30 * ref]
        offs.sort(key=lambda o: (not o["in"], o["unit"] if o["unit"] is not None else 1e12, o["store"] != it["src_store"]))
        live = [o for o in offs if o["in"]]
        it["offers"], it["piece"], it["n_in"] = offs, piece, len(live)
        it["cmp"] = None
        if live:
            b = live[0]
            it.update(price=b["price"], store=b["store"], url=b["url"], mrp=b["mrp"],
                      per=b["k"] if piece and b["k"] > 1 else None, unit_price=b["unit"],
                      disc=round((b["mrp"] - b["price"]) / b["mrp"] * 100) if b["mrp"] and b["mrp"] > b["price"] else 0)
            it["in"], it["recent_out"], it["stub"] = True, False, False
            if len(live) > 1:
                hi = live[-1]
                it["cmp"] = {"lo": b, "hi": hi, "diff": round(hi["unit"] - b["unit"], 2),
                             "pct": round((hi["unit"] - b["unit"]) / hi["unit"] * 100) if hi["unit"] else 0}
        # দামের ধারা: প্রতিদিন স্টকে থাকা দোকানগুলোর সবচেয়ে কম দাম (প্রতি পিস বা প্যাক)
        per_store = {}
        for o in offs:
            h = hist[o["store"]].get(o["id"], [])
            ch = [(d, (p / o["k"]) if (p and inn) else 0) for d, p, inn in h]
            if not ch and o["in"] and o["first"]:
                ch = [(o["first"], o["unit"])]
            if ch:
                per_store[o["store"]] = ch
        it["hist"] = per_store


COMPANY_MIN = 5  # এর কম স্টকে থাকা প্রোডাক্টের কোম্পানির পাতা হয় না (পাতলা পাতা এড়াতে)
_CO_SUFFIX = re.compile(r"[\s,.]*\b(ltd|limited|plc|pvt|private|inc|co|company|bangladesh)\b\.?", re.I)
_IDX = {}


def co_slug(name):
    return slugify(_CO_SUFFIX.sub(" ", name)) if name else ""


def gkey(i):
    return (i["strength"].lower().replace(" ", ""), i["form"].lower())


def by_unit(l):
    return sorted(l, key=lambda i: (not i["in"], i["unit_price"] if i["unit_price"] is not None else 1e12, i["name"]))


def index(root):
    """সব পাতার জন্য একবার: প্রোডাক্ট, জেনেরিক দল, কোম্পানি।"""
    if root in _IDX:
        return _IDX[root]
    rows, meta = load(root)
    items = prep(rows, meta.get("date") or "") if rows else []
    flags = json.loads((root / "config/med.json").read_text()) if (root / "config/med.json").exists() else {}
    if flags.get("compare") and items:
        today = meta.get("date") or ""
        _compare(root, items, today)
        if flags.get("store_only", True):
            extra = _store_only(root, items, today)
            _compare(root, extra.get("medeasy", []), today, "medeasy", ("epharma",))
            _compare(root, extra.get("epharma", []), today, "epharma", ())
            for l in extra.values():
                items.extend(l)
    for it in items:
        it["page"] = it["in"] or bool(it["recent_out"])
        it["cslug"], it["sslug"] = slugify(it["cat"]), slugify(it["sub"]) if it["sub"] else ""
        it["gslug"] = slugify(it["generic"]) if it["generic"] else ""
    gen = defaultdict(list)
    for it in items:
        if it["generic"]:
            gen[it["gslug"]].append(it)
    gen = {g: l for g, l in gen.items() if any(i["in"] for i in l)}
    gname = {g: Counter(i["generic"] for i in l).most_common(1)[0][0] for g, l in gen.items()}
    for it in items:
        if it["gslug"] not in gen:
            it["gslug"] = ""
    # সস্তা বিকল্প (একই জেনেরিক + শক্তি + ধরন, স্টকে আছে, প্রতি পিস/প্যাক কম দামে)
    for g, l in gen.items():
        grp = defaultdict(list)
        for i in l:
            grp[gkey(i)].append(i)
        for v in grp.values():
            v = by_unit(v)
            # অস্বাভাবিক কম দাম (গ্রুপের মাঝারি দামের ৩০%-এর নিচে) সম্ভবত দোকানের ভুল তথ্য — "কম দামের বিকল্প" হিসেবে দেখানো হয় না
            ups = sorted(x["unit_price"] for x in v if x["in"] and x["unit_price"])
            med_up = ups[len(ups) // 2] if ups else None
            for i in v:
                i["odd"] = bool(med_up and i["unit_price"] and i["unit_price"] < 0.3 * med_up)
            for i in v:
                i["same"] = [x for x in v if x is not i]
                i["cheaper"] = [x for x in i["same"] if x["in"] and not x["odd"] and x["unit_price"] is not None and i["unit_price"] is not None
                                and x["unit_price"] < i["unit_price"] - 0.004]
    for it in items:
        it.setdefault("same", [])
        it.setdefault("cheaper", [])
    _ml = root / "web/static/medlogos/meta.json"
    mlogos = json.loads(_ml.read_text()) if _ml.exists() else {}
    cfg_f = root / "config/med_companies.json"
    prof = json.loads(cfg_f.read_text()).get("companies", {}) if cfg_f.exists() else {}
    cos = defaultdict(list)
    for it in items:
        if it["in"] and it["company"]:
            cos[it["company"]].append(it)
    companies = {}
    for name, l in cos.items():
        if len(l) >= COMPANY_MIN and flags.get("company_pages", True):
            companies[name] = {"name": name, "slug": co_slug(name), "items": l, "info": prof.get(name, {}), "logo": mlogos.get(name, ""),
                               "pharma": sum(i["cat"] == "Medicine" for i in l) * 2 >= len(l)}
    # একই slug দুই নামে হলে বেশি প্রোডাক্টেরটা থাকে
    seen = {}
    for c in sorted(companies.values(), key=lambda c: -len(c["items"])):
        if c["slug"] in seen:
            del companies[c["name"]]
        else:
            seen[c["slug"]] = c["name"]
    for it in items:
        it["co_slug"] = companies[it["company"]]["slug"] if it["company"] in companies else ""
        it["co_logo"] = companies[it["company"]]["logo"] if it["company"] in companies else ""
    _IDX[root] = dict(flags=flags, items=items, live=[i for i in items if i["in"]], pages=[i for i in items if i["page"]], gen=gen, gname=gname, companies=companies, meta=meta)
    return _IDX[root]


# হোম পেজের ছোট অংশ: বেশি ব্র্যান্ডের জেনেরিক আর পরিচিত ব্র্যান্ডের সস্তা বিকল্পের উদাহরণ
HOME_BRANDS = ["napa-extend-tablet-665mg", "seclo-20-capsule-20mg", "sergel-20-capsule-20mg", "monas-10-tablet-10mg",
               "maxpro-20-capsule-20mg", "fexo-120-tablet-120mg", "napa-tablet-500mg"]


def home_summary(root):
    ix = index(root)
    if not ix["live"] or not ix["flags"].get("home_section", True):
        return None
    by = {i["slug"]: i for i in ix["live"]}
    ex = []
    for s in HOME_BRANDS:
        i = by.get(s)
        if i and i["cheaper"] and i["per"]:
            ex.append((i, i["cheaper"][0]))
        if len(ex) == 3:
            break
    gens = sorted(((ix["gname"][g], g, sum(x["in"] for x in l)) for g, l in ix["gen"].items()), key=lambda x: -x[2])[:10]
    return {"count": len(ix["live"]), "gens": gens, "ex": ex, "companies": sum(c["pharma"] for c in ix["companies"].values()),
            "generics": len(ix["gen"])}


def _spark(it, today):
    """দামের ধারার ছোট চার্ট — অন্তত HIST_MIN_DAYS দিনের রেকর্ড থাকলে।"""
    from web.build import daily_min
    from datetime import date as _d
    if not it.get("hist") or not today:
        return "", ""
    ser = daily_min(it["hist"], today)
    if len(ser) < 1 or _days(today, ser[0][0]) < HIST_MIN_DAYS:
        return "", bn_d(ser[0][0]) if ser else ""
    pts, cur, d = [], None, _d.fromisoformat(ser[0][0])
    ch = dict(ser)
    end = _d.fromisoformat(today)
    while d <= end:
        cur = ch.get(d.isoformat(), cur)
        pts.append(cur)
        d = d.fromordinal(d.toordinal() + 1)
    w, h, pad = 320, 90, 18
    lo, hi = min(pts), max(pts)
    if hi == lo:
        lo, hi = lo - 1, hi + 1
    xs = [pad + i * (w - 2 * pad) / max(1, len(pts) - 1) for i in range(len(pts))]
    ys = [h - pad - (v - lo) * (h - 2 * pad) / (hi - lo) for v in pts]
    f = lambda v: f"{round(v, 1):g}"
    line = " ".join(f"{f(x)},{f(y)}" for x, y in zip(xs, ys))
    svg = (f'<svg class="spark" viewBox="0 0 {w} {h}" role="img" aria-label="দামের ইতিহাস">'
           f'<polygon points="{f(xs[0])},{h - pad} {line} {f(xs[-1])},{h - pad}" fill="var(--best-soft)"/>'
           f'<polyline points="{line}" fill="none" stroke="var(--best)" stroke-width="2"/>'
           f'<text x="{pad}" y="12">{taka2(max(pts))}</text><text x="{pad}" y="{h - 3}">{taka2(min(pts))}</text></svg>')
    return svg, bn_d(ser[0][0])


def bn_d(ds):
    from web.build import bn_date
    return bn_date(ds)


def _bn(n):
    return str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


FORM_BN = {"tablet": "ট্যাবলেট", "capsule": "ক্যাপসুল", "syrup": "সিরাপ", "suspension": "সাসপেনশন", "injection": "ইনজেকশন",
           "cream": "ক্রিম", "ointment": "মলম", "gel": "জেল", "eye/ear drops": "চোখ/কানের ড্রপ", "eye drops": "চোখের ড্রপ",
           "drops": "ড্রপ", "oral drops": "খাওয়ার ড্রপ", "powder for suspension": "সাসপেনশন বানানোর পাউডার", "inhaler": "ইনহেলার",
           "suppository": "সাপোজিটরি", "lotion": "লোশন", "solution": "দ্রবণ", "spray": "স্প্রে", "nasal spray": "নাকের স্প্রে",
           "sachet": "স্যাশে", "powder": "পাউডার", "infusion": "স্যালাইন/ইনফিউশন", "chewable tablet": "চিবিয়ে খাওয়ার ট্যাবলেট",
           "shampoo": "শ্যাম্পু", "soap": "সাবান", "mouthwash": "মাউথওয়াশ", "emulsion": "ইমালশন", "elixir": "ইলিক্সির"}


def _ptitle(it):
    """প্রোডাক্ট পাতার শিরোনাম ৬০ অক্ষরের মধ্যে (Google-এ কাটা না পড়ে)।"""
    tail = f" দাম | {taka2(it['price'])}" if it["in"] else " দাম"
    nm = it["name"]
    room = 60 - len(tail)
    if len(nm) > room:
        nm = nm[:room].rsplit(" ", 1)[0]
    return nm + tail


def _intro(it, same, cheaper, co_n):
    """পাতার পরিচিতি — শুধু আমাদের ডাটা থেকে (চিকিৎসা-দাবি বা ডোজ নয়)। বাক্যের গঠন প্রোডাক্টভেদে বদলায়।"""
    import zlib
    v = zlib.crc32(it["slug"].encode()) % 3
    nm, co, gen, st = it["name"], it["company"], it["generic"], it["strength"]
    at = lambda st_: STORES[st_]["name"] + "-তে"
    fbn = FORM_BN.get((it["form"] or "").lower(), it["form"])
    sub = SUB_BN.get(it["sub"], it["sub"]) or CAT_BN.get(it["cat"], it["cat"])
    out, facts = [], 0
    if it["cat"] == "Medicine" and gen:
        what = f"{gen}" + (f" {st}" if st else "") + (f" {fbn}" if fbn else "")
        out.append([f"{nm} হলো {co + '-এর তৈরি ' if co else ''}{what}।",
                    f"{co + ' বাজারজাত করে ' if co else ''}{nm}, যার মূল উপাদান (জেনেরিক) {gen}" + (f", শক্তি {st}" if st else "") + "।",
                    f"{nm} একটি {fbn or 'ওষুধ'}; জেনেরিক {gen}" + (f" {st}" if st else "") + (f", প্রস্তুতকারক {co}" if co else "") + "।"][v])
        facts += 1 + bool(co) + bool(st)
        if sub:
            out.append(f"ওষুধটি \"{sub}\" ভাগের।")
    else:
        out.append([f"{nm} একটি {sub} পণ্য" + (f", বাজারজাত করে {co}" if co else "") + "।",
                    f"{co + '-এর ' if co else ''}{nm} পাওয়া যায় আমাদের \"{sub}\" ভাগে।",
                    f"{sub} ভাগের এই পণ্যটি" + (f" {co}-এর" if co else "") + "।"][v])
        facts += 1 + bool(co)
    if it["pack"]:
        out.append(f"প্যাক: {it['pack']}।")
        facts += 1
    live = [o for o in it.get("offers", []) if o["in"]]
    if live:
        b = live[0]
        t = (f"আজ {_bn(len(live))}টি অনলাইন ফার্মেসিতে স্টকে আছে; সবচেয়ে কম দাম {at(b['store'])} {taka2(b['price'])}"
             if len(live) > 1 else f"আজ {at(b['store'])} দাম {taka2(b['price'])}")
        if it.get("per"):
            t += f" (প্রতি পিস {taka2(b['unit'])})"
        if b["mrp"] and b["mrp"] > b["price"]:
            t += f", যা MRP {taka2(b['mrp'])}-এর চেয়ে {taka2(round(b['mrp'] - b['price'], 2))} কম"
        out.append(t + "।")
        facts += 2
        c = it.get("cmp")
        if c and c["diff"] > 0:
            out.append(f"দোকানভেদে {'প্রতি পিসে ' if it.get('piece') else ''}দামের পার্থক্য {taka2(c['diff'])} ({_bn(c['pct'])}%)।")
    elif it.get("last_in"):
        out.append(f"এখন কোনো দোকানে স্টকে নেই; শেষবার স্টকে ছিল {bn_d(it['last_in'])}।")
    if same:
        t = f"একই জেনেরিক, শক্তি ও ধরনের আরও {_bn(len(same))}টি ব্র্যান্ড আছে"
        if cheaper:
            x = cheaper[0]
            t += f"; এর মধ্যে {_bn(len(cheaper))}টি কম দামে, সবচেয়ে কম {x['name']} ({x['company']}) {taka2(x['unit_price'])}{'/পিস' if it.get('per') else ''}"
        else:
            t += "; এদের মধ্যে এটির দাম সবচেয়ে কম বা সমান"
        out.append(t + "।")
        facts += 1
    if it["cat"] == "Medicine":
        out.append("দোকানের তালিকায় এটি প্রেসক্রিপশনের ওষুধ হিসেবে চিহ্নিত।" if it["rx"] else "দোকানের তালিকায় এটি প্রেসক্রিপশন ছাড়া বিক্রির ওষুধ হিসেবে আছে, তবুও ডাক্তারের পরামর্শ নিন।")
    if co and co_n > 1:
        out.append(f"{co}-এর মোট {_bn(co_n)}টি প্রোডাক্টের দাম দামতুলনায় আছে।")
    return " ".join(out) if facts >= 3 else ""


def _faq(it, same, cheaper):
    """প্রশ্নোত্তর — শুধু দাম, দোকান আর সাধারণ তথ্য; ডোজ বা চিকিৎসা-পরামর্শ নয়।"""
    nm, q = it["name"], []
    live = [o for o in it.get("offers", []) if o["in"]]
    unit = "প্রতি পিস" if it.get("per") else "প্যাক"
    if live:
        b = live[0]
        a = f"আজ সবচেয়ে কম দাম {taka2(b['price'])}, {STORES[b['store']]['name']}-এ"
        if it.get("per"):
            a += f" (প্রতি পিস {taka2(b['unit'])}, {_bn(b['k'])}টির প্যাক)"
        if b["mrp"] and b["mrp"] > b["price"]:
            a += f"; MRP {taka2(b['mrp'])}"
        a += f"। আমরা {_bn(len(it['offers']))}টি দোকানের দাম মিলিয়েছি, এখন {_bn(len(live))}টিতে স্টকে আছে।"
        q.append((f"{nm}-এর দাম কত?", a))
    if len(live) > 1:
        parts = [f"{STORES[o['store']]['name']} {taka2(o['unit'])}" for o in live]
        c = it["cmp"]
        a = f"{unit} দাম কম থেকে বেশি: " + ", ".join(parts) + "।"
        if c and c["diff"] > 0:
            a += f" সবচেয়ে কম আর সবচেয়ে বেশির পার্থক্য {taka2(c['diff'])} ({_bn(c['pct'])}%)।"
        a += " ডেলিভারি চার্জ দোকানভেদে আলাদা, কেনার আগে মিলিয়ে নিন।"
        q.append(("কোন দোকানে সবচেয়ে কম দামে পাওয়া যায়?", a))
    if it["generic"]:
        a = f"{nm}-এর জেনেরিক (মূল উপাদান) {it['generic']}"
        if it["strength"]:
            a += f", শক্তি {it['strength']}"
        a += f"; তৈরি করে {it['company']}।" if it["company"] else "।"
        if same:
            a += f" একই জেনেরিক, শক্তি ও ধরনের আরও {_bn(len(same))}টি ব্র্যান্ড আছে"
            a += f", যার {_bn(len(cheaper))}টি এর চেয়ে কম দামে।" if cheaper else "।"
            a += " ব্র্যান্ড বদলানোর আগে ডাক্তারের সাথে কথা বলুন।"
        q.append((f"{nm}-এর জেনেরিক কী?", a))
    if it["cat"] == "Medicine":
        q.append(("প্রেসক্রিপশন লাগে কি?",
                  ("হ্যাঁ, দোকানের তালিকায় এটি প্রেসক্রিপশনের ওষুধ হিসেবে চিহ্নিত। অনলাইনে কিনতে সাধারণত প্রেসক্রিপশনের ছবি দিতে হয়।"
                   if it["rx"] else "দোকানের তালিকায় এটি প্রেসক্রিপশনের ওষুধ হিসেবে চিহ্নিত নয়।")
                  + " তবুও ডাক্তারের পরামর্শ ছাড়া কোনো ওষুধ খাবেন না।"))
    return q


def build(env, common, write, DIST, SITE_URL, BASE, root, crumbs_ld, bn_date):
    ix = index(root)
    if not ix["items"]:
        return [], []
    env.filters["taka2"] = taka2
    env.filters["bn_year"] = lambda y: str(y).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    items, live, gen, gname, companies, meta = ix["items"], ix["live"], ix["gen"], ix["gname"], ix["companies"], ix["meta"]
    date = meta.get("date") or ""

    ctx = dict(med_date=bn_date(date) if date else "", med_stores=STORES, med_path=PATH)
    import os
    _gd_f = root / "config/med_generics.json"
    _gd_all = json.loads(_gd_f.read_text()).get("generics", {}) if _gd_f.exists() else {}
    _drafts = os.environ.get("MED_SHOW_DRAFTS") == "1"  # শুধু ডেমো বিল্ডে খসড়া দেখানোর জন্য
    _sc_f = root / "config/med_subcats.json"
    subinfo = json.loads(_sc_f.read_text()).get("subcats", {}) if _sc_f.exists() else {}
    import sys as _sys
    _sys.path.insert(0, str(root / "tools"))
    import med_check as _mc
    _bad = {g: e for g, d in _gd_all.items() if (e := _mc.check(d))}
    for g, e in _bad.items():
        print(f"ওষুধের লেখা বাদ ({g}): {'; '.join(e)}")
    gdesc = {g: d for g, d in _gd_all.items() if g not in _bad and (d.get("status") in ("approved", "published") or _drafts)}
    home = (f"{PATH}", "ওষুধ ও স্বাস্থ্যপণ্য")

    # ---- বিউটি পণ্যের ক্রেতা-গাইড (config/beauty_guides.json): নামের নিয়মে মিলিয়ে, দামের হিসাব আমাদের ডাটা থেকে
    _bg_f = root / "config/beauty_guides.json"
    bguides = json.loads(_bg_f.read_text()).get("guides", []) if _bg_f.exists() else []
    _bg_rx = [(g, re.compile(g["rx"], re.I)) for g in bguides]
    guide_of = {}
    for it in items:
        for g_, rx_ in _bg_rx:
                if it["cat"] in g_.get("cats", ["Beauty"]) and rx_.search(it["name"]):
                    guide_of[it["slug"]] = g_
                    break
    _SZ = re.compile(r"(\d+(?:\.\d+)?)\s*(ml|gm|grams?|g|ltr|l)\b", re.I)

    def size_of(name):
        m_ = _SZ.search(name)
        if not m_:
            return None, ""
        v_, u_ = float(m_.group(1)), m_.group(2).lower()
        if u_ in ("l", "ltr"):
            v_, u_ = v_ * 1000, "ml"
        u_ = "ml" if u_ == "ml" else "g"
        return (v_ if v_ >= 5 else None), u_

    for g_ in bguides:
        g_["href"] = f"{PATH}/guide/{g_['slug']}/"
    bg_items = defaultdict(list)
    for it in live:
        g_ = guide_of.get(it["slug"])
        if g_ and it.get("price") and it.get("page"):
            bg_items[g_["slug"]].append(it)

    def ldjson(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

    # ---- প্রোডাক্ট পাতা (স্টকে আছে, বা ৭ দিনের মধ্যে স্টক শেষ হয়েছে)
    from web.build import redirect_stub
    for it in items:
        if it["stub"] and not it["page"]:  # আগে পাতা ছিল, ৭ দিনের বেশি স্টকে নেই → ক্যাটাগরিতে পাঠানো
            out = DIST / PATH / it["slug"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(redirect_stub(f"{SITE_URL or BASE}/{PATH}/c/{it['cslug']}/", f"{it['name']} এখন স্টকে নেই।", "একই ধরনের প্রোডাক্ট দেখুন"))
    # ---- ভেতরের লিংকের জন্য: উপাদান → জেনেরিক, কোম্পানি → প্রোডাক্ট
    n_live_g = {g: sum(i["in"] for i in l) for g, l in gen.items()}
    ingr = defaultdict(set)
    for g in gen:
        for part in re.split(r"\s*\+\s*", gname[g].lower()):
            part = re.sub(r"\s*\(.*?\)|\[.*?\]", "", part).strip()
            if part:
                ingr[part].add(g)

    def related_gens(g, k=8):
        rel = set()
        for part in re.split(r"\s*\+\s*", gname[g].lower()):
            rel |= ingr.get(re.sub(r"\s*\(.*?\)|\[.*?\]", "", part).strip(), set())
        rel.discard(g)
        return [(gname[x], x, n_live_g[x]) for x in sorted(rel, key=lambda x: (-n_live_g[x], gname[x]))[:k]]

    live_subs = {(i["cslug"], i["sslug"]) for i in live}
    # একই ব্র্যান্ডের অন্য রূপ: একই কোম্পানি + নামের প্রথম শব্দ (শুধু ওষুধ)
    fam = defaultdict(list)
    for i in live:
        if i["cat"] == "Medicine" and i["co_slug"]:
            w = re.findall(r"[a-z]+", i["name"].lower())
            if w and len(w[0]) >= 3:
                fam[(i["co_slug"], w[0])].append(i)
    fam = {k: v for k, v in fam.items() if 2 <= len(v) <= 16}
    co_live = defaultdict(list)
    for i in live:
        if i["co_slug"]:
            co_live[i["company"]].append(i)

    for it in ix["pages"]:
        same, cheaper = it["same"], it["cheaper"]
        more_co = []
        if it["co_slug"]:
            pool = [x for x in co_live[it["company"]] if x is not it and x["gslug"] != it["gslug"]]
            pool.sort(key=lambda x: (x["sub"] != it["sub"], x["cat"] != it["cat"], x["name"].lower()))
            more_co = pool[:6]
        rel_g = related_gens(it["gslug"], 6) if it["gslug"] else []
        sibs, sib_brand = [], ""
        if it["cat"] == "Medicine" and it["co_slug"]:
            w = re.findall(r"[a-z]+", it["name"].lower())
            fk = (it["co_slug"], w[0]) if w else None
            if fk in fam:
                sibs = sorted((x for x in fam[fk] if x is not it), key=lambda x: (x["form"], x["name"].lower()))[:10]
                sib_brand = it["name"].split()[0]
        crumbs = [("হোম", ""), (home[1], f"{PATH}/"), (CAT_BN.get(it["cat"], it["cat"]), f"{PATH}/c/{it['cslug']}/")]
        if it["sub"] and (it["cslug"], it["sslug"]) in live_subs:
            crumbs.append((SUB_BN.get(it["sub"], it["sub"]), f"{PATH}/c/{it['cslug']}/{it['sslug']}/"))
        save = round(it["mrp"] - it["price"], 2) if it["mrp"] and it["price"] and it["mrp"] > it["price"] else 0
        desc = f"{it['name']}"
        if it["company"]:
            desc += f" ({it['company']})"
        if it.get("n_in", 0) > 1:
            desc += f" — {it['n_in']}টি দোকানে দাম মিলিয়ে সবচেয়ে কম {taka2(it['price'])}, {STORES[it['store']]['name']}-এ"
            if it["cmp"] and it["cmp"]["diff"] > 0:
                desc += f"; সবচেয়ে বেশির চেয়ে {it['cmp']['pct']}% কম"
        else:
            desc += f" — আজকের দাম {taka2(it['price'])}" if it["in"] else " — এখন স্টকে নেই"
            if save and it["in"]:
                desc += f", MRP {taka2(it['mrp'])} থেকে {taka2(save)} কম"
        desc += "।"
        if same:
            desc += f" একই জেনেরিক ও শক্তির আরও {len(same)}টি ব্র্যান্ডের দাম মিলিয়ে দেখুন।"
        if it["price"] is None:
            it["price"] = 0
        prod_ld = {"@context": "https://schema.org", "@type": "Product", "name": it["name"],
                   "url": f"{SITE_URL}/{PATH}/{it['slug']}/",
                   "offers": {"@type": "Offer", "price": f"{it['price']:.2f}", "priceCurrency": "BDT",
                              "availability": "https://schema.org/" + ("InStock" if it["in"] else "OutOfStock"), "url": f"{SITE_URL}/{PATH}/{it['slug']}/",
                              "seller": {"@type": "Organization", "name": STORES[it["store"]]["name"]}}}
        live_o = [o for o in it.get("offers", []) if o["in"]]
        if len(live_o) > 1:
            prod_ld["offers"] = [{"@type": "Offer", "price": f"{o['price']:.2f}", "priceCurrency": "BDT",
                                  "availability": "https://schema.org/InStock", "url": o["url"],
                                  "seller": {"@type": "Organization", "name": STORES[o["store"]]["name"]}} for o in live_o]
        faq = _faq(it, same, cheaper) if it.get("offers") else []
        intro = _intro(it, same, cheaper, len(co_live.get(it["company"], [])))
        spark, hist_start = _spark(it, date) if it.get("offers") else ("", "")
        lds = []
        if faq:
            lds.append(ldjson({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q_, "acceptedAnswer": {"@type": "Answer", "text": a_}} for q_, a_ in faq]}))
        if it["img"]:
            prod_ld["image"] = it["img"]
        if it["company"]:
            prod_ld["brand"] = {"@type": "Brand", "name": it["company"]}
        write(f"{PATH}/{it['slug']}", "med_product.html", **ctx, m=it, tk_key=f"osudh-{it['cslug']}", tk_key2="osudh", same=same[:12], alts=same[:40], same_n=len(same), cheaper=cheaper,
              more_co=more_co, rel_g=rel_g, intro=intro, sibs=sibs, sib_brand=sib_brand, gd=gdesc.get(it["gslug"]) if it["cat"] == "Medicine" else None,
              sc=subinfo.get(it["sub"]), bg=guide_of.get(it["slug"]) if len(bg_items.get((guide_of.get(it["slug"]) or {}).get("slug"), [])) >= 5 else None, form_bn=FORM_BN.get((it["form"] or "").lower(), it["form"]), sub_bn=SUB_BN.get(it["sub"], it["sub"]), cat_bn=CAT_BN.get(it["cat"], it["cat"]), sub_ok=(it["cslug"], it["sslug"]) in live_subs, co_n=len(co_live.get(it["company"], [])),
              save=save, gname=gname.get(it["gslug"], ""), crumbs_l=crumbs,
              title=_ptitle(it), description=desc,
              canonical=f"{SITE_URL}/{PATH}/{it['slug']}/", og_type="product",
              crumbs=crumbs_ld(*[(n, p) for n, p in crumbs[1:]] + [(it["name"], f"{PATH}/{it['slug']}/")]),
              lds=[ldjson(prod_ld)] + lds, faq=faq, spark=spark, hist_start=hist_start, noads=True)

    # ---- জেনেরিক পাতা
    gens_list = []
    for g, l in gen.items():
        groups = defaultdict(list)
        for i in l:
            groups[gkey(i)].append(i)
        gl = sorted(((by_unit(v), v[0]) for v in groups.values()), key=lambda x: (-sum(i["in"] for i in x[0]), x[1]["strength"]))
        gl = [(f"{v0['strength']} {v0['form']}".strip() or "অন্যান্য", v) for v, v0 in gl]
        n_live = sum(i["in"] for i in l)
        lo = min((i["unit_price"] for i in l if i["in"] and i["unit_price"]), default=None)
        gens_list.append((gname[g], g, n_live, len({i["company"] for i in l})))
        name = gname[g]
        cos_g = defaultdict(list)
        for i in l:
            if i["in"] and i["company"]:
                cos_g[i["company"]].append(i)
        g_cos = sorted(((c, li[0]["co_slug"], len(li)) for c, li in cos_g.items()), key=lambda x: (-x[2], x[0].lower()))
        _gd = gdesc.get(g)
        _glds = []
        if _gd:
            _mw = {"@context": "https://schema.org", "@type": "MedicalWebPage", "name": f"{name} — ব্যবহার, পার্শ্বপ্রতিক্রিয়া ও সব ব্র্যান্ডের দাম",
                   "url": f"{SITE_URL}/{PATH}/generic/{g}/", "inLanguage": "bn", "audience": {"@type": "PeopleAudience", "audienceType": "রোগী ও সাধারণ ক্রেতা"},
                   "about": {"@type": "Drug", "name": name, **({"drugClass": {"@type": "DrugClass", "name": _gd["cls"]}} if _gd.get("cls") else {})},
                   "citation": _gd.get("sources", []), "publisher": {"@type": "Organization", "name": "দামতুলনা"}}
            if _gd.get("updated"):
                _mw["dateModified"] = _gd["updated"]
            if _gd.get("reviewed_by"):
                _rv = ix["flags"].get("reviewer") or {}
                _mw["reviewedBy"] = {"@type": "Person", "name": _gd["reviewed_by"], **({"alternateName": _rv["name_en"], "jobTitle": _rv["specialty"],
                                     "description": f"{_rv['degrees']}। {_rv['role']}", "url": f"{SITE_URL}/{PATH}/{_rv['slug']}/"} if _rv.get("name") == _gd["reviewed_by"] else {})}
                _mw["lastReviewed"] = _gd.get("reviewed_on") or _gd.get("updated")
            _glds.append(ldjson(_mw))
        write(f"{PATH}/generic/{g}", "med_list.html", **ctx, kind="generic", heading=f"{name} — সব ব্র্যান্ডের দাম", gd=_gd, lds=_glds,
              g_cos=g_cos, rel_g=related_gens(g), gname_cur=name,
              groups=gl, lead=(f"{name} জেনেরিকের {n_live}টি ব্র্যান্ড এখন স্টকে আছে, {len({i['company'] for i in l})}টি কোম্পানির। "
                               "একই শক্তি ও ধরনের ওষুধ পাশাপাশি সাজানো, প্রতি পিস/প্যাকের দাম কম থেকে বেশি। "
                               "ব্র্যান্ড বদলানোর আগে ডাক্তারের সাথে কথা বলুন।"),
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), ("জেনেরিক", f"{PATH}/generic/")],
              title=(f"{name[:40]} এর কাজ, পার্শ্বপ্রতিক্রিয়া ও দাম" if _gd else f"{name[:50]} — সব ব্র্যান্ডের দাম বাংলাদেশে"),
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

    # ---- ওষুধ তথ্যের নীতিমালা
    _ng = sum(1 for _ in gdesc)
    parts = [
        ("আমরা কী দিই", "<p>দামতুলনা বাংলাদেশের অনলাইন ফার্মেসিগুলোর (এখন Arogga, MedEasy ও ePharma) ওয়েবসাইটে দেখানো ওষুধ ও স্বাস্থ্যপণ্যের দাম পাশাপাশি দেখায়, যাতে আপনি একই ওষুধ কোথায় কম দামে পাওয়া যায় আর একই জেনেরিকের কোন ব্র্যান্ড সস্তা — তা জানতে পারেন। আমরা নিজেরা ওষুধ বিক্রি করি না।</p>"),
        ("ওষুধের তথ্য কোথা থেকে আসে", f"<p>জেনেরিকের বিবরণ (এখন {_ng}টি জেনেরিক) আমরা নিজের ভাষায় বাংলায় লিখি আন্তর্জাতিকভাবে নির্ভরযোগ্য সূত্র থেকে — যেমন যুক্তরাষ্ট্রের জাতীয় স্বাস্থ্য গ্রন্থাগারের MedlinePlus, যুক্তরাজ্যের NHS, ওষুধের অনুমোদিত লেবেল ও প্রস্তুতকারকের লিফলেট। প্রতিটি বিবরণের নিচে সূত্রের লিংক ও হালনাগাদের তারিখ থাকে। অন্য কোনো ওয়েবসাইটের লেখা আমরা কপি করি না।</p>"),
        ("আমরা কেন ডোজ লিখি না", "<p>কোন ওষুধ কতটা ও কতদিন খাবেন — তা রোগীর বয়স, ওজন, রোগ, কিডনি-লিভারের অবস্থা আর অন্য ওষুধের ওপর নির্ভর করে। ভুল মাত্রা বিপজ্জনক হতে পারে, তাই আমরা ইচ্ছা করে ডোজ লিখি না। মাত্রা ঠিক করবেন আপনার ডাক্তার। ডাক্তারের পরামর্শ ছাড়া কোনো ওষুধ খাবেন না বা ব্র্যান্ড বদলাবেন না।</p>"),
        ("যাচাই ও মান নিয়ন্ত্রণ", f"<p>প্রতিটি বিবরণ প্রকাশের আগে স্বয়ংক্রিয়ভাবে পরীক্ষা করা হয় — লেখায় ভুল করে ডোজের সংখ্যা এলে বা এক অংশের সাথে আরেক অংশের কথা না মিললে সেই লেখা সাইটে যায় না। এরপর আমাদের সহযোগী চিকিৎসক <a href=\"{BASE}/{PATH}/jachaikari/\">অধ্যাপক ডা. মোঃ আব্দুস সালাম</a> (মেডিসিন বিশেষজ্ঞ) বিবরণগুলো পড়ে যাচাই করেন; প্রতিটি বিবরণের নিচে যাচাইকারীর নাম ও তারিখ থাকে। এখানকার তথ্য সাধারণ জানার জন্য — চিকিৎসা-পরামর্শের বিকল্প নয়।</p>"),
        ("দাম ও স্টক", "<p>দাম ও স্টক দোকানগুলোর ওয়েবসাইটে দেখানো তথ্য অনুযায়ী নিয়মিত হালনাগাদ হয়। ডেলিভারি চার্জ, কুপন ও ছাড় দোকানভেদে আলাদা, তাই অর্ডারের আগে দোকানে মোট দাম দেখে নিন। একই ওষুধ মেলানোর সময় কোম্পানি, ব্র্যান্ড, ধরন, শক্তি ও MRP মিলিয়ে দেখা হয়; নিশ্চিত না হলে তুলনা দেখানো হয় না।</p>"),
        ("ভুল পেলে জানান", f"<p>কোনো তথ্য বা দাম ভুল মনে হলে আমাদের <a href=\"{BASE}/about/\">যোগাযোগ পাতা</a> বা ফেসবুক পেজে জানান — যাচাই করে দ্রুত ঠিক করা হবে।</p>"),
    ]
    write(f"{PATH}/niti", "med_page.html", **ctx, heading="ওষুধ তথ্যের নীতিমালা",
          lead="দামতুলনায় ওষুধের দাম ও তথ্য কীভাবে আসে, কীভাবে লেখা ও যাচাই হয়, আর কেন আমরা ডোজ লিখি না।", parts=parts,
          crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title="ওষুধ তথ্যের নীতিমালা | দামতুলনা",
          description="দামতুলনায় ওষুধের তথ্য কোথা থেকে আসে, কীভাবে নিজের ভাষায় লেখা ও যাচাই হয়, কেন ডোজ লেখা হয় না, আর ভুল পেলে কীভাবে জানাবেন।",
          canonical=f"{SITE_URL}/{PATH}/niti/", crumbs=crumbs_ld((home[1], f"{PATH}/"), ("ওষুধ তথ্যের নীতিমালা", f"{PATH}/niti/")), noads=True)

    # ---- যাচাইকারী চিকিৎসকের পরিচিতি
    _rv = ix["flags"].get("reviewer") or {}
    if _rv.get("name"):
        _nrv = sum(1 for v in gdesc.values() if v.get("reviewed_by") == _rv["name"])
        rparts = [
            ("পরিচিতি", f"<p><strong>{_rv['name']}</strong> ({_rv['name_en']})<br>{_rv['degrees']}<br>{_rv['specialty']}<br>{_rv['role']}<br>{_rv['exp']}</p>"),
            ("দামতুলনায় তাঁর ভূমিকা", f"<p>তিনি দামতুলনার সহযোগী চিকিৎসক। আমাদের লেখা জেনেরিক ওষুধের বিবরণ — কী কাজে ব্যবহার হয়, কারা খাবেন না, পার্শ্বপ্রতিক্রিয়া, অন্য ওষুধের সাথে প্রতিক্রিয়া ও নিরাপত্তা-তথ্য — তিনি পড়ে চিকিৎসা-বিষয়ক নির্ভুলতা যাচাই করেন। এখন পর্যন্ত {_nrv}টি জেনেরিকের বিবরণ তাঁর যাচাই করা।</p>"),
            ("যা তিনি করেন না", f"<p>দামতুলনায় কোনো ওষুধের ডোজ লেখা হয় না, এবং এই সাইটের তথ্য ব্যক্তিগত চিকিৎসা-পরামর্শ নয়। ওষুধের দাম দোকানগুলোর ওয়েবসাইট থেকে আসে — দাম যাচাই তাঁর দায়িত্ব নয়। নিজের রোগের জন্য অবশ্যই ডাক্তার দেখান। <a href=\"{BASE}/{PATH}/niti/\">ওষুধ তথ্যের নীতিমালা</a> দেখুন।</p>"),
        ]
        _pld = ldjson({"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{SITE_URL}/{PATH}/{_rv['slug']}/", "inLanguage": "bn",
                       "mainEntity": {"@type": "Person", "name": _rv["name"], "alternateName": _rv["name_en"], "jobTitle": _rv["specialty"],
                                      "description": f"{_rv['degrees']}। {_rv['role']}", "knowsAbout": "Internal medicine"}})
        write(f"{PATH}/{_rv['slug']}", "med_page.html", **ctx, heading=f"যাচাইকারী চিকিৎসক: {_rv['name']}", lds=[_pld],
              lead=f"{_rv['degrees']} · {_rv['specialty']}", parts=rparts,
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title=f"{_rv['name']} — ওষুধ তথ্যের যাচাইকারী | দামতুলনা",
              description=f"{_rv['name']} ({_rv['degrees']}), {_rv['specialty']} — দামতুলনার ওষুধের বিবরণ যাচাই করেন।",
              canonical=f"{SITE_URL}/{PATH}/{_rv['slug']}/", crumbs=crumbs_ld((home[1], f"{PATH}/"), ("যাচাইকারী চিকিৎসক", f"{PATH}/{_rv['slug']}/")), noads=True)

    # ---- ক্যাটাগরি পাতা (ইলেকট্রনিক্সের মতো: কার্ড, সারাংশ, সাশ্রয়, দামের তালিকা)
    from markupsafe import Markup
    _sp = root / "web/static/cat-icons.svg"
    import zlib
    _icv = format(zlib.crc32(_sp.read_bytes()) if _sp.exists() else 0, "x")[:6]

    def micon(name, k):
        return Markup(f'<svg class="ci k{k % 12}" aria-hidden="true"><use href="{BASE}/static/cat-icons.svg?v={_icv}#i-{name}"/></svg>')

    def poss(w):  # বাংলা ষষ্ঠী: ওষুধ → ওষুধের, হোমিওপ্যাথি → হোমিওপ্যাথির
        return w + ("র" if w and w[-1] in "ািীুূৃেৈোৌআইঈউঊএঐওঔ" else ("ের" if w and "\u0980" <= w[-1] <= "\u09ff" else "-এর"))

    def bnn(n):
        return f"{n:,}".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))

    def order(l):  # বেশি দোকানে আছে আগে, তারপর নাম
        return sorted(l, key=lambda i: (-(i.get("n_in") or 1), i["name"].lower()))

    def card(name_bn, name_en, href, l, icon, k):
        pr = [i["price"] for i in l if i["price"]]
        return {"bn": name_bn, "en": name_en if name_en != name_bn else "", "href": href, "count": len(l),
                "min": min(pr) if pr else None, "multi": sum((i.get("n_in") or 1) > 1 for i in l), "icon": micon(icon, k)}

    def deals_of(l, k=8):
        d = [i for i in l if i.get("cmp") and i["cmp"]["diff"] > 0 and i["cmp"]["pct"] >= 3]
        d.sort(key=lambda i: (-i["n_in"], -i["cmp"]["pct"], i["name"]))
        return d[:k]

    def summary(label, l):
        pr = sorted(i["price"] for i in l if i["price"])
        if not pr:
            return ""
        t = f"আজ {bn_date(date)} তারিখে {poss(label)} {bnn(len(l))}টি প্রোডাক্ট স্টকে আছে; দাম {taka2(pr[0])} থেকে {taka2(pr[-1])}"
        if len(pr) >= 5:
            t += f", মাঝামাঝি প্রায় {taka2(pr[len(pr) // 2])}"
        t += "।"
        top = [c for c, _ in Counter(i["company"] for i in l if i["company"]).most_common(3)]
        if top:
            t += f" সবচেয়ে বেশি প্রোডাক্ট {', '.join(top)}-এর।"
        mc = sum((i.get("n_in") or 1) > 1 for i in l)
        if mc:
            t += f" {bnn(mc)}টির দাম একাধিক দোকানে মিলিয়ে দেখা যায়।"
        return t

    def item_ld(name, chunk, start):
        return ldjson({"@context": "https://schema.org", "@type": "ItemList", "name": name, "itemListElement": [
            {"@type": "ListItem", "position": start + k + 1, "name": i["name"], "url": f"{SITE_URL or BASE}/{PATH}/{i['slug']}/"}
            for k, i in enumerate(chunk[:30])]})

    # ---- বিউটির ক্রেতা-গাইড পাতা (/osudh/guide/<slug>/)
    bn_d = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
    guide_cards = []
    for g_ in bguides:
        l_ = bg_items.get(g_["slug"], [])
        if len(l_) < 5:
            continue
        prices = sorted(i["price"] for i in l_)
        q_ = lambda f: prices[min(len(prices) - 1, int(f * (len(prices) - 1)))]
        sized = []
        _min_spf = g_.get("min_spf")
        for i in l_:
            v_, u_ = size_of(i["name"])
            if re.search(r"combo|\+|buy \d|\bget \d|\bfree\b| & |\bx\s*\d|\d\s*x\b|pack of|\d+'?s\b", i["name"], re.I):
                v_ = None  # কম্বো/একাধিক পিস — নাম থেকে আকার নির্ভরযোগ্য নয়
            if v_ and _min_spf:
                _sp = re.search(r"spf\s*(\d+)", i["name"], re.I)
                if not _sp or int(_sp.group(1)) < _min_spf:
                    v_ = None
            if v_:
                sized.append((i["price"] / v_ * 100, u_, i))
        unit_ = Counter(u for _, u, _ in sized).most_common(1)[0][0] if sized else ""
        su_ = sorted((x for x in sized if x[1] == unit_), key=lambda x: x[0])
        per100 = su_[len(su_) // 2][0] if len(su_) >= 5 else None
        best_val = [(round(v), i) for v, _, i in su_[:6]] if len(su_) >= 5 else []
        brands = Counter(i["company"] for i in l_ if i["company"]).most_common(10)
        top = sorted(l_, key=lambda i: (-(i.get("n_in") or 1), i["name"].lower()))[:24]
        subs_ = Counter(i["sub"] for i in l_).most_common(1)
        cat_ = Counter(i["cat"] for i in l_).most_common(1)[0][0]
        g_["cat"], g_["cat_bn"] = cat_, CAT_BN.get(cat_, cat_)
        g_["n"], g_["href"] = len(l_), f"{PATH}/guide/{g_['slug']}/"
        stats = {"n": len(l_), "lo": prices[0], "q1": q_(.25), "med": q_(.5), "q3": q_(.75), "hi": prices[-1],
                 "per100": round(per100) if per100 else None, "unit": "১০০ মিলি" if unit_ == "ml" else "১০০ গ্রাম", "n_sized": len(su_)}
        guide_cards.append((g_, len(l_), q_(.5)))
        _gl = {"@context": "https://schema.org", "@type": "Article", "headline": f"{g_['bn']} কেনার গাইড",
               "inLanguage": "bn", "dateModified": date or None, "author": {"@type": "Organization", "name": "দামতুলনা"},
               "publisher": {"@type": "Organization", "name": "দামতুলনা"}, "url": f"{SITE_URL}/{g_['href']}"}
        if g_.get("sources"):
            _gl["citation"] = g_["sources"]
        write(f"{PATH}/guide/{g_['slug']}", "med_guide.html", **ctx, g=g_, st=stats, best_val=best_val, brands=brands, top=top,
              deals=deals_of(l_, 6), sub_bn=SUB_BN.get(subs_[0][0], "") if subs_ else "",
              sub_href=f"{PATH}/c/{slugify(cat_)}/{slugify(subs_[0][0])}/" if subs_ and subs_[0][0] else "",
              heading=f"{g_['bn']} কেনার গাইড", lds=[ldjson(_gl)],
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), ("ক্রেতা-গাইড", f"{PATH}/guide/")],
              title=f"{g_['bn']} কেনার গাইড — কী দেখে কিনবেন ও দাম | {g_['en']}",
              description=f"{g_['bn']} কেনার আগে কী দেখবেন: {g_['short']} এখন {len(l_)}টি পণ্যের দাম, মাঝামাঝি দাম ৳{q_(.5):,.0f}।".translate(bn_d),
              canonical=f"{SITE_URL}/{g_['href']}",
              crumbs=crumbs_ld((home[1], f"{PATH}/"), ("ক্রেতা-গাইড", f"{PATH}/guide/"), (g_["bn"], g_["href"])), noads=True)
    if guide_cards:
        write(f"{PATH}/guide", "med_guide.html", **ctx, g=None, gcards=guide_cards, heading="স্বাস্থ্য, বিউটি ও ঘরের পণ্যের ক্রেতা-গাইড",
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")],
              title="ক্রেতা-গাইড — সানস্ক্রিন, ডায়াপার, BP মেশিন, ডিটারজেন্ট কী দেখে কিনবেন | দামতুলনা",
              description=f"{len(guide_cards)}টি বিউটি, শিশু, স্বাস্থ্যসেবা, খাদ্য, ঘর ও পোষা প্রাণীর পণ্য কেনার গাইড — কী দেখে কিনবেন, সাধারণ ভুল আর আজকের দামের পরিসর।".translate(bn_d),
              canonical=f"{SITE_URL}/{PATH}/guide/", crumbs=crumbs_ld((home[1], f"{PATH}/"), ("ক্রেতা-গাইড", f"{PATH}/guide/")), noads=True)
    guides_by_sub = defaultdict(list)
    for g_, n_, _ in guide_cards:
        for sb_, k_ in Counter(i["sub"] for i in bg_items[g_["slug"]]).items():
            if k_ >= 5:
                guides_by_sub[sb_].append((k_, g_))
    guides_by_sub = {k: [g for _, g in sorted(v, key=lambda x: -x[0])] for k, v in guides_by_sub.items()}

    cats = defaultdict(lambda: defaultdict(list))
    for it in live:
        cats[it["cat"]][it["sub"]].append(it)
    cat_cards = []
    for ci, (c, subs) in enumerate(sorted(cats.items(), key=lambda x: -sum(len(v) for v in x[1].values()))):
        cs, cbn = slugify(c), CAT_BN.get(c, c)
        icon = CAT_ICON.get(c, "pill")
        all_c = [i for v in subs.values() for i in v]
        n_c = len(all_c)
        cat_cards.append(card(cbn, c, f"{PATH}/c/{cs}/", all_c, icon, ci))
        sub_cards = []
        for si, (sname, l) in enumerate(sorted(subs.items(), key=lambda x: -len(x[1]))):
            if not sname:
                continue
            ss, sbn = slugify(sname), SUB_BN.get(sname, sname)
            sub_cards.append(card(sbn, sname, f"{PATH}/c/{cs}/{ss}/", l, icon, ci + si + 1))
            l = order(l)
            pages = max(1, -(-len(l) // PER_PAGE))
            ptab = sorted((i for i in l if i["price"]), key=lambda i: (-(i.get("n_in") or 1), -len(i["same"]), i["name"]))[:15]
            for pg in range(1, pages + 1):
                chunk = l[(pg - 1) * PER_PAGE: pg * PER_PAGE]
                path = f"{PATH}/c/{cs}/{ss}" + (f"/{pg}" if pg > 1 else "")
                write(path, "med_list.html", **ctx, kind="products", heading=f"{poss(sbn)} দাম", heading_en=sname if sbn != sname else "",
                      hicon=micon(icon, ci + si + 1), plist=chunk, page=pg, pages=pages, pager_base=f"{PATH}/c/{cs}/{ss}/",
                      lead=f"{bnn(len(l))}টি প্রোডাক্ট এখন স্টকে আছে, {len(STORES)}টি দোকানের দাম মিলিয়ে।".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
                           + (f" পাতা {bnn(pg)}/{bnn(pages)}।" if pages > 1 else ""),
                      answer=summary(sbn, l) if pg == 1 else "", deals=deals_of(l, 6) if pg == 1 else [],
                      sc=subinfo.get(sname) if pg == 1 else None, sc_name=sbn, gchips=[g for g in guides_by_sub.get(sname, []) if g.get("cat") == c] if pg == 1 else [],
                      ptab=ptab if pg == 1 else [], ptab_title=f"{poss(sbn)} দামের তালিকা",
                      crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/")],
                      title=f"{sbn} দাম বাংলাদেশে | {sname} Price in BD" + (f" (পাতা {pg})" if pg > 1 else ""),
                      description=(summary(sbn, l) or f"{sbn}: {len(l)}টি প্রোডাক্টের আজকের দাম।") + (f" পাতা {bnn(pg)}/{bnn(pages)}।" if pg > 1 else ""),
                      canonical=f"{SITE_URL}/{path}/", lds=[item_ld(f"{poss(sbn)} দাম", chunk, (pg - 1) * PER_PAGE)] if chunk else [],
                      crumbs=crumbs_ld((home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/"), (sbn, f"{PATH}/c/{cs}/{ss}/")), noads=True)
        loose = order(subs.get("", []))
        write(f"{PATH}/c/{cs}", "med_list.html", **ctx, kind="cat", tk_key=f"osudh-{cs}", tk_key2="osudh", heading=f"{poss(cbn)} দাম", heading_en=c if cbn != c else "",
              gchips=[g for g, _, _ in guide_cards if c in g.get("cats", ["Beauty"])],
              hicon=micon(icon, ci), subs=sub_cards, cslug=cs, plist=loose[:PER_PAGE],
              lead=f"{bnn(n_c)}টি প্রোডাক্ট এখন স্টকে আছে, {bnn(len(sub_cards))}টি ভাগে।" if sub_cards else f"{bnn(n_c)}টি প্রোডাক্ট এখন স্টকে আছে।",
              answer=summary(cbn, all_c), deals=deals_of(all_c),
              crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title=f"{poss(cbn)} দাম বাংলাদেশে | {c} Price in BD",
              description=summary(cbn, all_c) or f"{cbn}: {n_c}টি প্রোডাক্টের আজকের দাম।",
              canonical=f"{SITE_URL}/{PATH}/c/{cs}/", crumbs=crumbs_ld((home[1], f"{PATH}/"), (cbn, f"{PATH}/c/{cs}/")), noads=True)
    top_gen = sorted(gens_list, key=lambda x: -x[2])[:40]
    meds = [i for i in live if i["cat"] == "Medicine"]
    write(PATH, "med_list.html", **ctx, kind="hub", tk_key="osudh", heading="ওষুধ ও স্বাস্থ্যপণ্যের দাম", hicon=micon("pill", 1), cats=cat_cards, top_gen=top_gen[:20],
          lead=(f"{bnn(len(live))}টি ওষুধ ও স্বাস্থ্যপণ্যের দাম, Arogga, MedEasy আর ePharma মিলিয়ে। "
                "একই ওষুধ কোন দোকানে কম, আর একই জেনেরিকের কোন ব্র্যান্ড কম দামে, এক জায়গায়।"),
          answer=summary("ওষুধ ও স্বাস্থ্যপণ্য", live), deals=deals_of(meds),
          crumbs_l=[("হোম", "")], title="ওষুধের দাম বাংলাদেশে | জেনেরিক অনুযায়ী সব ব্র্যান্ডের দাম",
          description="বাংলাদেশে ওষুধ ও স্বাস্থ্যপণ্যের আজকের দাম, তিন অনলাইন ফার্মেসি মিলিয়ে। একই জেনেরিকের সব ব্র্যান্ডের দাম পাশাপাশি দেখে কম দামেরটা বেছে নিন।",
          canonical=f"{SITE_URL}/{PATH}/", crumbs=crumbs_ld((home[1], f"{PATH}/")), noads=True)

    # ---- কোম্পানির প্রোফাইল
    SOC = [("website", "ওয়েবসাইট"), ("facebook", "ফেসবুক"), ("linkedin", "লিংকডইন"), ("youtube", "ইউটিউব"),
           ("instagram", "ইনস্টাগ্রাম"), ("twitter", "এক্স (টুইটার)")]
    co_rows = []
    for c in sorted(companies.values(), key=lambda c: -len(c["items"])):
        info, l = c["info"], sorted(c["items"], key=lambda i: i["name"].lower())
        gens_c = sorted({i["gslug"] for i in l if i["gslug"]})
        gc = Counter(i["gslug"] for i in l if i["gslug"])
        co_gens = [(gname[x], x, n) for x, n in sorted(gc.items(), key=lambda kv: (-kv[1], gname[kv[0]].lower()))[:60]]
        forms = Counter(i["form"] for i in l if i["form"]).most_common(8)
        alt = sorted((i for i in l if i["cheaper"] and i["per"]),
                     key=lambda i: -(i["unit_price"] - i["cheaper"][0]["unit_price"]) / i["unit_price"])[:8]
        pmin = min((i["price"] for i in l if i["price"]), default=None)
        pmax = max((i["price"] for i in l if i["price"]), default=None)
        kind = "ওষুধ কোম্পানি" if c["pharma"] else "ব্র্যান্ড"
        co_rows.append((c["name"], c["slug"], len(l), c["pharma"], bool(info.get("website_verified")), c["logo"]))
        stats = {"count": len(l), "gens": len(gens_c), "rx": sum(i["rx"] for i in l), "min": pmin, "max": pmax}
        facts = [(k, info[f]) for f, k in (("founded", "প্রতিষ্ঠা"), ("hq", "প্রধান কার্যালয়"), ("plants", "কারখানা"),
                                           ("listed", "শেয়ারবাজার"), ("exports", "রপ্তানি"), ("approvals", "বিদেশি অনুমোদন"),
                                           ("hotline", "হটলাইন")) if info.get(f)]
        links = [(k, lab, info[k]) for k, lab in SOC if info.get(k)]
        org = {"@context": "https://schema.org", "@type": "Organization", "name": c["name"],
               "url": f"{SITE_URL}/{PATH}/company/{c['slug']}/"}
        if info.get("founded"):
            org["foundingDate"] = str(info["founded"])
        if links:
            org["sameAs"] = [u for _, _, u in links]
        pages = max(1, -(-len(l) // PER_PAGE))
        short = info.get("short") or c["name"]
        for pg in range(1, pages + 1):
            path = f"{PATH}/company/{c['slug']}" + (f"/{pg}" if pg > 1 else "")
            write(path, "med_company.html", **ctx, c=c, info=info, kind=kind, co_gens=co_gens if pg == 1 else [], co_gens_n=len(gc), stats=stats, facts=facts, links=links, forms=forms,
                  alt=alt if pg == 1 else [], plist=l[(pg - 1) * PER_PAGE: pg * PER_PAGE], page=pg, pages=pages,
                  pager_base=f"{PATH}/company/{c['slug']}/", short=short,
                  crumbs_l=[("হোম", ""), (home[1], f"{PATH}/"), ("কোম্পানি", f"{PATH}/company/")],
                  title=f"{c['name']} — {'ওষুধের দাম, পরিচিতি' if c['pharma'] else 'প্রোডাক্টের দাম'}" + (f" (পাতা {pg})" if pg > 1 else ""),
                  description=(f"{c['name']}" + (f" ({info['founded']} সালে প্রতিষ্ঠিত)" if info.get("founded") else "") +
                               f": {len(l)}টি {'ওষুধ ও পণ্যের' if c['pharma'] else 'প্রোডাক্টের'} আজকের দাম, {len(gens_c)}টি জেনেরিক" +
                               (", ওয়েবসাইট ও সোশ্যাল মিডিয়া" if links else "") + "। একই ওষুধের কম দামের বিকল্পও দেখুন।"),
                  canonical=f"{SITE_URL}/{path}/",
                  crumbs=crumbs_ld((home[1], f"{PATH}/"), ("কোম্পানি", f"{PATH}/company/"), (c["name"], f"{PATH}/company/{c['slug']}/")),
                  lds=[ldjson(org)] if pg == 1 else [], noads=True)
    if companies:
      write(f"{PATH}/company", "med_list.html", **ctx, kind="companies", heading="ওষুধ কোম্পানি ও ব্র্যান্ড",
          co_pharma=[r for r in co_rows if r[3]], co_other=sorted((r for r in co_rows if not r[3]), key=lambda r: r[0].lower()),
          lead=f"{sum(r[3] for r in co_rows)}টি ওষুধ কোম্পানি আর {sum(not r[3] for r in co_rows)}টি স্বাস্থ্য ও বিউটি ব্র্যান্ড। ✓ চিহ্ন মানে কোম্পানির অফিসিয়াল ওয়েবসাইট আমরা যাচাই করেছি।".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
          crumbs_l=[("হোম", ""), (home[1], f"{PATH}/")], title="ওষুধ কোম্পানির তালিকা বাংলাদেশ | প্রোফাইল ও ওষুধের দাম",
          description="বাংলাদেশের ওষুধ কোম্পানিগুলোর প্রোফাইল — প্রতিষ্ঠা, কারখানা, ওয়েবসাইট, সোশ্যাল মিডিয়া আর প্রতিটা কোম্পানির ওষুধের আজকের দাম।",
          canonical=f"{SITE_URL}/{PATH}/company/", crumbs=crumbs_ld((home[1], f"{PATH}/"), ("কোম্পানি", f"{PATH}/company/")), noads=True)

    # খোঁজার জন্য: [ঠিকানা, নাম, ক্যাটাগরি, দাম, খোঁজার লেখা]
    search = [[f"/{PATH}/{i['slug']}/", i["name"], CAT_BN.get(i["cat"], i["cat"]), i["price"],
               f"{i['name']} {i['generic']} {i['company']}"] for i in sorted(live, key=lambda i: i["name"].lower())]
    return search, live
