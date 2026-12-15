"""প্রোডাক্ট পাতার নিজস্ব লেখা: পরিচিতি, চেকলিস্ট (বাইয়িং গাইড প্রোডাক্ট ধরে মিলিয়ে), বাড়তি প্রশ্নোত্তর, মেটা ডেসক্রিপশন।

নিয়ম (মালিকের সিদ্ধান্ত, ১৫ ডিসেম্বর ২০২৬):
  - সব লেখা আমাদের নিজের স্পেক আর দাম থেকে; দোকান বা অন্য সাইটের লেখা কপি নয়
  - তথ্য না থাকলে অংশটাই বাদ (ফাঁকা কথা নয়); পরিচিতিতে অন্তত ৩টা আসল তথ্য না থাকলে লেখা হয় না
  - রায় (✅/⚠️) শুধু নিশ্চিত সংখ্যা থেকে; সন্দেহ হলে ℹ️ (শুধু তথ্য)
  - একই বাক্য হাজার পাতায় হুবহু নয়: প্রতিটা বাক্যে প্রোডাক্টের নিজস্ব সংখ্যা/নাম, শুরুর গঠন প্রোডাক্ট ধরে বদলায়
"""
import re
import zlib

BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

KIND = {
    "smartphone": "phone", "tablet": "phone",
    "laptop": "laptop", "gaming-laptop": "laptop",
    "monitor": "monitor", "gaming-monitor": "monitor", "monitor-all": "monitor",
    "ssd": "ssd", "portable-ssd": "pssd",
    "desktop-ram": "ram", "laptop-ram": "ram",
    "graphics-card": "gpu", "processor": "cpu", "power-bank": "powerbank",
    "tv": "tv", "fridge": "fridge", "ac": "ac",
    "earbuds": "audio", "headphone": "audio", "bluetooth-headphone": "audio",
    "keyboard": "keyboard", "mouse": "mouse", "cable": "cable", "smart-watch": "watch",
    "router": "router", "ups": "ups", "earphone": "audio",
    "motherboard": "mobo", "power-supply": "psu", "casing": "case", "cpu-cooler": "cooler", "casing-fan": "fan",
    "bluetooth-speaker": "speaker", "speaker": "speaker", "soundbar": "speaker", "microphone": "mic",
    "network-switch": "switch", "printer": "printer", "projector": "projector", "ip-camera": "ipcam", "gamepad": "gamepad",
}

# এক নজরের যেসব ঘরের নাম দোকান থেকে ইংরেজিতে আসে, তার বাংলা
LABEL_BN = {
    "CPU Series": "সিপিইউ সিরিজ", "Graphics Memory": "গ্রাফিক্স মেমরি", "Read Speed (Max.)": "রিড স্পিড (সর্বোচ্চ)",
    "Write Speed (Max.)": "রাইট স্পিড (সর্বোচ্চ)", "Interface(s)": "ইন্টারফেস", "Display Resolution": "রেজোলিউশন",
    "Rotatable": "ঘোরানো যায়", "Number of Pin": "পিন", "LED Lighting": "এলইডি লাইট", "Cable Length": "ক্যাবলের দৈর্ঘ্য",
    "Plug Type": "প্লাগ", "Combo Package": "প্যাকেজ", "Screen/Display Size.": "স্ক্রিন সাইজ", "Band Color": "বেল্টের রং",
    "Always On Display": "অলওয়েজ-অন ডিসপ্লে", "Capacity (Ton)": "ক্ষমতা (টন)", "Cooling Modes": "কুলিং মোড",
    "Remote Type": "রিমোট", "Mounting Mode": "লাগানোর ধরন", "Technology": "প্রযুক্তি", "Router Type": "রাউটারের ধরন",
    "Wi-Fi Generation": "ওয়াইফাই প্রজন্ম", "Load Capacity": "লোড ক্ষমতা", "Body Material": "বডি", "Protection": "সুরক্ষা",
    "Defrosting Type": "ডিফ্রস্ট", "Total Capacity": "মোট ক্ষমতা", "Freezer Position": "ফ্রিজারের অবস্থান",
    "Generation": "প্রজন্ম", "Processor Type.": "প্রসেসরের ধরন", "CPU Cache": "ক্যাশ", "Memory Clock": "মেমরি ক্লক",
    "Display Outputs": "ডিসপ্লে আউটপুট", "Style & Size": "আকার", "Click Sound": "ক্লিকের শব্দ", "Use time": "ব্যবহারের সময়",
    "Sensitivity": "সংবেদনশীলতা", "Transmission Rate": "গতি", "Signal Transmission Bandwidth": "ব্যান্ডউইথ",
    "Conductor": "পরিবাহী", "Rated Capacity": "রেটেড ক্যাপাসিটি", "Power Capacity": "পাওয়ার ক্যাপাসিটি",
    "Battery Type": "ব্যাটারির ধরন", "Shelf Material": "তাকের উপাদান", "Exterior Body Build": "বাইরের বডি",
    "Tested Latency": "টেস্টেড ল্যাটেন্সি", "Tested Voltage": "টেস্টেড ভোল্টেজ", "Form Factor (Inch)": "ফর্ম ফ্যাক্টর",
    "Wi-Fi Coverage (Approximate)": "ওয়াইফাই কভারেজ", "SIM Card Slot Included": "সিম স্লট",
    "Frequency (Hz - KHz)": "ফ্রিকোয়েন্সি", "Model": "মডেল", "Color": "রং", "Weight": "ওজন", "Warranty": "ওয়ারেন্টি",
}


def bn(x):
    if x is None:
        return ""
    s = f"{x:g}" if isinstance(x, float) else str(x)
    return s.translate(BN)


def bnc(x):  # কমাসহ পূর্ণ সংখ্যা
    return f"{int(x):,}".translate(BN)


def tk(n):
    return "৳" + f"{int(n):,}"


def pick(pid, kind, opts):
    return opts[zlib.crc32(f"{pid}|{kind}".encode()) % len(opts)]


def num(v, rx, flags=re.I):
    m = re.search(rx, v or "", flags)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except Exception:
        return None


def gb(v):
    m = re.search(r"(\d+(?:\.\d+)?)\s*(TB|GB)\b", v or "", re.I)
    if not m:
        return None
    x = float(m.group(1))
    return x * 1024 if m.group(2).upper() == "TB" else x


def gbtxt(x):
    if x is None:
        return ""
    if x >= 1024 and x % 1024 == 0:
        return f"{bn(int(x // 1024))}TB"
    return f"{bn(int(x)) if x == int(x) else bn(x)}GB"


_STOPW = {"ram", "rom", "smartphone", "phone", "mobile", "laptop", "notebook", "monitor", "display", "with", "intel", "amd", "core",
          "ryzen", "apple", "inch", "full", "fhd", "uhd", "qhd", "hd", "gaming", "desktop", "processor", "graphics", "graphic", "card",
          "ssd", "nvme", "sata", "tv", "television", "refrigerator", "power", "bank", "wireless", "bluetooth", "keyboard", "mouse",
          "earbuds", "headphone", "router", "ups", "cable", "watch", "ac", "split", "inverter", "ton", "ddr4", "ddr5", "and", "for", "&", "-"}


def short(name, n=6):
    """প্রশ্নে/বাক্যে ছোট নাম: ব্র্যান্ড + মডেল (স্পেক বা ধরনের শব্দ আসার আগে থামে), দোকানের কোড বাদ"""
    s = re.sub(r"\s*#[\w.\-/]+\s*$", "", name or "")
    s = re.sub(r"\s*\([^)]*\)", "", s)
    out = []
    ws = s.split()
    for i, w in enumerate(ws):
        wl = w.lower().strip(",")
        nxt = ws[i + 1].lower() if i + 1 < len(ws) else ""
        if i >= 2 and re.fullmatch(r"\d+(\.\d+)?", wl) and nxt in ("inch", "-inch", "ইঞ্চি", "ton", "liter", "litre", "ltr", "l"):
            break
        if i >= 2 and (wl in _STOPW or re.search(r'["”″]', w)
                       or re.fullmatch(r"\d+(\.\d+)?\s*(inch|-inch|gb|tb|hz|mah|w|mm|mp|l|ltr|ton|mhz|mt/s)", wl)):
            break
        out.append(w.strip(","))
        if len(out) >= n:
            break
    return " ".join(out).strip(" ,-/") or name


def clean(v, n=60):
    v = re.sub(r"\s+", " ", (v or "")).strip(" ,;·|")
    v = re.sub(r"^(Size|Type|Capacity)\s*:\s*", "", v, flags=re.I)
    return (v if len(v) <= n else v[:n].rsplit(" ", 1)[0]).strip(" ,;·|-")


def join_bn(parts):
    parts = [p for p in parts if p]
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " আর " + parts[-1]


class Ctx:
    def __init__(self, pid, name, brand, fr, cat_bn, extra=None):
        self.pid, self.name, self.brand, self.cat_bn = pid, name, brand or "", cat_bn
        self.fr = {k: (v or "") for k, v in (fr or [])}
        self.s = short(name)
        self.x = extra or {}

    def g(self, *labels):
        for l in labels:
            v = self.fr.get(l)
            if v and v.strip().lower() not in ("-", "n/a", "na", "unmentioned", "none"):
                return v
        return ""

    def all(self):
        return " | ".join(self.fr.values()) + " | " + self.name


OK, WARN, INFO = "ok", "warn", "info"


