"""Blender generator for Counter_V2 & Register_V2 (Convenience Store Checkout Station).
Generates multi-mesh FBX bundles + high-res EEVEE verification previews:
  - _exp_Counter_V2.fbx  (CTR2_Cabinet, CTR2_Top, CTR2_Metal) -> exact 10.20 x 3.60 x 3.30 bounds
  - _exp_Register_V2.fbx (REG2_Chassis, REG2_Peripherals) -> aligned so VFD hood frames Props.Register (-20.50, 5.20, 17.39)
Coordinate mapping to Roblox FBX import (axis_forward='-Z', axis_up='Y', bake_space_transform=True):
  Blender +X -> Roblox +X (RightVector when LookVector=(0,0,-1))
  Blender -Y -> Roblox -Z (LookVector / Customer side)
  Blender +Y -> Roblox +Z (-LookVector / Cashier side)
  Blender +Z -> Roblox +Y (UpVector)
"""
import os
import math
import json
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

DIR = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
ATLAS_PATH = os.path.join(DIR, "counter_register_atlas.png")
SCENE_NAME = "CounterRegisterV2"


def tile_uv(col, row, pad=0.012):
    u0 = col * 0.25 + pad
    u1 = (col + 1) * 0.25 - pad
    v0 = row * 0.25 + pad
    v1 = (row + 1) * 0.25 - pad
    return (u0, v0, u1, v1)


