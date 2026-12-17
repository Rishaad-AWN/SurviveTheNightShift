"""Build the four administrative weapons + export FBX + preview render.

AdminRailgun, AdminMinigun, AdminFreezeRay, AdminGrenadeLauncher.
Conventions copied from build_overhaul_assets.py:
  fronts face -Y, Z is up, units are Roblox studs, tile atlas is 8x8 (admin_guns_atlas.png).
"""
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix, Euler

OUT = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
ATLAS = os.path.join(OUT, "admin_guns_atlas.png")


def get_mat():
    img = bpy.data.images.load(ATLAS, check_existing=True)
    img.reload()
    m = bpy.data.materials.get("AdminGunsMat") or bpy.data.materials.new("AdminGunsMat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs[0], o.inputs[0])
    bsdf.inputs["Roughness"].default_value = 0.46
    bsdf.inputs["Metallic"].default_value = 0.35
    return m


def pc(c, r, w=1, h=1, pad=0.006):
    return (c * 0.125 + pad, r * 0.125 + pad, (c + w) * 0.125 - pad, (r + h) * 0.125 - pad)


def get_shells(bm):
    seen, shells = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        st, sh = [f], []
        seen.add(f)
        while st:
            cur = st.pop()
            sh.append(cur)
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf not in seen:
                        seen.add(lf)
                        st.append(lf)
        shells.append(sh)
    return shells


def ensure_outward_watertight(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    for sh in get_shells(bm):
        bmesh.ops.recalc_face_normals(bm, faces=sh)
        bm.normal_update()
        vs = list({v for f in sh for v in f.verts})
        cent = sum((v.co for v in vs), Vector((0, 0, 0))) / max(len(vs), 1)
        vol = sum((f.verts[0].co - cent).dot(f.normal) * f.calc_area() for f in sh)
        if vol < -1e-6:
            bmesh.ops.reverse_faces(bm, faces=sh)
            bm.normal_update()
    return sum(1 for e in bm.edges if e.is_boundary)


class MeshBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _uv(self, f, rect):
        u0, v0, u1, v1 = rect
        for l, t in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            l[self.uv].uv = t

    def box(self, center, size, rect, rot_euler=(0, 0, 0), smooth=False, faces_uv=None):
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        T = Matrix.Translation((cx, cy, cz)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
        pts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
               (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        vs = [self.bm.verts.new(T @ Vector(p)) for p in pts]
        for key, idx in (("front", (0, 1, 5, 4)), ("back", (2, 3, 7, 6)), ("right", (1, 2, 6, 5)),
                         ("left", (3, 0, 4, 7)), ("top", (4, 5, 6, 7)), ("bottom", (3, 2, 1, 0))):
            f = self.bm.faces.new([vs[i] for i in idx])
            f.smooth = smooth
            self._uv(f, faces_uv.get(key, rect) if faces_uv else rect)

    def cyl(self, p0, p1, r0, r1, rect, seg=14, sy=1.0, smooth=True, caps=True):
        p0, p1 = Vector(p0), Vector(p1)
        axis = p1 - p0
        if axis.length < 1e-7:
            return
        zd = axis.normalized()
        up = Vector((0, 1, 0)) if abs(zd.y) < 0.9 else Vector((1, 0, 0))
        xd = up.cross(zd).normalized()
        yd = zd.cross(xd).normalized()
        ring0 = [self.bm.verts.new(p0 + xd * (r0 * math.cos(2 * math.pi * j / seg)) + yd * (r0 * sy * math.sin(2 * math.pi * j / seg))) for j in range(seg)]
        ring1 = [self.bm.verts.new(p1 + xd * (r1 * math.cos(2 * math.pi * j / seg)) + yd * (r1 * sy * math.sin(2 * math.pi * j / seg))) for j in range(seg)]
        u0, v0, u1, v1 = rect
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([ring0[j], ring0[j2], ring1[j2], ring1[j]])
            f.smooth = smooth
            ua = u0 + (u1 - u0) * (j / seg)
            ub = u0 + (u1 - u0) * ((j + 1) / seg)
            for l, t in zip(f.loops, ((ua, v0), (ub, v0), (ub, v1), (ua, v1))):
                l[self.uv].uv = t
        if caps:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            fb = self.bm.faces.new(list(reversed(ring0)))
            fb.smooth = False
            for l in fb.loops:
                l[self.uv].uv = (uc, vc)
            ft = self.bm.faces.new(ring1)
            ft.smooth = False
            for l in ft.loops:
                l[self.uv].uv = (uc, vc)

    def tube(self, p0, p1, r_out, r_in, rect_out, rect_in, seg=20, smooth=True):
        """Hollow ring -- see the barrels through it instead of a solid cap disc."""
        p0, p1 = Vector(p0), Vector(p1)
        axis = p1 - p0
        if axis.length < 1e-7:
            return
        zd = axis.normalized()
        up = Vector((0, 1, 0)) if abs(zd.y) < 0.9 else Vector((1, 0, 0))
        xd = up.cross(zd).normalized()
        yd = zd.cross(xd).normalized()

        def ring(c, r):
            return [self.bm.verts.new(c + xd * (r * math.cos(2 * math.pi * j / seg))
                                      + yd * (r * math.sin(2 * math.pi * j / seg))) for j in range(seg)]

        o0, o1 = ring(p0, r_out), ring(p1, r_out)
        i0, i1 = ring(p0, r_in), ring(p1, r_in)
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([o0[j], o0[j2], o1[j2], o1[j]])
            f.smooth = smooth
            self._uv(f, rect_out)
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([i0[j2], i0[j], i1[j], i1[j2]])
            f.smooth = smooth
            self._uv(f, rect_in)
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([o0[j], i0[j], i0[j2], o0[j2]])
            f.smooth = False
            self._uv(f, rect_out)
            f2 = self.bm.faces.new([o1[j2], i1[j2], i1[j], o1[j]])
            f2.smooth = False
            self._uv(f2, rect_out)

    def sphere(self, center, r, rect, seg=12, rings_n=8):
        c = Vector(center)
        u0, v0, u1, v1 = rect
        b_pole = self.bm.verts.new((c.x, c.y, c.z - r))
        t_pole = self.bm.verts.new((c.x, c.y, c.z + r))
        rs = []
        for k in range(1, rings_n):
            phi = -math.pi / 2 + math.pi * (k / rings_n)
            cp, sp = math.cos(phi), math.sin(phi)
            rs.append([self.bm.verts.new((c.x + r * cp * math.cos(2 * math.pi * j / seg),
                                          c.y + r * cp * math.sin(2 * math.pi * j / seg),
                                          c.z + r * sp)) for j in range(seg)])
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([b_pole, rs[0][j2], rs[0][j]])
            f.smooth = True
            for l in f.loops:
                l[self.uv].uv = (0.5 * (u0 + u1), v0)
        for k in range(len(rs) - 1):
            va = v0 + (v1 - v0) * ((k + 1) / rings_n)
            vb = v0 + (v1 - v0) * ((k + 2) / rings_n)
            for j in range(seg):
                j2 = (j + 1) % seg
                f = self.bm.faces.new([rs[k][j], rs[k][j2], rs[k + 1][j2], rs[k + 1][j]])
                f.smooth = True
                ua = u0 + (u1 - u0) * (j / seg)
                ub = u0 + (u1 - u0) * ((j + 1) / seg)
                for l, t in zip(f.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
                    l[self.uv].uv = t
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([rs[-1][j], rs[-1][j2], t_pole])
            f.smooth = True
            for l in f.loops:
                l[self.uv].uv = (0.5 * (u0 + u1), v1)

    def finish(self, name, material, scene, pivot=(0, 0, 0)):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        px, py, pz = pivot
        if abs(px) > 1e-6 or abs(py) > 1e-6 or abs(pz) > 1e-6:
            bmesh.ops.translate(self.bm, vec=(-px, -py, -pz), verts=self.bm.verts)
        bnd = ensure_outward_watertight(self.bm)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(material)
        ob = bpy.data.objects.new(name, me)
        ob.location = pivot
        scene.collection.objects.link(ob)
        ob["bnd"] = bnd
        ob["tris"] = sum(len(p.vertices) - 2 for p in me.polygons)
        print("built %-24s tris=%-5d bnd=%d dims=%s" % (name, ob["tris"], bnd, [round(d, 3) for d in ob.dimensions]))
        return ob


# ---- atlas tiles ----
GUNMETAL = pc(0, 0); STEEL = pc(1, 0); POLY = pc(2, 0); BRASS = pc(3, 0)
CHROME = pc(4, 0);  COPPER = pc(5, 0); ENERGY = pc(6, 0); ORANGE = pc(7, 0)
RUBBER = pc(0, 1);  WOOD = pc(1, 1);  DANGER = pc(2, 1); CRYO = pc(3, 1)
ICE = pc(4, 1);     OLIVE = pc(5, 1); STRIPE = pc(6, 1); SCORCH = pc(7, 1)
BELT = pc(0, 2);    LENS = pc(1, 2);  VENT = pc(2, 2);   PANEL = pc(3, 2)
RUST = pc(4, 2);    STENCIL = pc(5, 2); BORE = pc(6, 2); LAMP = pc(7, 2)

mat = get_mat()
sc = bpy.data.scenes.get("Props") or bpy.data.scenes.new("Props")
bpy.context.window.scene = sc
BASE_Z = 2.0


# ==================== 1. ADMIN RAILGUN (X = 18) ====================
X = 18.0
b = MeshBuilder()
b.box((X, 0.78, BASE_Z - 0.10), (0.30, 1.12, 0.50), GUNMETAL, rot_euler=(math.radians(5), 0, 0),
      faces_uv={"top": STENCIL, "left": STENCIL, "right": STENCIL})
b.box((X, 1.36, BASE_Z - 0.14), (0.32, 0.13, 0.56), RUBBER)
b.box((X, 0.95, BASE_Z - 0.02), (0.24, 0.28, 0.10), STEEL)
b.box((X, -0.32, BASE_Z), (0.34, 1.86, 0.46), GUNMETAL,
      faces_uv={"left": PANEL, "right": PANEL, "top": STEEL})
b.box((X, -0.32, BASE_Z + 0.25), (0.24, 1.64, 0.09), STEEL)
b.box((X, 0.10, BASE_Z + 0.43), (0.17, 0.60, 0.17), POLY)
b.cyl((X, -0.21, BASE_Z + 0.43), (X, -0.26, BASE_Z + 0.43), 0.076, 0.076, LENS, seg=16)
b.cyl((X, 0.41, BASE_Z + 0.43), (X, 0.46, BASE_Z + 0.43), 0.072, 0.072, BORE, seg=16)
b.box((X - 0.09, 0.02, BASE_Z + 0.33), (0.05, 0.18, 0.14), POLY)
b.box((X + 0.09, 0.02, BASE_Z + 0.33), (0.05, 0.18, 0.14), POLY)
b.box((X, 0.50, BASE_Z - 0.42), (0.19, 0.24, 0.52), RUBBER, rot_euler=(math.radians(22), 0, 0))
b.box((X, 0.24, BASE_Z - 0.30), (0.09, 0.40, 0.06), STEEL)
b.box((X, 0.06, BASE_Z - 0.42), (0.09, 0.07, 0.20), STEEL, rot_euler=(math.radians(-16), 0, 0))
b.box((X, -0.54, BASE_Z - 0.30), (0.22, 0.44, 0.34), POLY)
b.box((X, -0.54, BASE_Z - 0.47), (0.18, 0.30, 0.06), BRASS)
b.box((X - 0.175, -0.10, BASE_Z + 0.04), (0.02, 0.34, 0.18), DANGER)
b.box((X + 0.175, -0.55, BASE_Z + 0.02), (0.02, 0.20, 0.12), STENCIL)
b.cyl((X, -1.22, BASE_Z + 0.01), (X, -3.86, BASE_Z + 0.01), 0.128, 0.112, SCORCH, seg=18)
b.cyl((X, -3.86, BASE_Z + 0.01), (X, -4.02, BASE_Z + 0.01), 0.150, 0.150, STEEL, seg=18)
b.cyl((X, -1.52, BASE_Z + 0.01), (X, -1.74, BASE_Z + 0.01), 0.255, 0.255, COPPER, seg=20)
b.cyl((X, -1.44, BASE_Z + 0.01), (X, -1.52, BASE_Z + 0.01), 0.215, 0.255, ICE, seg=20)
b.cyl((X, -1.74, BASE_Z + 0.01), (X, -1.82, BASE_Z + 0.01), 0.255, 0.215, ICE, seg=20)
b.cyl((X, -2.52, BASE_Z + 0.01), (X, -2.74, BASE_Z + 0.01), 0.255, 0.255, COPPER, seg=20)
b.cyl((X, -2.44, BASE_Z + 0.01), (X, -2.52, BASE_Z + 0.01), 0.215, 0.255, ICE, seg=20)
b.cyl((X, -2.74, BASE_Z + 0.01), (X, -2.82, BASE_Z + 0.01), 0.255, 0.215, ICE, seg=20)
b.cyl((X, -1.80, BASE_Z + 0.01), (X, -2.46, BASE_Z + 0.01), 0.168, 0.168, ENERGY, seg=16)
b.box((X, -1.30, BASE_Z + 0.01), (0.30, 0.14, 0.30), STEEL)
b.box((X, -2.95, BASE_Z + 0.01), (0.26, 0.12, 0.26), VENT)
b.box((X, -4.16, BASE_Z + 0.01), (0.34, 0.34, 0.34), GUNMETAL)
b.box((X - 0.185, -4.16, BASE_Z + 0.01), (0.02, 0.22, 0.16), STRIPE)
b.cyl((X, -4.34, BASE_Z + 0.01), (X, -4.36, BASE_Z + 0.01), 0.118, 0.118, BORE, seg=18)
b.box((X - 0.20, -1.05, BASE_Z - 0.16), (0.05, 0.34, 0.09), POLY)
b.box((X + 0.20, -1.05, BASE_Z - 0.16), (0.05, 0.34, 0.09), POLY)
b.finish("AdminRailgun", mat, sc, (X, 0.0, BASE_Z))


# ==================== 2. ADMIN MINIGUN (X = 22) ====================
X = 22.0
b = MeshBuilder()
# receiver: squared-off olive housing, not a bare tube
b.box((X, 0.10, BASE_Z), (0.62, 1.44, 0.62), OLIVE,
      faces_uv={"top": STENCIL, "left": BELT, "right": STENCIL, "bottom": BELT})
b.box((X, 0.10, BASE_Z + 0.36), (0.50, 1.20, 0.10), STEEL)
b.box((X, 0.10, BASE_Z - 0.36), (0.46, 1.10, 0.09), PANEL)
b.cyl((X, 0.46, BASE_Z), (X, 0.82, BASE_Z), 0.30, 0.30, PANEL, seg=20)
b.cyl((X, 0.82, BASE_Z), (X, 0.90, BASE_Z), 0.30, 0.285, SCORCH, seg=20)
b.cyl((X, -0.62, BASE_Z), (X, -1.06, BASE_Z), 0.34, 0.34, STEEL, seg=20)
b.box((X, -0.80, BASE_Z + 0.36), (0.40, 0.34, 0.12), PANEL)
# six barrels -- kept short so the cluster reads as a cluster, not a bundle of pipes
for i in range(6):
    ang = i * math.pi / 3
    ox, oz = math.cos(ang) * 0.175, math.sin(ang) * 0.175
    b.cyl((X + ox, -0.98, BASE_Z + oz), (X + ox, -2.86, BASE_Z + oz), 0.054, 0.050, STEEL, seg=10)
    b.cyl((X + ox, -2.72, BASE_Z + oz), (X + ox, -2.86, BASE_Z + oz), 0.060, 0.060, SCORCH, seg=10)
# hollow shroud rings: tube() so the barrels stay visible through the gaps
b.tube((X, -1.02, BASE_Z), (X, -1.20, BASE_Z), 0.285, 0.215, PANEL, POLY, seg=20)
b.tube((X, -2.46, BASE_Z), (X, -2.60, BASE_Z), 0.275, 0.205, PANEL, POLY, seg=20)
b.tube((X, -2.74, BASE_Z), (X, -2.88, BASE_Z), 0.272, 0.202, STEEL, POLY, seg=20)
# top carry rail + lamp
b.box((X, 0.30, BASE_Z + 0.47), (0.10, 0.62, 0.09), GUNMETAL,
      faces_uv={"top": STEEL})
b.box((X, 0.58, BASE_Z + 0.40), (0.09, 0.09, 0.14), STEEL)
b.box((X, 0.02, BASE_Z + 0.40), (0.09, 0.09, 0.14), STEEL)
b.box((X + 0.32, -0.40, BASE_Z + 0.14), (0.03, 0.16, 0.10), LAMP)
# left-side ammo can -- one solid piece, no floating feed arm
b.box((X - 0.54, -0.12, BASE_Z - 0.08), (0.46, 0.78, 0.52), OLIVE,
      faces_uv={"right": STENCIL, "left": STENCIL, "front": STENCIL, "back": BELT, "top": BELT})
b.box((X - 0.34, -0.12, BASE_Z - 0.30), (0.14, 0.56, 0.16), BRASS)
b.box((X - 0.54, -0.12, BASE_Z + 0.19), (0.30, 0.50, 0.05), BELT)
# twin rear grips
b.box((X + 0.22, 0.66, BASE_Z - 0.34), (0.14, 0.22, 0.52), RUBBER, rot_euler=(math.radians(16), 0, 0))
b.box((X - 0.22, 0.66, BASE_Z - 0.34), (0.14, 0.22, 0.52), RUBBER, rot_euler=(math.radians(16), 0, 0))
b.box((X + 0.22, 0.60, BASE_Z - 0.60), (0.15, 0.11, 0.07), POLY)
b.box((X - 0.22, 0.60, BASE_Z - 0.60), (0.15, 0.11, 0.07), POLY)
b.finish("AdminMinigun", mat, sc, (X, 0.0, BASE_Z))


# ==================== 3. ADMIN FREEZE RAY (X = 26) ====================
X = 26.0
b = MeshBuilder()
b.box((X, 0.32, BASE_Z), (0.36, 1.24, 0.50), POLY,
      faces_uv={"left": PANEL, "right": PANEL, "top": CRYO})
b.box((X, 0.94, BASE_Z + 0.03), (0.30, 0.14, 0.42), SCORCH)
b.cyl((X, 0.62, BASE_Z + 0.35), (X, -0.46, BASE_Z + 0.35), 0.168, 0.168, CRYO, seg=18)
b.cyl((X, 0.62, BASE_Z + 0.35), (X, 0.70, BASE_Z + 0.35), 0.175, 0.175, CHROME, seg=18)
b.cyl((X, -0.46, BASE_Z + 0.35), (X, -0.54, BASE_Z + 0.35), 0.175, 0.175, CHROME, seg=18)
for yy in (0.34, 0.04, -0.26):
    b.cyl((X, yy + 0.05, BASE_Z + 0.35), (X, yy, BASE_Z + 0.35), 0.190, 0.190, ICE, seg=18)
b.box((X, 0.10, BASE_Z + 0.56), (0.16, 0.30, 0.08), STEEL)
b.cyl((X, -0.10, BASE_Z + 0.60), (X, -0.12, BASE_Z + 0.60), 0.085, 0.085, LENS, seg=16)
b.box((X, 0.78, BASE_Z + 0.24), (0.20, 0.18, 0.10), STEEL)
b.cyl((X, 0.86, BASE_Z + 0.30), (X, 0.88, BASE_Z + 0.30), 0.062, 0.062, LENS, seg=14)
b.cyl((X, -0.28, BASE_Z), (X, -1.30, BASE_Z), 0.175, 0.245, CRYO, seg=20)
b.tube((X, -1.28, BASE_Z), (X, -1.52, BASE_Z), 0.278, 0.198, CHROME, POLY, seg=20)
b.tube((X, -1.50, BASE_Z), (X, -1.56, BASE_Z), 0.285, 0.205, CRYO, POLY, seg=20)
# recessed emitter: a glow at the back of the nozzle, not a black hole
b.cyl((X, -1.30, BASE_Z), (X, -1.34, BASE_Z), 0.205, 0.205, LENS, seg=20)
b.sphere((X, -1.38, BASE_Z), 0.16, ICE, seg=14, rings_n=8)
for i in range(3):
    ang = i * math.tau / 3 + math.pi / 2
    px, pz = X + math.cos(ang) * 0.255, BASE_Z + math.sin(ang) * 0.255
    b.box((px, -1.36, pz), (0.08, 0.26, 0.08), ICE, rot_euler=(0, 0, ang))
b.box((X, 0.05, BASE_Z - 0.34), (0.20, 0.42, 0.22), POLY)
b.box((X, 0.86, BASE_Z - 0.34), (0.18, 0.24, 0.48), RUBBER, rot_euler=(math.radians(20), 0, 0))
b.box((X, 0.62, BASE_Z - 0.22), (0.09, 0.34, 0.06), STEEL)
b.box((X - 0.19, 0.08, BASE_Z + 0.02), (0.02, 0.30, 0.16), DANGER)
b.box((X + 0.19, -0.36, BASE_Z - 0.02), (0.06, 0.36, 0.26), VENT)
b.finish("AdminFreezeRay", mat, sc, (X, 0.0, BASE_Z))


# ==================== 4. ADMIN GRENADE LAUNCHER (X = 30) ====================
X = 30.0
b = MeshBuilder()
b.cyl((X, -0.16, BASE_Z), (X, -2.62, BASE_Z), 0.235, 0.215, GUNMETAL, seg=18)
b.cyl((X, -2.62, BASE_Z), (X, -2.80, BASE_Z), 0.255, 0.255, STRIPE, seg=18)
b.cyl((X, -2.78, BASE_Z), (X, -2.82, BASE_Z), 0.198, 0.198, BORE, seg=18)
b.cyl((X, -0.06, BASE_Z), (X, -0.66, BASE_Z), 0.315, 0.315, PANEL, seg=22)
b.cyl((X, -0.06, BASE_Z), (X, 0.02, BASE_Z), 0.30, 0.30, STEEL, seg=22)
for i in range(6):
    ang = i * math.pi / 3
    ox, oz = math.cos(ang) * 0.185, math.sin(ang) * 0.185
    b.cyl((X + ox, -0.68, BASE_Z + oz), (X + ox, -0.72, BASE_Z + oz), 0.072, 0.072, BORE, seg=12)
    b.cyl((X + ox, -0.70, BASE_Z + oz), (X + ox, -0.76, BASE_Z + oz), 0.055, 0.055, BRASS, seg=12)
b.box((X, 0.14, BASE_Z + 0.34), (0.11, 0.62, 0.12), STEEL)
b.box((X, 0.44, BASE_Z + 0.30), (0.09, 0.10, 0.10), POLY)
b.cyl((X, -0.10, BASE_Z + 0.42), (X, -0.12, BASE_Z + 0.42), 0.058, 0.058, LENS, seg=14)
b.box((X, 1.02, BASE_Z - 0.10), (0.26, 0.96, 0.40), OLIVE,
      faces_uv={"left": STENCIL, "right": STENCIL})
b.box((X, 1.52, BASE_Z - 0.12), (0.28, 0.11, 0.44), RUBBER)
b.box((X, 0.52, BASE_Z - 0.34), (0.18, 0.22, 0.44), RUBBER, rot_euler=(math.radians(22), 0, 0))
b.box((X, 0.30, BASE_Z - 0.22), (0.09, 0.34, 0.06), STEEL)
b.box((X, 0.16, BASE_Z - 0.32), (0.09, 0.06, 0.16), STEEL)
b.box((X - 0.20, -1.30, BASE_Z + 0.02), (0.02, 0.28, 0.16), DANGER)
b.cyl((X, -1.52, BASE_Z), (X, -1.64, BASE_Z), 0.242, 0.242, STRIPE, seg=18)
b.box((X + 0.26, -1.05, BASE_Z - 0.06), (0.08, 0.30, 0.26), VENT)
b.box((X, 0.86, BASE_Z + 0.10), (0.24, 0.16, 0.24), STEEL)
b.finish("AdminGrenadeLauncher", mat, sc, (X, 0.0, BASE_Z))


# ==================== EXPORT + MANIFEST ====================
GUNS = ["AdminRailgun", "AdminMinigun", "AdminFreezeRay", "AdminGrenadeLauncher"]
manifest = {}
for n in GUNS:
    ob = bpy.data.objects[n]
    for o in sc.collection.objects:
        o.select_set(False)
    keep = ob.location.copy()
    ob.location = (0, 0, 0)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, n + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                             path_mode='COPY', embed_textures=True,
                             axis_forward='-Z', axis_up='Y', use_triangles=True,
                             mesh_smooth_type='FACE', bake_space_transform=True)
    ob.location = keep
    me = ob.data
    # matrix_world is stale right after the location swap -- bounds come from LOCAL
    # verts, which is exactly the space the pivot (local origin) sits in.
    xs = [v.co for v in me.vertices]
    mn = [min(p[i] for p in xs) for i in range(3)]
    mx = [max(p[i] for p in xs) for i in range(3)]
    manifest[n] = {"tris": ob["tris"],
                   "bounds": [round(c, 4) for c in (mn[0], mn[1], mn[2], mx[0], mx[1], mx[2])],
                   "dims": [round(d, 3) for d in ob.dimensions]}
    print("exported", path)

with open(os.path.join(OUT, "admin_guns_manifest.json"), "w") as f:
    json.dump(manifest, f, indent=2)
print(json.dumps(manifest, indent=2))


# ==================== PREVIEW RENDER ====================
from mathutils import Vector as _V

sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'None'
w = bpy.data.worlds.get("grey") or bpy.data.worlds.new("grey")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.055, 0.06, 0.075, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.4
sc.world = w

cd = bpy.data.cameras.get("GunRig") or bpy.data.cameras.new("GunRig")
cd.lens = 60
cam = bpy.data.objects.get("GunRigObj")
if not cam:
    cam = bpy.data.objects.new("GunRigObj", cd)
    sc.collection.objects.link(cam)
cam.data = cd
sc.camera = cam


def aim(loc, target):
    cam.location = _V(loc)
    cam.rotation_euler = (_V(target) - _V(loc)).to_track_quat('-Z', 'Y').to_euler()


for nm, loc, energy, size in (("GunKey", (14, -16, 15), 5200, 16),
                              ("GunFill", (36, -10, 7), 2600, 14),
                              ("GunRim", (24, 14, 13), 4200, 16)):
    ld = bpy.data.lights.get(nm) or bpy.data.lights.new(nm, 'AREA')
    ld.energy, ld.size = energy, size
    lo = bpy.data.objects.get(nm)
    if not lo:
        lo = bpy.data.objects.new(nm, ld)
        sc.collection.objects.link(lo)
    lo.data = ld
    lo.location = loc
    lo.rotation_euler = (_V((24, -1.5, 2.0)) - _V(loc)).to_track_quat('-Z', 'Y').to_euler()

sc.render.resolution_x, sc.render.resolution_y = 1900, 950
aim((29.0, -27.0, 9.5), (23.6, -1.4, 2.4))
sc.render.filepath = os.path.join(OUT, "_preview_admin_guns.png")
bpy.ops.render.render(write_still=True)

sc.render.resolution_x, sc.render.resolution_y = 1100, 780
for n, x in (("AdminRailgun", 18.0), ("AdminMinigun", 22.0), ("AdminFreezeRay", 26.0), ("AdminGrenadeLauncher", 30.0)):
    aim((x + 5.2, -8.6, 5.4), (x, -1.0, 2.0))
    sc.render.filepath = os.path.join(OUT, "_preview_" + n + ".png")
    bpy.ops.render.render(write_still=True)
print("PREVIEWS DONE")
