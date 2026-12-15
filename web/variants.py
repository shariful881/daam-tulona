"""একই মডেলের ভ্যারিয়েন্ট (রং, র‍্যাম/স্টোরেজ) এক জায়গায়।

আলাদা দামের ভ্যারিয়েন্টকে এক পাতায় মেশানো হয় না (৮GB আর ১৬GB-এর দাম এক নয়, কালো আর সায়ান টোনার আলাদা
জিনিস)। বদলে প্রতিটা ভ্যারিয়েন্টের পাতার ওপরে "এই মডেলের অন্য ভ্যারিয়েন্ট" সারি: এক ক্লিকে অন্য রং/স্টোরেজের
পাতা আর তার দাম। ফলে ক্রেতা এক জায়গা থেকেই সব ভ্যারিয়েন্ট দেখে, আর Google পাতাগুলোর সম্পর্ক বোঝে।

একই পরিবার = একই ক্যাটাগরি + একই ব্র্যান্ড + নামের বাকি সব শব্দ হুবহু এক (ক্যাপাসিটি, র‍্যাম/রম শব্দ আর রং বাদে)।
"""
import re
from collections import defaultdict

from web import automatch as A

CAP = re.compile(r"^(\d+(?:\.\d+)?)(gb|tb)$")
CAP_WORDS = {"ram", "rom", "storage", "ssd", "memory"}
MAX_FAMILY = 10  # এর বেশি হলে আসলে সিরিজ, ভ্যারিয়েন্ট নয়


def _parts(name):
    n = name.lower()
    n = re.sub(r"\b(\d{1,2})\s*(?:gb)?\s*(?:ram)?\s*[/+]\s*(\d{2,4})\s*(gb|tb)\b", r" \1gb \2\3 ", n)  # 8/256GB
    sig = A.signature(n)
    caps = sorted((w for w in sig if CAP.match(w)), key=lambda w: float(CAP.match(w)[1]) * (1024 if w.endswith("tb") else 1))
    base = frozenset(w for w in sig if not CAP.match(w) and w not in CAP_WORDS)
    cols = sorted(A.colors(name))
    return base, tuple(caps), tuple(cols)


def _label(caps, cols, other_caps, other_cols):
    bits = []
    if len(other_caps) > 1:
        bits.append("/".join(c.upper() for c in caps) or "—")
    if len(other_cols) > 1 and cols:
        bits.append(" ".join(c.title() for c in cols))
    return " · ".join(bits)


def families(items, products):
    """items: build.py-এর তালিকা (শুধু যেগুলোর পুরো পাতা আছে)। ফেরত: {pid: [ভ্যারিয়েন্ট …]} — নিজেকেসহ, ক্রমে সাজানো।"""
    groups = defaultdict(list)
    info = {}
    for pid, it in items.items():
        if not it.get("page") or it.get("state") == "gone":
            continue
        p = products[pid]
        base, caps, cols = _parts(p["name"])
        if len(base) < 2:
            continue
        info[pid] = (caps, cols)
        groups[(it["category"], A.brand_key(p.get("brand")), base)].append(pid)
    out = {}
    for ids in groups.values():
        if not (2 <= len(ids) <= MAX_FAMILY):
            continue
        all_caps = {info[x][0] for x in ids}
        all_cols = {info[x][1] for x in ids if info[x][1]}
        if len(all_caps) < 2 and len(all_cols) < 2:
            continue  # ক্যাপাসিটি/রঙে কোনো পার্থক্য নেই (অন্য কারণে আলাদা পাতা)
        if len({(info[x][0], info[x][1]) for x in ids}) < len(ids):
            continue  # দুই সদস্যের ক্যাপাসিটি+রং হুবহু এক: অন্য কিছুতে আলাদা, নিশ্চিত নয় — দেখানো নয়
        fam = []
        for x in ids:
            caps, cols = info[x]
            lab = _label(caps, cols, all_caps, all_cols)
            if not lab:
                continue
            best = items[x].get("best")
            fam.append({"id": x, "label": lab, "price": best["price"] if best else None, "in_stock": bool(best),
                        "_k": (tuple(float(CAP.match(c)[1]) * (1024 if c.endswith("tb") else 1) for c in caps), cols)})
        if len(fam) < 2:
            continue
        fam.sort(key=lambda v: v["_k"])
        for v in fam:
            v.pop("_k")
        for v in fam:
            out[v["id"]] = fam
    return out
