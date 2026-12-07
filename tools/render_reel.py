"""ফেসবুক রিলস বানানো (web/fbreel.py-র দৃশ্য থেকে): প্রতিটা দৃশ্য ফ্রেম ধরে ধরে → ভিডিও → জোড়া → মিউজিক।

প্রোডাক্টের আসল ছবি render_fb.py-র মতোই স্টোর থেকে নামানো হয়। মিউজিক: web/static/music/-এ নিজের ফাইল থাকলে সেগুলো
পালা করে, না থাকলে tools/reel_music.py দিয়ে বানানো সুর। ভিডিওর মেটাডাটা মুছে শুধু ব্র্যান্ডের নাম বসে।
ফলাফল: dist/fb/<তারিখ>/damtulona-reel-<তারিখ>.mp4 + .txt (ক্যাপশন), আর dist/fb/reel.json।
চালানো: python -m tools.render_reel
"""
import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

from tools.render_fb import fetch_img

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
def _ffmpeg():
    """ffmpeg: সিস্টেমে থাকলে সেটা, নইলে pip-এর imageio-ffmpeg (GitHub-এর মেশিনে ffmpeg থাকে না)।"""
    f = shutil.which("ffmpeg")
    if f:
        return f
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


FF = _ffmpeg()
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30"]


def music(seconds, out, date):
    own = sorted(p for p in (ROOT / "web/static/music").glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac"))
    if own:
        src = own[int(date.replace("-", "")) % len(own)]
        subprocess.run([FF, "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src), "-t", f"{seconds:.2f}",
                        "-af", f"volume=0.6,afade=t=in:d=0.6,afade=t=out:st={seconds - 1.8:.2f}:d=1.8", "-ac", "2", "-ar", "44100", out], check=True)
    else:
        from tools.reel_music import make
        make(seconds, out, date)


def main():
    jf = DIST / "_reel_job.json"
    if not jf.exists():
        print("আজ রিলস বানানোর মতো খবর নেই")
        return
    job = json.loads(jf.read_text())
    work = DIST / "fb" / "_reel"
    (work / "img").mkdir(parents=True, exist_ok=True)
    got = tot = 0
    for sc in job["scenes"]:
        for name, cands in sc["imgs"]:
            tot += 1
            got += fetch_img(cands, work / "img" / name)
    print(f"রিলসের প্রোডাক্টের ছবি: {got}/{tot}")

    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    fps = job.get("fps", 30)
    parts = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for i, sc in enumerate(job["scenes"]):
            pg.goto(f"http://127.0.0.1:{port}/{sc['src']}")
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready")
            n = round(sc["dur"] * fps)
            tmp, part = work / f"part{i}.tmp.mp4", work / f"part{i}.mp4"
            ff = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg",
                                   "-i", "-", *ENC, str(tmp)], stdin=subprocess.PIPE)
            for f in range(n):
                pg.evaluate(f"seek({f / fps:.4f})")
                ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait() != 0:
                raise SystemExit(f"দৃশ্য {i} ভিডিও হয়নি")
            tmp.rename(part)
            parts.append(part)
        b.close()
    srv.shutdown()

    total = sum(sc["dur"] for sc in job["scenes"])
    (work / "list.txt").write_text("".join(f"file '{x.name}'\n" for x in parts))
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy",
                    str(work / "video.mp4")], check=True)
    music(total, str(work / "music.wav"), job["date"])
    out_dir = DIST / "fb" / job["date"]
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / (job["file"][:-4] + ".tmp.mp4")
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(work / "video.mp4"), "-i", str(work / "music.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    "-map_metadata", "-1", "-metadata", "artist=Damtulona (damtulona.com)", "-metadata", "copyright=(c) Damtulona",
                    "-metadata", f"title=Damtulona market update {job['date']}", "-movflags", "+faststart", str(tmp)], check=True)
    os.replace(tmp, out_dir / job["file"])
    (out_dir / (job["file"][:-4] + ".txt")).write_text(job["caption"] + "\n", encoding="utf-8")
    (DIST / "fb" / "reel.json").write_text(json.dumps({k: v for k, v in job.items() if k != "scenes"}, ensure_ascii=False, indent=1))
    shutil.rmtree(work, ignore_errors=True)
    jf.unlink(missing_ok=True)
    print(f"রিলস তৈরি: {job['file']} ({total:.1f} সেকেন্ড)")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("রিলস হয়নি:", e, file=sys.stderr)
        sys.exit(1)
