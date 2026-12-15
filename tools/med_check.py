"""ওষুধের লেখার স্বয়ংক্রিয় পরীক্ষা — বিল্ডে চলে; ভুল থাকলে সেই জেনেরিকের বিবরণ সাইটে যায় না।
১) ডোজের সংখ্যা (mg/ml/mcg/IU, "দিনে ২ বার", "৮ ঘণ্টা পর পর") লেখায় থাকা চলবে না।
২) নিরাপত্তা লেবেল আর "কারা খাবেন না"-র মধ্যে বিরোধ চলবে না (যেমন গর্ভাবস্থা নিষেধ অথচ সবুজ লেবেল)।
৩) জরুরি অংশ (ব্যবহার, কাজ, পার্শ্বপ্রতিক্রিয়া, সতর্কতা, সূত্র) থাকতে হবে।
"""
import json
import re
import sys
from pathlib import Path

D = "0-9০-৯"
DOSE = [re.compile(rf"[{D}]+(?:[.,][{D}]+)?\s*(?:mg|mcg|µg|ml|মিগ্রা|মিলিগ্রাম|মি\.লি|IU)\b", re.I),
        re.compile(rf"দিনে\s*[{D}]+\s*বার"), re.compile(rf"[{D}]+\s*ঘণ্টা\s*পর\s*পর"),
        re.compile(rf"[{D}]+\s*(?:টি|টা)\s*(?:ট্যাবলেট|ক্যাপসুল)\s*(?:করে|খান)")]
TEXT = ("uses", "how", "side", "caution", "storage", "take", "contra", "overdose", "cls")


def texts(g):
    for f in TEXT:
        if g.get(f):
            yield f, g[f]
    for k, v in (g.get("safety") or {}).items():
        yield "safety." + k, v[1]
    for f in ("serious", "tips"):
        for t in g.get(f) or []:
            yield f, t
    for sev, t in g.get("inter") or []:
        yield "inter", t


def check(g):
    errs = []
    for f in ("uses", "how", "side", "caution", "sources"):
        if not g.get(f):
            errs.append(f"'{f}' নেই")
    for f, t in texts(g):
        for rx in DOSE:
            m = rx.search(t)
            if m:
                errs.append(f"ডোজের মতো সংখ্যা ({f}): «{m.group(0)}»")
    s, contra = g.get("safety") or {}, g.get("contra") or ""
    if s:
        if "গর্ভাবস্থা" in contra and s.get("pregnancy", ["q"])[0] == "o":
            errs.append("গর্ভাবস্থা 'কারা খাবেন না'-তে আছে অথচ নিরাপত্তায় সবুজ")
        if "বুকের দুধ" in contra and s.get("breastfeeding", ["q"])[0] == "o":
            errs.append("বুকের দুধ 'কারা খাবেন না'-তে আছে অথচ নিরাপত্তায় সবুজ")
        for k, v in s.items():
            if v[0] not in ("a", "c", "q", "o"):
                errs.append(f"নিরাপত্তা '{k}'-এ অজানা লেভেল")
    return errs


def run(path):
    d = json.loads(Path(path).read_text())["generics"]
    bad = {k: e for k, g in d.items() if (e := check(g))}
    return d, bad


if __name__ == "__main__":
    d, bad = run(sys.argv[1] if len(sys.argv) > 1 else "config/med_generics.json")
    for k, e in bad.items():
        print(k, "→", "; ".join(e))
    print(f"{len(d)}টি জেনেরিক, {len(bad)}টিতে সমস্যা")
    sys.exit(1 if bad else 0)
