"""Paint high-detail 2048x2048 4x4 tile atlas (counter_register_atlas.png) for Counter_V2 & Register_V2.
Blender UV convention: (col, row) where row 0 is BOTTOM in UV space -> y0 = H - (row + 1) * CELL in PIL.
Each tile is 512x512 for razor-sharp close-up first-person inspection.
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

random.seed(2026)
OUT_DIR = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
OUT_PATH = os.path.join(OUT_DIR, "counter_register_atlas.png")

W, H = 2048, 2048
CELL = 512


def load_font(names, size):
    for name in names:
        fp = os.path.join("C:/Windows/Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


F_XL = load_font(["impact.ttf", "arialbd.ttf"], 54)
F_LG = load_font(["arialbd.ttf", "consolab.ttf"], 34)
F_MD = load_font(["arialbd.ttf", "consolab.ttf"], 24)
F_SM = load_font(["consolab.ttf", "arial.ttf"], 18)
F_XS = load_font(["consolab.ttf", "arial.ttf"], 14)


def clamp(v):
    return max(0, min(255, int(v)))


def noise_tile(base_rgb, amp=10, hstreak=0, vstreak=0, grain_y=False):
    t = Image.new("RGBA", (CELL, CELL))
    px = t.load()
    r0, g0, b0 = base_rgb
    col_bias = [random.randint(-amp, amp) for _ in range(CELL)] if not grain_y else [0] * CELL
    row_bias = [random.randint(-amp, amp) for _ in range(CELL)] if grain_y else [0] * CELL
    for y in range(CELL):
        rb = row_bias[y]
        for x in range(CELL):
            n = random.randint(-amp // 2, amp // 2) + col_bias[x] // 2 + rb // 2
            px[x, y] = (clamp(r0 + n), clamp(g0 + n), clamp(b0 + n), 255)
    d = ImageDraw.Draw(t)
    for _ in range(vstreak):
        sx = random.randint(0, CELL - 1)
        sy = random.randint(0, CELL // 2)
        ln = random.randint(60, 280)
        sh = random.randint(-18, 12)
        d.line([(sx, sy), (sx + random.randint(-3, 3), min(CELL - 1, sy + ln))],
               fill=(clamp(r0 + sh), clamp(g0 + sh), clamp(b0 + sh), 255), width=random.randint(1, 3))
    for _ in range(hstreak):
        sx = random.randint(0, CELL // 2)
        sy = random.randint(0, CELL - 1)
        ln = random.randint(80, 320)
        sh = random.randint(-14, 14)
        d.line([(sx, sy), (min(CELL - 1, sx + ln), sy)],
               fill=(clamp(r0 + sh), clamp(g0 + sh), clamp(b0 + sh), 255), width=random.randint(1, 2))
    return t


def place(col, row, tile):
    x0 = col * CELL
    y0 = H - (row + 1) * CELL
    img.paste(tile, (x0, y0))


img = Image.new("RGBA", (W, H), (30, 32, 36, 255))

# (0,0): Warm Natural Honey-Oak Veneer (fluted front slats & side trim, reads warmly in dim store lighting)
t = noise_tile((148, 108, 72), amp=14, vstreak=160)
d = ImageDraw.Draw(t)
for _ in range(28):
    gx = random.randint(8, CELL - 8)
    d.arc([gx - 18, 20, gx + 18, CELL - 20], 0, 360, fill=(108, 74, 46), width=2)
place(0, 0, t)

# (1,0): Architectural Medium Slate Laminate (matches store shelving trim without crushing to black)
t = noise_tile((84, 90, 100), amp=7)
d = ImageDraw.Draw(t)
# Subtle vertical panel seam lines
for sx in (128, 256, 384):
    d.line([(sx, 0), (sx, CELL)], fill=(60, 65, 74), width=2)
place(1, 0, t)

# (2,0): Light Commercial Terrazzo Countertop (harmonizes with off-white tile floor & contrasts dark POS hardware)
t = noise_tile((168, 170, 174), amp=5)
d = ImageDraw.Draw(t)
fleck_cols = [(110, 114, 122), (72, 76, 84), (218, 220, 224), (138, 126, 110), (192, 186, 174)]
for _ in range(2400):
    fx, fy = random.randint(0, CELL - 4), random.randint(0, CELL - 4)
    sz = random.choice([1, 2, 2, 3, 4])
    fc = random.choice(fleck_cols)
    d.ellipse([fx, fy, fx + sz, fy + sz], fill=fc)
place(2, 0, t)

# (3,0): Brushed Stainless Steel (toe kick, scanner platter, rails, stanchion)
t = noise_tile((194, 200, 208), amp=12, hstreak=260, grain_y=True)
d = ImageDraw.Draw(t)
# Subtle specular sheen gradient band
for y in range(CELL):
    band = int(16 * math.sin(y / 64.0))
    if abs(band) > 10:
        d.line([(0, y), (CELL, y)], fill=(clamp(182 + band), clamp(188 + band), clamp(196 + band), 255), width=1)
# Fastener rivets along top/bottom band edge
for rx in range(48, CELL, 96):
    for ry in (36, CELL - 36):
        d.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(120, 126, 134), outline=(218, 224, 232))
place(3, 0, t)

# (0,1): Anti-Slip Fine Ribbed Black Rubber Mat (scan zone & coaster pads)
t = noise_tile((24, 26, 29), amp=4)
d = ImageDraw.Draw(t)
for y in range(0, CELL, 14):
    d.rectangle([0, y, CELL, y + 6], fill=(16, 18, 20))
    d.line([(0, y + 7), (CELL, y + 7)], fill=(42, 46, 52), width=1)
place(0, 1, t)

# (1,1): Crisp 15" POS Touchscreen Monitor Display UI
t = Image.new("RGBA", (CELL, CELL), (18, 24, 34, 255))
d = ImageDraw.Draw(t)
# Top status bar
d.rectangle([16, 16, CELL - 16, 68], fill=(22, 46, 74), outline=(58, 118, 178), width=2)
d.text((28, 26), "NIGHTSHIFT POS v4.1", fill=(185, 226, 255), font=F_MD)
d.text((345, 29), "LANE 01", fill=(110, 245, 168), font=F_SM)
# Left receipt preview pane
d.rectangle([20, 82, 246, 376], fill=(12, 16, 22), outline=(66, 82, 102), width=2)
d.rectangle([20, 82, 246, 114], fill=(28, 38, 52))
d.text((30, 89), "CURRENT TICKET", fill=(160, 200, 230), font=F_XS)
items = [("COLA 2L", "$2.49"), ("OWL O'S", "$3.29"), ("HOT DOG", "$1.99"), ("MINT TIN", "$1.49")]
for idx, (nm, pr) in enumerate(items):
    yy = 128 + idx * 36
    d.text((30, yy), nm, fill=(210, 220, 232), font=F_SM)
    d.text((178, yy), pr, fill=(135, 240, 160), font=F_SM)
d.line([(28, 304), (238, 304)], fill=(70, 88, 108), width=2)
d.text((30, 316), "TOTAL:", fill=(255, 214, 110), font=F_MD)
d.text((146, 316), "$9.26", fill=(120, 255, 150), font=F_MD)
# Right quick-PLU grid
plu_tiles = [
    ("FUEL", (48, 92, 148)), ("COFFEE", (122, 74, 42)), ("LOTTO", (142, 102, 26)),
    ("SNACKS", (62, 108, 72)), ("DRINKS", (46, 112, 128)), ("MINT", (112, 54, 58)),
    ("ICE", (64, 96, 134)), ("BAGS", (102, 76, 48)), ("MISC", (74, 80, 92)),
]
for i, (lbl, colr) in enumerate(plu_tiles):
    gx, gy = i % 3, i // 3
    bx0, by0 = 260 + gx * 78, 84 + gy * 94
    d.rounded_rectangle([bx0, by0, bx0 + 70, by0 + 82], radius=6, fill=colr, outline=(210, 220, 235), width=2)
    d.text((bx0 + 8, by0 + 32), lbl[:6], fill=(248, 250, 255), font=F_XS)
# Bottom action bar
btns = [("CASH", (36, 136, 72)), ("CARD", (38, 102, 178)), ("VOID", (166, 46, 48)), ("NO SALE", (142, 98, 34))]
for i, (lbl, colr) in enumerate(btns):
    bx0 = 20 + i * 120
    d.rounded_rectangle([bx0, 392, bx0 + 110, 488], radius=8, fill=colr, outline=(230, 236, 245), width=2)
    d.text((bx0 + 14, 426), lbl, fill=(255, 255, 255), font=F_MD if len(lbl) < 5 else F_SM)
place(1, 1, t)

# (2,1): Tactile POS Mechanical Keypad Deck + Cash Drawer Keyhole
t = noise_tile((32, 34, 40), amp=5)
d = ImageDraw.Draw(t)
keys = [
    [("ESC", (148, 52, 52)), ("QTY", (58, 78, 112)), ("PLU", (58, 78, 112)), ("VOID", (156, 76, 38))],
    [("7", (68, 72, 80)), ("8", (68, 72, 80)), ("9", (68, 72, 80)), ("DEPT", (58, 78, 112))],
    [("4", (68, 72, 80)), ("5", (68, 72, 80)), ("6", (68, 72, 80)), ("SUB", (64, 98, 74))],
    [("1", (68, 72, 80)), ("2", (68, 72, 80)), ("3", (68, 72, 80)), ("CARD", (42, 92, 152))],
    [("0", (68, 72, 80)), ("00", (68, 72, 80)), ("CLR", (158, 104, 34)), ("ENTER", (38, 146, 76))],
]
for r_idx, row in enumerate(keys):
    for c_idx, (k_txt, k_col) in enumerate(row):
        x0, y0 = 28 + c_idx * 116, 24 + r_idx * 92
        d.rounded_rectangle([x0, y0, x0 + 104, y0 + 80], radius=8, fill=k_col, outline=(22, 24, 28), width=3)
        d.rounded_rectangle([x0 + 4, y0 + 4, x0 + 100, y0 + 72], radius=6, outline=(190, 198, 210), width=1)
        d.text((x0 + 18, y0 + 22), k_txt, fill=(248, 250, 255), font=F_MD if len(k_txt) <= 3 else F_SM)
place(2, 1, t)

# (3,1): Customer EMV / NFC Tap Card Reader Faceplate
t = Image.new("RGBA", (CELL, CELL), (22, 25, 30, 255))
d = ImageDraw.Draw(t)
# Upper backlit screen
d.rounded_rectangle([42, 28, CELL - 42, 206], radius=10, fill=(14, 46, 62), outline=(88, 112, 134), width=4)
d.text((88, 42), "TAP, INSERT,", fill=(165, 248, 224), font=F_LG)
d.text((84, 82), "OR SWIPE CARD", fill=(165, 248, 224), font=F_LG)
# Contactless wave emblem cleanly below text
for rad in (16, 28, 40):
    d.arc([256 - rad, 166 - rad // 2, 256 + rad, 166 + rad], 215, 325, fill=(96, 246, 156), width=4)
# PIN Keypad grid below
pin_lbls = [("1", (70, 74, 82)), ("2", (70, 74, 82)), ("3", (70, 74, 82)),
            ("4", (70, 74, 82)), ("5", (70, 74, 82)), ("6", (70, 74, 82)),
            ("7", (70, 74, 82)), ("8", (70, 74, 82)), ("9", (70, 74, 82)),
            ("X", (164, 46, 46)), ("0", (70, 74, 82)), ("OK", (38, 146, 72))]
for i, (pl, pc) in enumerate(pin_lbls):
    gx, gy = i % 3, i // 3
    bx0, by0 = 64 + gx * 134, 228 + gy * 64
    d.rounded_rectangle([bx0, by0, bx0 + 116, by0 + 52], radius=6, fill=pc, outline=(136, 144, 156), width=2)
    d.text((bx0 + 44, by0 + 10), pl, fill=(248, 250, 255), font=F_LG)
place(3, 1, t)

# (0,2): Checkout Plaque ("CHECKOUT - PAY HERE")
t = noise_tile((32, 34, 38), amp=6)
d = ImageDraw.Draw(t)
d.rounded_rectangle([24, 36, CELL - 24, CELL - 36], radius=16, fill=(24, 26, 30), outline=(202, 168, 92), width=10)
d.rounded_rectangle([42, 54, CELL - 42, CELL - 54], radius=10, outline=(146, 118, 62), width=3)
d.text((130, 128), "CHECKOUT", fill=(238, 212, 138), font=F_XL)
d.line([(72, 228), (CELL - 72, 228)], fill=(202, 168, 92), width=5)
d.text((112, 258), "PAY AT REGISTER", fill=(215, 222, 232), font=F_LG)
d.text((88, 330), "NITEOWL 24/7 NIGHT SHIFT", fill=(186, 194, 208), font=F_MD)
place(0, 2, t)

# (1,2): Impulse Candy / Gum / Mint Shelf Strips
t = Image.new("RGBA", (CELL, CELL), (28, 30, 36, 255))
d = ImageDraw.Draw(t)
packs = [
    ("MINT", (46, 142, 112)), ("COLA", (164, 38, 42)), ("FUDGE", (102, 62, 38)),
    ("SOUR", (196, 152, 28)), ("BERRY", (112, 48, 132)), ("CHOC", (132, 46, 34)),
    ("GUM", (44, 108, 168)), ("NUTS", (168, 108, 38)),
]
for row_i in range(4):
    ry = 14 + row_i * 124
    for col_i in range(4):
        rx = 14 + col_i * 122
        nm, pcol = packs[(row_i * 4 + col_i) % len(packs)]
        d.rounded_rectangle([rx, ry, rx + 108, ry + 110], radius=6, fill=pcol, outline=(235, 235, 240), width=3)
        d.rectangle([rx + 8, ry + 26, rx + 100, ry + 68], fill=(246, 244, 236))
        d.text((rx + 12, ry + 36), nm, fill=(28, 28, 34), font=F_MD)
        d.text((rx + 28, ry + 82), "$1.29", fill=(255, 236, 140), font=F_SM)
place(1, 2, t)

# (2,2): Smoky Glass Optical Barcode Scanner Laser Window
t = Image.new("RGBA", (CELL, CELL), (12, 14, 18, 255))
d = ImageDraw.Draw(t)
d.rectangle([28, 28, CELL - 28, CELL - 28], fill=(10, 12, 16), outline=(140, 148, 160), width=8)
# Crimson cross-hatch optical laser glow lines inside glass
d.line([(56, 256), (CELL - 56, 256)], fill=(255, 42, 42), width=6)
d.line([(80, 120), (CELL - 80, CELL - 120)], fill=(195, 26, 34), width=4)
d.line([(CELL - 80, 120), (80, CELL - 120)], fill=(195, 26, 34), width=4)
# Subtle glass reflection diagonal
d.polygon([(40, 40), (190, 40), (40, 210)], fill=(42, 52, 66))
place(2, 2, t)

# (3,2): Thermal Receipt Tape + Bag Bundles Texture
t = noise_tile((236, 234, 226), amp=6)
d = ImageDraw.Draw(t)
d.text((84, 34), "NITEOWL #409", fill=(28, 28, 32), font=F_LG)
d.line([(48, 86), (CELL - 48, 86)], fill=(70, 70, 78), width=3)
lines = [
    "DATE: NIGHT SHIFT", "TIME: 03:33 AM", "--------------------------------",
    "01 ENERGY DRINK      $2.79", "02 FLASHLIGHT BAT    $4.49",
    "03 NIGHT SNACK       $1.99", "--------------------------------",
    "SUBTOTAL             $9.27", "TAX                  $0.74",
    "TOTAL               $10.01", "--------------------------------",
    "THANK YOU — STAY SAFE",
]
for i, ln in enumerate(lines):
    d.text((48, 102 + i * 30), ln, fill=(36, 38, 44), font=F_SM)
place(3, 2, t)

# (0,3): Under-Counter Heavy Drop-Safe Faceplate
t = noise_tile((46, 50, 56), amp=9)
d = ImageDraw.Draw(t)
d.rectangle([20, 20, CELL - 20, CELL - 20], outline=(86, 92, 102), width=8)
# Keypad + brass lock dial
d.rectangle([80, 68, 280, 230], fill=(22, 24, 28), outline=(146, 152, 162), width=4)
d.text((98, 84), "TIME-LOCK SAFE", fill=(235, 198, 92), font=F_SM)
for i in range(9):
    gx, gy = i % 3, i // 3
    d.rectangle([104 + gx * 48, 120 + gy * 32, 140 + gx * 48, 144 + gy * 32], fill=(78, 84, 94))
d.ellipse([330, 86, 446, 202], fill=(176, 144, 68), outline=(64, 52, 24), width=5)
d.ellipse([362, 118, 414, 170], fill=(92, 74, 34))
# Drop chute slot
d.rectangle([90, 310, CELL - 90, 368], fill=(14, 16, 18), outline=(156, 162, 172), width=5)
d.text((138, 396), "CASH DROP ONLY", fill=(215, 78, 72), font=F_MD)
place(0, 3, t)

# (1,3): Cash Bills & Brushed Tray
t = noise_tile((72, 112, 76), amp=12)
d = ImageDraw.Draw(t)
for bx in (44, 154, 264, 374):
    d.rectangle([bx, 40, bx + 92, CELL - 40], fill=(88, 134, 90), outline=(44, 72, 46), width=4)
    d.ellipse([bx + 20, 176, bx + 72, 336], fill=(108, 154, 110), outline=(46, 78, 48), width=3)
    d.text((bx + 34, 238), "$", fill=(32, 62, 36), font=F_LG)
place(1, 3, t)

# (2,3): Matte Textured ABS Molded Dark Plastic (printer, scanner shell)
t = noise_tile((30, 33, 38), amp=8)
place(2, 3, t)

# (3,3): Warm LED Glow & Brushed Brass Accent Strip
t = noise_tile((244, 212, 136), amp=10)
d = ImageDraw.Draw(t)
d.rectangle([0, 256, CELL, CELL], fill=(184, 148, 66))
place(3, 3, t)

img.save(OUT_PATH)
print("Saved crisp atlas:", OUT_PATH, os.path.getsize(OUT_PATH))
