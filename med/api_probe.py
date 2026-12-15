"""সাইটের কাঠামো দেখা (robots মেনে)। ফলাফল probe/ ফোল্ডারে।"""
import json, time
from pathlib import Path
import requests
UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
OUT = Path("probe"); OUT.mkdir(exist_ok=True)
s = requests.Session(); s.headers.update({"User-Agent": UA})
URLS = [
 "https://epharma.com.bd/sitemap.xml",
 "https://epharma.com.bd/en/diabetic-care/insulin-cartridge/novorapid-penfill-cartridge-100iuml-14284",
 "https://medeasy.health/sitemap.xml",
 "https://medeasy.health/generics/omeprazole",
 "https://medeasy.health/medicines/losectil-20-mg-capsule",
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
(OUT / "log.json").write_text(json.dumps(log, indent=1))
