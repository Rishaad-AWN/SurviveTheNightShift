"""
Synthesize Batch 5 SFX Pack (sfx_v2_pack.ogg) for Staff Room Blast Door,
Spare Fuse pickup/insert, and Forest Pursuit roar.
Uses numpy + scipy + soundfile / ffmpeg (or standard wave -> ogg via imageio-ffmpeg / ffmpeg).
"""
import json, math, os, subprocess, wave
import numpy as np

SR = 22050
OUT_DIR = os.path.join(os.path.dirname(__file__), "Build")
os.makedirs(OUT_DIR, exist_ok=True)
SLICES_WAV = []

def norm(sig, peak=0.92):
    m = np.max(np.abs(sig))
    return (sig / m * peak) if m > 1e-6 else sig

def add_slice(name, sig):
    SLICES_WAV.append((name, norm(sig)))

def t_arr(dur):
    return np.linspace(0.0, dur, int(SR * dur), endpoint=False)

rng = np.random.default_rng(42)

def white(n):
    return rng.standard_normal(n)

def bp_noise(n, f_lo, f_hi):
    # FFT bandpass for crisp metallic/steam shaping
    x = white(n)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(x)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    spec *= mask
    return np.fft.irfft(spec, n)

# 1. blast_close: Hydraulic whirr down + heavy steel impact slam + pneumatic gasket hiss (1.65s)
t = t_arr(1.65)
whine = np.sin(2 * math.pi * (160 - 70 * (t / 1.1)) * t) * np.exp(-np.maximum(0, t - 0.85) * 8) * (t < 1.05) * 0.35
rail_grind = bp_noise(len(t), 300, 1400) * (t < 0.92) * (0.25 + 0.15 * np.sin(2 * math.pi * 18 * t))
slam_t = np.maximum(0, t - 0.90)
slam_env = (t >= 0.90) * np.exp(-slam_t * 11.0)
slam_sub = np.sin(2 * math.pi * (88 * np.exp(-slam_t * 6) + 34) * slam_t) * slam_env * 1.35
slam_clang = (
    np.sin(2 * math.pi * 182 * slam_t) * 0.45
    + np.sin(2 * math.pi * 279 * slam_t) * 0.35
    + np.sin(2 * math.pi * 412 * slam_t) * 0.25
) * (t >= 0.90) * np.exp(-slam_t * 6.5)
hiss = bp_noise(len(t), 1800, 6200) * (t >= 1.02) * np.exp(-np.maximum(0, t - 1.02) * 5.0) * 0.45
add_slice("blast_close", whine + rail_grind + slam_sub + slam_clang + hiss)

# 2. blast_open: Pneumatic release puff + upward motor whirr + upper stop latch (1.45s)
t = t_arr(1.45)
puff = bp_noise(len(t), 1500, 6500) * np.exp(-t * 9.0) * 0.55
unlatch = np.sin(2 * math.pi * 140 * t) * np.exp(-t * 28.0) * 0.7
motor = np.sin(2 * math.pi * (115 + 125 * np.minimum(1.0, t / 1.1)) * t) * np.exp(-np.maximum(0, t - 1.05) * 10) * 0.38
track = bp_noise(len(t), 350, 1800) * (t > 0.08) * (t < 1.18) * 0.22
top_clunk = np.sin(2 * math.pi * 110 * np.maximum(0, t - 1.15)) * (t >= 1.15) * np.exp(-np.maximum(0, t - 1.15) * 14.0) * 0.75
add_slice("blast_open", puff + unlatch + motor + track + top_clunk)

# 3. blast_overheat: Klaxon alarm + pressurized steam blowout + emergency unlock slam (1.60s)
t = t_arr(1.60)
klaxon_mod = ((np.floor(t * 5.5) % 2) == 0).astype(float)
klaxon = (
    np.sin(2 * math.pi * 660 * t) * 0.5
    + np.sin(2 * math.pi * 880 * t) * 0.35
    + 0.25 * np.sign(np.sin(2 * math.pi * 330 * t))
) * klaxon_mod * np.exp(-t * 1.1) * 0.7
steam = bp_noise(len(t), 1600, 7500) * np.exp(-np.abs(t - 0.55) * 3.5) * 0.65
blow_thud = np.sin(2 * math.pi * 72 * t) * np.exp(-t * 8.0) * 0.8
add_slice("blast_overheat", klaxon + steam + blow_thud)

