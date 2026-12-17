"""Build all Phase A Blender assets in store_props.blend:
1. Ensure M333 & A4 articulated limb splits export cleanly without duplicate originals
2. Build AAA sculpted BackroomEntity (organic planar-UV skull, 3D ribcage chest cavity, jagged 3D teeth, hinged jaw, long gaunt clawed limbs)
3. Build detailed 1980s DigitalClock (Clock_Body + DigitalClock_Screen)
4. Build detailed AdminShotgun & AdminRevolver (fluted cylinder, heat shroud, pump woodgrain, sights, walnut grips)
5. Export clean FBXs + _v3_rig_meta.json and render full head-to-toe + side 3/4 inspection previews!
"""
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix, Euler

OUT = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Models"
V3_TEX = os.path.join(OUT, "overhaul_v3_atlas.png")

def get_or_make_v3_mat():
    img = bpy.data.images.load(V3_TEX, check_existing=True)
    img.reload()
    m = bpy.data.materials.get("OverhaulV3Mat") or bpy.data.materials.new("OverhaulV3Mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Roughness"].default_value = 0.58
    return m

def pc(c, r, pad=0.014):
    return (c * 0.125 + pad, r * 0.125 + pad, (c + 1) * 0.125 - pad, (r + 1) * 0.125 - pad)

def split_pc_half(rect, right=False):
    u0, v0, u1, v1 = rect
    um = 0.5 * (u0 + u1)
    return (um + 0.006, v0, u1, v1) if right else (u0, v0, um - 0.006, v1)

