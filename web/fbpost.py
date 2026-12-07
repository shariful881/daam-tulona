"""ফেসবুক পোস্টের ছবি: আজকের বাজারের প্রতিটা ক্যাটাগরির জন্য একটা করে ১০৮০×১৩৫০ (৪:৫) পোস্ট।

ধাপ: সাইট বানানোর সময় (web/bazar.py → build) প্রতিটা ক্যাটাগরির HTML/CSS ডিজাইন dist/fb/_src/-এ লেখা হয়,
তারপর tools/render_fb.py সেগুলোকে JPG বানায়, সব মেটাডাটা মুছে দামতুলনার ব্র্যান্ড-তথ্য বসায়।
ফলাফল: dist/fb/<তারিখ>/damtulona-<ক্যাটাগরি>-<তারিখ>.jpg আর dist/fb/latest.json (ক্যাপশনসহ, পরে পেজে পোস্টের জন্য)।

নিয়ম: বলার মতো খবর না থাকলে (FB_MIN-এর কম) সেই ক্যাটাগরির পোস্ট হয় না। দাম কখন/কীভাবে তোলা হয় তা কোথাও লেখা হয় না,
শুধু তারিখ। সন্দেহজনক দাম bazar.py-র হিসাবেই বাদ পড়ে।
"""
import json
from html import escape

from web.bazar import POSS, bn, dmy, pct_s, short, tk

FB_MIN = 3          # দাম কমা + বাড়া + নতুন মিলিয়ে অন্তত এতগুলো হলে তবেই পোস্ট
MAX_ROWS = 3        # ছবিতে সর্বোচ্চ এতগুলো প্রোডাক্ট (বাকিগুলো সাইটে)

LOGO = ('<svg viewBox="0 0 64 64" class="mark"><rect width="64" height="64" rx="14" fill="#0c2421"/>'
        '<path transform="translate(10.08 53.32) scale(0.05412)" fill="#efa947" d="M182 -128H47V-559H-20V-671H560V-559H182V-310Q275 -411 350 '
        '-448H485V0H350V-303Q247 -219 182 -128ZM830 -559H745V0H605V-497Q605 -536 594.5 -547.5Q584 -559 552 -559H520V-671H570Q603 -671 620 '
        '-637Q610 -691 610 -733V-751H745V-671H830Z"/></svg>')

CSS = """
@font-face{font-family:H;font-weight:400;src:url(/static/fonts/hs-400.woff2)}
@font-face{font-family:H;font-weight:500;src:url(/static/fonts/hs-500.woff2)}
@font-face{font-family:H;font-weight:600;src:url(/static/fonts/hs-600.woff2)}
@font-face{font-family:H;font-weight:700;src:url(/static/fonts/hs-700.woff2)}
@font-face{font-family:H;font-weight:400;src:url(/static/fonts/hsl-400.woff2);unicode-range:U+0000-00FF,U+2013-2026}
@font-face{font-family:H;font-weight:600;src:url(/static/fonts/hsl-600.woff2);unicode-range:U+0000-00FF,U+2013-2026}
@font-face{font-family:H;font-weight:700;src:url(/static/fonts/hsl-700.woff2);unicode-range:U+0000-00FF,U+2013-2026}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{font-family:H,sans-serif;color:#12302c;background:#eef2f1}
.post{width:1080px;height:1350px;display:flex;flex-direction:column;position:relative}
.top{background:#12302c;color:#fff;padding:40px 60px 36px;position:relative;overflow:hidden}
.top:after{content:"";position:absolute;right:-120px;top:-160px;width:460px;height:460px;border-radius:50%;background:#1b4540;opacity:.6}
.brand{display:flex;align-items:center;gap:18px;position:relative;z-index:1}
.mark{width:68px;height:68px}
.word{font-size:46px;font-weight:700;letter-spacing:-.5px;line-height:1}
.word span{color:#efa947}
.date{margin-left:auto;background:#efa947;color:#12302c;font-weight:700;font-size:26px;padding:10px 22px;border-radius:40px}
.kick{position:relative;z-index:1;margin-top:34px;font-size:30px;font-weight:600;color:#f3c98a}
.head{position:relative;z-index:1;font-size:66px;font-weight:700;line-height:1.18;margin-top:6px}
.head.s{font-size:56px}
.sub{position:relative;z-index:1;font-size:30px;color:#cfe0dc;margin-top:10px}
.tiles{display:flex;gap:20px;padding:30px 60px 0}
.tile{flex:1;background:#fff;border-radius:24px;padding:20px 10px 18px;text-align:center;border-top:8px solid var(--c)}
.tile b{display:block;font-size:64px;line-height:1.1;color:var(--c)}
.tile i{font-style:normal;font-size:25px;font-weight:600;color:#5b706c}
.list{flex:1;padding:26px 60px 0;display:flex;flex-direction:column;gap:16px;overflow:hidden}
.lh{font-size:28px;font-weight:700;color:#5b706c;display:flex;align-items:baseline}
.lh span{margin-left:auto;font-size:24px;font-weight:600;color:#c97a12}
.row{background:#fff;border-radius:22px;padding:18px 26px;display:flex;align-items:center;gap:22px;border-left:10px solid var(--c)}
.row .l{flex:1;min-width:0}
.row .n{font-size:30px;font-weight:600;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.row .m{font-size:23px;color:#5b706c;margin-top:4px}
.row .r{text-align:right;flex:none}
.row .p{font-size:38px;font-weight:700;line-height:1.1}
.row .o{font-size:23px;color:#98a6a3;text-decoration:line-through}
.chip{display:inline-block;margin-top:6px;background:var(--c);color:#fff;font-weight:700;font-size:23px;padding:4px 14px;border-radius:30px}
.chip.nw{background:#c97a12}
.foot{margin-top:auto;background:#12302c;color:#fff;padding:26px 60px 30px;display:flex;align-items:center;gap:20px}
.foot .cta{font-size:30px;font-weight:700;line-height:1.25}
.foot .cta small{display:block;font-size:22px;font-weight:400;color:#cfe0dc}
.foot .url{margin-left:auto;font-size:36px;font-weight:700;color:#efa947;white-space:nowrap}
"""