# ------------------------------------------------------------------ ক্যাটাগরি অনুযায়ী
def phone(c):
    ram = num(c.g("র‍্যাম"), r"(\d+)\s*GB") or num(c.name, r"\b(\d{1,2})\s*/\s*\d{2,4}\s*GB")
    sto = gb(c.g("স্টোরেজ")) or num(c.name, r"\b\d{1,2}\s*/\s*(\d{2,4})\s*GB")
    disp = c.g("ডিসপ্লে")
    size = num(disp, r"(\d{1,2}(?:\.\d{1,2})?)\s*(?:\"|”|''|inch|ইঞ্চি|-inch)") or num(disp, r"(\d{1,2}\.\d{1,2})")
    if size and not (4 <= size <= 15):
        size = None
    dtype = (re.search(r"(LTPO\s*)?(Super\s*Retina\s*XDR\s*OLED|Dynamic\s*AMOLED|AMOLED|P?OLED|IPS\s*LCD|LCD|IPS)", disp, re.I) or [None])[0]
    hz = num(disp, r"(\d{2,3})\s*Hz")
    chip = clean(re.sub(r"\s*\(.*?\)|\bchipset\b", "", c.g("প্রসেসর/চিপসেট"), flags=re.I), 40)
    bat = num(c.g("ব্যাটারি"), r"([\d,]{4,6})\s*mAh") or num(c.g("অন্যান্য ফিচার"), r"([\d,]{4,6})\s*mAh") or num(c.name, r"([\d,]{4,6})\s*mAh")
    cam = num(c.g("পেছনের ক্যামেরা"), r"(\d{2,3})\s*MP")
    os_ = clean(c.g("অপারেটিং সিস্টেম"), 25)
    net = c.g("নেটওয়ার্ক")
    g5 = bool(re.search(r"\b5G\b", net + " " + c.name)) if net else None
    chg = num(c.g("অন্যান্য ফিচার"), r"(\d{2,3})\s*W\b")
    off = c.x.get("official")
    facts = []
    if size:
        facts.append(f"{bn(size)} ইঞ্চির{(' ' + dtype) if dtype else ''} ডিসপ্লে" + (f" ({bn(int(hz))}Hz)" if hz else ""))
    if chip:
        facts.append(f"{chip} চিপসেট")
    if ram and sto:
        facts.append(f"{bn(int(ram))}GB র‍্যাম ও {gbtxt(sto)} স্টোরেজ")
    if bat:
        facts.append(f"{bnc(bat)}mAh ব্যাটারি")
    if cam:
        facts.append(f"পেছনে {bn(int(cam))}MP মূল ক্যামেরা")
    intro = None
    if len(facts) >= 3:
        lead = (pick(c.pid, "ph", [f"{c.s} {c.brand}-এর একটা {c.cat_bn}।", f"{c.brand}-এর {c.s} একটা {c.cat_bn}।"])
                if c.brand and c.brand.lower() not in c.s.lower() else f"{c.s} একটা {c.cat_bn}।")
        intro = lead + f" এতে আছে {join_bn(facts)}" + (f"; চলে {os_}-এ" if os_ else "") + (", 5G সাপোর্টসহ" if g5 else "") + "।"
    ch = []
    if ram and sto:
        if ram >= 6 and sto >= 128:
            ch.append((OK, f"র‍্যাম {bn(int(ram))}GB, স্টোরেজ {gbtxt(sto)}: কয়েক বছর আরামে চলার মতো (অন্তত ৬GB/১২৮GB দরকার)।"))
        else:
            ch.append((WARN, f"র‍্যাম {bn(int(ram))}GB, স্টোরেজ {gbtxt(sto)}: অ্যাপ আর ছবি-ভিডিওতে দ্রুত ভরে যেতে পারে (৬GB/১২৮GB হলে ভালো)।"))
    if bat:
        ch.append((OK, f"ব্যাটারি {bnc(bat)}mAh: সাধারণ ব্যবহারে সারাদিন চলার মতো।") if bat >= 5000 else
                  (WARN, f"ব্যাটারি {bnc(bat)}mAh, ৫০০০mAh-এর কম: ভারী ব্যবহারে দিনে একবারের বেশি চার্জ লাগতে পারে।"))
    if hz:
        ch.append((OK, f"{bn(int(hz))}Hz স্ক্রিন: স্ক্রল আর গেমে মসৃণ লাগে।") if hz >= 90 else
                  (INFO, f"{bn(int(hz))}Hz স্ক্রিন: সাধারণ কাজে ঠিক আছে, তবে এখন অনেক ফোনে ৯০–১২০Hz।"))
    if chg:
        ch.append((OK if chg >= 33 else INFO, f"{bn(int(chg))}W চার্জিং" + ("" if chg >= 33 else ": খুব দ্রুত নয়; পুরো চার্জে সময় বেশি লাগবে") + "।"))
    if g5 is not None:
        ch.append((OK, "5G সাপোর্ট আছে।") if g5 else (INFO, "5G নেই (4G পর্যন্ত)।"))
    if off == "official":
        ch.append((OK, "অফিসিয়াল ভার্সন পাওয়া যাচ্ছে: দেশে ব্র্যান্ডের ওয়ারেন্টি আর সার্ভিস সেন্টার।"))
    elif off == "unofficial":
        ch.append((WARN, "শুধু আনঅফিসিয়াল ভার্সন পাওয়া গেছে: ওয়ারেন্টি দোকানের, ব্র্যান্ডের সার্ভিস সেন্টার নয়।"))
    faq = []
    use = []
    if ram and ram >= 12 or re.search(r"Snapdragon\s*8|Dimensity\s*9|\bA1[7-9]|\bA2\d", chip or "", re.I):
        use.append("ভারী গেম ও মাল্টিটাস্কিং")
    if hz and hz >= 120:
        use.append("মসৃণ স্ক্রল")
    if bat and bat >= 6000:
        use.append("লম্বা ব্যাটারি ব্যাকআপ")
    if cam and cam >= 50:
        use.append("ভালো ছবি")
    if not use and ram:
        use.append("সাধারণ ব্যবহার (কল, সোশ্যাল মিডিয়া, ভিডিও)")
    if use:
        faq.append((f"{c.s} কাদের জন্য ভালো?", f"স্পেক দেখে এটা মানাবে যাদের মূল চাহিদা {join_bn(use)}।"))
    if off:
        faq.append((f"{c.s} কি অফিসিয়াল?", "আমাদের তালিকার দোকানগুলোতে অফিসিয়াল ভার্সন পাওয়া যাচ্ছে; দোকানভেদে আনঅফিসিয়ালও থাকতে পারে, দোকানের তালিকায় চিহ্ন দেখুন।"
                    if off == "official" else "আমাদের তালিকার দোকানগুলোতে এখন শুধু আনঅফিসিয়াল ভার্সন পাওয়া যাচ্ছে; ওয়ারেন্টি দোকানের নিজের।"))
    key = [f"{bn(int(ram))}/{gbtxt(sto)}" if ram and sto else "", f"{bnc(bat)}mAh" if bat else "", f"{bn(int(hz))}Hz" if hz else ""]
    return intro, ch, faq, key


def laptop(c):
    ram = num(c.g("র‍্যাম"), r"(\d+)\s*GB")
    stv = c.g("স্টোরেজ")
    sto = gb(stv)
    ssd = bool(re.search(r"SSD|NVMe|M\.2", stv, re.I)) if stv else None
    hdd = bool(re.search(r"HDD|\bRPM\b", stv, re.I)) and not ssd if stv else False
    size = num(c.g("ডিসপ্লে"), r"(\d{2}(?:\.\d)?)")
    cpu = clean(re.split(r",|\bwith\b|\(", c.g("প্রসেসর"), maxsplit=1, flags=re.I)[0], 40)
    gpu = clean(c.g("গ্রাফিক্স"), 40)
    ded = bool(re.search(r"RTX|GTX|Radeon\s*RX|Arc\s*A\d|MX\s?\d{3}", gpu or "", re.I))
    wt = num(c.g("ওজন"), r"(\d(?:\.\d+)?)\s*kg")
    os_ = clean(c.g("অপারেটিং সিস্টেম"), 25)
    facts = []
    if cpu:
        facts.append(f"{cpu} প্রসেসর")
    if ram:
        facts.append(f"{bn(int(ram))}GB র‍্যাম")
    if sto:
        facts.append(f"{gbtxt(sto)} {'SSD' if ssd else 'স্টোরেজ'}")
    if gpu:
        facts.append(f"{gpu}" + (" (আলাদা গ্রাফিক্স)" if ded else ""))
    intro = None
    if len(facts) >= 3:
        intro = (f"{c.s} একটা {bn(size) + ' ইঞ্চির ' if size else ''}{c.cat_bn}" + (f" ({c.brand})" if c.brand and c.brand.lower() not in c.s.lower() else "")
                 + f"। এতে আছে {join_bn(facts)}" + (f"; ওজন প্রায় {bn(wt)} কেজি" if wt else "") + (f"; অপারেটিং সিস্টেম {os_}" if os_ else "") + "।")
    ch = []
    if ram:
        ch.append((OK, f"র‍্যাম {bn(int(ram))}GB: ভারী কাজ আর অনেক ট্যাব একসাথে সামলাতে পারে।") if ram >= 16 else
                  (INFO, f"র‍্যাম {bn(int(ram))}GB: পড়াশোনা-অফিসে চলে; ভারী কাজে ১৬GB ভালো, পরে বাড়ানো যায় কিনা দোকানে জেনে নিন।") if ram >= 8 else
                  (WARN, f"র‍্যাম {bn(int(ram))}GB: এখনকার উইন্ডোজে ধীর লাগতে পারে, অন্তত ৮GB নিন।"))
    if sto:
        if ssd and sto >= 512:
            ch.append((OK, f"{gbtxt(sto)} SSD: দ্রুত চালু হয়, জায়গাও যথেষ্ট।"))
        elif ssd:
            ch.append((INFO, f"{gbtxt(sto)} SSD: দ্রুত, তবে জায়গা কম; বড় ফাইলের জন্য বাড়তি ড্রাইভ লাগতে পারে।"))
        elif hdd:
            ch.append((WARN, "শুধু হার্ডডিস্ক: এখনকার ব্যবহারে ধীর লাগে, SSD-ওয়ালা মডেল ভালো।"))
    if gpu:
        ch.append((OK, f"আলাদা গ্রাফিক্স ({gpu}): গেম আর ভিডিও এডিটিংয়ের জন্য।") if ded else
                  (INFO, "আলাদা গ্রাফিক্স কার্ড নেই: পড়াশোনা-অফিসে যথেষ্ট, ভারী গেমে নয়।"))
    if wt:
        if wt <= 1.5:
            ch.append((OK, f"ওজন প্রায় {bn(wt)} কেজি: হালকা, সাথে নিয়ে ঘোরার জন্য সুবিধাজনক।"))
        elif wt >= 2.3:
            ch.append((INFO, f"ওজন প্রায় {bn(wt)} কেজি: ভারী, বেশিরভাগ সময় টেবিলে রাখার জন্য ভালো।"))
    faq = []
    use = ("গেম, ভিডিও এডিটিং আর ৩D কাজ" if ded else
           "প্রোগ্রামিং, ভারী অফিস কাজ আর মাল্টিটাস্কিং" if ram and ram >= 16 else
           "পড়াশোনা, অফিসের কাজ, ব্রাউজিং আর অনলাইন ক্লাস" if ram else None)
    if use:
        faq.append((f"{c.s} কাদের জন্য ভালো?", f"স্পেক অনুযায়ী এটা মানানসই: {use}" + (", আর সাথে নিয়ে ঘোরার মতো হালকা।" if wt and wt <= 1.5 else "।")))
    if gpu:
        faq.append((f"{c.s}-এ কি আলাদা গ্রাফিক্স কার্ড আছে?", f"হ্যাঁ, {gpu}।" if ded else f"না, এতে {gpu} (প্রসেসরের সাথে থাকা গ্রাফিক্স)।"))
    key = [f"{bn(int(ram))}GB/{gbtxt(sto)}" if ram and sto else "", cpu[:22] if cpu else ""]
    return intro, ch, faq, key


def res_class(r):
    r = r or ""
    m = re.search(r"(\d{3,4})\s*[x×*]\s*(\d{3,4})", r)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    uw = " আল্ট্রাওয়াইড" if w and h and w / h > 2.2 else ""
    if h:
        if h >= 2800:
            return "৫K" + uw
        if h >= 2000:
            return "৪K" + uw
        if h >= 1400:
            return "২K" + uw
        if h >= 1000:
            return "ফুল এইচডি" + uw
        if h >= 700:
            return "এইচডি" + uw
    if re.search(r"5K|5120", r, re.I):
        return "৫K"
    if re.search(r"4K|UHD|3840", r, re.I):
        return "৪K"
    if re.search(r"WQHD|QHD|2K|1440", r, re.I):
        return "২K"
    if re.search(r"FHD|1080|Full\s*HD", r, re.I):
        return "ফুল এইচডি"
    if re.search(r"\bHD\b|768|720", r, re.I):
        return "এইচডি"
    return None


