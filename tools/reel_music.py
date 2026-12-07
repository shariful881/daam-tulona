"""রিলসের হালকা ব্যাকগ্রাউন্ড মিউজিক: কোড দিয়ে নিজেরাই বানানো (কপিরাইটের ঝামেলা নেই)।

নরম প্যাড কর্ড + প্লাক আর্পেজিও + হালকা কিক/শেকার, শেষে ধীরে মিলিয়ে যায়। তারিখ ধরে কর্ড আর গতি একটু বদলায়,
তাই রোজ হুবহু একই সুর বাজে না। নিজের পছন্দের রয়্যালটি-ফ্রি মিউজিক (mp3/m4a/wav) web/static/music/-এ রাখলে
সেগুলোই পালা করে বাজবে (render_reel.py দেখে)।
চালানো: python -m tools.reel_music <সেকেন্ড> <out.wav> [তারিখ]
"""
import sys
import wave

import numpy as np

SR = 44100
PROGS = [  # (MIDI নোট) প্রতিটা কর্ড এক বার
    [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]],   # Fmaj7 Em7 Dm7 Cmaj7
    [[48, 52, 55, 59], [45, 48, 52, 55], [53, 57, 60, 64], [55, 59, 62, 65]],   # Cmaj7 Am7 Fmaj7 G7
    [[50, 53, 57, 60], [55, 59, 62, 65], [48, 52, 55, 59], [45, 48, 52, 55]],   # Dm7 G7 Cmaj7 Am7
]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a, r):
    e = np.ones(n)
    a, r = min(a, n), min(r, n)
    e[:a] = np.linspace(0, 1, a)
    e[n - r:] *= np.linspace(1, 0, r)
    return e


def pluck(f, dur, seed):
    """Karplus-Strong প্লাক (নরম গিটার/কালিম্বার মতো)।"""
    n, p = int(dur * SR), max(2, int(SR / f))
    rng = np.random.default_rng(seed)
    buf = rng.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return out * np.exp(-np.linspace(0, 5, n))


def make(seconds, out, date="2026-01-01"):
    seed = int(date.replace("-", ""))
    rng = np.random.default_rng(seed)
    prog = PROGS[seed % len(PROGS)]
    bpm = 84 + seed % 3 * 4
    beat = 60 / bpm
    bar = beat * 4
    n = int(seconds * SR)
    mix = np.zeros(n + SR * 3)
    t_all = np.arange(int(bar * SR)) / SR
    # প্যাড
    b = 0
    while b * bar < seconds + bar:
        ch = prog[b % len(prog)]
        seg = np.zeros_like(t_all)
        for m in ch:
            f = hz(m)
            vib = 1 + 0.002 * np.sin(2 * np.pi * 4.5 * t_all)
            seg += np.sin(2 * np.pi * f * vib * t_all) + 0.25 * np.sin(2 * np.pi * 2 * f * t_all) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t_all)
        seg *= env(len(seg), int(0.6 * SR), int(0.6 * SR)) * 0.035
        s = int(b * bar * SR)
        mix[s:s + len(seg)] += seg[:max(0, len(mix) - s)]
        # বেস
        bass = np.sin(2 * np.pi * hz(ch[0] - 12) * t_all) * env(len(t_all), 800, int(0.4 * SR)) * 0.10
        mix[s:s + len(bass)] += bass[:max(0, len(mix) - s)]
        # আর্পেজিও (আট ভাগ)
        pat = [0, 2, 1, 3, 2, 1, 3, 2] if b % 2 == 0 else [0, 1, 2, 3, 2, 3, 1, 2]
        for k, idx in enumerate(pat):
            if rng.random() < 0.12:
                continue
            p = pluck(hz(ch[idx] + 12), beat * 1.5, seed + b * 8 + k) * 0.16
            st = s + int(k * beat / 2 * SR)
            mix[st:st + len(p)] += p[:max(0, len(mix) - st)]
        b += 1
    # নরম কিক আর শেকার
    kick_t = np.arange(int(0.35 * SR)) / SR
    kick = np.sin(2 * np.pi * (50 + 60 * np.exp(-kick_t * 30)) * kick_t) * np.exp(-kick_t * 9) * 0.22
    shk = rng.uniform(-1, 1, int(0.06 * SR)) * np.exp(-np.linspace(0, 8, int(0.06 * SR))) * 0.025
    shk = np.diff(shk, prepend=0)  # উঁচু সুর
    i = 0
    while i * beat < seconds:
        st = int(i * beat * SR)
        if i % 4 in (0, 2) and i >= 4:      # প্রথম বারে শুধু সুর
            mix[st:st + len(kick)] += kick[:max(0, len(mix) - st)]
        so = int((i + 0.5) * beat * SR)
        mix[so:so + len(shk)] += shk[:max(0, len(mix) - so)]
        i += 1
    # হালকা রিভার্ব (কয়েকটা দেরি)
    wet = np.zeros_like(mix)
    for d, g in ((0.031, .35), (0.047, .3), (0.083, .25), (0.12, .2), (0.17, .14)):
        k = int(d * SR)
        wet[k:] += mix[:-k] * g
    mix = (mix + wet * 0.6)[:n]
    mix *= env(n, int(0.8 * SR), int(1.8 * SR))
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.5      # হালকা ভলিউম
    st = np.stack([mix, np.roll(mix, int(0.012 * SR))], axis=1)   # একটু চওড়া স্টেরিও
    pcm = (st * 32767).astype("<i2")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    make(float(sys.argv[1]), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "2026-01-01")
