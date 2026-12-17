"""Batch 4 audio builder: packs ElevenLabs voice clips + hand-synthesized SFX/loops for Roblox.

Output (Assets/Sounds/Build):
  voices_pack.ogg   - all voice lines, regions in audio_manifest.json
  sfx_pack.ogg      - all one-shot SFX, regions in audio_manifest.json
  loop_*.ogg        - seamless ambient loops (one file each)
"""
import json, os, subprocess
import numpy as np
from scipy import signal

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
VOICES = os.path.join(HERE, "Voices")
OUT = os.path.join(HERE, "Build")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(333)
GAP = 0.8  # silence between packed clips (s)


# ---------- io ----------
def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def encode(x, name):
    path = os.path.join(OUT, name)
    data = np.clip(x, -1, 1).astype(np.float32).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "6", path], input=data, check=True)
    return path


# ---------- dsp helpers ----------
def t(d):
    return np.arange(int(d * SR)) / SR


def norm(x, peak=0.89):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def lp(x, f, o=4):
    return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)


def hp(x, f, o=4):
    return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, o=3):
    return signal.sosfilt(signal.butter(o, [lo, hi], "band", fs=SR, output="sos"), x)


def noise(d):
    return rng.standard_normal(int(d * SR))


def brown(d):
    x = np.cumsum(noise(d))
    return hp(x, 20, 2)


def pink(d):
    n = int(d * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) / np.sqrt(np.maximum(f, 20))
    return np.fft.irfft(spec, n)


def env(d, a, r, curve=4.0):
    tt = t(d)
    e = np.minimum(tt / max(a, 1e-4), 1) * np.exp(-curve * np.maximum(tt - a, 0) / max(r, 1e-4))
    return e


def fade(x, fi=0.005, fo=0.02):
    x = x.copy()
    a, b = int(fi * SR), int(fo * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def place(buf, clip, at):
    i = int(at * SR)
    end = min(len(buf), i + len(clip))
    buf[i:end] += clip[:end - i]


def reverb(x, size=1.2, mix=0.25):
    ir_t = t(size)
    ir = rng.standard_normal(len(ir_t)) * np.exp(-6 * ir_t / size)
    ir = lp(ir, 5000)
    wet = signal.fftconvolve(x, ir)[:len(x) + len(ir) - 1]
    dry = np.concatenate([x, np.zeros(len(ir) - 1)])
    return dry * (1 - mix) + norm(wet, np.max(np.abs(x)) or 1) * mix


def modal(freqs, decays, amps, d):
    tt = t(d)
    out = np.zeros_like(tt)
    for f, dc, a in zip(freqs, decays, amps):
        out += a * np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) * np.exp(-tt / dc)
    return out


def loopify(x, xf=1.5):
    """Make x loop seamlessly by crossfading its tail into its head."""
    n = int(xf * SR)
    head, tail = x[:n], x[-n:]
    w = np.linspace(0, 1, n)
    body = x[n:-n] if len(x) > 2 * n else x[n:]
    blended = tail * (1 - w) + head * w
    return np.concatenate([blended, body])


# ---------- SFX (one-shots) ----------
def sfx_phone_ring():
    # electromechanical bell: 20 Hz clapper on two bells, 1.8 s burst
    d = 2.1
    out = np.zeros(int(d * SR))
    strike = modal([1180, 1340, 2950, 3410, 5200], [0.12, 0.11, 0.06, 0.05, 0.03], [1, .8, .35, .3, .12], 0.25)
    for k in range(int(1.8 * 20)):
        place(out, strike * (0.85 + 0.3 * rng.random()), k / 20)
    out = bp(out, 400, 6000, 2)
    return norm(reverb(fade(out, 0.002, 0.25), 0.5, 0.15), 0.8)


