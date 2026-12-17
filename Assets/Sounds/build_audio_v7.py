"""V7 audio pack: one clip per key (blast door, lockers/barrels, 333 door break, doorway squeeze, vent crawl).
Raw ElevenLabs takes live in Assets/Sounds/V7/raw/*.mp3. Output: Build/sfx_v7_pack.ogg + Build/audio_v7_manifest.json.
Usage: python build_audio_v7.py
"""
import json, os, subprocess
import numpy as np
from build_audio_v6 import decode, trim_vocal, fade, norm, envelope, SR

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "V7", "raw")
OUT = os.path.join(HERE, "Build")

CLIPS = {  # key -> max length (s)
    "blast_close": 2.6, "blast_crush": 2.2, "locker_open": 1.6, "locker_close": 1.6,
    "barrel_open": 1.6, "barrel_close": 1.6, "door_break": 3.5, "door_bang_333": 2.5,
    "squeeze_doorway": 2.6, "vent_crawl": 1.6,
}


def synth_vent_crawl(seed=7):
    # shortcut: procedural stand-in until an ElevenLabs take is generated (node eNCmbqT0rAL8G7XJZ4fG)
    rng = np.random.default_rng(seed)
    n = int(SR * 1.5)
    out = np.zeros(n, dtype=np.float32)
    t = np.arange(int(SR * 0.35)) / SR
    for k, at in enumerate((0.05, 0.42, 0.78, 1.12)):
        f = 118 + 23 * k + rng.uniform(-8, 8)  # sheet-metal panel ring
        thump = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.73 * t)) * np.exp(-t * 14)
        knock = rng.standard_normal(len(t)) * np.exp(-t * 60) * 0.6
        i = int(SR * at)
        out[i:i + len(t)] += ((thump + knock) * (0.9 - 0.12 * k)).astype(np.float32)
    scrape = rng.standard_normal(n).astype(np.float32)
    scrape = np.convolve(scrape, np.ones(40) / 40, mode="same")  # crude lowpass: fabric on metal
    out += scrape * 0.5 * (0.5 + 0.5 * np.sin(np.linspace(0, 9, n)) ** 2)
    return fade(norm(out, 0.8), 0.005, 0.2)


def main():
    pieces, manifest, t = [], {}, 0.0
    gap = np.zeros(int(SR * 0.25), dtype=np.float32)
    for name, ml in CLIPS.items():
        p = os.path.join(RAW, name + ".mp3")
        if os.path.exists(p):
            s = trim_vocal(decode(p), ml)
        elif name == "vent_crawl":
            s = synth_vent_crawl()
        else:
            print("missing", name)
            continue
        print(name, round(len(s) / SR, 3))
        manifest[name] = [round(t, 4), round(t + len(s) / SR, 4)]
        pieces += [s.astype(np.float32), gap]
        t += (len(s) + len(gap)) / SR
    assert len(manifest) == len(CLIPS), "a clip is missing"
    data = np.concatenate(pieces).astype(np.float32)
    os.makedirs(OUT, exist_ok=True)
    ogg = os.path.join(OUT, "sfx_v7_pack.ogg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "6", ogg], input=data.tobytes(), check=True)
    with open(os.path.join(OUT, "audio_v7_manifest.json"), "w") as f:
        json.dump({"sample_rate": SR, "length": round(t, 3), "slices": manifest}, f, indent=1)
    print("wrote", ogg, round(t, 2), "s,", len(manifest), "slices")


if __name__ == "__main__":
    main()
