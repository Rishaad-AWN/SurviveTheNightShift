"""Paint crisp, bleed-free 1024x1024 industrial atlas for BlastDoor, SpareFuse, FuseCabinet."""
import os, random
from PIL import Image, ImageDraw, ImageFont

random.seed(7)
W, H = 1024, 1024
img = Image.new("RGBA", (W, H), (44, 47, 52, 255))

def make_noise_tile(w, h, base_rgb, amp=10, vertical_grain=False):
    tile = Image.new("RGBA", (w, h))
    px = tile.load()
    r0, g0, b0 = base_rgb
    for y in range(h):
        row_shift = random.randint(-amp//2, amp//2) if vertical_grain else 0
        dy = y / max(1, h - 1)
        g_mul = 1.0 - 0.12 * dy
        for x in range(w):
            n = random.randint(-amp, amp) + row_shift
            r = max(0, min(255, int((r0 + n) * g_mul)))
            g = max(0, min(255, int((g0 + n) * g_mul)))
            b = max(0, min(255, int((b0 + n) * g_mul)))
            px[x, y] = (r, g, b, 255)
    return tile

try:
    fnt_lg = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 24)
    fnt_sm = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
except Exception:
    fnt_lg = ImageFont.load_default()
    fnt_sm = ImageFont.load_default()

# Tile 1 (0,0)-(512,256): Dark Charcoal Industrial Steel Frame
t1 = make_noise_tile(512, 256, (52, 56, 62), amp=9, vertical_grain=True)
d1 = ImageDraw.Draw(t1)
d1.rectangle([8, 8, 504, 248], outline=(34, 37, 42), width=4)
d1.rectangle([12, 12, 500, 244], outline=(78, 84, 92), width=2)
for bx in range(28, 500, 48):
    for by in (24, 232):
        d1.ellipse([bx-5, by-5, bx+5, by+5], fill=(88, 94, 102), outline=(28, 30, 34))
img.paste(t1, (0, 0))

# Tile 2 (0,256)-(512,512): Lighter Gunmetal Ribbed Armor Plate
t2 = make_noise_tile(512, 256, (74, 80, 88), amp=10, vertical_grain=True)
d2 = ImageDraw.Draw(t2)
for ry in range(24, 240, 44):
    d2.rectangle([16, ry, 496, ry+10], fill=(96, 103, 114))
    d2.rectangle([16, ry+10, 496, ry+16], fill=(40, 44, 50))
d2.rectangle([6, 6, 506, 250], outline=(36, 40, 44), width=5)
img.paste(t2, (0, 256))

# Tile 3 (512,0)-(768,256): Clipped Diagonal Safety Yellow/Black Hazard Stripes
t3 = make_noise_tile(256, 256, (226, 170, 22), amp=11)
d3 = ImageDraw.Draw(t3)
for off in range(-256, 512, 48):
    d3.polygon([(off, 256), (off + 24, 256), (off + 280, 0), (off + 256, 0)], fill=(28, 30, 33))
px3 = t3.load()
for y in range(256):
    for x in range(256):
        if random.random() < 0.08:
            r, g, b, _ = px3[x, y]
            d = random.randint(-26, 10)
            px3[x, y] = (max(0,min(255,r+d)), max(0,min(255,g+d)), max(0,min(255,b+d)), 255)
img.paste(t3, (512, 0))

# Tile 4 (768,0)-(1024,256): Stenciled Cabinet & Blast Door Signs
t4 = make_noise_tile(256, 256, (38, 42, 46), amp=7)
d4 = ImageDraw.Draw(t4)
d4.rectangle([8, 10, 248, 118], fill=(138, 32, 28), outline=(228, 185, 42), width=4)
d4.text((128, 46), "EMERGENCY", fill=(246, 240, 224), font=fnt_lg, anchor="mm")
d4.text((128, 84), "SPARE FUSES", fill=(250, 214, 72), font=fnt_lg, anchor="mm")
d4.rectangle([8, 136, 248, 246], fill=(32, 36, 40), outline=(185, 145, 32), width=3)
d4.text((128, 168), "BLAST DOOR", fill=(240, 200, 60), font=fnt_lg, anchor="mm")
d4.text((128, 206), "HYDRAULIC SEAL", fill=(210, 220, 215), font=fnt_sm, anchor="mm")
img.paste(t4, (768, 0))

# Fill middle right empty space cleanly (512..1024, 256..512): Solid Matte Dark Armor Trim
img.paste(make_noise_tile(512, 256, (44, 48, 54), amp=6), (512, 256))

# Bottom Left 4x256: Ceramic Core, Brushed Copper, Brass Blades, Crimson Beacon
t_cer = make_noise_tile(256, 256, (218, 210, 192), amp=6)
d_cer = ImageDraw.Draw(t_cer)
d_cer.rectangle([0, 98, 256, 158], fill=(165, 38, 30))
d_cer.text((128, 128), "60A HV", fill=(245, 240, 225), font=fnt_lg, anchor="mm")
img.paste(t_cer, (0, 512))

img.paste(make_noise_tile(256, 256, (196, 118, 58), amp=11, vertical_grain=True), (256, 512))
img.paste(make_noise_tile(256, 256, (212, 178, 72), amp=8), (0, 768))
img.paste(make_noise_tile(256, 256, (165, 34, 28), amp=10), (256, 768))

# Bottom Right 4x256: Frosted Glass (clipped!), Rubber Gasket, Amber LED, Slate Shelf
t_gl = make_noise_tile(256, 256, (54, 72, 78), amp=6)
d_gl = ImageDraw.Draw(t_gl)
for sx in range(28, 248, 46):
    d_gl.line([(sx, 12), (sx-40, 244)], fill=(88, 115, 122), width=4)
img.paste(t_gl, (512, 512))
img.paste(make_noise_tile(256, 256, (24, 25, 28), amp=5), (768, 512))
img.paste(make_noise_tile(256, 256, (242, 172, 40), amp=8), (512, 768))
img.paste(make_noise_tile(256, 256, (64, 68, 74), amp=7), (768, 768))

out_path = os.path.join(os.path.dirname(__file__), "blast_fuse_atlas.png")
img.save(out_path)
print("Saved crisp atlas:", out_path)