def sfx_door_chime():
    # brass shop bell, quick double jingle
    out = np.zeros(int(2.6 * SR))
    for i, at in enumerate([0, 0.11, 0.24, 0.42]):
        base = 1620 * (1 + 0.02 * rng.standard_normal())
        b = modal([base, base * 2.32, base * 4.1, base * 5.6], [0.9, 0.5, 0.25, 0.12], [1, .5, .25, .12], 2.0)
        place(out, b * (1 - 0.18 * i), at)
    return norm(reverb(fade(out), 0.8, 0.2), 0.75)


def sfx_breaker_clunk():
    d = 1.2
    tt = t(d)
    thump = np.sin(2 * np.pi * (70 * tt - 25 * tt ** 2)) * np.exp(-tt / 0.09)
    click = hp(noise(d), 1500) * np.exp(-tt / 0.012)
    metal = modal([420, 980, 1730, 2600], [0.15, 0.1, 0.07, 0.05], [.5, .35, .25, .15], d)
    x = thump * 1.0 + click * 0.5 + metal * 0.35
    return norm(reverb(fade(x), 0.6, 0.2), 0.9)


def sfx_power_down():
    # electrical pop + fluorescent ballast whine dying out
    d = 2.0
    tt = t(d)
    pop = lp(noise(d), 3000) * np.exp(-tt / 0.03)
    f = 120 * np.exp(-tt * 1.4)
    ph = 2 * np.pi * np.cumsum(f) / SR
    whine = sum(np.sin(ph * k) / k for k in range(1, 8)) * np.exp(-tt / 0.5)
    zap = bp(noise(d), 2000, 7000) * np.exp(-tt / 0.15) * (rng.random(len(tt)) > 0.6)
    x = pop * 1.2 + whine * 0.5 + zap * 0.35
    return norm(reverb(fade(x), 0.9, 0.25), 0.9)


def sfx_power_up():
    d = 2.2
    out = np.zeros(int(d * SR))
    tick = lambda: hp(noise(0.03), 1200) * env(0.03, 0.001, 0.008)
    for at in [0.0, 0.18, 0.31, 0.7, 0.78, 1.1]:
        place(out, tick() * (0.6 + 0.4 * rng.random()), at)
    tt = t(1.1)
    hum = sum(np.sin(2 * np.pi * 120 * k * tt) / k for k in range(1, 6)) * np.minimum(tt / 0.2, 1) * np.exp(-tt / 0.6)
    place(out, hum * 0.35, 1.1)
    return norm(fade(out, 0.001, 0.2), 0.8)


def sfx_door_clang():
    d = 2.6
    tt = t(d)
    latch = hp(noise(d), 2000) * np.exp(-tt / 0.01)
    impact = lp(noise(d), 900) * np.exp(-tt / 0.05)
    body = modal([96, 151, 233, 347, 512, 741, 1093, 1610], [0.9, 0.7, 0.55, 0.45, 0.35, 0.25, 0.15, 0.1],
                 [1, .8, .7, .55, .45, .3, .2, .12], d)
    x = latch * 0.4 + impact * 0.9 + body * 0.55
    out = np.zeros(int((d + 0.12) * SR))
    place(out, hp(noise(0.05), 2500) * env(0.05, 0.001, 0.01) * 0.5, 0)  # push-bar click
    place(out, x, 0.12)
    return norm(reverb(fade(out), 1.4, 0.3), 0.9)


def sfx_latch():
    d = 0.5
    tt = t(d)
    slide = bp(noise(d), 1500, 5000) * np.minimum(tt / 0.02, 1) * np.exp(-tt / 0.06) * 0.4
    snap = modal([2300, 3900, 5100], [0.03, 0.02, 0.015], [1, .6, .3], d) * (tt > 0.08)
    return norm(fade(slide + snap * 0.8), 0.7)


def sfx_glass_thud():
    d = 1.0
    tt = t(d)
    thud = np.sin(2 * np.pi * (85 * tt - 20 * tt ** 2)) * np.exp(-tt / 0.07)
    palm = lp(noise(d), 600) * np.exp(-tt / 0.03)
    rattle = bp(noise(d), 1800, 4500) * np.exp(-tt / 0.18) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * tt))
    ring = modal([1450, 2210, 3300], [0.25, 0.18, 0.1], [.4, .25, .15], d)
    x = thud + palm * 0.6 + rattle * 0.18 + ring * 0.12
    return norm(reverb(fade(x), 0.9, 0.22), 0.9)