def monitor(c):
    size = num(c.g("স্ক্রিন সাইজ"), r"(\d{2}(?:\.\d{1,2})?)") or num(c.name, r"(\d{2}(?:\.\d)?)\s*(?:\"|”|inch|-inch|ইঞ্চি)")
    resv = c.g("রেজোলিউশন", "Display Resolution")
    rc = res_class(resv) or res_class(c.name)
    panel = (re.search(r"\b(Fast\s*IPS|IPS|VA|TN|QD-OLED|WOLED|OLED)\b", c.g("প্যানেল", "ডিসপ্লে"), re.I)
             or re.search(r"\b(Fast\s*IPS|IPS|VA|TN|QD-OLED|WOLED|OLED)\b", c.name, re.I) or [None])[0]
    hz = num(c.g("রিফ্রেশ রেট", "ডিসপ্লে"), r"(\d{2,3})\s*Hz") or num(c.name, r"(\d{2,3})\s*Hz")
    rt = clean(c.g("রেসপন্স টাইম"), 30)
    ports = c.g("পোর্ট", "Display Outputs")
    plist = [p for p, rx in (("HDMI", r"HDMI"), ("DisplayPort", r"DisplayPort|\bDP\b"), ("USB-C", r"Type-?C|USB-?C"), ("VGA", r"VGA|D-?Sub"))
             if re.search(rx, ports + " " + c.g("অন্যান্য ফিচার"), re.I)]
    other = c.g("অন্যান্য ফিচার")
    facts = []
    if panel:
        facts.append(f"{panel.upper() if len(panel) <= 3 else panel} প্যানেল")
    if rc:
        mres = re.search(r"\d{3,4}\s*[x×]\s*\d{3,4}", resv or "")
        facts.append(f"{rc} রেজোলিউশন" + (" (" + re.sub(r"\s+", "", mres.group(0)) + ")" if mres else ""))
    if hz:
        facts.append(f"{bn(int(hz))}Hz রিফ্রেশ রেট")
    if rt:
        facts.append(f"রেসপন্স টাইম {rt}")
    intro = None
    if size and len(facts) >= 2:
        intro = (pick(c.pid, "mo", [f"{c.s} একটা {bn(size)} ইঞ্চির {c.cat_bn}", f"{bn(size)} ইঞ্চির এই {c.cat_bn} ({c.s})"])
                 + f"; এতে {join_bn(facts)}" + (f"। কানেকশনের জন্য আছে {join_bn(plist)}" if plist else "") + "।")
    ch = []
    if size and rc and "আল্ট্রাওয়াইড" not in rc:
        if size >= 27 and rc.startswith("ফুল এইচডি"):
            ch.append((WARN, f"{bn(size)} ইঞ্চিতে ফুল এইচডি: কাছ থেকে লেখা একটু কম ধারালো লাগে; ২৭ ইঞ্চিতে ২K বেশি পরিষ্কার।"))
        elif size >= 27 and rc[:2] in ("২K", "৪K", "৫K"):
            ch.append((OK, f"{bn(size)} ইঞ্চিতে {rc}: লেখা আর ছবি পরিষ্কার দেখায়।"))
        elif size <= 24.5 and (rc.startswith("ফুল") or rc[:2] in ("২K", "৪K")):
            ch.append((OK, f"{bn(size)} ইঞ্চিতে {rc}: অফিস আর পড়াশোনায় যথেষ্ট পরিষ্কার।"))
    if panel:
        pu = panel.upper()
        ch.append((OK, "IPS প্যানেল: রং আর পাশ থেকে দেখার কোণ ভালো।") if "IPS" in pu else
                  (OK, "OLED প্যানেল: গাঢ় কালো আর উজ্জ্বল রং।") if "OLED" in pu else
                  (INFO, "VA প্যানেল: কন্ট্রাস্ট ভালো, সিনেমায় কালো গাঢ় দেখায়; পাশ থেকে রং একটু বদলায়।") if pu == "VA" else
                  (WARN, "TN প্যানেল: দ্রুত, কিন্তু রং আর দেখার কোণ দুর্বল।") if pu == "TN" else (INFO, f"প্যানেল: {panel}।"))
    if hz:
        ch.append((OK, f"{bn(int(hz))}Hz: দ্রুত গেমে মসৃণ।") if hz >= 144 else
                  (OK, f"{bn(int(hz))}Hz: সাধারণ ৬০Hz-এর চেয়ে মসৃণ, হালকা গেমেও চলে।") if hz >= 90 else
                  (INFO, f"{bn(int(hz))}Hz: অফিস আর পড়াশোনায় যথেষ্ট; দ্রুত গেমের জন্য ১৪৪Hz+ ভালো।"))
    if plist:
        ch.append((INFO, f"পোর্ট: {join_bn(plist)}। আপনার কম্পিউটারে কোনটা আছে মিলিয়ে নিন।"))
    if re.search(r"flicker", other, re.I) or re.search(r"blue\s*light", other, re.I):
        ch.append((OK, "ফ্লিকার-ফ্রি / লো-ব্লু-লাইট: লম্বা সময় দেখায় চোখের আরাম।"))
    faq = []
    use = ("দ্রুত অনলাইন গেম (FPS, রেসিং)" if hz and hz >= 144 else
           "ছবি-ভিডিও এডিটিং, ডিজাইন আর বড় স্প্রেডশিট" if rc and rc[:2] in ("২K", "৪K", "৫K") and panel and "IPS" in panel.upper() else
           "অফিস, পড়াশোনা আর সাধারণ বিনোদন" if size else None)
    if use:
        faq.append((f"{c.s} কাদের জন্য ভালো?", f"স্পেক অনুযায়ী এটা মানানসই: {use}।"))
    if plist:
        how = []
        if "HDMI" in plist:
            how.append("HDMI ক্যাবল দিয়ে প্রায় সব ল্যাপটপ-পিসির সাথে লাগানো যায়")
        if "USB-C" in plist:
            how.append("ল্যাপটপের USB-C পোর্ট ডিসপ্লে সাপোর্ট করলে এক ক্যাবলেই চলে")
        if "DisplayPort" in plist:
            how.append("গ্রাফিক্স কার্ডের সাথে DisplayPort ভালো, বেশি রিফ্রেশ রেট পাওয়া যায়")
        if "VGA" in plist and len(plist) == 1:
            how.append("শুধু VGA: পুরনো পিসিতে চলে, নতুন ল্যাপটপে অ্যাডাপ্টার লাগতে পারে")
        if how:
            faq.append((f"{c.s} ল্যাপটপ বা পিসির সাথে কীভাবে লাগাব?", "; ".join(how) + "।"))
    key = [f"{bn(size)} ইঞ্চি" if size else "", rc or "", f"{bn(int(hz))}Hz" if hz else "", panel or ""]
    return intro, ch, faq, key


def ssd(c, portable=False):
    cap = gb(c.g("ক্যাপাসিটি")) or gb(c.name)
    itf = c.g("ইন্টারফেস", "Interface(s)") + " " + c.name
    nvme = bool(re.search(r"NVMe|PCIe", itf, re.I))
    gen = num(itf, r"(?:Gen|PCIe\s*)\s*(\d)(?:\.0)?\b")
    sata = bool(re.search(r"SATA", itf, re.I)) and not nvme
    form = c.g("ফর্ম ফ্যাক্টর") + " " + c.name
    m2 = bool(re.search(r"M\.?2", form, re.I))
    rd = num(c.g("রিড স্পিড", "Read Speed (Max.)"), r"([\d,]{3,5})\s*MB")
    wr = num(c.g("রাইট স্পিড", "Write Speed (Max.)"), r"([\d,]{3,5})\s*MB")
    tbw = num(c.g("টেকসইতা (TBW/MTBF)"), r"([\d,]{2,5})\s*TBW")
    facts = []
    if cap:
        facts.append(f"{gbtxt(cap)} জায়গা")
    if not portable:
        if nvme:
            facts.append("NVMe" + (f" PCIe Gen{bn(int(gen))}" if gen else "") + " ইন্টারফেস")
        elif sata:
            facts.append("SATA ইন্টারফেস")
        if m2 or re.search(r"2\.5", form):
            facts.append("M.2 আকার" if m2 else "২.৫ ইঞ্চি আকার")
    if rd:
        facts.append(f"রিড স্পিড {bnc(rd)}MB/s পর্যন্ত" + (f", রাইট {bnc(wr)}MB/s" if wr else ""))
    if tbw:
        facts.append(f"লেখার সীমা {bnc(tbw)}TBW")
    intro = None
    if len(facts) >= 3 or (portable and len(facts) >= 2):
        intro = f"{c.s} একটা {'পোর্টেবল (বাইরের) ' if portable else ''}এসএসডি; এতে {join_bn(facts)}।"
    ch = []
    if cap:
        ch.append((OK, f"{gbtxt(cap)}: উইন্ডোজ, প্রোগ্রাম আর গেমের জন্য যথেষ্ট জায়গা।") if cap >= 900 else
                  (OK, f"{gbtxt(cap)}: উইন্ডোজ আর দরকারি প্রোগ্রামের জন্য যথেষ্ট।") if cap >= 480 else
                  (INFO, f"{gbtxt(cap)}: শুধু উইন্ডোজ চালানোর জন্য ঠিক আছে, ফাইল রাখতে আরেকটা ড্রাইভ লাগবে।") if cap >= 240 else
                  (WARN, f"{gbtxt(cap)}: এখনকার ব্যবহারে জায়গা খুব কম।"))
    if not portable:
        if nvme:
            ch.append((OK, "NVMe: SATA এসএসডির চেয়ে কয়েক গুণ দ্রুত।"))
            ch.append((INFO, "লাগাতে মাদারবোর্ড/ল্যাপটপে M.2 NVMe স্লট লাগবে" + (f"; Gen{bn(int(gen))} পুরনো বোর্ডে কম গতিতে চলে।" if gen and gen >= 4 else "।")))
        elif sata:
            ch.append((INFO, "SATA: পুরনো ল্যাপটপ-পিসিতেও চলে; গতি ~৫৫০MB/s পর্যন্ত, NVMe-র চেয়ে কম।"))
    if tbw:
        ch.append((INFO, f"লেখার সীমা {bnc(tbw)}TBW: যত বেশি, তত বেশি দিন টেকে।"))
    faq = []
    if not portable and (nvme or sata):
        faq.append((f"{c.s} কোন ল্যাপটপ বা পিসিতে লাগবে?",
                    "যেসব ল্যাপটপ বা মাদারবোর্ডে M.2 NVMe স্লট আছে, সেগুলোতে।" if nvme else
                    ("যেসব ল্যাপটপ বা মাদারবোর্ডে M.2 SATA সাপোর্ট আছে, সেগুলোতে।" if m2 else
                     "২.৫ ইঞ্চি SATA স্লট আছে এমন প্রায় সব ল্যাপটপ আর ডেস্কটপে (ডেস্কটপে SATA ক্যাবল লাগে)।")))
    key = [gbtxt(cap) if cap else "", ("NVMe" if nvme else "SATA" if sata else ""), f"{bnc(rd)}MB/s" if rd else ""]
    return intro, ch, faq, key


def ram(c, laptop_ram=False):
    cap = num(c.g("ক্যাপাসিটি"), r"(\d+)\s*GB") or num(c.name, r"(\d+)\s*GB")
    typ = (re.search(r"DDR\d", c.g("টাইপ") + " " + c.name, re.I) or [None])[0]
    mhz = num(c.g("স্পিড (বাস)"), r"(\d{4})") or num(c.name, r"(\d{4})\s*(?:MHz|MT)")
    cl = num(c.g("ল্যাটেন্সি"), r"^(\d{2})") or num(c.name, r"\bCL\s?(\d{2})")
    rgb = bool(re.search(r"RGB", c.g("হিটসিংক / RGB") + c.name, re.I))
    facts = [x for x in (f"{bn(int(cap))}GB" if cap else "", typ.upper() if typ else "", f"{bnc(mhz)}MHz স্পিড" if mhz else "",
                         f"ল্যাটেন্সি CL{bn(int(cl))}" if cl else "") if x]
    intro = None
    if len(facts) >= 3:
        intro = (f"{c.s} একটা {'ল্যাপটপের (SO-DIMM)' if laptop_ram else 'ডেস্কটপের'} র‍্যাম: {join_bn(facts)}"
                 + (", সাথে RGB লাইট" if rgb else "") + "।")
    ch = []
    if typ:
        ch.append((INFO, f"{typ.upper()}: আপনার {'ল্যাপটপ' if laptop_ram else 'মাদারবোর্ড'} {typ.upper()} সাপোর্ট করতে হবে; DDR4 আর DDR5 একটা আরেকটার জায়গায় লাগে না।"))
    if cap:
        ch.append((OK, f"{bn(int(cap))}GB: গেম আর এডিটিংয়েও যথেষ্ট।") if cap >= 16 else
                  (INFO, f"{bn(int(cap))}GB: দুটো একই স্টিক মিলিয়ে (ডুয়াল চ্যানেল) নিলে গতি বেশি পাবেন।") if cap >= 8 else
                  (WARN, f"{bn(int(cap))}GB: এখনকার ব্যবহারে কম; অন্তত ৮GB নিন বা আরেকটা স্টিক যোগ করুন।"))
    ch.append((INFO, "ল্যাপটপের র‍্যাম (SO-DIMM): ডেস্কটপে লাগে না।") if laptop_ram else (INFO, "ডেস্কটপের র‍্যাম (DIMM): ল্যাপটপে লাগে না।"))
    faq = []
    if typ:
        faq.append((f"{c.s} কোন {'ল্যাপটপে' if laptop_ram else 'মাদারবোর্ডে'} চলবে?",
                    f"যেগুলো {typ.upper()} {'SO-DIMM ' if laptop_ram else ''}র‍্যাম সাপোর্ট করে" + (f"; বোর্ড {bnc(mhz)}MHz সাপোর্ট না করলে কম গতিতে চলবে" if mhz else "") + "।"))
    key = [f"{bn(int(cap))}GB" if cap else "", typ.upper() if typ else "", f"{bnc(mhz)}MHz" if mhz else ""]
    return intro, ch, faq, key


