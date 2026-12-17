"""Blender MCP builder script for SURVIVE THE NIGHT SHIFT — Horror Overhaul v5.1.
Builds refined anatomical multi-part horror rigs in HorrorV5 scene:
  - Purges all prior BR_/M333_/A4_/Flashlight_/Other_ names cleanly (zero .001 suffixes!)
  - BackroomEntity: Kane Pixels Bacteria / entangled mycelial tendrils + deep hollow sockets + curved jaw
  - Monster333: Draped dark oilskin raincoat + pointed shadow-cowl hood + sunken corpse skull & hands
  - Aisle4Thing: Emaciated pale-ashen/crimson stalker predator + integrated anatomical shoulders & curved fangs
  - Flashlight: Tactical knurled bezel with recessed reflector lens rim facing strictly -Y (-Z Roblox)
  - Other_Smiler / Exact / Echo / Faceless 3D Jumpscare Heads + Jaws + Claw Hands
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

DIR = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
ATLAS_PATH = os.path.join(DIR, "horror_v5_atlas.png")


def tile_uv(col, row):
    u0 = col * 0.25 + 0.015
    u1 = (col + 1) * 0.25 - 0.015
    v1 = 1.0 - row * 0.25 - 0.015
    v0 = 1.0 - (row + 1) * 0.25 + 0.015
    return (u0, v0, u1, v1)


UV_BR_FLESH = tile_uv(0, 0)
UV_BR_BONE = tile_uv(1, 0)
UV_BR_WIRE = tile_uv(2, 0)
UV_BR_HAZMAT = tile_uv(3, 0)
UV_M3_COAT = tile_uv(0, 1)
UV_M3_SKIN = tile_uv(1, 1)
UV_M3_DARK = tile_uv(2, 1)
UV_A4_HIDE = tile_uv(3, 1)
UV_A4_MUSCLE = tile_uv(0, 2)
UV_A4_FANG = tile_uv(1, 2)
UV_A4_VOID = tile_uv(2, 2)
UV_FLASH_BODY = tile_uv(3, 2)
UV_FLASH_CHROME = tile_uv(0, 3)
UV_FLASH_RUBBER = tile_uv(1, 3)
UV_OTHERS_FLESH = tile_uv(2, 3)
UV_OTHERS_LENS = tile_uv(3, 3)


def h3(x, y, z, s=0):
    v = math.sin(x * 12.9898 + y * 78.233 + z * 37.719 + s * 19.31) * 43758.5453
    return (v - math.floor(v)) * 2.0 - 1.0


def noise3(x, y, z, s=0):
    return (
        0.55 * math.sin(x * 3.4 + y * 2.7 + s) * math.cos(z * 2.9 - x * 1.6)
        + 0.30 * math.sin(y * 7.1 + z * 5.8 - s * 1.4)
        + 0.15 * h3(round(x * 8), round(y * 8), round(z * 8), s)
    )


def catmull_rom(pts, steps):
    if len(pts) < 2:
        return [Vector(p) for p in pts]
    v = [Vector(p) for p in pts]
    ext = [v[0] * 2 - v[1]] + v + [v[-1] * 2 - v[-2]]
    out = []
    segs = len(v) - 1
    for si in range(segs):
        p0, p1, p2, p3 = ext[si], ext[si + 1], ext[si + 2], ext[si + 3]
        n = max(2, steps // segs) if si < segs - 1 else max(2, steps - len(out))
        for k in range(n):
            t = k / float(n) if si < segs - 1 else (k / float(max(1, n - 1)))
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2 * p1)
                + (-p0 + p2) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
            )
            out.append(pt)
    return out


class Builder:
    def __init__(self, name, pivot, mat, col, smooth=True):
        self.name = name
        self.pivot = Vector(pivot)
        self.mat = mat
        self.col = col
        self.smooth = smooth
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _loc(self, p):
        return Vector(p) - self.pivot

    def add_sculpted_ellipsoid(self, center, radii, u_seg, v_seg, tile, deform_fn=None, noise_amp=0.0, seed=0, override_fn=None):
        cx, cy, cz = center
        rx, ry, rz = radii
        bm = self.bm
        rings = []
        pts_world = {}
        top_v = None
        bot_v = None
        for vi in range(v_seg + 1):
            phi = (vi / float(v_seg)) * math.pi
            sp, cp = math.sin(phi), math.cos(phi)
            if vi == 0:
                lp = Vector((0, 0, rz))
                if deform_fn:
                    lp = deform_fn(lp, Vector((0, 0, 1)), 0.0, 0.0)
                if noise_amp:
                    lp += Vector((0, 0, 1)) * (noise3(cx + lp.x, cy + lp.y, cz + lp.z, seed) * noise_amp)
                top_v = bm.verts.new(self._loc((cx + lp.x, cy + lp.y, cz + lp.z)))
                pts_world[top_v] = lp
            elif vi == v_seg:
                lp = Vector((0, 0, -rz))
                if deform_fn:
                    lp = deform_fn(lp, Vector((0, 0, -1)), math.pi, 0.0)
                if noise_amp:
                    lp += Vector((0, 0, -1)) * (noise3(cx + lp.x, cy + lp.y, cz + lp.z, seed) * noise_amp)
                bot_v = bm.verts.new(self._loc((cx + lp.x, cy + lp.y, cz + lp.z)))
                pts_world[bot_v] = lp
            else:
                row = []
                for ui in range(u_seg):
                    th = (ui / float(u_seg)) * math.tau
                    ct, st = math.cos(th), math.sin(th)
                    lp = Vector((ct * sp * rx, st * sp * ry, cp * rz))
                    n = Vector((ct * sp, st * sp, cp)).normalized()
                    if deform_fn:
                        lp = deform_fn(lp, n, phi, th)
                    if noise_amp:
                        lp += n * (noise3(cx + lp.x, cy + lp.y, cz + lp.z, seed) * noise_amp)
                    v = bm.verts.new(self._loc((cx + lp.x, cy + lp.y, cz + lp.z)))
                    pts_world[v] = lp
                    row.append(v)
                rings.append(row)

        def pick_tile(verts):
            if override_fn:
                avg = sum((pts_world[v] for v in verts), Vector((0, 0, 0))) / float(len(verts))
                ov = override_fn(avg)
                if ov is not None:
                    return ov
            return tile

        def assign_uv(face, tl, uvs):
            tu0, tv0, tu1, tv1 = tl
            du, dv = tu1 - tu0, tv1 - tv0
            for k, lp in enumerate(face.loops):
                lu, lv = uvs[k % len(uvs)]
                lp[self.uv].uv = (tu0 + lu * du, tv0 + lv * dv)

        r0 = rings[0]
        for ui in range(u_seg):
            un = (ui + 1) % u_seg
            vs = (top_v, r0[ui], r0[un])
            f = bm.faces.new(vs)
            f.smooth = self.smooth
            tl = pick_tile(vs)
            assign_uv(f, tl, (((ui + 0.5) / u_seg, 1.0), (ui / u_seg, 1.0 - 1.0 / v_seg), ((ui + 1) / u_seg, 1.0 - 1.0 / v_seg)))

        for ri in range(len(rings) - 1):
            a, b = rings[ri], rings[ri + 1]
            v_a = 1.0 - (ri + 1) / float(v_seg)
            v_b = 1.0 - (ri + 2) / float(v_seg)
            for ui in range(u_seg):
                un = (ui + 1) % u_seg
                vs = (a[ui], b[ui], b[un], a[un])
                f = bm.faces.new(vs)
                f.smooth = self.smooth
                tl = pick_tile(vs)
                u_l, u_r = ui / float(u_seg), (ui + 1) / float(u_seg)
                assign_uv(f, tl, ((u_l, v_a), (u_l, v_b), (u_r, v_b), (u_r, v_a)))

        rl = rings[-1]
        for ui in range(u_seg):
            un = (ui + 1) % u_seg
            vs = (rl[ui], bot_v, rl[un])
            f = bm.faces.new(vs)
            f.smooth = self.smooth
            tl = pick_tile(vs)
            assign_uv(f, tl, ((ui / u_seg, 1.0 / v_seg), ((ui + 0.5) / u_seg, 0.0), ((ui + 1) / u_seg, 1.0 / v_seg)))

    def add_spline_tube(self, pts, radii, steps=12, seg=8, tile=UV_BR_FLESH,
                        ridge_amp=0.0, ridge_freq=4, noise_amp=0.0, seed=0, cap_ends=True, use_catmull=True):
        cpts = catmull_rom(pts, steps) if (use_catmull and len(pts) >= 3) else [Vector(p) for p in pts]
        npts = len(cpts)
        r_list = []
        for i in range(npts):
            t = i / float(max(1, npts - 1))
            fidx = t * (len(radii) - 1)
            i0 = min(len(radii) - 1, int(math.floor(fidx)))
            i1 = min(len(radii) - 1, i0 + 1)
            fr = fidx - i0
            a = radii[i0] if isinstance(radii[i0], tuple) else (radii[i0], radii[i0])
            b = radii[i1] if isinstance(radii[i1], tuple) else (radii[i1], radii[i1])
            r_list.append((a[0] * (1 - fr) + b[0] * fr, a[1] * (1 - fr) + b[1] * fr))

        bm = self.bm
        rings = []
        prev_right = None
        for i, pt in enumerate(cpts):
            if i == 0:
                tang = (cpts[1] - cpts[0]).normalized()
            elif i == npts - 1:
                tang = (cpts[-1] - cpts[-2]).normalized()
            else:
                tang = (cpts[i + 1] - cpts[i - 1]).normalized()
            if tang.length < 1e-6:
                tang = Vector((0, 0, 1))
            if prev_right is None:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                right = tang.cross(ref).normalized()
            else:
                right = prev_right - tang * prev_right.dot(tang)
                if right.length < 1e-5:
                    ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                    right = tang.cross(ref).normalized()
                else:
                    right.normalize()
            up = right.cross(tang).normalized()
            prev_right = right
            rx, ry = r_list[i]
            ring = []
            for s in range(seg):
                a = (s / float(seg)) * math.tau
                mod = 1.0 + (ridge_amp * math.sin(a * ridge_freq + i * 0.4) if ridge_amp else 0.0)
                dx = math.cos(a) * rx * mod
                dy = math.sin(a) * ry * mod
                wp = pt + right * dx + up * dy
                if noise_amp:
                    wp += (right * math.cos(a) + up * math.sin(a)) * (noise3(wp.x, wp.y, wp.z, seed) * noise_amp)
                ring.append(bm.verts.new(self._loc(wp)))
            rings.append(ring)

        tu0, tv0, tu1, tv1 = tile
        du, dv = tu1 - tu0, tv1 - tv0
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            v0, v1 = i / float(max(1, len(rings) - 1)), (i + 1) / float(max(1, len(rings) - 1))
            for s in range(seg):
                sn = (s + 1) % seg
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.smooth = self.smooth
                u0, u1 = s / float(seg), (s + 1) / float(seg)
                for k, lp in enumerate(f.loops):
                    lu, lv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))[k]
                    lp[self.uv].uv = (tu0 + lu * du, tv0 + lv * dv)
        if cap_ends and seg >= 3:
            for cap, rev in ((rings[0], True), (rings[-1], False)):
                verts = list(reversed(cap)) if rev else cap
                f = bm.faces.new(verts)
                f.smooth = False
                for lp in f.loops:
                    lp[self.uv].uv = (tu0 + 0.5 * du, tv0 + 0.5 * dv)

    def add_fang(self, base, tip, rad, tile=UV_A4_FANG, curve=(0.0, 0.0, 0.0), seg=5):
        mid = (Vector(base) * 0.45 + Vector(tip) * 0.55) + Vector(curve)
        self.add_spline_tube([base, mid, tip], [rad, rad * 0.58, max(0.002, rad * 0.08)], steps=5, seg=seg, tile=tile, use_catmull=False)

    def add_finger(self, base, dir_v, length, r_base, tile_skin, tile_claw, bend=(0.45, 0.85), claw_frac=0.28, claw_drop=0.25):
        d = Vector(dir_v).normalized()
        lat = d.cross(Vector((0, 0, 1)))
        if lat.length < 1e-4:
            lat = Vector((1, 0, 0))
        lat.normalize()
        inward = lat.cross(d).normalized()
        if inward.y > 0:
            inward = -inward
        b = Vector(base)
        p1 = b + d * (length * 0.40)
        p2 = p1 + (d * math.cos(bend[0]) + inward * math.sin(bend[0])) * (length * 0.34)
        p3 = p2 + (d * math.cos(bend[1]) + inward * math.sin(bend[1])) * (length * (1.0 - 0.74) * (1.0 - claw_frac * 0.4))
        self.add_spline_tube([b, p1, p2, p3], [r_base, r_base * 0.90, r_base * 0.74, r_base * 0.56], steps=7, seg=6, tile=tile_skin, use_catmull=False)
        for kp, kr in ((b, r_base * 1.12), (p1, r_base * 1.00), (p2, r_base * 0.86)):
            self.add_sculpted_ellipsoid(kp, (kr, kr, kr), 6, 4, tile_skin)
        tip = p3 + (d * math.cos(bend[1] + claw_drop) + inward * math.sin(bend[1] + claw_drop)) * (length * claw_frac)
        self.add_fang(p3, tip, r_base * 0.54, tile_claw, curve=inward * (length * 0.05), seg=5)

    def add_tendril_wrap(self, p0, p1, count, radius, orbit_r, turns, chaos=0.05, tile=UV_BR_WIRE, seed=0):
        a, b = Vector(p0), Vector(p1)
        ax = (b - a).normalized()
        ref = Vector((1, 0, 0)) if abs(ax.x) < 0.85 else Vector((0, 1, 0))
        u_v = ax.cross(ref).normalized()
        v_v = ax.cross(u_v).normalized()
        for ci in range(count):
            off = (ci / float(count)) * math.tau + (seed % 7) * 0.4
            pts, rads = [], []
            for k in range(10):
                t = k / 9.0
                ang = off + t * turns * math.tau
                r = orbit_r * (0.65 + 0.45 * math.sin(t * math.pi)) + noise3(t * 4, ci, seed) * chaos
                c = a.lerp(b, t) + u_v * (math.cos(ang) * r) + v_v * (math.sin(ang) * r)
                pts.append(c)
                rads.append(radius * (0.55 + 0.55 * math.sin(t * math.pi)))
            self.add_spline_tube(pts, rads, steps=10, seg=5, tile=tile, use_catmull=False)

    def add_box(self, center, dims, tile, rot_euler=(0, 0, 0), bevel_amt=0.0):
        bmt = bmesh.new()
        bmesh.ops.create_cube(bmt, size=1.0)
        bmesh.ops.scale(bmt, vec=dims, verts=bmt.verts)
        if bevel_amt > 0.0:
            bmesh.ops.bevel(bmt, geom=list(bmt.edges), offset=bevel_amt, segments=2, affect='EDGES')
        rot = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
        loc = Matrix.Translation(self._loc(center))
        bmesh.ops.transform(bmt, matrix=loc @ rot, verts=bmt.verts)
        tu0, tv0, tu1, tv1 = tile
        du, dv = tu1 - tu0, tv1 - tv0
        uvt = bmt.loops.layers.uv.new("UVMap")
        for f in bmt.faces:
            f.smooth = self.smooth
            for k, lp in enumerate(f.loops):
                u, v = ((0, 0), (1, 0), (1, 1), (0, 1))[k % 4]
                lp[uvt].uv = (tu0 + u * du, tv0 + v * dv)
        tmp_mesh = bpy.data.meshes.new("_tmpb")
        bmt.to_mesh(tmp_mesh)
        bmt.free()
        self.bm.from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh)

    def finish(self):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(self.mat)
        obj = bpy.data.objects.new(self.name, me)
        obj.location = self.pivot
        self.col.objects.link(obj)
        tris = sum(max(1, len(p.vertices) - 2) for p in me.polygons)
        return obj, tris


def purge_old_horror_names():
    prefixes = ("BR_", "M333_", "A4_", "Flashlight_", "Other_", "V5_", "V5Cam")
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if any(m.name.startswith(p) for p in prefixes):
            bpy.data.meshes.remove(m)
    try:
        bpy.ops.outliner.orphans_purge(do_recursive=True)
    except Exception:
        pass


def ensure_scene_and_mat():
    purge_old_horror_names()
    sc = bpy.data.scenes.get("HorrorV5")
    if sc:
        for o in list(sc.collection.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        sc = bpy.data.scenes.new("HorrorV5")
    bpy.context.window.scene = sc

    mat = bpy.data.materials.get("HorrorV5Mat") or bpy.data.materials.new("HorrorV5Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.50
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(ATLAS_PATH, check_existing=True)
    img.reload()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return sc, mat


def carve_orbital_skull(pb, hx, hy, hz, radii, seed, eye_dx=0.17, eye_dz=0.07, eye_rad=0.165, tile_skin=UV_BR_BONE,
                        nose_bridge=False, hollow_eyes=True, nose_hole=False):
    """Carves smooth concave orbital eye craters and places clean circular recessed shadow disks INSIDE (zero jagged per-quad squares!)."""
    def deform(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        if y < -0.02 and z < 0.04 and z > -0.28:
            x *= 0.78
        if y < 0.05 and z > 0.05 and abs(x) > radii[0] * 0.52:
            x *= 0.88
        for ex in (-eye_dx, eye_dx):
            d = math.hypot((x - ex) * 1.05, (z - eye_dz) * 1.25)
            if y < -0.06 and d < eye_rad:
                depth = ((1.0 - (d / eye_rad) ** 2) ** 1.35) * (0.30 if hollow_eyes else 0.21)
                y += depth
            brow_d = math.hypot((x - ex) * 0.85, (z - (eye_dz + eye_rad * 0.88)) * 2.2)
            if y < -0.08 and brow_d < eye_rad * 1.15:
                y -= ((1.0 - (brow_d / (eye_rad * 1.15)) ** 2) * 0.078)
        if nose_bridge and y < -0.15 and abs(x) < 0.075 and -0.14 < z < 0.09:
            y -= 0.068 * (1.0 - abs(x) / 0.075) * (1.0 - max(0, z - (-0.08)) * 2.5)
        if nose_hole and y < -0.14 and abs(x) < 0.062 and -0.16 < z < 0.01:
            y += 0.14 * (1.0 - abs(x) / 0.062)
        if y < -0.16 and z < -0.14:
            x *= 0.82
        return Vector((x, y, z))

    pb.add_sculpted_ellipsoid((hx, hy, hz), radii, 32, 22, tile_skin, deform_fn=deform, noise_amp=0.018, seed=seed)
    if hollow_eyes:
        # Place slim dark concave-facing orbital disks deeply RECESSED inside sockets (never bulging forward!)
        for ex in (-eye_dx, eye_dx):
            pb.add_sculpted_ellipsoid((hx + ex, hy - radii[1] * 0.48, hz + eye_dz), (eye_rad * 0.62, 0.04, eye_rad * 0.58), 14, 9, UV_A4_VOID)
    if nose_hole:
        # Teardrop nasal bone cavity tucked flush inside carved depression
        for nx, nr in ((-0.025, 0.030), (0.025, 0.030)):
            pb.add_sculpted_ellipsoid((hx + nx, hy - radii[1] * 0.64, hz - 0.10), (nr, 0.04, 0.055), 10, 6, UV_A4_VOID)
    pb.add_sculpted_ellipsoid((hx, hy - radii[1] * 0.54, hz - radii[2] * 0.48), (radii[0] * 0.46, 0.14, 0.13), 12, 7, UV_A4_VOID)


def build_backroom_entity_v5(sc, mat, ox=0.0):
    col = sc.collection
    parts, meta = {}, {}

    def mk(n, p):
        return Builder(n, (p[0] + ox, p[1], p[2]), mat, col, smooth=True)

    # 1. BR_LowerTorso
    pb = mk("BR_LowerTorso", (0, 0.04, 3.92))
    pb.add_sculpted_ellipsoid((ox, 0.04, 3.92), (0.54, 0.34, 0.42), 14, 9, UV_BR_FLESH, noise_amp=0.05, seed=11)
    pb.add_spline_tube([(ox, 0.14, 3.55), (ox - 0.03, 0.10, 3.96), (ox, 0.08, 4.42)], [0.16, 0.15, 0.15], steps=8, seg=7, tile=UV_BR_BONE, noise_amp=0.02)
    pb.add_tendril_wrap((ox, 0.04, 4.28), (ox, 0.06, 2.86), count=7, radius=0.030, orbit_r=0.38, turns=0.65, chaos=0.08, tile=UV_BR_WIRE, seed=21)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, 0.04, 3.92]

    # 2. BR_UpperTorso (Kane Pixels Bacteria: twisted asymmetric mycelial mass + cracked dark-stained ribs + flowing shoulder/back tendril nest!)
    pb = mk("BR_UpperTorso", (0, -0.02, 4.42))
    pb.add_sculpted_ellipsoid((ox, 0.04, 5.20), (0.52, 0.35, 0.82), 14, 9, UV_BR_FLESH, noise_amp=0.07, seed=19)
    # Contoured torn hazmat shoulder sash & tattered waist rag hugging the ribcage closely (tapered ends, zero blunt caps)
    pb.add_spline_tube([(ox + 0.50, -0.02, 5.94), (ox + 0.34, -0.29, 5.52), (ox + 0.04, -0.34, 4.98), (ox - 0.28, -0.24, 4.54)],
                       [(0.07, 0.025), (0.16, 0.045), (0.14, 0.04), (0.05, 0.02)], steps=12, seg=8, tile=UV_BR_HAZMAT, ridge_amp=0.10, ridge_freq=4)
    pb.add_spline_tube([(ox - 0.44, -0.16, 4.46), (ox - 0.10, -0.33, 4.38), (ox + 0.30, -0.31, 4.42), (ox + 0.48, -0.10, 4.48)],
                       [(0.04, 0.02), (0.11, 0.04), (0.10, 0.04), (0.04, 0.02)], steps=10, seg=7, tile=UV_BR_HAZMAT, ridge_amp=0.08, ridge_freq=5)
    for k in range(8):
        zb = 4.38 + k * 0.24
        yk = 0.24 - (0.04 if k > 5 else 0) + 0.04 * math.sin(k * 0.5)
        pb.add_sculpted_ellipsoid((ox - 0.02 * math.sin(k), yk, zb), (0.14, 0.13, 0.12), 8, 6, UV_BR_BONE, noise_amp=0.02, seed=k)
        pb.add_fang((ox, yk, zb), (ox + math.sin(k) * 0.04, yk + 0.26, zb + 0.08), 0.044, UV_BR_FLESH)
    for ri in range(7):
        t = ri / 6.0
        zb = 4.54 + t * 1.46
        w = 0.58 + 0.34 * math.sin(t * math.pi * 0.90)
        for sgn in (-1, 1):
            asym = 1.0 + (0.09 if sgn < 0 else -0.06) * math.sin(ri * 1.4)
            pts = [
                (ox + sgn * 0.10, 0.26, zb + 0.06),
                (ox + sgn * w * 0.72 * asym, 0.12, zb),
                (ox + sgn * w * asym, -0.14, zb - 0.10),
                (ox + sgn * w * 0.52, -0.34, zb - 0.16),
                (ox + sgn * 0.08, -0.32, zb - 0.14),
            ]
            pb.add_spline_tube(pts, [0.052, 0.048, 0.044, 0.040, 0.030], steps=9, seg=6, tile=UV_BR_BONE, noise_amp=0.015, seed=ri * 3 + sgn)
    # Curved bony collarbones & dark tendril shoulder sockets (replaces blocky horizontal pipe cylinders!)
    for sgn in (-1, 1):
        pb.add_spline_tube([(ox + sgn * 0.14, -0.22, 6.04), (ox + sgn * 0.52, -0.18, 6.14), (ox + sgn * 0.90, -0.08, 6.02)],
                           [0.062, 0.085, 0.058], steps=9, seg=7, tile=UV_BR_BONE, noise_amp=0.012, seed=28 + sgn)
        pb.add_sculpted_ellipsoid((ox + sgn * 0.88, -0.06, 6.02), (0.17, 0.16, 0.16), 9, 7, UV_BR_FLESH, noise_amp=0.03, seed=38 + sgn)
    for c0, c1, c2, c3, cr in (
        ((-0.44, 0.18, 5.95), (-0.92, 0.34, 6.58), (-0.72, 0.48, 7.04), (-0.36, 0.24, 6.72), 0.046),
        ((-0.26, 0.20, 6.04), (-1.04, 0.20, 6.42), (-1.14, 0.44, 6.90), (-0.82, 0.52, 7.26), 0.040),
        ((0.22, 0.20, 5.98), (0.74, 0.36, 6.50), (0.88, 0.48, 6.88), (0.54, 0.32, 7.08), 0.036),
        ((-0.52, 0.14, 5.80), (-1.12, 0.02, 6.24), (-1.18, 0.28, 6.62), (-0.90, 0.44, 6.78), 0.034),
    ):
        pb.add_spline_tube([(ox + c0[0], c0[1], c0[2]), (ox + c1[0], c1[1], c1[2]), (ox + c2[0], c2[1], c2[2]), (ox + c3[0], c3[1], c3[2])],
                           [cr, cr * 0.85, cr * 0.65, cr * 0.30], steps=14, seg=6, tile=UV_BR_WIRE)
    pb.add_tendril_wrap((ox - 0.30, 0.10, 4.45), (ox - 0.88, 0.04, 6.26), count=9, radius=0.032, orbit_r=0.28, turns=1.5, chaos=0.07, tile=UV_BR_WIRE, seed=31)
    pb.add_tendril_wrap((ox + 0.30, 0.08, 4.50), (ox + 0.84, -0.02, 6.14), count=8, radius=0.028, orbit_r=0.24, turns=1.3, chaos=0.06, tile=UV_BR_WIRE, seed=32)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, -0.02, 4.42]

    # 3. BR_Neck
    pb = mk("BR_Neck", (0, -0.10, 6.30))
    for k in range(5):
        pb.add_sculpted_ellipsoid((ox - 0.02 * k, -0.10 - k * 0.06, 6.28 + k * 0.18), (0.14, 0.14, 0.10), 8, 6, UV_BR_FLESH, noise_amp=0.02, seed=40 + k)
    pb.add_tendril_wrap((ox, -0.10, 6.22), (ox - 0.04, -0.32, 7.05), count=7, radius=0.026, orbit_r=0.14, turns=1.6, chaos=0.03, tile=UV_BR_WIRE, seed=45)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, -0.10, 6.30]

    # 4. BR_Head (Deep dark hollow carved sockets + dark nasal cavity + asymmetrical twisted fungal nape cords)
    hx, hy, hz = ox, -0.36, 7.26
    pb = mk("BR_Head", (0, hy, hz))
    carve_orbital_skull(pb, hx, hy, hz, (0.43, 0.54, 0.60), seed=55, eye_dx=0.17, eye_dz=0.07, eye_rad=0.165, tile_skin=UV_BR_BONE, hollow_eyes=True, nose_hole=True)
    for ti in range(10):
        ang = -0.92 + (ti / 9.0) * 1.84
        tx = hx + math.sin(ang) * 0.185
        ty = hy - 0.34 - math.cos(ang) * 0.16
        fl = 0.095 + (0.04 if ti in (1, 8) else 0.0)
        pb.add_fang((tx, ty, hz - 0.32), (tx, ty + 0.015, hz - 0.32 - fl), 0.018, UV_A4_FANG, curve=(0, 0.012, 0))
    # Streaking tendrils closely hugging back of cranium (NOT bug antennas!)
    for ti in range(5):
        u = (ti - 2) / 2.0
        fx = hx + u * 0.22
        pb.add_spline_tube([(fx, hy + 0.24, hz + 0.34), (fx + u * 0.18, hy + 0.52, hz + 0.42),
                            (fx + u * 0.26, hy + 0.64, hz + 0.10), (fx + u * 0.14, hy + 0.48, hz - 0.30)],
                           [0.034, 0.026, 0.018, 0.008], steps=12, seg=5, tile=UV_BR_WIRE)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, hy, hz]

    # 5. BR_Jaw
    jx, jy, jz = ox, -0.32, 6.86
    pb = mk("BR_Jaw", (0, jy, jz))
    pb.add_spline_tube([(ox - 0.25, jy - 0.02, jz + 0.08), (ox - 0.19, jy - 0.32, jz - 0.18),
                        (ox + 0.02, jy - 0.52, jz - 0.24), (ox + 0.19, jy - 0.32, jz - 0.18),
                        (ox + 0.25, jy - 0.02, jz + 0.08)],
                       [0.072, 0.066, 0.078, 0.066, 0.072], steps=12, seg=7, tile=UV_BR_BONE, noise_amp=0.016, seed=61)
    pb.add_sculpted_ellipsoid((ox, jy - 0.28, jz - 0.16), (0.16, 0.16, 0.05), 8, 5, UV_A4_VOID)
    for ti in range(8):
        ang = -0.82 + (ti / 7.0) * 1.64
        bx, by = ox + math.sin(ang) * 0.17, jy - 0.30 - math.cos(ang) * 0.14
        pb.add_fang((bx, by, jz - 0.16), (bx, by + 0.012, jz - 0.06), 0.016, UV_A4_FANG)
    pb.add_tendril_wrap((ox - 0.20, jy - 0.26, jz + 0.12), (ox - 0.14, jy - 0.40, jz - 0.20), count=3, radius=0.014, orbit_r=0.03, turns=0.4, tile=UV_BR_FLESH, seed=64)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, jy, jz]

    # 6-11. Arms + Thick Anatomical Articulated Claw Hands
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.96, -0.06, 6.04)
        el = (ox + sgn * 1.14, 0.04, 4.18)
        wr = (ox + sgn * 1.20, -0.14, 2.26)
        pb = mk(f"BR_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_spline_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.05, 0.04, 0)), el], [0.15, 0.11, 0.12], steps=10, seg=8, tile=UV_BR_FLESH, ridge_amp=0.14, ridge_freq=5, noise_amp=0.014)
        pb.add_tendril_wrap(sh, el, count=5, radius=0.026, orbit_r=0.125, turns=1.6, chaos=0.03, tile=UV_BR_WIRE, seed=72 + sgn)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"BR_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid((el[0], el[1] + 0.04, el[2]), (0.12, 0.13, 0.12), 9, 7, UV_BR_FLESH)
        pb.add_spline_tube([el, Vector(el).lerp(Vector(wr), 0.5) + Vector((0, -0.04, 0)), wr], [0.11, 0.082, 0.092], steps=10, seg=8, tile=UV_BR_BONE, noise_amp=0.012)
        pb.add_tendril_wrap(el, wr, count=4, radius=0.024, orbit_r=0.098, turns=1.6, chaos=0.03, tile=UV_BR_WIRE, seed=76 + sgn)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [el[0] - ox, el[1], el[2]]

        pb = mk(f"BR_{side}Hand", (wr[0] - ox, wr[1], wr[2]))
        pb.add_sculpted_ellipsoid((wr[0], wr[1] - 0.02, wr[2] - 0.16), (0.14, 0.08, 0.19), 9, 7, UV_BR_FLESH)
        pb.add_finger((wr[0] - sgn * 0.11, wr[1] - 0.04, wr[2] - 0.14), (-sgn * 0.35, -0.25, -1.0), 0.44, 0.032, UV_BR_FLESH, UV_BR_BONE, bend=(0.48, 0.90))
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            pb.add_finger((wr[0] + u * 0.10, wr[1] - 0.02, wr[2] - 0.32), (u * 0.13, -0.10, -1.0), 0.66 + (0.13 if fi in (1, 2) else 0), 0.030, UV_BR_FLESH, UV_BR_BONE, bend=(0.40, 0.78))
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [wr[0] - ox, wr[1], wr[2]]

    # 12-17. Legs + Feet
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.42, 0.04, 3.80)
        kn = (ox + sgn * 0.48, -0.06, 2.02)
        an = (ox + sgn * 0.46, 0.08, 0.24)
        pb = mk(f"BR_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_spline_tube([hp, Vector(hp).lerp(Vector(kn), 0.5) + Vector((0, -0.04, 0)), kn], [0.16, 0.125, 0.13], steps=10, seg=8, tile=UV_BR_FLESH, ridge_amp=0.10, ridge_freq=5, noise_amp=0.014)
        pb.add_tendril_wrap(hp, kn, count=5, radius=0.025, orbit_r=0.14, turns=1.4, tile=UV_BR_WIRE, seed=80 + sgn)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"BR_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        pb.add_sculpted_ellipsoid(kn, (0.12, 0.13, 0.12), 9, 7, UV_BR_FLESH)
        pb.add_spline_tube([kn, Vector(kn).lerp(Vector(an), 0.5) + Vector((0, 0.05, 0)), an], [0.12, 0.09, 0.092], steps=10, seg=8, tile=UV_BR_BONE, noise_amp=0.012)
        pb.add_tendril_wrap(kn, an, count=4, radius=0.022, orbit_r=0.098, turns=1.5, tile=UV_BR_WIRE, seed=85 + sgn)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [kn[0] - ox, kn[1], kn[2]]

        pb = mk(f"BR_{side}Foot", (an[0] - ox, an[1], an[2]))
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.12, 0.14), (0.13, 0.22, 0.11), 9, 7, UV_BR_FLESH)
        for ti in (-1, 0, 1):
            pb.add_spline_tube([(an[0] + ti * 0.07, an[1] - 0.16, 0.12), (an[0] + ti * 0.11, an[1] - 0.44, 0.09), (an[0] + ti * 0.13, an[1] - 0.62, 0.02)],
                               [0.042, 0.025, 0.005], steps=7, seg=5, tile=UV_BR_BONE)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [an[0] - ox, an[1], an[2]]

    meta["_EyeGlints"] = [[-0.17, hy - 0.34, hz + 0.07], [0.17, hy - 0.34, hz + 0.07]]
    return parts, meta


def build_monster333_v5(sc, mat, ox=8.0):
    col = sc.collection
    parts, meta = {}, {}

    def mk(n, p):
        return Builder(n, (p[0] + ox, p[1], p[2]), mat, col, smooth=True)

    # 1. M333_Torso (Sleek heavy pleated oilskin raincoat — sloped raglan shoulders, dark shadowed collar recess, tarnished buckle)
    pb = mk("M333_Torso", (0, -0.05, 5.45))
    segs = 36
    levels = [
        (1.92, 1.24, 0.94, 0.15, 9, -0.08),
        (2.75, 1.10, 0.84, 0.12, 8, -0.06),
        (3.68, 0.94, 0.70, 0.08, 7, -0.04),
        (4.52, 0.78, 0.56, 0.04, 6, -0.03),
        (5.40, 0.94, 0.62, 0.03, 5, -0.07),
        (6.20, 1.14, 0.68, 0.03, 4, -0.14),
        (6.78, 0.70, 0.48, 0.02, 4, -0.20),
    ]
    bm, uv = pb.bm, pb.uv
    coat_rings = []
    for li, (zc, rx, ry, fa, ff, yc) in enumerate(levels):
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            fold = 1.0 + fa * math.sin(a * ff + li * 0.35) + 0.035 * math.cos(a * 13)
            px = math.cos(a) * rx * fold
            py = yc + math.sin(a) * ry * fold
            if li < 3 and math.sin(a) < -0.65:
                px += 0.10 if math.cos(a) > 0 else -0.10
            pz = zc + (0.09 * math.sin(a * 11 + 1.0) if li == 0 else 0.0)
            pz += noise3(ox + px, py, pz, 200 + li) * 0.025
            ring.append(bm.verts.new(pb._loc((ox + px, py, pz))))
        coat_rings.append(ring)
    u0, v0, u1, v1 = UV_M3_COAT
    du, dv = u1 - u0, v1 - v0
    for li in range(len(coat_rings) - 1):
        r0, r1 = coat_rings[li], coat_rings[li + 1]
        t0, t1 = li / float(len(coat_rings) - 1), (li + 1) / float(len(coat_rings) - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = True
            s0, s1 = s / float(segs), (s + 1) / float(segs)
            for k, lp in enumerate(f.loops):
                lu, lv = ((s0, t0), (s1, t0), (s1, t1), (s0, t1))[k]
                lp[uv].uv = (u0 + lu * du, v0 + lv * dv)
    pb.add_sculpted_ellipsoid((ox, -0.18, 6.66), (0.44, 0.36, 0.24), 12, 7, UV_A4_VOID)
    pb.add_spline_tube([(ox - 0.38, -0.44, 6.68), (ox - 0.46, -0.12, 7.12), (ox, 0.26, 7.22), (ox + 0.46, -0.12, 7.15), (ox + 0.38, -0.44, 6.68)],
                       [(0.13, 0.20)] * 5, steps=12, seg=7, tile=UV_M3_COAT, noise_amp=0.018)
    for sgn in (-1, 1):
        pb.add_spline_tube([(ox + sgn * 0.26, -0.58, 6.70), (ox + sgn * 0.34, -0.70, 5.75), (ox + sgn * 0.20, -0.58, 4.65)],
                           [(0.20, 0.04), (0.25, 0.04), (0.16, 0.03)], steps=8, seg=7, tile=UV_M3_COAT)
    belt_pts = [(ox + math.cos(a) * 0.80, -0.03 + math.sin(a) * 0.58, 4.56) for a in [i * math.tau / 16 for i in range(17)]]
    pb.add_spline_tube(belt_pts, [0.075] * len(belt_pts), steps=17, seg=5, tile=UV_M3_DARK, cap_ends=False, use_catmull=False)
    pb.add_box((ox, -0.63, 4.56), (0.24, 0.08, 0.19), UV_M3_DARK, bevel_amt=0.02)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, -0.05, 5.45]

    # 2. M333_Head (Sharp-crested angular storm-hood cowl draping forward OVER recessed cadaver face inside dark cavern!)
    hx, hy, hz = ox, -0.26, 7.62
    pb = mk("M333_Head", (0, hy, hz))
    carve_orbital_skull(pb, hx, hy + 0.02, hz - 0.04, (0.37, 0.44, 0.54), seed=211, eye_dx=0.16, eye_dz=0.10, eye_rad=0.155, tile_skin=UV_M3_SKIN, hollow_eyes=True)
    for ti in range(7):
        ang = -0.76 + (ti / 6.0) * 1.52
        tx, ty = hx + math.sin(ang) * 0.16, hy - 0.26 - math.cos(ang) * 0.14
        pb.add_fang((tx, ty, hz - 0.32), (tx, ty, hz - 0.40), 0.015, UV_A4_FANG)

    def hood_cowl(p, n, phi, th):
        x, y, z = p.x, p.y, p.z
        # Sharp triangular pointed hood peak sloping forward over brow while opening clean V cavity over lower jaw!
        if z > 0.22:
            t = (z - 0.22) / 0.56
            x *= (1.0 - 0.42 * (t ** 1.3))
            z += 0.26 * t
            if y < 0.0:
                y -= 0.42 * t  # menacing forward overhanging cowl peak!
        if y < -0.18 and z <= 0.22:
            # Sweep lower side flaps slightly inward toward collar instead of flaring like a wig!
            if abs(x) < 0.42:
                y += 0.38
            else:
                x *= 0.86
        return Vector((x, y, z))

    # Smooth interior dark shadow backing tucked behind skull + seamless oilskin hood cowl (zero square override_fn!)
    pb.add_sculpted_ellipsoid((hx, hy + 0.14, hz + 0.04), (0.48, 0.28, 0.58), 16, 12, UV_A4_VOID)
    pb.add_sculpted_ellipsoid((hx, hy + 0.08, hz + 0.08), (0.60, 0.66, 0.78), 24, 18, UV_M3_COAT, deform_fn=hood_cowl, noise_amp=0.028, seed=212)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, hy, hz]

    # 3. M333_Jaw
    jx, jy, jz = ox, -0.32, 7.22
    pb = mk("M333_Jaw", (0, jy, jz))
    pb.add_spline_tube([(ox - 0.21, jy + 0.08, jz + 0.06), (ox - 0.15, jy - 0.18, jz - 0.18), (ox, jy - 0.34, jz - 0.25),
                        (ox + 0.15, jy - 0.18, jz - 0.18), (ox + 0.21, jy + 0.08, jz + 0.06)],
                       [0.068, 0.070, 0.084, 0.070, 0.068], steps=12, seg=7, tile=UV_M3_SKIN, noise_amp=0.014)
    pb.add_sculpted_ellipsoid((ox, jy - 0.18, jz - 0.16), (0.14, 0.14, 0.05), 8, 5, UV_A4_VOID)
    for ti in range(6):
        ang = -0.68 + (ti / 5.0) * 1.36
        bx, by = ox + math.sin(ang) * 0.14, jy - 0.18 - math.cos(ang) * 0.13
        pb.add_fang((bx, by, jz - 0.16), (bx, by, jz - 0.07), 0.015, UV_A4_FANG)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, jy, jz]

    # 4-7. Arms (Coat Sleeves + Curled Chunky Drowned Corpse Hands!)
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.94, -0.14, 6.12)
        el = (ox + sgn * 1.10, -0.16, 4.42)
        wr = (ox + sgn * 1.12, -0.34, 2.74)
        pb = mk(f"M333_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_sculpted_ellipsoid(sh, (0.25, 0.25, 0.25), 10, 8, UV_M3_COAT, noise_amp=0.02)
        pb.add_spline_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.04, 0, 0)), el], [0.25, 0.23, 0.22], steps=10, seg=12, tile=UV_M3_COAT, ridge_amp=0.09, ridge_freq=6, noise_amp=0.016)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"M333_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid(el, (0.22, 0.22, 0.22), 10, 8, UV_M3_COAT, noise_amp=0.015)
        cuff = Vector(el).lerp(Vector(wr), 0.85)
        pb.add_spline_tube([el, Vector(el).lerp(cuff, 0.5), cuff], [0.22, 0.20, 0.24], steps=10, seg=12, tile=UV_M3_COAT, ridge_amp=0.09, ridge_freq=6, noise_amp=0.015)
        pb.add_sculpted_ellipsoid((wr[0], wr[1], wr[2] - 0.12), (0.14, 0.09, 0.18), 9, 7, UV_M3_SKIN)
        pb.add_finger((wr[0] - sgn * 0.09, wr[1] - 0.02, wr[2] - 0.14), (-sgn * 0.3, -0.2, -1.0), 0.34, 0.038, UV_M3_SKIN, UV_M3_DARK, bend=(0.50, 0.90))
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            pb.add_finger((wr[0] + u * 0.09, wr[1] - 0.02, wr[2] - 0.27), (u * 0.10, -0.14, -1.0), 0.46 + (0.06 if fi in (1, 2) else 0), 0.036, UV_M3_SKIN, UV_M3_DARK, bend=(0.50, 0.90))
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [el[0] - ox, el[1], el[2]]

    # 8-11. Legs & Boots
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.44, -0.02, 3.85)
        kn = (ox + sgn * 0.44, -0.04, 1.98)
        an = (ox + sgn * 0.44, 0.02, 0.22)
        pb = mk(f"M333_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_spline_tube([hp, Vector(hp).lerp(Vector(kn), 0.5), kn], [0.26, 0.23, 0.20], steps=8, seg=10, tile=UV_M3_DARK, ridge_amp=0.06, ridge_freq=4)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"M333_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        pb.add_spline_tube([kn, (an[0], an[1], 1.10), (an[0], an[1], 0.14)], [0.20, 0.21, 0.23], steps=9, seg=10, tile=UV_M3_DARK, ridge_amp=0.05, ridge_freq=5)
        pb.add_sculpted_ellipsoid((an[0], an[1], 0.72), (0.24, 0.24, 0.14), 10, 6, UV_M3_DARK, noise_amp=0.02)
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.18, 0.24), (0.20, 0.35, 0.18), 12, 8, UV_M3_DARK, noise_amp=0.015)
        pb.add_box((an[0], an[1] - 0.18, 0.09), (0.34, 0.66, 0.18), UV_M3_DARK, bevel_amt=0.03)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [kn[0] - ox, kn[1], kn[2]]

    meta["_EyeGlints"] = [[-0.16, hy - 0.24, hz + 0.06], [0.16, hy - 0.24, hz + 0.06]]
    return parts, meta


def build_aisle4_thing_v5(sc, mat, ox=-8.0):
    col = sc.collection
    parts, meta = {}, {}

    def mk(n, p):
        return Builder(n, (p[0] + ox, p[1], p[2]), mat, col, smooth=True)

    # 1. A4_Torso (Emaciated gaunt predator with integrated anatomical shoulder traps, hollow abdomen, exposed ribs, & dorsal spine ridge!)
    pb = mk("A4_Torso", (0, -0.04, 5.55))
    pb.add_spline_tube([
        (ox, 0.04, 3.72), (ox, 0.02, 4.35), (ox, -0.06, 5.20),
        (ox, -0.18, 6.20), (ox, -0.26, 6.72), (ox, -0.34, 7.22), (ox, -0.37, 7.52),
    ], [
        (0.46, 0.32), (0.32, 0.22), (0.64, 0.36), (0.94, 0.44), (0.48, 0.32), (0.22, 0.22), (0.20, 0.20),
    ], steps=18, seg=14, tile=UV_A4_HIDE, ridge_amp=0.09, ridge_freq=6, noise_amp=0.02)
    for sgn in (-1, 1):
        # Broad scarred trapezius/deltoid yoke arching into shoulder sockets (no floating balls!)
        pb.add_spline_tube([(ox + sgn * 0.24, -0.16, 6.32), (ox + sgn * 0.58, -0.17, 6.30), (ox + sgn * 0.88, -0.18, 6.22)],
                           [0.18, 0.17, 0.15], steps=8, seg=8, tile=UV_A4_HIDE, noise_amp=0.02)
        pb.add_sculpted_ellipsoid((ox + sgn * 0.78, -0.16, 6.22), (0.24, 0.22, 0.19), 10, 8, UV_A4_HIDE, noise_amp=0.02)
        pb.add_spline_tube([(ox + sgn * 0.22, 0.18, 6.00), (ox + sgn * 0.48, 0.38, 6.22), (ox + sgn * 0.62, 0.42, 5.70)],
                           [(0.12, 0.04), (0.16, 0.05), (0.06, 0.02)], steps=8, seg=6, tile=UV_A4_HIDE)
        pb.add_spline_tube([(ox + sgn * 0.15, -0.30, 6.32), (ox + sgn * 0.13, -0.36, 6.88), (ox + sgn * 0.11, -0.39, 7.36)],
                           [0.06, 0.05, 0.045], steps=7, seg=6, tile=UV_A4_MUSCLE)
    for ri in range(5):
        zr = 4.44 + ri * 0.34
        for sgn in (-1, 1):
            w = 0.38 + ri * 0.09
            pb.add_spline_tube([(ox + sgn * 0.08, 0.24, zr + 0.06), (ox + sgn * w, -0.02, zr), (ox + sgn * 0.06, -0.30, zr - 0.08)],
                               [0.048, 0.054, 0.036], steps=8, seg=6, tile=UV_A4_HIDE if ri != 2 else UV_A4_MUSCLE)
    for si in range(7):
        zb = 4.24 + si * 0.40
        yc = 0.22 - si * 0.055
        pb.add_fang((ox, yc, zb), (ox, yc + 0.38, zb + 0.18), 0.058, UV_A4_FANG, curve=(0, 0.06, 0.05))
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, -0.04, 5.55]

    # 2. A4_Head (Deep hollow eye craters + gaunt scowling brow + natural recessed mouth interior & curved canines!)
    hx, hy, hz = ox, -0.38, 7.62
    pb = mk("A4_Head", (0, hy, hz))
    carve_orbital_skull(pb, hx, hy, hz, (0.40, 0.56, 0.56), seed=311, eye_dx=0.17, eye_dz=0.06, eye_rad=0.16, tile_skin=UV_A4_HIDE, hollow_eyes=True, nose_hole=True)
    for sgn in (-1, 1):
        pb.add_spline_tube([(hx + sgn * 0.22, hy + 0.02, hz + 0.24), (hx + sgn * 0.34, hy + 0.30, hz + 0.44), (hx + sgn * 0.28, hy + 0.56, hz + 0.52)],
                           [0.068, 0.034, 0.008], steps=8, seg=6, tile=UV_A4_HIDE)
    pb.add_sculpted_ellipsoid((hx, hy - 0.34, hz - 0.26), (0.18, 0.18, 0.13), 8, 6, UV_A4_VOID)
    for ti in range(9):
        ang = -0.84 + (ti / 8.0) * 1.68
        fx, fy = hx + math.sin(ang) * 0.185, hy - 0.34 - math.cos(ang) * 0.17
        fl = 0.10 + (0.06 if ti in (1, 7) else 0.0)
        pb.add_fang((fx, fy, hz - 0.28), (fx, fy + 0.02, hz - 0.28 - fl), 0.019, UV_A4_FANG, curve=(0, 0.015, 0))
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, hy, hz]

    # 3. A4_Jaw
    jx, jy, jz = ox, -0.34, 7.22
    pb = mk("A4_Jaw", (0, jy, jz))
    pb.add_spline_tube([(ox - 0.23, jy + 0.02, jz + 0.06), (ox - 0.17, jy - 0.32, jz - 0.14), (ox, jy - 0.52, jz - 0.18),
                        (ox + 0.17, jy - 0.32, jz - 0.14), (ox + 0.23, jy + 0.02, jz + 0.06)],
                       [0.070, 0.064, 0.078, 0.064, 0.070], steps=12, seg=7, tile=UV_A4_HIDE, noise_amp=0.012)
    pb.add_sculpted_ellipsoid((ox, jy - 0.26, jz - 0.10), (0.15, 0.16, 0.06), 8, 5, UV_A4_VOID)
    for ti in range(8):
        ang = -0.78 + (ti / 7.0) * 1.56
        bx, by = ox + math.sin(ang) * 0.165, jy - 0.27 - math.cos(ang) * 0.16
        pb.add_fang((bx, by, jz - 0.12), (bx, by + 0.012, jz - 0.02), 0.018, UV_A4_FANG)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, jy, jz]

    # 4-7. Arms + Anatomical Articulated 5-Fingered Claw Hands!
    for side, sgn in (("Left", -1), ("Right", 1)):
        sh = (ox + sgn * 0.88, -0.18, 6.26)
        el = (ox + sgn * 1.04, -0.08, 4.35)
        wr = (ox + sgn * 1.06, -0.28, 2.35)
        pb = mk(f"A4_{side}UpperArm", (sh[0] - ox, sh[1], sh[2]))
        pb.add_sculpted_ellipsoid(sh, (0.135, 0.135, 0.145), 9, 7, UV_A4_HIDE, noise_amp=0.015)
        pb.add_spline_tube([sh, Vector(sh).lerp(Vector(el), 0.5) + Vector((sgn * 0.04, 0.03, 0)), el], [0.16, 0.11, 0.13], steps=10, seg=8, tile=UV_A4_HIDE, ridge_amp=0.14, ridge_freq=5)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [sh[0] - ox, sh[1], sh[2]]

        pb = mk(f"A4_{side}LowerArm", (el[0] - ox, el[1], el[2]))
        pb.add_sculpted_ellipsoid(el, (0.13, 0.14, 0.14), 9, 7, UV_A4_HIDE)
        pb.add_fang((el[0], el[1] + 0.02, el[2]), (el[0] + sgn * 0.10, el[1] + 0.34, el[2] + 0.18), 0.048, UV_A4_HIDE)
        pb.add_spline_tube([el, Vector(el).lerp(Vector(wr), 0.5) + Vector((0, -0.06, 0)), wr], [0.12, 0.09, 0.10], steps=10, seg=8, tile=UV_A4_HIDE, ridge_amp=0.12, ridge_freq=5)
        pb.add_sculpted_ellipsoid((wr[0], wr[1] - 0.02, wr[2] - 0.15), (0.14, 0.085, 0.19), 9, 7, UV_A4_HIDE)
        pb.add_finger((wr[0] - sgn * 0.09, wr[1] - 0.04, wr[2] - 0.14), (-sgn * 0.35, -0.22, -1.0), 0.42, 0.034, UV_A4_HIDE, UV_A4_FANG, bend=(0.45, 0.90))
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            pb.add_finger((wr[0] + u * 0.10, wr[1] - 0.02, wr[2] - 0.28), (u * 0.13, -0.10, -1.0), 0.66 + (0.14 if fi in (1, 2) else 0), 0.032, UV_A4_HIDE, UV_A4_FANG, bend=(0.40, 0.78))
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [el[0] - ox, el[1], el[2]]

    # 8-11. Predator Hind Legs
    for side, sgn in (("Left", -1), ("Right", 1)):
        hp = (ox + sgn * 0.36, 0.02, 3.85)
        kn = (ox + sgn * 0.42, -0.14, 2.02)
        an = (ox + sgn * 0.40, 0.08, 0.18)
        pb = mk(f"A4_{side}UpperLeg", (hp[0] - ox, hp[1], hp[2]))
        pb.add_sculpted_ellipsoid(hp, (0.20, 0.20, 0.19), 9, 7, UV_A4_HIDE)
        pb.add_spline_tube([hp, Vector(hp).lerp(Vector(kn), 0.5) + Vector((0, -0.05, 0)), kn], [0.21, 0.15, 0.14], steps=10, seg=8, tile=UV_A4_HIDE, ridge_amp=0.10, ridge_freq=5)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [hp[0] - ox, hp[1], hp[2]]

        pb = mk(f"A4_{side}LowerLeg", (kn[0] - ox, kn[1], kn[2]))
        pb.add_sculpted_ellipsoid(kn, (0.14, 0.15, 0.14), 9, 7, UV_A4_HIDE)
        pb.add_spline_tube([kn, Vector(kn).lerp(Vector(an), 0.5) + Vector((0, 0.12, 0)), an], [0.13, 0.095, 0.09], steps=9, seg=8, tile=UV_A4_HIDE)
        pb.add_sculpted_ellipsoid((an[0], an[1] - 0.08, 0.12), (0.11, 0.16, 0.10), 8, 6, UV_A4_HIDE)
        for ti in (-1, 0, 1):
            pb.add_spline_tube([(an[0] + ti * 0.06, an[1] - 0.06, 0.14), (an[0] + ti * 0.10, an[1] - 0.36, 0.10), (an[0] + ti * 0.12, an[1] - 0.56, 0.015)],
                               [0.042, 0.025, 0.005], steps=7, seg=5, tile=UV_A4_FANG)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [kn[0] - ox, kn[1], kn[2]]

    meta["_EyeGlints"] = [[-0.17, hy - 0.34, hz + 0.06], [0.17, hy - 0.34, hz + 0.06]]
    return parts, meta


def build_flashlight_v5(sc, mat, ox=16.0):
    """Tactical heavy aluminum flashlight with recessed chrome cup & anodized bezel ring facing strictly -Y (-Z Roblox!)."""
    col = sc.collection
    parts, meta = {}, {}
    cy, cz = 0.0, 0.32
    pb = Builder("Flashlight_Body", (ox, cy, cz), mat, col, smooth=True)
    bm, uv = pb.bm, pb.uv

    def add_y_ring_stack(z_radii_tiles):
        rings = []
        for y, r, seg, knurl in z_radii_tiles:
            ring = []
            for i in range(seg):
                a = (i / float(seg)) * math.tau
                k = 1.0 + (knurl if (i % 2 == 0) else -knurl)
                ring.append(bm.verts.new(pb._loc((ox + math.cos(a) * r * k, y, cz + math.sin(a) * r * k))))
            rings.append((ring, seg))
        return rings

    def loft_y(y0, y1, r0, r1, seg, tile, knurl=0.0, cap0=False, cap1=False):
        rgs = add_y_ring_stack([(y0, r0, seg, knurl), (y1, r1, seg, knurl)])
        a, b = rgs[0][0], rgs[1][0]
        tu0, tv0, tu1, tv1 = tile
        du, dv = tu1 - tu0, tv1 - tv0
        for i in range(seg):
            inext = (i + 1) % seg
            f = bm.faces.new((a[i], a[inext], b[inext], b[i]))
            f.smooth = True
            u0, u1 = i / float(seg), (i + 1) / float(seg)
            for k, lp in enumerate(f.loops):
                lu, lv = ((u0, 0.1), (u1, 0.1), (u1, 0.9), (u0, 0.9))[k]
                lp[uv].uv = (tu0 + lu * du, tv0 + lv * dv)
        for cap, flag, rev in ((a, cap0, False), (b, cap1, True)):
            if not flag:
                continue
            f = bm.faces.new(list(reversed(cap)) if rev else cap)
            f.smooth = False
            for lp in f.loops:
                lp[uv].uv = (tu0 + 0.5 * du, tv0 + 0.5 * dv)

    def bridge_annulus(y0, y1, ro, ri, seg, tile):
        ro_pts, ri_pts = [], []
        for i in range(seg):
            a = (i / float(seg)) * math.tau
            ro_pts.append(bm.verts.new(pb._loc((ox + math.cos(a) * ro, y0, cz + math.sin(a) * ro))))
            ri_pts.append(bm.verts.new(pb._loc((ox + math.cos(a) * ri, y1, cz + math.sin(a) * ri))))
        tu0, tv0, tu1, tv1 = tile
        du, dv = tu1 - tu0, tv1 - tv0
        for i in range(seg):
            inext = (i + 1) % seg
            f = bm.faces.new((ro_pts[i], ro_pts[inext], ri_pts[inext], ri_pts[i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (tu0 + 0.5 * du, tv0 + 0.5 * dv)

    loft_y(0.62, 0.46, 0.155, 0.172, 24, UV_FLASH_BODY, knurl=0.025, cap0=True)
    loft_y(0.46, 0.02, 0.152, 0.152, 24, UV_FLASH_RUBBER, knurl=0.012)
    loft_y(0.02, -0.14, 0.156, 0.165, 24, UV_FLASH_BODY)
    loft_y(-0.14, -0.32, 0.165, 0.258, 24, UV_FLASH_BODY)
    loft_y(-0.32, -0.66, 0.258, 0.264, 24, UV_FLASH_BODY, knurl=0.03)
    # Recessed anodized front rim -> chrome parabolic cup -> recessed lens window!
    bridge_annulus(-0.66, -0.66, 0.264, 0.215, 24, UV_FLASH_BODY)
    bridge_annulus(-0.66, -0.58, 0.215, 0.175, 24, UV_FLASH_CHROME)
    loft_y(-0.57, -0.585, 0.175, 0.170, 24, UV_OTHERS_LENS, cap1=True)
    pb.add_box((ox, -0.05, cz + 0.162), (0.09, 0.14, 0.045), UV_FLASH_RUBBER, bevel_amt=0.012)
    o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, cy, cz]
    meta["lens_offset_blender"] = [0.0, -0.66, 0.0]
    return parts, meta


def build_others_horror_heads_v5(sc, mat, ox=24.0):
    """Sculpts unsettling true-form 3D heads with sunken sockets, bloodshot white glossy eyes, pinprick pupils, & organic nose bridges."""
    col = sc.collection
    parts, meta = {}, {}

    def mk_other_head(prefix, xoff, style):
        hx, hy, hz = xoff, 0.0, 0.65
        pb = Builder(f"{prefix}_Head", (xoff, hy, hz), mat, col, smooth=True)
        if style == "faceless":
            def fl_def(p, n, phi, th):
                x, y, z = p.x, p.y, p.z
                if y < -0.1:
                    for ex in (-0.18, 0.18):
                        de = math.hypot((x - ex), (z - 0.08))
                        if de < 0.16:
                            y += (1.0 - (de / 0.16) ** 2) * 0.09
                    dm = math.hypot(x * 0.65, (z + 0.22) * 1.4)
                    if dm < 0.18:
                        y += (1.0 - (dm / 0.18) ** 2) * 0.08
                return Vector((x, y, z))
            pb.add_sculpted_ellipsoid((hx, hy, hz), (0.49, 0.55, 0.63), 24, 16, UV_OTHERS_FLESH, deform_fn=fl_def, noise_amp=0.014, seed=401)
        else:
            carve_orbital_skull(pb, hx, hy, hz, (0.49, 0.55, 0.63), seed=410 + hash(prefix) % 50,
                                eye_dx=0.18, eye_dz=0.09, eye_rad=0.175, tile_skin=UV_OTHERS_FLESH, nose_bridge=True, hollow_eyes=False)
            # Bloodshot glossy sclera orbs seated cleanly inside eye depressions + crisp dark irises & pinhole pupils on front!
            # Deep-set sunken glossy eyes with overhanging furrowed upper eyelids & tiny pinhole pupils (unsettling, not googly!)
            for ex in (-0.175, 0.175):
                pb.add_sculpted_ellipsoid((hx + ex, hy - 0.315, hz + 0.08), (0.095, 0.072, 0.082), 16, 12, UV_OTHERS_LENS)
                pb.add_sculpted_ellipsoid((hx + ex, hy - 0.376, hz + 0.08), (0.028, 0.018, 0.028), 14, 10, UV_A4_VOID)
                sgn_e = -1 if ex < 0 else 1
                pb.add_spline_tube([(hx + ex - 0.11 * sgn_e, hy - 0.355, hz + 0.12),
                                    (hx + ex, hy - 0.388, hz + 0.145),
                                    (hx + ex + 0.10 * sgn_e, hy - 0.335, hz + 0.115)],
                                   [0.022, 0.036, 0.020], steps=7, seg=6, tile=UV_OTHERS_FLESH)
            n_teeth = 13 if style == "smiler" else (7 if style == "oldlady" else 10)
            arc = 1.02 if style == "smiler" else 0.76
            pb.add_sculpted_ellipsoid((hx, hy - 0.28, hz - 0.30), (0.23, 0.14, 0.12), 10, 6, UV_A4_VOID)
            for ti in range(n_teeth):
                if style == "oldlady" and ti % 2 == 1:
                    continue
                ang = -arc + (ti / float(max(1, n_teeth - 1))) * (arc * 2.0)
                tx = hx + math.sin(ang) * 0.235
                ty = hy - 0.34 - math.cos(ang) * 0.165
                pb.add_fang((tx, ty, hz - 0.28), (tx, ty + 0.01, hz - 0.37 - (0.03 if style == "smiler" else 0.01)), 0.020, UV_A4_FANG)
            if style in ("smiler", "echo"):
                for sgn in (-1, 1):
                    pb.add_spline_tube([(hx + sgn * 0.25, hy - 0.28, hz - 0.24), (hx + sgn * 0.36, hy - 0.10, hz - 0.04)], [0.038, 0.018], steps=6, seg=5, tile=UV_A4_MUSCLE)
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, hy, hz]

        if style != "faceless":
            jx, jy, jz = xoff, 0.04, 0.26
            pb = Builder(f"{prefix}_Jaw", (xoff, jy, jz), mat, col, smooth=True)
            drop = -0.32 if style in ("smiler", "echo") else -0.24
            pb.add_spline_tube([(xoff - 0.29, jy, jz + 0.06), (xoff - 0.21, jy - 0.32, jz + drop * 0.6), (xoff, jy - 0.44, jz + drop),
                                (xoff + 0.21, jy - 0.32, jz + drop * 0.6), (xoff + 0.29, jy, jz + 0.06)],
                               [0.090, 0.084, 0.102, 0.084, 0.090], steps=12, seg=7, tile=UV_OTHERS_FLESH, noise_amp=0.012)
            pb.add_sculpted_ellipsoid((xoff, jy - 0.26, jz + drop * 0.55), (0.19, 0.16, 0.05), 8, 5, UV_A4_VOID)
            for ti in range(max(5, n_teeth - 2)):
                if style == "oldlady" and ti % 2 == 0:
                    continue
                ang = -arc * 0.9 + (ti / float(max(1, n_teeth - 3))) * (arc * 1.8)
                bx, by = xoff + math.sin(ang) * 0.205, jy - 0.29 - math.cos(ang) * 0.145
                pb.add_fang((bx, by, jz + drop * 0.65), (bx, by, jz + drop * 0.65 + 0.095), 0.018, UV_A4_FANG)
            o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, jy, jz]

    mk_other_head("Other_Smiler", ox + 0.0, "smiler")
    mk_other_head("Other_Exact", ox + 2.5, "oldlady")
    mk_other_head("Other_Echo", ox + 5.0, "echo")
    mk_other_head("Other_Faceless", ox + 7.5, "faceless")

    for side, sgn in (("Left", -1), ("Right", 1)):
        px = ox + 10.0 + sgn * 1.0
        pb = Builder(f"Other_{side}ClawHand", (px, 0.0, 0.55), mat, col, smooth=True)
        pb.add_sculpted_ellipsoid((px, 0.0, 0.50), (0.14, 0.08, 0.18), 9, 7, UV_OTHERS_FLESH)
        pb.add_finger((px - sgn * 0.11, -0.02, 0.44), (-sgn * 0.35, -0.22, -1.0), 0.34, 0.030, UV_OTHERS_FLESH, UV_A4_FANG, bend=(0.45, 0.85))
        for fi in range(4):
            u = (fi - 1.5) / 1.5
            pb.add_finger((px + u * 0.10, -0.02, 0.34), (u * 0.14, -0.14, -1.0), 0.52 + (0.10 if fi in (1, 2) else 0), 0.028, UV_OTHERS_FLESH, UV_A4_FANG, bend=(0.35, 0.72))
        o, tc = pb.finish(); parts[o.name] = tc; meta[o.name] = [0, 0.0, 0.55]

    return parts, meta


def render_previews(sc):
    cam = bpy.data.objects.get("V5Cam") or bpy.data.objects.new("V5Cam", bpy.data.cameras.new("V5Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam

    for lname, loc, tgt, energy in (
        ("V5_Key", (2, -14, 11), (0, 0, 4.5), 4800),
        ("V5_Fill", (-10, -12, 8), (0, 0, 4.5), 2200),
        ("V5_Rim", (8, 12, 11), (0, 0, 5.0), 3800),
        ("V5_OthersKey", (28, -8, 3.0), (28, 0, 0.6), 1400),
        ("V5_FlashKey", (17.5, -3.5, 2.0), (16, 0, 0.32), 550),
    ):
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = 6.0
        lo = bpy.data.objects.new(lname, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    w = bpy.data.worlds.get("v5w") or bpy.data.worlds.new("v5w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.07, 0.075, 0.09, 1)
    sc.world = w
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y = 960, 840

    shots = [
        ("_preview_v5_backroom.png", (-2.6, -10.8, 4.8), (0.0, -0.1, 4.3), 34),
        ("_preview_v5_333.png", (5.5, -11.2, 5.0), (8.0, -0.1, 4.5), 34),
        ("_preview_v5_aisle4.png", (-10.6, -11.0, 5.0), (-8.0, -0.1, 4.5), 34),
        ("_preview_v5_heads_close.png", (0.2, -4.6, 7.6), (0.0, -0.35, 7.12), 45),
        ("_preview_v5_a4_head_close.png", (-7.6, -4.4, 7.9), (-8.0, -0.38, 7.45), 46),
        ("_preview_v5_flashlight.png", (17.2, -1.7, 0.9), (16.0, -0.05, 0.32), 42),
        ("_preview_v5_others_heads.png", (27.75, -8.2, 1.3), (27.75, 0.0, 0.50), 36),
    ]
    for fname, cloc, ctgt, lens in shots:
        cam.location = Vector(cloc)
        cam.rotation_euler = (Vector(ctgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        r.filepath = os.path.join(DIR, fname)
        bpy.ops.render.render(write_still=True)


def export_bundle(sc, prefix, ox, fbx_name, match_exact=None):
    for o in sc.collection.objects:
        o.select_set(False)
    sel = []
    for o in sc.collection.objects:
        if o.type == 'MESH' and (o.name in match_exact if match_exact else o.name.startswith(prefix)):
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
    sc, mat = ensure_scene_and_mat()
    br_t, br_m = build_backroom_entity_v5(sc, mat, ox=0.0)
    m3_t, m3_m = build_monster333_v5(sc, mat, ox=8.0)
    a4_t, a4_m = build_aisle4_thing_v5(sc, mat, ox=-8.0)
    fl_t, fl_m = build_flashlight_v5(sc, mat, ox=16.0)
    ot_t, ot_m = build_others_horror_heads_v5(sc, mat, ox=24.0)

    print("V5.1 Tri Counts:")
    print("  BackroomEntity:", sum(br_t.values()), list(br_t.keys()))
    print("  Monster333:    ", sum(m3_t.values()), list(m3_t.keys()))
    print("  Aisle4Thing:   ", sum(a4_t.values()), list(a4_t.keys()))
    print("  Flashlight:    ", sum(fl_t.values()), list(fl_t.keys()))
    print("  OthersHeads:   ", sum(ot_t.values()), list(ot_t.keys()))

    render_previews(sc)

    export_bundle(sc, "BR_", 0.0, "_exp_BackroomEntity_v5.fbx")
    export_bundle(sc, "M333_", 8.0, "_exp_Monster333_v5.fbx")
    export_bundle(sc, "A4_", -8.0, "_exp_Aisle4Thing_v5.fbx")
    export_bundle(sc, "Flashlight_", 16.0, "_exp_Flashlight_v5.fbx")
    for pfx, off, fn in (
        ("Other_Smiler", 24.0, "_exp_OtherSmiler_v5.fbx"),
        ("Other_Exact", 26.5, "_exp_OtherExact_v5.fbx"),
        ("Other_Echo", 29.0, "_exp_OtherEcho_v5.fbx"),
        ("Other_Faceless", 31.5, "_exp_OtherFaceless_v5.fbx"),
    ):
        export_bundle(sc, pfx, off, fn)
    export_bundle(sc, "Other_Hand", 34.0, "_exp_OtherHands_v5.fbx",
                  match_exact={"Other_LeftClawHand", "Other_RightClawHand"})

    with open(os.path.join(DIR, "_v5_horror_meta.json"), "w") as fp:
        json.dump({
            "BackroomEntity": br_m,
            "Monster333": m3_m,
            "Aisle4Thing": a4_m,
            "Flashlight": fl_m,
            "Others": ot_m,
        }, fp, indent=2)

    bpy.ops.wm.save_mainfile()
    print("V5.1 Horror build, renders, and FBX exports complete!")


if __name__ == "__main__":
    main()