def sfx_gravel():
    d = 0.32
    out = np.zeros(int(d * SR))
    for _ in range(rng.integers(30, 55)):
        g = bp(noise(0.012), rng.uniform(1500, 4500), 7500, 2) * np.hanning(int(0.012 * SR))
        place(out, g * rng.uniform(0.2, 1), rng.uniform(0, 0.2) ** 1.4)
    out += lp(noise(d), 300) * env(d, 0.005, 0.05) * 0.6
    return norm(fade(out), 0.7)


def sfx_register_beep():
    tt = t(0.14)
    x = np.sin(2 * np.pi * 2730 * tt) * np.minimum(tt / 0.003, 1)
    return norm(fade(x, 0.002, 0.01), 0.45)


def sfx_repair():
    d = 1.3
    out = np.zeros(int(d * SR))
    place(out, hp(noise(0.04), 1500) * env(0.04, 0.001, 0.01), 0)
    place(out, hp(noise(0.04), 1500) * env(0.04, 0.001, 0.01) * 0.7, 0.09)
    tt = t(1.1)
    f = 60 + 60 * np.minimum(tt / 0.4, 1)
    hum = sum(np.sin(2 * np.pi * np.cumsum(f) * k / SR) / k for k in range(1, 7)) * np.minimum(tt / 0.1, 1) * np.exp(-tt / 0.5)
    place(out, hum * 0.4, 0.15)
    return norm(fade(out, 0.001, 0.2), 0.75)


def sfx_sting():
    # dissonant orchestral-ish hit: cluster of detuned saws + boom + noise whoosh
    d = 3.2
    tt = t(d)
    e = np.minimum(tt / 0.01, 1) * np.exp(-tt / 1.0)
    cluster = np.zeros_like(tt)
    for f in [146.8, 155.6, 207.7, 220.0, 311.1, 329.6, 466.2]:
        for det in (-0.4, 0.4):
            cluster += signal.sawtooth(2 * np.pi * (f + det) * tt + rng.uniform(0, 6))
    cluster = lp(cluster, 2400) * e
    boom = np.sin(2 * np.pi * (55 * tt - 8 * tt ** 2)) * np.exp(-tt / 0.6)
    screech = bp(noise(d), 3000, 9000) * np.exp(-tt / 0.25)
    x = cluster * 0.12 + boom * 0.9 + screech * 0.25
    return norm(reverb(fade(x, 0.001, 0.4), 2.0, 0.35), 0.95)


def sfx_sting_soft():
    # reverse swell into low boom (Aisle 4 stepped closer)
    d = 2.6
    tt = t(1.4)
    swell = bp(noise(1.4), 300, 3000) * (tt / 1.4) ** 3
    tone = (np.sin(2 * np.pi * 73.4 * tt) + np.sin(2 * np.pi * 77.8 * tt)) * (tt / 1.4) ** 2.5
    out = np.zeros(int(d * SR))
    place(out, swell * 0.5 + tone * 0.4, 0)
    t2 = t(1.2)
    place(out, np.sin(2 * np.pi * (48 * t2 - 6 * t2 ** 2)) * np.exp(-t2 / 0.45), 1.4)
    return norm(reverb(fade(out, 0.01, 0.3), 1.6, 0.3), 0.9)


