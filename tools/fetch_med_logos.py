"""ওষুধ কোম্পানির লোগো — config/med_companies.json-এর অফিসিয়াল ওয়েবসাইট থেকে (ইলেকট্রনিক্সের ব্র্যান্ড-লোগোর একই পদ্ধতি):
১) উইকিপিডিয়ার তথ্যবাক্সের লোগো, শুধু যদি পাতার ওয়েবসাইট কোম্পানির অফিসিয়াল সাইটের সাথে মেলে; ২) অফিসিয়াল সাইটের লোগো/আইকন।
প্রতিটা ছবি যাচাই হয় (খোলে, যথেষ্ট বড়, সাদা কার্ডে দেখা যায়, ব্যানার নয়)। robots.txt মানা হয়।
ফল: web/static/medlogos/<slug>.png ও meta.json (কোম্পানির নাম → ফাইল)। চালানো: python -m tools.fetch_med_logos [--check]
"""
import json
import re
import sys
from pathlib import Path

import tools.fetch_brand_meta as fb
from scraper.common import fetch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web/static/medlogos"


def slug(name):
    s = re.sub(r"[\s,.]*\b(ltd|limited|plc|pvt|private|inc|co|company|bangladesh)\b\.?", " ", name, flags=re.I).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


# সাইটের ছবিতে কোম্পানির নয়, পণ্যের লোগো আসে (যেমন ACI-তে Savlon) — এদের শুধু উইকিপিডিয়া থেকে
WIKI_ONLY = {"ACI Limited"}


def wiki_name(name):
    """উইকিপিডিয়ার পাতার সম্ভাব্য নাম: "Square Pharmaceuticals PLC." → "Square Pharmaceuticals" """
    n = re.sub(r"[\s,.]*\b(ltd|limited|plc|pvt|ind)\b\.?", "", name, flags=re.I).strip(" .,")
    return re.sub(r"^The\s+", "", n)


def quick_get(u):
    """সম্ভাব্য সাইট যাচাইয়ের জন্য দ্রুত আনা: robots.txt মেনে, ছোট সময়সীমা, বারবার চেষ্টা নয় (মৃত ডোমেইনে আটকে না থাকতে)।"""
    import requests
    import urllib.robotparser
    from urllib.parse import urlparse
    from scraper.common import USER_AGENT
    h = {"User-Agent": USER_AGENT, "Accept-Language": "en,bn;q=0.8"}
    host = urlparse(u).netloc
    rp = urllib.robotparser.RobotFileParser()
    try:
        r = requests.get(f"https://{host}/robots.txt", headers=h, timeout=8)
        rp.parse(r.text.splitlines() if r.ok and "html" not in r.headers.get("content-type", "") else [])
    except requests.RequestException:
        rp.parse([])
    if not rp.can_fetch(USER_AGENT, u):
        raise PermissionError("robots")
    r = requests.get(u, headers=h, timeout=(8, 20))
    r.raise_for_status()
    return r.text


def verified_home(inf):
    """config/med_company_sites.json-এর সম্ভাব্য সাইটগুলো খুলে দেখে: পাতার title/og:site_name-এ কোম্পানির key থাকলে সেটাই।"""
    from bs4 import BeautifulSoup
    for u in inf.get("try", []):
        try:
            html = quick_get(u.rstrip("/") + "/")
        except Exception as e:
            print(f"   {u} খোলেনি ({type(e).__name__})", flush=True)
            continue
        soup = BeautifulSoup(html, "html.parser")
        bits = [soup.title.get_text(" ") if soup.title else ""]
        for prop in ("og:site_name", "og:title", "application-name"):
            m = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
            if m and m.get("content"):
                bits.append(m["content"])
        head = " ".join(bits).lower()
        if re.search(r"for sale|parked|domain name|coming soon|godaddy|hostinger|index of /", head):
            print(f"   {u} পার্ক/খালি ডোমেইন: {head[:80]!r}", flush=True)
            continue
        if any(k in head for k in inf.get("key", [])):
            return u, html
        print(f"   {u} নাম মেলেনি: {head[:80]!r}", flush=True)
    return None, ""


def main(argv):
    check = "--check" in argv
    fb.OUT = OUT  # ব্র্যান্ড-লোগোর ফাংশনগুলো এই ফোল্ডারে সেভ করবে
    OUT.mkdir(parents=True, exist_ok=True)
    cos = json.loads((ROOT / "config/med_companies.json").read_text()).get("companies", {})
    mf = OUT / "meta.json"
    meta = json.loads(mf.read_text()) if mf.exists() else {}
    ok = miss = 0
    for name, inf in cos.items():
        if not inf.get("website") or not inf.get("website_verified"):
            continue
        s = slug(name)
        if check and meta.get(name) and fb.check_file(s, meta[name])[0]:
            ok += 1
            continue
        html = ""
        try:
            html = fetch(inf["website"].rstrip("/") + "/", 3, cache=False)
        except Exception as e:
            print(f"{s:20} হোমপেজ খোলেনি ({type(e).__name__})", flush=True)
        fb.WIKI_TITLE[s] = {"ACI Limited": "ACI Limited"}.get(name) or wiki_name(name)
        logo, src = fb.find_logo(s, {"website": inf["website"], "name": inf.get("short") or name}, "" if name in WIKI_ONLY else html)
        if logo:
            meta[name] = logo
            ok += 1
        else:
            meta.pop(name, None)
            miss += 1
        print(f"{s:20} লোগো: {logo or '—'} {src or ''}", flush=True)
    # ২) বাকি কোম্পানি: সম্ভাব্য সাইট খুলে নাম মিলিয়ে (ব্যাজ দেয় না, শুধু লোগো)
    sites = json.loads((ROOT / "config/med_company_sites.json").read_text()).get("sites", {})
    rep = {}
    from concurrent.futures import ThreadPoolExecutor
    todo = {n: i for n, i in sites.items() if i.get("try") and not (meta.get(n) and fb.check_file(slug(n), meta[n])[0])}
    with ThreadPoolExecutor(12) as ex:
        homes = dict(zip(todo, ex.map(verified_home, todo.values())))
    for name, inf in sites.items():
        if not inf.get("try"):
            continue
        s = slug(name)
        if meta.get(name) and fb.check_file(s, meta[name])[0]:
            rep[name] = "আগেই আছে"
            continue
        home, html = homes.get(name, (None, ""))
        fb.WIKI_TITLE[s] = inf.get("wiki") or wiki_name(name)
        logo, src = (None, None)
        if home or inf.get("wiki"):
            logo, src = fb.find_logo(s, {"website": home or "", "name": inf.get("wiki") or wiki_name(name)}, html)
        if logo:
            meta[name] = logo
            ok += 1
            rep[name] = f"পাওয়া গেছে ({src}, {home or 'উইকি'})"
        else:
            meta.pop(name, None)
            miss += 1
            rep[name] = "অফিসিয়াল সাইট মেলেনি" if not home else f"সাইট মিলেছে ({home}) কিন্তু ব্যবহারযোগ্য লোগো নেই"
        print(f"{s:20} {rep[name]}", flush=True)
    # একই কোম্পানির অন্য বানান → একই লোগো
    for name, inf in sites.items():
        for a in inf.get("alias", []):
            if meta.get(name):
                meta[a] = meta[name]
            else:
                meta.pop(a, None)
    rf = ROOT / "data/med/logo_report.json"
    rf.write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    mf.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"লোগো পাওয়া গেছে {ok} | পাওয়া যায়নি {miss}")


if __name__ == "__main__":
    main(sys.argv[1:])
