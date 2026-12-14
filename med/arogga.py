"""ওষুধের মূল তালিকা: Arogga-র প্রতিটা প্রোডাক্ট পাতা থেকে তথ্য আর দাম (robots.txt অনুমতি দেয়; অ্যাকাউন্ট পাতা ছোঁয়া হয় না)।

পড়া হয় শুধু তথ্য (ঘটনা): নাম, ধরন, শক্তি, জেনেরিক, কোম্পানি, প্যাক, বিক্রির দাম, MRP, ছাড়, স্টক, প্রেসক্রিপশন লাগে কিনা,
ক্যাটাগরি, ছবির ঠিকানা, বিকল্প ব্র্যান্ডের নাম। Arogga-র নিজের লেখা বিবরণ কপি হয় না — বিবরণ দামতুলনা নিজে লেখে।

ব্যবহার: python -m med.arogga --limit 300 --out data/med/arogga.jsonl [--part 0 --parts 4]"""
import argparse, gzip, html, json, random, re, sys, time
from pathlib import Path
import requests

UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
BASE = "https://www.arogga.com"
S = requests.Session(); S.headers["User-Agent"] = UA


def _body(r):
    c = r.content
    return (gzip.decompress(c) if c[:2] == b"\x1f\x8b" else c).decode("utf-8", "ignore")


def sitemap_products():
    out = []
    idx = _body(S.get(BASE + "/sitemap.xml", timeout=40))
    for sm in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", idx):
        try:
            t = _body(S.get(sm, timeout=60))
        except Exception:
            continue
        out += [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t) if re.search(r"/product/\d+/", u)]
        time.sleep(0.3)
    seen, uniq = set(), []
    for u in out:
        pid = re.search(r"/product/(\d+)/", u).group(1)
        if pid not in seen:
            seen.add(pid); uniq.append(u)
    return uniq


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except Exception:
        return None


def parse(u, t):
    lds = []
    for b in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: lds.append(json.loads(b))
        except Exception: pass
    prod = next((x for x in lds if x.get("@type") == "Product"), {})
    crumbs = next((x for x in lds if x.get("@type") == "BreadcrumbList"), {})
    off = prod.get("offers") or {}
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S)))
    d = {"id": int(re.search(r"/product/(\d+)/", u).group(1)), "url": u, "name": prod.get("name"),
         "company": (prod.get("brand") or {}).get("name"), "image": prod.get("image"),
         "price": num(off.get("price")), "in_stock": "InStock" in str(off.get("availability", "")),
         "category_path": [i.get("name") for i in crumbs.get("itemListElement", [])[1:-1]]}
    # মূল অংশ: "<ধরন> -(<শক্তি>) <কোম্পানি> Generic: <জেনেরিক> Stock: <...> <প্যাক> ৳<দাম> ৳<MRP> <ছাড়> % OFF"
    m = re.search(r"নিশ্চিত থাকতে পারেন৷.*?সংগ্রহ করে।\s*(.*?)(?:Add To Cart|Notify|Out Of Stock|$)", txt) or re.search(r"(?:viewed this|অর্ডার করা যাবে)(.*?)(?:Add To Cart|$)", txt)
    core = m.group(1) if m else txt[:2000]
    fm = re.search(r"^\s*([A-Za-z][A-Za-z &/().-]{1,40}?)\s*-\s*\(([^)]*)\)", core)
    if fm: d["form"], d["strength"] = fm.group(1).strip(), fm.group(2).strip() or None
    g = re.search(r"Generic:\s*(.*?)\s+Stock:", core)
    if g: d["generic"] = g.group(1).strip()
    st = re.search(r"Stock:\s*(\w[\w ]*?)\s+(?=\d|[A-Z])", core)
    if st: d["stock_text"] = st.group(1)
    pk = re.search(r"Stock:\s*\w[\w ]*?\s+(.*?)\s+৳\s*([\d,.]+)(?:\s+৳\s*([\d,.]+))?(?:\s+(\d+(?:\.\d+)?)\s*%\s*OFF)?", core)
    if pk:
        d["pack"] = pk.group(1).strip(); d["page_price"] = num(pk.group(2)); d["mrp"] = num(pk.group(3)) or num(pk.group(2))
        d["discount_pct"] = num(pk.group(4))
    d["rx"] = "requires a prescription" in txt
    d["has_about"] = "About this item" in txt
    alts = re.findall(r"([A-Z][^৳]{1,60}?) By ([^৳]{2,70}?) ৳ ([\d.,]+) / (\w+)", txt.split("Alternative Brands", 1)[1] if "Alternative Brands" in txt else "")
    seenalt = set(); d["alternatives"] = []
    for a in alts:
        k = (a[0].strip(), a[1].strip())
        if k not in seenalt:
            seenalt.add(k); d["alternatives"].append({"name": k[0].replace("Sort By: ", ""), "company": k[1], "unit_price": num(a[2]), "unit": a[3]})
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--out", default="data/med/arogga.jsonl")
    ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--sample", action="store_true"); ap.add_argument("--delay", type=float, default=1.0)
    a = ap.parse_args()
    urls = sitemap_products()
    print("সাইটম্যাপে প্রোডাক্ট:", len(urls), flush=True)
    urls = [u for i, u in enumerate(urls) if i % a.parts == a.part]
    if a.sample:
        random.seed(7); random.shuffle(urls)
    if a.limit: urls = urls[:a.limit]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    ok = bad = 0
    with open(a.out, "w") as f:
        for u in urls:
            try:
                r = S.get(u, timeout=40)
                if r.status_code != 200:
                    bad += 1; print("HTTP", r.status_code, u, flush=True); time.sleep(a.delay * 3); continue
                f.write(json.dumps(parse(u, r.text), ensure_ascii=False) + "\n"); ok += 1
            except Exception as e:
                bad += 1; print("ERR", u, e, flush=True)
            time.sleep(a.delay)
    print(f"শেষ: {ok} ঠিক, {bad} সমস্যা", flush=True)


if __name__ == "__main__":
    main()
