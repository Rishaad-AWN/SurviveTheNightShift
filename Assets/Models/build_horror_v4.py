"""Builds v4 AAA sculpted organic horror creatures (BackroomEntity, Monster333, Aisle4Thing) + crisp DigitalClock in Blender 5.3.

Generates:
  - _exp_BackroomEntity_v4.fbx  (17 articulated BR_* MeshParts: Kane Pixels Bacteria / Mimic tendril-cable horror, real 3D ribcage, vertebrae, hollow sunken skull + unhinging fanged jaw, 5-fingered scythe hands)
  - _exp_Monster333_v4.fbx      (12 articulated M333_* MeshParts: draped folded rain-slick oilskin coat, hood, gaunt corpse visage, hinged M333_Jaw, 5-finger corpse hands, muddy boots)
  - _exp_Aisle4Thing_v4.fbx     (12 articulated A4_* MeshParts: charred obsidian apex stalker, 7 dorsal spines, split-mandible fanged skull + hinged A4_Jaw, talon claws)
  - _exp_DigitalClock_v4.fbx    (clean beveled retro alarm clock sized cleanly for counter & handheld read)
  - _v4_horror_meta.json        (exact joint pivots, dimensions, eye glint sockets, and DisplayPanel anchor)
  - Close-up EEVEE inspection renders (_preview_v4_*.png)
"""
import os
import json
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

DIR = os.path.dirname(os.path.abspath(__file__))
ATLAS_PATH = os.path.join(DIR, "horror_v4_atlas.png")
BLEND_PATH = os.path.join(DIR, "store_props.blend")


# 4x4 Tile helper (col 0..3 left->right, row 0..3 TOP->BOTTOM matching PIL image space -> flipped for Blender UV)
def tile_uv(col, row):
    u0 = col * 0.25 + 0.015
    u1 = (col + 1) * 0.25 - 0.015
    # Blender V=1 is top (PIL y=0)
    v1 = 1.0 - row * 0.25 - 0.015
    v0 = 1.0 - (row + 1) * 0.25 + 0.015
    return (u0, v0, u1, v1)


# Backroom Entity (Row 0)
UV_BR_WIRE = tile_uv(0, 0)
UV_BR_BONE = tile_uv(1, 0)
UV_BR_ROT = tile_uv(2, 0)
UV_BR_RAG = tile_uv(3, 0)

# Monster 3:33 (Row 1)
UV_M3_COAT = tile_uv(0, 1)
UV_M3_HOOD = tile_uv(1, 1)
UV_M3_SKIN = tile_uv(2, 1)
UV_M3_DARK = tile_uv(3, 1)

# Aisle 4 / Prowler (Row 2)
UV_A4_HIDE = tile_uv(0, 2)
UV_A4_FANG = tile_uv(1, 2)
UV_A4_GUM = tile_uv(2, 2)
UV_A4_VOID = tile_uv(3, 2)

# Digital Clock (Row 3)
UV_CK_CASE = tile_uv(0, 3)
UV_CK_TRIM = tile_uv(1, 3)
UV_CK_GLASS = tile_uv(2, 3)
UV_CK_GRILLE = tile_uv(3, 3)


def noise3(x, y, z, seed=0):
    """Deterministic multi-octave 3D trigonometric noise for organic vertex sculpting."""
    v = (
        math.sin(x * 3.7 + seed * 1.13) * math.cos(y * 4.1 + z * 2.9)
        + 0.55 * math.sin(y * 7.3 - z * 5.9 + seed * 2.71) * math.cos(x * 6.1)
        + 0.28 * math.sin((x + y + z) * 11.7 + seed * 4.33)
    )
    return v / 1.83


