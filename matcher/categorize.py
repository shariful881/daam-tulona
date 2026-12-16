"""নতুন দোকানের নিজস্ব প্রোডাক্ট (যা আমাদের তালিকায় নেই) কোন ক্যাটাগরিতে যাবে — আমাদের নিজের প্রোডাক্ট থেকে শেখা।

পদ্ধতি: আমাদের ~৩০ হাজার প্রোডাক্টের নাম আর ক্যাটাগরি (পুরো দোকান থেকে আসা, তাই ক্যাটাগরি নিশ্চিত) দিয়ে
শব্দের মিল (TF-IDF, সবচেয়ে কাছের ১৫টা নাম)। কাছের নামগুলোর ৮০%+ এক ক্যাটাগরিতে আর মিল যথেষ্ট হলে তবেই
সেই ক্যাটাগরি; নইলে প্রোডাক্টটা যোগ হয় না (ভুল ক্যাটাগরিতে পাতার চেয়ে পাতা না থাকা ভালো)।
পরীক্ষা (১৫ ডিসেম্বর ২০২৬, আমাদের ৩,০০০ প্রোডাক্ট লুকিয়ে): এই সীমায় ~৯৮% সঠিক।
"""
import math
import re
from collections import Counter, defaultdict

CONF = 0.8   # কাছের নামগুলোর কত ভাগ এক ক্যাটাগরিতে
SIM = 0.35   # সবচেয়ে কাছের নামের সাথে মিল
K = 15
# এসব শব্দ থাকলে নামটা আনুষঙ্গিক জিনিসের (চার্জার, স্ট্র্যাপ, কভার) — মূল যন্ত্রের ক্যাটাগরিতে যাবে না
ACC = re.compile(r"\b(charger|cable|adapter|strap|band|loop|case|cover|protector|tempered|glass|sleeve|holder|stand|mount|skin|"
                 r"pouch|bag|film|replacement|battery for|keyboard for|for)\b", re.I)
DEVICE_CATS = {"smartphone", "feature-phone", "tablet", "smart-watch", "laptop", "gaming-laptop", "all-in-one-pc", "desktop-pc",
               "monitor", "gaming-monitor", "tv"}
WARRANTY = re.compile(r"(\s*[-–|,]?\s*(\d+\s*(days?|months?|years?|yrs?)(\s*warranty)?|no warranty|lifetime warranty|without warranty))+\s*$", re.I)


def clean_name(name):
    """দোকানের নামের পেছনে জুড়ে থাকা ওয়ারেন্টি ("7 Days", "12 Months") আর "price in Bangladesh" বাদ।"""
    n = re.sub(r"[‐-―−]", "-", name or "")
    n = re.sub(r"\s*price in bangladesh\s*", " ", n, flags=re.I)
    n = WARRANTY.sub("", n)
    n = re.sub(r"\s*\|\s*", ", ", n).strip(" ,|-")
    n = re.sub(r"\b(.{12,}?)\s+\1\b", r"\1", n)  # একই অংশ পরপর দুবার ("18-core CPU 20-core GPU 18-core CPU 20-core GPU")
    return " ".join(n.split())


def _toks(n):
    n = n.lower()
    n = re.sub(r"(\d+(?:\.\d+)?)\s*(gb|tb|mah|w|hz|inch|mm|l|kg|va|mp|ghz|mbps|db|m)\b", lambda m: " " + m.group(2) + "_u ", n)
    return {t for t in re.findall(r"[a-z][a-z0-9+\-]*|\d+[a-z]+[a-z0-9]*|[a-z]+_u", n) if len(t) > 1}


class Categorizer:
    def __init__(self, labeled):
        """labeled: [(নাম, ক্যাটাগরি)] — ক্যাটাগরি নিশ্চিত এমন প্রোডাক্ট।"""
        self.docs, df = [], Counter()
        for n, c in labeled:
            t = _toks(n)
            if t:
                self.docs.append((t, c))
                df.update(t)
        N = max(1, len(self.docs))
        self.idf = {t: math.log(N / (1 + v)) for t, v in df.items()}
        self.inv = defaultdict(list)
        self.norm = []
        for i, (t, _) in enumerate(self.docs):
            for w in t:
                self.inv[w].append(i)
            self.norm.append(math.sqrt(sum(self.idf[w] ** 2 for w in t)) or 1)

    def classify(self, name):
        """ফেরত: (ক্যাটাগরি, ভোটের ভাগ, সবচেয়ে কাছের মিল) — নিশ্চিত না হলে ক্যাটাগরি None।"""
        q = _toks(name)
        if not q:
            return None, 0, 0
        qn = math.sqrt(sum(self.idf.get(w, 8) ** 2 for w in q)) or 1
        sc = Counter()
        for w in q:
            L = self.inv.get(w, ())
            if not L or len(L) > 4000:  # অচেনা শব্দ, বা প্রায় সব নামেই থাকা শব্দ
                continue
            iw = self.idf[w] ** 2
            for i in L:
                sc[i] += iw
        top = sc.most_common(K)
        if not top:
            return None, 0, 0
        vote, best = Counter(), 0
        for i, s in top:
            sim = s / (qn * self.norm[i])
            best = max(best, sim)
            vote[self.docs[i][1]] += sim
        c, v = vote.most_common(1)[0]
        conf = v / sum(vote.values())
        if conf < CONF or best < SIM or (c in DEVICE_CATS and ACC.search(name)):
            return None, conf, best
        return c, conf, best


# ---- ডুপ্লিকেট-পাহারা: আমাদের আগের কোনো প্রোডাক্টের কাছাকাছি নাম হলে নতুন পাতা নয় (নিশ্চিত না হয়ে জোড়াও নয়)
_NOISE = {"ind", "official", "unofficial", "global", "version", "intact", "singapore", "usa", "uk", "hk", "china", "japan", "dubai",
          "uae", "international", "edition", "new", "original", "authentic", "genuine", "with", "and", "the", "for", "of", "in"}
_CAP = re.compile(r"^\d+(gb|tb)$")


class DupGuard:
    def __init__(self, products, live_ids):
        from web import automatch as A
        self.A = A
        self.idx = defaultdict(list)
        for pid in live_ids:
            p = products.get(pid)
            if p and p.get("category"):
                self.idx[self._bucket(p["category"], p.get("brand"), p["name"])].append(self._core(p["name"]))

    def _bucket(self, cat, brand, name):
        return cat, self.A.brand_key(brand or name.split()[0])[:4]

    def _core(self, name):
        return {w for w in self.A.signature(name.replace("/", " ")) if w not in _NOISE and not _CAP.match(w)}

    def near(self, name, cat, brand=None):
        """একই ক্যাটাগরি+ব্র্যান্ডে মূল শব্দের ৬০%+ মিল, বা এক নামের সব মূল শব্দ অন্যটায় আছে → সম্ভাব্য একই প্রোডাক্ট।"""
        c = self._core(name)
        if not c:
            return True
        for ce in self.idx.get(self._bucket(cat, brand, name), ()):
            if not ce:
                continue
            inter = len(c & ce)
            if inter / len(c | ce) >= 0.6 or (inter >= 2 and (c <= ce or ce <= c)):
                return True
        return False
