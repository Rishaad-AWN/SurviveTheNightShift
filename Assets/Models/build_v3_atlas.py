"""Paint crisp 2048x2048 8x8 tile atlas (overhaul_v3_atlas.png) for BackroomEntity, DigitalClock, AdminShotgun, and AdminRevolver."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont

random.seed(333)
W, H = 2048, 2048
CELL = 256
PAD = 6

img = Image.new("RGBA", (W, H), (28, 30, 34, 255))

def font_or_default(names, size):
    for n in names:
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

fnt_lg = font_or_default(["impact.ttf", "arialbd.ttf"], 34)
fnt_md = font_or_default(["arialbd.ttf", "consolab.ttf"], 22)
fnt_sm = font_or_default(["consolab.ttf", "arial.ttf"], 15)

def clamp(v):
    return max(0, min(255, int(v)))

def make_noise(w, h, base_rgb, amp=12, vgrain=False, hgrain=False, streaks=0):
    t = Image.new("RGBA", (w, h))
    px = t.load()
    r0, g0, b0 = base_rgb
    row_offs = [random.randint(-amp//2, amp//2) for _ in range(h)]
    col_offs = [random.randint(-amp//2, amp//2) for _ in range(w)]
    for y in range(h):
        ro = row_offs[y] if hgrain else 0
        for x in range(w):
            co = col_offs[x] if vgrain else 0
            n = random.randint(-amp, amp) + ro + co
            px[x, y] = (clamp(r0 + n), clamp(g0 + n), clamp(b0 + n), 255)
    if streaks > 0:
        d = ImageDraw.Draw(t)
        for _ in range(streaks):
            sx = random.randint(0, w - 1)
            sy = random.randint(0, h - 1)
            leny = random.randint(12, 60)
            sh = random.randint(-28, -8)
            d.line([(sx, sy), (sx + random.randint(-4, 4), min(h - 1, sy + leny))],
                   fill=(clamp(r0 + sh), clamp(g0 + sh), clamp(b0 + sh), 255), width=random.randint(1, 3))
    return t

def place_cell(c, r, tile):
    # row 0 is BOTTOM in Blender UV, so PIL top-left Y = H - (r + 1) * CELL
    x0 = c * CELL
    y0 = H - (r + 1) * CELL
    img.paste(tile, (x0, y0))

# ---- Row 7 (BackroomEntity Horror Palette) ----
# (0,7): Pale desiccated ochre/ash flesh with bruised dark crevices & veins
t = make_noise(CELL, CELL, (172, 158, 134), amp=16, streaks=45)
d = ImageDraw.Draw(t)
for _ in range(28):
    vx, vy = random.randint(10, 245), random.randint(10, 245)
    pts = [(vx, vy)]
    for _ in range(4):
        vx += random.randint(-28, 28)
        vy += random.randint(-28, 28)
        pts.append((vx, vy))
    d.line(pts, fill=(96, 74, 72, 255), width=2)
place_cell(0, 7, t)

# (1,7): Gaunt Horror Skull Face (sunken black sockets, nasal slit, cracked bone & grime creases)
t = make_noise(CELL, CELL, (172, 156, 132), amp=16, streaks=45)
d = ImageDraw.Draw(t)
# weathered grime & bone cracks across forehead and cheeks
for _ in range(14):
    cx, cy = random.randint(24, 232), random.randint(12, 165)
    d.line([(cx, cy), (cx + random.randint(-26, 26), cy + random.randint(12, 34))], fill=(72, 54, 48), width=2)
# deep sunken hollowed eye sockets
d.ellipse([20, 48, 116, 138], fill=(34, 26, 26))
d.ellipse([140, 48, 236, 138], fill=(34, 26, 26))
d.ellipse([36, 64, 102, 124], fill=(8, 6, 8))
d.ellipse([154, 64, 220, 124], fill=(8, 6, 8))
# eerie asymmetrical pinprick horror pupils
d.ellipse([65, 88, 75, 98], fill=(245, 204, 128))
d.ellipse([181, 89, 191, 99], fill=(245, 204, 128))
# split nasal cavity & deep zygomatic cheek hollows
d.polygon([(128, 114), (112, 156), (144, 156)], fill=(14, 10, 10))
d.polygon([(20, 138), (82, 174), (24, 184)], fill=(54, 42, 38))
d.polygon([(236, 138), (174, 174), (232, 184)], fill=(54, 42, 38))
d.line([(18, 42), (128, 56), (238, 42)], fill=(64, 48, 42), width=5)
# wide gaping upper jaw cavity + stained needle fangs
d.rectangle([42, 182, 214, 240], fill=(12, 6, 8))
for tx in range(48, 210, 15):
    d.polygon([(tx, 182), (tx + 11, 182), (tx + 5, 220)], fill=(214, 198, 160))
place_cell(1, 7, t)

# (2,7): Exposed Ribcage & Torn Flesh/Spine
t = make_noise(CELL, CELL, (88, 30, 28), amp=16, streaks=40)
d = ImageDraw.Draw(t)
d.rectangle([114, 8, 142, 248], fill=(185, 172, 146), outline=(72, 46, 40), width=2)
for ry in range(28, 224, 34):
    d.arc([24, ry, 122, ry + 28], start=170, end=355, fill=(196, 184, 156), width=10)
    d.arc([134, ry, 232, ry + 28], start=185, end=10, fill=(196, 184, 156), width=10)
place_cell(2, 7, t)

# (3,7): Torn Dirty Warehouse Jumpsuit (greasy dark olive-slate canvas)
t = make_noise(CELL, CELL, (54, 58, 48), amp=14, vgrain=True, hgrain=True, streaks=60)
d = ImageDraw.Draw(t)
for y in range(24, 248, 64):
    d.line([(12, y), (244, y)], fill=(38, 42, 34), width=3)
d.rectangle([28, 28, 116, 64], fill=(180, 174, 152), outline=(42, 40, 34), width=2)
d.text((72, 46), "MAINT", fill=(32, 34, 30), font=fnt_sm, anchor="mm")
place_cell(3, 7, t)

# (4,7): Frayed Hazard Caution Tape / Webbing Strap
t = make_noise(CELL, CELL, (190, 142, 24), amp=15, streaks=25)
d = ImageDraw.Draw(t)
for off in range(-256, 512, 56):
    d.polygon([(off, 256), (off + 28, 256), (off + 284, 0), (off + 256, 0)], fill=(26, 26, 28))
place_cell(4, 7, t)

# (5,7): Dark Bone-Metal Claw Gradient
t = make_noise(CELL, CELL, (68, 56, 50), amp=12, vgrain=True)
d = ImageDraw.Draw(t)
d.rectangle([0, 0, 256, 110], fill=(32, 26, 26))
place_cell(5, 7, t)

# (6,7): Hinged Lower Jaw / Serrated Lower Teeth & Dried Ichor
t = make_noise(CELL, CELL, (150, 134, 112), amp=14, streaks=30)
d = ImageDraw.Draw(t)
d.rectangle([32, 16, 224, 108], fill=(20, 10, 12))
for tx in range(42, 214, 18):
    d.polygon([(tx, 108), (tx + 14, 108), (tx + 7, 56)], fill=(212, 196, 156))
place_cell(6, 7, t)

# (7,7): Matted Black Tendon / Hair
place_cell(7, 7, make_noise(CELL, CELL, (22, 21, 23), amp=8, vgrain=True, streaks=70))

# ---- Row 5 (DigitalClock Retro Housing Palette) ----
# (0,5): Matte Charcoal Retro Casing
t = make_noise(CELL, CELL, (44, 46, 50), amp=8)
d = ImageDraw.Draw(t)
d.rectangle([6, 6, 250, 250], outline=(30, 32, 35), width=4)
place_cell(0, 5, t)

# (1,5): Warm Pewter/Cream Retro Panel + Side Louver Vents
t = make_noise(CELL, CELL, (164, 158, 142), amp=7)
d = ImageDraw.Draw(t)
for vy in range(36, 220, 24):
    d.rectangle([24, vy, 232, vy + 10], fill=(38, 40, 44))
    d.rectangle([24, vy + 10, 232, vy + 13], fill=(195, 190, 176))
place_cell(1, 5, t)

# (2,5): Front Smoked Acrylic Bezel & Markings (inside frame stays dark smoked acrylic for crisp SurfaceGui LED)
t = Image.new("RGBA", (CELL, CELL), (28, 30, 34, 255))
d = ImageDraw.Draw(t)
d.rectangle([10, 10, 246, 246], outline=(190, 184, 168), width=5)
d.rectangle([22, 46, 234, 212], fill=(10, 12, 14), outline=(92, 96, 102), width=3)
d.text((128, 28), "NITEOWL QUARTZ CHRONO", fill=(212, 206, 188), font=fnt_sm, anchor="mm")
d.text((64, 228), "SET", fill=(180, 186, 192), font=fnt_sm, anchor="mm")
d.text((128, 228), "24H / NIGHT", fill=(224, 152, 48), font=fnt_sm, anchor="mm")
d.text((196, 228), "ALARM", fill=(210, 68, 60), font=fnt_sm, anchor="mm")
place_cell(2, 5, t)

# (3,5): Brushed Chrome / Silver Metallic Snooze Bar
place_cell(3, 5, make_noise(CELL, CELL, (194, 200, 208), amp=10, hgrain=True))

# (4,5): Deep Amber-Red Button / LED Plastic
place_cell(4, 5, make_noise(CELL, CELL, (186, 44, 38), amp=8))

# (5,5): Rear Label Plate + Coiled Rubber
t = make_noise(CELL, CELL, (38, 40, 44), amp=6)
d = ImageDraw.Draw(t)
d.rectangle([22, 44, 234, 212], fill=(218, 212, 198), outline=(22, 22, 24), width=3)
d.rectangle([22, 44, 234, 84], fill=(158, 36, 30))
d.text((128, 64), "NITEOWL ELECTRONICS", fill=(246, 242, 234), font=fnt_sm, anchor="mm")
d.text((128, 118), "MODEL NS-1994", fill=(24, 24, 24), font=fnt_md, anchor="mm")
d.text((128, 152), "AC 120V ~ 60Hz 4W", fill=(46, 46, 46), font=fnt_sm, anchor="mm")
d.text((128, 184), "DO NOT UNPLUG ON SHIFT", fill=(168, 32, 28), font=fnt_sm, anchor="mm")
place_cell(5, 5, t)

# (6,5): Dark Matte Rubber Foot / Cord
place_cell(6, 5, make_noise(CELL, CELL, (20, 21, 24), amp=5))

# ---- Row 3 (AdminShotgun & AdminRevolver Weapons Palette) ----
# (0,3): Dark Tactical Parkerized Gunmetal
place_cell(0, 3, make_noise(CELL, CELL, (46, 50, 56), amp=9, hgrain=True))

# (1,3): Oiled Mahogany Shotgun Stock & Pump Woodgrain
t = make_noise(CELL, CELL, (108, 56, 30), amp=14, hgrain=True)
d = ImageDraw.Draw(t)
for y in range(8, 252, 18):
    d.line([(0, y), (256, y + random.randint(-4, 4))], fill=(72, 34, 16), width=3)
place_cell(1, 3, t)

# (2,3): Checkered Walnut Revolver Grip
t = make_noise(CELL, CELL, (86, 46, 26), amp=10)
d = ImageDraw.Draw(t)
for off in range(-256, 512, 16):
    d.line([(off, 0), (off + 256, 256)], fill=(54, 26, 14), width=2)
    d.line([(off + 256, 0), (off, 256)], fill=(54, 26, 14), width=2)
place_cell(2, 3, t)

# (3,3): Brushed Machined Stainless Steel / Chrome (Revolver Barrel/Cylinder/Bolt)
place_cell(3, 3, make_noise(CELL, CELL, (176, 182, 190), amp=11, hgrain=True))

# (4,3): Perforated Barrel Heat Shroud
t = make_noise(CELL, CELL, (40, 44, 50), amp=8)
d = ImageDraw.Draw(t)
for gy in range(28, 236, 44):
    for gx in range(28, 236, 44):
        d.ellipse([gx - 12, gy - 12, gx + 12, gy + 12], fill=(16, 18, 20), outline=(72, 78, 86), width=2)
place_cell(4, 3, t)

# (5,3): Brass Shell Rim / Bead Sight & Fiber-Optic Red Tip
t = make_noise(CELL, CELL, (206, 168, 58), amp=8)
d = ImageDraw.Draw(t)
d.rectangle([128, 0, 256, 256], fill=(235, 62, 24))
place_cell(5, 3, t)

# ---- Row 1 (Clean Utility Solids) ----
place_cell(0, 1, make_noise(CELL, CELL, (74, 78, 86), amp=8))    # Gunmetal Medium
place_cell(1, 1, make_noise(CELL, CELL, (240, 236, 224), amp=5)) # Bone Ivory
place_cell(2, 1, make_noise(CELL, CELL, (255, 192, 64), amp=6))  # Amber Glow Eye
place_cell(3, 1, make_noise(CELL, CELL, (18, 18, 22), amp=4))    # Deep Black

out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overhaul_v3_atlas.png")
img.save(out_path)
print("Saved", out_path)