class HorrorPartBuilder:
    def __init__(self, name, pivot, mat, col_link, smooth=True):
        self.name = name
        self.pivot = Vector(pivot)
        self.mat = mat
        self.col_link = col_link
        self.smooth = smooth
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def _to_local(self, pt):
        return Vector(pt) - self.pivot

    def _paint_face_uv(self, face, tile, scale=1.0):
        u0, v0, u1, v1 = tile
        du, dv = u1 - u0, v1 - v0
        n = len(face.loops)
        for i, loop in enumerate(face.loops):
            ang = (i / max(1, n)) * math.tau
            fu = 0.5 + 0.42 * math.cos(ang) * scale
            fv = 0.5 + 0.42 * math.sin(ang) * scale
            loop[self.uv_layer].uv = (u0 + fu * du, v0 + fv * dv)

    def _paint_ring_uv(self, faces, seg, tile):
        u0, v0, u1, v1 = tile
        du, dv = u1 - u0, v1 - v0
        rows = max(1, len(faces) // max(1, seg))
        for idx, f in enumerate(faces):
            r = idx // seg
            c = idx % seg
            fu0 = c / seg
            fu1 = (c + 1) / seg
            fv0 = r / rows
            fv1 = (r + 1) / rows
            coords = [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]
            for li, lp in enumerate(f.loops):
                lu, lv = coords[li % 4]
                lp[self.uv_layer].uv = (u0 + lu * du, v0 + lv * dv)

    def add_spline_tube(self, points, radii, seg=12, tile=UV_BR_WIRE, ridge_amp=0.0, ridge_freq=5, noise_amp=0.0, seed=0, cap_ends=True):
        """Lofts a high-res sculpted organic limb, spine, rib, coat fold, or claw along arbitrary 3D points."""
        pts = [self._to_local(p) for p in points]
        n = len(pts)
        if n < 2:
            return
        rings = []
        up_ref = Vector((0, 1, 0.01)).normalized()
        for i, p in enumerate(pts):
            if i == 0:
                tang = (pts[1] - pts[0])
            elif i == n - 1:
                tang = (pts[-1] - pts[-2])
            else:
                tang = (pts[i + 1] - pts[i - 1])
            if tang.length < 1e-5:
                tang = Vector((0, 0, 1))
            tang.normalize()
            if abs(tang.dot(up_ref)) > 0.94:
                up_ref = Vector((1, 0.05, 0)).normalized()
            side = tang.cross(up_ref).normalized()
            up_n = side.cross(tang).normalized()

            rad = radii[i] if isinstance(radii, (list, tuple)) else radii
            if isinstance(rad, (tuple, list)):
                rx, ry = rad[0], rad[1]
            else:
                rx = ry = rad

            ring = []
            for j in range(seg):
                a = (j / seg) * math.tau
                ridge = 1.0 + ridge_amp * math.sin(a * ridge_freq + i * 0.65)
                cx = math.cos(a) * rx * ridge
                cy = math.sin(a) * ry * ridge
                wp = p + side * cx + up_n * cy
                if noise_amp > 0:
                    disp = noise3(wp.x + self.pivot.x, wp.y + self.pivot.y, wp.z + self.pivot.z, seed + i) * noise_amp
                    radial = (side * math.cos(a) + up_n * math.sin(a)).normalized()
                    wp = wp + radial * disp
                ring.append(self.bm.verts.new(wp))
            rings.append(ring)

        u0, v0, u1, v1 = tile
        du, dv = u1 - u0, v1 - v0
        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            t0, t1 = i / (n - 1), (i + 1) / (n - 1)
            for j in range(seg):
                jn = (j + 1) % seg
                try:
                    f = self.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                    f.smooth = self.smooth
                    s0, s1 = j / seg, (j + 1) / seg
                    uvs = [(u0 + s0 * du, v0 + t0 * dv), (u0 + s1 * du, v0 + t0 * dv),
                           (u0 + s1 * du, v0 + t1 * dv), (u0 + s0 * du, v0 + t1 * dv)]
                    for k, lp in enumerate(f.loops):
                        lp[self.uv_layer].uv = uvs[k]
                except ValueError:
                    pass

        if cap_ends:
            for end_ring, flip in ((rings[0], True), (rings[-1], False)):
                center = sum((v.co for v in end_ring), Vector()) / seg
                vc = self.bm.verts.new(center)
                for j in range(seg):
                    jn = (j + 1) % seg
                    verts = (end_ring[jn], end_ring[j], vc) if flip else (end_ring[j], end_ring[jn], vc)
                    try:
                        f = self.bm.faces.new(verts)
                        f.smooth = self.smooth
                        self._paint_face_uv(f, tile, 0.5)
                    except ValueError:
                        pass

    def add_bezier_tube(self, ctrl_pts, radii, steps=10, seg=8, tile=UV_BR_WIRE, ridge_amp=0.0, ridge_freq=5, noise_amp=0.0, seed=0, cap_ends=True):
        """Samples a smooth quadratic/cubic Bezier spline across control points before lofting."""
        vecs = [Vector(p) for p in ctrl_pts]
        sampled_pts, sampled_rads = [], []
        def eval_r(t):
            if isinstance(radii, (int, float)):
                return radii
            if len(radii) == 1:
                return radii[0]
            ft = t * (len(radii) - 1)
            i0 = min(len(radii) - 2, int(ft))
            frac = ft - i0
            a, b = radii[i0], radii[i0 + 1]
            if isinstance(a, (tuple, list)):
                return (a[0] * (1 - frac) + b[0] * frac, a[1] * (1 - frac) + b[1] * frac)
            return a * (1 - frac) + b * frac

        for si in range(steps):
            t = si / max(1, steps - 1)
            u = 1.0 - t
            if len(vecs) == 3:
                p = vecs[0] * (u * u) + vecs[1] * (2 * u * t) + vecs[2] * (t * t)
            elif len(vecs) == 4:
                p = vecs[0] * (u ** 3) + vecs[1] * (3 * u * u * t) + vecs[2] * (3 * u * t * t) + vecs[3] * (t ** 3)
            else:
                # De Casteljau general fallback
                cur = list(vecs)
                while len(cur) > 1:
                    cur = [cur[k].lerp(cur[k + 1], t) for k in range(len(cur) - 1)]
                p = cur[0]
            sampled_pts.append(p)
            sampled_rads.append(eval_r(t))
        self.add_spline_tube(sampled_pts, sampled_rads, seg=seg, tile=tile, ridge_amp=ridge_amp, ridge_freq=ridge_freq, noise_amp=noise_amp, seed=seed, cap_ends=cap_ends)

    def add_sculpted_ellipsoid(self, center, radii, u_seg=18, v_seg=14, tile=UV_BR_BONE,
                               deform_fn=None, noise_amp=0.04, seed=7):
        """Creates an organic deformed UV sphere with optional carving/socket/aperture function."""
        c = self._to_local(center)
        rx, ry, rz = radii
        verts_grid = []
        top_v = self.bm.verts.new(c + Vector((0, 0, rz)))
        bot_v = self.bm.verts.new(c + Vector((0, 0, -rz)))

        for iv in range(1, v_seg):
            phi = (iv / v_seg) * math.pi  # 0 (top) .. pi (bottom)
            sp, cp = math.sin(phi), math.cos(phi)
            ring = []
            for iu in range(u_seg):
                th = (iu / u_seg) * math.tau
                ct, st = math.cos(th), math.sin(th)
                # Point on unit sphere: front in Blender is -Y -> th=-pi/2 or direct
                nx, ny, nz = ct * sp, st * sp, cp
                p = Vector((nx * rx, ny * ry, nz * rz))
                if deform_fn:
                    p = deform_fn(p, Vector((nx, ny, nz)), phi, th)
                if noise_amp != 0:
                    wp = p + self.pivot
                    d = noise3(wp.x * 1.4, wp.y * 1.4, wp.z * 1.4, seed) * noise_amp
                    p += Vector((nx, ny, nz)) * d
                ring.append(self.bm.verts.new(c + p))
            verts_grid.append(ring)

        # Deform poles cleanly too if needed
        if deform_fn:
            top_v.co = c + deform_fn(Vector((0, 0, rz)), Vector((0, 0, 1)), 0.0, 0.0)
            bot_v.co = c + deform_fn(Vector((0, 0, -rz)), Vector((0, 0, -1)), math.pi, 0.0)

        u0, v0, u1, v1 = tile
        du, dv = u1 - u0, v1 - v0

        # Top cap
        r_top = verts_grid[0]
        for iu in range(u_seg):
            iun = (iu + 1) % u_seg
            try:
                f = self.bm.faces.new((top_v, r_top[iu], r_top[iun]))
                f.smooth = self.smooth
                self._paint_face_uv(f, tile, 0.6)
            except ValueError:
                pass

        # Middle quads
        for iv in range(len(verts_grid) - 1):
            r0, r1 = verts_grid[iv], verts_grid[iv + 1]
            tv0, tv1 = iv / v_seg, (iv + 1) / v_seg
            for iu in range(u_seg):
                iun = (iu + 1) % u_seg
                tu0, tu1 = iu / u_seg, (iu + 1) / u_seg
                try:
                    f = self.bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
                    f.smooth = self.smooth
                    uvs = [(u0 + tu0 * du, v0 + tv0 * dv), (u0 + tu0 * du, v0 + tv1 * dv),
                           (u0 + tu1 * du, v0 + tv1 * dv), (u0 + tu1 * du, v0 + tv0 * dv)]
                    for k, lp in enumerate(f.loops):
                        lp[self.uv_layer].uv = uvs[k]
                except ValueError:
                    pass

        # Bottom cap
        r_bot = verts_grid[-1]
        for iu in range(u_seg):
            iun = (iu + 1) % u_seg
            try:
                f = self.bm.faces.new((bot_v, r_bot[iun], r_bot[iu]))
                f.smooth = self.smooth
                self._paint_face_uv(f, tile, 0.6)
            except ValueError:
                pass

    def add_fang(self, base, tip, r_base=0.024, tile=UV_BR_BONE, seg=6):
        pts = [
            base,
            Vector(base).lerp(Vector(tip), 0.55) + Vector((0, -0.015, 0)),
            tip,
        ]
        self.add_spline_tube(pts, [r_base, r_base * 0.55, 0.002], seg=seg, tile=tile, cap_ends=True)

    def add_tendril_wrap(self, p0, p1, count=4, radius=0.032, orbit_r=0.14, turns=1.6, chaos=0.05, tile=UV_BR_WIRE, seed=1):
        rng = random.Random(seed)
        a0 = Vector(p0)
        a1 = Vector(p1)
        axis = (a1 - a0)
        tang = axis.normalized() if axis.length > 1e-4 else Vector((0, 0, 1))
        ref = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((1, 0, 0))
        u_ax = tang.cross(ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        steps = 16
        for k in range(count):
            ph0 = rng.uniform(0, math.tau)
            tw = turns * rng.uniform(0.75, 1.35) * (1 if k % 2 == 0 else -1)
            pts, rads = [], []
            for i in range(steps):
                t = i / (steps - 1)
                c = a0.lerp(a1, t)
                ang = ph0 + t * tw * math.tau
                ro = orbit_r * (0.72 + 0.55 * math.sin(t * math.pi)) + rng.uniform(-chaos, chaos)
                pt = c + u_ax * (math.cos(ang) * ro) + v_ax * (math.sin(ang) * ro)
                pts.append(pt)
                rads.append(radius * rng.uniform(0.65, 1.35) * (1.0 - 0.35 * abs(t - 0.5)))
            self.add_spline_tube(pts, rads, seg=6, tile=tile, cap_ends=True)

    def add_box(self, center, size, tile=UV_CK_CASE, rot_euler=(0, 0, 0), bevel_amt=0.0):
        existing = set(self.bm.faces)
        c = self._to_local(center)
        sx, sy, sz = size
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        rot = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
        mat = Matrix.Translation(c) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(self.bm, matrix=mat, verts=verts)
        if bevel_amt > 0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel_amt, segments=2, affect='EDGES')
        for f in self.bm.faces:
            if f not in existing:
                f.smooth = self.smooth
                self._paint_face_uv(f, tile, 0.88)

    def finish(self):
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        tri_count = len(self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.materials.append(self.mat)
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.pivot
        self.col_link.objects.link(obj)
        assert tri_count <= 9500, f"{self.name} exceeded Roblox 10k tri cap ({tri_count})"
        return obj, tri_count


def ensure_horror_v4_material():
    mat = bpy.data.materials.get("HorrorV4Mat") or bpy.data.materials.new("HorrorV4Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(ATLAS_PATH, check_existing=True)
    img.reload()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_scene(name):
    if name in bpy.data.scenes:
        sc = bpy.data.scenes[name]
        for o in list(sc.collection.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        sc = bpy.data.scenes.new(name)
    # Rename any legacy OverhaulV3/Week4 objects with overlapping names so v4 objects never get .001 suffixes
    prefixes = ("BR_", "M333_", "A4_", "DigitalClock_", "V4Cam", "V4_")
    for o in list(bpy.data.objects):
        if o.name.startswith(prefixes):
            legacy = "OLD_" + o.name
            if legacy in bpy.data.objects:
                bpy.data.objects.remove(bpy.data.objects[legacy], do_unlink=True)
            o.name = legacy
    for m in list(bpy.data.meshes):
        if m.name.startswith(prefixes) and m.users == 0:
            bpy.data.meshes.remove(m)
    return sc


def build_backroom_entity(sc, mat, ox=0.0):
    """Sculpts 17-part BackroomEntity (Kane Pixels Bacteria wires + 3D ribcage + hollowed skull + jaw + 5-finger scythe hands)."""
    col = sc.collection
    parts = {}
    meta = {}

    def mk(name, piv):
        return HorrorPartBuilder(name, (piv[0] + ox, piv[1], piv[2]), mat, col, smooth=True)

    # 1. LowerTorso (pelvis + torn hazmat rag + dangling tendril roots)
    pb = mk("BR_LowerTorso", (0, 0.04, 3.92))
    pb.add_sculpted_ellipsoid((ox, 0.04, 3.92), (0.58, 0.34, 0.42), 18, 12, UV_BR_BONE,
                              deform_fn=lambda p, n, ph, th: Vector((p.x * (1.12 if p.z > 0 else 0.82), p.y * 0.9, p.z)),
                              noise_amp=0.05, seed=11)
    pb.add_bezier_tube([(ox, 0.16, 3.60), (ox, 0.10, 3.98), (ox, 0.08, 4.38)], [0.16, 0.15, 0.14], steps=8, seg=10, tile=UV_BR_BONE, noise_amp=0.03)
    # Torn decaying hazmat cloth shroud hanging diagonally on right hip
    pb.add_bezier_tube([(ox + 0.54, 0.05, 4.18), (ox + 0.62, -0.04, 3.60), (ox + 0.50, 0.06, 2.94)],
                       [(0.24, 0.07), (0.32, 0.07), (0.12, 0.03)], steps=10, seg=10, tile=UV_BR_RAG, ridge_amp=0.16, ridge_freq=4)
    pb.add_tendril_wrap((ox, 0.04, 4.25), (ox, 0.08, 2.75), count=8, radius=0.028, orbit_r=0.40, turns=0.6, chaos=0.12, tile=UV_BR_WIRE, seed=21)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, 0.04, 3.92]

    # 2. UpperTorso (Hunched 3D carved Ribcage + Vertebra Spine + Chaos Cable Nest off left shoulder!)
    pb = mk("BR_UpperTorso", (0, -0.02, 4.42))
    # Pitch-black hollowed inner visceral core (so gaps between 3D ribs look infinitely deep!)
    pb.add_sculpted_ellipsoid((ox, 0.04, 5.22), (0.54, 0.34, 0.84), 16, 12, UV_A4_VOID, noise_amp=0.04, seed=19)
    # Central articulated sternum
    pb.add_spline_tube([(ox, -0.34, 4.82), (ox, -0.38, 5.45), (ox, -0.28, 6.08)],
                       [0.09, 0.13, 0.15], seg=10, tile=UV_BR_BONE, noise_amp=0.02)
    # Spine column + projecting spinous dorsal knobs along the back (+Y)
    spine_pts = [(ox, 0.28, 4.32 + k * 0.24) for k in range(9)]
    for k, sp in enumerate(spine_pts):
        pb.add_sculpted_ellipsoid((sp[0], sp[1] + 0.05 * math.sin(k * 0.4), sp[2]), (0.14, 0.13, 0.12), 10, 8, UV_BR_BONE, noise_amp=0.02, seed=k)
        pb.add_spline_tube([sp, (sp[0], sp[1] + 0.24, sp[2] + 0.06)], [0.05, 0.015], seg=6, tile=UV_BR_BONE)
    # 7 pairs of REAL 3D curved ribs wrapping around the dark cavity!
    for ri in range(7):
        t = ri / 6.0
        z_b = 4.55 + t * 1.48
        w = 0.62 + 0.36 * math.sin(t * math.pi * 0.92)
        d = 0.38 + 0.14 * math.sin(t * math.pi)
        for sgn in (-1, 1):
            # Subtle asymmetry so horror reads organic/distorted
            asym = 1.0 + (0.08 if sgn < 0 else -0.05) * math.sin(ri * 1.3)
            rib_pts = [
                (ox + sgn * 0.10, 0.28, z_b + 0.08),
                (ox + sgn * w * 0.72 * asym, 0.14, z_b + 0.02),
                (ox + sgn * w * asym, -0.14, z_b - 0.10),
                (ox + sgn * w * 0.56, -0.36, z_b - 0.18),
                (ox + sgn * 0.09, -0.34, z_b - 0.12 if ri < 5 else z_b - 0.22),
            ]
            pb.add_spline_tube(rib_pts, [0.055, 0.052, 0.048, 0.044, 0.036], seg=8, tile=UV_BR_BONE, noise_amp=0.012, seed=ri * 3 + sgn)
    # Clavicles & chaotic Kane Pixels black wire/tendril nest flaring off hunched left shoulder!
    for sgn in (-1, 1):
        pb.add_bezier_tube([(ox + sgn * 0.12, -0.25, 6.08), (ox + sgn * 0.56, -0.16, 6.18), (ox + sgn * 0.96, -0.06, 6.04)],
                           [0.055, 0.065, 0.075], steps=9, seg=8, tile=UV_BR_BONE)
    pb.add_tendril_wrap((ox - 0.32, 0.10, 4.45), (ox - 0.88, 0.04, 6.28), count=12, radius=0.032, orbit_r=0.30, turns=1.6, chaos=0.09, tile=UV_BR_WIRE, seed=31)
    pb.add_tendril_wrap((ox + 0.32, 0.08, 4.50), (ox + 0.84, -0.02, 6.16), count=9, radius=0.028, orbit_r=0.25, turns=1.3, chaos=0.08, tile=UV_BR_WIRE, seed=32)
    # Dense asymmetrical Kane Pixels twisted cable coils rising smoothly over hunched trapezius/left shoulder
    cable_specs = [
        ((-0.42, 0.18, 5.95), (-0.98, 0.32, 6.62), (-0.72, 0.52, 7.12), (-0.36, 0.22, 6.85), 0.038),
        ((-0.28, 0.20, 6.02), (-1.12, 0.18, 6.45), (-1.28, 0.42, 6.95), (-0.95, 0.60, 7.38), 0.034),
        ((-0.10, 0.22, 6.08), (-0.52, 0.48, 6.82), (-0.82, 0.58, 7.35), (-0.42, 0.40, 7.62), 0.030),
        ((0.25, 0.20, 5.98), (0.78, 0.38, 6.52), (0.98, 0.52, 6.98), (0.62, 0.36, 7.22), 0.032),
        ((-0.55, 0.12, 5.82), (-1.24, -0.04, 6.28), (-1.34, 0.24, 6.72), (-1.04, 0.46, 6.88), 0.028),
        ((0.10, 0.22, 5.90), (-0.28, 0.52, 6.48), (-0.65, 0.64, 6.90), (-0.18, 0.48, 7.18), 0.030),
    ]
    for c0, c1, c2, c3, cr in cable_specs:
        p0 = (ox + c0[0], c0[1], c0[2])
        p1 = (ox + c1[0], c1[1], c1[2])
        p2 = (ox + c2[0], c2[1], c2[2])
        p3 = (ox + c3[0], c3[1], c3[2])
        pb.add_bezier_tube([p0, p1, p2, p3], [cr, cr * 0.85, cr * 0.65, cr * 0.32], steps=12, seg=7, tile=UV_BR_WIRE)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, -0.02, 4.42]

    # 3. Neck (crane-like arched vertebrae + wrapped black wire cords)
    pb = mk("BR_Neck", (0, -0.10, 6.30))
    for k in range(5):
        pb.add_sculpted_ellipsoid((ox - 0.02 * k, -0.10 - k * 0.06, 6.28 + k * 0.18), (0.13, 0.14, 0.10), 10, 8, UV_BR_BONE, noise_amp=0.02, seed=40 + k)
    pb.add_tendril_wrap((ox, -0.10, 6.22), (ox - 0.04, -0.32, 7.05), count=7, radius=0.024, orbit_r=0.14, turns=1.7, chaos=0.03, tile=UV_BR_WIRE, seed=45)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, -0.10, 6.30]

    # 4. Head (Elongated asymmetrical desiccated skull with DEEP sunken black eye sockets & flared wire tendrils & needle teeth!)
    hx, hy, hz = ox, -0.36, 7.26
    pb = mk("BR_Head", (0, hy, hz))
    def skull_deform(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        if z < -0.10 and y < 0:
            x *= 0.72
            y *= 1.15
        if -0.22 < z < 0.02 and y < -0.08:
            x *= 0.82
        if z > 0.20:
            x += 0.06 * math.sin(z * 5.0)
        for ex in (-0.17, 0.17):
            d_eye = math.hypot((x - ex) * 1.1, (z - 0.06) * 1.25)
            if y < -0.10 and d_eye < 0.165:
                depth = (1.0 - (d_eye / 0.165) ** 2) * 0.24
                y += depth
        if y < -0.15 and abs(x) < 0.055 and -0.12 < z < 0.02:
            y += 0.10
        return Vector((x, y, z))

    pb.add_sculpted_ellipsoid((hx, hy, hz), (0.44, 0.56, 0.62), 26, 18, UV_BR_BONE, deform_fn=skull_deform, noise_amp=0.032, seed=55)
    for sx in (-0.17, 0.17):
        pb.add_sculpted_ellipsoid((hx + sx, hy - 0.34, hz + 0.06), (0.115, 0.08, 0.115), 10, 8, UV_A4_VOID, noise_amp=0.0)
    pb.add_sculpted_ellipsoid((hx, hy - 0.34, hz - 0.32), (0.20, 0.18, 0.16), 12, 8, UV_A4_VOID, noise_amp=0.0)
    for ti in range(10):
        ang = -0.95 + (ti / 9.0) * 1.90
        tx = hx + math.sin(ang) * 0.22
        ty = hy - 0.38 - math.cos(ang) * 0.18
        fl = 0.12 + (0.04 if ti in (1, 4, 5, 8) else 0.0)
        pb.add_fang((tx, ty, hz - 0.34), (tx * 0.99 + ox * 0.01, ty - 0.01, hz - 0.34 - fl), 0.022, UV_A4_FANG)
    # Smooth multi-point Bezier wire coils arcing back from skull crown
    for ti in range(7):
        u = (ti - 3) / 3.0
        fx = hx + u * 0.30
        pb.add_bezier_tube([
            (fx, hy + 0.12, hz + 0.42),
            (fx + u * 0.24, hy + 0.58, hz + 0.64 + (ti % 2) * 0.14),
            (fx + u * 0.42, hy + 0.96, hz + 0.36 - (ti % 3) * 0.16),
            (fx + u * 0.28, hy + 1.12, hz - 0.12),
        ], [0.034, 0.024, 0.014, 0.005], steps=10, seg=6, tile=UV_BR_WIRE)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, hy, hz]

    # 5. BR_Jaw (Pivot at back of jaw! Unhinging mandible + needle fangs)
    jx, jy, jz = ox, -0.32, 6.86
    pb = mk("BR_Jaw", (0, jy, jz))
    pb.add_spline_tube([
        (ox - 0.28, jy - 0.02, jz + 0.08),
        (ox - 0.22, jy - 0.36, jz - 0.18),
        (ox, jy - 0.56, jz - 0.24),
        (ox + 0.22, jy - 0.36, jz - 0.18),
        (ox + 0.28, jy - 0.02, jz + 0.08),
    ], [0.075, 0.068, 0.082, 0.068, 0.075], seg=9, tile=UV_BR_BONE, noise_amp=0.015, seed=61)
    pb.add_sculpted_ellipsoid((ox, jy - 0.32, jz - 0.16), (0.18, 0.18, 0.06), 10, 6, UV_A4_VOID, noise_amp=0.01)
    for ti in range(9):
        ang = -0.88 + (ti / 8.0) * 1.76
        bx = ox + math.sin(ang) * 0.20
        by = jy - 0.33 - math.cos(ang) * 0.17
        bz = jz - 0.16
        pb.add_fang((bx, by, bz), (bx, by - 0.01, bz + 0.11 + (0.03 if ti % 3 == 0 else 0)), 0.020, UV_A4_FANG)
    pb.add_tendril_wrap((ox - 0.22, jy - 0.28, jz + 0.12), (ox - 0.16, jy - 0.42, jz - 0.20), count=3, radius=0.014, orbit_r=0.03, turns=0.4, tile=UV_BR_WIRE, seed=64)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, jy, jz]

    # 6-11. Arms & 5-fingered Scythe Claws (Charred bone + twisted black wires — NO red spheres!)
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.98, -0.06, 6.04)
        el = (ox + sgn * 1.14, 0.04, 4.18)
        wr = (ox + sgn * 1.20, -0.14, 2.26)
        pb = mk(f"BR_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_sculpted_ellipsoid(sh, (0.14, 0.14, 0.16), 10, 8, UV_BR_WIRE, noise_amp=0.025, seed=70 + sgn)
        pb.add_bezier_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.05, 0.04, 0)), el], [0.12, 0.088, 0.11], steps=10, seg=10, tile=UV_BR_BONE, ridge_amp=0.12, ridge_freq=5, noise_amp=0.012)
        pb.add_tendril_wrap(sh, el, count=5, radius=0.025, orbit_r=0.12, turns=1.6, chaos=0.03, tile=UV_BR_WIRE, seed=72 + sgn)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"BR_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid((el[0], el[1] + 0.04, el[2]), (0.11, 0.13, 0.12), 10, 8, UV_BR_WIRE, noise_amp=0.02)
        pb.add_bezier_tube([(el[0], el[1] + 0.05, el[2]), (el[0] + sgn * 0.06, el[1] + 0.22, el[2] + 0.10), (el[0] + sgn * 0.09, el[1] + 0.34, el[2] + 0.18)], [0.045, 0.022, 0.006], steps=8, seg=6, tile=UV_BR_BONE)
        pb.add_bezier_tube([el, Vector(el).lerp(Vector(wr), 0.5) + Vector((0, -0.04, 0)), wr],
                           [0.095, 0.072, 0.088], steps=10, seg=10, tile=UV_BR_BONE, noise_amp=0.012)
        pb.add_tendril_wrap(el, wr, count=4, radius=0.022, orbit_r=0.095, turns=1.8, chaos=0.03, tile=UV_BR_WIRE, seed=76 + sgn)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [el[0] - ox, el[1], el[2]]

        pb = mk(f"BR_{side}Hand", (wr[0] - ox, wr[1], wr[2]))
        pb.add_sculpted_ellipsoid((wr[0], wr[1] - 0.02, wr[2] - 0.18), (0.13, 0.075, 0.20), 12, 8, UV_BR_WIRE, noise_amp=0.018)
        pb.add_bezier_tube([
            (wr[0] - sgn * 0.09, wr[1] - 0.04, wr[2] - 0.14),
            (wr[0] - sgn * 0.20, wr[1] - 0.14, wr[2] - 0.38),
            (wr[0] - sgn * 0.12, wr[1] - 0.22, wr[2] - 0.60),
        ], [0.032, 0.020, 0.004], steps=8, seg=6, tile=UV_BR_BONE)
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            bx = wr[0] + u * 0.10
            fl = 0.74 + (0.16 if fi in (1, 2) else 0.0)
            pb.add_bezier_tube([
                (bx, wr[1] - 0.02, wr[2] - 0.34),
                (bx + u * 0.06, wr[1] - 0.12, wr[2] - 0.34 - fl * 0.55),
                (bx + u * 0.04, wr[1] - 0.26, wr[2] - 0.34 - fl),
            ], [0.028, 0.016, 0.004], steps=9, seg=6, tile=UV_BR_BONE)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [wr[0] - ox, wr[1], wr[2]]

    # 12-17. Legs & 3-Toed Clawed Feet (rest on Z = 0.0)
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.42, 0.04, 3.80)
        kn = (ox + sgn * 0.48, -0.06, 2.02)
        an = (ox + sgn * 0.46, 0.08, 0.24)
        pb = mk(f"BR_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_sculpted_ellipsoid(hp, (0.15, 0.15, 0.16), 10, 8, UV_BR_WIRE, noise_amp=0.02)
        pb.add_bezier_tube([hp, Vector(hp).lerp(Vector(kn), 0.5) + Vector((0, -0.04, 0)), kn],
                           [0.145, 0.115, 0.125], steps=10, seg=10, tile=UV_BR_BONE, ridge_amp=0.10, ridge_freq=5, noise_amp=0.015)
        pb.add_tendril_wrap(hp, kn, count=4, radius=0.026, orbit_r=0.14, turns=1.4, tile=UV_BR_WIRE, seed=80 + sgn)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"BR_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        pb.add_sculpted_ellipsoid(kn, (0.12, 0.13, 0.12), 10, 8, UV_BR_WIRE, noise_amp=0.02)
        pb.add_bezier_tube([kn, Vector(kn).lerp(Vector(an), 0.5) + Vector((0, 0.05, 0)), an],
                           [0.115, 0.085, 0.088], steps=10, seg=10, tile=UV_BR_BONE, noise_amp=0.012)
        pb.add_tendril_wrap(kn, an, count=4, radius=0.022, orbit_r=0.10, turns=1.6, tile=UV_BR_WIRE, seed=85 + sgn)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [kn[0] - ox, kn[1], kn[2]]

        pb = mk(f"BR_{side}Foot", (an[0] - ox, an[1], an[2]))
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.12, 0.14), (0.12, 0.22, 0.11), 10, 8, UV_BR_WIRE)
        for ti in (-1, 0, 1):
            pb.add_bezier_tube([
                (an[0] + ti * 0.07, an[1] - 0.16, 0.12),
                (an[0] + ti * 0.11, an[1] - 0.44, 0.09),
                (an[0] + ti * 0.13, an[1] - 0.62, 0.02),
            ], [0.040, 0.024, 0.005], steps=8, seg=6, tile=UV_BR_BONE)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [an[0] - ox, an[1], an[2]]

    meta["_EyeGlints"] = [
        [-0.17, hy - 0.31, hz + 0.06],
        [0.17, hy - 0.31, hz + 0.06],
    ]
    return parts, meta


