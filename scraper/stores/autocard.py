"""সাধারণ "নিজে-খোঁজা কার্ড" রিডার — যেসব দোকানের পাতা Next.js-এর মতো (ক্লাসের নাম এলোমেলো) সেগুলোর জন্য।
প্রতিটা প্রোডাক্ট-লিংকের সবচেয়ে কাছের যে অংশে একটাই প্রোডাক্ট আর ৳ দাম আছে, সেটাই কার্ড।
শুধু নাম, লিংক, দাম, স্টক নেওয়া হয়; ছবি বা লেখা নয়। পাতা: ?page=N, নতুন প্রোডাক্ট না এলে থামে।"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import fetch_page, offer
from scraper.stores.cardsite import STATUS_WORDS

_TAKA = re.compile(r"(?:৳|Tk\.?|BDT)\s*([\d,]+(?:\.\d+)?)|([\d,]{3,}(?:\.\d+)?)\s*(?:৳|Tk\b)", re.I)


def _prices(text):
    out = []
    for a, b in _TAKA.findall(text):
        t = (a or b).replace(",", "")
        if not re.match(r"\d", t):
            continue
        v = int(float(t))
        if v >= 10:
            out.append(v)
    return out


def parse_page(html, conf, base):
    soup = BeautifulSoup(html, "html.parser")
    rx = re.compile(conf["product"])
    by_url = {}
    for a in soup.find_all("a", href=True):
        href = urljoin(base, a["href"].strip()).split("#")[0].split("?")[0]
        if rx.search(href):
            by_url.setdefault(href, []).append(a)
    items = []
    for url, anchors in by_url.items():
        node, card = anchors[0], None
        for _ in range(8):
            node = node.parent
            if node is None:
                break
            hrefs = {urljoin(base, x["href"]).split("#")[0].split("?")[0] for x in node.find_all("a", href=True)
                     if rx.search(urljoin(base, x["href"]))}
            if len(hrefs) > 1:
                break
            if _prices(node.get_text(" ", strip=True)):
                card = node
                break
        if card is None:
            continue
        names = [" ".join(x.get_text(" ", strip=True).split()) for x in anchors]
        names += [x.get("title") or x.get("aria-label") or "" for x in anchors]
        names += [img.get("alt", "") for img in card.find_all("img")]
        name = max((n for n in names if n and "৳" not in n), key=len, default="")
        if len(name) < 4:
            continue
        text = card.get_text(" ", strip=True)
        ps = _prices(text)
        price = ps[0] if ps else None
        regular = next((p for p in ps[1:] if p > price), None) if price else None
        low = text.lower()
        status = next((code for word, code in STATUS_WORDS.items() if word in low), "ok" if price else "no_price")
        items.append(offer(name=name, url=url, price=price, regular=regular,
                           in_stock=status == "ok" and price is not None, status=status, image=None))
    return items, True


def scrape(url, max_pages, delay, conf):
    results, seen = [], set()
    for page in range(1, max_pages + 1):
        html = fetch_page(url if page == 1 else f"{url}{'&' if '?' in url else '?'}page={page}", delay, page, results)
        if html is None:
            break
        items, _ = parse_page(html, conf, url)
        new = [i for i in items if i["url"] not in seen]
        seen.update(i["url"] for i in new)
        results.extend(new)
        if not new or not conf.get("paged", True):
            break
    return results
