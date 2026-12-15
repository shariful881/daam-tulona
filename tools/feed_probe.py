import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scraper.common import fetch
for d in ["arafatelecom.com", "gadgetbd.com"]:
    b = f"https://{d}/wp-json/wc/store/v1/products"
    try:
        v = json.loads(fetch(b + "?type=variation&per_page=3", 2))
        print(d, "type=variation:", len(v), [(x.get("name"), x.get("type"), x.get("variation"), (x.get("prices") or {}).get("price"), x.get("parent")) for x in v])
    except Exception as e:
        print(d, "variation err", e)
    ps = json.loads(fetch(b + "?type=variable&per_page=2", 2))
    for p in ps:
        print(" parent", p.get("id"), p.get("name"), (p.get("prices") or {}).get("price_range"), json.dumps(p.get("variations"))[:300])
        if p.get("variations"):
            vid = p["variations"][0]["id"]
            x = json.loads(fetch(f"{b}/{vid}", 2))
            print("  var", x.get("name"), x.get("type"), x.get("variation"), (x.get("prices") or {}).get("price"), x.get("permalink"), x.get("is_in_stock"))