def build_monster333(sc, mat, ox=8.0):
    """Sculpts 12-part Monster333 (Folded wet oilskin trenchcoat + hood + sunken gaunt corpse face + M333_Jaw + 5-finger corpse hands + boots)."""
    col = sc.collection
    parts = {}
    meta = {}

    def mk(name, piv):
        return HorrorPartBuilder(name, (piv[0] + ox, piv[1], piv[2]), mat, col, smooth=True)

    # 1. M333_Torso (Dramatically pleated draped rain trenchcoat with upturned lapels, storm shoulder cape covering arm tops, belt, buckled waist)
    pb = mk("M333_Torso", (0, -0.05, 5.45))
    coat_rings = []
    segs = 34
    levels = [
        (2.05, 1.42, 1.06, 0.18, 7, -0.10),  # ragged hem
        (2.85, 1.22, 0.90, 0.14, 7, -0.06),
        (3.75, 0.98, 0.72, 0.09, 6, -0.04),
        (4.55, 0.78, 0.56, 0.04, 5, -0.03),  # cinched waist
        (5.38, 0.96, 0.64, 0.03, 5, -0.07),
        (6.22, 1.24, 0.72, 0.03, 4, -0.13),  # broad draped shoulders hiding upper arm joints!
        (6.78, 0.76, 0.50, 0.03, 4, -0.18),  # shoulder slope to neck
    ]
    bm = pb.bm
    uv = pb.uv_layer
    for li, (zc, rx, ry, fold_a, fold_f, yc) in enumerate(levels):
        ring = []
        for s in range(segs):
            a = (s / segs) * math.tau
            fold = 1.0 + fold_a * math.sin(a * fold_f + li * 0.45) + 0.04 * math.cos(a * 11)
            front_align = max(0.0, -math.sin(a))
            notch = (front_align ** 4) * 0.16 if li < 3 else 0.0
            px = math.cos(a) * rx * fold + notch * (0.26 if math.cos(a) >= 0 else -0.26)
            py = yc + math.sin(a) * ry * fold
            pz = zc + (0.12 * math.sin(a * 9 + 1.2) if li == 0 else 0.0)
            wp = Vector((ox + px, py, pz))
            pz += noise3(wp.x, wp.y, wp.z, 200 + li) * 0.035
            ring.append(bm.verts.new(pb._to_local((ox + px, py, pz))))
        coat_rings.append(ring)

    u0, v0, u1, v1 = UV_M3_COAT
    du, dv = u1 - u0, v1 - v0
    for li in range(len(coat_rings) - 1):
        r0, r1 = coat_rings[li], coat_rings[li + 1]
        t0, t1 = li / (len(coat_rings) - 1), (li + 1) / (len(coat_rings) - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = True
            s0, s1 = s / segs, (s + 1) / segs
            for k, lp in enumerate(f.loops):
                lu, lv = ((s0, t0), (s1, t0), (s1, t1), (s0, t1))[k]
                lp[uv].uv = (u0 + lu * du, v0 + lv * dv)
    # Shoulder rain-cape yoke arching over left & right deltoids (completely shields UpperArm sockets!)
    pb.add_sculpted_ellipsoid((ox, -0.15, 6.46), (1.22, 0.56, 0.34), 22, 10, UV_M3_COAT, noise_amp=0.03, seed=205)
    # Front folded overlapping coat storm lapels
    for sgn in (-1, 1):
        pb.add_bezier_tube([
            (ox + sgn * 0.28, -0.58, 6.72),
            (ox + sgn * 0.38, -0.72, 5.75),
            (ox + sgn * 0.22, -0.60, 4.65),
        ], [(0.22, 0.06), (0.28, 0.06), (0.18, 0.05)], steps=8, seg=8, tile=UV_M3_COAT)
    # Asymmetric high upturned trench collar around neck
    collar_pts = [
        (ox - 0.36, -0.44, 6.68),
        (ox - 0.48, -0.12, 7.12),
        (ox, 0.28, 7.26),
        (ox + 0.48, -0.12, 7.15),
        (ox + 0.36, -0.44, 6.68),
    ]
    pb.add_bezier_tube(collar_pts, [(0.14, 0.24)] * 5, steps=12, seg=8, tile=UV_M3_COAT, noise_amp=0.022)
    # Cinched waist belt + tarnished buckle
    belt_pts = [(ox + math.cos(a) * 0.80, -0.03 + math.sin(a) * 0.58, 4.58) for a in [i * math.tau / 18 for i in range(19)]]
    pb.add_spline_tube(belt_pts, [0.08] * len(belt_pts), seg=6, tile=UV_M3_DARK, cap_ends=False)
    pb.add_box((ox, -0.63, 4.58), (0.24, 0.08, 0.19), UV_M3_DARK, bevel_amt=0.02)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, -0.05, 5.45]

    # 2. M333_Head (Overhanging shadowed rain hood cowl + sunken gaunt pale corpse skull + upper teeth)
    hx, hy, hz = ox, -0.26, 7.62
    pb = mk("M333_Head", (0, hy, hz))
    def m3_face_deform(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        if z < -0.10 and y < 0:
            x *= 0.78
            y *= 1.12
        for ex in (-0.19, 0.19):
            de = math.hypot((x - ex) * 1.1, (z - 0.12) * 1.15)
            if y < -0.08 and de < 0.18:
                y += (1.0 - (de / 0.18) ** 2) * 0.26
        if y < -0.14 and abs(x) < 0.05 and -0.08 < z < 0.06:
            y += 0.08
        return Vector((x, y, z))
    pb.add_sculpted_ellipsoid((hx, hy - 0.06, hz), (0.44, 0.50, 0.62), 24, 16, UV_M3_SKIN, deform_fn=m3_face_deform, noise_amp=0.025, seed=211)
    # Draped heavy hood framing cheeks & projecting brow peak forward!
    def m3_hood_deform(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        if y < -0.20:
            # Open front viewing cavity around face while keeping upper brow overhanging!
            if z > 0.22:
                y -= 0.26 * (z - 0.22)
                z -= 0.10 * max(0.0, -y - 0.25)
            else:
                y += 0.28
        if z > 0.45 and y > 0.0:
            z += 0.16
            y += 0.10
        return Vector((x, y, z))
    pb.add_sculpted_ellipsoid((hx, hy + 0.08, hz + 0.08), (0.64, 0.70, 0.78), 24, 18, UV_M3_COAT,
                              deform_fn=m3_hood_deform, noise_amp=0.038, seed=212)
    for ex in (-0.19, 0.19):
        pb.add_sculpted_ellipsoid((hx + ex, hy - 0.36, hz + 0.12), (0.12, 0.09, 0.12), 10, 8, UV_A4_VOID, noise_amp=0.0)
    pb.add_sculpted_ellipsoid((hx, hy - 0.36, hz - 0.28), (0.22, 0.20, 0.16), 12, 8, UV_A4_VOID, noise_amp=0.0)
    for ti in range(8):
        ang = -0.82 + (ti / 7.0) * 1.64
        tx = hx + math.sin(ang) * 0.19
        ty = hy - 0.36 - math.cos(ang) * 0.16
        pb.add_fang((tx, ty, hz - 0.30), (tx, ty, hz - 0.42), 0.022, UV_A4_FANG)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, hy, hz]

    # 3. M333_Jaw (Smoothly contoured corpse mandible!)
    jx, jy, jz = ox, -0.32, 7.22
    pb = mk("M333_Jaw", (0, jy, jz))
    pb.add_bezier_tube([
        (ox - 0.24, jy + 0.02, jz + 0.06),
        (ox - 0.18, jy - 0.26, jz - 0.18),
        (ox, jy - 0.42, jz - 0.26),
        (ox + 0.18, jy - 0.26, jz - 0.18),
        (ox + 0.24, jy + 0.02, jz + 0.06),
    ], [0.075, 0.078, 0.095, 0.078, 0.075], steps=12, seg=8, tile=UV_M3_SKIN, noise_amp=0.015)
    for ti in range(7):
        ang = -0.75 + (ti / 6.0) * 1.50
        bx, by = ox + math.sin(ang) * 0.16, jy - 0.24 - math.cos(ang) * 0.15
        pb.add_fang((bx, by, jz - 0.16), (bx, by, jz - 0.05), 0.018, UV_A4_FANG)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, jy, jz]

    # 4-7. Arms (Rounded deltoid tucked inside rain cape + wrinkled oilskin sleeves + pale corpse hands!)
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.96, -0.14, 6.12)
        el = (ox + sgn * 1.12, -0.16, 4.42)
        wr = (ox + sgn * 1.14, -0.34, 2.74)
        pb = mk(f"M333_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_sculpted_ellipsoid(sh, (0.28, 0.28, 0.28), 12, 10, UV_M3_COAT, noise_amp=0.02)
        pb.add_bezier_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.04, 0, 0)), el], [0.28, 0.26, 0.24], steps=10, seg=14, tile=UV_M3_COAT, ridge_amp=0.08, ridge_freq=5, noise_amp=0.018)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"M333_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid(el, (0.24, 0.24, 0.22), 10, 8, UV_M3_COAT, noise_amp=0.015)
        cuff = Vector(el).lerp(Vector(wr), 0.85)
        pb.add_bezier_tube([el, Vector(el).lerp(cuff, 0.5), cuff], [0.24, 0.22, 0.26], steps=10, seg=14, tile=UV_M3_COAT, ridge_amp=0.08, ridge_freq=5, noise_amp=0.015)
        pb.add_sculpted_ellipsoid((wr[0], wr[1], wr[2] - 0.12), (0.14, 0.08, 0.20), 10, 8, UV_M3_SKIN)
        pb.add_bezier_tube([(wr[0] - sgn * 0.08, wr[1], wr[2] - 0.12), (wr[0] - sgn * 0.14, wr[1] - 0.05, wr[2] - 0.23), (wr[0] - sgn * 0.18, wr[1] - 0.10, wr[2] - 0.34)], [0.032, 0.020, 0.010], steps=7, seg=6, tile=UV_M3_SKIN)
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            fx = wr[0] + u * 0.09
            pb.add_bezier_tube([
                (fx, wr[1], wr[2] - 0.28),
                (fx + u * 0.04, wr[1] - 0.06, wr[2] - 0.50),
                (fx + u * 0.03, wr[1] - 0.15, wr[2] - 0.68),
            ], [0.026, 0.018, 0.008], steps=8, seg=6, tile=UV_M3_SKIN)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [el[0] - ox, el[1], el[2]]

    # 8-11. Legs (Dark trousers running CONTINUOUSLY into heavy cuffed wet storm boots at Z=0.0 — zero ankle air gap!)
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.44, -0.02, 3.85)
        kn = (ox + sgn * 0.44, -0.04, 1.98)
        an = (ox + sgn * 0.44, 0.02, 0.22)
        pb = mk(f"M333_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_bezier_tube([hp, Vector(hp).lerp(Vector(kn), 0.5), kn], [0.27, 0.24, 0.21], steps=9, seg=12, tile=UV_M3_HOOD, ridge_amp=0.06, ridge_freq=4)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"M333_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        # Continuous trouser/boot shaft running down into boot at z=0.14
        pb.add_bezier_tube([kn, (an[0], an[1], 1.10), (an[0], an[1], 0.14)], [0.20, 0.21, 0.23], steps=10, seg=12, tile=UV_M3_DARK, ridge_amp=0.05, ridge_freq=5)
        # Rolled heavy rain boot cuff collar at z=0.58..0.82
        pb.add_sculpted_ellipsoid((an[0], an[1], 0.72), (0.25, 0.25, 0.14), 12, 8, UV_M3_DARK, noise_amp=0.02)
        # Rounded boot toe vamp + flat lugged sole grounded at Z=0.0
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.18, 0.24), (0.20, 0.36, 0.18), 14, 10, UV_M3_DARK, noise_amp=0.015)
        pb.add_box((an[0], an[1] - 0.18, 0.09), (0.34, 0.68, 0.18), UV_M3_DARK, bevel_amt=0.03)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [kn[0] - ox, kn[1], kn[2]]

    meta["_EyeGlints"] = [
        [-0.19, hy - 0.34, hz + 0.12],
        [0.19, hy - 0.34, hz + 0.12],
    ]
    return parts, meta