def sfx_dawn():
    # 6 AM relief: warm major pad + distant birds
    d = 8.0
    tt = t(d)
    pad = np.zeros_like(tt)
    for f in [220.0, 277.2, 329.6, 440.0, 554.4]:
        pad += np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt))
    pad = lp(pad, 1800) * np.minimum(tt / 2.5, 1) * np.minimum((d - tt) / 2.5, 1)
    birds = np.zeros_like(tt)
    for _ in range(14):
        at = rng.uniform(1.0, d - 1.0)
        nchirp = rng.integers(2, 5)
        base = rng.uniform(2800, 4600)
        for k in range(nchirp):
            ct = t(rng.uniform(0.06, 0.12))
            f = base * (1 + 0.35 * np.sin(np.pi * ct / ct[-1])) * rng.uniform(0.95, 1.05)
            ch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(len(ct))
            place(birds, ch * rng.uniform(0.3, 0.8), at + k * 0.13)
    x = pad * 0.12 + reverb(birds, 1.2, 0.35)[:len(tt)] * 0.25
    return norm(fade(x, 0.05, 0.5), 0.7)


def sfx_flash_click():
    tt = t(0.12)
    x = hp(noise(0.12), 2000) * np.exp(-tt / 0.008) + modal([3100, 4700], [0.01, 0.008], [.5, .3], 0.12)
    return norm(fade(x, 0.001, 0.01), 0.6)


# ---------- loops ----------
def loop_rain_out():
    d = 24
    base = lp(pink(d), 7000) * 0.6 + lp(brown(d), 400) * 0.25
    drops = np.zeros(int(d * SR))
    for _ in range(int(d * 220)):
        g = hp(noise(0.006), rng.uniform(2000, 6000), 2) * np.hanning(int(0.006 * SR))
        place(drops, g * rng.uniform(0.05, 0.4), rng.uniform(0, d - 0.01))
    gust = 0.8 + 0.2 * np.sin(2 * np.pi * t(d) / 12)
    return norm(loopify(base * gust + drops * 0.5), 0.7)


def loop_rain_in():
    d = 24
    roof = lp(pink(d), 1100) * 0.7 + lp(brown(d), 180) * 0.4
    taps = np.zeros(int(d * SR))
    for _ in range(int(d * 40)):
        g = bp(noise(0.02), 500, 1800, 2) * np.hanning(int(0.02 * SR))
        place(taps, g * rng.uniform(0.1, 0.5), rng.uniform(0, d - 0.03))
    for _ in range(int(d * 0.6)):  # occasional drip on glass
        dt = t(0.2)
        drip = np.sin(2 * np.pi * (1600 + 900 * dt) * dt) * np.exp(-dt / 0.03)
        place(taps, drip * 0.25, rng.uniform(0, d - 0.25))
    return norm(loopify(roof + taps * 0.6), 0.7)


def loop_buzz():
    d = 8
    tt = t(d)
    jitter = 1 + 0.002 * np.sin(2 * np.pi * 0.31 * tt)
    ph = 2 * np.pi * np.cumsum(120 * jitter) / SR
    hum = sum((1 / k) * np.sin(ph * k + k) for k in range(1, 16))
    hum = np.tanh(hum * 1.5)
    crackle = hp(noise(d), 3000) * (rng.random(len(tt)) > 0.9985) * 2
    x = bp(hum, 100, 4000, 2) + crackle * 0.3
    return norm(loopify(x, 1.0), 0.6)


def loop_cooler():
    d = 10
    tt = t(d)
    comp = sum(np.sin(2 * np.pi * 58 * k * tt + k) / k ** 1.3 for k in range(1, 8))
    comp *= 1 + 0.08 * np.sin(2 * np.pi * 0.7 * tt)
    fan = bp(pink(d), 150, 900) * 0.8
    x = comp * 0.4 + fan
    return norm(loopify(lp(x, 2500), 1.5), 0.6)


def loop_static():
    d = 6
    hiss = bp(noise(d), 300, 3400) * 0.25
    crack = np.zeros(int(d * SR))
    for _ in range(int(d * 18)):
        g = noise(0.004) * np.hanning(int(0.004 * SR))
        place(crack, g * rng.uniform(0.2, 1), rng.uniform(0, d - 0.01))
    hum = np.sin(2 * np.pi * 60 * t(d)) * 0.05
    return norm(loopify(hiss + bp(crack, 300, 3400) * 0.6 + hum, 0.5), 0.5)


