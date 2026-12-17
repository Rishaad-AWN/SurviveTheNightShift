"""Generates 2048x2048 horror_v4_atlas.png (4x4 grid of 512x512 high-detail organic textures) for v4 horror creatures & digital clock."""
import os
import random
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(OUT_DIR, "horror_v4_atlas.png")
TILE = 512
SIZE = TILE * 4  # 2048x2048


def fbm_noise(h, w, scales=(4, 8, 16, 32, 64), seed=42):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    weight = 0.0
    for idx, s in enumerate(scales):
        gh, gw = max(2, h // s), max(2, w // s)
        grid = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC)
        arr = np.asarray(im, dtype=np.float32) / 255.0
        amp = 0.5 ** idx
        acc += arr * amp
        weight += amp
    return np.clip(acc / weight, 0.0, 1.0)


def apply_tile_rgb(canvas, col, row, arr_rgb):
    x0, y0 = col * TILE, row * TILE
    canvas[y0:y0 + TILE, x0:x0 + TILE] = np.clip(arr_rgb, 0, 255).astype(np.uint8)


def add_strands(img_pil, count, col_a, col_b, width_range=(1, 4), seed=1, curve_amp=22):
    rng = random.Random(seed)
    draw = ImageDraw.Draw(img_pil, "RGBA")
    for _ in range(count):
        x = rng.randint(-30, TILE + 30)
        y = rng.randint(-30, TILE + 30)
        pts = [(x, y)]
        ang = rng.uniform(0, math.tau)
        steps = rng.randint(6, 14)
        seg = rng.uniform(18, 42)
        for _ in range(steps):
            ang += rng.uniform(-0.7, 0.7)
            x += math.cos(ang) * seg
            y += math.sin(ang) * seg
            pts.append((x, y))
        t = rng.random()
        c = tuple(int(col_a[k] * (1 - t) + col_b[k] * t) for k in range(3)) + (rng.randint(145, 235),)
        draw.line(pts, fill=c, width=rng.randint(*width_range), joint="curve")
    return img_pil