UV_WALNUT = tile_uv(0, 0)
UV_LAMINATE = tile_uv(1, 0)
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
        if m.name.startswith("CTR2_") or m.name.startswith("REG2_") or m.users == 0:
            if m.users == 0:
                bpy.data.meshes.remove(m)

    img = bpy.data.images.load(ATLAS_PATH, check_existing=True)
    img.reload()
    mat = bpy.data.materials.get("CounterRegisterV2Mat") or bpy.data.materials.new("CounterRegisterV2Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Roughness"].default_value = 0.48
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
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz),  # -Y (front customer)
            (hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz),      # +Y (back cashier)
        ]
        vs = [self.bm.verts.new(self._p(M @ Vector(p))) for p in pts]
        faces_spec = [
            ("front",  (0, 1, 2, 3)),  # -Y: BL(-x,-z) BR(+x,-z) TR(+x,+z) TL(-x,+z) -> readable from -Y!
            ("back",   (4, 5, 6, 7)),  # +Y: BL(+x,-z) BR(-x,-z) TR(-x,+z) TL(+x,+z) -> readable from +Y!
            ("right",  (1, 4, 7, 2)),  # +X
            ("left",   (5, 0, 3, 6)),  # -X
            ("top",    (3, 2, 7, 6)),  # +Z: BL(-x,-y) BR(+x,-y) TR(+x,+y) TL(-x,+y)
            ("bottom", (5, 4, 1, 0)),  # -Z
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

    def add_bevel_slab(self, x0, x1, y0, y1, z0, z1, bevel, tile):
        """Chamfered solid slab with angled top edge lip, clean flat top at z1."""
        # Lower skirt slightly inset, upper crisp deck at full outer bounds
        b = min(bevel, 0.25 * min(x1 - x0, y1 - y0, z1 - z0))
        zm = z1 - b
        # Base block (z0..zm, inset slightly or straight)
        self.add_box(x0 + b * 0.4, x1 - b * 0.4, y0 + b * 0.4, y1 - b * 0.4, z0, zm, tile)
        # Beveled upper cap frustum from (inset at zm) out to full or slightly inset at z1
        pts_lo = [(x0, y0, zm), (x1, y0, zm), (x1, y1, zm), (x0, y1, zm)]
        pts_hi = [(x0 + b, y0 + b, z1), (x1 - b, y0 + b, z1), (x1 - b, y1 - b, z1), (x0 + b, y1 - b, z1)]
        vlo = [self.bm.verts.new(self._p(p)) for p in pts_lo]
        vhi = [self.bm.verts.new(self._p(p)) for p in pts_hi]
        f_top = self.bm.faces.new(vhi)
        self._map_quad(f_top, tile)
        f_bot = self.bm.faces.new(list(reversed(vlo)))
        self._map_quad(f_bot, tile)
        for i in range(4):
            j = (i + 1) % 4
            f = self.bm.faces.new([vlo[i], vlo[j], vhi[j], vhi[i]])
            self._map_quad(f, tile)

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
        return obj, len(me.polygons)


def build_counter_v2(sc, mat):
    """Exact 10.20 x 3.60 x 3.30 counter centered at (0, 0, 1.65) -> floor z=0.0, top z=3.30."""
    col = sc.collection
    piv = (0.0, 0.0, 1.65)
    tris = {}

    # 1. CTR2_Cabinet: fluted walnut panels, impulse niches, cashier cubbies, drop safe, supplies
    cab = GeoBuilder("CTR2_Cabinet", piv, mat, col, smooth=False)
    # Left & right end gable panels
    cab.add_box(-5.06, -4.82, -1.56, 1.62, 0.30, 3.12, UV_WALNUT)
    cab.add_box(4.82, 5.06, -1.56, 1.62, 0.30, 3.12, UV_WALNUT)
    # Continuous recessed charcoal backing core across front
    cab.add_box(-4.84, 4.84, -1.42, -1.16, 0.30, 3.12, UV_LAMINATE)
    # Under-counter structural divider gables (frame knee-well & two storage bays)
    cab.add_box(-1.62, -1.46, -1.16, 1.56, 0.02, 3.12, UV_LAMINATE)
    cab.add_box(1.46, 1.62, -1.16, 1.56, 0.02, 3.12, UV_LAMINATE)
    # Knee-well recessed modesty baffle
    cab.add_box(-1.46, 1.46, -1.16, -0.35, 0.02, 3.12, UV_LAMINATE)

    # Customer Front: Vertical walnut pilasters separating 2 impulse display niches + central Checkout sign
    for px0, px1 in ((-4.84, -4.58), (-2.56, -2.32), (2.32, 2.56), (4.58, 4.84)):
        cab.add_box(px0, px1, -1.66, -1.38, 0.30, 3.12, UV_WALNUT)
    # Bottom sill & top fascia header across customer front
    cab.add_box(-4.84, 4.84, -1.66, -1.40, 0.30, 0.68, UV_WALNUT)
    cab.add_box(-4.84, 4.84, -1.66, -1.40, 2.74, 3.12, UV_WALNUT)

    # Central fluted walnut slat ribs (-2.32 .. +2.32) with recessed matte shadow panel
    cab.add_box(-2.32, 2.32, -1.54, -1.40, 0.68, 2.74, UV_LAMINATE)
    n_slats = 20
    for i in range(n_slats):
        sx = -2.26 + i * (4.52 / (n_slats - 1))
        # Shorten central slats behind Checkout plaque to frame it cleanly
        if -1.32 <= sx <= 1.32:
            cab.add_box(sx - 0.055, sx + 0.055, -1.64, -1.52, 0.68, 1.62, UV_WALNUT)
            cab.add_box(sx - 0.055, sx + 0.055, -1.64, -1.52, 2.52, 2.74, UV_WALNUT)
        else:
            cab.add_box(sx - 0.055, sx + 0.055, -1.64, -1.52, 0.68, 2.74, UV_WALNUT)

    # Central CHECKOUT plaque on customer front (-1.28..+1.28, y=-1.68..-1.54, z=1.66..2.48)
    cab.add_box(-1.28, 1.28, -1.68, -1.52, 1.66, 2.48, UV_LAMINATE,
                face_tiles={"front": UV_SIGN_PAY})

    # Two Customer Impulse Alcoves (-4.58..-2.56 and +2.56..+4.58): 3 shelf tiers + packaged treats
    for ax0, ax1 in ((-4.58, -2.56), (2.56, 4.58)):
        for sz in (0.72, 1.36, 2.00):
            cab.add_box(ax0, ax1, -1.62, -1.40, sz, sz + 0.07, UV_LAMINATE)
            # Crisp 3D candy/gum product row sitting on each impulse shelf
            cab.add_box(ax0 + 0.08, ax1 - 0.08, -1.58, -1.42, sz + 0.07, sz + 0.50, UV_IMPULSE)

    # Cashier Side (+Y): Left Storage Wing (Drop Safe + Bag & Thermal Roll Cubby)
    # Heavy Steel Time-Lock Drop Safe (-4.68..-3.18, y=0.20..1.48, z=0.04..1.84)
    cab.add_box(-4.68, -3.18, 0.20, 1.48, 0.04, 1.84, UV_LAMINATE,
                face_tiles={"back": UV_SAFE})
    # Mid & Upper cubby shelves on Left (-4.82..-1.62)
    cab.add_box(-4.82, -1.62, -1.16, 1.54, 1.86, 1.96, UV_LAMINATE)
    cab.add_box(-3.08, -2.96, -1.16, 1.50, 0.02, 1.86, UV_LAMINATE)
    cab.add_box(-2.96, -1.62, -1.16, 1.52, 0.96, 1.04, UV_LAMINATE)
    # Stacked supply boxes & storage totes on left/right under-counter shelves (clean cardboard/dark totes, cylindrical thermal rolls)
    cab.add_box(-2.86, -1.78, 0.25, 1.40, 0.14, 0.88, UV_LAMINATE)
    cab.add_box(-4.60, -3.45, 0.25, 1.38, 1.96, 2.74, UV_WALNUT)
    # Neatly stacked white thermal receipt paper roll cylinders in left cubby
    for rx in (-2.68, -2.34, -2.00):
        cab.add_cyl((rx, 0.45, 1.98), (rx, 1.25, 1.98), 0.13, 0.13, 12, UV_RECEIPT)
        cab.add_cyl((rx, 0.45, 2.24), (rx, 1.25, 2.24), 0.13, 0.13, 12, UV_RECEIPT)

    # Cashier Side (+Y): Right Storage Wing (Pull-out Locking Utility Drawer + Lower Supply Shelves)
    cab.add_box(1.62, 4.82, -1.16, 1.54, 2.18, 2.28, UV_LAMINATE)
    # Pull-out Drawer Box with dark front facing cashier (+Y)
    cab.add_box(1.68, 4.76, 0.20, 1.56, 2.30, 3.06, UV_LAMINATE,
                face_tiles={"back": UV_WALNUT})
    # Middle supply shelf + lower carton boxes on Right
    cab.add_box(1.62, 4.82, -1.16, 1.52, 1.12, 1.22, UV_LAMINATE)
    cab.add_box(1.88, 3.20, 0.25, 1.42, 0.12, 0.96, UV_ABS)
    cab.add_box(3.38, 4.62, 0.25, 1.42, 0.12, 0.82, UV_WALNUT)
    cab.add_box(1.90, 3.30, 0.25, 1.40, 1.22, 1.94, UV_WALNUT)
    cab.add_box(3.46, 4.64, 0.25, 1.40, 1.22, 1.82, UV_LAMINATE)
    o, tc = cab.finish()
    tris[o.name] = tc

    # 2. CTR2_Top: Beveled speckled dark terrazzo solid-surface worktop flush at z=3.30 + inlaid mats
    top = GeoBuilder("CTR2_Top", piv, mat, col, smooth=False)
    top.add_bevel_slab(-5.10, 5.10, -1.80, 1.80, 3.12, 3.30, 0.04, UV_COUNTERTOP)
    # Subtle flush dark rubber scan pad around RegisterItems area (x=-2.15..1.65, y=-1.35..-0.35)
    top.add_box(-2.15, 1.65, -1.35, -0.35, 3.285, 3.300, UV_RUBBER)
    # Flush phone coaster mat (-4.25..-2.95, y=-0.10..1.10)
    top.add_box(-4.25, -2.95, -0.10, 1.10, 3.285, 3.300, UV_RUBBER)
    # Flush clock mat (+3.10..4.30, y=-0.55..0.45)
    top.add_box(3.10, 4.30, -0.55, 0.45, 3.285, 3.300, UV_RUBBER)
    o, tc = top.finish()
    tris[o.name] = tc

    # 3. CTR2_Metal: Stainless toe-kick, corner guards, footrest rail, bag rack & drawer hardware
    met = GeoBuilder("CTR2_Metal", piv, mat, col, smooth=True)
    # Toe-kick recessed plinth
    met.add_box(-5.02, 5.02, -1.50, 1.54, 0.00, 0.30, UV_STEEL, smooth=False)
    # Front corner vertical stainless bumper channels
    met.add_box(-5.10, -5.00, -1.68, -1.52, 0.30, 3.12, UV_STEEL, smooth=False)
    met.add_box(5.00, 5.10, -1.68, -1.52, 0.30, 3.12, UV_STEEL, smooth=False)
    # Steel front lip molding right under countertop + impulse shelf retaining rails
    met.add_box(-5.08, 5.08, -1.70, -1.62, 3.04, 3.12, UV_STEEL, smooth=False)
    for ax0, ax1 in ((-4.58, -2.56), (2.56, 4.58)):
        for sz in (0.72, 1.36, 2.00):
            met.add_box(ax0, ax1, -1.63, -1.59, sz + 0.05, sz + 0.14, UV_STEEL, smooth=False)
    # Checkout plaque brass frame trim
    met.add_box(-1.34, 1.34, -1.70, -1.66, 2.46, 2.52, UV_BRASS, smooth=False)
    met.add_box(-1.34, 1.34, -1.70, -1.66, 1.62, 1.68, UV_BRASS, smooth=False)
    # Cashier Chrome Footrest Bar inside center knee-well
    met.add_cyl((-1.46, 0.58, 0.44), (1.46, 0.58, 0.44), 0.055, 0.055, 12, UV_STEEL)
    met.add_cyl((-1.32, -0.35, 0.44), (-1.32, 0.58, 0.44), 0.04, 0.04, 10, UV_STEEL)
    met.add_cyl((1.32, -0.35, 0.44), (1.32, 0.58, 0.44), 0.04, 0.04, 10, UV_STEEL)
    # Brushed steel drawer handle pull & brass safe handle
    met.add_cyl((2.75, 1.64, 2.74), (3.65, 1.64, 2.74), 0.032, 0.032, 10, UV_STEEL)
    met.add_box(2.78, 2.86, 1.56, 1.64, 2.70, 2.78, UV_STEEL, smooth=False)
    met.add_box(3.54, 3.62, 1.56, 1.64, 2.70, 2.78, UV_STEEL, smooth=False)
    met.add_cyl((-3.52, 1.48, 0.96), (-3.52, 1.58, 0.96), 0.05, 0.05, 10, UV_BRASS)
    o, tc = met.finish()
    tris[o.name] = tc

    return tris


def build_register_v2(sc, mat):
    """Hero POS Register Station centered at (0, 0, 0) bottom -> placed at (-20.50, 3.50, 17.85) looking (0,0,-1).
    Blender +Y = Cashier (+Z), Blender -Y = Customer (-Z), Blender +X = +X.
    """
    col = sc.collection
    piv = (0.0, 0.0, 0.95)
    tris = {}

    # 1. REG2_Chassis: Heavy metal cash drawer, articulated POS arm, angled 15" touchscreen, keypad, customer VFD pole visor
    ch = GeoBuilder("REG2_Chassis", piv, mat, col, smooth=False)
    # Cash drawer heavy chassis (-0.90..+0.90, y=-0.45..+0.72, z=0.02..0.42)
    ch.add_box(-0.90, 0.90, -0.45, 0.72, 0.03, 0.42, UV_LAMINATE)
    # Four heavy rubber corner feet keeping base cleanly off deck edge
    for fx in (-0.82, 0.82):
        for fy in (-0.38, 0.64):
            ch.add_box(fx - 0.06, fx + 0.06, fy - 0.06, fy + 0.06, 0.00, 0.03, UV_RUBBER)
    # Cash drawer slightly cracked front faceplate (+Y) with dark steel recess (clean closed drawer line)
    ch.add_box(-0.84, 0.84, 0.68, 0.77, 0.06, 0.36, UV_ABS)
    # Drawer chrome pull recess & keyhole collar + brass key head
    ch.add_box(-0.34, 0.34, 0.76, 0.80, 0.14, 0.24, UV_STEEL)
    ch.add_box(0.56, 0.66, 0.76, 0.81, 0.16, 0.26, UV_BRASS)
    ch.add_box(0.59, 0.63, 0.81, 0.89, 0.18, 0.28, UV_BRASS)

    # Articulated Cast Aluminum Stand Pedestal & Base Plate (cleanly behind monitor back at y <= -0.04!)
    ch.add_box(-0.36, 0.36, -0.34, 0.02, 0.42, 0.48, UV_ABS)
    ch.add_box(-0.14, 0.14, -0.24, -0.06, 0.48, 1.06, UV_ABS)
    ch.add_box(-0.20, 0.20, -0.20, -0.02, 0.98, 1.16, UV_STEEL)

    # 15" Angled POS Touchscreen Display Housing (tilted +22 deg around X so +Y screen angles UP toward Cashier eyes!)
    tilt = (math.radians(22.0), 0.0, 0.0)
    scr_piv = (0.0, 0.08, 1.15)
    # Outer monitor housing behind the LCD panel
    ch.add_box(-0.78, 0.78, -0.02, 0.11, 0.68, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    # Separate crisp non-overlapped LCD screen surface proud of rear housing
    ch.add_box(-0.72, 0.72, 0.10, 0.14, 0.74, 1.48, UV_ABS, rot_euler=tilt, pivot_override=scr_piv,
               face_tiles={"back": UV_POS_SCREEN})
    # Outer frame bezel borders sitting OUTSIDE screen bounds [-0.72..0.72, 0.74..1.48]
    ch.add_box(-0.78, 0.78, 0.08, 0.155, 1.48, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.78, 0.78, 0.08, 0.155, 0.68, 0.74, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(-0.78, -0.72, 0.08, 0.155, 0.68, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(0.72, 0.78, 0.08, 0.155, 0.68, 1.54, UV_ABS, rot_euler=tilt, pivot_override=scr_piv)
    # Right-side MagStripe MSR Card Reader slot module mounted outside bezel
    ch.add_box(0.78, 0.88, 0.04, 0.16, 0.82, 1.44, UV_RUBBER, rot_euler=tilt, pivot_override=scr_piv)
    ch.add_box(0.81, 0.89, 0.15, 0.175, 1.36, 1.42, UV_BRASS, rot_euler=tilt, pivot_override=scr_piv)

    # Angled Tactile POS Function Keypad & Card Deck on front shelf (rot=2 flips so ESC top, ENTER bottom-right for Cashier +Y!)
    ktilt = (math.radians(-22.0), 0.0, 0.0)
    kpiv = (0.0, 0.46, 0.50)
    ch.add_box(-0.82, 0.02, 0.22, 0.66, 0.42, 0.54, UV_ABS, rot_euler=ktilt, pivot_override=kpiv,
               face_tiles={"top": (UV_KEYPAD, 2)})
    # Recessed cash/bill organizer tray beside keypad deck with metallic bezel rim
    ch.add_box(0.08, 0.82, 0.22, 0.64, 0.42, 0.47, UV_ABS,
               face_tiles={"top": UV_CASH})

    # Customer VFD Pole Display Stanchion (sleek round cylindrical steel pole + flanged collar) & Open Bezel Hood framing Props.Register!
    ch.add_cyl((0.0, -0.46, 0.42), (0.0, -0.46, 0.50), 0.13, 0.10, 14, UV_ABS)
    ch.add_cyl((0.0, -0.46, 0.48), (0.0, -0.46, 1.48), 0.055, 0.055, 14, UV_STEEL)
    ch.add_cyl((0.0, -0.46, 1.44), (0.0, -0.46, 1.49), 0.09, 0.07, 12, UV_ABS)
    # Outer open hood frame surrounding (x=-0.61..0.61, y=-0.46, z=1.53..1.87) WITHOUT intersecting inside!
    ch.add_box(-0.68, 0.68, -0.54, -0.38, 1.47, 1.525, UV_ABS)   # bottom visor sill
    ch.add_box(-0.68, 0.68, -0.54, -0.38, 1.875, 1.94, UV_ABS)   # top visor brow
    ch.add_box(-0.68, -0.605, -0.54, -0.38, 1.47, 1.94, UV_ABS)  # left pillar
    ch.add_box(0.605, 0.68, -0.54, -0.38, 1.47, 1.94, UV_ABS)    # right pillar
    o, tc = ch.finish()
    tris[o.name] = tc

    # 2. REG2_Peripherals: 80mm Receipt Printer, Flush Laser Scanner + Pistol Gun, EMV Card Terminal, Coin Dish, Pen Cup
    per = GeoBuilder("REG2_Peripherals", piv, mat, col, smooth=True)

    # A) 80mm Thermal Receipt Printer (right of drawer: x=1.02..1.74, y=-0.20..0.58, z=0..0.64)
    per.add_box(1.02, 1.74, -0.20, 0.58, 0.00, 0.50, UV_ABS, smooth=False)
    per.add_box(1.06, 1.70, -0.16, 0.54, 0.50, 0.64, UV_LAMINATE, smooth=False)
    # Paper feed status strip + serrated tear bar
    per.add_box(1.12, 1.64, 0.54, 0.59, 0.36, 0.46, UV_STEEL, smooth=False)
    per.add_box(1.12, 1.64, 0.14, 0.24, 0.64, 0.68, UV_STEEL, smooth=False)
    # Crisp protruding curled thermal receipt tape strip
    per.add_box(1.18, 1.58, 0.16, 0.19, 0.66, 0.94, UV_RECEIPT, rot_euler=(math.radians(18.0), 0, 0),
                pivot_override=(1.38, 0.18, 0.66), smooth=False,
                face_tiles={"back": UV_RECEIPT, "front": UV_RECEIPT})

    # B) Flush Countertop Optical Barcode Scanner Deck (left of drawer: x=-1.82..-1.04, y=-0.54..0.32, z=0..0.11)
    per.add_box(-1.82, -1.04, -0.54, 0.32, 0.00, 0.075, UV_STEEL, smooth=False)
    per.add_box(-1.74, -1.12, -0.46, 0.22, 0.075, 0.095, UV_ABS, smooth=False)
    # Red ruby optical scanner glass window cleanly set atop
    per.add_box(-1.66, -1.20, -0.38, 0.14, 0.095, 0.110, UV_LASER_GLASS, smooth=False,
                face_tiles={"top": UV_LASER_GLASS})

    # C) Ergonomic Pistol-Grip Handheld Barcode Scanner Docked in Desk Cradle (x=-1.46, y=0.46)
    per.add_cyl((-1.46, 0.52, 0.00), (-1.46, 0.52, 0.06), 0.26, 0.22, 14, UV_ABS)
    per.add_cyl((-1.46, 0.60, 0.05), (-1.46, 0.48, 0.46), 0.05, 0.038, 12, UV_STEEL)
    # Sculpted curved trigger grip + tapered scanner barrel head aimed forward (-Y)
    per.add_cyl((-1.46, 0.49, 0.34), (-1.46, 0.43, 0.64), 0.075, 0.065, 10, UV_RUBBER)
    per.add_cyl((-1.46, 0.50, 0.65), (-1.46, 0.22, 0.72), 0.095, 0.135, 12, UV_ABS)
    per.add_box(-1.57, -1.35, 0.16, 0.24, 0.61, 0.81, UV_LASER_GLASS, smooth=False,
                face_tiles={"front": UV_LASER_GLASS})

    # D) Customer-Facing EMV / NFC Card Reader Terminal on Swivel Pedestal (x=1.36, y=-0.82, facing Customer -Y, tilted -24 deg UP!)
    # Weighted base + upright stanchion + angled keypad unit + privacy hood
    per.add_cyl((1.36, -0.82, 0.00), (1.36, -0.82, 0.06), 0.24, 0.22, 16, UV_STEEL)
    per.add_cyl((1.36, -0.82, 0.06), (1.36, -0.82, 0.56), 0.065, 0.06, 12, UV_STEEL)
    ctilt = (math.radians(-24.0), 0.0, 0.0)
    cpiv = (1.36, -0.82, 0.68)
    per.add_box(1.12, 1.60, -0.92, -0.74, 0.48, 1.02, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False,
                face_tiles={"front": UV_PINPAD})
    # Privacy shield fins left & right of keypad
    per.add_box(1.09, 1.13, -0.98, -0.76, 0.48, 0.84, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False)
    per.add_box(1.59, 1.63, -0.98, -0.76, 0.48, 0.84, UV_ABS, rot_euler=ctilt, pivot_override=cpiv, smooth=False)

    # E) Brushed Steel Customer Coin Saucer (x=0.58, y=-0.82) & Pen Cup Holder (x=-1.10, y=0.56)
    per.add_cyl((0.58, -0.82, 0.00), (0.58, -0.82, 0.05), 0.25, 0.28, 16, UV_STEEL)
    per.add_cyl((0.58, -0.82, 0.04), (0.58, -0.82, 0.065), 0.20, 0.20, 16, UV_RUBBER)
    per.add_cyl((-1.08, 0.56, 0.00), (-1.08, 0.56, 0.34), 0.11, 0.12, 14, UV_ABS)
    per.add_cyl((-1.11, 0.55, 0.26), (-1.03, 0.58, 0.52), 0.018, 0.014, 8, UV_BRASS)
    per.add_cyl((-1.05, 0.54, 0.26), (-1.13, 0.59, 0.50), 0.018, 0.014, 8, UV_STEEL)

    o, tc = per.finish()
    tris[o.name] = tc

    return tris


def render_previews(sc):
    cam = bpy.data.objects.get("CTR2_Cam") or bpy.data.objects.new("CTR2_Cam", bpy.data.cameras.new("CTR2_Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam

    for lname, loc, tgt, energy, sz in (
        ("CTR2_KeyCust", (-3.5, -9.5, 8.2), (0.0, 0.0, 2.2), 3600, 7.0),
        ("CTR2_KeyCash", (3.8, 9.5, 8.0), (0.0, 0.0, 2.2), 3200, 7.0),
        ("CTR2_FillTop", (0.0, 0.0, 11.5), (0.0, 0.0, 2.5), 1800, 8.0),
    ):
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(lname, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    w = bpy.data.worlds.get("ctr2w") or bpy.data.worlds.new("ctr2w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.13, 0.16, 1)
    sc.world = w
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y = 1120, 760

    #Temporarily parent Register to exact world offset relative to Counter (world counter=(-21, 1.85, 17.50) bottom=0.20, reg=(-20.50, 3.50, 17.85))
    # offset x=+0.50, y=+0.35, z=3.30
    reg_objs = [o for o in sc.collection.objects if o.name.startswith("REG2_")]
    for o in reg_objs:
        o.location.x += 0.50
        o.location.y += 0.35
        o.location.z += 3.30

    shots = [
        ("_preview_ctr_reg_customer.png", (3.6, -7.8, 5.2), (0.0, -0.2, 2.3), 32),
        ("_preview_ctr_reg_cashier.png", (-3.8, 7.4, 5.4), (0.0, 0.2, 2.3), 32),
        ("_preview_reg_close_cashier.png", (1.2, 3.1, 4.9), (0.5, 0.35, 3.95), 42),
        ("_preview_reg_close_customer.png", (-0.8, -2.8, 4.8), (0.5, 0.25, 3.95), 42),
    ]
    for fname, cloc, ctgt, lens in shots:
        cam.location = Vector(cloc)
        cam.rotation_euler = (Vector(ctgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        r.filepath = os.path.join(DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Restore Register objects to clean (0,0,0) center for isolated export
    for o in reg_objs:
        o.location.x -= 0.50
        o.location.y -= 0.35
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
            path_mode='AUTO',
            embed_textures=False,
            axis_forward='-Z',
            axis_up='Y',
            use_triangles=True,
            mesh_smooth_type='FACE',
            bake_space_transform=True,
        )


def run():
    sc, mat = ensure_scene_and_mat()
    ctr_t = build_counter_v2(sc, mat)
    reg_t = build_register_v2(sc, mat)
    render_previews(sc)
    export_fbx_group(sc, "CTR2_", "_exp_Counter_V2.fbx")
    export_fbx_group(sc, "REG2_", "_exp_Register_V2.fbx")
    bpy.ops.wm.save_mainfile()
    return {"counter_tris": ctr_t, "register_tris": reg_t}


result = run()
