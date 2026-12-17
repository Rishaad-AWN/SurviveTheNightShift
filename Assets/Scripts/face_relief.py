"""Regular face decals: a sculpted 3D face relief rendered front-on (Blender, Cycles) -> RGBA PNG.
Layout matches the classic head decal (eyes at y +0.29, mouth at y -0.38 in [-1,1] space).
Usage inside Blender: exec(open(path).read()); make_face(name, params)
"""
import bpy, math, os
import numpy as np
from mathutils import Vector

OUT = r"C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\Decals"


def _scene():
    sc = bpy.data.scenes.get("FaceScene") or bpy.data.scenes.new("FaceScene")
    for o in list(sc.collection.objects):
        bpy.data.objects.remove(o)
    sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.get("FaceWorld") or bpy.data.worlds.new("FaceWorld"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.78
    sc.world = w
    return sc


def _link(sc, o):
    sc.collection.objects.link(o); return o


def _mat(name, base, rough=0.5, sss=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.04, 0.015, 0.01)
    return m, b


def _skin_mat(name, color, blotch):
    m, b = _mat(name, color, 0.55, 0.15)
    nt = m.node_tree; L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 6
    L(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.4; mr.inputs[2].default_value = 0.7
    mr.inputs[3].default_value = 0; mr.inputs[4].default_value = blotch; L(nz.outputs["Fac"], mr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*color, 1)
    mx.inputs["B"].default_value = (color[0] * 0.78, color[1] * 0.62, color[2] * 0.62, 1)
    L(mr.outputs[0], mx.inputs["Factor"]); L(mx.outputs["Result"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    pn = nt.nodes.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 160
    L(tc.outputs["Object"], pn.inputs["Vector"]); L(pn.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return m


def _eye_mat(name, iris, iris_r, pupil_r, black=False):
    m, b = _mat(name, (0.82, 0.8, 0.76), 0.04)
    nt = m.node_tree; L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    def M(op, a, bb=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, s in enumerate((a, bb)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: L(s, n.inputs[i])
        return n.outputs[0]
    r = M("SQRT", M("ADD", M("MULTIPLY", sep.outputs[0], sep.outputs[0]), M("MULTIPLY", sep.outputs[2], sep.outputs[2])))
    front = M("LESS_THAN", sep.outputs[1], 0.0)
    def ring(rad, soft):
        n = nt.nodes.new("ShaderNodeMapRange"); n.inputs[1].default_value = rad; n.inputs[2].default_value = rad - soft
        L(r, n.inputs[0]); return M("MULTIPLY", n.outputs[0], front)
    col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"
    col.inputs["A"].default_value = (0.8, 0.77, 0.72, 1)
    # bloodshot veins in the sclera
    vn = nt.nodes.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 30; vn.inputs["Detail"].default_value = 8
    L(tc.outputs["Object"], vn.inputs["Vector"])
    veins = M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", vn.outputs["Fac"], 0.5)), 0.018), M("GREATER_THAN", r, iris_r * 1.3))
    sc_ = nt.nodes.new("ShaderNodeMix"); sc_.data_type = "RGBA"; L(veins, sc_.inputs["Factor"])
    sc_.inputs["A"].default_value = (0.8, 0.77, 0.72, 1); sc_.inputs["B"].default_value = (0.55, 0.08, 0.07, 1)
    ir = nt.nodes.new("ShaderNodeMix"); ir.data_type = "RGBA"; L(ring(iris_r, 0.012), ir.inputs["Factor"])
    L(sc_.outputs["Result"], ir.inputs["A"]); ir.inputs["B"].default_value = (*iris, 1)
    pu = nt.nodes.new("ShaderNodeMix"); pu.data_type = "RGBA"; L(ring(pupil_r, 0.006), pu.inputs["Factor"])
    L(ir.outputs["Result"], pu.inputs["A"]); pu.inputs["B"].default_value = (0.004, 0.004, 0.004, 1)
    if black:
        b.inputs["Base Color"].default_value = (0.006, 0.005, 0.005, 1)
    else:
        L(pu.outputs["Result"], b.inputs["Base Color"])
    return m


def _grid(sc, name, fn, n=320):
    xs = np.linspace(-1, 1, n)
    verts, faces = [], []
    for j, y in enumerate(xs):
        for i, x in enumerate(xs):
            verts.append((x, -fn(x, y), y))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i; faces.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    return _link(sc, bpy.data.objects.new(name, me))


def _sphere(sc, name, loc, r, mat, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = _link(sc, bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot
    me.materials.append(mat); return o


def g(x, y, cx, cy, r):
    return math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (r * r))


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def make_face(name, P):
    """P keys: skin (rgb 0..1 linear), eye_y, eye_x, eye_w, eye_h, eye_dy (L/R height diff), lid (0..1 open),
    iris (rgb), iris_r, pupil_r, black_eyes, look (rad yaw L,R), mouth_y, mouth_w, mouth_curve, mouth_open,
    teeth (count, 0 = none), smile_cheeks, wrinkles, sunken"""
    sc = _scene()
    ex, ey, ew, eh = P["eye_x"], P["eye_y"], P["eye_w"], P["eye_h"]
    my, mw, mc, mo = P["mouth_y"], P["mouth_w"], P["mouth_curve"], P["mouth_open"]
    eyes = [(-ex, ey + P.get("eye_dy", 0) / 2), (ex, ey - P.get("eye_dy", 0) / 2)]

    def eye_ap(x, y):
        for cx, cy in eyes:
            u = (x - cx) / ew
            if abs(u) < 1:
                half = eh * (1 - u * u) ** 0.65
                v = y - cy - 0.15 * eh * u  # slight almond tilt
                if -half * 0.9 < v < half: return True
        return False

    def mouth_ap(x, y):
        if abs(x) >= mw: return False
        u = x / mw
        mid = my + mc * u * u
        half = mo * (1 - u ** 4) ** 0.6 / 2   # full-width opening: teeth show right out to the corners
        return abs(y - mid) < half

    def h(x, y):
        if eye_ap(x, y) or mouth_ap(x, y): return -0.35
        d = 0.0
        for cx, cy in eyes:
            d += 0.045 * g(x, y, cx, cy + eh * 1.6, 0.17)            # brow
            d -= P.get("sunken", 0.05) * g(x, y, cx, cy, 0.2)          # socket
            ring_ = abs(math.hypot((x - cx) / ew, (y - cy) / (eh * 1.1)) - 1.05)
            d += 0.022 * math.exp(-(ring_ / 0.12) ** 2)                 # eyelid rim
            d += P.get("bags", 0.0) * g(x, y, cx, cy - eh * 1.7, 0.1)  # under-eye bags
        # nose
        d += 0.09 * math.exp(-(x / 0.075) ** 2) * ss(0.22, 0.12, y) * ss(-0.12, -0.02, y)
        d += 0.11 * g(x, y, 0, -0.05, 0.1)
        for s in (-1, 1):
            d -= 0.07 * g(x, y, 0.065 * s, -0.11, 0.035)
            d += 0.04 * g(x, y, 0.11 * s, -0.07, 0.07)                  # alar wing
            ch = P.get("smile_cheeks", 0.0)
            d += (0.035 + ch) * g(x, y, 0.4 * s, -0.12 + ch * 1.5, 0.2)  # cheek
            # nasolabial fold
            ty = my + mc + 0.02                                           # fold ends just outside the mouth corner
            if ty < y < -0.08:
                t = (y + 0.08) / (ty + 0.08); fx = 0.13 + t * (mw * 0.98 - 0.13)
                d -= (0.012 + ch * 0.25) * math.exp(-((abs(x) - fx) / 0.03) ** 2)
        # lips
        if abs(x) < mw * 1.15:
            u = min(1.0, abs(x) / (mw * 1.15)); mid = my + mc * (x / mw) ** 2
            d += 0.04 * (1 - u * u) * math.exp(-((y - mid - mo / 2 - 0.035) / 0.035) ** 2)
            d += 0.05 * (1 - u * u) * math.exp(-((y - mid + mo / 2 + 0.045) / 0.045) ** 2)
        d += 0.05 * g(x, y, 0, my - 0.3, 0.2)                           # chin
        wr = P.get("wrinkles", 0.0)
        if wr:
            d += wr * 0.003 * math.sin(y * 70 + math.sin(x * 5) * 2.5) * ss(0.5, 0.64, y) * (1 - ss(0.8, 0.95, abs(x)))  # forehead
            for cx, cy in eyes:                                          # crow's feet (smooth falloff, no seams)
                w = ss(abs(cx) + ew * 0.7, abs(cx) + ew * 1.3, abs(x)) * math.exp(-((y - cy) / 0.09) ** 2) * math.exp(-((abs(x) - abs(cx) - ew * 1.6) / 0.15) ** 2)
                d += wr * 0.004 * w * math.sin(math.atan2(y - cy, abs(x) - abs(cx)) * 12)
            d += wr * 0.003 * math.sin(x * 140) * math.exp(-((y - my) / 0.06) ** 2) * (1 - ss(mw * 0.8, mw * 1.2, abs(x)))  # lip lines
        return d

    face = _grid(sc, "Face", h)
    face.data.materials.append(_skin_mat("FaceSkin_" + name, P["skin"], P.get("blotch", 0.35)))
    em = _eye_mat("FaceEye_" + name, P.get("iris", (0.2, 0.25, 0.3)), P.get("iris_r", 0.07), P.get("pupil_r", 0.03), P.get("black_eyes", False))
    R = max(ew, eh) * 1.25
    for k, (cx, cy) in enumerate(eyes):
        yaw = P.get("look", (0, 0))[k]
        _sphere(sc, f"Eye{k}", (cx, R - 0.03 + P.get("sunken", 0.05) * 0.8, cy), R, em, rot=(0, 0, yaw))  # sit inside the socket
    # mouth interior + teeth
    mi, _ = _mat("MouthIn_" + name, (0.035, 0.008, 0.008), 0.3)
    me = bpy.data.meshes.new("MouthIn"); me.from_pydata([(-mw, 0.12, my - 0.2), (mw, 0.12, my - 0.2), (mw, 0.12, my + 0.2), (-mw, 0.12, my + 0.2)], [], [(0, 1, 2, 3)])
    o = _link(sc, bpy.data.objects.new("MouthIn", me)); me.materials.append(mi)
    nt_ = P.get("teeth", 0)
    if nt_:
        tm, _ = _mat("Teeth_" + name, (0.62, 0.56, 0.42), 0.25)
        gm, _ = _mat("Gum_" + name, (0.32, 0.06, 0.06), 0.35)
        for row, sgn in (("up", 1), ("lo", -1)):
            for i in range(nt_):
                x = -mw * 0.92 + (i + 0.5) * (1.84 * mw / nt_); u = x / mw
                mid = my + mc * u * u
                half = mo * (1 - u ** 4) ** 0.6 / 2
                th = max(0.004, half * 0.95)
                bpy.ops.mesh.primitive_cube_add(size=1)
                t = bpy.context.active_object
                for c in t.users_collection: c.objects.unlink(t)
                sc.collection.objects.link(t)
                t.scale = (1.84 * mw / nt_ * 0.9, 0.04, th)
                t.location = (x, 0.03 + 0.02 * u * u, mid + sgn * th / 2)
                t.rotation_euler = (0, -math.atan(2 * mc * x / (mw * mw)), 0)
                t.data.materials.append(tm)
        bpy.ops.mesh.primitive_cube_add(size=1)                         # gum strip behind the upper teeth
        t = bpy.context.active_object
        for c in t.users_collection: c.objects.unlink(t)
        sc.collection.objects.link(t); t.scale = (mw * 1.9, 0.02, mo * 0.4); t.location = (0, 0.06, my + mo * 0.45)
        t.data.materials.append(gm)
    # camera + light
    cam = bpy.data.cameras.new("FaceCam"); cam.type = "ORTHO"; cam.ortho_scale = 2.0
    co = _link(sc, bpy.data.objects.new("FaceCam", cam)); co.location = (0, -5, 0); co.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = co
    li = bpy.data.lights.new("FaceKey", "AREA"); li.energy = 60; li.size = 3
    lo = _link(sc, bpy.data.objects.new("FaceKey", li)); lo.location = (0.6, -3, 2.2)
    lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(OUT, f"face_{name}_v8_raw.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    # fade the outer edge so the decal melts into the head colour
    img = bpy.data.images.load(path); px = np.array(img.pixels[:]).reshape(1024, 1024, 4)
    yy, xx = np.mgrid[0:1024, 0:1024]
    nx = (xx / 1023) * 2 - 1; ny = (yy / 1023) * 2 - 1  # Blender image rows go bottom-up
    rr = np.sqrt((nx / 0.86) ** 2 + ((ny + 0.05) / 0.95) ** 2)
    fade = np.clip((1.0 - rr) / 0.22, 0, 1); fade = fade * fade * (3 - 2 * fade)
    px[..., 3] *= fade
    img.pixels[:] = px.ravel(); final = os.path.join(OUT, f"face_{name}_v8.png")
    img.filepath_raw = final; img.file_format = "PNG"; img.save(); bpy.data.images.remove(img)
    return final
