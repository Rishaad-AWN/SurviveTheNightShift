"""Paint the 2048x2048 8x8 administrative weapons atlas (admin_guns_atlas.png).

Tiles used by AdminRailgun, AdminMinigun, AdminFreezeRay and AdminGrenadeLauncher.
Row 0 = metals & energy, Row 1 = details & hazard markings, Row 2 = utility surfaces.
Row 0 is the BOTTOM row in Blender UV space, so PIL y = H - (row + 1) * CELL.
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont

random.seed(4096)
W = H = 2048
CELL = 256
img = Image.new("RGBA", (W, H), (24, 26, 30, 255))


def font_or_default(names, size):
    for n in names:
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


fnt_lg = font_or_default(["impact.ttf", "arialbd.ttf"], 44)
fnt_md = font_or_default(["arialbd.ttf", "consolab.ttf"], 26)
fnt_sm = font_or_default(["consolab.ttf", "arial.ttf"], 17)


def clamp(v):
    return max(0, min(255, int(v)))


def noise_tile(base, amp=10, vgrain=False, hgrain=False, streaks=0, streak_sh=-24):
    t = Image.new("RGBA", (CELL, CELL))
    px = t.load()
    r0, g0, b0 = base
    row_off = [random.randint(-amp // 2, amp // 2) for _ in range(CELL)]
    col_off = [random.randint(-amp // 2, amp // 2) for _ in range(CELL)]
    for y in range(CELL):
        ro = row_off[y] if hgrain else 0
        for x in range(CELL):
            co = col_off[x] if vgrain else 0
            n = random.randint(-amp, amp) + ro + co
            px[x, y] = (clamp(r0 + n), clamp(g0 + n), clamp(b0 + n), 255)
    if streaks:
        d = ImageDraw.Draw(t)
        for _ in range(streaks):
            sx = random.randint(0, CELL - 1)
            sy = random.randint(0, CELL - 1)
            d.line([(sx, sy), (sx + random.randint(-3, 3), min(CELL - 1, sy + random.randint(16, 70)))],
                   fill=(clamp(r0 + streak_sh), clamp(g0 + streak_sh), clamp(b0 + streak_sh), 255),
                   width=random.randint(1, 3))
    return t


def place(c, r, tile):
    img.paste(tile, (c * CELL, H - (r + 1) * CELL))


# ================= ROW 0 — METALS & ENERGY =================
# 0 Blued gunmetal: deep blue-black, fine vertical draw marks
t = noise_tile((38, 42, 50), amp=9, vgrain=True, streaks=38)
d = ImageDraw.Draw(t)
for _ in range(150):
    x = random.randint(0, CELL - 1)
    d.line([(x, random.randint(0, 120)), (x + random.randint(-2, 2), random.randint(130, 255))],
           fill=(52, 57, 67, 255), width=1)
place(0, 0, t)

# 1 Brushed steel: mid grey with tight horizontal brushing
t = noise_tile((118, 122, 130), amp=13, hgrain=True, streaks=70)
place(1, 0, t)

# 2 Black polymer: near black with molded stipple
t = noise_tile((30, 31, 34), amp=7)
d = ImageDraw.Draw(t)
for _ in range(1400):
    x, y = random.randint(0, CELL - 1), random.randint(0, CELL - 1)
    s = random.randint(1, 2)
    d.rectangle([x, y, x + s, y + s], fill=(44, 46, 51, 255))
place(2, 0, t)

# 3 Brass trim: warm aged brass
t = noise_tile((168, 132, 62), amp=12, streaks=30)
place(3, 0, t)

# 4 Polished chrome: bright with soft vertical bands
t = Image.new("RGBA", (CELL, CELL))
px = t.load()
for y in range(CELL):
    band = 0.5 + 0.5 * math.sin(y / CELL * math.pi * 3.1 + 0.6)
    v = 168 + band * 62
    for x in range(CELL):
        n = random.randint(-5, 5)
        px[x, y] = (clamp(v + 10 + n), clamp(v + 12 + n), clamp(v + 18 + n), 255)
place(4, 0, t)

# 5 Copper coil: wound copper with ring shading
t = noise_tile((172, 92, 44), amp=10)
d = ImageDraw.Draw(t)
for y in range(0, CELL, 16):
    d.rectangle([0, y, CELL - 1, y + 9], fill=(196, 112, 58, 255))
    d.line([(0, y + 10), (CELL - 1, y + 10)], fill=(96, 44, 18, 255), width=2)
    d.line([(0, y), (CELL - 1, y)], fill=(226, 152, 92, 255), width=1)
place(5, 0, t)

# 6 Energy core: cyan plasma with bright radial bloom
t = Image.new("RGBA", (CELL, CELL))
px = t.load()
for y in range(CELL):
    for x in range(CELL):
        dx, dy = (x - 128) / 128.0, (y - 128) / 128.0
        dist = min(1.0, math.sqrt(dx * dx + dy * dy))
        core = (1.0 - dist) ** 2
        n = random.randint(-10, 10)
        px[x, y] = (clamp(60 + core * 150 + n), clamp(190 + core * 60 + n), clamp(220 + core * 35 + n), 255)
d = ImageDraw.Draw(t)
for _ in range(26):
    a = random.uniform(0, math.tau)
    r0 = random.uniform(20, 60)
    r1 = random.uniform(90, 128)
    d.line([(128 + math.cos(a) * r0, 128 + math.sin(a) * r0),
            (128 + math.cos(a) * r1, 128 + math.sin(a) * r1)],
           fill=(220, 250, 255, 255), width=random.randint(1, 2))
place(6, 0, t)

# 7 Safety orange: matte hazard orange
t = noise_tile((204, 104, 24), amp=11, streaks=22)
place(7, 0, t)

# ================= ROW 1 — DETAILS & HAZARD =================
# 0 Rubber grip: charcoal with diagonal checkering
t = noise_tile((36, 36, 40), amp=6)
d = ImageDraw.Draw(t)
for i in range(-CELL, CELL * 2, 14):
    d.line([(i, 0), (i + CELL, CELL)], fill=(24, 24, 27, 255), width=3)
    d.line([(i + 4, 0), (i + CELL + 4, CELL)], fill=(58, 58, 64, 255), width=1)
place(0, 1, t)

# 1 Walnut wood: warm grain
t = noise_tile((104, 68, 38), amp=10, hgrain=True)
d = ImageDraw.Draw(t)
for _ in range(28):
    y = random.randint(0, CELL - 1)
    d.line([(0, y), (CELL, y + random.randint(-6, 6))],
           fill=(clamp(74 + random.randint(-12, 12)), clamp(46 + random.randint(-10, 10)), clamp(24 + random.randint(-8, 8)), 255),
           width=random.randint(1, 4))
place(1, 1, t)

# 2 DANGER plate
t = noise_tile((150, 34, 30), amp=8)
d = ImageDraw.Draw(t)
d.rectangle([8, 8, CELL - 9, CELL - 9], outline=(238, 226, 214, 255), width=5)
d.rectangle([22, 22, CELL - 23, CELL - 23], outline=(238, 226, 214, 255), width=2)
d.text((CELL // 2, 96), "DANGER", font=fnt_lg, fill=(248, 240, 232, 255), anchor="mm")
d.text((CELL // 2, 150), "HIGH VOLTAGE", font=fnt_sm, fill=(240, 224, 210, 255), anchor="mm")
d.text((CELL // 2, 184), "AUTHORIZED ONLY", font=fnt_sm, fill=(240, 224, 210, 255), anchor="mm")
place(2, 1, t)

# 3 Cryo alloy: pale blue-white metal with frost bloom
t = noise_tile((176, 202, 214), amp=9, vgrain=True)
d = ImageDraw.Draw(t)
for _ in range(60):
    x, y = random.randint(0, CELL - 1), random.randint(0, CELL - 1)
    d.ellipse([x, y, x + random.randint(6, 26), y + random.randint(6, 26)],
              fill=(216, 238, 245, 200))
place(3, 1, t)

# 4 Ice crystal: faceted translucent blue
t = Image.new("RGBA", (CELL, CELL), (26, 44, 60, 255))
d = ImageDraw.Draw(t)
for _ in range(40):
    cx, cy = random.randint(0, CELL), random.randint(0, CELL)
    pts = [(cx + math.cos(a) * random.uniform(14, 54), cy + math.sin(a) * random.uniform(14, 54))
           for a in [i * math.tau / random.randint(4, 6) for i in range(random.randint(4, 6))]]
    shade = random.choice([(96, 168, 210), (140, 206, 236), (66, 122, 164), (188, 232, 250)])
    d.polygon(pts, fill=shade + (235,), outline=(222, 244, 255, 255))
place(4, 1, t)

# 5 Olive drab: military green with light wear
t = noise_tile((92, 98, 58), amp=10, streaks=26)
place(5, 1, t)

# 6 Hazard stripes: yellow/black diagonal
t = Image.new("RGBA", (CELL, CELL), (214, 176, 30, 255))
d = ImageDraw.Draw(t)
for i in range(-CELL, CELL * 2, 64):
    d.polygon([(i, 0), (i + 32, 0), (i + 32 - CELL, CELL), (i - CELL, CELL)], fill=(26, 24, 20, 255))
for _ in range(180):
    x, y = random.randint(0, CELL - 1), random.randint(0, CELL - 1)
    d.point((x, y), fill=(120, 96, 20, 255))
place(6, 1, t)

# 7 Heat-scorched steel: dark metal with blue/orange temper
t = noise_tile((62, 60, 64), amp=12, streaks=44)
d = ImageDraw.Draw(t)
for _ in range(50):
    x, y = random.randint(0, CELL - 1), random.randint(0, CELL - 1)
    r = random.randint(10, 46)
    d.ellipse([x, y, x + r, y + r], fill=(88, 68, 96, 90))
    d.ellipse([x - 4, y - 4, x + r - 4, y + r - 4], fill=(128, 84, 48, 70))
place(7, 1, t)

# ================= ROW 2 — UTILITY =================
# 0 Ammo belt: brass cartridges in a dark link strip
t = noise_tile((48, 44, 40), amp=8)
d = ImageDraw.Draw(t)
for x in range(6, CELL, 34):
    d.rounded_rectangle([x, 26, x + 20, CELL - 26], radius=6, fill=(196, 152, 66, 255), outline=(126, 94, 36, 255))
    d.rectangle([x + 2, 20, x + 18, 34], fill=(212, 172, 88, 255))
    d.rectangle([x, 96, x + 20, 100], fill=(150, 112, 44, 255))
place(0, 2, t)

# 1 Powered lens: dark glass with green scan glow
t = Image.new("RGBA", (CELL, CELL), (12, 22, 18, 255))
d = ImageDraw.Draw(t)
d.ellipse([24, 24, CELL - 24, CELL - 24], fill=(18, 54, 38, 255), outline=(96, 226, 150, 255), width=4)
d.ellipse([58, 58, CELL - 58, CELL - 58], fill=(120, 250, 178, 255))
d.ellipse([92, 92, CELL - 92, CELL - 92], fill=(214, 255, 236, 255))
for y in range(0, CELL, 6):
    d.line([(0, y), (CELL, y)], fill=(30, 92, 64, 60), width=1)
place(1, 2, t)

# 2 Vent grille: dark slatted metal
t = noise_tile((52, 54, 58), amp=8)
d = ImageDraw.Draw(t)
for y in range(10, CELL - 6, 18):
    d.rectangle([10, y, CELL - 11, y + 9], fill=(18, 19, 22, 255))
    d.line([(10, y + 10), (CELL - 11, y + 10)], fill=(92, 96, 102, 255), width=1)
place(2, 2, t)

# 3 Riveted panel: grey armour plate with seams
t = noise_tile((96, 98, 102), amp=9)
d = ImageDraw.Draw(t)
d.line([(0, 128), (CELL, 128)], fill=(52, 54, 58, 255), width=4)
d.line([(128, 0), (128, 128)], fill=(52, 54, 58, 255), width=3)
for pos in [(18, 18), (238, 18), (18, 238), (238, 238), (128, 18), (128, 238)]:
    d.ellipse([pos[0] - 7, pos[1] - 7, pos[0] + 7, pos[1] + 7], fill=(146, 150, 156, 255), outline=(44, 46, 50, 255), width=2)
place(3, 2, t)

# 4 Rust patina: corroded iron
t = noise_tile((104, 72, 52), amp=14)
d = ImageDraw.Draw(t)
for _ in range(90):
    x, y = random.randint(0, CELL - 1), random.randint(0, CELL - 1)
    r = random.randint(4, 30)
    d.ellipse([x, y, x + r, y + r], fill=(clamp(148 + random.randint(-24, 24)), clamp(84 + random.randint(-20, 20)), clamp(44 + random.randint(-16, 16)), 210))
place(4, 2, t)

# 5 Stencil: "NITEO WL" on dark plate
t = noise_tile((44, 46, 50), amp=8)
d = ImageDraw.Draw(t)
d.text((CELL // 2, 96), "NITEO WL", font=fnt_md, fill=(196, 198, 202, 255), anchor="mm")
d.text((CELL // 2, 140), "MK-IV", font=fnt_sm, fill=(150, 152, 158, 255), anchor="mm")
d.text((CELL // 2, 172), "SEC-07", font=fnt_sm, fill=(120, 122, 128, 255), anchor="mm")
place(5, 2, t)

# 6 Nozzle bore: dark concentric rings
t = Image.new("RGBA", (CELL, CELL), (18, 19, 22, 255))
d = ImageDraw.Draw(t)
for i, r in enumerate(range(120, 8, -14)):
    shade = 40 + i * 12
    d.ellipse([128 - r, 128 - r, 128 + r, 128 + r], outline=(clamp(shade), clamp(shade + 2), clamp(shade + 6), 255), width=9)
d.ellipse([110, 110, 146, 146], fill=(8, 8, 10, 255))
place(6, 2, t)

# 7 Warning lamp: dark housing with red LED
t = noise_tile((38, 38, 42), amp=8)
d = ImageDraw.Draw(t)
d.rounded_rectangle([44, 44, CELL - 44, CELL - 44], radius=26, fill=(24, 18, 18, 255), outline=(74, 72, 76, 255), width=4)
d.ellipse([88, 88, CELL - 88, CELL - 88], fill=(224, 40, 34, 255))
d.ellipse([104, 104, 140, 140], fill=(255, 156, 148, 255))
place(7, 2, t)

OUT = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
path = os.path.join(OUT, "admin_guns_atlas.png")
img.convert("RGB").save(path, quality=95)
print("WROTE", path, img.size)
