"""বাজার আপডেটের ক্যাটাগরিভিত্তিক ছবি ফেসবুক পেজে শিডিউল করে পোস্ট করে (রাতের রানে, ছবি তৈরির পরে)।

চালু করতে (একবারই), বিস্তারিত নিয়ম claude/বাজার_আপডেট_প্ল্যান.md-তে:
  ১) Meta Business-এ System User বানিয়ে পেজের "Never expire" টোকেন (pages_manage_posts, pages_read_engagement, pages_show_list)।
  ২) রিপো → Settings → Secrets and variables → Actions:
       Secrets  → FB_PAGE_TOKEN = সেই টোকেন
       Variables → FB_PAGE_ID   = পেজের আইডি (সংখ্যা)
  ৩) config/facebook.json: চালু/বন্ধ, কোন ক্যাটাগরি, কোন সময়ে।
টোকেন বা পেজ আইডি না থাকলে কিছুই করে না।

যা করে: dist/fb/latest.json থেকে আজকের পোস্টগুলো নিয়ে প্রতিটা ছবি + ক্যাপশন পেজে "শিডিউল" করে দেয় (config-এর সময়ে)।
একই দিনের একই ক্যাটাগরি দুবার যায় না (data/fb_posted.json-এ হিসাব থাকে)।
চালানো: python -m tools.fb_post          (আসল পোস্ট)
         python -m tools.fb_post --dry    (শুধু দেখায় কখন কী যাবে, কিছু পাঠায় না)
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST, DATA = ROOT / "dist", ROOT / "data"
BD = timezone(timedelta(hours=6))
MIN_AHEAD = timedelta(minutes=15)   # ফেসবুক কমপক্ষে ১০ মিনিট পরের শিডিউল নেয়
MIN_GAP = timedelta(minutes=30)


def plan(posts, times, now):
    """প্রতিটা পোস্টের সময়: config-এর সময়, তবে আগের পোস্টের অন্তত ৩০ মিনিট পরে আর এখন থেকে অন্তত ১৫ মিনিট পরে।"""
    out, prev = [], None
    for i, p in enumerate(posts):
        hh, mm = (times[i] if i < len(times) else times[-1]).split(":")
        t = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
        t = max(t, now + MIN_AHEAD)
        if prev:
            t = max(t, prev + MIN_GAP)
        out.append((p, t))
        prev = t
    return out


def upload(api, page, token, img, message, when):
    import requests
    with open(img, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/{api}/{page}/photos",
                          data={"message": message, "published": "false", "scheduled_publish_time": str(int(when.timestamp())),
                                "access_token": token},
                          files={"source": (img.name, f, "image/jpeg")}, timeout=120)
    js = r.json() if r.headers.get("content-type", "").startswith(("application/json", "text/javascript")) else {}
    if r.ok and js.get("id"):
        return js["id"], None
    err = (js.get("error") or {})
    return None, f'{err.get("code", r.status_code)}: {err.get("message", r.text[:200])}'


def main(dry=False):
    cfg = json.loads((ROOT / "config/facebook.json").read_text())
    token, page = os.environ.get("FB_PAGE_TOKEN", "").strip(), os.environ.get("FB_PAGE_ID", "").strip()
    if not cfg.get("enabled"):
        print("ফেসবুক অটো-পোস্ট বন্ধ (config/facebook.json)")
        return
    if not dry and (not token or not page):
        print("ফেসবুক টোকেন/পেজ আইডি সেট নেই, পোস্ট বাদ")
        return
    lf = DIST / "fb" / "latest.json"
    posts = json.loads(lf.read_text()) if lf.exists() else []
    now = datetime.now(BD)
    today = now.strftime("%Y-%m-%d")
    order = cfg.get("categories") or []
    posts = sorted((p for p in posts if p["date"] == today and p["key"] in order), key=lambda p: order.index(p["key"]))
    sf = DATA / "fb_posted.json"
    state = json.loads(sf.read_text()) if sf.exists() else {}
    done = set(state.get(today, []))
    posts = [p for p in posts if p["key"] not in done]
    if not posts:
        print("আজ ফেসবুকে নতুন পোস্ট নেই")
        return
    ok = 0
    for p, when in plan(posts, cfg.get("times") or ["10:00"], now):
        img = DIST / "fb" / p["date"] / p["file"]
        if dry:
            print(f"[dry] {when:%H:%M} · {p['key']} · {p['title']}")
            continue
        pid, err = upload(cfg.get("api_version", "v26.0"), page, token, img, p["caption"], when)
        if pid:
            ok += 1
            done.add(p["key"])
            print(f"শিডিউল হয়েছে {when:%H:%M}: {p['key']} ({p['title']})")
        else:
            print(f"পোস্ট হয়নি {p['key']}: {err}", file=sys.stderr)
            if err.split(":")[0] in ("190", "200", "10"):   # টোকেন/অনুমতির সমস্যা: বাকিগুলোও হবে না
                break
    if not dry:
        state[today] = sorted(done)
        keep = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        state = {d: v for d, v in state.items() if d >= keep}
        sf.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n")
        print(f"{ok}/{len(posts)}টি পোস্ট ফেসবুকে শিডিউল হয়েছে")
        if ok < len(posts):
            sys.exit(1)


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
