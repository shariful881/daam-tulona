import re, requests, json
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
t = S.get("https://www.arogga.com/product/2663/bisocor-5-tablet-5mg", timeout=30).text
print("APIHOSTS", sorted(set(re.findall(r'https?://[a-z0-9.-]*arogga[a-z0-9.-]*\.[a-z]+(?:/[A-Za-z0-9_/.-]{0,60})?', t)))[:60])
js = sorted(set(re.findall(r'/_next/static/chunks/[A-Za-z0-9_./-]+\.js', t)))
print("JS", len(js))
eps = set()
for j in js[:60]:
    try:
        s = S.get("https://www.arogga.com" + j, timeout=30).text
        for m in re.findall(r'["`](/(?:general|ecommerce|v\d|api)[A-Za-z0-9_/${}.-]{3,80})["`]', s): eps.add(m)
        for m in re.findall(r'https?://api[a-z0-9.-]*\.arogga\.com', s): eps.add(m)
    except Exception as e: pass
print("EPS", sorted(eps)[:150])
c = S.get("https://www.arogga.com/category/medicine/6621/beta-blockers", timeout=30)
print("CAT", c.status_code, len(c.text), len(re.findall(r'/product/\d+/', c.text)))
