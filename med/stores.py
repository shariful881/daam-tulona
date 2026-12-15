"""প্রতিটা দোকানের পাতা পড়া (শুধু ঘটনা: নাম, দাম, স্টক — দোকানের লেখা বিবরণ নয়)।

প্রতিটা দোকান:
  listing(f)          -> সাইটম্যাপের সব প্রোডাক্ট-ঠিকানা (সাপ্তাহিক পুরো চেক আর প্রথম রানে)
  parse(url, text)    -> রেকর্ডের তালিকা (MedEasy একটা পাতা থেকে একই জেনেরিকের আরও ~৩০টা ওষুধের দাম দেয়)
  key(url)            -> ঠিকানা থেকে দোকানের id (ভাগ করা আর আগে-তোলা চেনার জন্য)
"""
import html
import json
import re

from med.common import num, per_of, sitemap_locs


def _ld(t):
    out = []
    for b in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S):
        try:
            j = json.loads(b)
            out += j if isinstance(j, list) else [j]
        except Exception:
            pass
    return out


def _text(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S)))


# ---------------------------------------------------------------- Arogga
class Arogga:
    name, base = "arogga", "https://www.arogga.com"

    @staticmethod
    def key(u):
        m = re.search(r"/product/(\d+)", u)
        return m.group(1) if m else u

    def listing(self, f):
        return sitemap_locs(f, self.base + "/sitemap.xml", lambda u: "/product/" in u)

    def parse(self, u, t):
        lds = _ld(t)
        prod = next((x for x in lds if x.get("@type") == "Product"), {})
        if not prod:
            return []
        crumbs = next((x for x in lds if x.get("@type") == "BreadcrumbList"), {})
        off = prod.get("offers") or {}
        if isinstance(off, list):
            off = off[0] if off else {}
        txt = _text(t)
        d = {"store": self.name, "id": self.key(u), "url": u, "name": prod.get("name"),
             "company": (prod.get("brand") or {}).get("name"), "image": prod.get("image"),
             "price": num(off.get("price")), "in_stock": "InStock" in str(off.get("availability", "")),
             "category_path": [i.get("name") for i in crumbs.get("itemListElement", [])[1:-1]]}
        m = re.search(r"নিশ্চিত থাকতে পারেন৷.*?সংগ্রহ করে।\s*(.*?)(?:Add To Cart|Notify|Out Of Stock|$)", txt) or \
            re.search(r"(?:viewed this|অর্ডার করা যাবে)(.*?)(?:Add To Cart|$)", txt)
        core = m.group(1) if m else txt[:2000]
        fm = re.search(r"^\s*([A-Za-z][A-Za-z &/().-]{1,40}?)\s*-\s*\(([^)]*)\)", core)
        if fm:
            d["form"], d["strength"] = fm.group(1).strip(), fm.group(2).strip() or None
        g = re.search(r"Generic:\s*(.*?)\s+Stock:", core)
        if g:
            d["generic"] = g.group(1).strip()
        pk = re.search(r"Stock:\s*\w[\w ]*?\s+(.*?)\s+৳\s*([\d,.]+)(?:\s+৳\s*([\d,.]+))?(?:\s+(\d+(?:\.\d+)?)\s*%\s*OFF)?", core)
        if pk:
            d["pack"] = pk.group(1).strip()
            d["mrp"] = num(pk.group(3)) or num(pk.group(2))
        d["rx"] = "requires a prescription" in txt
        d["per"] = per_of(d.get("pack"))
        return [d]