def get_shells(bm):
    seen = set()
    shells = []
    for f in bm.faces:
        if f in seen: continue
        st = [f]; sh = []; seen.add(f)
        while st:
            cur = st.pop(); sh.append(cur)
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf not in seen:
                        seen.add(lf); st.append(lf)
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

    def _map_quad_uv(self, f, rect):
        u0, v0, u1, v1 = rect
        for l, t in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            l[self.uv].uv = t

    def box(self, center, size, rect, rot_euler=(0,0,0), smooth=False, faces_uv=None):
        cx, cy, cz = center
        hx, hy, hz = size[0]*0.5, size[1]*0.5, size[2]*0.5
        R = Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
        T = Matrix.Translation((cx, cy, cz)) @ R
        pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
        ]
        vs = [self.bm.verts.new(T @ Vector(p)) for p in pts]
        defs = [
            ("front",  (0, 1, 5, 4)),
            ("back",   (2, 3, 7, 6)),
            ("right",  (1, 2, 6, 5)),
            ("left",   (3, 0, 4, 7)),
            ("top",    (4, 5, 6, 7)),
            ("bottom", (3, 2, 1, 0)),
        ]
        for key, idx in defs:
            f = self.bm.faces.new([vs[i] for i in idx])
            f.smooth = smooth
            self._map_quad_uv(f, faces_uv.get(key, rect) if faces_uv else rect)

    def tapered_cyl(self, p0, p1, r0, r1, rect, seg=12, sy=1.0, smooth=True, cap_caps=True):
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0)
        if axis.length < 1e-6: return
        zdir = axis.normalized()
        up = Vector((0, 1, 0)) if abs(zdir.y) < 0.9 else Vector((1, 0, 0))
        xdir = up.cross(zdir).normalized()
        ydir = zdir.cross(xdir).normalized()
        ring0 = [self.bm.verts.new(p0 + xdir*(r0*math.cos(2*math.pi*j/seg)) + ydir*(r0*sy*math.sin(2*math.pi*j/seg))) for j in range(seg)]
        ring1 = [self.bm.verts.new(p1 + xdir*(r1*math.cos(2*math.pi*j/seg)) + ydir*(r1*sy*math.sin(2*math.pi*j/seg))) for j in range(seg)]
        u0, v0, u1, v1 = rect
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([ring0[j], ring0[j2], ring1[j2], ring1[j]])
            f.smooth = smooth
            ua = u0 + (u1 - u0) * (j / seg)
            ub = u0 + (u1 - u0) * ((j + 1) / seg)
            for l, t in zip(f.loops, ((ua, v0), (ub, v0), (ub, v1), (ua, v1))):
                l[self.uv].uv = t
        if cap_caps:
            uc, vc = 0.5*(u0+u1), 0.5*(v0+v1)
            f_bot = self.bm.faces.new(list(reversed(ring0))); f_bot.smooth = smooth
            for l in f_bot.loops: l[self.uv].uv = (uc, v0)
            f_top = self.bm.faces.new(ring1); f_top.smooth = smooth
            for l in f_top.loops: l[self.uv].uv = (uc, v1)

    def loft_rings(self, ring_specs, rect, seg=14, smooth=True, planar_front_bounds=None, planar_rect=None):
        """Loft elliptical/organic cross-section rings; optionally planar-project front faces (-Y) to planar_rect."""
        u0, v0, u1, v1 = rect
        rings = []
        for (c, rx, ry, _vf) in ring_specs:
            c = Vector(c)
            rings.append([
                self.bm.verts.new((c.x + rx*math.cos(2*math.pi*j/seg),
                                   c.y + ry*math.sin(2*math.pi*j/seg),
                                   c.z))
                for j in range(seg)
            ])
        for k in range(len(rings) - 1):
            va = v0 + ring_specs[k][3] * (v1 - v0)
            vb = v0 + ring_specs[k+1][3] * (v1 - v0)
            for j in range(seg):
                j2 = (j + 1) % seg
                f = self.bm.faces.new([rings[k][j], rings[k][j2], rings[k+1][j2], rings[k+1][j]])
                f.smooth = smooth
                ua = u0 + (u1 - u0) * (j / seg)
                ub = u0 + (u1 - u0) * ((j + 1) / seg)
                for l, t in zip(f.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
                    l[self.uv].uv = t
                if planar_front_bounds and planar_rect:
                    f.normal_update()
                    if f.normal.y < -0.35:
                        x_lo, x_hi, z_lo, z_hi = planar_front_bounds
                        cent = f.calc_center_median()
                        if z_lo <= cent.z <= z_hi and x_lo <= cent.x <= x_hi:
                            pu0, pv0, pu1, pv1 = planar_rect
                            for l in f.loops:
                                tx = max(0.0, min(1.0, (l.vert.co.x - x_lo) / max(1e-5, x_hi - x_lo)))
                                tz = max(0.0, min(1.0, (l.vert.co.z - z_lo) / max(1e-5, z_hi - z_lo)))
                                l[self.uv].uv = (pu0 + tx*(pu1 - pu0), pv0 + tz*(pv1 - pv0))
        f_bot = self.bm.faces.new(list(reversed(rings[0])))
        for l in f_bot.loops: l[self.uv].uv = (0.5*(u0+u1), v0)
        f_top = self.bm.faces.new(rings[-1])
        for l in f_top.loops: l[self.uv].uv = (0.5*(u0+u1), v1)

    def sphere(self, center, rx, ry, rz, rect, seg=12, rings_n=8, smooth=True):
        c = Vector(center)
        u0, v0, u1, v1 = rect
        b_pole = self.bm.verts.new((c.x, c.y, c.z - rz))
        t_pole = self.bm.verts.new((c.x, c.y, c.z + rz))
        rings = []
        for r in range(1, rings_n):
            phi = -math.pi/2 + math.pi * (r / rings_n)
            cp, sp = math.cos(phi), math.sin(phi)
            rings.append([
                self.bm.verts.new((c.x + rx*cp*math.cos(2*math.pi*j/seg),
                                   c.y + ry*cp*math.sin(2*math.pi*j/seg),
                                   c.z + rz*sp))
                for j in range(seg)
            ])
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([b_pole, rings[0][j2], rings[0][j]])
            f.smooth = smooth
            for l in f.loops: l[self.uv].uv = (0.5*(u0+u1), v0)
        for r in range(len(rings) - 1):
            va = v0 + (v1 - v0) * ((r + 1) / rings_n)
            vb = v0 + (v1 - v0) * ((r + 2) / rings_n)
            for j in range(seg):
                j2 = (j + 1) % seg
                f = self.bm.faces.new([rings[r][j], rings[r][j2], rings[r+1][j2], rings[r+1][j]])
                f.smooth = smooth
                ua = u0 + (u1 - u0) * (j / seg)
                ub = u0 + (u1 - u0) * ((j + 1) / seg)
                for l, t in zip(f.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
                    l[self.uv].uv = t
        for j in range(seg):
            j2 = (j + 1) % seg
            f = self.bm.faces.new([rings[-1][j], rings[-1][j2], t_pole])
            f.smooth = smooth
            for l in f.loops: l[self.uv].uv = (0.5*(u0+u1), v1)

    def fluted_cylinder(self, p0, p1, r_outer, flutes, rect_metal, seg=24):
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0).normalized()
        xdir = Vector((1, 0, 0))
        ydir = Vector((0, 0, 1)) if abs(axis.y) > 0.8 else axis.cross(xdir).normalized()
        rings = []
        for t in (0.0, 0.14, 0.20, 0.78, 0.84, 1.0):
            c = p0.lerp(p1, t)
            in_flute_zone = (0.18 <= t <= 0.80)
            ring = []
            for j in range(seg):
                ang = 2 * math.pi * j / seg
                flute_wave = math.cos(flutes * ang)
                rad = r_outer
                if in_flute_zone and flute_wave > 0.35:
                    rad -= 0.026 * ((flute_wave - 0.35) / 0.65)
                elif 0.0 < t < 1.0:
                    rad += 0.005
                else:
                    rad -= 0.015
                ring.append(self.bm.verts.new(c + xdir*(rad*math.cos(ang)) + ydir*(rad*math.sin(ang))))
            rings.append(ring)
        u0, v0, u1, v1 = rect_metal
        for k in range(len(rings) - 1):
            for j in range(seg):
                j2 = (j + 1) % seg
                f = self.bm.faces.new([rings[k][j], rings[k][j2], rings[k+1][j2], rings[k+1][j]])
                f.smooth = True
                for l in f.loops: l[self.uv].uv = (0.5*(u0+u1), 0.5*(v0+v1))
        fb = self.bm.faces.new(list(reversed(rings[0])))
        for l in fb.loops: l[self.uv].uv = (0.5*(u0+u1), v0)
        ft = self.bm.faces.new(rings[-1])
        for l in ft.loops: l[self.uv].uv = (0.5*(u0+u1), v1)

    def finish(self, name, material, scene, pivot_world=(0,0,0)):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        px, py, pz = pivot_world
        if abs(px) > 1e-6 or abs(py) > 1e-6 or abs(pz) > 1e-6:
            bmesh.ops.translate(self.bm, vec=(-px, -py, -pz), verts=self.bm.verts)
        bnd = ensure_outward_watertight(self.bm)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me); self.bm.free()
        me.materials.append(material)
        ob = bpy.data.objects.new(name, me)
        ob.location = pivot_world
        scene.collection.objects.link(ob)
        ob["bnd"] = bnd
        print(f"Built {name}: faces={len(me.polygons)} bnd={bnd} dims={[round(d,2) for d in ob.dimensions]}")
        return ob