def loop_a4_drone():
    # sub drone + breathy whisper formants, gets used at rising volume while looking down Aisle 4
    d = 14
    tt = t(d)
    drone = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) for f in [41.2, 43.65, 61.7, 82.4, 87.3])
    drone *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * tt)
    breath = np.zeros_like(tt)
    for _ in range(26):  # whisper "syllables"
        sd = rng.uniform(0.18, 0.5)
        st = t(sd)
        syl = noise(sd)
        f1, f2 = rng.uniform(400, 900), rng.uniform(1200, 2600)
        syl = bp(syl, f1 * 0.8, f1 * 1.2, 2) + bp(syl, f2 * 0.85, f2 * 1.15, 2) * 0.7 + hp(syl, 4000) * 0.4
        syl *= np.sin(np.pi * st / sd) ** 2
        place(breath, syl * rng.uniform(0.3, 1), rng.uniform(0, d - sd))
    x = drone * 0.25 + reverb(breath, 1.5, 0.45)[:len(tt)] * 0.6
    return norm(loopify(x, 2.0), 0.75)


# ---------- voices ----------
def prep_voice(path):
    x = decode(path)
    a = np.abs(x)
    thr = 0.02 * a.max()
    idx = np.where(a > thr)[0]
    x = x[max(idx[0] - int(0.05 * SR), 0): min(idx[-1] + int(0.12 * SR), len(x))]
    rms = np.sqrt(np.mean(x[np.abs(x) > thr] ** 2))
    x = x * (0.14 / rms)  # loudness match
    return fade(np.clip(x, -0.98, 0.98), 0.01, 0.04)


def pack(clips, name):
    regions, parts, pos = {}, [np.zeros(int(0.3 * SR))], 0.3
    for key, x in clips:
        regions[key] = [round(pos, 4), round(pos + len(x) / SR, 4)]
        parts += [x, np.zeros(int(GAP * SR))]
        pos += len(x) / SR + GAP
    encode(np.concatenate(parts), name)
    return regions, round(pos, 2)


def main():
    manifest = {}
    vfiles = sorted(f for f in os.listdir(VOICES) if f.lower().endswith(".mp3") and not f.startswith("ElevenLabs_"))
    clips = [(os.path.splitext(f)[0].lower(), prep_voice(os.path.join(VOICES, f))) for f in vfiles]
    manifest["voices"], vlen = pack(clips, "voices_pack.ogg")
    print("voices", len(clips), "clips", vlen, "s")

    sfx = {
        "phone_ring": sfx_phone_ring(), "door_chime": sfx_door_chime(), "breaker_clunk": sfx_breaker_clunk(),
        "power_down": sfx_power_down(), "power_up": sfx_power_up(), "door_clang": sfx_door_clang(),
        "latch": sfx_latch(), "glass_thud": sfx_glass_thud(), "register_beep": sfx_register_beep(),
        "repair": sfx_repair(), "sting": sfx_sting(), "sting_soft": sfx_sting_soft(), "dawn": sfx_dawn(),
        "flash_click": sfx_flash_click(),
    }
    for i in range(1, 5):
        sfx[f"gravel_{i}"] = sfx_gravel()
    manifest["sfx"], slen = pack(list(sfx.items()), "sfx_pack.ogg")
    print("sfx", len(sfx), "clips", slen, "s")

    loops = {"rain_out": loop_rain_out, "rain_in": loop_rain_in, "buzz": loop_buzz, "cooler": loop_cooler,
             "static": loop_static, "a4_drone": loop_a4_drone}
    manifest["loops"] = {}
    loop_clips = []
    for k, fn in loops.items():
        x = fn()
        encode(x, f"loop_{k}.ogg")
        manifest["loops"][k] = round(len(x) / SR, 3)
        loop_clips.append((k, x))
        print("loop", k, round(len(x) / SR, 2), "s")
    manifest["loop_regions"], lplen = pack(loop_clips, "loops_pack.ogg")
    print("loops_pack", len(loop_clips), "clips", lplen, "s")

    with open(os.path.join(OUT, "audio_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)


if __name__ == "__main__":
    main()
