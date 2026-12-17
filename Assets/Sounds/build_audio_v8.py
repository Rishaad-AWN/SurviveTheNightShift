"""V8 audio pack: ElevenLabs SFX (scares, monster/NPC steps, locker/barrel pry, breath, vent crawl).
Raw takes live in Assets/Sounds/V8/raw/*.mp3. Output: Build/sfx_v8_pack.ogg + Build/audio_v8_manifest.json.
Usage: python build_audio_v8.py [--probe]
"""
import json, os, subprocess, sys
import numpy as np
from build_audio_v6 import decode, slice_steps, trim_vocal, fade, norm, SR

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "V8", "raw")
OUT = os.path.join(HERE, "Build")

# name -> (max_slices, monster_spacing)
STEPS = {
    "m333_step": (6, True),
    "brv6_step": (6, True),
    "npc_run_shoe": (6, False),
}

# name -> max length (s)
SINGLES = {
    "scare_a4": 2.6,
    "scare_m333": 2.6,
    "scare_br": 2.7,
    "scare_npc_male": 2.5,
    "scare_npc_female": 2.5,
    "monster_breath": 4.8,
    "locker_pry": 2.9,
    "barrel_pry": 2.9,
    "npc_pry_voice": 2.7,
    "vent_crawl": 1.8,
}


def main():
    probe = "--probe" in sys.argv
    pieces, manifest, t = [], {}, 0.0
    gap = np.zeros(int(SR * 0.25), dtype=np.float32)

    for name, (max_n, monster) in STEPS.items():
        p = os.path.join(RAW, name + ".mp3")
        if not os.path.exists(p):
            print("MISSING", name)
            continue
        segs = slice_steps(
            decode(p),
            max_n,
            0.85 if monster else 0.38,
            0.30 if monster else 0.14,
            0.09 if monster else 0.14,
        )
        print(name, "steps", len(segs), [round(len(s) / SR, 3) for s in segs])
        for i, s in enumerate(segs, 1):
            manifest[f"{name}_{i}"] = [round(t, 4), round(t + len(s) / SR, 4)]
            pieces += [s.astype(np.float32), gap]
            t += (len(s) + len(gap)) / SR

    for name, ml in SINGLES.items():
        p = os.path.join(RAW, name + ".mp3")
        if not os.path.exists(p):
            print("MISSING", name)
            continue
        s = trim_vocal(decode(p), ml)
        print(name, round(len(s) / SR, 3))
        manifest[name] = [round(t, 4), round(t + len(s) / SR, 4)]
        pieces += [s.astype(np.float32), gap]
        t += (len(s) + len(gap)) / SR

    if probe:
        return
    data = np.concatenate(pieces).astype(np.float32)
    os.makedirs(OUT, exist_ok=True)
    ogg = os.path.join(OUT, "sfx_v8_pack.ogg")
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
            "-c:a", "libvorbis", "-q:a", "6", ogg,
        ],
        input=data.tobytes(),
        check=True,
    )
    with open(os.path.join(OUT, "audio_v8_manifest.json"), "w") as f:
        json.dump({"sample_rate": SR, "length": round(t, 3), "slices": manifest}, f, indent=1)
    print("wrote", ogg, round(t, 2), "s,", len(manifest), "slices")


if __name__ == "__main__":
    main()