def gpu(c):
    chip = clean(c.g("জিপিইউ"), 30)
    vr = num(c.g("ভিডিও মেমরি", "মেমোরি"), r"(\d+)\s*GB") or num(c.name, r"(\d+)\s*GB")
    vtype = (re.search(r"GDDR\d+X?", c.g("ভিডিও মেমরি", "মেমোরি") + " " + c.name, re.I) or [None])[0]
    bus = num(c.g("মেমরি বাস"), r"(\d{2,4})")
    cores = num(c.g("CUDA / স্ট্রিম কোর"), r"([\d,]{3,6})")
    psu = num(c.g("সুপারিশকৃত PSU"), r"(\d{3,4})")
    pcon = clean(c.g("পাওয়ার কানেক্টর"), 30)
    ln = num(c.g("দৈর্ঘ্য / আকার"), r"(\d{3})(?:\.\d+)?\s*mm") or num(c.g("দৈর্ঘ্য / আকার"), r"(\d{3})")
    facts = [x for x in (f"{chip} চিপ" if chip else "", f"{bn(int(vr))}GB{(' ' + vtype.upper()) if vtype else ''} ভিডিও মেমরি" if vr else "",
                         f"{bn(int(bus))}-বিট মেমরি বাস" if bus else "", f"{bnc(cores)} কোর" if cores else "") if x]
    intro = f"{c.s} একটা গ্রাফিক্স কার্ড; এতে {join_bn(facts)}।" if len(facts) >= 3 else None
    ch = []
    if vr:
        ch.append((OK, f"{bn(int(vr))}GB ভিডিও মেমরি: নতুন গেম আর এডিটিংয়ে যথেষ্ট।") if vr >= 8 else
                  (WARN, f"{bn(int(vr))}GB ভিডিও মেমরি: নতুন গেমে সেটিং কমাতে হতে পারে (৮GB হলে ভালো)।"))
    if psu:
        ch.append((INFO, f"অন্তত {bnc(psu)}W পাওয়ার সাপ্লাই লাগবে (নির্মাতার সুপারিশ)" + (f", কানেক্টর {pcon}" if pcon else "") + "।"))
    elif pcon:
        ch.append((INFO, f"পাওয়ার কানেক্টর: {pcon}; পাওয়ার সাপ্লাইয়ে আছে কিনা মিলিয়ে নিন।"))
    if ln:
        ch.append((INFO, f"দৈর্ঘ্য প্রায় {bnc(ln)}mm: কেসিংয়ে এতটা জায়গা আছে কিনা মিলিয়ে নিন।"))
    faq = []
    if psu:
        faq.append((f"{c.s}-এর জন্য কত ওয়াটের পাওয়ার সাপ্লাই লাগবে?", f"নির্মাতার সুপারিশ অন্তত {bnc(psu)}W; প্রসেসর বেশি বিদ্যুৎ নিলে আরও একটু বেশি ভালো।"))
    key = [chip or "", f"{bn(int(vr))}GB" if vr else ""]
    return intro, ch, faq, key


def cpu(c):
    ct = c.g("কোর / থ্রেড")
    cores = num(ct, r"^(\d{1,3})")
    thr = num(ct, r"·\s*(\d{1,3})")
    if thr and cores and thr < cores:
        thr = None
    bc = num(c.g("সর্বোচ্চ ক্লক"), r"(\d\.\d{1,2})")
    boost = f"{bn(bc)}GHz" if bc else ""
    cmb = num(c.g("ক্যাশ", "CPU Cache"), r"(\d{1,3}(?:\.\d)?)\s*MB")
    cache = f"{bn(cmb)}MB" if cmb else ""
    tdp = num(c.g("TDP (বিদ্যুৎ)"), r"(\d{2,3})\s*W")
    sock = (re.search(r"(LGA\s?\d{3,4}|AM[45]|sTR\d|FM2\+?)", c.g("সকেট") + " " + c.name, re.I) or [None])[0]
    ig = c.g("বিল্ট-ইন গ্রাফিক্স")
    nof = bool(re.search(r"\b\d{4,5}K?F\b", c.name)) or bool(re.search(r"^(no|none|not)", ig.strip(), re.I)) if (ig or re.search(r"\d{4,5}K?F\b", c.name)) else None
    cool = c.g("কুলার সাথে")
    facts = [x for x in (f"{bn(int(cores))} কোর" + (f" / {bn(int(thr))} থ্রেড" if thr else "") if cores else "", f"সর্বোচ্চ ক্লক {boost}" if boost else "",
                         f"ক্যাশ {cache}" if cache else "", f"TDP {bn(int(tdp))}W" if tdp else "") if x]
    intro = (f"{c.s} একটা প্রসেসর; এতে {join_bn(facts)}" + (f", সকেট {sock.upper()}" if sock else "") + "।") if len(facts) >= 3 else None
    ch = []
    if sock:
        ch.append((INFO, f"সকেট {sock.upper()}: একই সকেটের মাদারবোর্ড লাগবে।"))
    if nof is True:
        ch.append((WARN, "বিল্ট-ইন গ্রাফিক্স নেই: ডিসপ্লে চালাতে আলাদা গ্রাফিক্স কার্ড লাগবে।"))
    elif nof is False and ig:
        ch.append((OK, f"বিল্ট-ইন গ্রাফিক্স ({clean(ig, 28)}) আছে: গ্রাফিক্স কার্ড ছাড়াও চলবে।"))
    if cool:
        if re.search(r"not|no\b|without", cool, re.I):
            ch.append((WARN, "বক্সে কুলার নেই: আলাদা কুলার কিনতে হবে।"))
        elif re.search(r"includ|yes|with", cool, re.I):
            ch.append((OK, "বক্সে কুলার আছে।"))
    if cores:
        ch.append((OK, f"{bn(int(cores))} কোর: গেম, এডিটিং আর মাল্টিটাস্কিংয়ে ভালো।") if cores >= 6 else
                  (INFO, f"{bn(int(cores))} কোর: অফিস আর সাধারণ কাজে যথেষ্ট।"))
    faq = []
    if sock:
        faq.append((f"{c.s} কোন মাদারবোর্ডে চলবে?", f"{sock.upper()} সকেটের মাদারবোর্ডে; বোর্ডের চিপসেট এই প্রজন্ম সাপোর্ট করে কিনা (BIOS আপডেটসহ) মিলিয়ে নিন।"))
    if nof is not None:
        faq.append((f"{c.s} কি গ্রাফিক্স কার্ড ছাড়া চলবে?", "না, এতে বিল্ট-ইন গ্রাফিক্স নেই; আলাদা গ্রাফিক্স কার্ড লাগবে।" if nof else "হ্যাঁ, বিল্ট-ইন গ্রাফিক্স দিয়ে ডিসপ্লে চলবে; ভারী গেমের জন্য আলাদা কার্ড ভালো।"))
    key = [f"{bn(int(cores))} কোর" if cores else "", sock.upper() if sock else ""]
    return intro, ch, faq, key


def powerbank(c):
    mah = num(c.g("ক্যাপাসিটি", "Rated Capacity", "Power Capacity"), r"([\d,]{4,6})\s*mAh") or num(c.name, r"([\d,]{4,6})\s*mAh")
    wh = num(c.g("ক্যাপাসিটি", "Power Capacity") + " " + c.name, r"(\d{2,3}(?:\.\d+)?)\s*Wh")
    out = num(c.g("সর্বোচ্চ আউটপুট", "পোর্ট") + " " + c.name, r"(\d{2,3})\s*W\b")
    wl = c.g("ওয়্যারলেস চার্জিং") or ("Magnetic" if re.search(r"magsafe|magnetic|wireless", c.name, re.I) else "")
    if mah and not wh:
        wh = round(mah * 3.7 / 1000, 1)
    facts = [x for x in (f"{bnc(mah)}mAh ক্যাপাসিটি" if mah else "", f"সর্বোচ্চ {bn(int(out))}W আউটপুট" if out else "",
                         "ওয়্যারলেস/ম্যাগনেটিক চার্জিং" if wl else "") if x]
    intro = f"{c.s} একটা পাওয়ার ব্যাংক; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch, faq = [], []
    if mah:
        times = round(mah * 0.65 / 5000 * 2) / 2
        ch.append((INFO, f"{bnc(mah)}mAh: সাধারণ ৫০০০mAh-এর ফোন প্রায় {bn(times)} বার পুরো চার্জ হওয়ার কথা (রূপান্তরে কিছু শক্তি খরচ হয়)।"))
        faq.append((f"{c.s} দিয়ে ফোন কতবার চার্জ হবে?", f"৫০০০mAh ব্যাটারির ফোন মোটামুটি {bn(times)} বার; ছোট ব্যাটারির ফোন আরও বেশিবার।"))
    if out:
        ch.append((OK, f"{bn(int(out))}W আউটপুট: অনেক ল্যাপটপও চার্জ হতে পারে (USB-C PD সাপোর্ট করলে)।") if out >= 45 else
                  (OK, f"{bn(int(out))}W: বেশিরভাগ ফোন দ্রুত চার্জ হয়।") if out >= 20 else
                  (INFO, f"{bn(int(out))}W: সাধারণ গতিতে চার্জ হয়, ফাস্ট চার্জিং নয়।"))
    if wh:
        ok = wh <= 100
        ch.append((OK if ok else WARN, f"প্রায় {bn(wh)}Wh: " + ("বিমানে সাধারণত হাতে নেওয়া যায় (১০০Wh-এর কম); এয়ারলাইনের নিয়ম মিলিয়ে নিন।" if ok else "১০০Wh-এর বেশি, বিমানে নেওয়ায় নিষেধ থাকতে পারে।")))
        faq.append((f"{c.s} কি বিমানে নেওয়া যাবে?", f"এর শক্তি প্রায় {bn(wh)}Wh; " + ("১০০Wh-এর কম হওয়ায় সাধারণত হাতের ব্যাগে নেওয়া যায়, তবে এয়ারলাইনের নিয়ম মিলিয়ে নিন।" if ok else "১০০Wh-এর বেশি, তাই অনেক এয়ারলাইনে অনুমতি লাগে বা নিষেধ।")))
    key = [f"{bnc(mah)}mAh" if mah else "", f"{bn(int(out))}W" if out else ""]
    return intro, ch, faq, key


def tv(c):
    size = num(c.g("স্ক্রিন সাইজ"), r"(\d{2,3})") or num(c.name, r"(\d{2,3})\s*(?:\"|”|inch|-inch|ইঞ্চি)")
    rc = res_class(c.g("রেজোলিউশন") + " " + c.name)
    os_ = clean(c.g("স্মার্ট / অপারেটিং সিস্টেম"), 25)
    smart = bool(os_) and not re.search(r"^(no|non)", os_, re.I)
    dt = (re.search(r"QD-?OLED|OLED|QLED|Mini\s*LED|NanoCell|LED", c.g("ডিসপ্লে ধরন", "ডিসপ্লে") + " " + c.name, re.I) or [None])[0]
    snd = num(c.g("সাউন্ড"), r"(\d{2,3})\s*W")
    facts = [x for x in (f"{rc} রেজোলিউশন" if rc else "", f"{dt} ডিসপ্লে" if dt else "", f"{os_} স্মার্ট সিস্টেম" if smart else "",
                         f"{bn(int(snd))}W সাউন্ড" if snd else "") if x]
    intro = f"{c.s} একটা {bn(int(size))} ইঞ্চির টিভি; এতে {join_bn(facts)}।" if size and len(facts) >= 2 else None
    ch, faq = [], []
    if size:
        room = ("ছোট ঘর বা বেডরুম (৪–৬ ফুট দূর থেকে দেখা)" if size <= 32 else "মাঝারি ঘর (৫–৭ ফুট দূর থেকে)" if size <= 43 else
                "৭–১০ ফুট দূর থেকে দেখার মতো বসার ঘর" if size <= 55 else "বড় বসার ঘর (৯ ফুট বা বেশি দূর থেকে)")
        ch.append((INFO, f"{bn(int(size))} ইঞ্চি: {room}।"))
        faq.append((f"{c.s} কত বড় ঘরের জন্য?", f"{bn(int(size))} ইঞ্চির টিভি সাধারণত উপযোগী: {room}।"))
        if rc:
            ch.append((OK, f"{rc}: এই সাইজে ছবি ধারালো দেখায়।") if size < 43 or rc[:2] in ("৪K", "৫K") else
                      (WARN, f"{bn(int(size))} ইঞ্চিতে {rc}: কাছ থেকে ছবি কম ধারালো; এই সাইজে ৪K ভালো।"))
    if os_:
        ch.append((OK, f"স্মার্ট টিভি ({os_}): ইউটিউবসহ অ্যাপ চালানো যায়; কোন অ্যাপ চলে দেখে নিন।") if smart else (INFO, "স্মার্ট টিভি নয়: অ্যাপের জন্য আলাদা বক্স লাগবে।"))
    key = [f"{bn(int(size))} ইঞ্চি" if size else "", rc or ""]
    return intro, ch, faq, key


