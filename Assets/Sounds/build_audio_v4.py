"""Build multi-layered V4 horror audio sprite sheet (SFX_V4_Pack.ogg + audio_v4_manifest.json)."""
import json
import math
import os
import subprocess
import wave
import numpy as np

SR = 22050
GAP_SEC = 0.35
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Build")
os.makedirs(OUT_DIR, exist_ok=True)


def env_ad(n, attack_s, release_s):
    a = max(1, int(attack_s * SR))
    r = max(1, int(release_s * SR))
    e = np.ones(n, dtype=np.float64)
    if a < n:
        e[:a] = np.linspace(0.0, 1.0, a) ** 0.7
    if r < n:
        e[-r:] = np.linspace(1.0, 0.0, r) ** 1.8
    return e


def bp_noise(n, f_lo, f_hi, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    X *= mask.astype(np.float64)
    y = np.fft.irfft(X, n=n)
    mx = np.max(np.abs(y)) + 1e-9
    return y / mx


def simple_reverb(sig, delays_ms=(23, 37, 53, 79), decay=0.45):
    out = sig.copy()
    for i, d_ms in enumerate(delays_ms):
        d = int(d_ms * 0.001 * SR)
        if 0 < d < len(sig):
            g = decay * (0.78 ** i)
            out[d:] += sig[:-d] * g
    return out


def soft_clip(sig, drive=2.4):
    return np.tanh(sig * drive) / np.tanh(drive)


def synth_jumpscare_main(dur=2.35):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # 1. Sub-bass impact drop (58 -> 26 Hz)
    f_sub = 26.0 + 38.0 * np.exp(-t * 5.2)
    sub = np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 1.45) * 0.85
    # 2. Sharp bone snap / metallic slam transient
    snap = bp_noise(n, 600, 6200, seed=11) * np.exp(-t * 36.0) * 0.95
    # 3. Dissonant brass + FM shriek choir
    fm_mod = np.sin(2.0 * np.pi * 67.0 * t) * (180.0 * np.exp(-t * 1.1))
    f_shriek = 420.0 + 340.0 * np.exp(-t * 2.2) + fm_mod + 35.0 * np.sin(2.0 * np.pi * 17.0 * t)
    shriek = (
        0.50 * np.sin(2.0 * np.pi * np.cumsum(f_shriek) / SR)
        + 0.35 * np.sin(2.0 * np.pi * np.cumsum(f_shriek * 1.414) / SR)
        + 0.25 * np.sin(2.0 * np.pi * np.cumsum(f_shriek * 0.502) / SR)
    )
    # 4. Saturated rasp noise
    rasp = bp_noise(n, 900, 4800, seed=12) * (0.45 + 0.55 * np.exp(-t * 3.0))
    mix = sub + snap + (shriek + rasp * 0.65) * env_ad(n, 0.008, 0.55) * 0.72
    return soft_clip(simple_reverb(mix, decay=0.42), drive=2.6) * 0.92


def synth_jumpscare_heavy(dur=2.55):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    f_sub = 24.0 + 44.0 * np.exp(-t * 4.0)
    sub = np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 1.25) * 0.95
    # Guttural growl + Bacteria analog static burst
    growl_f = 92.0 + 18.0 * np.sin(2.0 * np.pi * 13.0 * t)
    growl = soft_clip(np.sin(2.0 * np.pi * growl_f * t) + 0.6 * np.sin(2.0 * np.pi * growl_f * 1.53 * t), drive=3.5)
    burst = bp_noise(n, 350, 3200, seed=22)
    chatter = burst * (0.45 + 0.55 * np.maximum(0.0, np.sin(2.0 * np.pi * 29.0 * t)))
    screech = np.sin(2.0 * np.pi * (680.0 - 220.0 * t + 95.0 * np.sin(2.0 * np.pi * 53.0 * t)) * t / 1.0)
    env = env_ad(n, 0.006, 0.62)
    mix = sub + (growl * 0.62 + chatter * 0.68 + screech * 0.35) * env
    return soft_clip(simple_reverb(mix, delays_ms=(19, 31, 49, 73), decay=0.48), drive=2.8) * 0.92


def synth_jumpscare_other(dur=2.25):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Uncanny human-wrongness shriek: shivering tritone + metallic scrape + sub slam
    sub = np.sin(2.0 * np.pi * np.cumsum(30.0 + 50.0 * np.exp(-t * 6.5)) / SR) * np.exp(-t * 1.7) * 0.80
    vib = 1.0 + 0.045 * np.sin(2.0 * np.pi * 22.0 * t)
    v1 = np.sin(2.0 * np.pi * np.cumsum(540.0 * vib + 190.0 * np.exp(-t * 2.5)) / SR)
    v2 = np.sin(2.0 * np.pi * np.cumsum(763.0 * vib) / SR)  # tritone dissonance
    gasp = bp_noise(n, 1400, 6800, seed=31) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 16.0 * t)) * np.exp(-t * 1.3)
    hit = bp_noise(n, 400, 5000, seed=32) * np.exp(-t * 42.0) * 0.9
    mix = sub + hit + (v1 * 0.45 + v2 * 0.42 + gasp * 0.55) * env_ad(n, 0.006, 0.50)
    return soft_clip(simple_reverb(mix, decay=0.46), drive=2.3) * 0.90


