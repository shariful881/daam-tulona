"""সাধারণ ফিড রিডার: Shopify আর WooCommerce দোকান — নতুন দোকান মানে শুধু stores.json-এ কনফিগ।

দোকানগুলো নিজেরাই প্রোডাক্টের তালিকা মেশিনে পড়ার মতো করে দেয়, তাই পাতা ঘেঁটে HTML পড়তে হয় না:
- Shopify:      https://<দোকান>/products.json            (প্রতি পাতায় ২৫০টা)
- WooCommerce:  https://<দোকান>/wp-json/wc/store/v1/products (প্রতি পাতায় ১০০টা)

stores.json-এ:  "module": "feed", "match_pages": ["https://custommacbd.com/products.json"]
robots.txt আর দোকানভিত্তিক বিরতি common.fetch মানে। দোকান আটকালে (403/429) Blocked, আগের পাতার ফল হারায় না।
"""
import html
import json
import re

import requests

from scraper.common import Blocked, fetch, offer

MAX_PAGES = 80


def kind(url):
    if url.rstrip("/").endswith("/products.json"):
        return "shopify"
    if "/wp-json/wc/store" in url:
        return "woo"
    raise ValueError(f"ফিডের ধরন চেনা যায়নি: {url}")


def _get(url, delay, page, results):
    try:
        return json.loads(fetch(url, delay))
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else 0
        if page > 1 and code in (400, 404):  # শেষ পাতার পরে
            return None
        e.partial = results
        raise
    except Blocked as e:
        e.partial = results
        raise
    except ValueError as e:  # JSON নয় (বট-যাচাই পাতা বা বন্ধ API)
        err = RuntimeError(f"JSON নয়: {url} ({e})")
        err.partial = results
        raise err
    except Exception as e:
        e.partial = results
        raise


def _clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def _money(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return int(round(x)) if x > 0 else None


def shopify(url, max_pages, delay):
    base = url.rstrip("/").rsplit("/products.json", 1)[0]
    out = []
    for page in range(1, min(max_pages, MAX_PAGES) + 1):
        data = _get(f"{base}/products.json?limit=250&page={page}", delay, page, out)
        prods = (data or {}).get("products") or []
        if not prods:
            break
        for p in prods:
            title = _clean(p.get("title"))
            img = ((p.get("images") or [{}])[0] or {}).get("src")
            for v in p.get("variants") or []:
                vt = _clean(v.get("title"))
                name = title if not vt or vt.lower() in ("default title", "default") else f"{title} {vt.replace(' / ', ' ')}"
                price = _money(v.get("price"))
                o = offer(name, f"{base}/products/{p.get('handle')}?variant={v.get('id')}", price,
                          regular=_money(v.get("compare_at_price")), in_stock=bool(v.get("available")),
                          image=img, brand=_clean(p.get("vendor")) or None)
                out.append(o)
        if len(prods) < 250:
            break
    return out


def woo(url, max_pages, delay):
    base = url.split("?")[0].rstrip("/")
    out, skipped = [], 0
    for page in range(1, min(max_pages, MAX_PAGES) + 1):
        data = _get(f"{base}?per_page=100&page={page}", delay, page, out)
        if not data:
            break
        for p in data:
            pr = p.get("prices") or {}
            unit = 10 ** int(pr.get("currency_minor_unit") or 0)
            rng = pr.get("price_range")
            if rng and rng.get("min_amount") != rng.get("max_amount"):
                skipped += 1  # একাধিক দামের ভ্যারিয়েন্ট (৮GB/১৬GB): কোনটার দাম বোঝা যায় না, তাই বাদ
                continue

            def m(k):
                try:
                    x = int(pr.get(k) or 0) // unit
                except (TypeError, ValueError):
                    return None
                return x or None
            brands = p.get("brands") or []
            o = offer(_clean(p.get("name")), p.get("permalink"), m("price"), regular=m("regular_price"),
                      in_stock=bool(p.get("is_in_stock")) and bool(p.get("is_purchasable", True)),
                      image=((p.get("images") or [{}])[0] or {}).get("src"),
                      brand=_clean(brands[0].get("name")) if brands and isinstance(brands[0], dict) else None)
            if o["url"]:
                out.append(o)
        if len(data) < 100:
            break
    if skipped:
        print(f"  {base.split('/')[2]}: একাধিক দামের ভ্যারিয়েন্ট-প্রোডাক্ট বাদ {skipped}টি", flush=True)
    return out


def scrape(url, max_pages=MAX_PAGES, delay=3):
    return shopify(url, max_pages, delay) if kind(url) == "shopify" else woo(url, max_pages, delay)
