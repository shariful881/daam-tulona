"""Arogga-র প্রোডাক্ট পাতায় কোন কোন তথ্য মেশিনে পড়া যায় (৪টা নমুনা)।"""
import json, re, requests, html
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
for u in ["https://www.arogga.com/product/2663/bisocor-5-tablet-5mg", "https://www.arogga.com/product/12474/napa-500-tablet-500mg",
          "https://www.arogga.com/product/66004/sergel-20-sachet-powder-20mg"]:
    t = S.get(u, timeout=30).text
    print("=== URL", u, len(t))
    for b in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S): print("LD", b[:2500])
    print("META", re.findall(r'<meta[^>]+(?:property|name)="([^"]+)"[^>]+content="([^"]{0,200})"', t)[:40])
    nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if nd:
        d = json.loads(nd.group(1)); s = json.dumps(d, ensure_ascii=False)
        print("NEXT keys", list(d.get("props", {}).get("pageProps", {}).keys())); print("NEXT", s[:6000])
    else:
        pushes = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', t, re.S)
        big = sorted(pushes, key=len)[-3:]
        print("RSC count", len(pushes)); [print("RSC", p[:5000].encode().decode('unicode_escape', 'ignore')[:5000]) for p in big]
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S)))
    print("TEXT", txt[:3500])
