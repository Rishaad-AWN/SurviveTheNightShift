"""3:33 v8 (Blender): raincoat + deep hood with a pale gaunt face, too-wide thin smile, pale hands, bare shins/feet.
Run inside Blender: exec(open(path).read()). Uses helpers from text block nso_monster_v8. Roblox rig space, Left = -x."""
import bpy, math, random, bmesh
from mathutils import Vector, noise
ns = {}; exec(bpy.data.texts["nso_monster_v8"].as_string(), ns)
skin, deform, gauss, join, ellipsoid, coll, remesh, decimate, tris, R2B, B2R, smooth = (ns[k] for k in (
    "skin", "deform", "gauss", "join", "ellipsoid", "coll", "remesh", "decimate", "tris", "R2B", "B2R", "smooth"))
C = coll("V8_M333")
for o in list(C.objects): bpy.data.objects.remove(o)
random.seed(33)


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


# ---------- coat (torso part): shoulders -> flared hem just below the knee, collar up ----------
P = [(0, 1.95, 0.0, .9, .66), (0, 3.0, 0.0, .8, .58), (0, 4.3, 0.0, .7, .5), (0, 5.6, -0.03, .6, .44),
     (0, 6.6, -0.08, .58, .4), (0, 7.4, -0.15, .36, .32), (0, 8.2, -0.25, .3, .3),
     (-0.6, 6.85, -0.12, .3, .28), (-1.0, 6.75, -0.15, .26, .26), (0.6, 6.85, -0.12, .3, .28), (1.0, 6.75, -0.15, .26, .26)]
E = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 7), (7, 8), (4, 9), (9, 10)]
coat = skin("M333_Torso", P, E, C, 2)
remesh(coat, 0.03)


def coat_fn(p, n):
    x, y, z = p; d = 0.0
    a = math.atan2(x, z)
    hem = ss(4.5, 2.0, y)
    d += hem * 0.06 * math.sin(a * 7 + noise.noise(Vector((x, y * 0.3, z))) * 2.5)        # long vertical folds
    d += 0.02 * noise.noise(Vector((x * 3, y * 3, z * 3)))                                     # crumpled cloth
    d -= 0.05 * gauss((abs(x), y, z), (0.32, 5.0, -0.42), 0.25)                               # belt pinch
    if z < -0.2 and abs(x) < 0.04: d -= 0.03 * ss(2.0, 2.2, y) * ss(7.3, 7.1, y)             # front opening seam
    d += 0.06 * gauss(p, (0, 7.6, 0.22), 0.25)                                               # collar up at the back
    return d


deform(coat, coat_fn); decimate(coat, 14000)

# ---------- hood + face ----------
hood = ellipsoid("M333_hood", (0, 8.62, -0.18), (0.56, 0.84, 0.62), C, sub=5)


def hood_fn(p, n):
    x, y, z = p
    if z < -0.2:
        opening = (1 - ss(0.3, 0.44, abs(x))) * ss(7.9, 8.1, y) * (1 - ss(9.1, 9.28, y))
        return -0.62 * opening * ss(-0.2, -0.55, z)
    return 0.02 * noise.noise(Vector((x * 4, y * 4, z * 4)))


deform(hood, hood_fn)
face = ellipsoid("M333_face", (0, 8.55, -0.42), (0.27, 0.5, 0.3), C, sub=6)


def face_fn(p, n):
    x, y, z = p; ax = abs(x); d = 0.0
    for sx in (-1, 1):
        d -= 0.14 * gauss(p, (0.11 * sx, 8.75, -0.7), 0.07)     # small deep eye pits, set too close
        d += 0.03 * gauss(p, (0.2 * sx, 8.55, -0.6), 0.08)      # cheekbone
        d -= 0.07 * gauss(p, (0.19 * sx, 8.35, -0.6), 0.1)      # hollow cheek
    d += 0.04 * math.exp(-(x / 0.03) ** 2) * ss(8.72, 8.62, y) * ss(8.45, 8.52, y) * (1 if z < -0.5 else 0)  # thin nose
    sm = 8.28 + 0.9 * x * x                                     # the smile: a thin crease reaching round to the ears
    if z < -0.25: d -= 0.05 * math.exp(-((y - sm) / 0.018) ** 2) * (1 - ss(0.25, 0.3, ax))
    return d


