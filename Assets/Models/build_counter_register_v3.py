"""Blender generator for Counter_V3 (-| L-Shaped Convenience Store Counter) & harmonized Register_V2.
Maps cleanly to Roblox World Space around Origin = (-22.50, 1.85, 21.85) [mesh Z=0 corresponds to Floor+1.65]:
  With LookVector = (0, 0, -1):
    World_X = -22.50 - Blender_X   (WestWall -29.45 -> Bx=+6.95, EastAisle -14.75 -> Bx=-7.75)
    World_Y =  1.85 + (Blender_Z - 1.65) (Floor 0.20 -> Bz=0.00, Countertop 3.50 -> Bz=3.30)
    World_Z = 21.85 + Blender_Y    (CustFront 15.30 -> By=-6.55, WingSouth 28.40 -> By=+6.55)
Layout shape top-down is -| :
  - Front Bar (-): X in [-29.45 .. -14.75], Z in [15.30 .. 19.30] (Left butt meets LeftWall -29.50; front faces Customers North -Z)
  - East Return Wing (|): X in [-18.65 .. -14.75], Z in [19.30 .. 28.40] (Outer face faces East Store Aisles +X; inner faces Booth -X)
  - Cashier Booth interior: completely open X in [-29.45 .. -18.65], Z in [19.30 .. 28.40+], clear of SpawnLocation (-21, 22)!
"""
import os
import math
import json
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

DIR = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
ATLAS_PATH = os.path.join(DIR, "counter_register_atlas.png")
BLEND_OUT = os.path.join(DIR, "counter_v3.blend")
META_OUT = os.path.join(DIR, "counter_v3_meta.json")
SCENE_NAME = "CounterRegisterV3"


def tile_uv(col, row, pad=0.012):
    u0 = col * 0.25 + pad
    u1 = (col + 1) * 0.25 - pad
    v0 = row * 0.25 + pad
    v1 = (row + 1) * 0.25 - pad
    return (u0, v0, u1, v1)


UV_OAK = tile_uv(0, 0)
UV_SLATE = tile_uv(1, 0)
UV_COUNTERTOP = tile_uv(2, 0)
UV_STEEL = tile_uv(3, 0)
UV_RUBBER = tile_uv(0, 1)
UV_POS_SCREEN = tile_uv(1, 1)
UV_KEYPAD = tile_uv(2, 1)
UV_PINPAD = tile_uv(3, 1)
UV_SIGN_PAY = tile_uv(0, 2)
UV_IMPULSE = tile_uv(1, 2)
UV_LASER_GLASS = tile_uv(2, 2)
UV_RECEIPT = tile_uv(3, 2)
UV_SAFE = tile_uv(0, 3)
UV_CASH = tile_uv(1, 3)
UV_ABS = tile_uv(2, 3)
UV_BRASS = tile_uv(3, 3)