def fridge(c):
    lit = num(c.g("মোট ক্ষমতা", "Total Capacity"), r"(\d{2,4})") or num(c.name, r"(\d{2,4})\s*(?:L\b|Ltr|Liter|Litre|লিটার)")
    typ = c.g("ধরন", "Defrosting Type")
    nf = bool(re.search(r"no.?frost|non.?frost|frost.?free", typ + c.name, re.I)) if typ or re.search(r"frost", c.name, re.I) else None
    inv = c.g("ইনভার্টার")
    inverter = None if not inv else not bool(re.search(r"^(না|no|non)", inv.strip(), re.I))
    door = c.g("দরজা")
    facts = [x for x in (f"{bnc(lit)} লিটার মোট ক্ষমতা" if lit else "", ("নো-ফ্রস্ট (বরফ জমে না)" if nf else "ডাইরেক্ট কুল") if nf is not None else "",
                         ("ইনভার্টার কম্প্রেসর" if inverter else "নন-ইনভার্টার") if inverter is not None else "",
                         f"{'দুই' if re.search('double|two|2', door, re.I) else ''}দরজা".strip() if door and re.search('double|two|2', door, re.I) else "") if x]
    intro = f"{c.s} একটা ফ্রিজ; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch, faq = [], []
    if lit:
        fam = "১–২ জনের পরিবার" if lit < 200 else "২–৩ জনের পরিবার" if lit < 250 else "৪–৬ জনের পরিবার" if lit <= 350 else "৬ জনের বেশি সদস্যের বড় পরিবার"
        ch.append((INFO, f"{bnc(lit)} লিটার: সাধারণত {fam}ের জন্য যথেষ্ট।"))
        faq.append((f"{c.s} কত জনের পরিবারের জন্য?", f"{bnc(lit)} লিটারের ফ্রিজ সাধারণত {fam}ের জন্য মানানসই।"))
    if inverter is not None:
        ch.append((OK, "ইনভার্টার কম্প্রেসর: বিদ্যুৎ কম খায়, ভোল্টেজের ওঠানামায় ভালো চলে।") if inverter else (INFO, "নন-ইনভার্টার: বিদ্যুৎ বিল ইনভার্টারের চেয়ে কিছুটা বেশি আসতে পারে।"))
    if nf is not None:
        ch.append((OK, "নো-ফ্রস্ট: বরফ জমে না, ডিফ্রস্ট করতে হয় না।") if nf else (INFO, "ডাইরেক্ট কুল: মাঝে মাঝে বরফ ছাড়াতে হয়, দাম সাধারণত কম।"))
    key = [f"{bnc(lit)} লিটার" if lit else "", "ইনভার্টার" if inverter else ""]
    return intro, ch, faq, key


def ac(c):
    ton = num(c.g("ক্ষমতা (টন)", "Capacity (Ton)"), r"(\d(?:\.\d)?)") or num(c.name, r"(\d(?:\.\d)?)\s*Ton")
    inv = c.g("ইনভার্টার", "Technology") + " " + c.name
    inverter = None if not inv.strip() else (not bool(re.search(r"non.?inverter", inv, re.I)) and bool(re.search(r"inverter", inv, re.I)))
    btu = num(c.g("কুলিং ক্ষমতা (BTU)"), r"([\d,]{4,6})")
    gas = clean(c.g("রেফ্রিজারেন্ট গ্যাস"), 10)
    room = clean(c.g("কত বড় ঘরের জন্য"), 30)
    facts = [x for x in (("ইনভার্টার" if inverter else "নন-ইনভার্টার") if inverter is not None else "", f"{bnc(btu)} BTU কুলিং" if btu else "",
                         f"{gas} গ্যাস" if gas else "") if x]
    intro = f"{c.s} একটা {bn(ton)} টনের এসি; এতে {join_bn(facts)}।" if ton and len(facts) >= 2 else None
    ch, faq = [], []
    if ton:
        rm = room or ("১২০–১৫০ বর্গফুট" if ton <= 1 else "১৫০–২২০ বর্গফুট" if ton <= 1.5 else "২২০ বর্গফুটের বেশি")
        ch.append((INFO, f"{bn(ton)} টন: সাধারণত {rm} ঘরের জন্য।"))
        faq.append((f"{c.s} কত বড় ঘরের জন্য?", f"{bn(ton)} টনের এসি সাধারণত {rm} ঘরের জন্য; রোদ বেশি পড়া বা ছাদের নিচের ঘরে একটু বেশি ক্ষমতা লাগে।"))
    if inverter is not None:
        ch.append((OK, "ইনভার্টার: বিদ্যুৎ বিল উল্লেখযোগ্যভাবে কম আসে।") if inverter else (INFO, "নন-ইনভার্টার: দাম কম, তবে বিদ্যুৎ বিল বেশি আসে।"))
    key = [f"{bn(ton)} টন" if ton else "", "ইনভার্টার" if inverter else ""]
    return intro, ch, faq, key


def audio(c, kind_bn):
    anc_v = c.g("নয়েজ ক্যান্সেলেশন")
    anc = bool(re.search(r"ANC|active|hybrid|noise\s*cancel", anc_v + " " + c.name, re.I)) and not re.search(r"^(no|none)", anc_v.strip(), re.I)
    enc_only = bool(re.search(r"\bENC\b", anc_v)) and not re.search(r"ANC|active", anc_v, re.I)
    hours = None
    bv = c.g("ব্যাটারি / প্লেটাইম", "Use time")
    hs = [float(x) for x in re.findall(r"(\d{1,3})\s*(?:H\b|hours?|hrs?|ঘণ্টা)", bv, re.I)]
    if hs:
        hours = max(hs)
    bt = num(c.g("ব্লুটুথ ভার্সন", "কানেকশন") + " " + c.name, r"(?:Bluetooth|BT|V)\s*(\d\.\d)")
    ip = (re.search(r"IP[X\d]\d", c.g("পানি প্রতিরোধ") + " " + c.name, re.I) or [None])[0]
    drv = num(c.g("ড্রাইভার"), r"(\d{1,2}(?:\.\d)?)\s*mm")
    wired = bool(re.search(r"3\.5\s*mm|wired|jack", c.g("কানেকশন"), re.I)) and not re.search(r"wireless|bluetooth", c.g("কানেকশন"), re.I)
    facts = [x for x in (f"{bn(drv)}mm ড্রাইভার" if drv else "", f"ব্লুটুথ {bn(bt)}" if bt else ("তারযুক্ত (৩.৫mm)" if wired else ""),
                         "অ্যাকটিভ নয়েজ ক্যান্সেলেশন (ANC)" if anc else "", f"{ip.upper()} পানিরোধী" if ip else "",
                         f"{bn(int(hours))} ঘণ্টা পর্যন্ত ব্যাটারি" if hours else "") if x]
    intro = f"{c.s} একটা {kind_bn}; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch, faq = [], []
    if anc_v or anc:
        ch.append((OK, "ANC আছে: রাস্তায়, বাসে বাইরের শব্দ অনেক কমে।") if anc else
                  (INFO, "শুধু ENC (কলের সময় শব্দ কমায়), গান শোনায় বাইরের শব্দ কমায় না।") if enc_only else (INFO, "অ্যাকটিভ নয়েজ ক্যান্সেলেশন নেই।"))
        faq.append((f"{c.s}-এ কি নয়েজ ক্যান্সেলেশন আছে?", "হ্যাঁ, অ্যাকটিভ নয়েজ ক্যান্সেলেশন (ANC) আছে।" if anc else
                    "শুধু কলের জন্য ENC আছে, গান শোনার সময়ের ANC নেই।" if enc_only else "না, অ্যাকটিভ নয়েজ ক্যান্সেলেশন নেই।"))
    if hours:
        ch.append((OK, f"মোট {bn(int(hours))} ঘণ্টা পর্যন্ত চলার কথা।") if hours >= 24 else (INFO, f"মোট {bn(int(hours))} ঘণ্টা পর্যন্ত চলার কথা।"))
    if bt:
        ch.append((OK, f"ব্লুটুথ {bn(bt)}: নতুন ভার্সন, কানেকশন স্থির থাকে।") if bt >= 5.3 else (INFO, f"ব্লুটুথ {bn(bt)}।"))
    if ip:
        ch.append((OK, f"{ip.upper()}: ঘাম আর হালকা পানিতে সমস্যা নেই।"))
    key = ["ANC" if anc else "", f"{bn(int(hours))} ঘণ্টা" if hours else ""]
    return intro, ch, faq, key


SWITCH = {"blue": ("নীল", "চাপলে ক্লিক শব্দ হয়; টাইপে মজা, তবে পাশের মানুষের বিরক্তি লাগতে পারে"),
          "red": ("লাল", "হালকা আর প্রায় নিঃশব্দ, গেমে দ্রুত চাপা যায়"),
          "brown": ("বাদামি", "মাঝামাঝি: হালকা টের পাওয়া যায়, শব্দ কম"),
          "black": ("কালো", "শক্ত চাপ লাগে, নিঃশব্দ"), "yellow": ("হলুদ", "হালকা আর মসৃণ, গেমের জন্য"),
          "silver": ("সিলভার", "খুব হালকা আর দ্রুত, গেমের জন্য")}


def keyboard(c):
    typ = c.g("ধরন")
    mech = bool(re.search(r"mechanical", typ + " " + c.name, re.I))
    memb = bool(re.search(r"membrane", typ + " " + c.name, re.I))
    con = c.g("কানেকশন", "ইন্টারফেস")
    wl = bool(re.search(r"wireless|bluetooth|2\.4", con + " " + c.name, re.I))
    sw = (re.search(r"\b(blue|red|brown|black|yellow|silver)\b", c.g("সুইচ") + " " + c.name, re.I) or [None])[0]
    bl = c.g("ব্যাকলাইট")
    lay = clean(c.g("লেআউট / কী"), 30)
    bang = c.g("বাংলা লেখা")
    facts = [x for x in (("মেকানিক্যাল" if mech else "মেমব্রেন") if (mech or memb) else "", ("ওয়্যারলেস" if wl else "তারযুক্ত") if con else "",
                         f"{SWITCH[sw.lower()][0]} সুইচ" if sw else "", f"লেআউট {lay}" if lay and not lay.isdigit() else (f"{bn(int(lay))}টি কী" if lay and lay.isdigit() else ""),
                         ("ব্যাকলাইট" if re.search(r"^yes", bl, re.I) else f"{clean(bl, 15)} ব্যাকলাইট") if bl and not re.search(r"^no", bl, re.I) else "", "কিক্যাপে বাংলা অক্ষর" if re.search(r"bangla|বাংলা", bang, re.I) else "") if x]
    intro = f"{c.s} একটা কিবোর্ড; {join_bn(facts)}।" if len(facts) >= 3 else None
    ch, faq = [], []
    if mech:
        ch.append((OK, "মেকানিক্যাল: টেকসই, টাইপে আরাম।"))
    elif memb:
        ch.append((INFO, "মেমব্রেন: নরম চাপ আর কম শব্দ, দাম কম; মেকানিক্যালের মতো টেকসই নয়।"))
    if sw:
        nm, d = SWITCH[sw.lower()]
        ch.append((INFO, f"{nm} সুইচ: {d}।"))
        faq.append((f"{c.s}-এর {nm} সুইচ কেমন?", f"{nm} সুইচ {d}।"))
    if con:
        ch.append((INFO, "ওয়্যারলেস: ব্যাটারি আর কানেকশন (ব্লুটুথ/২.৪GHz) দেখে নিন।") if wl else (INFO, "তারযুক্ত: চার্জের ঝামেলা নেই, ল্যাগ নেই।"))
    if bang:
        ch.append((OK, "কিক্যাপে বাংলা অক্ষর আছে।") if re.search(r"bangla|বাংলা", bang, re.I) else (INFO, "কিক্যাপে বাংলা অক্ষর নেই।"))
    key = [("মেকানিক্যাল" if mech else ""), (f"{SWITCH[sw.lower()][0]} সুইচ" if sw else ""), ("ওয়্যারলেস" if wl else "")]
    return intro, ch, faq, key


def mouse(c):
    con = c.g("কানেকশন", "ইন্টারফেস", "টাইপ")
    wl = bool(re.search(r"wireless|bluetooth|2\.4|dongle", con + " " + c.name, re.I))
    dpi = num(c.g("DPI") + " " + c.name, r"([\d,]{3,6})\s*DPI")
    btn = num(c.g("বাটন"), r"(\d{1,2})")
    sen = clean(c.g("সেন্সর"), 25)
    wt = num(c.g("ওজন"), r"(\d{2,3})\s*g")
    facts = [x for x in (("ওয়্যারলেস" if wl else "তারযুক্ত") if con else "", f"সর্বোচ্চ {bnc(dpi)} DPI" if dpi else "", f"{bn(int(btn))}টি বাটন" if btn else "",
                         f"সেন্সর {sen}" if sen and not re.search(r"^optical", sen, re.I) else "", f"ওজন {bn(int(wt))} গ্রাম" if wt else "") if x]
    intro = f"{c.s} একটা মাউস; {join_bn(facts)}।" if len(facts) >= 3 else None
    ch = []
    if dpi:
        ch.append((OK, f"{bnc(dpi)} DPI: গেম আর বড় স্ক্রিনে দ্রুত চলে।") if dpi >= 6400 else (INFO, f"{bnc(dpi)} DPI: অফিস আর সাধারণ কাজে যথেষ্ট।"))
    if wt:
        ch.append((OK, f"ওজন {bn(int(wt))} গ্রাম: হালকা, গেমে দ্রুত নাড়ানো যায়।") if wt <= 70 else (INFO, f"ওজন {bn(int(wt))} গ্রাম।"))
    if con:
        ch.append((INFO, "ওয়্যারলেস: ব্যাটারি কতদিন চলে আর রিসিভারের ধরন দেখে নিন।") if wl else (INFO, "তারযুক্ত: চার্জ বা ব্যাটারির ঝামেলা নেই।"))
    return intro, ch, [], [("ওয়্যারলেস" if wl else ""), (f"{bnc(dpi)} DPI" if dpi else "")]


