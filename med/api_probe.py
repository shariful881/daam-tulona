"""ফার্মেসি সাইটে দ্রুত দাম পড়ার পথ (অ্যাপ/সাইটের নিজের ডাটা-লাইন) খোঁজা — শুধু robots.txt যা অনুমতি দেয়।
ফলাফল probe/ ফোল্ডারে।"""
import json, re, sys, time
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser
import requests

UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
OUT = Path("probe"); OUT.mkdir(exist_ok=True)
s = requests.Session(); s.headers.update({"User-Agent": UA, "Accept": "*/*"})
log = []

def get(url, save=None, n=400000):
    try:
        r = s.get(url, timeout=40)
        row = {"url": url, "status": r.status_code, "type": r.headers.get("content-type", ""), "size": len(r.content)}
        if save:
            (OUT / save).write_text(r.text[:n])
            row["file"] = save
        log.append(row); print(row, flush=True); time.sleep(2)
        return r
    except Exception as e:
        log.append({"url": url, "err": str(e)[:200]}); print(url, e, flush=True); return None

SITES = {
 "arogga": {"page": "https://www.arogga.com/product/296/acudipin-plus-tablet-5mg-50mg",
            "hosts": ["https://www.arogga.com", "https://api.arogga.com"],
            "try": ["https://api.arogga.com/general/v3/search?_search=napa&_perPage=50&_page=1",
                    "https://api.arogga.com/general/v1/product/296",
                    "https://api.arogga.com/general/v3/product/296",
                    "https://api.arogga.com/general/v1/products?_page=1&_perPage=50"]},
 "medeasy": {"page": "https://medeasy.health/medicines/seclo-20-mg", "hosts": ["https://medeasy.health", "https://api.medeasy.health"],
             "try": ["https://medeasy.health/llms.txt"]},
 "epharma": {"page": "https://epharma.com.bd/", "hosts": ["https://epharma.com.bd"], "try": []},
}
for name, cfg in SITES.items():
    for h in cfg["hosts"]:
        get(h + "/robots.txt", f"{name}_robots_{urlsplit(h).netloc}.txt", 20000)
    r = get(cfg["page"], f"{name}_page.html", 1500000)
    found = set()
    if r is not None and r.ok:
        html = r.text
        found |= set(re.findall(r"https?://[a-z0-9.-]*(?:api|%s)[a-z0-9.-]*\.[a-z]+/[^\"'\s<>\\)]{0,120}" % name, html, re.I))
        js = [urljoin(cfg["page"], u) for u in re.findall(r'<script[^>]+src="([^"]+\.js[^"]*)"', html)][:25]
        for i, u in enumerate(js):
            rj = get(u)
            if rj is not None and rj.ok:
                t = rj.text
                hits = set(re.findall(r"https?://[a-z0-9.-]*api[a-z0-9.-]*\.[a-z]+[^\"'`\s]{0,80}", t, re.I))
                hits |= set(re.findall(r"[\"'`](/(?:general|api|v\d)/[a-zA-Z0-9_/.-]{3,80})[\"'`]", t))
                found |= hits
    (OUT / f"{name}_found.txt").write_text("\n".join(sorted(found)))
    for u in cfg["try"]:
        get(u, f"{name}_try_{abs(hash(u)) % 10000}.json", 300000)
(OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
