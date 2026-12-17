"""Synthesize Phase A/D sfx_v3_pack.ogg for SURVIVE THE NIGHT SHIFT:
- clock_pickup, clock_putdown, clock_beep
- sprint_pant (soft rhythmic exertion breath)
- br_sit_breath (wheezing clicking dormant BackroomEntity breath)
- br_roar (terrifying metallic-organic Back Storage monster shriek/roar)
- br_step (heavy dragging concrete/rack thud + claw scrape)
- br_chase_sting (panic metallic sting)
- shotgun_fire (punchy boom + pump rack clack)
- revolver_fire (sharp high-caliber magnum crack + tail)
- admin_smite (thunderous electric zap + sub drop)
- admin_blast (telekinetic shockwave pulse)
"""
import os, json, math, subprocess
import numpy as np

SR = 22050
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Build")
os.makedirs(OUT_DIR, exist_ok=True)
WAV_PATH = os.path.join(OUT_DIR, "sfx_v3_pack.wav")
OGG_PATH = os.path.join(OUT_DIR, "sfx_v3_pack.ogg")
MAN_PATH = os.path.join(OUT_DIR, "audio_v3_manifest.json")

rng = np.random.default_rng(3330)

def env(n, a=0.01, d=0.1):
    x = np.linspace(0, 1, n)
    e = np.ones(n)
    na = max(1, int(a * n))
    nd = max(1, int(d * n))
    e[:na] = np.linspace(0, 1, na)
    e[-nd:] = np.linspace(1, 0, nd)
    return e

