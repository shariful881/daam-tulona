"""ফেসবুক পোস্টের ছবি: আজকের বাজারের প্রতিটা ক্যাটাগরির জন্য একটা করে ১০৮০×১৩৫০ (৪:৫) পোস্ট।

ধাপ: সাইট বানানোর সময় (web/bazar.py → build) প্রতিটা ক্যাটাগরির HTML/CSS ডিজাইন dist/fb/_src/-এ লেখা হয়,
তারপর tools/render_fb.py প্রোডাক্টের আসল ছবি নামিয়ে (স্টোরের ঠিকানা থেকে, সাইটের মতোই) সেগুলোকে JPG বানায়,
সব মেটাডাটা মুছে দামতুলনার ব্র্যান্ড-তথ্য বসায়, আর প্রতিটা ছবির পাশে পোস্টের ক্যাপশন (.txt) রাখে।
ফলাফল: dist/fb/<তারিখ>/damtulona-<ক্যাটাগরি>-<তারিখ>.jpg + .txt, আর dist/fb/latest.json (পরে পেজে পোস্টের জন্য)।

নিয়ম: বলার মতো খবর না থাকলে (FB_MIN-এর কম) সেই ক্যাটাগরির পোস্ট হয় না। দাম কখন/কীভাবে তোলা হয় তা কোথাও লেখা হয় না,
শুধু তারিখ। সন্দেহজনক দাম bazar.py-র হিসাবেই বাদ পড়ে।
ফন্ট: Anek Bangla (বাংলা) + Poppins (প্রোডাক্টের ইংরেজি নাম), দুটোই OFL লাইসেন্স, web/static/fonts/fb/-এ।
"""
import json
import re
from html import escape

from web.bazar import POSS, bn, dmy, pct_s, short, tk

FB_MIN = 3          # দাম কমা + বাড়া + নতুন মিলিয়ে অন্তত এতগুলো হলে তবেই পোস্ট
MAX_ROWS = 3        # ছবিতে সর্বোচ্চ এতগুলো প্রোডাক্ট (বাকিগুলো সাইটে)
EMOJI = {"ssd": "💾", "ram": "🧠", "monitor": "🖥️", "laptop": "💻", "graphics-card": "🎮", "processor": "⚙️", "mobile": "📱"}

LOGO = ('<svg viewBox="0 0 64 64" class="mark"><rect width="64" height="64" rx="16" fill="#efa947"/>'
        '<path transform="translate(10.08 53.32) scale(0.05412)" fill="#12302c" d="M182 -128H47V-559H-20V-671H560V-559H182V-310Q275 -411 350 '
        '-448H485V0H350V-303Q247 -219 182 -128ZM830 -559H745V0H605V-497Q605 -536 594.5 -547.5Q584 -559 552 -559H520V-671H570Q603 -671 620 '
        '-637Q610 -691 610 -733V-751H745V-671H830Z"/></svg>')


def _ff():
    out = []
    for w in (400, 500, 600, 700, 800):
        out.append(f'@font-face{{font-family:A;font-weight:{w};src:url(/static/fonts/fb/anek-bn-{w}.woff2)}}')
        out.append(f'@font-face{{font-family:A;font-weight:{w};src:url(/static/fonts/fb/anek-lat-{w}.woff2);unicode-range:U+0000-00FF,U+2013-2026}}')
    for w in (500, 600, 700):
        out.append(f'@font-face{{font-family:P;font-weight:{w};src:url(/static/fonts/fb/poppins-{w}.woff2)}}')
    return "\n".join(out)