def ensure_scene_and_mat():
    sc = bpy.data.scenes.get(SCENE_NAME)
    if not sc:
        sc = bpy.data.scenes.new(SCENE_NAME)
    bpy.context.window.scene = sc

    for o in list(sc.collection.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

    img = bpy.data.images.load(ATLAS_PATH, check_existing=True)
    img.reload()
    mat = bpy.data.materials.get("CounterRegisterV3Mat") or bpy.data.materials.new("CounterRegisterV3Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Roughness"].default_value = 0.45
    return sc, mat


class GeoBuilder:
    def __init__(self, name, pivot, mat, col, smooth=False):
        self.name = name
        self.pivot = Vector(pivot)
        self.mat = mat
        self.col = col
        self.smooth = smooth
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _p(self, v):
        return Vector(v) - self.pivot

    def _map_quad(self, f, rect, rot=0):
        u0, v0, u1, v1 = rect
        corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if rot:
            corners = corners[rot % 4:] + corners[:rot % 4]
        for loop, uv in zip(f.loops, corners):
            loop[self.uv].uv = uv

    def _map_poly_planar(self, f, rect, coords):
        u0, v0, u1, v1 = rect
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        dx = max(1e-5, x1 - x0)
        dy = max(1e-5, y1 - y0)
        for loop, (x, y) in zip(f.loops, coords):
            u = u0 + (u1 - u0) * ((x - x0) / dx)
            v = v0 + (v1 - v0) * ((y - y0) / dy)
            loop[self.uv].uv = (u, v)

    def add_box(self, x0, x1, y0, y1, z0, z1, tile, rot_euler=(0, 0, 0), pivot_override=None, face_tiles=None, smooth=None):
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        cz = 0.5 * (z0 + z1)
        hx = 0.5 * (x1 - x0)
        hy = 0.5 * (y1 - y0)
        hz = 0.5 * (z1 - z0)
        piv = Vector(pivot_override) if pivot_override else Vector((cx, cy, cz))
        R = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
        M = Matrix.Translation(piv) @ R @ Matrix.Translation(Vector((cx, cy, cz)) - piv)
        pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz),
            (hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz),
        ]
        vs = [self.bm.verts.new(self._p(M @ Vector(p))) for p in pts]
        faces_spec = [
            ("front",  (0, 1, 2, 3)),
            ("back",   (4, 5, 6, 7)),
            ("right",  (1, 4, 7, 2)),
            ("left",   (5, 0, 3, 6)),
            ("top",    (3, 2, 7, 6)),
            ("bottom", (5, 4, 1, 0)),
        ]
        sm = self.smooth if smooth is None else smooth
        ft = face_tiles or {}
        for key, idxs in faces_spec:
            f = self.bm.faces.new([vs[i] for i in idxs])
            f.smooth = sm
            spec = ft.get(key, tile)
            if isinstance(spec, tuple) and len(spec) == 2 and isinstance(spec[0], tuple):
                self._map_quad(f, spec[0], spec[1])
            else:
                self._map_quad(f, spec)

    def add_l_slab(self, pts_outer, pts_inner_top, z0, z_bevel, z1, tile):
        """Extrude a clean 6-point concave L-polygon with chamfered top bevel."""
        n = len(pts_outer)
        v_bot = [self.bm.verts.new(self._p((x, y, z0))) for x, y in pts_outer]
        v_mid = [self.bm.verts.new(self._p((x, y, z_bevel))) for x, y in pts_outer]
        v_top = [self.bm.verts.new(self._p((x, y, z1))) for x, y in pts_inner_top]

        f_top = self.bm.faces.new(v_top)
        self._map_poly_planar(f_top, tile, pts_inner_top)
        f_bot = self.bm.faces.new(list(reversed(v_bot)))
        self._map_poly_planar(f_bot, tile, list(reversed(pts_outer)))

        for i in range(n):
            j = (i + 1) % n
            f_side = self.bm.faces.new([v_bot[i], v_bot[j], v_mid[j], v_mid[i]])
            self._map_quad(f_side, tile)
            f_chamfer = self.bm.faces.new([v_mid[i], v_mid[j], v_top[j], v_top[i]])
            self._map_quad(f_chamfer, tile)

    def add_cyl(self, p0, p1, r0, r1, seg, tile, cap=True):
        a = Vector(p0)
        b = Vector(p1)
        ax = b - a
        ln = ax.length
        if ln < 1e-6:
            return
        z = ax / ln
        up = Vector((1, 0, 0)) if abs(z.z) > 0.92 else Vector((0, 0, 1))
        x = up.cross(z).normalized()
        y = z.cross(x).normalized()
        ring0, ring1 = [], []
        for i in range(seg):
            ang = 2.0 * math.pi * i / seg
            ca, sa = math.cos(ang), math.sin(ang)
            off = x * ca + y * sa
            ring0.append(self.bm.verts.new(self._p(a + off * r0)))
            ring1.append(self.bm.verts.new(self._p(b + off * r1)))
        u0, v0, u1, v1 = tile
        for i in range(seg):
            j = (i + 1) % seg
            f = self.bm.faces.new([ring0[i], ring0[j], ring1[j], ring1[i]])
            f.smooth = True
            t0, t1 = i / seg, (i + 1) / seg
            uu0 = u0 + (u1 - u0) * t0
            uu1 = u0 + (u1 - u0) * t1
            for loop, uv in zip(f.loops, ((uu0, v0), (uu1, v0), (uu1, v1), (uu0, v1))):
                loop[self.uv].uv = uv
        if cap:
            f0 = self.bm.faces.new(list(reversed(ring0)))
            f1 = self.bm.faces.new(ring1)
            for loop in f0.loops:
                loop[self.uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
            for loop in f1.loops:
                loop[self.uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))

    def finish(self):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, me)
        obj.location = self.pivot
        obj.data.materials.append(self.mat)
        self.col.objects.link(obj)
        pts = [obj.matrix_world @ v.co for v in me.vertices]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = 0.5 * (mn + mx)
        sz = mx - mn
        return obj, len(me.polygons), ctr, sz