def cable(c):
    typ = clean(c.g("ধরন"), 25)
    _lm = re.search(r"(\d+(?:\.\d+)?)\s*(m\b|meters?|metres?|cm|mm|ft|feet)", c.g("দৈর্ঘ্য") + " " + c.name, re.I)
    ln = (bn(float(_lm.group(1))) + " " + {"m": "মিটার", "cm": "সেমি", "mm": "মিমি", "ft": "ফুট", "feet": "ফুট"}.get(_lm.group(2).lower().rstrip("s").replace("meter", "m").replace("metre", "m"), "মিটার")) if _lm else ""
    sp = c.g("স্পিড / চার্জিং", "Transmission Rate", "Signal Transmission Bandwidth") + " " + c.name
    mbps = num(sp, r"(\d{3,4})\s*Mbps")
    gbps = num(sp, r"(\d{1,3})\s*Gbps")
    w = num(sp, r"(\d{2,3})\s*W\b")
    facts = [x for x in (f"{typ} ক্যাবল" if typ else "", f"দৈর্ঘ্য {ln}" if ln else "", (f"{bn(int(gbps))}Gbps গতি" if gbps else f"{bnc(mbps)}Mbps গতি" if mbps else ""),
                         f"{bn(int(w))}W চার্জিং" if w else "") if x]
    intro = f"{c.s}: {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if mbps and mbps <= 480 and not gbps:
        ch.append((INFO, "৪৮০Mbps (USB 2.0 গতি): চার্জিংয়ে ঠিক আছে, বড় ফাইল কপি ধীর হবে।"))
    if gbps and re.search(r"HDMI", typ + c.name, re.I):
        ch.append((OK, f"{bn(int(gbps))}Gbps: " + ("৪K ১২০Hz/৮K পর্যন্ত চালানোর মতো (HDMI 2.1)।" if gbps >= 40 else "৪K ৬০Hz পর্যন্ত চালানোর মতো।" if gbps >= 18 else "ফুল এইচডির জন্য যথেষ্ট।")))
    elif gbps:
        ch.append((OK, f"{bn(int(gbps))}Gbps: দ্রুত ফাইল কপি।"))
    if w:
        ch.append((OK, f"{bn(int(w))}W পর্যন্ত চার্জিং: " + ("ল্যাপটপও চার্জ হতে পারে।" if w >= 60 else "ফোন দ্রুত চার্জ হয়।")))
    return intro, ch, [], [typ, ln]


def watch(c):
    d = c.g("ডিসপ্লে", "Screen/Display Size.")
    size = num(d, r"(\d\.\d{1,2})")
    amo = bool(re.search(r"AMOLED|OLED", d + " " + c.name, re.I))
    call = c.g("কলিং")
    calling = bool(re.search(r"calling|yes", call, re.I)) if call else bool(re.search(r"calling", c.name, re.I)) or None
    wr = c.g("পানি প্রতিরোধ")
    atm = num(wr, r"(\d{1,2})\s*ATM")
    ip = (re.search(r"IP\d{2}", wr, re.I) or [None])[0]
    batd = num(c.g("ব্যাটারি") + " " + c.name, r"(\d{1,2})\s*(?:days?|দিন)")
    facts = [x for x in ((f"{bn(size)} ইঞ্চি" + (" AMOLED" if amo else "") + " ডিসপ্লে") if size else ("AMOLED ডিসপ্লে" if amo else ""),
                         "ব্লুটুথ কলিং" if calling else "", f"{bn(int(atm))}ATM পানিরোধী" if atm else (f"{ip.upper()} পানিরোধী" if ip else ""),
                         f"{bn(int(batd))} দিন পর্যন্ত ব্যাটারি" if batd else "") if x]
    intro = f"{c.s} একটা স্মার্ট ওয়াচ; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if calling is not None:
        ch.append((OK, "ব্লুটুথ কলিং: ঘড়ি থেকেই কল ধরা-করা যায় (ফোন কাছে থাকলে)।") if calling else (INFO, "কলিং নেই: শুধু নোটিফিকেশন।"))
    if atm:
        ch.append((OK, f"{bn(int(atm))}ATM: সাঁতারেও পরা যায়।") if atm >= 5 else (INFO, f"{bn(int(atm))}ATM পানিরোধী।"))
    elif ip:
        ch.append((INFO, f"{ip.upper()}: বৃষ্টি আর হাত ধোয়ায় সমস্যা নেই; সাঁতারের জন্য ৫ATM দেখে নিন।"))
    if amo:
        ch.append((OK, "AMOLED: রোদেও পরিষ্কার দেখায়।"))
    return intro, ch, [], [("কলিং" if calling else ""), (f"{bn(size)} ইঞ্চি" if size else "")]


def router(c):
    std = c.g("ওয়াইফাই স্ট্যান্ডার্ড") + " " + c.name
    ax = bool(re.search(r"\bAX\d|WiFi\s*6|Wi-Fi\s*6|802\.11ax", std, re.I))
    be = bool(re.search(r"\bBE\d|WiFi\s*7|Wi-Fi\s*7", std, re.I))
    acs = bool(re.search(r"\bAC\d", std, re.I))
    n4 = bool(re.search(r"\bN\d{3}\b|300\s*Mbps", std, re.I)) and not (ax or acs or be)
    _sp = [float(x.replace(",", "")) for x in re.findall(r"([\d,]{3,5})\s*Mbps", c.g("গতি") + " " + c.name, re.I)]
    spd = max(_sp) if _sp else None
    band = c.g("ব্যান্ড")
    dual = bool(re.search(r"dual|2\.4\s*&\s*5|tri", band + " " + c.name, re.I))
    mesh = bool(re.search(r"mesh", c.g("মেশ / বিশেষ") + " " + c.name, re.I))
    gen = "WiFi 7" if be else "WiFi 6" if ax else "WiFi 5" if acs else "WiFi 4" if n4 else None
    facts = [x for x in (gen or "", f"{bnc(spd)}Mbps পর্যন্ত গতি" if spd else "", "ডুয়াল-ব্যান্ড (২.৪ ও ৫GHz)" if dual else "", "মেশ সাপোর্ট" if mesh else "") if x]
    intro = f"{c.s} একটা রাউটার; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if gen:
        ch.append((OK, f"{gen}: অনেক ডিভাইস একসাথে চালাতে ভালো।") if (ax or be) else (INFO, "WiFi 5: সাধারণ বাসায় চলে; অনেক ডিভাইসে WiFi 6 ভালো।") if acs else
                  (WARN, "WiFi 4: ধীর; ৫০Mbps-এর বেশি প্যাকেজে পুরো গতি পাবেন না।"))
    if band:
        ch.append((OK, "ডুয়াল-ব্যান্ড: ৫GHz-এ ভিড় কম, গতি বেশি।") if dual else (INFO, "শুধু ২.৪GHz: দেয়াল পেরোয় ভালো, তবে গতি কম।"))
    if mesh:
        ch.append((OK, "মেশ: বড় বাসা বা একাধিক তলায় সংকেত ছড়ানো যায়।"))
    return intro, ch, [], [gen or "", f"{bnc(spd)}Mbps" if spd else ""]


def ups(c):
    va = num(c.g("ক্ষমতা") + " " + c.name, r"([\d,]{3,5})\s*VA")
    typ = c.g("ধরন")
    _bm = re.search(r"(\d{1,3}(?:\s*[-–]\s*\d{1,3})?)\s*min", c.g("ব্যাকআপ"), re.I)
    bk = (bn(_bm.group(1).replace(" ", "")) + " মিনিট") if _bm else ""
    facts = [x for x in (f"{bnc(va)}VA ক্ষমতা" if va else "", f"{typ} ধরনের" if typ else "", f"ব্যাকআপ {bk}" if bk else "") if x]
    intro = f"{c.s} একটা ইউপিএস; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if va:
        ch.append((INFO, f"{bnc(va)}VA: " + ("একটা সাধারণ ডেস্কটপ আর মনিটরের জন্য।" if va <= 1200 else "গেমিং পিসি বা একাধিক যন্ত্রের জন্য।")))
    if typ:
        ch.append((INFO, "অফলাইন: বিদ্যুৎ গেলে চালু হয়; ভোল্টেজ ওঠানামায় সুরক্ষা কম।") if re.search(r"offline", typ, re.I) else
                  (OK, "লাইন-ইন্টারঅ্যাকটিভ: ভোল্টেজের ওঠানামায় ভালো সুরক্ষা।") if re.search(r"interactive", typ, re.I) else
                  (OK, "অনলাইন: সবসময় পরিষ্কার বিদ্যুৎ, দামি যন্ত্রের জন্য সবচেয়ে ভালো।") if re.search(r"online", typ, re.I) else (INFO, f"ধরন: {typ}।"))
    ch.append((INFO, "UPS বিদ্যুৎ গেলে কাজ সেভ করে বন্ধ করার সময় দেয়; লম্বা ব্যাকআপের জন্য IPS বা মিনি DC UPS।"))
    return intro, ch, [], [f"{bnc(va)}VA" if va else ""]


def mobo(c):
    chip = clean(c.g("চিপসেট"), 20)
    sock = (re.search(r"(LGA\s?\d{3,4}|AM[45]|sTR\d)", c.g("সকেট") + " " + c.name, re.I) or [None])[0]
    ff = (re.search(r"E-ATX|Micro-?ATX|mATX|Mini-?ITX|ATX", c.g("সাইজ (ফর্ম ফ্যাক্টর)") + " " + c.name, re.I) or [None])[0]
    ddr = (re.search(r"DDR\d", c.g("র‍্যাম সাপোর্ট", "Supported RAM") + " " + c.name, re.I) or [None])[0]
    wifi = bool(re.search(r"wi-?fi", c.g("ল্যান / ওয়াইফাই") + " " + c.name, re.I))
    m2 = num(c.g("অন্যান্য ফিচার"), r"(\d)\s*x\s*M\.2")
    facts = [x for x in (f"{chip} চিপসেট" if chip else "", f"{sock.upper()} সকেট" if sock else "", f"{ff} আকার" if ff else "",
                         f"{ddr.upper()} র‍্যাম সাপোর্ট" if ddr else "", "বিল্ট-ইন ওয়াইফাই" if wifi else "") if x]
    intro = f"{c.s} একটা মাদারবোর্ড; এতে {join_bn(facts)}।" if len(facts) >= 3 else None
    ch, faq = [], []
    if sock:
        ch.append((INFO, f"সকেট {sock.upper()}: শুধু এই সকেটের প্রসেসর বসবে।"))
        faq.append((f"{c.s}-এ কোন প্রসেসর চলবে?", f"{sock.upper()} সকেটের প্রসেসর; {chip + ' চিপসেট ' if chip else ''}নির্দিষ্ট প্রজন্ম সাপোর্ট করে কিনা (BIOS আপডেটসহ) মিলিয়ে নিন।"))
    if ddr:
        ch.append((INFO, f"{ddr.upper()} র‍্যাম লাগবে; অন্য প্রজন্মের র‍্যাম বসবে না।"))
    if ff:
        ch.append((INFO, f"{ff} আকার: কেসিং এই আকার সাপোর্ট করে কিনা মিলিয়ে নিন" + ("; ছোট বিল্ডের জন্য ভালো।" if re.search("itx|micro|matx", ff, re.I) else "।")))
    ch.append((OK, "বিল্ট-ইন ওয়াইফাই আছে: আলাদা কার্ড লাগবে না।") if wifi else (INFO, "বিল্ট-ইন ওয়াইফাই নেই: তারে ইন্টারনেট বা আলাদা ওয়াইফাই কার্ড।"))
    return intro, ch, faq, [chip, sock.upper() if sock else "", ff or ""]


