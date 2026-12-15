"""এক দোকানের সব ভাগের ফল আগের তালিকার সাথে মেলানো → data/med/<store>/current.jsonl.gz, আর দাম/স্টক বদলালে
data/med/<store>/history.csv-এ এক লাইন (তারিখ, id, দাম, স্টক)।

প্রতিটা রেকর্ডে: first_seen (প্রথম দেখা), last_seen (শেষ পড়া), last_in (শেষবার স্টকে)। full রানে সাইটম্যাপ থেকে
হারিয়ে যাওয়া প্রোডাক্ট gone=true (স্টকে নেই)।

ব্যবহার: python -m med.merge --store arogga --date 2026-12-15 --mode daily parts/*.jsonl
"""
import argparse
import csv
import json
from pathlib import Path

from med.common import DATA, read_jsonl, write_jsonl_gz

KEEP_OLD = ("generic", "strength", "form", "company", "pack", "per", "image", "category_path", "rx", "brand")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--mode", default="daily")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    d = DATA / a.store
    cur = {str(r["id"]): r for r in read_jsonl(d / "current.jsonl.gz")}
    new = {}
    for fn in a.files:
        for r in read_jsonl(fn):
            k = str(r["id"])
            if k not in new or (new[k].get("related") and not r.get("related")):
                new[k] = r  # নিজের পাতা থেকে পড়া রেকর্ড পাশের তালিকার চেয়ে বেশি পূর্ণ
    if not new:
        print(f"{a.store}: আজ কোনো দাম আসেনি — আগের তালিকা অপরিবর্তিত")
        return
    hist = []
    changed = added = 0
    for k, r in new.items():
        old = cur.get(k)
        r.pop("related", None)
        r["id"] = k
        if old:
            for f in KEEP_OLD:  # পাশের তালিকায় কম তথ্য থাকে; আগের পূর্ণ তথ্য হারায় না
                if r.get(f) in (None, "", []) and old.get(f) not in (None, "", []):
                    r[f] = old[f]
            r["first_seen"] = old.get("first_seen") or a.date
            r["last_in"] = old.get("last_in")
            if (old.get("price"), bool(old.get("in_stock"))) != (r.get("price"), bool(r.get("in_stock"))):
                hist.append([a.date, k, r.get("price") if r.get("price") is not None else "", int(bool(r.get("in_stock")))])
                changed += 1
        else:
            r["first_seen"] = a.date
            hist.append([a.date, k, r.get("price") if r.get("price") is not None else "", int(bool(r.get("in_stock")))])
            added += 1
        r["last_seen"] = a.date
        if r.get("in_stock"):
            r["last_in"] = a.date
        r.pop("gone", None)
        cur[k] = r
    # ১৪ দিন ধরে পড়া যায়নি (সাইটম্যাপ থেকে সরে গেছে বা পাতা নেই) → স্টকে নেই ধরা হয়
    from datetime import date as _d, timedelta
    cutoff = (_d.fromisoformat(a.date) - timedelta(days=14)).isoformat()
    gone = 0
    for k, r in cur.items():
        if (r.get("last_seen") or "") < cutoff and not r.get("gone"):
            if r.get("in_stock"):
                hist.append([a.date, k, r.get("price") if r.get("price") is not None else "", 0])
            r["in_stock"], r["gone"] = False, True
            gone += 1
    write_jsonl_gz(d / "current.jsonl.gz", sorted(cur.values(), key=lambda r: r["id"]))
    hf = d / "history.csv"
    newfile = not hf.exists()
    with open(hf, "a", newline="") as fh:
        w = csv.writer(fh)
        if newfile:
            w.writerow(["date", "id", "price", "in_stock"])
        w.writerows(hist)
    inn = sum(1 for r in cur.values() if r.get("in_stock"))
    meta = {"store": a.store, "date": a.date, "mode": a.mode, "read": len(new), "new": added, "changed": changed,
            "gone": gone, "total": len(cur), "in_stock": inn}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