def build_aisle4_thing(sc, mat, ox=-8.0):
    """Sculpts 12-part Aisle4Thing / NightProwler / ForestStalker (Charred obsidian predator, dorsal spines, split-mandible skull + A4_Jaw, talon claws)."""
    col = sc.collection
    parts = {}
    meta = {}

    def mk(name, piv):
        return HorrorPartBuilder(name, (piv[0] + ox, piv[1], piv[2]), mat, col, smooth=True)

    # 1. A4_Torso (Hyper-lean apex obsidian chest + sculpted pelvic hip crest + arched cervical neck bridge up INTO head + 7 curved dorsal spine blades!)
    pb = mk("A4_Torso", (0, -0.04, 5.55))
    pb.add_bezier_tube([
        (ox, 0.04, 3.72),
        (ox, 0.02, 4.35),
        (ox, -0.06, 5.20),
        (ox, -0.18, 6.20),
        (ox, -0.26, 6.72),
        (ox, -0.34, 7.22),
        (ox, -0.37, 7.52),
    ], [
        (0.48, 0.34),  # pelvic iliac hip cradle
        (0.36, 0.25),  # sunken wasp waist
        (0.68, 0.38),  # mid ribcage
        (0.92, 0.44),  # broad predatory chest/deltoid yoke
        (0.46, 0.34),  # sloped trapezius collar
        (0.24, 0.24),  # arched cervical neck column
        (0.22, 0.22),  # anchored right inside base of skull!
    ], steps=20, seg=18, tile=UV_A4_HIDE, ridge_amp=0.10, ridge_freq=6, noise_amp=0.022)
    # Sculpted tapered deltoid caps on torso chest so UpperArms socket organically!
    for sgn in (-1, 1):
        pb.add_sculpted_ellipsoid((ox + sgn * 0.72, -0.18, 6.22), (0.24, 0.24, 0.21), 12, 10, UV_A4_HIDE, noise_amp=0.02, seed=302 + sgn)
        pb.add_sculpted_ellipsoid((ox + sgn * 0.34, 0.02, 3.88), (0.18, 0.20, 0.18), 10, 8, UV_A4_HIDE, noise_amp=0.015)
        pb.add_bezier_tube([
            (ox + sgn * 0.16, -0.32, 6.32),
            (ox + sgn * 0.14, -0.38, 6.88),
            (ox + sgn * 0.12, -0.40, 7.36),
        ], [0.065, 0.055, 0.048], steps=8, seg=7, tile=UV_A4_HIDE)
    # 5 pairs of taut rib/sinew cords wrapping abdomen
    for ri in range(5):
        z_r = 4.42 + ri * 0.35
        for sgn in (-1, 1):
            w = 0.40 + ri * 0.09
            pb.add_bezier_tube([
                (ox + sgn * 0.08, 0.26, z_r + 0.06),
                (ox + sgn * w, -0.02, z_r),
                (ox + sgn * 0.06, -0.32, z_r - 0.08),
            ], [0.050, 0.058, 0.040], steps=9, seg=7, tile=UV_A4_HIDE)
    # 8 sharp curved dorsal spine fins curving smoothly along spine & neck!
    for si in range(8):
        zb = 4.18 + si * 0.38
        yc = 0.24 - si * 0.055
        pb.add_bezier_tube([
            (ox, yc, zb),
            (ox, yc + 0.32 + (si % 2) * 0.08, zb + 0.16),
            (ox, yc + 0.60 + (si % 2) * 0.12, zb + 0.34),
        ], [0.072, 0.038, 0.004], steps=8, seg=6, tile=UV_A4_FANG)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, -0.04, 5.55]

    # 2. A4_Head (Swept predator horn cranium, angular elongated muzzle, sunken slit sockets, wicked jagged fangs)
    hx, hy, hz = ox, -0.38, 7.62
    pb = mk("A4_Head", (0, hy, hz))
    def a4_head_deform(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        if y < 0:
            x *= (0.72 + 0.26 * max(-1, z))
            y *= 1.24
        if y > 0 and z > 0.08:
            z += y * 0.38
        for ex in (-0.18, 0.18):
            de = math.hypot((x - ex) * 1.15, (z - 0.06) * 1.55)
            if y < -0.10 and de < 0.16:
                y += (1.0 - (de / 0.16) ** 2) * 0.25
        return Vector((x, y, z))
    pb.add_sculpted_ellipsoid((hx, hy, hz), (0.42, 0.56, 0.56), 22, 16, UV_A4_HIDE, deform_fn=a4_head_deform, noise_amp=0.025, seed=311)
    # Dark orbital slits
    for ex in (-0.18, 0.18):
        pb.add_sculpted_ellipsoid((hx + ex, hy - 0.38, hz + 0.06), (0.11, 0.07, 0.07), 10, 6, UV_A4_VOID, noise_amp=0.0)
    # Swept-back temporal cranial horns curving smoothly
    for sgn in (-1, 1):
        pb.add_bezier_tube([
            (hx + sgn * 0.24, hy - 0.04, hz + 0.22),
            (hx + sgn * 0.42, hy + 0.34, hz + 0.46),
            (hx + sgn * 0.46, hy + 0.78, hz + 0.60),
        ], [0.09, 0.044, 0.006], steps=10, seg=7, tile=UV_A4_HIDE)
    # Deep crimson maw interior + prominently fierce upper canine/razor fangs
    pb.add_sculpted_ellipsoid((hx, hy - 0.38, hz - 0.24), (0.20, 0.22, 0.14), 10, 8, UV_A4_GUM, noise_amp=0.0)
    for ti in range(10):
        ang = -0.92 + (ti / 9.0) * 1.84
        fx, fy = hx + math.sin(ang) * 0.20, hy - 0.42 - math.cos(ang) * 0.19
        fl = 0.14 + (0.09 if ti in (1, 8) else 0.0)
        pb.add_fang((fx, fy, hz - 0.26), (fx * 0.99 + ox * 0.01, fy + 0.02, hz - 0.26 - fl), 0.024, UV_A4_FANG)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, hy, hz]

    # 3. A4_Jaw (Smooth articulated serrated predator mandible)
    jx, jy, jz = ox, -0.34, 7.22
    pb = mk("A4_Jaw", (0, jy, jz))
    pb.add_bezier_tube([
        (ox - 0.24, jy + 0.02, jz + 0.06),
        (ox - 0.18, jy - 0.34, jz - 0.14),
        (ox, jy - 0.56, jz - 0.18),
        (ox + 0.18, jy - 0.34, jz - 0.14),
        (ox + 0.24, jy + 0.02, jz + 0.06),
    ], [0.075, 0.068, 0.085, 0.068, 0.075], steps=14, seg=8, tile=UV_A4_HIDE, noise_amp=0.012)
    pb.add_sculpted_ellipsoid((ox, jy - 0.28, jz - 0.10), (0.16, 0.18, 0.06), 8, 6, UV_A4_GUM)
    for ti in range(9):
        ang = -0.85 + (ti / 8.0) * 1.70
        bx, by = ox + math.sin(ang) * 0.18, jy - 0.30 - math.cos(ang) * 0.18
        pb.add_fang((bx, by, jz - 0.12), (bx, by + 0.01, jz - 0.005), 0.022, UV_A4_FANG)
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, jy, jz]

    # 4-7. Predator Arms + Tapered Blade-Talon Claws (Smooth deltoid/elbow/wrist transitions)
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.88, -0.18, 6.26)
        el = (ox + sgn * 1.04, -0.08, 4.35)
        wr = (ox + sgn * 1.06, -0.28, 2.35)
        pb = mk(f"A4_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_sculpted_ellipsoid(sh, (0.15, 0.16, 0.17), 10, 8, UV_A4_HIDE, noise_amp=0.02)
        pb.add_bezier_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.04, 0.03, 0)), el], [0.16, 0.11, 0.13], steps=10, seg=10, tile=UV_A4_HIDE, ridge_amp=0.14, ridge_freq=5)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"A4_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid(el, (0.13, 0.14, 0.14), 10, 8, UV_A4_HIDE, noise_amp=0.015)
        pb.add_bezier_tube([(el[0], el[1] + 0.02, el[2]), (el[0] + sgn * 0.06, el[1] + 0.22, el[2] + 0.10), (el[0] + sgn * 0.10, el[1] + 0.36, el[2] + 0.20)], [0.055, 0.024, 0.005], steps=8, seg=6, tile=UV_A4_FANG)
        pb.add_bezier_tube([el, Vector(el).lerp(Vector(wr), 0.5) + Vector((0, -0.06, 0)), wr], [0.12, 0.09, 0.11], steps=10, seg=10, tile=UV_A4_HIDE, ridge_amp=0.12, ridge_freq=5)
        # Sculpted tapered metacarpal palm transitioning cleanly from wrist into splayed talon claws!
        pb.add_sculpted_ellipsoid((wr[0], wr[1] - 0.02, wr[2] - 0.16), (0.14, 0.08, 0.22), 10, 8, UV_A4_HIDE, noise_amp=0.015)
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            fx = wr[0] + u * 0.10
            pb.add_bezier_tube([
                (fx, wr[1] - 0.02, wr[2] - 0.26),
                (fx + u * 0.08, wr[1] - 0.16, wr[2] - 0.58),
                (fx + u * 0.04, wr[1] - 0.32, wr[2] - 1.02),
            ], [0.034, 0.019, 0.003], steps=9, seg=6, tile=UV_A4_FANG)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [el[0] - ox, el[1], el[2]]

    # 8-11. Predator Hind-Legs + Clawed Feet (Smooth hip-thigh-calf sockets)
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.36, 0.02, 3.85)
        kn = (ox + sgn * 0.42, -0.14, 2.02)
        an = (ox + sgn * 0.40, 0.08, 0.18)
        pb = mk(f"A4_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_sculpted_ellipsoid(hp, (0.21, 0.21, 0.20), 10, 8, UV_A4_HIDE, noise_amp=0.018)
        pb.add_bezier_tube([hp, Vector(hp).lerp(Vector(kn), 0.5) + Vector((0, -0.05, 0)), kn], [0.22, 0.16, 0.14], steps=10, seg=10, tile=UV_A4_HIDE, ridge_amp=0.10, ridge_freq=5)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"A4_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        pb.add_sculpted_ellipsoid(kn, (0.14, 0.15, 0.14), 10, 8, UV_A4_HIDE, noise_amp=0.015)
        pb.add_bezier_tube([kn, Vector(kn).lerp(Vector(an), 0.5) + Vector((0, 0.12, 0)), an], [0.13, 0.095, 0.09], steps=10, seg=10, tile=UV_A4_HIDE)
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.08, 0.12), (0.11, 0.16, 0.10), 10, 8, UV_A4_HIDE)
        for ti in (-1, 0, 1):
            pb.add_bezier_tube([
                (an[0] + ti * 0.06, an[1] - 0.06, 0.14),
                (an[0] + ti * 0.10, an[1] - 0.36, 0.10),
                (an[0] + ti * 0.12, an[1] - 0.56, 0.015),
            ], [0.042, 0.024, 0.005], steps=8, seg=6, tile=UV_A4_FANG)
        obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [kn[0] - ox, kn[1], kn[2]]

    meta["_EyeGlints"] = [
        [-0.18, hy - 0.34, hz + 0.08],
        [0.18, hy - 0.34, hz + 0.08],
    ]
    return parts, meta