DN, UP, NW = "#1d7a52", "#b4472f", "#c97a12"


def _rows(t, stores):
    """দাম কমা আগে (এটাই মূল খবর), তারপর বাড়া, তারপর নতুন; মোট MAX_ROWS।"""
    sn = lambda s: stores.get(s, {}).get("name", s)
    dn, up, nw = t["dn"], t["up"], t["new"]
    take_nw = 0 if (dn or up) else min(len(nw), MAX_ROWS)     # নতুনের সংখ্যা টাইলে থাকে
    take_up = min(len(up), 1 if len(dn) >= 2 else MAX_ROWS - len(dn[:MAX_ROWS]))
    take_dn = min(len(dn), MAX_ROWS - take_up)
    out = []
    for c in dn[:take_dn]:
        out.append((DN, c["name"], f'{c["cat_name"]} · {sn(c["store"])}', tk(c["new"]), tk(c["old"]), f'−{tk(c["diff"])} ({pct_s(c["pct"])})', ""))
    for c in up[:take_up]:
        out.append((UP, c["name"], f'{c["cat_name"]} · {sn(c["store"])}', tk(c["new"]), tk(c["old"]), f'+{tk(c["diff"])} ({pct_s(c["pct"])})', ""))
    for c in nw[:take_nw]:
        out.append((NW, c["name"], f'{c["cat_name"]} · {sn(c["store"])}', tk(c["price"]), "", "নতুন এসেছে", "nw"))
    return out


def _headline(t):
    p = POSS.get(t["key"], t["name"] + "-এর")
    if t["n_dn"] and t["n_dn"] >= t["n_up"]:
        return f'{bn(t["n_dn"])}টি {p} দাম কমেছে'
    if t["n_up"]:
        return f'{bn(t["n_up"])}টি {p} দাম বেড়েছে'
    return f'{bn(t["n_new"])}টি নতুন {t["name"]} এসেছে'


def _sub(t):
    if t["dn"]:
        return f'সবচেয়ে বেশি কমেছে {tk(t["dn"][0]["diff"])} পর্যন্ত'
    if t["up"]:
        return f'সবচেয়ে বেশি বেড়েছে {tk(t["up"][0]["diff"])} পর্যন্ত'
    return "দোকানে নতুন এসেছে, দাম মিলিয়ে দেখুন"