def render_clean_articulated_monsters():
    sc4 = bpy.data.scenes["Week4"]
    bpy.context.window.scene = sc4
    art_names = [
        "M333_Head", "M333_Torso",
        "M333_LeftUpperArm", "M333_LeftLowerArm", "M333_RightUpperArm", "M333_RightLowerArm",
        "M333_LeftUpperLeg", "M333_LeftLowerLeg", "M333_RightUpperLeg", "M333_RightLowerLeg",
        "A4_Head", "A4_Torso",
        "A4_LeftUpperArm", "A4_LeftLowerArm", "A4_RightUpperArm", "A4_RightLowerArm",
        "A4_LeftUpperLeg", "A4_LeftLowerLeg", "A4_RightUpperLeg", "A4_RightLowerLeg",
    ]
    # Temporarily hide original unsplit limbs during preview render & move A4 right / M333 left cleanly
    hidden = []
    for o in sc4.collection.objects:
        if o.type == 'MESH' and o.name not in art_names:
            o.hide_render = True; hidden.append(o)
    saved = {}
    for n in art_names:
        ob = bpy.data.objects[n]; saved[n] = ob.location.copy()
        ob.location.x += (3.0 if n.startswith("A4_") else -3.0)
        ob.select_set(True)
    cam4 = bpy.data.objects["ShowCam"]; sc4.camera = cam4
    cam4.location = Vector((0.0, -13.5, 5.2))
    cam4.rotation_euler = (Vector((0, 0, 4.8)) - cam4.location).to_track_quat('-Z', 'Y').to_euler()
    sc4.render.resolution_x, sc4.render.resolution_y = 1200, 750
    sc4.render.filepath = os.path.join(OUT, "_preview_articulated_monsters.png")
    bpy.ops.render.render(write_still=True)

    # Export clean FBX containing ONLY art_names!
    for o in sc4.collection.objects: o.select_set(o.name in art_names)
    bpy.context.view_layer.objects.active = bpy.data.objects["M333_Torso"]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, "_exp_ArticulatedMonsters.fbx"),
        use_selection=True, object_types={'MESH'},
        path_mode='COPY', embed_textures=True,
        axis_forward='-Z', axis_up='Y',
        use_triangles=True, mesh_smooth_type='FACE', bake_space_transform=True
    )
    for n, loc in saved.items(): bpy.data.objects[n].location = loc
    for o in hidden: o.hide_render = False
    print("Verified & exported clean _exp_ArticulatedMonsters.fbx")