# ---------------------------------------------------------------- MedEasy
class MedEasy:
    name, base = "medeasy", "https://medeasy.health"

    @staticmethod
    def key(u):
        return u.rstrip("/").rsplit("/", 1)[-1]

    def listing(self, f):
        return sitemap_locs(f, self.base + "/sitemap.xml", lambda u: "/bn/" not in u,
                            sub=lambda sm: "/medicines-" in sm or "/category-products-" in sm)

    def _rec(self, p, url=None, cat=None):
        ups = p.get("unit_prices") or []
        if not ups:
            return None
        up = ups[0]
        mrp = num(up.get("price"))
        dv, dt = num(p.get("discount_value")) or 0, (p.get("discount_type") or "").lower()
        price = None
        if mrp is not None:
            price = round(mrp * (1 - dv / 100), 2) if dt.startswith("percent") else round(mrp - dv, 2)
        slug = p.get("slug")
        if not slug:
            return None
        if not url:
            url = f"{self.base}/medicines/{slug}" if p.get("generic_name") else None
        img = p.get("medicine_image") or ""
        return {"store": self.name, "id": slug, "url": url, "name": " ".join(x for x in (p.get("medicine_name"), p.get("strength"), p.get("category_name")) if x),
                "brand": p.get("medicine_name"), "company": p.get("manufacturer_name"), "generic": p.get("generic_name"),
                "strength": p.get("strength"), "form": p.get("category_name"), "pack": up.get("unit"),
                "per": int(up["unit_size"]) if str(up.get("unit_size") or "").isdigit() and int(up["unit_size"]) > 1 else per_of(up.get("unit")),
                "price": price, "mrp": mrp, "in_stock": bool(p.get("is_available")) and price is not None,
                "rx": bool(p.get("rx_required")), "image": (self.base + img) if img.startswith("/") and "default-medicine" not in img else None,
                "category_path": [cat] if cat else []}

    def parse(self, u, t):
        m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', t, re.S)
        if not m:
            return []
        try:
            pp = json.loads(m.group(1))["props"]["pageProps"]
        except Exception:
            return []
        pi = pp.get("productInfo") or {}
        cat = (pi.get("medicine_category_details") or {}).get("name")
        out = []
        main = self._rec(pi, u, cat)
        if main:
            out.append(main)
        for r in ((pp.get("productDetails") or {}).get("related_medicines") or []):
            x = self._rec(r)
            if x and x["url"]:
                x["related"] = True  # পাশের তালিকা থেকে (MedEasy-র নিজের পাতা থেকেই, একই সময়ের দাম)
                out.append(x)
        return out


# ---------------------------------------------------------------- ePharma
class EPharma:
    name, base = "epharma", "https://epharma.com.bd"

    @staticmethod
    def key(u):
        m = re.search(r"-(\d+)/?$", u)
        return m.group(1) if m else u

    def listing(self, f):
        return sitemap_locs(f, self.base + "/sitemap-products.xml", lambda u: "/bn/" not in u and re.search(r"-\d+/?$", u) is not None)

    def parse(self, u, t):
        lds = _ld(t)
        prod = next((x for x in lds if x.get("@type") == "Product"), {})
        if not prod:
            return []
        crumbs = next((x for x in lds if x.get("@type") == "BreadcrumbList"), {})
        off = prod.get("offers") or {}
        if isinstance(off, list):
            off = off[0] if off else {}
        txt = _text(t)
        d = {"store": self.name, "id": self.key(u), "url": u, "name": prod.get("name"),
             "company": (prod.get("brand") or {}).get("name"), "image": prod.get("image"),
             "mrp": num(off.get("price")), "in_stock": "InStock" in str(off.get("availability", "")),
             "category_path": [i.get("name") for i in crumbs.get("itemListElement", [])[1:-1]]}
        i = txt.find("Generic:")
        seg = txt[i:i + 600] if i >= 0 else txt[txt.find(str(prod.get("name") or "~~")):][:800]
        g = re.search(r"Generic:\s*(.*?)\s+(?:Type:|Pack Size:)", seg)
        if g:
            d["generic"] = g.group(1).strip()
        ty = re.search(r"Type:\s*(.*?)\s+Pack Size:", seg)
        if ty:
            d["form"] = ty.group(1).strip()
        pk = re.search(r"Pack Size:\s*(.*?)\s+৳\s*([\d,.]+)(?:\s+৳\s*([\d,.]+))?", seg)
        price = None
        if pk:
            d["pack"] = re.sub(r"\s+\S+\s+\d+\s*\w+$", "", pk.group(1)).strip() or pk.group(1).strip()
            a, b = num(pk.group(2)), num(pk.group(3))
            d["mrp"] = a or d["mrp"]
            price = b if b else a
        else:
            pr = re.search(r"৳\s*([\d,.]+)(?:\s+৳\s*([\d,.]+))?", seg)
            if pr:
                price = num(pr.group(2)) or num(pr.group(1))
        d["price"] = price
        if price is None:
            d["in_stock"] = False
        st = re.search(r"(\d+(?:\.\d+)?\s*(?:mg|mcg|gm?|ml|iu|%)(?:\s*/\s*\d*\s*(?:ml|gm?))?)", d["name"] or "", re.I)
        if st:
            d["strength"] = st.group(1)
        d["rx"] = bool(re.search(r"(?i)prescription required|requires? (?:a )?prescription", txt))
        d["per"] = per_of(d.get("pack"))
        return [d]


STORES = {"arogga": Arogga(), "medeasy": MedEasy(), "epharma": EPharma()}
