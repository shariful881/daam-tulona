"""জেনেরিকের সূত্রের লিংকগুলো খোলে কিনা আর পাতার শিরোনাম কী — যাচাইয়ের রিপোর্ট (data/med/src_check.json)।
চালাতে: python -m tools.med_src_check [জেনেরিক ...]"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from scraper.common import USER_AGENT

ROOT = Path(__file__).resolve().parent.parent


def look(u):
    try:
        r = requests.get(u, headers={"User-Agent": USER_AGENT}, timeout=(10, 30), allow_redirects=True)
        m = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.S | re.I)
        t = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        return {"code": r.status_code, "title": t[:120], "final": r.url}
    except Exception as e:
        return {"code": 0, "title": type(e).__name__, "final": ""}


def main(argv):
    src = ROOT / "data/med/generics_pending.json"
    g = json.loads((src if src.exists() else ROOT / "config/med_generics.json").read_text())["generics"]
    bgf = ROOT / "config/beauty_guides.json"
    if bgf.exists():
        for x in json.loads(bgf.read_text())["guides"]:
            g["guide:" + x["slug"]] = {"sources": x.get("sources", [])}
    only = set(argv)
    urls = sorted({u for k, v in g.items() if not only or k in only for u in v.get("sources", [])})
    with ThreadPoolExecutor(8) as ex:
        res = dict(zip(urls, ex.map(look, urls)))
    out = {}
    for k, v in g.items():
        if only and k not in only:
            continue
        out[k] = {u: res[u] for u in v.get("sources", [])}
    (ROOT / "data/med/src_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    bad = [(k, u, r) for k, d in out.items() for u, r in d.items() if r["code"] != 200 or re.search(r"not found|404|error", r["title"], re.I)]
    for k, u, r in bad:
        print("ভাঙা:", k, u, r["code"], r["title"])
    print(f"{len(urls)}টি লিংক, ভাঙা {len(bad)}")


if __name__ == "__main__":
    main(sys.argv[1:])
