"""নমুনা: কয়েকটা ওষুধের দাম Arogga/MedEasy/ePharma/MedEx থেকে (শুধু ডেমো)।"""
import json, re, sys, time, gzip, html
import requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
WANT = [r"sergel-20", r"napa-extend", r"seclo-20", r"comet-500", r"bislol-5|bisocor-5|concor-5"]
def body(r):
    c = r.content
    return (gzip.decompress(c) if c[:2] == b"\x1f\x8b" else c).decode("utf-8", "ignore")
def sm(u, d=0):
    try: t = body(S.get(u, timeout=30))
    except Exception: return []
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t)
    if "<sitemapindex" in t and d < 2:
        out = []
        for s in locs: out += sm(s, d + 1); time.sleep(0.2)
        return out
    return locs
def page(u):
    r = S.get(u, timeout=30); t = r.text
    lds = []
    for b in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: lds.append(json.loads(b))
        except Exception: pass
    og = dict(re.findall(r'<meta[^>]+property="((?:og|product):[a-z:_]+)"[^>]+content="([^"]*)"', t))
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S)))
    snip = [txt[max(0, m.start()-120):m.start()+160] for m in re.finditer(r"MRP|৳", txt)][:6]
    return {"url": u, "status": r.status_code, "ld": lds, "og": og, "snip": snip}
for name, smap, pat in [("Arogga", "https://www.arogga.com/sitemap.xml", r"/product/\d+/"),
                        ("MedEasy", "https://medeasy.health/sitemap.xml", r"medeasy\.health/medicines/"),
                        ("ePharma", "https://epharma.com.bd/sitemap.xml", r"/en/medicines/[^/]+/[^/]+$")]:
    urls = [u for u in sm(smap) if re.search(pat, u)]
    for w in WANT:
        hits = [u for u in urls if re.search(w, u)][:4]
        for u in hits:
            try: print("ROW", json.dumps({"store": name, "want": w, **page(u)}, ensure_ascii=False)[:3000], flush=True)
            except Exception as e: print("ERR", name, u, e)
            time.sleep(0.7)
for q in ["sergel", "napa extend", "seclo", "comet", "bisocor"]:
    try:
        r = S.get("https://medex.com.bd/search", params={"search": q}, timeout=30)
        links = list(dict.fromkeys(re.findall(r'https://medex\.com\.bd/brands/\d+/[a-z0-9-]+', r.text)))[:4]
        for u in links:
            print("MEDEX", json.dumps(page(u), ensure_ascii=False)[:2500], flush=True); time.sleep(0.7)
    except Exception as e: print("ERR medex", q, e)