def build_digital_clock_v4(sc, mat, ox=16.0):
    """Crisp compact beveled retro alarm clock where DigitalClock_Screen sits cleanly recessed behind SurfaceGui DisplayPanel."""
    col = sc.collection
    parts = {}
    meta = {}

    # Body: compact 1.08 x 0.54 x 0.66 studs around (0, 0, 0.27), front facing -Y in Blender (-Z in Roblox)
    pb = HorrorPartBuilder("DigitalClock_Body", (ox, 0.0, 0.0), mat, col, smooth=False)
    # Main tilted dark plastic enclosure + recessed base plinth + rubber feet + chrome trim + snooze button + dials
    pb.add_box((ox, 0.04, 0.30), (1.08, 0.54, 0.50), UV_CK_CASE, rot_euler=(math.radians(-12), 0, 0), bevel_amt=0.03)
    pb.add_box((ox, 0.03, 0.05), (1.10, 0.62, 0.09), UV_CK_CASE, bevel_amt=0.02)
    # Brushed chrome top faceplate & snooze bar + side grille
    pb.add_box((ox, 0.02, 0.555), (0.96, 0.18, 0.04), UV_CK_TRIM, rot_euler=(math.radians(-12), 0, 0), bevel_amt=0.01)
    pb.add_box((ox - 0.18, 0.04, 0.575), (0.44, 0.14, 0.05), UV_CK_TRIM, rot_euler=(math.radians(-12), 0, 0), bevel_amt=0.01)
    pb.add_box((ox + 0.32, 0.04, 0.575), (0.14, 0.14, 0.05), UV_CK_GRILLE, rot_euler=(math.radians(-12), 0, 0), bevel_amt=0.01)
    # Brushed bezel border surrounding the recessed visor window (-Y face)
    pb.add_box((ox, -0.23, 0.30), (0.98, 0.04, 0.38), UV_CK_TRIM, rot_euler=(math.radians(-12), 0, 0), bevel_amt=0.01)
    # Right side speaker louver
    pb.add_box((ox + 0.545, 0.04, 0.30), (0.02, 0.36, 0.34), UV_CK_GRILLE, rot_euler=(math.radians(-12), 0, 0))
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, 0, 0]

    # Screen backing sits JUST inside the chrome bezel at y=-0.248 so Studio DisplayPanel at y=-0.275 is 100% outside & legible!
    pb = HorrorPartBuilder("DigitalClock_Screen", (ox, 0.0, 0.0), mat, col, smooth=False)
    pb.add_box((ox, -0.248, 0.30), (0.90, 0.02, 0.31), UV_CK_GLASS, rot_euler=(math.radians(-12), 0, 0))
    obj, tc = pb.finish(); parts[obj.name] = tc; meta[obj.name] = [0, 0, 0]

    meta["panel_offset_blender"] = [0.0, -0.275, 0.30]
    meta["panel_size_roblox"] = [0.88, 0.29, 0.02]
    meta["tilt_deg"] = 12
    return parts, meta


