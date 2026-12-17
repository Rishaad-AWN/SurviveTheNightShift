"""Generate 2048x2048 organic PBR-shaded horror_v5_atlas.png + painterly soft-shaded uncanny horror decals."""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MODELS_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.dirname(MODELS_DIR)
DECALS_DIR = os.path.join(ASSETS_DIR, "Decals")
os.makedirs(DECALS_DIR, exist_ok=True)
ATLAS_PATH = os.path.join(MODELS_DIR, "horror_v5_atlas.png")
TILE = 512
SIZE = TILE * 4

rng = np.random.default_rng(5512)


def fbm_noise(h, w, octaves=(4, 8, 16, 32, 64), weights=(0.34, 0.26, 0.20, 0.12, 0.08), seed_off=0):
    acc = np.zeros((h, w), dtype=np.float32)
    r = np.random.default_rng(1000 + seed_off)
    for freq, wt in zip(octaves, weights):
        grid = r.random((max(2, freq), max(2, freq)), dtype=np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * wt
    mn, mx = acc.min(), acc.max()
    return (acc - mn) / (mx - mn) if mx > mn else acc


def stretched_fibers(h, w, sx=4, sy=48, seed_off=0):
    r = np.random.default_rng(2000 + seed_off)
    b1 = r.random((sy, sx), dtype=np.float32)
    b2 = r.random((sy * 3, sx * 3), dtype=np.float32)
    i1 = np.asarray(Image.fromarray((b1 * 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BICUBIC), np.float32) / 255.0
    i2 = np.asarray(Image.fromarray((b2 * 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BICUBIC), np.float32) / 255.0
    out = 0.65 * i1 + 0.35 * i2
    mn, mx = out.min(), out.max()
    return (out - mn) / (mx - mn) if mx > mn else out


def blend_organic(c_dark, c_mid, c_light, n, pits=None, pit_col=(10, 8, 8)):
    t = np.clip(n, 0.0, 1.0)[..., None]
    out = np.where(
        t < 0.5,
        np.asarray(c_dark, np.float32) * (1.0 - t * 2.0) + np.asarray(c_mid, np.float32) * (t * 2.0),
        np.asarray(c_mid, np.float32) * (1.0 - (t - 0.5) * 2.0) + np.asarray(c_light, np.float32) * ((t - 0.5) * 2.0),
    )
    if pits is not None:
        m = np.clip((0.28 - pits) / 0.28, 0.0, 1.0) ** 1.7
        m = m[..., None] * 0.72
        out = out * (1.0 - m) + np.asarray(pit_col, np.float32) * m
    return np.clip(out, 0, 255).astype(np.uint8)


def build_atlas():
    canvas = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    def put_tile(col, row, arr):
        canvas[row * TILE:(row + 1) * TILE, col * TILE:(col + 1) * TILE] = arr

    yy, xx = np.mgrid[0:TILE, 0:TILE]

    # (0,0) UV_BR_FLESH: Fibrous dark rotted charcoal-umber fungal tendrils + pale ochre mold speckles
    fib = stretched_fibers(TILE, TILE, sx=24, sy=8, seed_off=1)
    n1 = fbm_noise(TILE, TILE, seed_off=2)
    pits = fbm_noise(TILE, TILE, octaves=(12, 28, 64), weights=(0.3, 0.4, 0.3), seed_off=3)
    br_flesh = blend_organic((8, 7, 6), (26, 21, 16), (52, 42, 26), 0.62 * fib + 0.38 * n1, pits=pits, pit_col=(4, 3, 3))
    spore = (pits > 0.78).astype(np.float32)[..., None] * 0.45
    br_flesh = np.clip(br_flesh * (1 - spore) + np.array([108, 92, 44]) * spore, 0, 255).astype(np.uint8)
    put_tile(0, 0, br_flesh)

    # (1,0) UV_BR_BONE: Porous weathered ochre/ivory decayed bone with longitudinal hairline cracks
    fib2 = stretched_fibers(TILE, TILE, sx=32, sy=6, seed_off=4)
    n2 = fbm_noise(TILE, TILE, seed_off=5)
    pits2 = fbm_noise(TILE, TILE, octaves=(16, 48, 96), weights=(0.25, 0.45, 0.3), seed_off=6)
    put_tile(1, 0, blend_organic((52, 42, 30), (118, 102, 76), (176, 158, 126), 0.55 * n2 + 0.45 * fib2, pits=pits2, pit_col=(24, 18, 13)))

    # (2,0) UV_BR_WIRE: Braided wet black coaxial fungal cable
    rib = 0.5 + 0.5 * np.sin(xx * 0.42 + yy * 0.16)
    n3 = fbm_noise(TILE, TILE, seed_off=7)
    put_tile(2, 0, blend_organic((5, 5, 7), (16, 17, 20), (42, 45, 50), 0.72 * rib + 0.28 * n3))

    # (3,0) UV_BR_HAZMAT: Oil-soaked decayed mustard hazmat cloth
    weave = 0.5 + 0.25 * np.sin(xx * 0.9) + 0.25 * np.sin(yy * 0.9)
    n4 = fbm_noise(TILE, TILE, seed_off=8)
    put_tile(3, 0, blend_organic((36, 30, 12), (108, 86, 28), (156, 128, 44), 0.80 * n4 + 0.20 * weave, pits=n4, pit_col=(18, 14, 10)))

    # (0,1) UV_M3_COAT: Dark wet rain-streaked olive-ochre oilskin coat
    rain = stretched_fibers(TILE, TILE, sx=38, sy=5, seed_off=9)
    n5 = fbm_noise(TILE, TILE, seed_off=10)
    put_tile(0, 1, blend_organic((20, 20, 11), (62, 54, 24), (112, 92, 36), 0.62 * rain + 0.38 * n5))

    # (1,1) UV_M3_SKIN: Drowned cadaver slate-grey flesh with livid purple undertones
    n6 = fbm_noise(TILE, TILE, seed_off=11)
    p6 = fbm_noise(TILE, TILE, octaves=(16, 32, 64), weights=(0.3, 0.4, 0.3), seed_off=12)
    put_tile(1, 1, blend_organic((36, 36, 46), (86, 88, 96), (138, 140, 144), n6, pits=p6, pit_col=(28, 22, 36)))

    # (2,1) UV_M3_DARK: Scuffed dark mud-stained leather & heavy rubber
    n7 = fbm_noise(TILE, TILE, seed_off=13)
    put_tile(2, 1, blend_organic((8, 8, 9), (22, 19, 17), (44, 38, 32), n7))

    # (3,1) UV_A4_HIDE: Bruised pale-ashen predator skin & scarred sinew (pops under light!)
    fib_a4 = stretched_fibers(TILE, TILE, sx=28, sy=10, seed_off=14)
    n8 = fbm_noise(TILE, TILE, seed_off=15)
    p8 = fbm_noise(TILE, TILE, octaves=(12, 32, 72), weights=(0.3, 0.4, 0.3), seed_off=16)
    put_tile(3, 1, blend_organic((28, 22, 24), (84, 76, 76), (146, 136, 130), 0.56 * n8 + 0.44 * fib_a4, pits=p8, pit_col=(38, 10, 12)))

    # (0,2) UV_A4_MUSCLE: Wet torn dark crimson-black sinew
    fib_m = stretched_fibers(TILE, TILE, sx=5, sy=44, seed_off=17)
    n9 = fbm_noise(TILE, TILE, seed_off=18)
    put_tile(0, 2, blend_organic((12, 3, 4), (48, 10, 12), (98, 20, 20), 0.72 * fib_m + 0.28 * n9))

    # (1,2) UV_A4_FANG: Dark-rooted stained ivory claw/tooth enamel
    vg = np.clip((yy / float(TILE - 1)) * 0.8 + 0.2 * fbm_noise(TILE, TILE, seed_off=19), 0, 1)
    put_tile(1, 2, blend_organic((52, 36, 22), (144, 126, 94), (218, 206, 176), vg))

    # (2,2) UV_A4_VOID: Deep pitch-black socket void
    put_tile(2, 2, np.full((TILE, TILE, 3), 3, dtype=np.uint8))

    # (3,2) UV_FLASH_BODY: Diamond-knurled black anodized aluminum + subtle amber tactical collar band
    knurl = 0.5 + 0.25 * np.sin((xx + yy) * 0.72) + 0.25 * np.sin((xx - yy) * 0.72)
    n10 = fbm_noise(TILE, TILE, seed_off=20)
    fl_body = blend_organic((14, 15, 18), (34, 38, 44), (66, 72, 82), 0.74 * knurl + 0.26 * n10)
    fl_body[36:58, :] = [164, 122, 34]
    put_tile(3, 2, fl_body)

    # (0,3) UV_FLASH_CHROME: Brushed machined steel bezel / reflector
    brush = stretched_fibers(TILE, TILE, sx=4, sy=48, seed_off=21)
    put_tile(0, 3, blend_organic((128, 134, 144), (186, 192, 202), (236, 240, 246), brush))

    # (1,3) UV_FLASH_RUBBER: Pure matte diamond rubber grip
    n11 = fbm_noise(TILE, TILE, seed_off=22)
    put_tile(1, 3, blend_organic((10, 10, 12), (20, 22, 25), (34, 36, 40), n11))

    # (2,3) UV_OTHERS_FLESH: Cold pale waxen uncanny human horror skin with fine pore/venous depth
    n12 = fbm_noise(TILE, TILE, seed_off=23)
    p12 = fbm_noise(TILE, TILE, octaves=(24, 48, 96), weights=(0.3, 0.4, 0.3), seed_off=24)
    put_tile(2, 3, blend_organic((98, 86, 82), (168, 152, 142), (212, 196, 188), n12, pits=p12, pit_col=(72, 46, 48)))

    # (3,3) UV_OTHERS_LENS: Cool pale-blue glass lens / ghostly glossy eye cornea
    n13 = fbm_noise(TILE, TILE, seed_off=25)
    put_tile(3, 3, blend_organic((178, 198, 220), (218, 232, 248), (250, 252, 255), n13))

    Image.fromarray(canvas, "RGB").save(ATLAS_PATH)
    print("Saved atlas:", ATLAS_PATH)


def paint_uncanny_face(name, style):
    """Paints atmospheric soft-shaded 1024x1024 transparent horror overlays (zero hard comic black lines!)."""
    W = 1024
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rgba = np.zeros((W, W, 4), dtype=np.float32)

    def add_soft_blob(cx, cy, rx, ry, col, max_alpha, power=2.2):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        w = np.clip(1.0 - d2, 0.0, 1.0) ** power
        a = w * max_alpha
        inv = 1.0 - a
        for c in range(3):
            rgba[..., c] = rgba[..., c] * inv + col[c] * a
        rgba[..., 3] = np.clip(rgba[..., 3] + a * (1.0 - rgba[..., 3]), 0.0, 1.0)

    def add_organic_eye(cx, cy, rx, ry, bag_alpha, scl_col, iris_col, pin_r, lid_drop=0.0):
        # Deep sunken periorbital bruise
        add_soft_blob(cx, cy + 16, rx * 2.1, ry * 2.3, (18, 9, 13), bag_alpha * 0.72, power=1.8)
        add_soft_blob(cx, cy + 6, rx * 1.45, ry * 1.55, (10, 4, 6), bag_alpha * 0.85, power=2.0)
        # Soft almond-masked sclera (no hard black pen outline!)
        nx = (xx - cx) / rx
        ny = (yy - cy - lid_drop * ry) / ry
        r2 = nx ** 2 + ny ** 2 * 1.15
        eye_mask = np.clip((1.0 - r2) * 5.0, 0.0, 1.0)
        # Shadow top eyelid occlusion across upper sclera
        top_sh = np.clip((ny + 0.85) * 1.1, 0.15, 1.0)[..., None]
        corner_sh = np.clip(1.0 - 0.55 * (nx ** 2), 0.25, 1.0)[..., None]
        scl = np.asarray(scl_col, np.float32) * top_sh * corner_sh
        # Fine noisy capillary tint on sclera edges
        vein_n = fbm_noise(W, W, octaves=(24, 48, 96), weights=(0.35, 0.35, 0.30), seed_off=int(cx))
        red_edge = np.clip((np.abs(nx) - 0.32) * 1.4, 0, 1) * np.clip(vein_n - 0.45, 0, 1) * 2.4
        scl = scl * (1.0 - red_edge[..., None]) + np.array([150, 26, 26], np.float32) * red_edge[..., None]
        # Iris + pinhole pupil + haunting pinprick catchlight
        ir_d = np.hypot(xx - cx, yy - cy) / (min(rx, ry) * 0.54)
        ir_m = np.clip((1.0 - ir_d) * 6.0, 0.0, 1.0) * eye_mask
        pup_m = np.clip((1.0 - ir_d / max(0.18, pin_r)) * 6.0, 0.0, 1.0) * eye_mask
        # Subtle catchlight
        ch_d = np.hypot(xx - (cx - rx * 0.18), yy - (cy - ry * 0.22)) / max(4.5, rx * 0.09)
        ch_m = np.clip((1.0 - ch_d) * 2.5, 0.0, 1.0) * eye_mask

        for c in range(3):
            rgba[..., c] = np.where(eye_mask > 0.01,
                                    rgba[..., c] * (1.0 - eye_mask) + scl[..., c] * eye_mask,
                                    rgba[..., c])
            rgba[..., c] = rgba[..., c] * (1.0 - ir_m) + iris_col[c] * ir_m
            rgba[..., c] = rgba[..., c] * (1.0 - pup_m) + 4.0 * pup_m
            rgba[..., c] = rgba[..., c] * (1.0 - ch_m * 0.85) + 250.0 * (ch_m * 0.85)
        rgba[..., 3] = np.maximum(rgba[..., 3], eye_mask)

    def add_stretched_teeth_mouth(cx, cy, half_w, curve_h, open_h, gum_col, n_teeth=18, ragged=False):
        # Stretched cheek dimple creases + dark shadow rim around lips
        add_soft_blob(cx - half_w * 0.96, cy - curve_h * 0.72, 65, 115, (28, 12, 14), 0.78, power=2.0)
        add_soft_blob(cx + half_w * 0.96, cy - curve_h * 0.72, 65, 115, (28, 12, 14), 0.78, power=2.0)
        add_soft_blob(cx, cy - curve_h * 0.2, half_w * 1.14, open_h * 2.2, (48, 14, 16), 0.72, power=1.7)

        u = np.clip((xx - (cx - half_w)) / (2.0 * half_w), 0.0, 1.0)
        in_x = (xx >= cx - half_w) & (xx <= cx + half_w)
        arch = ((u - 0.5) * 2.0) ** 2
        center_y = cy - curve_h * arch
        half_gap = open_h * np.sqrt(np.clip(1.0 - arch * 0.96, 0.0, 1.0))
        dy = yy - center_y
        dist_edge = half_gap - np.abs(dy)
        mouth_m = np.where(in_x, np.clip(dist_edge / 10.0, 0.0, 1.0), 0.0)

        # Dark crimson receding gums near top/bottom edge -> pitch black throat depth in middle!
        depth_shade = np.clip(np.abs(dy) / np.maximum(1.0, half_gap), 0.0, 1.0)
        gum_blend = np.clip((depth_shade - 0.55) / 0.45, 0.0, 1.0)[..., None]
        bg = np.array([5, 1, 2], np.float32) * (1.0 - gum_blend) + np.asarray(gum_col, np.float32) * gum_blend

        # Sinusoidal natural rounded teeth arches (upper & lower rows) fading deeply into shadowed corners!
        col_phase = (u * n_teeth)
        tooth_arch = np.abs(np.sin(col_phase * math.pi)) ** 0.55
        corner_fade = np.clip(1.0 - arch * 0.65, 0.25, 1.0)
        t_up = np.clip((half_gap * 0.88 - (-dy)) / 10.0, 0, 1) * np.clip(((-dy) - half_gap * 0.12) / 6.0, 0, 1)
        t_dn = np.clip((half_gap * 0.88 - dy) / 10.0, 0, 1) * np.clip((dy - half_gap * 0.14) / 6.0, 0, 1)
        if ragged:
            keep = (np.sin(col_phase * 2.1 + 0.7) > 0.20).astype(np.float32)
            tooth_m = np.maximum(t_up, t_dn) * np.clip(tooth_arch * 1.18 - 0.18, 0, 1) * keep
        else:
            tooth_m = np.maximum(t_up, t_dn) * np.clip(tooth_arch * 1.22 - 0.14, 0, 1)
        tooth_col = np.array([216, 204, 174], np.float32) * (0.45 + 0.55 * corner_fade[..., None]) * (1.0 - 0.35 * depth_shade[..., None])

        mouth_rgb = bg * (1.0 - tooth_m[..., None]) + tooth_col * tooth_m[..., None]
        for c in range(3):
            rgba[..., c] = rgba[..., c] * (1.0 - mouth_m) + mouth_rgb[..., c] * mouth_m
        rgba[..., 3] = np.maximum(rgba[..., 3], mouth_m)

    def add_subtle_nose(cx, cy):
        add_soft_blob(cx, cy - 36, 22, 62, (38, 18, 18), 0.24, power=2.0)
        add_soft_blob(cx - 22, cy + 16, 17, 10, (16, 6, 8), 0.76, power=1.8)
        add_soft_blob(cx + 22, cy + 16, 17, 10, (16, 6, 8), 0.76, power=1.8)

    if style == "smiler":
        add_organic_eye(348, 365, 86, 56, 0.90, (226, 222, 214), (48, 42, 38), 0.28)
        add_organic_eye(676, 365, 86, 56, 0.90, (226, 222, 214), (48, 42, 38), 0.28)
        add_subtle_nose(512, 520)
        add_stretched_teeth_mouth(512, 775, 345, 195, 76, (72, 16, 20), n_teeth=18, ragged=False)

    elif style == "oldlady":
        add_organic_eye(348, 376, 80, 48, 0.95, (198, 196, 184), (92, 98, 104), 0.25)
        add_organic_eye(676, 376, 80, 48, 0.95, (198, 196, 184), (92, 98, 104), 0.25)
        add_soft_blob(480, 290, 62, 14, (24, 12, 14), 0.48)
        add_soft_blob(544, 290, 62, 14, (24, 12, 14), 0.48)
        add_subtle_nose(512, 525)
        add_stretched_teeth_mouth(512, 710, 195, -52, 46, (64, 22, 24), n_teeth=11, ragged=True)

    elif style == "teen":
        add_organic_eye(348, 362, 86, 54, 0.98, (218, 212, 210), (36, 34, 42), 0.32)
        add_organic_eye(676, 374, 80, 46, 0.98, (218, 212, 210), (36, 34, 42), 0.26)
        add_soft_blob(345, 286, 95, 13, (18, 10, 12), 0.80)
        add_soft_blob(678, 272, 95, 13, (18, 10, 12), 0.80)
        add_subtle_nose(512, 520)
        add_stretched_teeth_mouth(512, 725, 138, 18, 48, (62, 18, 22), n_teeth=10, ragged=False)

    elif style == "faceless":
        # Translucent bruised hollows where eyes/mouth should be under sealed skin!
        add_soft_blob(348, 370, 96, 60, (112, 82, 78), 0.65)
        add_soft_blob(676, 370, 96, 60, (112, 82, 78), 0.65)
        add_soft_blob(512, 715, 135, 34, (86, 52, 52), 0.60)

    # Analog film grain & organic edge softness
    grain = rng.normal(0, 5.5, (W, W, 1)).astype(np.float32)
    rgba[..., :3] = np.clip(rgba[..., :3] + grain * rgba[..., 3:4], 0, 255)
    out = np.zeros_like(rgba, dtype=np.uint8)
    out[..., :3] = np.clip(rgba[..., :3], 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(rgba[..., 3] * 255.0, 0, 255).astype(np.uint8)
    out_path = os.path.join(DECALS_DIR, f"face_{name}_v5.png")
    Image.fromarray(out, "RGBA").save(out_path)
    print("Saved decal:", out_path)


if __name__ == "__main__":
    build_atlas()
    for nm, st in (("smiler", "smiler"), ("oldlady", "oldlady"), ("teen", "teen"), ("faceless", "faceless")):
        paint_uncanny_face(nm, st)