def build_counter_v3(sc, mat):
    """-| L-shaped Checkout Counter:
      Bx in [-7.75 .. +6.95] (World X: -29.45 .. -14.75)
      By in [-6.55 .. +6.55] (World Z:  15.30 ..  28.40)
      East Wing Bx in [-7.75 .. -3.85] (World X: -18.65 .. -14.75), facing open store aisles (+X World = -Bx)!
      Register centered at Bx = -0.75, By = -4.00 (World -21.75, 3.50, 17.85).
    """
    col = sc.collection
    piv = (0.0, 0.0, 1.65)
    info = {}

    cab = GeoBuilder("CTR3_Cabinet", piv, mat, col, smooth=False)

    # 1) Core Structural Carcass (Front spine + West LeftWall panel + East Wing backing)
    cab.add_box(-7.50, 6.76, -6.06, -5.78, 0.30, 3.12, UV_SLATE)      # Front spine behind customer alcoves
    cab.add_box(6.68, 6.90, -6.36, -2.74, 0.30, 3.12, UV_SLATE)       # West butt wall panel (against LeftWall -29.50)
    cab.add_box(-7.50, -7.24, -6.36, 6.35, 0.30, 3.12, UV_SLATE)      # East Wing outer structural spine

    # 2) Customer Front Face (By = -6.36..-6.06, facing -Y = North Customer Queue!)
    cab.add_box(-7.75, 6.90, -6.36, -6.06, 0.30, 0.68, UV_OAK)        # Bottom sill across full front
    cab.add_box(-7.75, 6.90, -6.36, -6.06, 2.74, 3.12, UV_OAK)        # Top fascia across full front
    # Oak pilasters framing: Bay1 [-7.48..-5.08], Bay2 [-4.84..-2.84], Center Slats [-2.58..+1.08], Bay3 [+1.34..+3.94], Bay4 [+4.20..+6.68]
    for px0, px1 in ((-7.75, -7.48), (-5.08, -4.84), (-2.84, -2.58), (1.08, 1.34), (3.94, 4.20), (6.68, 6.92)):
        cab.add_box(px0, px1, -6.38, -6.04, 0.30, 3.12, UV_OAK)

    # Fluted oak slats & CHECKOUT plaque centered around Register (Bx = -0.75) in [-2.58 .. +1.08]
    cab.add_box(-2.58, 1.08, -6.24, -6.06, 0.68, 2.74, UV_SLATE)
    n_slats = 17
    for i in range(n_slats):
        sx = -2.48 + i * (3.46 / (n_slats - 1))
        if -2.06 <= sx <= 0.56:
            cab.add_box(sx - 0.055, sx + 0.055, -6.35, -6.22, 0.68, 1.62, UV_OAK)
            cab.add_box(sx - 0.055, sx + 0.055, -6.35, -6.22, 2.52, 2.74, UV_OAK)
        else:
            cab.add_box(sx - 0.055, sx + 0.055, -6.35, -6.22, 0.68, 2.74, UV_OAK)
    cab.add_box(-2.03, 0.53, -6.40, -6.20, 1.66, 2.48, UV_SLATE, face_tiles={"front": UV_SIGN_PAY})

    # Four Customer Front Impulse Candy Alcoves (two right of checkout, two left/west)
    for ax0, ax1 in ((-7.48, -5.08), (-4.84, -2.84), (1.34, 3.94), (4.20, 6.68)):
        for sz in (0.72, 1.38, 2.04):
            cab.add_box(ax0, ax1, -6.32, -6.06, sz, sz + 0.07, UV_SLATE)
            cab.add_box(ax0 + 0.08, ax1 - 0.08, -6.28, -6.08, sz + 0.07, sz + 0.48, UV_IMPULSE)

    # 3) Outer East Wing Customer Wall (Bx = -7.75..-7.35, By = -6.36..+6.36, facing -X = World +X Open Store Aisles!)
    cab.add_box(-7.75, -7.42, -6.36, 6.36, 0.30, 0.68, UV_OAK)        # Bottom sill along full East length
    cab.add_box(-7.75, -7.42, -6.36, 6.36, 2.74, 3.12, UV_OAK)        # Top fascia along full East length
    for py0, py1 in ((-6.36, -6.06), (-3.24, -3.00), (-0.18, 0.06), (2.88, 3.12), (6.06, 6.36)):
        cab.add_box(-7.77, -7.40, py0, py1, 0.30, 3.12, UV_OAK)
    # Three Customer East Aisle Impulse Bays + One Architectural Fluted Oak Bay (-3.00..-0.18)
    for ey0, ey1 in ((-6.06, -3.24), (0.06, 2.88), (3.12, 6.06)):
        for sz in (0.72, 1.38, 2.04):
            cab.add_box(-7.70, -7.36, ey0, ey1, sz, sz + 0.07, UV_SLATE)
            cab.add_box(-7.66, -7.38, ey0 + 0.08, ey1 - 0.08, sz + 0.07, sz + 0.48, UV_IMPULSE)
    cab.add_box(-7.62, -7.40, -3.00, -0.18, 0.68, 2.74, UV_SLATE)
    for i in range(13):
        sy = -2.86 + i * (2.54 / 12.0)
        cab.add_box(-7.73, -7.58, sy - 0.055, sy + 0.055, 0.68, 2.74, UV_OAK)

    # 4) South End Gable of East Wing (Bx = -7.75..-3.85, By = +6.06..+6.36, facing +Y = World +Z Front Door!)
    cab.add_box(-7.75, -7.42, 6.04, 6.36, 0.30, 3.12, UV_OAK)
    cab.add_box(-4.18, -3.85, 6.04, 6.36, 0.30, 3.12, UV_OAK)
    cab.add_box(-7.42, -4.18, 5.90, 6.16, 0.30, 3.12, UV_SLATE)
    cab.add_box(-7.42, -4.18, 6.14, 6.36, 0.30, 0.68, UV_OAK)
    cab.add_box(-7.42, -4.18, 6.14, 6.36, 2.74, 3.12, UV_OAK)
    for sz in (0.72, 1.38, 2.04):
        cab.add_box(-7.42, -4.18, 6.12, 6.34, sz, sz + 0.07, UV_SLATE)
        cab.add_box(-7.32, -4.28, 6.12, 6.30, sz + 0.07, sz + 0.48, UV_IMPULSE)

    # 5) Cashier Interior Behind Front Bar (facing +Y into Booth!)
    # Knee-Well around Register (Bx = -2.21 .. +0.71)
    cab.add_box(-2.35, -2.21, -5.78, -2.74, 0.30, 3.12, UV_SLATE)
    cab.add_box(0.71, 0.85, -5.78, -2.74, 0.30, 3.12, UV_SLATE)
    cab.add_box(-2.21, 0.71, -5.78, -4.65, 0.30, 3.12, UV_SLATE)
    # Corner infill (-4.10 .. -2.35)
    cab.add_box(-4.10, -2.35, -5.78, -2.74, 0.30, 3.12, UV_SLATE, face_tiles={"back": UV_OAK})
    # West-Center Bay (+0.85 .. +3.96): Cash Drawer + Thermal Receipt Rolls Shelf + Cartons
    cab.add_box(3.96, 4.10, -5.78, -2.74, 0.30, 3.12, UV_SLATE)
    cab.add_box(0.85, 3.96, -5.78, -2.76, 2.20, 2.28, UV_SLATE)
    cab.add_box(0.92, 3.90, -4.20, -2.72, 2.30, 3.06, UV_SLATE, face_tiles={"back": UV_OAK})
    cab.add_box(0.85, 3.96, -5.78, -2.76, 1.18, 1.26, UV_SLATE)
    for rx in (1.42, 1.72, 2.02, 2.32):
        cab.add_cyl((rx, -4.20, 1.44), (rx, -2.85, 1.44), 0.14, 0.14, 12, UV_RECEIPT)
        cab.add_cyl((rx + 0.14, -4.20, 1.70), (rx + 0.14, -2.85, 1.70), 0.14, 0.14, 12, UV_RECEIPT)
    cab.add_box(2.70, 3.70, -4.55, -3.00, 0.30, 1.05, UV_OAK)
    # Far-West Bagging Bay (+4.10 .. +6.68): Drawer + 2 Supply Cubbies
    cab.add_box(4.10, 6.68, -5.78, -2.76, 2.20, 2.28, UV_SLATE)
    cab.add_box(4.18, 6.60, -4.20, -2.72, 2.30, 3.06, UV_SLATE, face_tiles={"back": UV_OAK})
    cab.add_box(4.10, 6.68, -5.78, -2.76, 1.24, 1.32, UV_SLATE)
    cab.add_box(4.35, 6.20, -4.60, -3.05, 0.30, 1.08, UV_OAK)
    cab.add_box(4.50, 6.35, -4.60, -3.10, 1.32, 2.10, UV_SLATE)

    # 6) Cashier Interior Along East L-Wing (Bx = -7.24..-3.85, By = -2.74..+6.04, facing +X = World -X West into Booth!)
    cab.add_box(-4.05, -3.85, -2.74, -0.35, 0.30, 3.12, UV_OAK)       # Inner L corner filler facing West
    cab.add_box(-7.24, -3.85, -0.35, -0.20, 0.30, 3.12, UV_SLATE)
    cab.add_box(-7.24, -3.85, 1.85, 2.00, 0.30, 3.12, UV_SLATE)
    cab.add_box(-7.24, -3.85, 3.95, 4.10, 0.30, 3.12, UV_SLATE)
    cab.add_box(-7.24, -6.20, -0.20, 6.04, 0.30, 3.12, UV_SLATE)
    # Heavy Steel Time-Lock Drop Safe (By = -0.10..+1.75, facing "right" = +X Blender = West into Booth!)
    cab.add_box(-5.50, -3.96, -0.10, 1.75, 0.30, 2.10, UV_SLATE, face_tiles={"right": UV_SAFE})
    cab.add_box(-7.24, -3.85, -0.20, 1.85, 2.18, 2.28, UV_SLATE)
    cab.add_box(-5.65, -3.92, -0.12, 1.78, 2.30, 3.06, UV_SLATE, face_tiles={"right": UV_OAK})
    # Middle Bay (+2.00..+3.95): Supply Drawer + Cubbies
    cab.add_box(-7.24, -3.85, 2.00, 3.95, 1.24, 1.32, UV_SLATE)
    cab.add_box(-7.24, -3.85, 2.00, 3.95, 2.20, 2.28, UV_SLATE)
    cab.add_box(-5.65, -3.92, 2.06, 3.88, 2.30, 3.06, UV_SLATE, face_tiles={"right": UV_OAK})
    cab.add_box(-5.90, -4.10, 2.20, 3.75, 0.30, 1.08, UV_ABS)
    cab.add_box(-5.90, -4.10, 2.25, 3.70, 1.32, 2.04, UV_OAK)
    # South Bay (+4.10..+6.04): Supply Cartons & Stock
    cab.add_box(-7.24, -3.85, 4.10, 6.04, 1.50, 1.58, UV_SLATE)
    cab.add_box(-5.90, -4.10, 4.30, 5.85, 0.30, 1.28, UV_OAK)
    cab.add_box(-5.85, -4.15, 4.35, 5.75, 1.58, 2.50, UV_SLATE)

    # 7) Countertop 2-Tier Lottery/Scratch-Off Display at South End of East L-Wing (facing North/West into Booth/Aisle)
    cab.add_box(-6.90, -4.95, 4.25, 5.80, 3.30, 3.40, UV_SLATE)
    cab.add_box(-6.90, -4.95, 5.55, 5.80, 3.40, 4.24, UV_OAK)
    cab.add_box(-6.80, -5.05, 4.35, 5.55, 3.74, 3.82, UV_SLATE)
    cab.add_box(-6.68, -5.18, 4.46, 5.50, 3.40, 3.72, UV_IMPULSE)
    cab.add_box(-6.68, -5.18, 4.60, 5.50, 3.82, 4.16, UV_IMPULSE)

    o, tc, ctr, sz = cab.finish()
    info[o.name] = {"tris": tc, "ctr": [ctr.x, ctr.y, ctr.z], "sz": [sz.x, sz.y, sz.z]}

    # 2. CTR3_Top: Seamless -| L-Shaped Beveled Terrazzo Worktop + Flush Functional Rubber Mats
    top = GeoBuilder("CTR3_Top", piv, mat, col, smooth=False)
    pts_outer = [
        (-7.75, -6.55), (6.95, -6.55), (6.95, -2.55),
        (-3.85, -2.55), (-3.85, 6.55), (-7.75, 6.55),
    ]
    b = 0.04
    pts_inner = [
        (-7.75 + b, -6.55 + b), (6.95 - b, -6.55 + b), (6.95 - b, -2.55 - b),
        (-3.85 - b, -2.55 - b), (-3.85 - b, 6.55 - b), (-7.75 + b, 6.55 - b),
    ]
    top.add_l_slab(pts_outer, pts_inner, 3.12, 3.24, 3.30, UV_COUNTERTOP)

    # Flush Dark Ribbed Rubber Mats on Countertop:
    # A) Customer Scan Pad directly in front of Register_V2 (Bx = -0.75 -> -2.40..+0.90)
    top.add_box(-2.40, 0.90, -6.10, -4.85, 3.285, 3.302, UV_RUBBER)
    # B) Clock Mat on East Corner next to Register (World -17.80, 17.43 -> Bx = -4.70, By = -4.42)
    top.add_box(-5.40, -4.00, -5.05, -3.80, 3.285, 3.302, UV_RUBBER)
    # C) Phone Mat on East L-Wing (World -16.70, 22.85 -> Bx = -5.80, By = +1.00)
    top.add_box(-6.50, -5.10, 0.25, 1.75, 3.285, 3.302, UV_RUBBER)
    # D) Bagging / Shift Paperwork Mat on West Wing (World -26.50, 17.50 -> Bx = +4.00)
    top.add_box(2.50, 4.90, -5.15, -3.35, 3.285, 3.302, UV_RUBBER)

    o, tc, ctr, sz = top.finish()
    info[o.name] = {"tris": tc, "ctr": [ctr.x, ctr.y, ctr.z], "sz": [sz.x, sz.y, sz.z]}

    # 3. CTR3_Metal: Stainless L Toe-Kick, Corner Bumpers, Impulse Rails, Brass Sign Trim, Bag Rack, Chrome Footrest
    met = GeoBuilder("CTR3_Metal", piv, mat, col, smooth=True)
    tk_outer = [
        (-7.65, -6.26), (6.88, -6.26), (6.88, -2.84),
        (-3.95, -2.84), (-3.95, 6.26), (-7.65, 6.26),
    ]
    met.add_l_slab(tk_outer, tk_outer, 0.00, 0.29, 0.30, UV_STEEL)

    # Outer Corner Stainless Bumper Guard Channels
    for cx0, cx1, cy0, cy1 in (
        (-7.77, -7.65, -6.40, -6.24),
        (6.83, 6.95, -6.40, -6.24),
        (6.83, 6.95, -2.86, -2.72),
        (-3.95, -3.83, -2.86, -2.72),
        (-3.95, -3.83, 6.24, 6.40),
        (-7.77, -7.65, 6.24, 6.40),
    ):
        met.add_box(cx0, cx1, cy0, cy1, 0.30, 3.12, UV_STEEL, smooth=False)

    # Stainless Counter-Lip Trim Rails directly under Terrazzo Overhang
    met.add_box(-7.75, 6.92, -6.42, -6.34, 3.04, 3.12, UV_STEEL, smooth=False)
    met.add_box(-7.78, -7.70, -6.36, 6.38, 3.04, 3.12, UV_STEEL, smooth=False)
    met.add_box(-7.75, -3.85, 6.32, 6.40, 3.04, 3.12, UV_STEEL, smooth=False)

    # Impulse Retaining Guard Bars across Customer Front, East Aisle & South Endcap
    for ax0, ax1 in ((-7.48, -5.08), (-4.84, -2.84), (1.34, 3.94), (4.20, 6.68)):
        for sz in (0.72, 1.38, 2.04):
            met.add_box(ax0, ax1, -6.34, -6.30, sz + 0.05, sz + 0.14, UV_STEEL, smooth=False)
    for ey0, ey1 in ((-6.06, -3.24), (0.06, 2.88), (3.12, 6.06)):
        for sz in (0.72, 1.38, 2.04):
            met.add_box(-7.72, -7.68, ey0, ey1, sz + 0.05, sz + 0.14, UV_STEEL, smooth=False)
    for sz in (0.72, 1.38, 2.04):
        met.add_box(-7.42, -4.18, 6.32, 6.36, sz + 0.05, sz + 0.14, UV_STEEL, smooth=False)

    # Brass Frame Trim around Customer Checkout Sign (centered at Bx=-0.75 -> -2.09..+0.59)
    met.add_box(-2.09, 0.59, -6.42, -6.36, 2.46, 2.52, UV_BRASS, smooth=False)
    met.add_box(-2.09, 0.59, -6.42, -6.36, 1.62, 1.68, UV_BRASS, smooth=False)

    # Cashier Knee-Well Chrome Footrest Bar (Bx = -2.21 .. +0.71)
    met.add_cyl((-2.21, -3.72, 0.44), (0.71, -3.72, 0.44), 0.055, 0.055, 12, UV_STEEL)
    met.add_cyl((-2.05, -4.65, 0.44), (-2.05, -3.72, 0.44), 0.04, 0.04, 10, UV_STEEL)
    met.add_cyl((0.55, -4.65, 0.44), (0.55, -3.72, 0.44), 0.04, 0.04, 10, UV_STEEL)

    # Drawer Pull Handles + Drop Safe Brass Knob
    met.add_cyl((1.95, -2.64, 2.74), (2.85, -2.64, 2.74), 0.032, 0.032, 10, UV_STEEL)
    met.add_cyl((4.95, -2.64, 2.74), (5.85, -2.64, 2.74), 0.032, 0.032, 10, UV_STEEL)
    met.add_cyl((-3.84, 0.40, 2.74), (-3.84, 1.30, 2.74), 0.032, 0.032, 10, UV_STEEL)
    met.add_cyl((-3.84, 2.50, 2.74), (-3.84, 3.40, 2.74), 0.032, 0.032, 10, UV_STEEL)
    met.add_cyl((-3.94, 1.05, 1.24), (-3.82, 1.05, 1.24), 0.05, 0.05, 10, UV_BRASS)

    # Stainless Countertop Bagging Carousel Frame on West Bagging Side (Bx = +5.30..+6.10, By = -4.65..-3.95)
    met.add_box(5.30, 6.10, -4.65, -3.95, 3.30, 3.36, UV_SLATE, smooth=False)
    met.add_cyl((5.39, -4.30, 3.35), (5.39, -4.30, 4.12), 0.038, 0.038, 10, UV_STEEL)
    met.add_cyl((6.01, -4.30, 3.35), (6.01, -4.30, 4.12), 0.038, 0.038, 10, UV_STEEL)
    met.add_cyl((5.37, -4.30, 4.10), (6.03, -4.30, 4.10), 0.035, 0.035, 10, UV_STEEL)

    o, tc, ctr, sz = met.finish()
    info[o.name] = {"tris": tc, "ctr": [ctr.x, ctr.y, ctr.z], "sz": [sz.x, sz.y, sz.z]}

    return info