deform(face, face_fn); decimate(face, 7000)
head = join([hood, face], "M333_Head"); decimate(head, 12000)
jaw = ellipsoid("M333_Jaw", (0, 8.12, -0.5), (0.15, 0.1, 0.17), C, sub=5)
deform(jaw, lambda p, n: 0.02 * gauss(p, (0, 8.04, -0.66), 0.06))
decimate(jaw, 2000)

out = [coat, head, jaw]
for side, sx in (("Left", -1), ("Right", 1)):
    X = lambda v: v * sx
    ua = skin(f"M333_{side}UpperArm", [(X(1.0), 6.95, -.15, .26, .25), (X(1.04), 6.0, -.16, .24, .23), (X(1.08), 5.1, -.17, .23, .22),
                                        (X(1.1), 4.8, -.17, .22, .21)], None, C, 3)
    deform(ua, lambda p, n: 0.012 * math.sin(p[1] * 9 + math.atan2(p[0], p[2]) * 3))
    # sleeve to the wrist, then a pale long hand with thin fingers
    lp = [(X(1.1), 5.05, -.17, .23, .22), (X(1.1), 4.2, -.2, .22, .21), (X(1.1), 3.2, -.25, .24, .23), (X(1.1), 2.75, -.28, .25, .24),
          (X(1.1), 2.7, -.28, .07, .07), (X(1.1), 2.45, -.3, .06, .12), (X(1.1), 2.2, -.32, .045, .14)]
    le = [(i, i + 1) for i in range(6)]
    for k, fz in enumerate((-0.11, -0.04, 0.03, 0.1)):
        L = (0.95, 1.1, 1.05, 0.85)[k]; base = len(lp); z0 = -0.32 + fz
        for j, (f, r) in enumerate(((0, .03), (0.33, .033), (0.6, .026), (0.85, .026), (1.0, .012))):
            curl = f * f * 0.1
            lp.append((X(1.1 - curl * 0.5), 2.12 - f * L, z0 - curl * 0.7, r, r)); le.append((6 if j == 0 else base + j - 1, base + j))
    base = len(lp)
    for j, (dx, dy, dz, r) in enumerate(((0.04, 2.4, -0.42, .035), (0.07, 2.15, -0.52, .028), (0.08, 1.95, -0.57, .014))):
        lp.append((X(1.1 - dx), dy, dz, r, r)); le.append((5 if j == 0 else base + j - 1, base + j))
    la = skin(f"M333_{side}LowerArm", lp, le, C, 2)
    ul = skin(f"M333_{side}UpperLeg", [(X(.48), 4.4, -.02, .2, .2), (X(.48), 3.4, -.02, .17, .17), (X(.48), 2.4, -.04, .14, .14),
                                        (X(.48), 2.15, -.04, .13, .13)], None, C, 3)
    lp2 = [(X(.48), 2.3, -.04, .13, .13), (X(.48), 1.8, -.03, .1, .11), (X(.48), 1.0, .0, .065, .07), (X(.48), .35, .02, .055, .06),
           (X(.48), .12, .05, .07, .06), (X(.48), .08, -.2, .08, .04), (X(.48), .06, -.42, .085, .03)]
    le2 = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]
    for k, tx in enumerate((-0.07, -0.025, 0.025, 0.07)):
        base = len(lp2); L = (0.22, 0.3, 0.27, 0.2)[k]
        for j, (f, r) in enumerate(((0.5, .022), (1.0, .01))):
            lp2.append((X(.48 + tx * (1 + f * 0.3)), .05 - f * 0.03, -.42 - f * L, r, r)); le2.append((6 if j == 0 else base + j - 1, base + j))
    ll = skin(f"M333_{side}LowerLeg", lp2, le2, C, 2)
    deform(ll, lambda p, n: 0.03 * gauss(p, (0.48 * sx, 2.2, -0.15), 0.08) + 0.02 * gauss(p, (0.48 * sx, 0.3, 0.05), 0.08))
    out += [ua, la, ul, ll]
for o in out: smooth(o)
print({o.name: tris(o) for o in out})
