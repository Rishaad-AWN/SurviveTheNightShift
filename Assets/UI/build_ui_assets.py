"""Batch 5 procedural analog-horror UI texture generator for Survive the Night Shift."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1998)


def save_rgba(arr, filename):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    path = os.path.join(HERE, filename)
    Image.fromarray(arr, mode="RGBA").save(path)
    print(f"wrote {filename} ({arr.shape[1]}x{arr.shape[0]})")
    return path


def rounded_mask(w, h, pad, radius):
    yy, xx = np.mgrid[0:h, 0:w]
    cx0, cy0 = pad + radius, pad + radius
    cx1, cy1 = w - pad - radius - 1, h - pad - radius - 1
    dx = np.maximum(0, np.maximum(cx0 - xx, xx - cx1))
    dy = np.maximum(0, np.maximum(cy0 - yy, yy - cy1))
    dist = np.sqrt(dx * dx + dy * dy)
    inside = np.clip(radius - dist + 0.5, 0.0, 1.0)
    return inside, xx, yy


def build_notepad_card():
    w, h = 512, 640
    arr = np.zeros((h, w, 4), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w]
    # Paper body inset (leaves room for torn top + masking tape + drop shadow)
    top_edge = 22 + 3.0 * np.sin(xx * 0.22) + rng.normal(0, 0.8, size=(1, w))
    bot_edge = h - 14 + 1.5 * np.cos(xx * 0.07)
    left_edge = 10 + 1.2 * np.sin(yy * 0.05)
    right_edge = w - 10 + 1.2 * np.cos(yy * 0.06)

    in_paper = (yy >= top_edge) & (yy <= bot_edge) & (xx >= left_edge) & (xx <= right_edge)

    # Dark-adapted stained yellow legal pad (#2A2419 base with paper fiber grain)
    grain = rng.normal(0, 3.2, size=(h, w, 1))
    paper = np.zeros((h, w, 3), dtype=np.float32)
    paper[..., 0] = 44
    paper[..., 1] = 37
    paper[..., 2] = 26
    paper += grain

    # Subtle edge darkening vignette
    nx = np.clip((xx - w * 0.5) / (w * 0.5), -1, 1)
    ny = np.clip((yy - h * 0.5) / (h * 0.5), -1, 1)
    vig = 1.0 - 0.18 * (nx * nx * 0.7 + ny * ny * 0.5)
    paper *= vig[..., None]

    # Subtle coffee ring stain at bottom-right corner (safe outside inner text area)
    dist_coffee = np.sqrt((xx - 432.0) ** 2 + (yy - 558.0) ** 2)
    ring = np.exp(-((dist_coffee - 46.0) ** 2) / 28.0) * 0.26
    blotch = np.exp(-(dist_coffee ** 2) / 3400.0) * 0.14
    paper[..., 0] *= (1.0 - ring * 0.65 - blotch * 0.5)
    paper[..., 1] *= (1.0 - ring * 0.75 - blotch * 0.65)
    paper[..., 2] *= (1.0 - ring * 0.85 - blotch * 0.75)

    # Double red margin line at x = 34..39 (outside 9-slice MinX=64 so it stays crisp)
    margin = (np.abs(xx - 34) < 1.3) | (np.abs(xx - 39) < 1.1)
    paper[margin, 0] += 54
    paper[margin, 1] -= 10
    paper[margin, 2] -= 10

    # Faint notebook rule ticks along left/right margin border (avoids middle slice smear)
    tick_y = (yy > 64) & (yy < h - 32) & (((yy - 64) % 36) < 2)
    tick_x = ((xx > 16) & (xx < 48)) | ((xx > w - 42) & (xx < w - 16))
    ticks = tick_y & tick_x
    paper[ticks] += np.array([16, 13, 8], dtype=np.float32)

    # Worn border outline
    edge_dist = np.minimum(
        np.minimum(xx - left_edge, right_edge - xx),
        np.minimum(yy - top_edge, bot_edge - yy),
    )
    border = (edge_dist >= 0) & (edge_dist < 2.2)
    paper[border] = np.array([76, 66, 46], dtype=np.float32)

    # Soft outer shadow
    shadow_a = np.clip(1.0 + edge_dist / 8.0, 0.0, 1.0) * 110.0
    arr[..., :3] = np.where(in_paper[..., None], paper, 8.0)
    arr[..., 3] = np.where(in_paper, 244.0, shadow_a)

    # Beige masking tape strip at top center (y = 6..38, x = 186..326)
    tape = (yy >= 6) & (yy <= 38) & (xx >= 186 + 2 * np.sin(yy * 0.45)) & (xx <= 326 + 2 * np.cos(yy * 0.5))
    tape_tex = np.array([136, 120, 88], dtype=np.float32) + rng.normal(0, 3.0, size=(h, w, 1))
    arr[..., :3] = np.where(tape[..., None], tape_tex, arr[..., :3])
    arr[..., 3] = np.where(tape, 224.0, arr[..., 3])

    save_rgba(arr, "ui_notepad_card.png")


def build_thermal_receipt():
    w, h = 512, 680
    arr = np.zeros((h, w, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]

    # Serrated receipt sawtooth top & bottom
    saw_top = 12 + np.abs(((xx % 24) - 12)) * 0.55
    saw_bot = h - 12 - np.abs(((xx % 24) - 12)) * 0.55
    in_paper = (yy >= saw_top) & (yy <= saw_bot) & (xx >= 14) & (xx <= w - 14)

    # Off-white warm thermal paper (#DCD8CE)
    grain = rng.normal(0, 3.5, size=(h, w, 1))
    paper = np.zeros((h, w, 3), dtype=np.float32)
    paper[..., 0] = 221
    paper[..., 1] = 216
    paper[..., 2] = 205
    paper += grain

    # Subtle vertical paper fold & horizontal thermal feed smudge
    fold = np.exp(-((xx - 256.0) ** 2) / 140.0) * 8.0
    roller = 5.0 * np.sin(yy * 0.035)
    paper -= (fold + roller)[..., None]

    # Slightly aged side vignette
    nx = np.abs(xx - w * 0.5) / (w * 0.5)
    paper -= (16.0 * (nx ** 3.0))[..., None]

    # Perforated faint ink rule lines at top & bottom header regions (safe outside SliceCenter 64..616)
    dash = ((xx // 8) % 2 == 0) & (((yy >= 54) & (yy <= 56)) | ((yy >= h - 56) & (yy <= h - 54)))
    dash &= (xx >= 32) & (xx <= w - 32)
    paper[dash] = np.array([145, 140, 132], dtype=np.float32)

    # Dark edge hairline on left/right edges
    edge = in_paper & ((xx <= 16) | (xx >= w - 16) | (yy <= saw_top + 2) | (yy >= saw_bot - 2))
    paper[edge] -= np.array([28, 28, 28], dtype=np.float32)

    # Drop shadow outside paper
    dist_x = np.maximum(14 - xx, xx - (w - 14))
    dist_y = np.maximum(saw_top - yy, yy - saw_bot)
    out_d = np.maximum(dist_x, dist_y)
    shadow = np.clip(1.0 - out_d / 9.0, 0.0, 1.0) * 115.0

    arr[..., :3] = np.where(in_paper[..., None], paper, 10.0)
    arr[..., 3] = np.where(in_paper, 248.0, shadow)
    save_rgba(arr, "ui_thermal_receipt.png")


def build_crt_overlay():
    w, h = 1024, 576
    arr = np.zeros((h, w, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]

    # Superellipse bezel distance so corners are CRT-curved and center stays 100% clear
    nx = (xx - w * 0.5) / (w * 0.485)
    ny = (yy - h * 0.5) / (h * 0.475)
    r_super = (np.abs(nx) ** 4.2 + np.abs(ny) ** 4.2) ** (1.0 / 4.2)

    # Alpha: 0 in center (r_super < 0.78), smooth dark CRT edge falloff outward
    vig = np.clip((r_super - 0.78) / 0.28, 0.0, 1.0)
    alpha = (vig ** 1.55) * 232.0

    # Faint scanlines around outer fade only (won't obscure center video feed)
    scan = np.where((yy % 4) == 0, 1.0, 0.0) * np.clip((r_super - 0.65) * 0.35, 0.0, 1.0)
    alpha = np.maximum(alpha, scan * 55.0)

    # Subtle green phosphor frame border + corner crosshair brackets via PIL
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    arr[..., 0] = 6
    arr[..., 1] = 14
    arr[..., 2] = 8
    arr[..., 3] = alpha
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")

    draw = ImageDraw.Draw(img)
    green = (120, 235, 140, 130)
    m = 22
    L = 36
    # Top-left, top-right, bottom-left, bottom-right brackets
    draw.line([(m, m + L), (m, m), (m + L, m)], fill=green, width=2)
    draw.line([(w - m - L, m), (w - m, m), (w - m, m + L)], fill=green, width=2)
    draw.line([(m, h - m - L), (m, h - m), (m + L, h - m)], fill=green, width=2)
    draw.line([(w - m - L, h - m), (w - m, h - m), (w - m, h - m - L)], fill=green, width=2)
    # Center faint reticle ticks (gap in exact center so aim stays open)
    cx, cy = w // 2, h // 2
    tick = (120, 235, 140, 72)
    draw.line([(cx - 18, cy), (cx - 7, cy)], fill=tick, width=2)
    draw.line([(cx + 7, cy), (cx + 18, cy)], fill=tick, width=2)
    draw.line([(cx, cy - 18), (cx, cy - 7)], fill=tick, width=2)
    draw.line([(cx, cy + 7), (cx, cy + 18)], fill=tick, width=2)

    out = Image.alpha_composite(base, img)
    out.save(os.path.join(HERE, "ui_crt_overlay.png"))
    print("wrote ui_crt_overlay.png (1024x576)")


def build_dark_tag():
    w, h = 512, 160
    inside, xx, yy = rounded_mask(w, h, pad=6, radius=10)
    arr = np.zeros((h, w, 4), dtype=np.float32)

    # Brushed dark anodized charcoal (#14171A)
    streak = rng.normal(0, 2.2, size=(h, 1)) + rng.normal(0, 1.4, size=(h, w))
    col = np.zeros((h, w, 3), dtype=np.float32)
    col[..., 0] = 20 + streak
    col[..., 1] = 23 + streak
    col[..., 2] = 26 + streak

    # Thin outer bevel + inner double steel-brass hairline (inside outer 12px margin)
    outer_border = ((xx >= 7) & (xx <= 9) & (yy >= 7) & (yy <= h - 8)) | ((xx >= w - 10) & (xx <= w - 8) & (yy >= 7) & (yy <= h - 8)) | ((yy >= 7) & (yy <= 9) & (xx >= 7) & (xx <= w - 8)) | ((yy >= h - 10) & (yy <= h - 8) & (xx >= 7) & (xx <= w - 8))
    inner_border = (((np.abs(xx - 15) < 1.0) | (np.abs(xx - (w - 16)) < 1.0)) & (yy >= 15) & (yy <= h - 16)) | (((np.abs(yy - 15) < 1.0) | (np.abs(yy - (h - 16)) < 1.0)) & (xx >= 15) & (xx <= w - 16))

    col[outer_border] = np.array([78, 76, 66], dtype=np.float32)
    col[inner_border] = np.array([46, 50, 54], dtype=np.float32)

    # Corner rivets (within 40px corners so 9-slice Rect(44,44,468,116) keeps them round)
    for rx, ry in [(24, 24), (w - 25, 24), (24, h - 25), (w - 25, h - 25)]:
        d = np.sqrt((xx - rx) ** 2 + (yy - ry) ** 2)
        rivet = d < 3.6
        col[rivet] = np.array([92, 88, 74], dtype=np.float32)

    arr[..., :3] = col
    arr[..., 3] = inside * 232.0
    save_rgba(arr, "ui_dark_tag.png")


def build_ink_stamp():
    w, h = 256, 96
    inside, xx, yy = rounded_mask(w, h, pad=4, radius=6)
    arr = np.zeros((h, w, 4), dtype=np.float32)

    grain = rng.normal(0, 2.5, size=(h, w, 1))
    col = np.zeros((h, w, 3), dtype=np.float32)
    col[..., 0] = 28
    col[..., 1] = 25
    col[..., 2] = 21
    col += grain

    # Distressed rubber-stamp frame (#D8CEB6 with slight ink dropouts)
    dropout = rng.random((h, w)) > 0.16
    ring_out = ((xx >= 5) & (xx <= 8) | (xx >= w - 9) & (xx <= w - 6) | (yy >= 5) & (yy <= 8) | (yy >= h - 9) & (yy <= h - 6))
    ring_out &= (xx >= 5) & (xx <= w - 6) & (yy >= 5) & (yy <= h - 6) & dropout
    col[ring_out] = np.array([216, 204, 174], dtype=np.float32)

    arr[..., :3] = col
    arr[..., 3] = inside * 230.0
    save_rgba(arr, "ui_ink_stamp.png")


def main():
    build_notepad_card()
    build_thermal_receipt()
    build_crt_overlay()
    build_dark_tag()
    build_ink_stamp()


if __name__ == "__main__":
    main()
