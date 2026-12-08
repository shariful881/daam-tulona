"""ফেসবুক রিলস: আজকের বাজার থেকে প্রতিদিন একটা ১০৮০×১৯২০ মোশন-ভিডিও (ভয়েস নেই, হালকা ব্যাকগ্রাউন্ড মিউজিক)।

গঠন: শুরু (আজকের বাজার, মোট কমা/বাড়া) → সবচেয়ে বেশি খবরের কয়েকটা ক্যাটাগরি (প্রতিটায় বড় ২টা দামের বদল,
আসল ছবিসহ) → শেষ (damtulona.com)। প্রতিটা দৃশ্য আলাদা HTML/CSS; tools/render_reel.py ফ্রেম ধরে ধরে ভিডিও বানায়।
নিয়ম ফেসবুক পোস্টের মতোই (web/fbpost.py): সন্দেহজনক দাম নেই, দাম তোলার সময় নেই, শুধু তারিখ।
রিলসে নিচের ~৩৫০px আর ডানের ~১৫০px-এ ফেসবুকের বোতাম/লেখা থাকে, তাই জরুরি লেখা সেখানে রাখা হয় না।
"""
import json
from html import escape

from web.bazar import POSS, bn, dmy, pct_s, short, tk
from web.fbpost import EMOJI, LOGO, _ff, uniq

FPS = 30
MAX_CATS = 5        # রিলসে সর্বোচ্চ এতগুলো ক্যাটাগরি (খবরের পরিমাণ অনুযায়ী বাছাই)
MIN_CHG = 3         # ক্যাটাগরিতে অন্তত এতগুলো দাম বদল
D_INTRO, D_CAT, D_OUTRO = 3.2, 4.6, 3.6

