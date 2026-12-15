"""২৯টা ফিড-দোকান পরীক্ষা: প্রতিটা থেকে প্রোডাক্ট তুলে আমাদের প্রোডাক্টের সাথে মেলানো (শুধু রিপোর্ট, ডাটা বদলায় না)।"""
import json, sys, threading, time, traceback
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scraper.stores import feed
from matcher.match import MatchOnly

conf = json.loads((ROOT / "config/feeds_test.json").read_text())
res = {}

def run(k, c):
    t0 = time.time(); r = {"name": c["name"], "platform": c["platform"], "items": [], "error": None}
    try:
        r["items"] = feed.scrape(c["match_pages"][0], c["max_pages"], c["delay"])
    except Exception as e:
        r["items"] = getattr(e, "partial", None) or []
        r["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    r["sec"] = round(time.time() - t0); res[k] = r
    print(k, len(r["items"]), r["error"], r["sec"], flush=True)

th = [threading.Thread(target=run, args=(k, c)) for k, c in conf.items()]
[t.start() for t in th]; [t.join() for t in th]

products = json.loads((ROOT / "data/products.json").read_text())
offers = json.loads((ROOT / "data/offers.json").read_text())
stores = json.loads((ROOT / "config/stores.json").read_text())["stores"]
mo_st = {k for k, v in stores.items() if v.get("match_only")}
mo = MatchOnly(products, [p for p, st in offers.items() if set(st) - mo_st])
out = {}
for k, r in res.items():
    its = r["items"]; hits = []; miss = []; odd = []
    for o in its:
        pid = mo.find(o["name"], o.get("brand") or o["name"].split()[0]) if o.get("price") else None
        if pid:
            ref = sorted(x["price"] for x in offers.get(pid, {}).values() if x.get("price"))
            if ref and not (0.6 * ref[len(ref) // 2] <= o["price"] <= 1.5 * ref[len(ref) // 2]):
                odd.append([o["name"], o["price"], products[pid]["name"], ref[len(ref) // 2]])
                continue
            hits.append([o["name"], o["price"], o["in_stock"], pid, products[pid]["name"], products[pid]["category"],
                         min([x["price"] for x in offers.get(pid, {}).values() if x.get("price")] or [0])])
        else:
            miss.append(o["name"])
    out[k] = {"name": r["name"], "platform": r["platform"], "error": r["error"], "sec": r["sec"], "items": len(its),
              "priced": sum(1 for o in its if o.get("price")), "in_stock": sum(1 for o in its if o["in_stock"]),
              "matched": len(hits), "matched_pids": len({h[3] for h in hits}), "hits": hits[:400], "miss_sample": miss[:40], "odd": odd[:60], "n_odd": len(odd)}
    print(k, out[k]["items"], "মিল", len(hits), flush=True)
(ROOT / "data/feed_test.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
