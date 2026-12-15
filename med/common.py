"""ওষুধের দোকান থেকে দাম তোলার সাধারণ অংশ: ভদ্রভাবে পাতা খোলা (robots.txt মেনে, বিরতি দিয়ে, চাপ দিলে অপেক্ষা),
সাইটম্যাপ পড়া, আর সব দোকানের জন্য একই রেকর্ডের ধরন।

রেকর্ড (প্রতি লাইনে একটা JSON): store, id, url, name, company, generic, strength, form, pack, per (প্যাকে কয়টা),
price (বিক্রির দাম), mrp, in_stock, rx, image, category_path। দোকানের নিজের লেখা বিবরণ কখনো রাখা হয় না।
"""
import gzip
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

UA = "Mozilla/5.0 (compatible; DamtulonaBot/1.0; +https://damtulona.com/about/)"
DATA = Path("data/med")


class Fetcher:
    def __init__(self, delay=1.0):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "en,bn;q=0.8"})
        self.delay, self.robots, self.streak, self.ok, self.bad = delay, {}, 0, 0, 0

    def allowed(self, url):
        host = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        if host not in self.robots:
            rp = RobotFileParser()
            try:
                r = self.s.get(host + "/robots.txt", timeout=30)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except Exception:
                rp.parse([])
            self.robots[host] = rp
        return self.robots[host].can_fetch(UA, url)

    def get(self, url, timeout=45):
        """পাতার লেখা, বা None। টানা অনেকবার সমস্যা হলে StopIteration (দোকান আটকাচ্ছে — থামতে হবে)।"""
        if not self.allowed(url):
            return None
        try:
            r = self.s.get(url, timeout=timeout)
            time.sleep(self.delay)
            if r.status_code == 200:
                self.streak = 0
                self.ok += 1
                c = r.content
                return (gzip.decompress(c) if c[:2] == b"\x1f\x8b" else c).decode("utf-8", "ignore")
            self.bad += 1
            if r.status_code in (403, 429) or r.status_code >= 500:
                self.streak += 1
                print("HTTP", r.status_code, url, flush=True)
                time.sleep(min(300, 15 * self.streak))  # দোকানের সার্ভারকে চাপ না দিয়ে অপেক্ষা
            if self.streak >= 40:
                raise StopIteration("টানা ৪০ বার সমস্যা")
            return None
        except requests.RequestException as e:
            self.bad += 1
            self.streak += 1
            print("ERR", url, type(e).__name__, flush=True)
            time.sleep(min(120, 5 * self.streak))
            if self.streak >= 40:
                raise StopIteration("টানা ৪০ বার সমস্যা")
            return None


def sitemap_locs(f, index_url, keep=lambda u: True, sub=lambda u: True):
    out, seen = [], set()
    idx = f.get(index_url, timeout=60) or ""
    subs = [x for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", idx) if sub(x)] if "<sitemapindex" in idx else [index_url]
    for sm in subs:
        t = idx if sm == index_url else (f.get(sm, timeout=90) or "")
        for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t):
            if keep(u) and u not in seen:
                seen.add(u)
                out.append(u)
    return out


def num(s):
    try:
        v = float(str(s).replace(",", "").strip())
        return v if v == v else None
    except Exception:
        return None


PER_RX = re.compile(r"(\d+)\s*(?:'s|pcs?|pieces?|tablets?|capsules?)\b", re.I)


def per_of(pack):
    """প্যাকে কয়টা ট্যাবলেট/ক্যাপসুল (প্রতি পিসের দামের জন্য)।"""
    m = PER_RX.search(pack or "")
    return int(m.group(1)) if m and 0 < int(m.group(1)) <= 1000 else None


def read_jsonl(p):
    p = Path(p)
    if not p.exists():
        return []
    op = gzip.open if p.suffix == ".gz" else open
    out = []
    with op(p, "rt") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def write_jsonl_gz(p, rows):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wt") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
