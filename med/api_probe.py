"""সাইটের কাঠামো দেখা (robots মেনে)। ফলাফল probe/ ফোল্ডারে।"""
import json, time
from pathlib import Path
import requests
UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
OUT = Path("probe"); OUT.mkdir(exist_ok=True)
s = requests.Session(); s.headers.update({"User-Agent": UA})
URLS = [
 "https://medeasy.health/sitemaps/medicines-1.xml",
 "https://medeasy.health/sitemaps/category-products-1.xml",
 "https://epharma.com.bd/sitemap-products.xml",
 "https://epharma.com.bd/sitemap-1.xml",
]
log = []
for i, u in enumerate(URLS):
    try:
        r = s.get(u, timeout=60)
        (OUT / f"{i:02d}.txt").write_text(r.text[:3000000])
        log.append({"url": u, "status": r.status_code, "final": r.url, "size": len(r.content), "file": f"{i:02d}.txt"})
    except Exception as e:
        log.append({"url": u, "err": str(e)})
    print(log[-1], flush=True); time.sleep(2)
import re as _re
t = (OUT / "01.txt").read_text()
u2 = [x for x in _re.findall(r"<loc>([^<]+)</loc>", t)][:3]
t3 = (OUT / "00.txt").read_text()
u3 = [x for x in _re.findall(r"<loc>([^<]+)</loc>", t3) if "/bn/" not in x][:2]
t4 = (OUT / "02.txt").read_text()
u4 = [x for x in _re.findall(r"<loc>([^<]+)</loc>", t4)][1000:1002]
for j, u in enumerate(u2[:1] + u3[:1] + u4[:1]):
    r = s.get(u, timeout=60); (OUT / f"x{j}.txt").write_text(r.text[:3000000]); log.append({"url": u, "status": r.status_code, "file": f"x{j}.txt"}); time.sleep(2)
(OUT / "log.json").write_text(json.dumps(log, indent=1))