def build_overhaul_v3():
    sc = bpy.data.scenes.get("OverhaulV3") or bpy.data.scenes.new("OverhaulV3")
    for o in list(sc.collection.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.window.scene = sc
    mat = get_or_make_v3_mat()

    SKIN  = pc(0, 7)
    SKULL = pc(1, 7)
    RIBS  = pc(2, 7)
    SUIT  = pc(3, 7)
    HAZ   = pc(4, 7)
    CLAW  = pc(5, 7)
    JAW_T = pc(6, 7)
    HAIR  = pc(7, 7)
    BONE  = pc(1, 1)
    BLOOD = pc(4, 5)
    BLACK = pc(3, 1)

    # ============== A. SCULPTED BACKROOM ENTITY (standing at X=0, Z=0..8.65) ==============
    # 1. LowerTorso / Pelvis
    mb = MeshBuilder()
    mb.loft_rings([
        ((0, 0.02, 3.50), 0.62, 0.38, 0.0),
        ((0, 0.00, 3.92), 0.70, 0.43, 0.5),
        ((0, 0.00, 4.32), 0.56, 0.36, 1.0),
    ], SUIT, seg=14)
    # Tightly contoured utility belt hugging waist cleanly
    mb.loft_rings([
        ((0, 0.00, 3.98), 0.73, 0.45, 0.0),
        ((0, 0.00, 4.14), 0.73, 0.45, 1.0),
    ], HAZ, seg=14, smooth=False)
    mb.finish("BR_LowerTorso", mat, sc, (0, 0, 3.90))

    # 2. UpperTorso: hunched skeletal ribcage integrated inside shredded dark jumpsuit
    mb = MeshBuilder()
    mb.loft_rings([
        ((0,  0.00, 4.20), 0.54, 0.35, 0.0),
        ((0, -0.04, 4.75), 0.66, 0.42, 0.25),
        ((0, -0.10, 5.45), 0.88, 0.52, 0.55),
        ((0, -0.14, 6.08), 1.04, 0.54, 0.82),
        ((0, -0.06, 6.48), 0.52, 0.34, 1.0),
    ], SUIT, seg=16, planar_front_bounds=(-0.55, 0.55, 4.75, 5.95), planar_rect=RIBS)
    # 3D sculpted central sternum & 5 pairs of protruding bony curved ribs inside chest lesion!
    mb.tapered_cyl((0, -0.53, 5.95), (0, -0.50, 4.82), 0.06, 0.04, BONE, seg=8)
    for rz in (5.82, 5.60, 5.38, 5.16, 4.94):
        for sgn in (-1.0, 1.0):
            mb.tapered_cyl((0.04*sgn, -0.53, rz), (0.36*sgn, -0.44, rz - 0.06), 0.042, 0.032, BONE, seg=6)
    # 6 protruding dorsal vertebrae ridges along hunched back (+Y)
    for vz in (4.58, 4.92, 5.26, 5.60, 5.94, 6.26):
        mb.box((0, 0.42, vz), (0.16, 0.20, 0.14), BONE, rot_euler=(0.35, 0, 0))
    # Torn collar lapels & shoulder socket capsules
    mb.sphere((0, 0, 4.25), 0.36, 0.32, 0.26, SUIT)
    for sgn in (-1.0, 1.0):
        mb.sphere((1.05*sgn, -0.12, 6.05), 0.27, 0.27, 0.27, SUIT)
    mb.finish("BR_UpperTorso", mat, sc, (0, 0, 4.25))

    # 3. Sinewy Neck leaning slightly forward
    mb = MeshBuilder()
    mb.loft_rings([
        ((0, -0.06, 6.40), 0.28, 0.26, 0.0),
        ((0, -0.16, 6.72), 0.21, 0.22, 0.5),
        ((0, -0.24, 7.05), 0.24, 0.24, 1.0),
    ], SKIN, seg=12)
    mb.finish("BR_Neck", mat, sc, (0, -0.06, 6.45))

    # 4. Head: Organically sculpted elongated skull + planar front skull texture + 3D fangs
    mb = MeshBuilder()
    mb.loft_rings([
        ((0, -0.24, 6.96), 0.25, 0.27, 0.0),
        ((0, -0.32, 7.28), 0.41, 0.45, 0.18),
        ((0, -0.34, 7.66), 0.49, 0.54, 0.48),
        ((0, -0.34, 7.98), 0.52, 0.56, 0.72),
        ((0, -0.26, 8.26), 0.48, 0.52, 0.88),
        ((0, -0.20, 8.56), 0.30, 0.34, 0.96),
        ((0, -0.18, 8.68), 0.12, 0.14, 1.00),
    ], SKIN, seg=18, planar_front_bounds=(-0.52, 0.52, 7.26, 8.34), planar_rect=SKULL)
    # 6 needle-sharp 3D upper fangs curving down cleanly from upper jaw rim
    for tx in (-0.24, -0.14, -0.05, 0.05, 0.14, 0.24):
        mb.tapered_cyl((tx, -0.74, 7.36), (tx*0.95, -0.77, 7.16), 0.028, 0.005, BONE, seg=6)
    # Ragged matted black tendon hair tufts trailing down skull crown/back
    for hx in (-0.36, -0.18, 0.0, 0.18, 0.36):
        mb.tapered_cyl((hx, 0.18, 8.28), (hx*1.12, 0.36, 7.18), 0.12, 0.03, HAIR, seg=8)
    mb.finish("BR_Head", mat, sc, (0, -0.24, 6.98))

    # 5. Articulated Jaw: Tapered mandible arch + lower fangs + pointed gaunt chin
    mb = MeshBuilder()
    # Left & right jaw rami meeting at pointed chin
    mb.tapered_cyl((-0.34, -0.26, 7.24), (-0.18, -0.74, 6.96), 0.10, 0.09, SKIN, seg=8)
    mb.tapered_cyl(( 0.34, -0.26, 7.24), ( 0.18, -0.74, 6.96), 0.10, 0.09, SKIN, seg=8)
    mb.tapered_cyl((-0.18, -0.74, 6.96), ( 0.18, -0.74, 6.96), 0.09, 0.09, SKIN, seg=8)
    mb.box((0, -0.52, 7.08), (0.52, 0.44, 0.14), BLACK) # dark inner mouth floor
    for tx in (-0.20, -0.10, 0.0, 0.10, 0.20):
        mb.tapered_cyl((tx, -0.72, 7.04), (tx, -0.74, 7.22), 0.026, 0.005, BONE, seg=6)
    mb.finish("BR_Jaw", mat, sc, (0, -0.24, 7.24))

    # 6. Articulated Long Gaunt Arms + 4-Claw Hands + Legs/Feet
    for side, sgn in (("Left", -1.0), ("Right", 1.0)):
        sx, sy, sz = 1.05 * sgn, -0.12, 6.05
        ex, ey, ez = 1.15 * sgn, -0.10, 4.38
        wx, wy, wz = 1.20 * sgn, -0.20, 2.58

        mb = MeshBuilder()
        mb.sphere((sx, sy, sz), 0.25, 0.25, 0.25, SUIT)
        mb.tapered_cyl((sx, sy, sz), (ex, ey, ez), 0.23, 0.15, SUIT, seg=12)
        mb.sphere((ex, ey, ez), 0.16, 0.16, 0.16, SKIN)
        mb.finish(f"BR_{side}UpperArm", mat, sc, (sx, sy, sz))

        mb = MeshBuilder()
        mb.sphere((ex, ey, ez), 0.15, 0.15, 0.15, SKIN)
        mb.tapered_cyl((ex, ey, ez), (wx, wy, wz), 0.15, 0.10, SKIN, seg=12)
        mb.sphere((wx, wy, wz), 0.11, 0.11, 0.11, SKIN)
        mb.finish(f"BR_{side}LowerArm", mat, sc, (ex, ey, ez))

        # Slender organic palm + 3 splayed articulated blade-claws + opposing thumb claw
        mb = MeshBuilder()
        mb.tapered_cyl((wx, wy, wz), (wx, wy - 0.03, wz - 0.28), 0.11, 0.13, SKIN, seg=10, sy=0.7)
        for off_y in (-0.09, 0.0, 0.09):
            c_top = (wx - 0.02*sgn, wy + off_y, wz - 0.24)
            c_mid = (wx - 0.10*sgn, wy + off_y - 0.04, wz - 0.62)
            c_tip = (wx - 0.20*sgn, wy + off_y - 0.16, wz - 1.02)
            mb.tapered_cyl(c_top, c_mid, 0.038, 0.024, CLAW, seg=6)
            mb.tapered_cyl(c_mid, c_tip, 0.024, 0.006, CLAW, seg=6)
        mb.tapered_cyl((wx + 0.06*sgn, wy - 0.10, wz - 0.16), (wx + 0.02*sgn, wy - 0.28, wz - 0.48), 0.032, 0.008, CLAW, seg=6)
        mb.finish(f"BR_{side}Hand", mat, sc, (wx, wy, wz))

        hx, hy, hz = 0.44 * sgn, 0.0, 3.80
        kx, ky, kz = 0.46 * sgn, -0.04, 2.06
        ax, ay, az = 0.46 * sgn, 0.0, 0.30

        mb = MeshBuilder()
        mb.sphere((hx, hy, hz), 0.28, 0.28, 0.28, SUIT)
        mb.tapered_cyl((hx, hy, hz), (kx, ky, kz), 0.29, 0.18, SUIT, seg=12)
        mb.sphere((kx, ky, kz), 0.19, 0.19, 0.19, SUIT)
        mb.finish(f"BR_{side}UpperLeg", mat, sc, (hx, hy, hz))

        mb = MeshBuilder()
        mb.sphere((kx, ky, kz), 0.18, 0.18, 0.18, SKIN)
        mb.tapered_cyl((kx, ky, kz), (ax, ay, az), 0.19, 0.12, SKIN, seg=12)
        mb.sphere((ax, ay, az), 0.13, 0.13, 0.13, SKIN)
        mb.finish(f"BR_{side}LowerLeg", mat, sc, (kx, ky, kz))

        mb = MeshBuilder()
        mb.tapered_cyl((ax, ay + 0.12, 0.14), (ax, ay - 0.50, 0.10), 0.17, 0.14, CLAW, seg=10, sy=0.72)
        mb.box((ax, ay - 0.18, 0.06), (0.30, 0.62, 0.12), BLACK)
        for ty in (-0.09, 0.0, 0.09):
            mb.tapered_cyl((ax + ty, ay - 0.46, 0.10), (ax + ty*1.15, ay - 0.66, 0.02), 0.042, 0.008, CLAW, seg=6)
        mb.finish(f"BR_{side}Foot", mat, sc, (ax, ay, az))

    # ============== B. DIGITAL CLOCK (X=5.0) ==============
    CK_CASE  = pc(0, 5); CK_VENT  = pc(1, 5); CK_FACE  = pc(2, 5)
    CK_BAR   = pc(3, 5); CK_RED   = pc(4, 5); CK_LABEL = pc(5, 5); CK_RUB = pc(6, 5)

    cx0 = 5.0
    mb = MeshBuilder()
    # Body uses clean matte charcoal bezel frame on front (`CK_CASE`) while Screen carries `CK_FACE`!
    mb.box((cx0, 0.0, 0.36), (1.42, 0.76, 0.62), CK_CASE,
           faces_uv={"left": CK_VENT, "right": CK_VENT, "back": CK_LABEL, "front": CK_CASE},
           rot_euler=(math.radians(-14), 0, 0))
    mb.box((cx0, 0.02, 0.06), (1.46, 0.84, 0.10), CK_CASE)
    for fx in (-0.60, 0.60):
        for fy in (-0.32, 0.32):
            mb.box((cx0 + fx, fy, 0.02), (0.14, 0.14, 0.04), CK_RUB)
    mb.box((cx0 - 0.16, 0.06, 0.69), (0.62, 0.22, 0.08), CK_BAR, rot_euler=(math.radians(-14), 0, 0))
    mb.box((cx0 + 0.34, 0.06, 0.68), (0.14, 0.14, 0.07), CK_RED)
    mb.box((cx0 + 0.52, 0.06, 0.68), (0.12, 0.14, 0.07), CK_BAR)
    mb.tapered_cyl((cx0 - 0.45, 0.40, 0.18), (cx0 - 0.45, 0.54, 0.12), 0.06, 0.045, CK_RUB, seg=8)
    mb.finish("DigitalClock_Body", mat, sc, (cx0, 0.0, 0.0))

    # Clean dark smoked glass faceplate recessed inside a brushed-chrome bezel border!
    mb = MeshBuilder()
    mb.box((cx0, -0.39, 0.36), (1.24, 0.03, 0.48), CK_BAR, rot_euler=(math.radians(-14), 0, 0))
    mb.box((cx0, -0.405, 0.36), (1.16, 0.03, 0.40), BLACK, rot_euler=(math.radians(-14), 0, 0))
    mb.finish("DigitalClock_Screen", mat, sc, (cx0, 0.0, 0.0))

    # ============== C. ADMIN SHOTGUN (X=9.0, Y=0, Z=2.0) ==============
    GUN_DARK = pc(0, 3); GUN_WOOD = pc(1, 3); GUN_GRIP = pc(2, 3)
    GUN_STEEL = pc(3, 3); GUN_VENT = pc(4, 3); GUN_BRASS = pc(5, 3)

    sx0, sz0 = 9.0, 2.0
    mb = MeshBuilder()
    mb.box((sx0, -0.35, sz0 + 0.12), (0.26, 0.92, 0.34), GUN_DARK)
    mb.box((sx0 + 0.135, -0.42, sz0 + 0.18), (0.02, 0.34, 0.12), GUN_STEEL)
    mb.box((sx0, 0.34, sz0 + 0.02), (0.21, 0.62, 0.28), GUN_WOOD, rot_euler=(math.radians(-18), 0, 0))
    mb.box((sx0, 0.92, sz0 - 0.10), (0.22, 0.66, 0.38), GUN_WOOD, rot_euler=(math.radians(-6), 0, 0))
    mb.box((sx0, 1.26, sz0 - 0.12), (0.23, 0.08, 0.40), CK_RUB, rot_euler=(math.radians(-6), 0, 0))
    mb.box((sx0, 0.02, sz0 - 0.16), (0.18, 0.24, 0.44), GUN_GRIP, rot_euler=(math.radians(22), 0, 0))
    mb.box((sx0, -0.22, sz0 - 0.12), (0.08, 0.26, 0.04), GUN_DARK)
    mb.box((sx0, -0.22, sz0 - 0.06), (0.04, 0.06, 0.12), GUN_STEEL, rot_euler=(math.radians(-20), 0, 0))
    mb.tapered_cyl((sx0, -0.78, sz0 + 0.21), (sx0, -2.55, sz0 + 0.21), 0.075, 0.068, GUN_DARK, seg=14)
    mb.tapered_cyl((sx0, -0.82, sz0 + 0.23), (sx0, -2.18, sz0 + 0.23), 0.090, 0.090, GUN_VENT, seg=14)
    mb.tapered_cyl((sx0, -0.78, sz0 + 0.04), (sx0, -2.38, sz0 + 0.04), 0.060, 0.060, GUN_STEEL, seg=12)
    mb.box((sx0, -2.30, sz0 + 0.12), (0.17, 0.10, 0.28), GUN_DARK)
    mb.tapered_cyl((sx0, -1.08, sz0 + 0.04), (sx0, -1.86, sz0 + 0.04), 0.12, 0.125, GUN_WOOD, seg=12)
    mb.box((sx0, -0.05, sz0 + 0.31), (0.12, 0.08, 0.05), GUN_DARK)
    mb.box((sx0, -2.48, sz0 + 0.28), (0.03, 0.06, 0.038), split_pc_half(GUN_BRASS, right=True))
    mb.finish("AdminShotgun", mat, sc, (sx0, 0.0, sz0))

    # ============== D. ADMIN REVOLVER (X=13.0, Y=0, Z=2.0) ==============
    rx0, rz0 = 13.0, 2.0
    mb = MeshBuilder()
    mb.box((rx0, 0.04, rz0 - 0.18), (0.16, 0.22, 0.46), GUN_GRIP, rot_euler=(math.radians(24), 0, 0))
    mb.box((rx0, 0.05, rz0 - 0.16), (0.175, 0.08, 0.08), split_pc_half(GUN_BRASS, right=False))
    mb.box((rx0, -0.28, rz0 + 0.06), (0.16, 0.56, 0.26), GUN_STEEL)
    mb.box((rx0, -0.28, rz0 + 0.22), (0.16, 0.48, 0.07), GUN_DARK)
    mb.box((rx0, -0.24, rz0 - 0.13), (0.07, 0.22, 0.04), GUN_STEEL)
    mb.box((rx0, -0.22, rz0 - 0.07), (0.04, 0.06, 0.10), GUN_STEEL, rot_euler=(math.radians(-18), 0, 0))
    mb.box((rx0, -0.01, rz0 + 0.22), (0.06, 0.14, 0.09), GUN_DARK, rot_euler=(math.radians(-35), 0, 0))
    mb.fluted_cylinder((rx0, -0.08, rz0 + 0.09), (rx0, -0.48, rz0 + 0.09), 0.155, 6, GUN_STEEL, seg=24)
    mb.tapered_cyl((rx0, -0.50, rz0 + 0.14), (rx0, -1.38, rz0 + 0.14), 0.068, 0.062, GUN_STEEL, seg=14)
    mb.box((rx0, -0.94, rz0 + 0.05), (0.11, 0.86, 0.12), GUN_DARK)
    mb.box((rx0, -0.94, rz0 + 0.22), (0.08, 0.86, 0.05), GUN_DARK)
    mb.box((rx0, -1.32, rz0 + 0.255), (0.03, 0.07, 0.04), split_pc_half(GUN_BRASS, right=True))
    mb.finish("AdminRevolver", mat, sc, (rx0, 0.0, rz0))

    # ============== Lighting & Visual Inspection Renders ==============
    cam = bpy.data.objects.get("V3Cam") or bpy.data.objects.new("V3Cam", bpy.data.cameras.new("V3Cam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam

    for lname, loc, tgt, energy in (
        ("KeyLight", (2, -10, 12), (4, 0, 3.5), 2600),
        ("FillLight", (-6, -8, 6), (0, 0, 4.5), 1100),
        ("RimLight", (6, 8, 9), (4, 0, 3.5), 1500),
        ("GunKey", (14.5, -5.0, 5.0), (11, -0.6, 2.0), 1800),
    ):
        ld = bpy.data.lights.new(lname, 'AREA'); ld.energy = energy; ld.size = 7
        lo = bpy.data.objects.new(lname, ld); sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    w = bpy.data.worlds.get("v3w") or bpy.data.worlds.new("v3w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.07, 0.07, 0.09, 1)
    sc.world = w
    r = sc.render; r.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y = 1100, 820

    # Render 1: Full BackroomEntity head-to-toe 3/4 view!
    cam.location = Vector((-3.2, -11.8, 5.0))
    cam.rotation_euler = (Vector((0, -0.2, 4.35)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 35
    r.filepath = os.path.join(OUT, "_preview_backroom_entity.png")
    bpy.ops.render.render(write_still=True)

    # Render 2: DigitalClock closeup 3/4 view!
    cam.location = Vector((6.2, -2.4, 1.35))
    cam.rotation_euler = (Vector((5.0, -0.05, 0.35)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 38
    r.filepath = os.path.join(OUT, "_preview_clock_3q.png")
    bpy.ops.render.render(write_still=True)

    # Render 3: Side-3/4 view of AdminShotgun & AdminRevolver!
    cam.location = Vector((15.8, -4.4, 2.8))
    cam.rotation_euler = (Vector((10.8, -0.45, 2.02)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 34
    r.filepath = os.path.join(OUT, "_preview_guns_side.png")
    bpy.ops.render.render(write_still=True)

    # Export clean bundles
    for o in sc.collection.objects: o.select_set(False)
    br_meta = {}
    for o in sc.collection.objects:
        if o.type == 'MESH' and o.name.startswith("BR_"):
            o.select_set(True)
            br_meta[o.name] = [round(v, 4) for v in o.location]
    bpy.context.view_layer.objects.active = bpy.data.objects["BR_UpperTorso"]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, "_exp_BackroomEntity.fbx"),
        use_selection=True, object_types={'MESH'},
        path_mode='COPY', embed_textures=True,
        axis_forward='-Z', axis_up='Y',
        use_triangles=True, mesh_smooth_type='FACE', bake_space_transform=True
    )

    for o in sc.collection.objects: o.select_set(False)
    for n in ("DigitalClock_Body", "DigitalClock_Screen"):
        ob = bpy.data.objects[n]; ob.location.x -= cx0; ob.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects["DigitalClock_Body"]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, "_exp_DigitalClock.fbx"),
        use_selection=True, object_types={'MESH'},
        path_mode='COPY', embed_textures=True,
        axis_forward='-Z', axis_up='Y',
        use_triangles=True, mesh_smooth_type='FACE', bake_space_transform=True
    )
    for n in ("DigitalClock_Body", "DigitalClock_Screen"):
        bpy.data.objects[n].location.x += cx0

    for single in ("AdminShotgun", "AdminRevolver"):
        for o in sc.collection.objects: o.select_set(False)
        ob = bpy.data.objects[single]; keep = ob.location.copy(); ob.location = (0, 0, 0)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(OUT, single + ".fbx"),
            use_selection=True, object_types={'MESH'},
            path_mode='COPY', embed_textures=True,
            axis_forward='-Z', axis_up='Y',
            use_triangles=True, mesh_smooth_type='FACE', bake_space_transform=True
        )
        ob.location = keep

    art_pivots = {}
    for o in bpy.data.scenes["Week4"].collection.objects:
        if o.type == 'MESH' and (o.name.startswith("M333_") or o.name.startswith("A4_")):
            art_pivots[o.name] = [round(v, 4) for v in o.location]
    with open(os.path.join(OUT, "_v3_rig_meta.json"), "w") as fp:
        json.dump({"BR": br_meta, "Art": art_pivots}, fp, indent=2)
    print("Exported _exp_BackroomEntity.fbx, _exp_DigitalClock.fbx, AdminShotgun.fbx, AdminRevolver.fbx")

render_clean_articulated_monsters()
build_overhaul_v3()
bpy.ops.wm.save_mainfile()