def psu(c):
    w = num(c.g("ক্ষমতা (ওয়াট)") + " " + c.name, r"(\d{3,4})\s*W")
    eff = (re.search(r"80\s*PLUS\s*(Titanium|Platinum|Gold|Silver|Bronze|White)?|80\+\s*(\w+)?", c.g("এফিসিয়েন্সি সার্টিফিকেশন") + " " + c.name, re.I) or [None])[0]
    mod = c.g("মডুলার")
    modular = None if not mod else ("non" not in mod.lower() and not re.search(r"^no", mod, re.I))
    semi = bool(re.search(r"semi", mod, re.I))
    facts = [x for x in (f"{bnc(w)}W ক্ষমতা" if w else "", eff.strip() if eff else "", ("সেমি-মডুলার" if semi else "মডুলার" if modular else "নন-মডুলার") if modular is not None else "") if x]
    intro = f"{c.s} একটা পাওয়ার সাপ্লাই; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch, faq = [], []
    if w:
        use = ("অফিস পিসি বা বিল্ট-ইন গ্রাফিক্স" if w < 500 else "মাঝারি গেমিং পিসি (RTX 4060/5060 শ্রেণির কার্ড)" if w < 700 else
               "শক্তিশালী গ্রাফিক্স কার্ডের গেমিং পিসি" if w < 1000 else "সবচেয়ে শক্তিশালী কার্ড বা একাধিক GPU")
        ch.append((INFO, f"{bnc(w)}W: সাধারণত {use}-এর জন্য; গ্রাফিক্স কার্ডের সুপারিশকৃত ওয়াট মিলিয়ে নিন।"))
        faq.append((f"{c.s} কোন পিসির জন্য যথেষ্ট?", f"{bnc(w)}W সাধারণত {use}-এর জন্য; গ্রাফিক্স কার্ড নির্মাতার সুপারিশকৃত ওয়াটের চেয়ে কম যেন না হয়।"))
    if eff:
        ch.append((OK, f"{eff.strip()}: বিদ্যুৎ কম অপচয় হয়, গরমও কম।"))
    else:
        ch.append((WARN, "80 PLUS সার্টিফিকেশন উল্লেখ নেই: মান নিশ্চিত হতে ব্র্যান্ড আর রিভিউ দেখে নিন।"))
    if modular is not None:
        ch.append((OK, "মডুলার ক্যাবল: দরকারি ক্যাবল লাগানো যায়, কেসিং গোছানো থাকে।") if modular else (INFO, "নন-মডুলার: সব ক্যাবল লাগানো থাকে, দাম কম।"))
    return intro, ch, faq, [f"{bnc(w)}W" if w else "", eff.strip() if eff else ""]


def case_(c):
    typ = clean(c.g("কেসিং ধরন"), 20)
    mb = clean(c.g("মাদারবোর্ড সাপোর্ট"), 40)
    fans = num(c.g("আগে থেকে লাগানো ফ্যান"), r"(\d)\s*(?:x|pcs|টা)?\s*")
    glass = bool(re.search(r"glass|tempered", c.g("সাইড প্যানেল") + " " + c.name, re.I))
    ch_h = num(c.g("সর্বোচ্চ কুলার উচ্চতা"), r"(\d{2,3})\s*mm")
    rad = num(c.g("রেডিয়েটর সাপোর্ট"), r"(\d{3})\s*mm")
    facts = [x for x in (f"{typ} ধরন" if typ else "", f"মাদারবোর্ড সাপোর্ট {mb}" if mb else "", f"{bn(int(fans))}টি ফ্যান লাগানো" if fans else "",
                         "টেম্পার্ড গ্লাস সাইড প্যানেল" if glass else "") if x]
    intro = f"{c.s} একটা পিসি কেসিং; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if mb:
        ch.append((INFO, f"মাদারবোর্ড সাপোর্ট: {mb}। আপনার বোর্ডের আকার এর মধ্যে আছে কিনা দেখুন।"))
    if ch_h:
        ch.append((INFO, f"সর্বোচ্চ {bnc(ch_h)}mm উঁচু এয়ার কুলার বসবে।"))
    if rad:
        ch.append((OK, f"{bnc(rad)}mm পর্যন্ত লিকুইড কুলারের রেডিয়েটর বসানো যায়।"))
    if fans:
        ch.append((OK, f"{bn(int(fans))}টি ফ্যান আগে থেকে লাগানো: আলাদা কিনতে হবে না।"))
    return intro, ch, [], [typ, "গ্লাস প্যানেল" if glass else ""]


def cooler(c):
    typ = c.g("ধরন", "Cooler Type")
    liquid = bool(re.search(r"liquid|aio|water", typ + " " + c.name, re.I))
    rad = num(c.g("রেডিয়েটর") + " " + c.name, r"(\d{3})\s*mm") if liquid else None
    socks = c.g("সকেট সাপোর্ট")
    sl = [x for x, rx in (("AM5", r"AM5"), ("AM4", r"AM4"), ("LGA1700", r"1700"), ("LGA1851", r"1851"), ("LGA1200", r"1200"), ("LGA115X", r"115")) if re.search(rx, socks)]
    noise = num(c.g("শব্দ"), r"(\d{2}(?:\.\d)?)\s*dB")
    light = c.g("লাইটিং")
    facts = [x for x in (("লিকুইড (AIO)" + (f", {bn(int(rad))}mm রেডিয়েটর" if rad else "")) if liquid else "এয়ার কুলার",
                         f"সকেট {', '.join(sl)}" if sl else "", f"{clean(light, 10)} লাইট" if light and not re.search(r"^no", light, re.I) else "",
                         f"সর্বোচ্চ শব্দ {bn(noise)}dB" if noise else "") if x]
    intro = f"{c.s} একটা সিপিইউ কুলার; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch, faq = [], []
    if sl:
        ch.append((INFO, f"সাপোর্ট করা সকেট: {', '.join(sl)}। আপনার প্রসেসরের সকেট মিলিয়ে নিন।"))
        faq.append((f"{c.s} কোন প্রসেসরে লাগবে?", f"যেসব প্রসেসরের সকেট {', '.join(sl)}।"))
    if liquid:
        ch.append((OK, "লিকুইড কুলার: গরম প্রসেসর ঠান্ডা রাখতে ভালো, কেসিংয়ে রেডিয়েটরের জায়গা লাগবে।"))
    else:
        ch.append((INFO, "এয়ার কুলার: ঝামেলা কম, টেকসই; কেসিংয়ের কুলার-উচ্চতার সীমা মিলিয়ে নিন।"))
    return intro, ch, faq, [("লিকুইড" if liquid else "এয়ার")]


def fan(c):
    sz = num(c.g("সাইজ") + " " + c.name, r"(\d{2,3})\s*mm")
    light = clean(c.g("লাইটিং"), 10)
    pk = num(c.g("প্যাকে কয়টা") + " " + c.name, r"(\d)\s*(?:টা|in\s*1|pcs|pack|x)")
    rpm = num(c.g("স্পিড"), r"([\d,]{3,5})\s*RPM")
    pwm = bool(re.search(r"PWM|4\s*-?pin", c.g("কানেক্টর") + " " + c.name, re.I))
    facts = [x for x in (f"{bn(int(sz))}mm" if sz else "", f"{light} লাইট" if light and not re.search(r"^no", light, re.I) else "",
                         f"প্যাকে {bn(int(pk))}টি" if pk else "", f"সর্বোচ্চ {bnc(rpm)} RPM" if rpm else "", "PWM (গতি নিজে থেকে কমে-বাড়ে)" if pwm else "") if x]
    intro = f"{c.s} একটা কেসিং ফ্যান; {join_bn(facts)}।" if len(facts) >= 3 else None
    ch = []
    if sz:
        ch.append((INFO, f"{bn(int(sz))}mm: কেসিংয়ে এই সাইজের ফ্যানের জায়গা আছে কিনা দেখুন।"))
    if pwm:
        ch.append((OK, "PWM: তাপমাত্রা অনুযায়ী গতি বদলায়, শব্দ কম।"))
    return intro, ch, [], [f"{bn(int(sz))}mm" if sz else ""]


def speaker(c):
    w = num(c.g("আউটপুট পাওয়ার") + " " + c.name, r"(\d{1,4})\s*W")
    bt = bool(re.search(r"bluetooth|bt", c.g("কানেকশন") + " " + c.name, re.I))
    ip = (re.search(r"IPX?\d", c.g("পানি প্রতিরোধ") + " " + c.name, re.I) or [None])[0]
    ch_ = clean(c.g("চ্যানেল"), 8)
    hrs = num(c.g("ব্যাটারি"), r"(\d{1,3})\s*(?:hours?|H\b|ঘণ্টা)")
    facts = [x for x in (f"{bn(int(w))}W আউটপুট" if w else "", "ব্লুটুথ" if bt else "", f"{ip.upper()} পানিরোধী" if ip else "",
                         f"{bn(ch_)} চ্যানেল" if ch_ and re.fullmatch(r"\d(\.\d)?", ch_) and ch_ not in ("1", "0") else "",
                         f"{bn(int(hrs))} ঘণ্টা পর্যন্ত ব্যাটারি" if hrs else "") if x]
    intro = f"{c.s} একটা {c.cat_bn}; এতে {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if w:
        ch.append((INFO, f"{bn(int(w))}W: " + ("ছোট ঘর বা ব্যক্তিগত ব্যবহারের জন্য।" if w < 20 else "মাঝারি ঘর বা ছোট আড্ডার জন্য।" if w < 80 else "বড় ঘর বা পার্টির জন্য জোরালো আওয়াজ।")))
    if ip:
        ch.append((OK, f"{ip.upper()}: বাইরে বা পানির কাছে নেওয়া যায়।"))
    if hrs:
        ch.append((OK if hrs >= 10 else INFO, f"এক চার্জে {bn(int(hrs))} ঘণ্টা পর্যন্ত চলার কথা।"))
    return intro, ch, [], [f"{bn(int(w))}W" if w else ""]


def mic(c):
    typ = c.g("ধরন") + " " + c.g("কানেকশন")
    wl = bool(re.search(r"wireless", typ + " " + c.name, re.I))
    usb = bool(re.search(r"usb", typ + " " + c.name, re.I))
    cond = "কনডেনসার" if re.search(r"condenser", typ + c.name, re.I) else "ডায়নামিক" if re.search(r"dynamic", typ + c.name, re.I) else ""
    pol = c.g("পোলার প্যাটার্ন")
    polb = "কার্ডিওয়েড (সামনের শব্দ বেশি ধরে)" if re.search(r"cardioid", pol, re.I) else "অমনি (চারদিকের শব্দ ধরে)" if re.search(r"omni", pol, re.I) else ""
    facts = [x for x in (("ওয়্যারলেস" if wl else "USB" if usb else ""), cond, polb) if x]
    intro = f"{c.s} একটা মাইক্রোফোন; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if cond == "কনডেনসার":
        ch.append((INFO, "কনডেনসার: সূক্ষ্ম আওয়াজ ধরে, শান্ত ঘরে ভয়েস-ওভার বা গানের জন্য ভালো।"))
    elif cond == "ডায়নামিক":
        ch.append((INFO, "ডায়নামিক: আশপাশের শব্দ কম ধরে, কোলাহলে বা লাইভে ভালো।"))
    if polb:
        ch.append((INFO, f"{polb}।"))
    if wl:
        ch.append((INFO, "ওয়্যারলেস: ব্যাটারি কতক্ষণ চলে আর ফোন/ক্যামেরার সাথে চলে কিনা দেখে নিন।"))
    return intro, ch, [], [("ওয়্যারলেস" if wl else ""), cond]