CSS = _ff() + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{font-family:A,sans-serif;color:#12302c;background:#f4f1ea;word-spacing:.1em}
.post{width:1080px;height:1350px;display:flex;flex-direction:column;position:relative;
  background:radial-gradient(circle at 100% 38%,#fbe3bd 0,rgba(251,227,189,0) 420px),radial-gradient(circle at 0 100%,#d9ebe5 0,rgba(217,235,229,0) 520px),#f4f1ea}
.top{background:linear-gradient(135deg,#0f2825 0%,#17403a 100%);color:#fff;padding:36px 60px 80px;position:relative;overflow:hidden;
  border-radius:0 0 56px 56px}
.top:before{content:"";position:absolute;right:-90px;top:-140px;width:440px;height:440px;border-radius:50%;border:60px solid rgba(239,169,71,.10)}
.top:after{content:"";position:absolute;left:-60px;bottom:-120px;width:300px;height:300px;border-radius:50%;background:rgba(255,255,255,.04)}
.brand{display:flex;align-items:center;gap:16px;position:relative;z-index:1}
.mark{width:64px;height:64px}
.word{font-size:46px;font-weight:800;letter-spacing:-.5px;line-height:1}
.word span{color:#efa947}
.date{margin-left:auto;border:2px solid rgba(239,169,71,.7);color:#f6c77e;font-weight:600;font-size:26px;padding:8px 24px;border-radius:40px}
.kick{position:relative;z-index:1;margin-top:26px;display:inline-flex;align-items:center;gap:12px;background:rgba(255,255,255,.08);
  padding:8px 22px 8px 14px;border-radius:40px;font-size:28px;font-weight:600;color:#f6dcb0}
.kick i{font-style:normal;font-size:30px}
.head{position:relative;z-index:1;font-size:76px;font-weight:800;line-height:1.08;margin-top:14px;word-spacing:.18em}
.head em{font-style:normal;color:#efa947}
.head.s{font-size:64px}
.sub{position:relative;z-index:1;font-size:30px;font-weight:500;color:#c9ddd8;margin-top:8px}
.tiles{display:flex;gap:18px;padding:0 60px;margin-top:-58px;position:relative;z-index:2}
.tile{flex:1;background:#fff;border-radius:26px;padding:14px 20px;display:flex;align-items:center;gap:16px;
  box-shadow:0 14px 30px rgba(18,48,44,.12)}
.tile .ic{width:58px;height:58px;border-radius:18px;background:var(--s);color:var(--c);display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:800;flex:none}
.tile b{display:block;font-size:48px;font-weight:800;line-height:1;color:var(--c)}
.tile i{display:block;font-style:normal;font-size:22px;font-weight:600;color:#5b706c;margin-top:4px}
.list{flex:1;padding:22px 60px 0;display:flex;flex-direction:column;gap:12px;overflow:hidden}
.lh{font-size:28px;font-weight:700;color:#12302c;display:flex;align-items:baseline}
.lh span{margin-left:auto;font-size:24px;font-weight:600;color:#b06a0c}
.row{background:#fff;border-radius:28px;padding:14px 26px 14px 14px;flex:none;display:flex;align-items:center;gap:22px;
  box-shadow:0 8px 22px rgba(18,48,44,.08);position:relative;overflow:hidden}
.row:before{content:"";position:absolute;left:0;top:22px;bottom:22px;width:7px;border-radius:0 6px 6px 0;background:var(--c)}
.pic{width:128px;height:128px;flex:none;border-radius:22px;background:#fff;border:2px solid #edf1f0;display:flex;align-items:center;justify-content:center;overflow:hidden;margin-left:8px}
.pic img{max-width:84%;max-height:84%;object-fit:contain}
.pic b{display:none;font-size:52px}
.pic.noimg{background:#f1f5f4}.pic.noimg img{display:none}.pic.noimg b{display:block}
.row .l{flex:1;min-width:0}
.row .n{font-family:P,A,sans-serif;word-spacing:0;font-size:24px;font-weight:600;line-height:1.32;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;letter-spacing:-.2px}
.row .m{display:flex;gap:8px;margin-top:8px;flex-wrap:wrap;word-spacing:0}
.row .m span{font-size:20px;font-weight:600;color:#3c5652;background:#eef3f2;padding:3px 14px;border-radius:20px}
.row .r{text-align:right;flex:none}
.row .p{font-size:40px;font-weight:800;line-height:1}
.row .o{font-size:22px;font-weight:500;color:#9aa8a5;text-decoration:line-through;margin-top:4px}
.chip{display:inline-block;word-spacing:0;margin-top:6px;background:var(--s);color:var(--c);font-weight:800;font-size:23px;padding:5px 14px;border-radius:30px}
.foot{margin:14px 60px 34px;background:#efa947;border-radius:30px;padding:22px 30px;display:flex;align-items:center;gap:18px;color:#12302c}
.foot .cta{font-size:30px;font-weight:800;line-height:1.2}
.foot .cta small{display:block;font-size:20px;font-weight:600;color:#5a3d0d;margin-top:4px}
.foot .url{margin-left:auto;background:#12302c;color:#fff;font-size:30px;font-weight:700;padding:12px 24px;border-radius:22px;white-space:nowrap}
"""

DN, UP, NW = ("#16794d", "#e3f4ea"), ("#b4472f", "#fbe9e4"), ("#b06a0c", "#fdf0dc")


def uniq(rows):
    """একই মডেলের রং-ভেদ (একই নামের শুরু, একই দাম, একই বদল) একবারই।"""
    seen, out = set(), []
    for c in rows:
        k = (c["name"][:28].lower(), c.get("new", c.get("price")), c.get("diff"))
        if k not in seen:
            seen.add(k)
            out.append(c)
    return out


def _rows(t, stores, items):
    """দাম কমা আগে (এটাই মূল খবর), তারপর বাড়া, তারপর নতুন; মোট MAX_ROWS। প্রতিটার সাথে ছবির ঠিকানা।"""
    sn = lambda s: stores.get(s, {}).get("name", s)
    dn, up, nw = uniq(t["dn"]), uniq(t["up"]), uniq(t["new"])
    up_lead = t["n_up"] > t["n_dn"]           # শিরোনাম "বেড়েছে" হলে বাড়াগুলোই আগে
    take_nw = 0 if (dn or up) else min(len(nw), MAX_ROWS)     # নতুনের সংখ্যা টাইলে থাকে
    if up_lead:
        take_dn = min(len(dn), 1 if len(up) >= 2 else MAX_ROWS - len(up[:MAX_ROWS]))
        take_up = min(len(up), MAX_ROWS - take_dn)
    else:
        take_up = min(len(up), 1 if len(dn) >= 2 else MAX_ROWS - len(dn[:MAX_ROWS]))
        take_dn = min(len(dn), MAX_ROWS - take_up)
    out = []

    def imgs(pid):
        out = []
        for u, s in (items.get(pid) or {}).get("imgs", [])[:3]:
            home = stores.get(s, {}).get("home", "")
            big = re.sub(r"-(228x228|200x200|250x250|364x364)\.(webp|jpg|png)$", r"-500x500.\2", u)
            big = big.replace("/storage/products/small/", "/storage/products/main/")
            out += ([[big, home]] if big != u else []) + [[u, home]]
        return out[:4]
    for c in dn[:take_dn]:
        out.append((DN, c, sn(c["store"]), tk(c["new"]), tk(c["old"]), f'▼ {tk(c["diff"])} ({pct_s(c["pct"])})', imgs(c["id"])))
    for c in up[:take_up]:
        out.append((UP, c, sn(c["store"]), tk(c["new"]), tk(c["old"]), f'▲ {tk(c["diff"])} ({pct_s(c["pct"])})', imgs(c["id"])))
    if up_lead:
        k = take_up
        out = out[take_dn:take_dn + k] + out[:take_dn]
    for c in nw[:take_nw]:
        out.append((NW, c, sn(c["store"]), tk(c["price"]), "", "★ নতুন এসেছে", imgs(c["id"])))
    return out


def _headline(t, mark=False):
    p = POSS.get(t["key"], t["name"] + "-এর")
    n = lambda x: f"<em>{bn(x)}টি</em>" if mark else f"{bn(x)}টি"
    if t["n_dn"] and t["n_dn"] >= t["n_up"]:
        return f'{n(t["n_dn"])} {p} দাম কমেছে'
    if t["n_up"]:
        return f'{n(t["n_up"])} {p} দাম বেড়েছে'
    return f'{n(t["n_new"])} নতুন {t["name"]} এসেছে'


def _sub(t):
    if t["up"] and t["n_up"] > t["n_dn"]:
        return f'সবচেয়ে বেশি বেড়েছে {tk(t["up"][0]["diff"])} পর্যন্ত'
    if t["dn"]:
        return f'সবচেয়ে বেশি কমেছে {tk(t["dn"][0]["diff"])} পর্যন্ত'
    if t["up"]:
        return f'সবচেয়ে বেশি বেড়েছে {tk(t["up"][0]["diff"])} পর্যন্ত'
    return "দোকানে নতুন এসেছে, দাম মিলিয়ে দেখুন"


def html(t, stores, today, rows, stem):
    head_plain = _headline(t)
    total = t["n_dn"] + t["n_up"] + t["n_new"]
    emo = EMOJI.get(t["key"], "🛒")
    r_html = ""
    for i, (col, c, store, p, o, ch, ims) in enumerate(rows):
        pic = (f'<img src="img/{stem}-{i}.png" onerror="this.parentNode.classList.add(\'noimg\')">' if ims else "")
        r_html += (f'<div class="row" style="--c:{col[0]};--s:{col[1]}"><div class="pic{"" if ims else " noimg"}">{pic}<b>{emo}</b></div>'
                   f'<div class="l"><div class="n">{escape(short(c["name"], 64))}</div>'
                   f'<div class="m"><span>{escape(store)}</span><span>{escape(c["cat_name"])}</span></div></div>'
                   f'<div class="r"><div class="p">{p}</div>' + (f'<div class="o">{o}</div>' if o else "") +
                   f'<span class="chip">{escape(ch)}</span></div></div>')
    more = f'<span>আরও {bn(total - len(rows))}টি সাইটে দেখুন →</span>' if total > len(rows) else ""
    tiles = "".join(f'<div class="tile" style="--c:{c[0]};--s:{c[1]}"><div class="ic">{ic}</div><div><b>{bn(v)}</b><i>{lab}</i></div></div>'
                    for v, lab, c, ic in [(t["n_dn"], "দাম কমেছে", DN, "▼"), (t["n_up"], "দাম বেড়েছে", UP, "▲"),
                                          (t["n_new"], "নতুন এসেছে", NW, "★")])
    lh = "যেগুলোর দাম বদলেছে" if t["dn"] or t["up"] else "নতুন এসেছে"
    return (f'<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="robots" content="noindex"><style>{CSS}</style></head><body>'
            f'<div class="post"><div class="top"><div class="brand">{LOGO}<div class="word">দাম<span>তুলনা</span></div>'
            f'<div class="date">{dmy(today)}</div></div>'
            f'<div class="kick"><i>{emo}</i>আজকের {escape(POSS.get(t["key"], t["name"]))} বাজার</div>'
            f'<div class="head{" s" if len(head_plain) > 24 else ""}">{_headline(t, True)}</div><div class="sub">{escape(_sub(t))}</div></div>'
            f'<div class="tiles">{tiles}</div><div class="list"><div class="lh">{lh}{more}</div>{r_html}</div>'
            f'<div class="foot"><div class="cta">দোকানভেদে দাম মিলিয়ে কিনুন, টাকা বাঁচান'
            f'<small>দাম {dmy(today)} অনুযায়ী · কেনার আগে দোকানে মিলিয়ে নিন</small></div>'
            f'<div class="url">damtulona.com</div></div></div></body></html>')


# ক্যাপশন: একই রকম লেখা রোজ না যায়, তাই তারিখ ধরে ধরন ঘোরে
OPENERS_DN = [
    "{emo} {head}! আজকের {poss} বাজারের খবর 👇",
    "📉 {head}! কোন মডেলে কত কমল, দেখে নিন 👇",
    "🤔 {name} কেনার কথা ভাবছেন? সুখবর, আজ {head} 🎉",
    "💰 টাকা বাঁচানোর খবর! {emo} {head} 👇",
]
OPENERS_OTHER = [
    "{emo} আজকের {poss} বাজার: {head}। বড় পরিবর্তনগুলো 👇",
    "📊 {head}। কেনার আগে দোকানভেদে দাম মিলিয়ে নিন 👇",
    "🔔 {poss} বাজারের খবর: {head} {emo}",
]


def caption(t, stores, today, link):
    head = _headline(t)
    emo = EMOJI.get(t["key"], "🛒")
    poss = POSS.get(t["key"], t["name"])
    ops = OPENERS_DN if (t["n_dn"] and t["n_dn"] >= t["n_up"]) else OPENERS_OTHER
    op = ops[int(today.replace("-", "")) % len(ops)]
    lines = [op.format(head=head, poss=poss, name=t["name"], emo=emo), "", f"🗓️ {dmy(today)}", ""]
    sn = lambda s: stores.get(s, {}).get("name", s)
    shown = 0
    up_lead = t["n_up"] > t["n_dn"]
    dn_all, up_all = uniq(t["dn"]), uniq(t["up"])
    dn_rows = dn_all[:1] if up_lead else dn_all[:3]
    up_rows = up_all[:3] if (up_lead or not dn_all) else up_all[:1]
    if up_lead:
        for c in up_rows:
            lines.append(f'🔺 {short(c["name"], 60)}\n   💵 {tk(c["new"])} (আগে {tk(c["old"])}, {tk(c["diff"])} বেশি) · 🏬 {sn(c["store"])}')
            shown += 1
        up_rows = []
    for c in dn_rows:
        lines.append(f'✅ {short(c["name"], 60)}\n   💵 {tk(c["new"])} (আগে {tk(c["old"])}, {tk(c["diff"])} কম) · 🏬 {sn(c["store"])}')
        shown += 1
    for c in up_rows:
        lines.append(f'🔺 {short(c["name"], 60)}\n   💵 {tk(c["new"])} (আগে {tk(c["old"])}, {tk(c["diff"])} বেশি) · 🏬 {sn(c["store"])}')
        shown += 1
    if not t["dn"] and not t["up"]:
        for c in uniq(t["new"])[:3]:
            lines.append(f'🆕 {short(c["name"], 60)}\n   💵 {tk(c["price"])} · 🏬 {sn(c["store"])}')
            shown += 1
    rest = t["n_dn"] + t["n_up"] + t["n_new"] - shown
    if rest > 0:
        lines.append(f"\n➕ আরও {bn(rest)}টি পরিবর্তন সাইটে")
    # বাইরের লিংক নেই: ফেসবুক পেজে মাসে ২টার বেশি লিংক-পোস্টে লিংক কাজ করে না, আর লিংকে রিচ কমে
    lines += ["", "🛒 একই প্রোডাক্ট দোকানভেদে আলাদা দামে বিক্রি হয়। কেনার আগে সব দোকানের দাম মিলিয়ে নিন, টাকা বাঁচান!",
              "🔎 সব দোকানের দাম দেখতে গুগলে লিখুন: দামতুলনা", "",
              f"#দামতুলনা #{t['name'].replace(' ', '_')}_দাম #বাজার_আপডেট #damtulona"]
    return "\n".join(lines)


def build(daily, stores, today, DIST, SITE_URL, items=None):
    """আজকের বাজারের ট্যাব থেকে পোস্টের HTML আর কাজের তালিকা (dist/_fb_jobs.json)।"""
    items = items or {}
    src = DIST / "fb" / "_src"
    src.mkdir(parents=True, exist_ok=True)
    site = (SITE_URL or "https://damtulona.com").rstrip("/")
    jobs = []
    for t in daily["tabs"]:
        if t["key"] == "all" or t["n_dn"] + t["n_up"] + t["n_new"] < FB_MIN:
            continue
        stem = f"damtulona-{t['key']}-{today}"
        rows = _rows(t, stores, items)
        (src / f"{stem}.html").write_text(html(t, stores, today, rows, stem), encoding="utf-8")
        link = f"{site}/bazar/aj/?s=fb#{t['key']}"
        jobs.append({"key": t["key"], "category": t["name"], "date": today, "file": f"{stem}.jpg", "src": f"fb/_src/{stem}.html",
                     "imgs": [r[6] for r in rows], "image_url": f"{site}/fb/{today}/{stem}.jpg", "link": link,
                     "title": _headline(t), "caption": caption(t, stores, today, link)})
    (DIST / "_fb_jobs.json").write_text(json.dumps(jobs, ensure_ascii=False))
    return jobs