def build_atlas():
    canvas = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # ===== ROW 0: BACKROOM ENTITY (Kane Pixels Bacteria wires + grimed bone + dark tarred sinew + decayed rag) =====
    # (0, 0) Fibrous Black Tendril Colony + matte coaxial cable highlights
    n1 = fbm_noise(TILE, TILE, (64, 32, 16, 8, 4), seed=101)
    base = np.stack([12 + n1 * 18, 11 + n1 * 17, 12 + n1 * 18], axis=-1).astype(np.uint8)
    im = Image.fromarray(base)
    im = add_strands(im, 340, (5, 5, 6), (40, 38, 36), (1, 5), seed=11)
    im = add_strands(im, 95, (58, 54, 48), (82, 76, 68), (1, 2), seed=12)
    im = im.filter(ImageFilter.GaussianBlur(radius=0.45))
    apply_tile_rgb(canvas, 0, 0, np.asarray(im))

    # (1, 0) Soot-Stained Desiccated Necrotic Bone / Skull (muted grimed ash-ivory, NOT clean white)
    n2 = fbm_noise(TILE, TILE, (64, 32, 16, 8), seed=102)
    vein = np.abs(fbm_noise(TILE, TILE, (32, 16, 8), seed=103) - 0.5) * 2.0
    crack = np.clip((0.12 - vein) * 7.5, 0.0, 1.0)
    r = 76 + n2 * 44 - crack * 52
    g = 72 + n2 * 40 - crack * 49
    b = 64 + n2 * 34 - crack * 44
    im = Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 10, 148).astype(np.uint8))
    im = add_strands(im, 95, (20, 18, 16), (48, 40, 34), (1, 2), seed=15)
    apply_tile_rgb(canvas, 1, 0, np.asarray(im))

    # (2, 0) Tarred Fibrous Sinew & Mold (deep dark charcoal-umber, NOT bright terracotta!)
    n3 = fbm_noise(TILE, TILE, (64, 32, 16, 8), seed=104)
    streaks = fbm_noise(TILE, TILE, (128, 32, 8), seed=105)
    arr = np.stack([
        28 + n3 * 28 + streaks * 14,
        20 + n3 * 18 + streaks * 9,
        18 + n3 * 16 + streaks * 7,
    ], axis=-1)
    im = Image.fromarray(np.clip(arr, 8, 86).astype(np.uint8))
    im = add_strands(im, 180, (10, 8, 8), (52, 24, 20), (1, 3), seed=18)
    apply_tile_rgb(canvas, 2, 0, np.asarray(im))

    # (3, 0) Torn Mold-Caked Hazmat Cloth Remnant (muted muddy ochre-olive tatters)
    n4 = fbm_noise(TILE, TILE, (64, 32, 16, 8, 4), seed=106)
    weave_y = (np.sin(np.arange(TILE)[:, None] * 1.4) * 0.5 + 0.5) * 8
    weave_x = (np.cos(np.arange(TILE)[None, :] * 1.4) * 0.5 + 0.5) * 8
    soot = np.clip((n4 - 0.55) * 2.2, 0.0, 1.0)
    arr = np.stack([
        86 + weave_x - soot * 58,
        74 + weave_y - soot * 50,
        36 + weave_x * 0.5 - soot * 24,
    ], axis=-1)
    apply_tile_rgb(canvas, 3, 0, arr)

    # ===== ROW 1: MONSTER 3:33 (Rain-soaked trenchcoat, shadowed hood, gaunt corpse skin, storm leather) =====
    # (0, 1) Wet Oilskin Trenchcoat (heavy rain streaks + muted decayed ochre-olive fabric)
    nw = fbm_noise(TILE, TILE, (64, 32, 16, 8), seed=201)
    streak = fbm_noise(TILE, TILE, (256, 32, 8), seed=202)
    yy = np.linspace(0, 1, TILE)[:, None]
    mud_hem = np.clip((yy - 0.58) / 0.42, 0.0, 1.0) ** 1.3
    arr = np.stack([
        104 + nw * 26 - streak * 20 - mud_hem * 55,
        88 + nw * 22 - streak * 18 - mud_hem * 48,
        42 + nw * 14 - streak * 10 - mud_hem * 24,
    ], axis=-1)
    im = Image.fromarray(np.clip(arr, 14, 160).astype(np.uint8))
    draw = ImageDraw.Draw(im, "RGBA")
    for sy in (96, 256, 412):
        draw.line([(0, sy), (TILE, sy)], fill=(28, 22, 14, 120), width=3)
    apply_tile_rgb(canvas, 0, 1, np.asarray(im))

    # (1, 1) Soaked Hood Interior / Dark Wool Collar
    nh = fbm_noise(TILE, TILE, (64, 16, 8, 4), seed=203)
    arr = np.stack([22 + nh * 22, 20 + nh * 20, 18 + nh * 18], axis=-1)
    apply_tile_rgb(canvas, 1, 1, arr)

    # (2, 1) Monster 3:33 Gaunt Corpse Skin (waterlogged pale ashen gray + hollow bruise veins)
    ns = fbm_noise(TILE, TILE, (64, 32, 16, 8), seed=204)
    arr = np.stack([96 + ns * 34, 94 + ns * 30, 88 + ns * 26], axis=-1)
    im = Image.fromarray(np.clip(arr, 42, 148).astype(np.uint8))
    im = add_strands(im, 85, (42, 46, 50), (68, 46, 44), (1, 2), seed=22)
    apply_tile_rgb(canvas, 2, 1, np.asarray(im))

    # (3, 1) Muddy Leather Boots & Yellowed Teeth Enamel
    nb = fbm_noise(TILE, TILE, (32, 16, 8), seed=205)
    arr = np.stack([34 + nb * 28, 28 + nb * 22, 22 + nb * 18], axis=-1)
    apply_tile_rgb(canvas, 3, 1, arr)

    # ===== ROW 2: AISLE 4 / NIGHT PROWLER / FOREST STALKER (Charred obsidian hide, bone/fangs, maw flesh, pitch void) =====
    # (0, 2) Charred Obsidian Predator Hide + deep crimson capillary crackle
    na = fbm_noise(TILE, TILE, (64, 32, 16, 8, 4), seed=301)
    crack2 = np.clip((0.11 - np.abs(fbm_noise(TILE, TILE, (32, 16), seed=302) - 0.5) * 2.0) * 9.0, 0.0, 1.0)
    arr = np.stack([
        16 + na * 24 + crack2 * 38,
        15 + na * 21 + crack2 * 8,
        18 + na * 26 + crack2 * 10,
    ], axis=-1)
    im = Image.fromarray(np.clip(arr, 8, 90).astype(np.uint8))
    im = add_strands(im, 140, (6, 6, 8), (44, 14, 16), (1, 3), seed=31)
    apply_tile_rgb(canvas, 0, 2, np.asarray(im))

    # (1, 2) Stained Ivory Chitin / Razor Fangs / Claws
    nf = fbm_noise(TILE, TILE, (64, 32, 16, 8), seed=303)
    yy2 = np.linspace(0, 1, TILE)[:, None]
    arr = np.stack([
        155 + nf * 42 - yy2 * 35,
        145 + nf * 38 - yy2 * 40,
        125 + nf * 32 - yy2 * 48,
    ], axis=-1)
    apply_tile_rgb(canvas, 1, 2, arr)

    # (2, 2) Raw Maw Tissue / Gums
    nm = fbm_noise(TILE, TILE, (32, 16, 8), seed=304)
    arr = np.stack([68 + nm * 44, 18 + nm * 16, 20 + nm * 16], axis=-1)
    im = Image.fromarray(np.clip(arr, 24, 130).astype(np.uint8))
    im = add_strands(im, 90, (32, 6, 8), (95, 28, 30), (1, 3), seed=33)
    apply_tile_rgb(canvas, 2, 2, np.asarray(im))

    # (3, 2) Pitch Void (Sunken Eye Sockets & Throat Cavity)
    nv = fbm_noise(TILE, TILE, (16, 8), seed=305)
    arr = np.stack([4 + nv * 6, 4 + nv * 5, 5 + nv * 6], axis=-1)
    apply_tile_rgb(canvas, 3, 2, arr)

    # ===== ROW 3: DIGITAL CLOCK (Charcoal ABS, Brushed Steel, Smoked Glass, Speaker Grille/LED) =====
    # (0, 3) Stippled Charcoal Plastic Case
    nc = fbm_noise(TILE, TILE, (16, 8, 4), seed=401)
    arr = np.stack([26 + nc * 14, 28 + nc * 14, 32 + nc * 16], axis=-1)
    apply_tile_rgb(canvas, 0, 3, arr)

    # (1, 3) Brushed Anodized Aluminum Bezel Trim
    nb2 = fbm_noise(TILE, TILE, (128, 8, 4), seed=402)
    arr = np.stack([120 + nb2 * 36, 124 + nb2 * 36, 132 + nb2 * 38], axis=-1)
    apply_tile_rgb(canvas, 1, 3, arr)

    # (2, 3) Smoked Obsidian Glass Visor
    ng = fbm_noise(TILE, TILE, (64, 32), seed=403)
    arr = np.stack([10 + ng * 8, 11 + ng * 8, 14 + ng * 10], axis=-1)
    apply_tile_rgb(canvas, 2, 3, arr)

    # (3, 3) Speaker Louver + Subtle Red Alarm Accents
    im = Image.new("RGB", (TILE, TILE), (24, 26, 30))
    d = ImageDraw.Draw(im)
    for y in range(24, TILE - 24, 18):
        d.rectangle([24, y, TILE - 24, y + 7], fill=(10, 11, 13))
    d.rectangle([TILE - 96, 20, TILE - 24, 92], fill=(165, 28, 24))
    apply_tile_rgb(canvas, 3, 3, np.asarray(im))

    Image.fromarray(canvas).save(OUT_PATH, "PNG")
    print(f"Saved {OUT_PATH} ({SIZE}x{SIZE})")


if __name__ == "__main__":
    build_atlas()
