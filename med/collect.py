"""এক দোকানের এক ভাগের দাম তোলা।

mode=daily: আগের তালিকায় যা স্টকে ছিল শুধু সেগুলো (স্টক শেষ হলে সেদিনই ধরা পড়ে)।
mode=full : সাইটম্যাপের সব (সাপ্তাহিক — নতুন প্রোডাক্ট আর নতুন করে স্টকে আসা ধরা পড়ে)। আগের তালিকা না থাকলে full।

ব্যবহার: python -m med.collect --store medeasy --part 0 --parts 2 --mode daily --out out.jsonl
"""
import argparse
import json
import time
import zlib
from pathlib import Path

from med.common import DATA, Fetcher, read_jsonl
from med.stores import STORES


def part_of(key, parts):
    return zlib.crc32(str(key).encode()) % parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--mode", default="daily", choices=["daily", "full"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--max-minutes", type=float, default=320)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    st = STORES[a.store]
    f = Fetcher(a.delay)
    cur = read_jsonl(DATA / a.store / "current.jsonl.gz")
    mode = a.mode if cur else "full"
    if mode == "full":
        urls = st.listing(f)
        print(f"{a.store}: সাইটম্যাপে {len(urls)}টি প্রোডাক্ট", flush=True)
    else:
        urls = [r["url"] for r in cur if r.get("in_stock") and r.get("url") and not r.get("gone")]
        print(f"{a.store}: আগের তালিকায় স্টকে {len(urls)}টি", flush=True)
    urls = [u for u in urls if part_of(st.key(u), a.parts) == a.part]
    if a.limit:
        urls = urls[:a.limit]
    print(f"এই ভাগে {len(urls)}টি ({mode})", flush=True)
    got = set()  # এই রানে যেগুলোর দাম পাওয়া গেছে (MedEasy-তে পাশের তালিকা থেকেও)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    n_pages = 0
    with open(a.out, "w") as out:
        for n, u in enumerate(urls, 1):
            if (time.time() - t0) / 60 > a.max_minutes:
                print(f"সময় শেষ, থামছি ({n - 1}/{len(urls)})", flush=True)
                break
            k = st.key(u)
            if k in got:
                continue
            try:
                t = f.get(u)
            except StopIteration as e:
                print("দোকান আটকাচ্ছে:", e, flush=True)
                break
            n_pages += 1
            if not t:
                continue
            for r in st.parse(u, t):
                if r.get("related") and part_of(r["id"], a.parts) != a.part:
                    continue  # অন্য ভাগের প্রোডাক্ট সেই ভাগই নিজে তুলবে
                if r.get("related") and r["id"] in got:
                    continue
                if not r.get("related"):
                    r.pop("related", None)
                got.add(r["id"])
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
            out.flush()
            if n % 500 == 0:
                print(f"অগ্রগতি {n}/{len(urls)}: {len(got)}টি দাম, {n_pages} পাতা, {f.bad} সমস্যা, {(time.time() - t0) / 60:.0f} মিনিট", flush=True)
    print(f"শেষ: {len(got)}টি প্রোডাক্টের দাম, {n_pages}টি পাতা খোলা, {f.bad} সমস্যা, {(time.time() - t0) / 60:.0f} মিনিট", flush=True)


if __name__ == "__main__":
    main()