def render_previews(sc):
    cam = bpy.data.objects.get("V4Cam") or bpy.data.objects.new("V4Cam", bpy.data.cameras.new("V4Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam

    # Clean dramatic 3-point horror rim lighting
    for lname, loc, tgt, energy in (
        ("V4_Key", (2, -14, 11), (0, 0, 4.5), 4200),
        ("V4_Fill", (-10, -12, 8), (0, 0, 4.5), 1800),
        ("V4_Rim", (8, 12, 11), (0, 0, 5.0), 3400),
        ("V4_Backrim", (-12, 10, 9), (-8, 0, 5.0), 2600),
        ("V4_ClockKey", (18, -5, 4), (16, 0, 0.3), 1200),
    ):
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = 7.0
        lo = bpy.data.objects.new(lname, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    w = bpy.data.worlds.get("v4w") or bpy.data.worlds.new("v4w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.06, 0.065, 0.08, 1)
    sc.world = w
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y = 960, 840

    shots = [
        ("_preview_v4_backroom.png", (-2.6, -10.8, 4.8), (0.0, -0.1, 4.3), 34),
        ("_preview_v4_333.png", (5.5, -11.2, 5.0), (8.0, -0.1, 4.5), 34),
        ("_preview_v4_aisle4.png", (-10.6, -11.0, 5.0), (-8.0, -0.1, 4.5), 34),
        ("_preview_v4_heads_close.png", (0.2, -5.0, 7.6), (0.0, -0.35, 7.15), 42),
        ("_preview_v4_clock.png", (17.2, -2.2, 1.05), (16.0, -0.1, 0.28), 38),
    ]
    for fname, cloc, ctgt, lens in shots:
        cam.location = Vector(cloc)
        cam.rotation_euler = (Vector(ctgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        r.filepath = os.path.join(DIR, fname)
        bpy.ops.render.render(write_still=True)


def export_bundle(sc, prefix, ox, fbx_name):
    for o in sc.collection.objects:
        o.select_set(False)
    sel = []
    for o in sc.collection.objects:
        if o.type == 'MESH' and o.name.startswith(prefix):
            o.location.x -= ox
            o.select_set(True)
            sel.append(o)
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
    for o in sel:
        o.location.x += ox


def main():
    if os.path.exists(BLEND_PATH):
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    sc = make_scene("HorrorV4")
    bpy.context.window.scene = sc
    mat = ensure_horror_v4_material()

    br_tris, br_meta = build_backroom_entity(sc, mat, ox=0.0)
    m3_tris, m3_meta = build_monster333(sc, mat, ox=8.0)
    a4_tris, a4_meta = build_aisle4_thing(sc, mat, ox=-8.0)
    ck_tris, ck_meta = build_digital_clock_v4(sc, mat, ox=16.0)

    print("V4 Tri Counts:")
    print("  BackroomEntity:", sum(br_tris.values()), br_tris)
    print("  Monster333:    ", sum(m3_tris.values()), m3_tris)
    print("  Aisle4Thing:   ", sum(a4_tris.values()), a4_tris)
    print("  DigitalClock:  ", sum(ck_tris.values()), ck_tris)

    render_previews(sc)

    export_bundle(sc, "BR_", 0.0, "_exp_BackroomEntity_v4.fbx")
    export_bundle(sc, "M333_", 8.0, "_exp_Monster333_v4.fbx")
    export_bundle(sc, "A4_", -8.0, "_exp_Aisle4Thing_v4.fbx")
    export_bundle(sc, "DigitalClock_", 16.0, "_exp_DigitalClock_v4.fbx")

    with open(os.path.join(DIR, "_v4_horror_meta.json"), "w") as fp:
        json.dump({
            "BackroomEntity": br_meta,
            "Monster333": m3_meta,
            "Aisle4Thing": a4_meta,
            "DigitalClock": ck_meta,
        }, fp, indent=2)

    bpy.ops.wm.save_mainfile()
    print("V4 Horror build, renders, and FBX exports complete!")


if __name__ == "__main__":
    main()