def lowpass(sig, cutoff_hz):
    # Simple 1-pole IIR lowpass
    rc = 1.0 / (2 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    y = np.zeros_like(sig)
    acc = 0.0
    for i in range(len(sig)):
        acc += alpha * (sig[i] - acc)
        y[i] = acc
    return y

def s_clock_pickup():
    dur = 0.34
    t = np.linspace(0, dur, int(SR * dur))
    thump = np.sin(2*math.pi*165*t) * np.exp(-t*38) * 0.55
    click1 = (rng.normal(0, 1, len(t)) * np.exp(-((t-0.015)/0.008)**2) * 0.5)
    beep = np.sin(2*math.pi*1960*t) * np.exp(-((t-0.11)/0.035)**2) * 0.25
    return thump + click1 + beep

def s_clock_putdown():
    dur = 0.32
    t = np.linspace(0, dur, int(SR * dur))
    clack = (np.sin(2*math.pi*135*t) + 0.5*np.sin(2*math.pi*310*t)) * np.exp(-t*34) * 0.65
    scrape = lowpass(rng.normal(0, 1, len(t)), 1400) * np.exp(-t*22) * 0.35
    return clack + scrape

def s_clock_beep():
    dur = 0.22
    t = np.linspace(0, dur, int(SR * dur))
    return (np.sin(2*math.pi*2150*t) + 0.25*np.sin(2*math.pi*4300*t)) * np.exp(-t*18) * 0.35 * env(len(t), 0.03, 0.2)

def s_sprint_pant():
    dur = 0.58
    t = np.linspace(0, dur, int(SR * dur))
    noise = lowpass(rng.normal(0, 1, len(t)), 850)
    chest = np.sin(2*math.pi*110*t) * 0.14
    shape = np.exp(-((t-0.14)/0.09)**2) + 0.7*np.exp(-((t-0.38)/0.10)**2)
    return (noise * 0.45 + chest) * shape * env(len(t), 0.05, 0.15)

def s_br_sit_breath():
    dur = 1.80
    t = np.linspace(0, dur, int(SR * dur))
    inhale = lowpass(rng.normal(0, 1, len(t)), 580) * (0.5 + 0.5*np.sin(2*math.pi*0.55*t))
    rattle = np.sin(2*math.pi*62*t + 4.0*np.sin(2*math.pi*24*t)) * 0.32
    clicks = np.where((np.sin(2*math.pi*11*t) > 0.92), 0.28, 0.0) * lowpass(rng.normal(0, 1, len(t)), 2400)
    return (inhale * 0.52 + rattle * 0.38 + clicks) * env(len(t), 0.12, 0.22)

def s_br_roar():
    dur = 1.95
    t = np.linspace(0, dur, int(SR * dur))
    f0 = 135 + 195 * np.exp(-t*2.4) + 38 * np.sin(2*math.pi*9*t)
    phase = np.cumsum(2*math.pi*f0 / SR)
    growl = np.tanh(2.8 * (np.sin(phase) + 0.6*np.sin(phase*2.03) + 0.4*np.sin(phase*3.17)))
    shriek = np.sin(2*math.pi*(620 + 180*np.sin(2*math.pi*16*t))*t) * np.exp(-((t-0.35)/0.38)**2)
    grit = lowpass(rng.normal(0, 1, len(t)), 2200) * 0.42
    return (growl * 0.48 + shriek * 0.36 + grit) * env(len(t), 0.02, 0.28)

def s_br_step():
    dur = 0.44
    t = np.linspace(0, dur, int(SR * dur))
    thud = np.sin(2*math.pi*(78*np.exp(-t*18) + 32)*t) * np.exp(-t*14) * 0.78
    claw = lowpass(rng.normal(0, 1, len(t)), 2800) * np.exp(-((t-0.06)/0.07)**2) * 0.42
    return thud + claw

def s_br_chase_sting():
    dur = 1.45
    t = np.linspace(0, dur, int(SR * dur))
    brass = np.tanh(2.5*(np.sin(2*math.pi*98*t) + np.sin(2*math.pi*104*t) + 0.6*np.sin(2*math.pi*293*t)))
    screech = np.sin(2*math.pi*(980 - 240*t)*t) * np.exp(-t*2.1) * 0.35
    impact = lowpass(rng.normal(0, 1, len(t)), 1600) * np.exp(-t*10) * 0.5
    return (brass * np.exp(-t*1.6) * 0.55 + screech + impact) * env(len(t), 0.01, 0.2)

def s_shotgun_fire():
    dur = 1.15
    t = np.linspace(0, dur, int(SR * dur))
    boom = np.sin(2*math.pi*(120*np.exp(-t*22) + 38)*t) * np.exp(-t*11) * 0.85
    blast = np.tanh(3.2 * lowpass(rng.normal(0, 1, len(t)), 2600)) * np.exp(-t*14) * 0.75
    tail = lowpass(rng.normal(0, 1, len(t)), 900) * np.exp(-t*3.8) * 0.35
    # pump clack at 0.52s and 0.68s
    rack1 = np.sin(2*math.pi*920*t) * np.exp(-((t-0.52)/0.022)**2) * 0.40
    rack2 = np.sin(2*math.pi*1240*t) * np.exp(-((t-0.68)/0.020)**2) * 0.42
    return np.clip((boom + blast + tail + rack1 + rack2) * env(len(t), 0.005, 0.12), -0.95, 0.95)

def s_revolver_fire():
    dur = 0.85
    t = np.linspace(0, dur, int(SR * dur))
    crack = np.tanh(3.5 * rng.normal(0, 1, len(t))) * np.exp(-t*36) * 0.78
    punch = np.sin(2*math.pi*(190*np.exp(-t*28) + 52)*t) * np.exp(-t*16) * 0.72
    echo = lowpass(rng.normal(0, 1, len(t)), 1350) * np.exp(-t*5.5) * 0.40
    return np.clip((crack + punch + echo) * env(len(t), 0.003, 0.15), -0.95, 0.95)

def s_admin_smite():
    dur = 1.10
    t = np.linspace(0, dur, int(SR * dur))
    zap = np.sin(2*math.pi*(1800*np.exp(-t*5.5) + 95)*t) * np.exp(-t*4.5) * 0.55
    thunder = lowpass(rng.normal(0, 1, len(t)), 1800) * np.exp(-t*3.2) * 0.72
    sub = np.sin(2*math.pi*54*t) * np.exp(-t*2.8) * 0.65
    return np.clip((zap + thunder + sub) * env(len(t), 0.005, 0.18), -0.95, 0.95)

def s_admin_blast():
    dur = 0.95
    t = np.linspace(0, dur, int(SR * dur))
    sweep = np.sin(2*math.pi*(480*np.exp(-t*6.5) + 42)*t) * np.exp(-t*3.5) * 0.82
    whoosh = lowpass(rng.normal(0, 1, len(t)), 1200) * np.exp(-((t-0.12)/0.22)**2) * 0.55
    return np.clip((sweep + whoosh) * env(len(t), 0.008, 0.18), -0.95, 0.95)

parts = [
    ("clock_pickup", s_clock_pickup()),
    ("clock_putdown", s_clock_putdown()),
    ("clock_beep", s_clock_beep()),
    ("sprint_pant", s_sprint_pant()),
    ("br_sit_breath", s_br_sit_breath()),
    ("br_roar", s_br_roar()),
    ("br_step", s_br_step()),
    ("br_chase_sting", s_br_chase_sting()),
    ("shotgun_fire", s_shotgun_fire()),
    ("revolver_fire", s_revolver_fire()),
    ("admin_smite", s_admin_smite()),
    ("admin_blast", s_admin_blast()),
]

gap = np.zeros(int(SR * 0.35))
tracks = []
slices = {}
cur = 0.0
for name, sig in parts:
    sig = np.asarray(sig, dtype=np.float64)
    mx = np.max(np.abs(sig))
    if mx > 0.01:
        sig = sig / mx * 0.88
    tracks.append(sig)
    tracks.append(gap)
    dur = len(sig) / SR
    slices[name] = [round(cur, 4), round(cur + dur, 4)]
    cur += dur + len(gap) / SR

full = np.concatenate(tracks)
pcm = (np.clip(full, -1.0, 1.0) * 32767.0).astype("<i2")

import wave
with wave.open(WAV_PATH, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

subprocess.run(["ffmpeg", "-y", "-i", WAV_PATH, "-c:a", "libvorbis", "-q:a", "5", OGG_PATH], check=True)
with open(MAN_PATH, "w") as fp:
    json.dump({"sample_rate": SR, "slices": slices}, fp, indent=2)
print("Built", OGG_PATH, "and", MAN_PATH)
print(json.dumps(slices, indent=2))
