"""Synthesize V5 Realism Movement & Crouch Foley audio sprite pack (sfx_v5_pack.ogg + audio_v5_manifest.json).
Clips:
  - crouch_down   : muted cloth/denim rustle + soft knee-bend shift
  - crouch_up     : lighter upward cloth swish + stand weight lift
  - crouch_step_1 : dampened soft rubber sneaker sneak tap (left)
  - crouch_step_2 : dampened soft rubber sneaker sneak tap (right variation)
  - walk_step_1   : crisp linoleum-tile sneaker heel-toe step (left)
  - walk_step_2   : crisp linoleum-tile sneaker heel-toe step (right)
"""
import json
import os
import subprocess
import wave
import numpy as np

SR = 48000
GAP_SEC = 0.35
OUT_DIR = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Sounds"


def bp_noise(n, f_lo, f_hi, seed=1):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(x)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    # smooth cosine taper around edges so no FFT ringing
    w = mask.astype(np.float64)
    spec *= w
    y = np.fft.irfft(spec, n=n)
    pk = np.max(np.abs(y)) + 1e-9
    return y / pk


def soft_clip(x, drive=1.4):
    return np.tanh(x * drive) / math_tanh_norm(drive)


def math_tanh_norm(d):
    return float(np.tanh(d))


def env_ad(n, atk_s, rel_s):
    t = np.linspace(0.0, n / float(SR), n, endpoint=False)
    dur = n / float(SR)
    atk = np.clip(t / max(1e-4, atk_s), 0.0, 1.0)
    rel = np.clip((dur - t) / max(1e-4, rel_s), 0.0, 1.0)
    return atk * rel


def synth_crouch_down(dur=0.28):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Fabric rustle sweep (downward grain)
    cloth_mid = bp_noise(n, 480, 2400, seed=501) * np.exp(-((t - 0.09) / 0.075) ** 2) * 0.55
    cloth_air = bp_noise(n, 2600, 6800, seed=502) * np.exp(-((t - 0.11) / 0.060) ** 2) * 0.28
    # Soft knee-joint / sole floor settle
    thud = np.sin(2.0 * np.pi * (82.0 - 28.0 * (t / dur)) * t) * np.exp(-t * 16.0) * 0.42
    low_rub = bp_noise(n, 70, 280, seed=503) * np.exp(-((t - 0.06) / 0.055) ** 2) * 0.40
    mix = (cloth_mid + cloth_air + thud + low_rub) * env_ad(n, 0.015, 0.06)
    return soft_clip(mix, drive=1.35) * 0.80


def synth_crouch_up(dur=0.26):
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    cloth_mid = bp_noise(n, 580, 2900, seed=511) * np.exp(-((t - 0.08) / 0.070) ** 2) * 0.50
    cloth_air = bp_noise(n, 3000, 7400, seed=512) * np.exp(-((t - 0.12) / 0.055) ** 2) * 0.30
    lift = np.sin(2.0 * np.pi * (62.0 + 36.0 * (t / dur)) * t) * np.exp(-t * 19.0) * 0.28
    mix = (cloth_mid + cloth_air + lift) * env_ad(n, 0.012, 0.055)
    return soft_clip(mix, drive=1.3) * 0.75


def synth_crouch_step(seed_base=520):
    dur = 0.18
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    thump = np.sin(2.0 * np.pi * (95.0 * np.exp(-t * 22.0) + 42.0) * t) * np.exp(-t * 30.0) * 0.48
    pad = bp_noise(n, 160, 750, seed=seed_base) * np.exp(-t * 26.0) * 0.45
    scuff = bp_noise(n, 1200, 3400, seed=seed_base + 1) * np.exp(-np.maximum(0.0, t - 0.018) * 38.0) * (t >= 0.018) * 0.22
    mix = (thump + pad + scuff) * env_ad(n, 0.004, 0.035)
    return soft_clip(mix, drive=1.35) * 0.72


def synth_walk_step(seed_base=540, pitch_mul=1.0):
    dur = 0.19
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Heel strike on smooth store tile + toe tap
    heel = np.sin(2.0 * np.pi * ((138.0 * pitch_mul) * np.exp(-t * 28.0) + 52.0) * t) * np.exp(-t * 26.0) * 0.60
    sole = bp_noise(n, 280 * pitch_mul, 1900 * pitch_mul, seed=seed_base) * np.exp(-t * 30.0) * 0.56
    toe_dt = np.maximum(0.0, t - 0.042)
    toe = bp_noise(n, 620, 3800, seed=seed_base + 1) * np.exp(-toe_dt * 42.0) * (t >= 0.042) * 0.36
    mix = (heel + sole + toe) * env_ad(n, 0.003, 0.035)
    return soft_clip(mix, drive=1.45) * 0.80


CLIPS = [
    ("crouch_down", synth_crouch_down),
    ("crouch_up", synth_crouch_up),
    ("crouch_step_1", lambda: synth_crouch_step(521)),
    ("crouch_step_2", lambda: synth_crouch_step(529)),
    ("walk_step_1", lambda: synth_walk_step(541, 0.97)),
    ("walk_step_2", lambda: synth_walk_step(549, 1.04)),
]


def main():
    chunks = []
    manifest = {"sample_rate": SR, "slices": {}}
    cursor = 0
    gap = np.zeros(int(GAP_SEC * SR), dtype=np.float64)

    for idx, (name, fn) in enumerate(CLIPS):
        audio = fn()
        pk = np.max(np.abs(audio)) + 1e-9
        if pk > 0.90:
            audio = audio * (0.90 / pk)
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

    wav_path = os.path.join(OUT_DIR, "sfx_v5_pack.wav")
    ogg_path = os.path.join(OUT_DIR, "sfx_v5_pack.ogg")
    man_path = os.path.join(OUT_DIR, "audio_v5_manifest.json")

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

    print(f"Built V5 audio pack: {ogg_path} ({os.path.getsize(ogg_path)} bytes), total={cursor/SR:.2f}s")
    for k, v in manifest["slices"].items():
        print(f"  {k}: {v[0]}s -> {v[1]}s")


if __name__ == "__main__":
    main()