def synth_stare_dread(dur=2.40):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Unsettling binaural sub drone + eerie cold string harmonic + faint whisper texture
    sub = 0.48 * np.sin(2.0 * np.pi * 46.0 * t) + 0.44 * np.sin(2.0 * np.pi * 48.2 * t)
    bow = (0.30 * np.sin(2.0 * np.pi * 233.0 * t + 0.8 * np.sin(2.0 * np.pi * 1.8 * t))
           + 0.24 * np.sin(2.0 * np.pi * 311.0 * t))  # minor second/tritone tension
    air = bp_noise(n, 240, 1200, seed=41) * 0.22
    mix = (sub + bow + air) * env_ad(n, 0.35, 0.45)
    return soft_clip(simple_reverb(mix, decay=0.35), drive=1.4) * 0.72


def synth_heartbeat_deep(dur=0.72):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Realistic double cardiac lub-dub pulse (0.04s & 0.26s)
    out = np.zeros(n, dtype=np.float64)
    for onset, amp, f0, tau in ((0.02, 0.95, 58.0, 0.055), (0.24, 0.68, 48.0, 0.050)):
        dt = np.maximum(0.0, t - onset)
        mask = (t >= onset).astype(np.float64)
        freq = f0 * 0.55 + (f0 * 0.75) * np.exp(-dt * 28.0)
        pulse = np.sin(2.0 * np.pi * np.cumsum(freq * mask) / SR) * np.exp(-dt / tau) * mask
        thump = bp_noise(n, 40, 190, seed=51) * np.exp(-dt / 0.030) * mask * 0.55
        out += (pulse + thump) * amp
    return soft_clip(out, drive=1.6) * 0.88


def synth_flash_click(dur=0.16):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    c1 = bp_noise(n, 1500, 7500, seed=61) * np.exp(-t / 0.008) * 0.9
    c2 = bp_noise(n, 2400, 8800, seed=62) * np.exp(-np.maximum(0.0, t - 0.026) / 0.006) * (t >= 0.026) * 0.75
    ping = np.sin(2.0 * np.pi * 2150.0 * t) * np.exp(-t / 0.018) * 0.32
    return soft_clip(c1 + c2 + ping, drive=1.5) * 0.80


def synth_prowler_snarl(dur=1.55):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Wet animalistic throat rattle + hiss
    f_rattle = 68.0 + 18.0 * np.sin(2.0 * np.pi * 19.0 * t) - 16.0 * (t / dur)
    throat = soft_clip(np.sin(2.0 * np.pi * np.cumsum(f_rattle) / SR) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 24.0 * t)), drive=3.2)
    hiss = bp_noise(n, 1100, 5200, seed=71) * (0.4 + 0.6 * np.sin(np.pi * t / dur))
    mix = (throat * 0.72 + hiss * 0.45) * env_ad(n, 0.09, 0.38)
    return soft_clip(simple_reverb(mix, decay=0.35), drive=2.0) * 0.84


def synth_step_stalker(dur=0.36):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sub = np.sin(2.0 * np.pi * (42.0 + 48.0 * np.exp(-t * 32.0)) * t) * np.exp(-t * 18.0) * 0.75
    gravel = bp_noise(n, 280, 3600, seed=81) * np.exp(-t * 14.0) * 0.65
    scrape = bp_noise(n, 1800, 6200, seed=82) * np.exp(-np.maximum(0.0, t - 0.03) * 28.0) * (t >= 0.03) * 0.35
    return soft_clip(sub + gravel + scrape, drive=1.8) * 0.85


CLIPS = [
    ("jumpscare_main", synth_jumpscare_main),
    ("jumpscare_heavy", synth_jumpscare_heavy),
    ("jumpscare_other", synth_jumpscare_other),
    ("stare_dread", synth_stare_dread),
    ("heartbeat_deep", synth_heartbeat_deep),
    ("flash_click", synth_flash_click),
    ("prowler_snarl", synth_prowler_snarl),
    ("step_stalker", synth_step_stalker),
]


def main():
    chunks = []
    manifest = {"sample_rate": SR, "slices": {}}
    cursor = 0
    gap = np.zeros(int(GAP_SEC * SR), dtype=np.float64)

    for idx, (name, fn) in enumerate(CLIPS):
        audio = fn()
        # Normalize peak cleanly below 0.92
        pk = np.max(np.abs(audio)) + 1e-9
        if pk > 0.92:
            audio = audio * (0.92 / pk)
        t0 = round(cursor / float(SR), 4)
        cursor += len(audio)
        t1 = round(cursor / float(SR), 4)
        manifest["slices"][name] = [t0, t1]
        chunks.append(audio)
        if idx < len(CLIPS) - 1:
            chunks.append(gap)
            cursor += len(gap)

    full = np.concatenate(chunks)
    pcm = np.clip(full * 32767.0, -32768, 32767).astype(np.int16)

    wav_path = os.path.join(OUT_DIR, "sfx_v4_pack.wav")
    ogg_path = os.path.join(OUT_DIR, "sfx_v4_pack.ogg")
    man_path = os.path.join(OUT_DIR, "audio_v4_manifest.json")

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        ["ffmpeg", "-y", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "5", ogg_path],
        check=True,
        capture_output=True,
    )
    os.remove(wav_path)

    with open(man_path, "w") as fp:
        json.dump(manifest, fp, indent=2)

    print(f"Built V4 horror audio pack: {ogg_path} ({os.path.getsize(ogg_path)} bytes), total={cursor/SR:.2f}s")
    for k, v in manifest["slices"].items():
        print(f"  {k}: {v[0]}s -> {v[1]}s")


if __name__ == "__main__":
    main()
