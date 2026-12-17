"""V6 audio pack: ElevenLabs SFX (flow 'NightShift SFX v6') sliced into single footsteps + monster vocals.
Raw generations live in Assets/Sounds/V6/raw/*.mp3. Output: Build/sfx_v6_pack.ogg + Build/audio_v6_manifest.json.
Footstep clips are split on onsets so the game can play one step per foot plant with random variation.
Usage: python build_audio_v6.py [--probe]
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "V6", "raw")
OUT = os.path.join(HERE, "Build")
SR = 44100

# name -> (kind, max slices, max slice length s)
STEPS = {
    "player_walk_tile": 6, "player_run_tile": 6, "player_walk_concrete": 6, "player_crouch_tile": 6,
    "npc_walk_shoe": 6, "a4_step": 6, "m333_step": 1, "brv6_step": 1,
}
VOCALS = {  # name -> max length (s)
    "a4_chitter": 5.0, "monster_scream": 3.2, "monster_growl": 3.5, "monster_breath": 5.0,
}


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def envelope(x, win=0.010):
    n = max(1, int(SR * win))
    k = np.ones(n) / n
    return np.sqrt(np.convolve(x * x, k, mode="same"))


def onsets(x, min_gap=0.17, frac=0.16):
    env = envelope(x)
    thr = max(env.max() * frac, np.median(env) * 4)
    rising = np.where((env[1:] >= thr) & (env[:-1] < thr))[0]
    out, last = [], -1e9
    for i in rising:
        if (i - last) / SR >= min_gap:
            out.append(int(i))
            last = i
    return out, env


def fade(seg, fin=0.003, fout=0.04):
    a, b = int(SR * fin), int(SR * fout)
    if len(seg) > a + b:
        seg[:a] *= np.linspace(0, 1, a)
        seg[-b:] *= np.linspace(1, 0, b)
    return seg


def norm(seg, peak=0.89):
    m = np.abs(seg).max()
    return seg * (peak / m) if m > 1e-6 else seg


def slice_steps(x, max_n, max_len, min_gap=0.17, frac=0.16):
    ons, env = onsets(x, min_gap, frac)
    segs = []
    for j, o in enumerate(ons):
        start = max(0, o - int(SR * 0.012))
        end = ons[j + 1] - int(SR * 0.02) if j + 1 < len(ons) else len(x)
        end = min(end, start + int(SR * max_len))
        seg = x[start:end].copy()
        # trim tail once it falls below 4% of the step's peak
        e = envelope(seg)
        tail = np.where(e > e.max() * 0.04)[0]
        if len(tail):
            seg = seg[: min(len(seg), tail[-1] + int(SR * 0.03))]
        if len(seg) > SR * 0.06:
            segs.append(seg)
    # drop slices that are just room noise (raw peak < 25% of the file's loudest step) before normalising
    attack = lambda s: np.abs(s[: int(SR * 0.08)]).max()  # judge the hit itself, not a later step bleeding in
    file_peak = max((attack(s) for s in segs), default=0)
    segs = [s for s in segs if attack(s) >= 0.35 * file_peak]
    # keep the most consistent steps: drop the loudest outlier & very quiet ones
    peaks = np.array([np.abs(s).max() for s in segs]) if segs else np.array([])
    if len(segs) > max_n:
        med = np.median(peaks)
        order = np.argsort(np.abs(peaks - med))
        segs = [segs[i] for i in sorted(order[:max_n])]
    return [fade(norm(s)) for s in segs]


def trim_vocal(x, max_len):
    e = envelope(x, 0.02)
    idx = np.where(e > e.max() * 0.03)[0]
    if len(idx):
        x = x[max(0, idx[0] - int(SR * 0.02)): idx[-1] + int(SR * 0.05)]
    x = x[: int(SR * max_len)].copy()
    return fade(norm(x), 0.005, 0.25)


def main():
    probe = "--probe" in sys.argv
    pieces, manifest, t = [], {}, 0.0
    gap = np.zeros(int(SR * 0.25), dtype=np.float32)
    for name, max_n in STEPS.items():
        p = os.path.join(RAW, name + ".mp3")
        if not os.path.exists(p):
            print("missing", name)
            continue
        monster = name in ("a4_step", "m333_step", "brv6_step")
        segs = slice_steps(decode(p), max_n, 0.9 if monster else 0.42,
                           0.32 if monster else 0.17, 0.09 if monster else 0.14)
        print(name, "steps", len(segs), [round(len(s) / SR, 3) for s in segs])
        for i, s in enumerate(segs, 1):
            manifest[f"{name}_{i}"] = [round(t, 4), round(t + len(s) / SR, 4)]
            pieces += [s, gap]
            t += (len(s) + len(gap)) / SR
    for name, ml in VOCALS.items():
        p = os.path.join(RAW, name + ".mp3")
        if not os.path.exists(p):
            print("missing", name)
            continue
        s = trim_vocal(decode(p), ml)
        print(name, round(len(s) / SR, 3))
        manifest[name] = [round(t, 4), round(t + len(s) / SR, 4)]
        pieces += [s, gap]
        t += (len(s) + len(gap)) / SR
    if probe:
        return
    data = np.concatenate(pieces).astype(np.float32)
    os.makedirs(OUT, exist_ok=True)
    ogg = os.path.join(OUT, "sfx_v6_pack.ogg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "6", ogg], input=data.tobytes(), check=True)
    with open(os.path.join(OUT, "audio_v6_manifest.json"), "w") as f:
        json.dump({"sample_rate": SR, "length": round(t, 3), "slices": manifest}, f, indent=1)
    print("wrote", ogg, round(t, 2), "s,", len(manifest), "slices")


if __name__ == "__main__":
    main()