def switch(c):
    pv = c.g("পোর্ট", "Number of Total Port") + " " + c.name
    n_ = num(pv, r"(\d{1,2})\s*(?:x|-?\s*port|পোর্ট)")
    gig = bool(re.search(r"gigabit|1000|10/100/1000|\bGE\b", pv, re.I))
    poe = c.g("PoE")
    has_poe = bool(re.search(r"poe", poe + " " + c.name, re.I)) and not re.search(r"^no", poe.strip(), re.I)
    man = c.g("ম্যানেজড")
    managed = None if not man else not bool(re.search(r"unmanaged", man, re.I))
    facts = [x for x in (f"{bn(int(n_))} পোর্ট" if n_ else "", "গিগাবিট" if gig else "", "PoE (ক্যাবলেই বিদ্যুৎ)" if has_poe else "",
                         ("ম্যানেজড" if managed else "আনম্যানেজড") if managed is not None else "") if x]
    intro = f"{c.s} একটা নেটওয়ার্ক সুইচ; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if gig:
        ch.append((OK, "গিগাবিট পোর্ট: ১০০Mbps-এর বেশি প্যাকেজ আর ফাইল শেয়ারে পুরো গতি।"))
    if has_poe:
        ch.append((OK, "PoE: আইপি ক্যামেরা বা অ্যাক্সেস পয়েন্ট আলাদা অ্যাডাপ্টার ছাড়াই চলে।"))
    if managed is not None:
        ch.append((INFO, "ম্যানেজড: VLAN ইত্যাদি সেটিং করা যায়, অফিসের জন্য।") if managed else (INFO, "আনম্যানেজড: লাগালেই চলে, বাসা আর ছোট অফিসের জন্য।"))
    return intro, ch, [], [f"{bn(int(n_))} পোর্ট" if n_ else "", "PoE" if has_poe else ""]


def printer(c):
    typ = c.g("ধরন") + " " + c.name
    laser = bool(re.search(r"laser", typ, re.I))
    ink = bool(re.search(r"ink\s*tank|inkjet|ink", typ, re.I)) and not laser
    color = c.g("রঙিন / সাদাকালো")
    col = None if not color else bool(re.search(r"colou?r", color, re.I))
    job = c.g("কাজ")
    multi = bool(re.search(r"scan|copy|all.in.one", job + " " + c.name, re.I))
    ppm = num(c.g("প্রিন্ট স্পিড"), r"(\d{1,3})\s*ppm")
    wifi = bool(re.search(r"wi-?fi|wireless", c.g("কানেকশন") + " " + c.name, re.I))
    duplex = bool(re.search(r"duplex|auto", c.g("দুই পাশে প্রিন্ট"), re.I)) and not re.search(r"manual", c.g("দুই পাশে প্রিন্ট"), re.I)
    facts = [x for x in (("লেজার" if laser else "ইঙ্কজেট/ইঙ্ক ট্যাংক" if ink else ""), ("রঙিন" if col else "সাদাকালো") if col is not None else "",
                         "প্রিন্ট-কপি-স্ক্যান" if multi else "", f"মিনিটে {bn(int(ppm))} পাতা" if ppm else "", "ওয়াইফাই" if wifi else "",
                         "দুই পাশে নিজে প্রিন্ট" if duplex else "") if x]
    intro = f"{c.s} একটা প্রিন্টার; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if laser:
        ch.append((INFO, "লেজার: লেখা প্রিন্টে দ্রুত আর প্রতি পাতায় খরচ কম; ছবির জন্য নয়।"))
    elif ink:
        ch.append((INFO, "ইঙ্ক: রঙিন ছবি ভালো; অনেকদিন না চালালে কালি শুকাতে পারে।"))
    if multi:
        ch.append((OK, "প্রিন্টের সাথে কপি আর স্ক্যানও করা যায়।"))
    if wifi:
        ch.append((OK, "ওয়াইফাই: ফোন বা ল্যাপটপ থেকে তার ছাড়া প্রিন্ট।"))
    return intro, ch, [], [("লেজার" if laser else "ইঙ্ক" if ink else ""), ("রঙিন" if col else "")]


def projector(c):
    lm = num(c.g("ব্রাইটনেস", "Light Output (lumens)"), r"([\d,]{3,5})")
    rc = res_class(c.g("রেজোলিউশন", "Max. Supported Resolution") + " " + c.name)
    tech = clean(c.g("প্রযুক্তি"), 10)
    facts = [x for x in (f"{bnc(lm)} লুমেন" if lm else "", f"{rc} রেজোলিউশন" if rc else "", f"{tech} প্রযুক্তি" if tech else "") if x]
    intro = f"{c.s} একটা প্রজেক্টর; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if lm:
        ch.append((INFO, f"{bnc(lm)} লুমেন: " + ("অন্ধকার ঘরে সিনেমার জন্য।" if lm < 1500 else "হালকা আলোর ঘর বা ক্লাসরুমেও চলে।" if lm < 3500 else "আলো জ্বালানো বড় ঘর বা মিটিং রুমের জন্য।")))
    if rc:
        ch.append((OK if rc.startswith(("ফুল", "২K", "৪K")) else INFO, f"{rc}: " + ("বড় পর্দায় পরিষ্কার ছবি।" if rc.startswith(("ফুল", "২K", "৪K")) else "লেখা আর প্রেজেন্টেশনে চলে, সিনেমায় কম ধারালো।")))
    return intro, ch, [], [f"{bnc(lm)} লুমেন" if lm else "", rc or ""]


def ipcam(c):
    mp = num(c.g("রেজোলিউশন") + " " + c.name, r"(\d{1,2}(?:\.\d)?)\s*MP")
    night = num(c.g("রাতের দৃশ্য"), r"(\d{1,3})\s*m")
    lens = num(c.g("লেন্স"), r"(\d(?:\.\d)?)\s*mm")
    out = bool(re.search(r"IP6\d|outdoor", c.g("বাইরে ব্যবহার") + c.g("Usage") + c.g("অন্যান্য ফিচার") + c.name, re.I))
    poe = bool(re.search(r"PoE", c.g("অন্যান্য ফিচার") + c.name, re.I))
    wifi = bool(re.search(r"wi-?fi|wireless", c.name, re.I))
    facts = [x for x in (f"{bn(mp)}MP ছবি" if mp else "", f"রাতে {bn(int(night))} মিটার পর্যন্ত দেখা" if night else "", f"{bn(lens)}mm লেন্স" if lens else "",
                         "বাইরে লাগানোর উপযোগী" if out else "", "PoE" if poe else "ওয়াইফাই" if wifi else "") if x]
    intro = f"{c.s} একটা আইপি ক্যামেরা; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if mp:
        ch.append((OK, f"{bn(mp)}MP: মুখ আর নম্বরপ্লেট চেনার মতো পরিষ্কার।") if mp >= 4 else (INFO, f"{bn(mp)}MP: সাধারণ নজরদারির জন্য।"))
    if lens:
        ch.append((INFO, f"{bn(lens)}mm লেন্স: " + ("চওড়া জায়গা দেখে।" if lens <= 3.6 else "দূরের জিনিস বড় দেখায়, দেখার কোণ কম।")))
    if out:
        ch.append((OK, "বাইরে বৃষ্টি-ধুলায় লাগানো যায়।"))
    if poe:
        ch.append((OK, "PoE: এক ক্যাবলেই ডাটা আর বিদ্যুৎ (PoE সুইচ/NVR লাগবে)।"))
    return intro, ch, [], [f"{bn(mp)}MP" if mp else ""]


def gamepad(c):
    con = c.g("কানেকশন", "Connectivity Mode")
    wl = bool(re.search(r"wireless|bluetooth|tri", con + " " + c.name, re.I))
    plat = clean(c.g("যেটাতে চলে"), 30)
    vib = bool(re.search(r"yes", c.g("ভাইব্রেশন"), re.I))
    facts = [x for x in (("ওয়্যারলেস" if wl else "তারযুক্ত") if con else "", f"চলে {plat}-এ" if plat else "", "ভাইব্রেশন" if vib else "") if x]
    intro = f"{c.s} একটা গেমপ্যাড; {join_bn(facts)}।" if len(facts) >= 2 else None
    ch = []
    if plat:
        ch.append((INFO, f"যেটাতে চলে: {plat}। আপনার ডিভাইস তালিকায় আছে কিনা দেখুন।"))
    if con:
        ch.append((INFO, "ওয়্যারলেস: ব্যাটারি আর কানেকশনের ধরন দেখে নিন।") if wl else (INFO, "তারযুক্ত: চার্জের ঝামেলা নেই।"))
    return intro, ch, [], [("ওয়্যারলেস" if wl else "")]


def make(kind, pid, name, brand, fr, cat_bn, extra=None):
    c = Ctx(pid, name, brand, fr, cat_bn, extra)
    fn = {"phone": phone, "laptop": laptop, "monitor": monitor, "ssd": ssd, "pssd": lambda c: ssd(c, True),
          "ram": lambda c: ram(c, "SO-DIMM" in c.all() or "ল্যাপটপ" in cat_bn), "gpu": gpu, "cpu": cpu, "powerbank": powerbank,
          "tv": tv, "fridge": fridge, "ac": ac, "audio": lambda c: audio(c, cat_bn), "keyboard": keyboard, "mouse": mouse,
          "cable": cable, "watch": watch, "router": router, "ups": ups, "mobo": mobo, "psu": psu, "case": case_, "cooler": cooler,
          "fan": fan, "speaker": speaker, "mic": mic, "switch": switch, "printer": printer, "projector": projector, "ipcam": ipcam,
          "gamepad": gamepad}.get(kind)
    if not fn:
        return None, [], [], []
    try:
        intro, ch, faq, key = fn(c)
    except Exception:
        return None, [], [], []
    return intro, (ch if len(ch) >= 2 else []), faq, [k for k in key if k]


def meta_desc(pid, name, priced, store_name, low30, key, warranty, cat_bn, stale=False, limit=158):
    """১৪০–১৬০ অক্ষর: দাম, কোথায়, কয়টা দোকানে, ৩০ দিনের সর্বনিম্ন, মূল স্পেক"""
    nm = short(name)
    parts = []
    if priced and stale:
        parts.append(f"{nm}-এর সর্বশেষ জানা দাম {tk(priced[0])} ({store_name})")
    elif priced:
        lo, hi = priced[0], priced[-1]
        parts.append(pick(pid, "md", [f"{nm}-এর আজকের দাম {tk(lo)} ({store_name})",
                                      f"{nm}: আজ সর্বনিম্ন {tk(lo)}, {store_name}-এ",
                                      f"বাংলাদেশে {nm}-এর দাম আজ {tk(lo)} ({store_name})"]))
        if len(priced) > 1 and hi > lo:
            parts.append(f"{bn(len(priced))}টি দোকানে {tk(lo)}–{tk(hi)}; ঠিক দোকানে {tk(hi - lo)} বাঁচে")
        elif len(priced) > 1:
            parts.append(f"{bn(len(priced))}টি দোকানে একই দাম")
    else:
        parts.append(f"{nm}-এর দাম বাংলাদেশে")
    if key:
        parts.append(f"{cat_bn}: " + " · ".join(key[:4]))
    if low30 and priced and low30 < priced[0] and not stale:
        parts.append(f"৩০ দিনে সর্বনিম্ন ছিল {tk(low30)}")
    w_ = re.sub(r"\s*ওয়ারেন্টি\s*", " ", warranty or "").strip()
    if w_ and len(w_) <= 22:
        parts.append(f"ওয়ারেন্টি {w_}")
    out = ""
    for p_ in parts:
        cand = (out + "। " + p_) if out else p_
        if len(cand) + 1 > limit:
            continue
        out = cand
    for tail in ("। কেনার আগে দোকানভেদে দাম, ওয়ারেন্টি আর স্টক মিলিয়ে কম দামে কিনুন।", "। দোকানভেদে দাম আর ওয়ারেন্টি মিলিয়ে কম দামে কিনুন।",
                 "। দোকানভেদে দাম মিলিয়ে কম দামে কিনুন।", "। সব দোকানের দাম মিলিয়ে কিনুন।", "। দাম মিলিয়ে কিনুন।"):
        if len(out) + len(tail) <= limit:
            return out + tail
    return out + "।"


def history_faq(name, changes, today):
    """আমাদের রেকর্ডে দামের সর্বনিম্ন-সর্বোচ্চ (তারিখসহ) — অন্তত ১৪ দিনের ইতিহাস আর দাম বদলালে"""
    if not changes or len(changes) < 2:
        return None
    from datetime import date as _d
    if (_d.fromisoformat(today) - _d.fromisoformat(changes[0][0])).days < 14:
        return None
    vals = [(v, d) for d, v in changes if v]
    if not vals:
        return None
    lo, hi = min(vals), max(vals, key=lambda x: (x[0], x[1]))
    if lo[0] == hi[0]:
        return None
    M = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
    dt = lambda d: f"{bn(int(d[8:10]))} {M[int(d[5:7]) - 1]} {bn(int(d[:4]))}"
    return (f"{short(name)}-এর দাম সবচেয়ে কম কত ছিল?",
            f"আমাদের রেকর্ডে ({dt(changes[0][0])} থেকে) সর্বনিম্ন দাম ছিল {tk(lo[0])} ({dt(lo[1])}), সর্বোচ্চ {tk(hi[0])} ({dt(hi[1])})।")