# 4. blast_bang: Monster slamming against locked steel blast door (1.10s)
t = t_arr(1.10)
boom = np.sin(2 * math.pi * (75 * np.exp(-t * 7.0) + 32) * t) * np.exp(-t * 7.5) * 1.4
steel_ring = (
    np.sin(2 * math.pi * 146 * t) * 0.6
    + np.sin(2 * math.pi * 238 * t) * 0.45
    + np.sin(2 * math.pi * 365 * t) * 0.30
    + bp_noise(len(t), 400, 2600) * 0.45 * np.exp(-t * 14.0)
) * np.exp(-t * 4.8)
add_slice("blast_bang", boom + steel_ring)

# 5. fuse_pickup: Crisp ceramic & copper clasp pickup (0.42s)
t = t_arr(0.42)
click1 = np.sin(2 * math.pi * 920 * t) * np.exp(-t * 35.0) * 0.6
click2 = np.sin(2 * math.pi * 1380 * np.maximum(0, t - 0.09)) * (t >= 0.09) * np.exp(-np.maximum(0, t - 0.09) * 30.0) * 0.55
rattle = bp_noise(len(t), 1200, 4200) * np.exp(-t * 22.0) * 0.35
add_slice("fuse_pickup", click1 + click2 + rattle)

# 6. fuse_insert: Heavy copper blade snap-in + brief 60Hz spark buzz (0.90s)
t = t_arr(0.90)
snap = np.sin(2 * math.pi * 180 * t) * np.exp(-t * 18.0) * 0.8 + bp_noise(len(t), 800, 4500) * np.exp(-t * 26.0) * 0.6
spark_t = np.maximum(0, t - 0.18)
spark = (t >= 0.18) * np.exp(-spark_t * 7.5) * (
    bp_noise(len(t), 2200, 7800) * 0.75 + np.sin(2 * math.pi * 120 * spark_t) * 0.4
)
hum_t = np.maximum(0, t - 0.35)
hum = (t >= 0.35) * np.sin(2 * math.pi * 60 * hum_t) * np.minimum(1.0, hum_t * 4) * np.exp(-hum_t * 2.2) * 0.55
add_slice("fuse_insert", snap + spark + hum)

# 7. forest_roar: Terrifying deep sub-roar + warped screech + branch snap (1.85s)
t = t_arr(1.85)
growl_f = 95 - 32 * (t / 1.85) + 18 * np.sin(2 * math.pi * 24 * t)
growl = np.tanh(3.2 * (np.sin(2 * math.pi * growl_f * t) + 0.55 * np.sin(2 * math.pi * growl_f * 1.52 * t)))
screech = np.sin(2 * math.pi * (460 + 210 * np.sin(2 * math.pi * 6.5 * t)) * t) * 0.42
brush = bp_noise(len(t), 350, 3200) * (0.45 + 0.35 * np.sin(2 * math.pi * 11 * t))
env = np.minimum(1.0, t / 0.08) * np.exp(-np.maximum(0, t - 0.45) * 1.4)
add_slice("forest_roar", (growl * 0.75 + screech + brush * 0.5) * env)

# Concatenate with 0.35s silence padding between slices
pad_samples = int(SR * 0.35)
pad = np.zeros(pad_samples, dtype=np.float32)
chunks = []
manifest = {}
cursor = 0.0
for name, sig in SLICES_WAV:
    s32 = sig.astype(np.float32)
    dur = len(s32) / SR
    manifest[name] = [round(cursor, 4), round(dur, 4)]
    chunks.append(s32)
    chunks.append(pad)
    cursor += dur + (pad_samples / SR)

full = np.concatenate(chunks)
pcm16 = np.clip(full * 32767.0, -32768, 32767).astype(np.int16)
wav_path = os.path.join(OUT_DIR, "sfx_v2_pack.wav")
ogg_path = os.path.join(OUT_DIR, "sfx_v2_pack.ogg")

with wave.open(wav_path, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm16.tobytes())

# Find ffmpeg (system or imageio_ffmpeg or blender)
ffmpeg_bin = "ffmpeg"
try:
    subprocess.run([ffmpeg_bin, "-version"], check=True, capture_output=True)
except Exception:
    try:
        import imageio_ffmpeg
        ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass

subprocess.run([ffmpeg_bin, "-y", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "5", ogg_path], check=True)
with open(os.path.join(OUT_DIR, "audio_v2_manifest.json"), "w") as f:
    json.dump({"sample_rate": SR, "slices": manifest}, f, indent=2)
print("Built:", ogg_path, "slices:", manifest)