BASE_CSS = _ff() + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#0f2825}
body{font-family:A,sans-serif;color:#fff;word-spacing:.1em}
.stage{position:absolute;inset:0;overflow:hidden;background:linear-gradient(160deg,#0f2825 0%,#17403a 55%,#0f2825 100%)}
.blob{position:absolute;border-radius:50%;filter:blur(2px)}
.b1{width:760px;height:760px;right:-260px;top:-200px;border:90px solid rgba(239,169,71,.10);animation:spin 12s linear infinite}
.b2{width:520px;height:520px;left:-200px;bottom:120px;background:rgba(255,255,255,.035);animation:float 6s ease-in-out infinite alternate}
.b3{width:180px;height:180px;right:120px;bottom:520px;background:rgba(239,169,71,.08);animation:float 4s ease-in-out infinite alternate-reverse}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes float{from{transform:translateY(-30px)}to{transform:translateY(40px)}}
.brand{position:absolute;left:70px;top:110px;display:flex;align-items:center;gap:16px;animation:fadeDown .6s .05s both}
.mark{width:70px;height:70px}
.word{font-size:50px;font-weight:800;letter-spacing:-.5px;line-height:1}
.word span{color:#efa947}
.date{position:absolute;right:70px;top:122px;border:2px solid rgba(239,169,71,.7);color:#f6c77e;font-weight:600;font-size:28px;padding:8px 24px;border-radius:40px;animation:fadeDown .6s .15s both}
@keyframes fadeDown{from{opacity:0;transform:translateY(-40px)}to{opacity:1;transform:none}}
@keyframes up{from{opacity:0;transform:translateY(70px)}to{opacity:1;transform:none}}
@keyframes pop{0%{opacity:0;transform:scale(.6)}70%{opacity:1;transform:scale(1.06)}100%{opacity:1;transform:scale(1)}}
@keyframes slideL{from{opacity:0;transform:translateX(-120px)}to{opacity:1;transform:none}}
@keyframes out{to{opacity:0;transform:translateY(-50px)}}
@keyframes strike{from{width:0}to{width:100%}}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
.exit{animation:out .35s var(--x) both}
"""

INTRO_CSS = """
.wrap{position:absolute;left:70px;right:70px;top:400px}
.kick{display:inline-flex;align-items:center;gap:14px;background:rgba(255,255,255,.09);padding:10px 26px 10px 18px;border-radius:50px;font-size:34px;font-weight:600;color:#f6dcb0;animation:slideL .6s .3s both}
.h{font-size:150px;font-weight:800;line-height:1.02;margin-top:30px;animation:up .7s .45s both}
.h em{font-style:normal;color:#efa947}
.s{font-size:40px;color:#c9ddd8;margin-top:22px;animation:up .6s .7s both}
.stats{display:flex;flex-direction:column;gap:26px;margin-top:70px}
.st{display:flex;align-items:center;gap:28px;background:#fff;color:#12302c;border-radius:34px;padding:26px 34px;box-shadow:0 20px 40px rgba(0,0,0,.25)}
.st .ic{width:96px;height:96px;border-radius:28px;display:flex;align-items:center;justify-content:center;font-size:48px;font-weight:800;background:var(--s);color:var(--c);flex:none}
.st b{font-size:86px;font-weight:800;line-height:1;color:var(--c)}
.st i{font-style:normal;font-size:38px;font-weight:600;color:#5b706c;margin-left:6px}
"""

CAT_CSS = """
.top{position:absolute;left:70px;right:70px;top:340px}
.pill{display:inline-flex;align-items:center;gap:14px;background:#efa947;color:#12302c;padding:12px 30px 12px 20px;border-radius:50px;font-size:38px;font-weight:800;animation:slideL .5s .1s both}
.pill i{font-style:normal;font-size:40px}
.h{font-size:96px;font-weight:800;line-height:1.08;margin-top:34px;word-spacing:.16em;animation:up .6s .25s both}
.h em{font-style:normal;color:#efa947}
.s{font-size:38px;color:#c9ddd8;margin-top:16px;animation:up .5s .45s both}
.cards{position:absolute;left:60px;right:60px;top:860px;display:flex;flex-direction:column;gap:34px}
.card{background:#fff;color:#12302c;border-radius:40px;padding:30px;display:flex;gap:30px;align-items:center;box-shadow:0 24px 50px rgba(0,0,0,.28);animation:up .6s var(--d) both}
.pic{width:230px;height:230px;flex:none;border-radius:30px;border:3px solid #edf1f0;background:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden}
.pic img{max-width:86%;max-height:86%;object-fit:contain}
.pic b{display:none;font-size:90px}
.pic.noimg{background:#f1f5f4}.pic.noimg img{display:none}.pic.noimg b{display:block}
.info{flex:1;min-width:0}
.n{font-family:P,A,sans-serif;font-size:32px;font-weight:600;line-height:1.3;word-spacing:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.st{display:inline-block;margin-top:12px;font-size:26px;font-weight:600;color:#3c5652;background:#eef3f2;padding:4px 18px;border-radius:24px;word-spacing:0}
.pr{display:flex;align-items:baseline;gap:18px;margin-top:16px;flex-wrap:wrap}
.new{font-size:62px;font-weight:800;line-height:1;animation:pop .5s var(--d2) both}
.old{position:relative;font-size:34px;font-weight:600;color:#9aa8a5}
.old:after{content:"";position:absolute;left:0;top:52%;height:4px;background:#b4472f;border-radius:2px;animation:strike .4s var(--d3) both}
.chip{display:inline-block;margin-top:14px;font-size:32px;font-weight:800;padding:6px 20px;border-radius:30px;background:var(--s);color:var(--c);word-spacing:0;animation:pop .45s var(--d3) both}
.more{margin:4px 0 0 10px;font-size:32px;font-weight:600;color:#f6c77e;animation:up .5s 1.6s both}
"""

OUTRO_CSS = """
.wrap{position:absolute;left:70px;right:70px;top:470px;text-align:center}
.logo{display:inline-flex;align-items:center;gap:22px;animation:pop .6s .1s both}
.logo .mark{width:120px;height:120px}
.logo .word{font-size:96px}
.h{font-size:96px;font-weight:800;line-height:1.15;margin-top:80px;animation:up .6s .4s both}
.h em{font-style:normal;color:#efa947}
.s{font-size:40px;color:#c9ddd8;margin-top:28px;line-height:1.4;animation:up .6s .6s both}
.btn{display:inline-block;margin-top:80px;background:#efa947;color:#12302c;font-size:62px;font-weight:800;padding:26px 60px;border-radius:40px;
  animation:pop .5s .85s both,pulse 1.4s 1.4s ease-in-out infinite;box-shadow:0 20px 50px rgba(239,169,71,.35)}
.tags{margin-top:60px;font-size:34px;color:#9fbdb7;animation:up .5s 1.1s both}
"""

SEEK_JS = """<script>
window.seek=function(t){document.getAnimations().forEach(function(a){a.pause();a.currentTime=t*1000});
document.querySelectorAll('[data-n]').forEach(function(e){var n=+e.dataset.n,s=+e.dataset.s,d=+(e.dataset.d||0.9),p=Math.max(0,Math.min(1,(t-s)/d));
var v=Math.round(n*(1-Math.pow(1-p,3)));e.textContent=v.toLocaleString('en-US').replace(/\\d/g,function(x){return '০১২৩৪৫৬৭৮৯'[x]})+(e.dataset.u||'')})};
</script>"""


def _page(css, body, dur):
    return (f'<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="robots" content="noindex"><style>{BASE_CSS}{css}'
            f'</style></head><body style="--x:{dur - 0.38:.2f}s"><div class="stage"><div class="blob b1"></div><div class="blob b2"></div>'
            f'<div class="blob b3"></div>{body}</div>{SEEK_JS}</body></html>')


def _head(today):
    return f'<div class="brand exit">{LOGO}<div class="word">দাম<span>তুলনা</span></div></div><div class="date exit">{dmy(today)}</div>'


def intro(t0, today):
    rows = [(t0["n_dn"], "টির দাম কমেছে", "#16794d", "#e3f4ea", "▼"), (t0["n_up"], "টির দাম বেড়েছে", "#b4472f", "#fbe9e4", "▲"),
            (t0["n_new"], "টি নতুন প্রোডাক্ট", "#b06a0c", "#fdf0dc", "★")]
    stats = "".join(f'<div class="st" style="--c:{c};--s:{s};animation:slideL .55s {0.95 + i * 0.18:.2f}s both"><div class="ic">{ic}</div>'
                    f'<div><b data-n="{n}" data-s="{1.0 + i * 0.18:.2f}">{bn(n)}</b><i>{lab}</i></div></div>'
                    for i, (n, lab, c, s, ic) in enumerate(rows) if n)
    body = (_head(today) + '<div class="wrap exit"><div class="kick">🛒 ইলেকট্রনিক্সের দাম</div>'
            '<div class="h">আজকের<br><em>বাজার</em></div><div class="s">কোন জিনিসের দাম কমল, কোনটার বাড়ল 👇</div>'
            f'<div class="stats">{stats}</div></div>')
    return _page(INTRO_CSS, body, D_INTRO)


def cat_scene(t, stores, items, today, stem, k):
    sn = lambda s: stores.get(s, {}).get("name", s)
    up_lead = t["n_up"] > t["n_dn"]
    dn, up = uniq(t["dn"]), uniq(t["up"])
    rows = (up[:2] if up_lead else dn[:2])
    if len(rows) < 2:
        rows += (dn if up_lead else up)[:2 - len(rows)]
    emo = EMOJI.get(t["key"], "🛒")
    p = POSS.get(t["key"], t["name"])
    n = t["n_up"] if up_lead else t["n_dn"]
    word = "বেড়েছে" if up_lead else "কমেছে"
    big = (up if up_lead else dn)[0]["diff"] if (up if up_lead else dn) else 0
    cards, imgs = "", []
    for i, c in enumerate(rows):
        is_dn = c["diff"] < 0
        col, soft = ("#16794d", "#e3f4ea") if is_dn else ("#b4472f", "#fbe9e4")
        d = 0.75 + i * 0.35
        ims = [[u, stores.get(s, {}).get("home", "")] for u, s in (items.get(c["id"]) or {}).get("imgs", [])[:3]]
        imgs.append(ims)
        pic = f'<img src="img/{stem}-{k}-{i}.png" onerror="this.parentNode.classList.add(\'noimg\')">' if ims else ""
        cards += (f'<div class="card" style="--d:{d:.2f}s;--d2:{d + 0.35:.2f}s;--d3:{d + 0.6:.2f}s;--c:{col};--s:{soft}">'
                  f'<div class="pic{"" if ims else " noimg"}">{pic}<b>{emo}</b></div><div class="info">'
                  f'<div class="n">{escape(short(c["name"], 60))}</div><span class="st">{escape(sn(c["store"]))}</span>'
                  f'<div class="pr"><span class="new">{tk(c["new"])}</span><span class="old">{tk(c["old"])}</span></div>'
                  f'<span class="chip">{"▼" if is_dn else "▲"} {tk(c["diff"])} ({pct_s(c["pct"])})</span></div></div>')
    rest = t["n_dn"] + t["n_up"] - len(rows)
    body = (_head(today) + f'<div class="top exit"><div class="pill"><i>{emo}</i>{escape(t["name"])}</div>'
            f'<div class="h"><em><span data-n="{n}" data-s="0.35" data-d="0.8">{bn(n)}</span>টি</em> {p} দাম {word}</div>'
            + (f'<div class="s">সবচেয়ে বেশি {word} {tk(big)} পর্যন্ত</div>' if big else "") + '</div>'
            f'<div class="cards exit">{cards}' + (f'<div class="more">+ আরও {bn(rest)}টি পরিবর্তন সাইটে দেখুন</div>' if rest > 0 else "") + '</div>')
    return _page(CAT_CSS, body, D_CAT), imgs


def outro(today):
    body = (f'<div class="wrap"><div class="logo">{LOGO}<div class="word">দাম<span>তুলনা</span></div></div>'
            '<div class="h">দাম মিলিয়ে কিনুন,<br><em>টাকা বাঁচান</em></div>'
            '<div class="s">একই প্রোডাক্ট, আলাদা দোকানে আলাদা দাম।<br>সব দোকানের আজকের দাম এক জায়গায়।</div>'
            '<div class="btn">damtulona.com</div>'
            f'<div class="tags">দাম {dmy(today)} অনুযায়ী · কেনার আগে দোকানে মিলিয়ে নিন</div></div>')
    return _page(OUTRO_CSS, body, D_OUTRO + 1)   # শেষ দৃশ্যে লেখা মোছে না


def caption(t0, cats, today, link):
    lines = [f"🛒 আজকের বাজার ({dmy(today)}): {bn(t0['n_dn'])}টি প্রোডাক্টের দাম কমেছে, {bn(t0['n_up'])}টির বেড়েছে 👇", ""]
    for t in cats:
        up_lead = t["n_up"] > t["n_dn"]
        lines.append(f"{EMOJI.get(t['key'], '🛒')} {t['name']}: {bn(t['n_up'] if up_lead else t['n_dn'])}টির দাম {'বেড়েছে 🔺' if up_lead else 'কমেছে ✅'}")
    lines += ["", "💰 কেনার আগে সব দোকানের দাম মিলিয়ে নিন, টাকা বাঁচান!", "🔎 সব দোকানের দাম দেখতে গুগলে লিখুন: দামতুলনা", "",
              "#দামতুলনা #বাজার_আপডেট #ইলেকট্রনিক্স_দাম #damtulona #reels"]
    return "\n".join(lines)


def build(daily, stores, today, DIST, SITE_URL, items=None):
    """রিলসের দৃশ্যগুলোর HTML আর কাজের তালিকা (dist/_reel_job.json)।"""
    items = items or {}
    t0 = daily["tabs"][0]
    cats = sorted([t for t in daily["tabs"][1:] if t["n_dn"] + t["n_up"] >= MIN_CHG], key=lambda t: -(t["n_dn"] + t["n_up"]))[:MAX_CATS]
    job_f = DIST / "_reel_job.json"
    if not cats:
        job_f.unlink(missing_ok=True)
        return None
    src = DIST / "fb" / "_reel"
    src.mkdir(parents=True, exist_ok=True)
    stem = f"damtulona-reel-{today}"
    scenes = [{"src": "fb/_reel/s0.html", "dur": D_INTRO, "imgs": []}]
    (src / "s0.html").write_text(intro(t0, today), encoding="utf-8")
    for k, t in enumerate(cats, 1):
        h, imgs = cat_scene(t, stores, items, today, stem, k)
        (src / f"s{k}.html").write_text(h, encoding="utf-8")
        scenes.append({"src": f"fb/_reel/s{k}.html", "dur": D_CAT, "imgs": [[f"{stem}-{k}-{i}.png", c] for i, c in enumerate(imgs)]})
    (src / "s9.html").write_text(outro(today), encoding="utf-8")
    scenes.append({"src": "fb/_reel/s9.html", "dur": D_OUTRO, "imgs": []})
    site = (SITE_URL or "https://damtulona.com").rstrip("/")
    link = f"{site}/bazar/aj/?s=fbr"
    job = {"date": today, "file": f"{stem}.mp4", "fps": FPS, "scenes": scenes, "link": link,
           "title": f"আজকের বাজার · {dmy(today)}", "caption": caption(t0, cats, today, link)}
    job_f.write_text(json.dumps(job, ensure_ascii=False))
    return job
