"""ওষুধের দোকান যাচাই: robots, সাইটম্যাপে প্রোডাক্ট কত, একটা প্রোডাক্ট পাতায় মেশিনে পড়ার মতো দাম আছে কিনা।"""
import json, re, sys, time, gzip
import requests
UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
S = requests.Session(); S.headers["User-Agent"] = UA
SITES = [
  ("Arogga", "https://www.arogga.com", r"/product/\d+/"),
  ("MedEasy", "https://medeasy.health", r"/medicines/[^/]+$"),
  ("ePharma", "https://epharma.com.bd", r"/medicines/"),
  ("Lazz Pharma", "https://www.lazzpharma.com", r"/product/details/"),
  ("Osudpotro", "https://osudpotro.com", r"osudpotro\.com/[a-z0-9-]+$"),
  ("MedEx", "https://medex.com.bd", r"/brands/\d+/"),
  ("Doctor Bangladesh", "https://www.doctorbangladesh.com", r"."),
]
def get(u, **k):
    try:
        r = S.get(u, timeout=25, **k); return r
    except Exception as e:
        return e
def body(r):
    c = r.content
    if c[:2] == b"\x1f\x8b": c = gzip.decompress(c)
    return c.decode("utf-8", "ignore")
def sitemap_urls(u, depth=0, seen=None, limit=40):
    seen = seen if seen is not None else {"n": 0}
    out = []
    r = get(u)
    if isinstance(r, Exception) or r.status_code != 200: return out, f"{u} -> {getattr(r,'status_code',r)}"
    t = body(r); locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t)
    if "<sitemapindex" in t and depth < 2:
        for sub in locs[:limit]:
            seen["n"] += 1
            o, _ = sitemap_urls(sub, depth + 1, seen); out += o; time.sleep(0.3)
        return out, f"index {len(locs)} টা সাব-সাইটম্যাপ"
    return locs, "urlset"
def price_info(t):
    d = {}
    m = re.findall(r'property="product:price:amount"\s+content="([^"]+)"', t) or re.findall(r'content="([^"]+)"\s+property="product:price:amount"', t)
    if m: d["og_price"] = m[:2]
    for blk in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S):
        if '"offers"' in blk or '"price"' in blk:
            d["jsonld_price"] = re.findall(r'"(?:price|lowPrice)"\s*:\s*"?([\d.]+)', blk)[:3]; break
    if "__NEXT_DATA__" in t: d["next_data"] = True
    tk = re.findall(r"৳\s?([\d,]+(?:\.\d+)?)", t)
    if tk: d["taka_text"] = tk[:6]
    return d
rep = []
for name, base, pat in SITES:
    row = {"name": name}
    r = get(base + "/robots.txt"); row["robots"] = getattr(r, "status_code", str(r))
    r = get(base + "/"); row["home"] = getattr(r, "status_code", str(r))
    if not isinstance(r, Exception): row["home_cf"] = "cloudflare" in r.headers.get("server", "").lower() or "cf-ray" in r.headers
    urls, how = sitemap_urls(base + "/sitemap.xml"); row["sitemap"] = how; row["sitemap_urls"] = len(urls)
    prods = [u for u in urls if re.search(pat, u)]; row["product_urls"] = len(prods); row["sample"] = prods[:2]
    if prods:
        r = get(prods[len(prods)//3]); row["product_status"] = getattr(r, "status_code", str(r))
        if not isinstance(r, Exception) and r.status_code == 200: row["price"] = price_info(r.text); row["tested"] = prods[len(prods)//3]
    rep.append(row); print(json.dumps(row, ensure_ascii=False), flush=True); time.sleep(1)
