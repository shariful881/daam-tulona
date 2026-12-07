"""ফেসবুক পোস্টের ছবি বানানো (সাইট বানানোর পরে চলে; web/fbpost.py-র HTML থেকে)।

প্রতিটা পোস্ট: Chromium-এ ১০৮০×১৩৫০ স্ক্রিনশট (PNG) → Pillow দিয়ে নতুন করে JPG।
নতুন ছবিতে আগের কোনো মেটাডাটা থাকে না (EXIF, ICC, XMP, সময়, সফটওয়্যারের নাম, লোকেশন কিছুই না);
শুধু দামতুলনার ব্র্যান্ড-তথ্য বসানো হয় (Artist, Copyright, বর্ণনা)।
প্রোডাক্টের আসল ছবি স্টোরের ঠিকানা থেকে নামানো হয় (সাইটের মতোই, নিজের সার্ভারে রাখা হয় না); না পেলে ক্যাটাগরির চিহ্ন বসে।
প্রতিটা ছবির পাশে একই নামের .txt-এ পোস্টের ক্যাপশন (ইমোজিসহ)।
ফলাফল: dist/fb/<তারিখ>/<ফাইল>.jpg + .txt, dist/fb/<তারিখ>/posts.json আর dist/fb/latest.json। HTML সোর্স শেষে মুছে ফেলা হয়।
চালানো: python -m tools.render_fb
"""
import functools
import http.server
import io
import json
import shutil
import socketserver
import sys
import threading
from pathlib import Path

DIST = Path(__file__).resolve().parent.parent / "dist"
BRAND = "Damtulona (damtulona.com)"


def clean_jpeg(png_bytes, out, title):
    """PNG থেকে মেটাডাটা-মুক্ত JPG, শুধু ব্র্যান্ডের EXIF সহ।"""
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes))
    clean = Image.new("RGB", im.size)
    clean.paste(im.convert("RGB"))          # শুধু পিক্সেল নেওয়া হলো; im.info-র কিছুই আসে না
    exif = Image.Exif()
    exif[0x013B] = BRAND                                  # Artist
    exif[0x8298] = "(c) Damtulona - damtulona.com"        # Copyright
    exif[0x010E] = title                                  # ImageDescription (ইংরেজি, ASCII)
    clean.save(out, "JPEG", quality=92, optimize=True, progressive=True, subsampling=0, exif=exif.tobytes())


UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def fetch_img(cands, out):
    """প্রথম যে ছবিটা খোলে সেটা PNG করে রাখা (webp/jpg যা-ই হোক); না পেলে False।"""
    import urllib.request
    from PIL import Image
    for url, home in cands:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": home or url, "Accept": "image/*"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = r.read(5_000_000)
            im = Image.open(io.BytesIO(data))
            im.load()
            if min(im.size) < 80:
                continue
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGBA", im.size, "white")
                bg.alpha_composite(im)
                im = bg
            im.convert("RGB").save(out, "PNG")
            return True
        except Exception:
            continue
    return False


def main():
    jf = DIST / "_fb_jobs.json"
    jobs = json.loads(jf.read_text()) if jf.exists() else []
    if not jobs:
        print("ফেসবুক পোস্টের ছবি বানানোর কিছু নেই")
        return
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    done = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for j in jobs:
            try:
                out_dir = DIST / "fb" / j["date"]
                out_dir.mkdir(parents=True, exist_ok=True)
                stem = j["file"][:-4]
                (DIST / "fb" / "_src" / "img").mkdir(exist_ok=True)
                got = sum(fetch_img(c, DIST / "fb" / "_src" / "img" / f"{stem}-{i}.png") for i, c in enumerate(j.get("imgs", [])))
                pg.goto(f"http://127.0.0.1:{port}/{j['src']}")
                pg.wait_for_load_state("networkidle")
                pg.evaluate("document.fonts.ready")
                png = pg.screenshot(type="png", clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
                clean_jpeg(png, out_dir / j["file"], f"Damtulona market update: {j['key']} {j['date']}")
                (out_dir / f"{stem}.txt").write_text(j["caption"] + "\n", encoding="utf-8")
                done.append({k: v for k, v in j.items() if k not in ("src", "imgs")})
                print(f"{j['file']}: প্রোডাক্টের ছবি {got}/{len(j.get('imgs', []))}")
            except Exception as e:  # একটা ব্যর্থ হলে বাকিগুলো চলবে
                print("ছবি হয়নি:", j["file"], e, file=sys.stderr)
        b.close()
    srv.shutdown()
    shutil.rmtree(DIST / "fb" / "_src", ignore_errors=True)
    jf.unlink(missing_ok=True)
    if done:
        (DIST / "fb" / done[0]["date"] / "posts.json").write_text(json.dumps(done, ensure_ascii=False, indent=1))
        (DIST / "fb" / "latest.json").write_text(json.dumps(done, ensure_ascii=False, indent=1))
    print(f"{len(done)}/{len(jobs)}টি ফেসবুক পোস্টের ছবি তৈরি হয়েছে")


if __name__ == "__main__":
    main()