def html(t, stores, today):
    head = _headline(t)
    rows = _rows(t, stores)
    shown = len(rows)
    total = t["n_dn"] + t["n_up"] + t["n_new"]
    r_html = "".join(
        f'<div class="row" style="--c:{c}"><div class="l"><div class="n">{escape(short(n, 70))}</div><div class="m">{escape(m)}</div></div>'
        f'<div class="r"><div class="p">{p}</div>' + (f'<div class="o">{o}</div>' if o else "") +
        f'<span class="chip {cls}">{escape(ch)}</span></div></div>' for c, n, m, p, o, ch, cls in rows)
    more = f'<span>আরও {bn(total - shown)}টি সাইটে দেখুন</span>' if total > shown else ""
    tiles = "".join(f'<div class="tile" style="--c:{c}"><b>{bn(v)}</b><i>{lab}</i></div>' for v, lab, c in
                    [(t["n_dn"], "দাম কমেছে ▼", DN), (t["n_up"], "দাম বেড়েছে ▲", UP), (t["n_new"], "নতুন প্রোডাক্ট", NW)])
    return (f'<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="robots" content="noindex"><style>{CSS}</style></head><body>'
            f'<div class="post"><div class="top"><div class="brand">{LOGO}<div class="word">দাম<span>তুলনা</span></div>'
            f'<div class="date">{dmy(today)}</div></div>'
            f'<div class="kick">আজকের {escape(POSS.get(t["key"], t["name"]))} বাজার</div>'
            f'<div class="head{" s" if len(head) > 24 else ""}">{escape(head)}</div><div class="sub">{escape(_sub(t))}</div></div>'
            f'<div class="tiles">{tiles}</div><div class="list"><div class="lh">{"যেগুলোর দাম বদলেছে" if t["dn"] or t["up"] else "নতুন এসেছে"}{more}</div>{r_html}</div>'
            f'<div class="foot"><div class="cta">দোকানভেদে দাম মিলিয়ে কিনুন, টাকা বাঁচান'
            f'<small>দাম {dmy(today)} অনুযায়ী · কেনার আগে দোকানে মিলিয়ে নিন</small></div>'
            f'<div class="url">damtulona.com</div></div></div></body></html>')


# ক্যাপশন: একই রকম লেখা রোজ না যায়, তাই তারিখ ধরে ধরন ঘোরে
OPENERS_DN = [
    "{head}! আজকের {poss} বাজারের খবর 👇",
    "📉 {head}। কোন মডেলে কত কমল, দেখে নিন:",
    "{poss_c} কেনার কথা ভাবছেন? আজ {head}।",
    "💰 টাকা বাঁচানোর খবর: {head}।",
]
OPENERS_OTHER = [
    "আজকের {poss} বাজার: {head}। বড় পরিবর্তনগুলো:",
    "{head}। কেনার আগে দোকানভেদে দাম মিলিয়ে নিন 👇",
    "📊 {poss} বাজারের খবর: {head}।",
]


def caption(t, stores, today, link):
    head = _headline(t)
    poss = POSS.get(t["key"], t["name"])
    ops = OPENERS_DN if (t["n_dn"] and t["n_dn"] >= t["n_up"]) else OPENERS_OTHER
    op = ops[int(today.replace("-", "")) % len(ops)]
    lines = [op.format(head=head, poss=poss, poss_c=t["name"]), ""]
    sn = lambda s: stores.get(s, {}).get("name", s)
    for c in t["dn"][:3]:
        lines.append(f'▼ {short(c["name"], 60)}: {tk(c["new"])} (আগে {tk(c["old"])}) · {sn(c["store"])}')
    for c in t["up"][:1 if t["dn"] else 3]:
        lines.append(f'▲ {short(c["name"], 60)}: {tk(c["new"])} (আগে {tk(c["old"])}) · {sn(c["store"])}')
    if not t["dn"] and not t["up"]:
        for c in t["new"][:3]:
            lines.append(f'🆕 {short(c["name"], 60)}: {tk(c["price"])} · {sn(c["store"])}')
    lines += ["", "একই প্রোডাক্ট দোকানভেদে আলাদা দামে বিক্রি হয়। কেনার আগে সব দোকানের দাম মিলিয়ে নিন 👉 " + link, "",
              f"#দামতুলনা #{t['name'].replace(' ', '_')}_দাম #বাজার_আপডেট"]
    return "\n".join(lines)


def build(daily, stores, today, DIST, SITE_URL):
    """আজকের বাজারের ট্যাব থেকে পোস্টের HTML আর কাজের তালিকা (dist/_fb_jobs.json)।"""
    src = DIST / "fb" / "_src"
    src.mkdir(parents=True, exist_ok=True)
    site = (SITE_URL or "https://damtulona.com").rstrip("/")
    jobs = []
    for t in daily["tabs"]:
        if t["key"] == "all" or t["n_dn"] + t["n_up"] + t["n_new"] < FB_MIN:
            continue
        name = f"damtulona-{t['key']}-{today}"
        (src / f"{name}.html").write_text(html(t, stores, today), encoding="utf-8")
        link = f"{site}/bazar/aj/?s=fb#{t['key']}"
        jobs.append({"key": t["key"], "category": t["name"], "date": today, "file": f"{name}.jpg", "src": f"fb/_src/{name}.html",
                     "image_url": f"{site}/fb/{today}/{name}.jpg", "link": link, "title": _headline(t),
                     "caption": caption(t, stores, today, link)})
    (DIST / "_fb_jobs.json").write_text(json.dumps(jobs, ensure_ascii=False))
    return jobs