def build_register_v2(sc, mat):
    """Hero POS Register Station kept crisp on harmonized atlas."""
    col = sc.collection
    piv = (0.0, 0.0, 0.95)
    info = {}

    ch = GeoBuilder("REG2_Chassis", piv, mat, col, smooth=False)
    ch.add_box(-0.90, 0.90, -0.45, 0.72, 0.03, 0.42, UV_SLATE)
    for fx in (-0.82, 0.82):
        for fy in (-0.38, 0.64):
            ch.add_box(fx - 0.06, fx + 0.06, fy - 0.06, fy + 0.06, 0.00, 0.03, UV_RUBBER)
    ch.add_box(-0.84, 0.84, 0.68, 0.77, 0.06, 0.36, UV_ABS)
    ch.add_box(-0.34, 0.34, 0.76, 0.80, 0.14, 0.24, UV_STEEL)
    ch.add_box(0.56, 0.66, 0.76, 0.81, 0.16, 0.26, UV_BRASS)
    ch.add_box(0.59, 0.63, 0.81, 0.89, 0.18, 0.28, UV_BRASS)

    ch.add_box(-0.36, 0.36, -0.34, 0.02, 0.42, 0.48, UV_ABS)
    ch.add_box(-0.14, 0.14, -0.24, -0.06, 0.48, 1.06, UV_ABS)
    ch.add_box(-0.20, 0.20, -0.20, -0.02, 0.98, 1.16, UV_STEEL)

    tilt = (math.radians(22.0), 0.0, 0.0)
    scr_piv = (0.0, 0.08, 1.15)
    ch.add_box(-0.78, 0.78, -0.02, 0.11, 0.68, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.72, 0.72, 0.10, 0.14, 0.74, 1.48, UV_ABS, rot_euler=tilt, pivot_override=scr_piv,
               face_tiles={"back": UV_POS_SCREEN})
    ch.add_box(-0.78, 0.78, 0.08, 0.155, 1.48, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.78, 0.78, 0.08, 0.155, 0.68, 0.74, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.78, -0.72, 0.08, 0.155, 0.74, 1.48, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(0.72, 0.78, 0.08, 0.155, 0.74, 1.48, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.76, -0.71, 0.03, 0.13, 0.80, 1.10, UV_SLATE, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.79, -0.75, 0.05, 0.12, 0.84, 1.06, UV_KEYPAD, rot_euler=tilt, pivot_override=scr_piv)

    ch.add_box(-0.56, -0.44, -0.26, -0.14, 1.02, 1.94, UV_ABS)
    ch.add_box(0.44, 0.56, -0.26, -0.14, 1.02, 1.94, UV_ABS)
    ch.add_box(-0.62, 0.62, -0.32, -0.10, 1.84, 1.94, UV_SLATE)
    ch.add_box(-0.62, 0.62, -0.32, -0.10, 1.46, 1.56, UV_SLATE)
    ch.add_box(-0.62, -0.52, -0.32, -0.10, 1.56, 1.84, UV_SLATE)
    ch.add_box(0.52, 0.62, -0.32, -0.10, 1.56, 1.84, UV_SLATE)
    ch.add_box(-0.58, 0.58, -0.24, -0.12, 1.54, 1.86, UV_ABS)
    o, tc, ctr, sz = ch.finish()
    info[o.name] = {"tris": tc, "ctr": [ctr.x, ctr.y, ctr.z], "sz": [sz.x, sz.y, sz.z]}

    per = GeoBuilder("REG2_Peripherals", piv, mat, col, smooth=True)
    ktilt = (math.radians(-18.0), 0.0, 0.0)
    kpiv = (-0.02, 0.34, 0.48)
    per.add_box(-0.72, 0.68, 0.04, 0.64, 0.42, 0.52, UV_ABS, rot_euler=ktilt, pivot_override=kpiv, smooth=False,
                face_tiles={"top": UV_KEYPAD})

    per.add_box(1.06, 1.70, -0.16, 0.54, 0.00, 0.64, UV_SLATE, smooth=False)
    per.add_box(1.12, 1.64, 0.54, 0.59, 0.36, 0.46, UV_STEEL, smooth=False)
    per.add_box(1.12, 1.64, 0.14, 0.24, 0.64, 0.68, UV_STEEL, smooth=False)
    per.add_box(1.18, 1.58, 0.16, 0.19, 0.66, 0.94, UV_RECEIPT, rot_euler=(math.radians(18.0), 0, 0),
                pivot_override=(1.38, 0.18, 0.66), smooth=False,
                face_tiles={"back": UV_RECEIPT, "front": UV_RECEIPT})

    per.add_box(-1.82, -1.04, -0.54, 0.32, 0.00, 0.075, UV_STEEL, smooth=False)
    per.add_box(-1.74, -1.12, -0.46, 0.22, 0.075, 0.095, UV_ABS, smooth=False)
    per.add_box(-1.66, -1.20, -0.38, 0.14, 0.095, 0.110, UV_LASER_GLASS, smooth=False,
                face_tiles={"top": UV_LASER_GLASS})

    per.add_cyl((-1.46, 0.52, 0.00), (-1.46, 0.52, 0.06), 0.26, 0.22, 14, UV_ABS)
    per.add_cyl((-1.46, 0.60, 0.05), (-1.46, 0.48, 0.46), 0.05, 0.038, 12, UV_STEEL)
    per.add_cyl((-1.46, 0.49, 0.34), (-1.46, 0.43, 0.64), 0.075, 0.065, 10, UV_RUBBER)
    per.add_cyl((-1.46, 0.50, 0.65), (-1.46, 0.22, 0.72), 0.095, 0.135, 12, UV_ABS)
    per.add_box(-1.57, -1.35, 0.16, 0.24, 0.61, 0.81, UV_LASER_GLASS, smooth=False,
                face_tiles={"front": UV_LASER_GLASS})

    per.add_cyl((1.36, -0.82, 0.00), (1.36, -0.82, 0.06), 0.24, 0.22, 16, UV_STEEL)
    per.add_cyl((1.36, -0.82, 0.06), (1.36, -0.82, 0.56), 0.065, 0.06, 12, UV_STEEL)
    ctilt = (math.radians(-24.0), 0.0, 0.0)
    cpiv = (1.36, -0.82, 0.68)
    per.add_box(1.12, 1.60, -0.92, -0.74, 0.48, 1.02, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False,
                face_tiles={"front": UV_PINPAD})
    per.add_box(1.09, 1.13, -0.98, -0.76, 0.48, 0.84, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False)
    per.add_box(1.59, 1.63, -0.98, -0.76, 0.48, 0.84, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False)

    per.add_cyl((0.58, -0.82, 0.00), (0.58, -0.82, 0.05), 0.25, 0.28, 16, UV_STEEL)
    per.add_cyl((0.58, -0.82, 0.04), (0.58, -0.82, 0.065), 0.20, 0.20, 16, UV_RUBBER)
    per.add_cyl((-1.08, 0.56, 0.00), (-1.08, 0.56, 0.34), 0.11, 0.12, 14, UV_ABS)
    per.add_cyl((-1.11, 0.55, 0.26), (-1.03, 0.58, 0.52), 0.018, 0.014, 8, UV_BRASS)
    per.add_cyl((-1.05, 0.54, 0.26), (-1.13, 0.59, 0.50), 0.018, 0.014, 8, UV_STEEL)
    o, tc, ctr, sz = per.finish()
    info[o.name] = {"tris": tc, "ctr": [ctr.x, ctr.y, ctr.z], "sz": [sz.x, sz.y, sz.z]}

    return info


def render_previews(sc):
    cam = bpy.data.objects.get("CTR3_Cam") or bpy.data.objects.new("CTR3_Cam", bpy.data.cameras.new("CTR3_Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam

    for lname, loc, tgt, energy, sz in (
        ("CTR3_KeyCust", (-12.0, -14.0, 10.0), (-1.0, -2.0, 2.2), 6200, 10.0),
        ("CTR3_KeyEast", (-16.0, 2.0, 10.0), (-5.5, 0.5, 2.2), 6200, 10.0),
        ("CTR3_KeyCash", (8.0, 11.0, 10.0), (-1.0, 0.5, 2.2), 6000, 10.0),
        ("CTR3_FillTop", (-1.0, 0.0, 16.0), (-1.0, 0.0, 2.5), 3600, 12.0),
    ):
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(lname, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    w = bpy.data.worlds.get("ctr3w") or bpy.data.worlds.new("ctr3w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.19, 0.22, 1)
    sc.world = w
    r = sc.render
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
        try:
            r.engine = eng
            break
        except Exception:
            pass
    sc.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y = 1280, 840

    # Temporarily align Register at Bx=-0.75, By=-4.00, Bz=3.30
    reg_objs = [o for o in sc.collection.objects if o.name.startswith("REG2_")]
    for o in reg_objs:
        o.location.x += -0.75
        o.location.y += -4.00
        o.location.z += 3.30

    shots = [
        ("_preview_ctr3_front.png", (-13.5, -13.5, 6.2), (-2.0, -2.5, 2.2), 28),
        ("_preview_ctr3_cashier.png", (8.5, 9.5, 6.8), (-2.0, -0.5, 2.0), 26),
        ("_preview_ctr3_iso.png", (-14.5, 13.0, 11.5), (-1.5, 0.0, 1.8), 28),
    ]
    for fname, cloc, ctgt, lens in shots:
        cam.location = Vector(cloc)
        cam.rotation_euler = (Vector(ctgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        r.filepath = os.path.join(DIR, fname)
        bpy.ops.render.render(write_still=True)

    for o in reg_objs:
        o.location.x -= -0.75
        o.location.y -= -4.00
        o.location.z -= 3.30


def export_fbx_group(sc, prefix, fbx_name):
    for o in sc.collection.objects:
        o.select_set(False)
    sel = [o for o in sc.collection.objects if o.type == 'MESH' and o.name.startswith(prefix)]
    for o in sel:
        o.select_set(True)
    if sel:
        bpy.context.view_layer.objects.active = sel[0]
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(DIR, fbx_name),
            use_selection=True,
            object_types={'MESH'},
            path_mode='COPY',
            embed_textures=True,
            axis_forward='-Z',
            axis_up='Y',
            use_triangles=True,
            mesh_smooth_type='FACE',
            bake_space_transform=True,
        )


def run():
    sc, mat = ensure_scene_and_mat()
    ctr_info = build_counter_v3(sc, mat)
    reg_info = build_register_v2(sc, mat)
    render_previews(sc)
    export_fbx_group(sc, "CTR3_", "_exp_Counter_V3.fbx")
    export_fbx_group(sc, "REG2_", "_exp_Register_V2.fbx")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    out = {"counter_v3": ctr_info, "register_v2": reg_info}
    with open(META_OUT, "w") as f:
        json.dump(out, f, indent=2)
    print("COUNTER_V3_META:", json.dumps(out))


if __name__ == "__main__":
    run()
