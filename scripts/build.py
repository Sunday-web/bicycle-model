"""Procedural review model. Run from Blender in background. Coordinates in mm until mesh creation."""

import bpy, bmesh, math, json
from math import sin, cos, pi, radians, atan2, acos
from mathutils import Vector as V
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "models/giant/propel-s"
read = lambda p: json.loads(p.read_text())
model = read(BASE / "model.json")
g = model["parameters"]
paintFile = BASE / model["paints"][model["defaultPaint"]]
paint = read(paintFile)
pal = paint["colors"]
atlas = read(paintFile.parent / "atlas.json")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.length_unit = "MILLIMETERS"
bpy.context.preferences.filepaths.save_version = 0


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    return c


bike = collection("PROPEL S • 01")
groups = {x["id"]: collection("%02d %s" % (i + 1, x["id"]), bike) for i, x in enumerate(model["components"])}
studio = collection("Studio")
mounts = collection("Mounts")


def group(name):
    global active
    active = groups[name]


def obj(name, data, c=None):
    o = bpy.data.objects.new(name, data)
    (c or active).objects.link(o)
    return o


def rgb(h):
    def f(a):
        return a / 12.92 if a <= 0.04045 else ((a + 0.055) / 1.055) ** 2.4

    return tuple(f(int(h[i : i + 2], 16) / 255) for i in (1, 3, 5)) + (1,)


def mat(name, color, metal=0, rough=0.4, coat=0, grain=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = rgb(color)
    t = m.node_tree
    b = t.nodes.get("Principled BSDF")
    b.location = (400, 100)
    t.nodes.get("Material Output").location = (740, 100)
    for k, v in [
        ("Base Color", rgb(color)),
        ("Metallic", metal),
        ("Roughness", rough),
        ("Coat Weight", coat),
        ("Coat Roughness", 0.18),
    ]:
        b.inputs[k].default_value = v
    if grain:
        n = t.nodes.new("ShaderNodeTexNoise")
        n.location = (-200, -300)
        n.inputs["Scale"].default_value = grain
        n.inputs["Detail"].default_value = 2
        a = t.nodes.new("ShaderNodeBump")
        a.location = (80, -300)
        a.inputs["Strength"].default_value = 0.24
        a.inputs["Distance"].default_value = 0.00016
        t.links.new(n.outputs["Fac"], a.inputs["Height"])
        t.links.new(a.outputs[0], b.inputs["Normal"])
    return m


tire = mat("Tyre • tread", "#131417", 0, 0.61, grain=380)
rubber = mat("Rubber • hood", "#202125", 0, 0.54, grain=160)
tape = mat("Bar tape", "#25262a", 0.02, 0.53, grain=200)
satin = mat("Carbon • UD satin", "#25272c", 0.15, 0.38)
rim = mat("Rim • carbon", pal["rim"], *paint["finish"]["rim"], 0.1)
post = mat("Seatpost • satin", pal["post"], *paint["finish"]["post"])
black = mat("Hardware • black", "#111218", 0.38, 0.32)
gloss = mat("Piano black", "#17171c", 0.38, 0.23, 0.25)
steel = mat("Brushed steel", "#a6a6aa", 0.84, 0.29)
polish = mat("Polished edges", "#dbdbdf", 0.86, 0.19)
gun = mat("Gunmetal", "#3d3d43", 0.72, 0.28)
chain = mat("Chain • nickel", "#a5998b", 0.82, 0.3)
red = mat("Pedal • sleeve", "#b71418", 0.45, 0.25)
amber = mat("Pedal • end cap", "#e29719", 0.6, 0.22)


def coated(name, k):
    return mat(name, pal[k if k in pal else "violet"], *paint["finish"][k], paint["finish"]["clearcoat"])


def livery(m, fade=False, tint=None):
    t = m.node_tree
    b = t.nodes.get("Principled BSDF")
    L = t.links.new

    def node(k, x, y):
        a = t.nodes.new("ShaderNode" + k)
        a.location = (x, y)
        return a

    def tex(k, uv, y):
        v = node("UVMap", -1110, y)
        v.uv_map = uv
        a = node("TexImage", -900, y)
        a.image = bpy.data.images.load(str(paintFile.parent / paint["textures"][k]), check_existing=True)
        a.extension = "EXTEND"
        L(v.outputs[0], a.inputs[0])
        return a

    a = tex("decals", "Artwork", 500)
    mix = node("MixRGB", 130, 370)
    mix.inputs[1].default_value = m.diffuse_color
    ink = node("MixRGB", -250, 510)
    ink.blend_type = "MULTIPLY"
    ink.inputs[0].default_value = 1
    ink.inputs[2].default_value = rgb(tint or pal["ink"])
    L(a.outputs[0], ink.inputs[1])
    L(a.outputs[1], mix.inputs[0])
    L(ink.outputs[0], mix.inputs[2])
    L(mix.outputs[0], b.inputs["Base Color"])
    if fade:
        a = tex("mask", "Fade", 0)
        a.image.colorspace_settings.name = "Non-Color"
        f = node("MixRGB", -270, 140)
        f.inputs[1].default_value = rgb(pal["violet"])
        f.inputs[2].default_value = rgb(pal["silver"])
        L(a.outputs[0], f.inputs[0])
        L(f.outputs[0], mix.inputs[1])
        for i, k in enumerate(["Metallic", "Roughness"]):
            q = node("MapRange", -270, -100 - 300 * i)
            q.inputs[3].default_value = paint["finish"]["violet"][i]
            q.inputs[4].default_value = paint["finish"]["silver"][i]
            L(a.outputs[0], q.inputs[0])
            L(q.outputs[0], b.inputs[k])
    return m


frame = livery(coated("Frame • factory", "violet"), True)
fork = livery(coated("Fork • factory", "fork"))
der = livery(mat("105 • mech", "#24242a", 0.55, 0.24))
levermat = livery(mat("105 • lever", "#191a21", 0.36, 0.24))
crank = livery(mat("105 • crank", "#14151b", 0.45, 0.26), tint=pal["crankPrint"])
X = V((1, 0, 0))
Y = V((0, 1, 0))
Z = V((0, 0, 1))
O = V((0, 0, 0))
W = g["wheelbase"]
R = g["wheelRadius"]
F = X * W
B, S, H, U = [V(g[k]) for k in ["bb", "seat", "headLower", "headUpper"]]
D = (U - H).normalized()
Q = (S - B).normalized()
T = V(g["saddleTop"])
rail = T + V((26, 0, -39))
for k, pos in dict(origin=O, frontAxle=F, headLower=H, headUpper=U, seat=S, rails=rail, bb=B).items():
    a = obj("mount." + k, None, mounts)
    a.empty_display_type = "ARROWS"
    a.empty_display_size = 0.026
    a.location = pos * 0.001
    if k in ["headLower", "headUpper", "seat"]:
        a.rotation_euler = (Q if k == "seat" else D).to_track_quat("Z", "Y").to_euler()
mounts.hide_viewport = True


def mesh(n, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(n)
    me.from_pydata([V(v) * 0.001 for v in verts], [], faces)
    me.update()
    o = obj(n, me)
    me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
    return o


def rings(n, rows, m, closed=False, cap=True):
    N = len(rows[0])
    M = len(rows)
    fs = []
    for j in range(M if closed else M - 1):
        a = j * N
        b = ((j + 1) % M) * N
        fs.extend((a + i, a + (i + 1) % N, b + (i + 1) % N, b + i) for i in range(N))
    if not closed and cap:
        fs.extend([tuple(reversed(range(N))), tuple(range((M - 1) * N, M * N))])
    o = mesh(n, [v for row in rows for v in row], fs, m)
    if not closed and cap:
        for p in o.data.polygons[-2:]:
            p.use_smooth = False
    return o


def spline(rows, k):
    if k == 1:
        return rows
    f = [rows[0]] + list(rows) + [rows[-1]]

    def value(a, b, c, d, t):
        return b + 0.5 * t * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (-a + 3 * b - 3 * c + d)))

    return [
        tuple(value(*v, i / k) for v in zip(*f[j : j + 4])) for j in range(len(rows) - 1) for i in range(k)
    ] + [rows[-1]]


def power(v, e):
    return math.copysign(abs(v) ** e, v)


def tube(n, rows, m, guide=Y, k=4, N=24, e=1):
    # Each station has XYZ plus two radii. The guide points along the second radius.
    r = spline(rows, k)
    p = [V(a[:3]) for a in r]
    out = []
    for i, a in enumerate(r):
        t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        v = guide.cross(t).normalized()
        u = t.cross(v)
        out.append(
            [
                p[i] + v * (a[3] * power(cos(j * 2 * pi / N), e)) + u * (a[4] * power(sin(j * 2 * pi / N), e))
                for j in range(N)
            ]
        )
    return rings(n, out, m)


def rod(n, a, b, r, m, N=16, r2=None):
    v = (V(b) - V(a)).normalized()
    return tube(n, [(*a, r, r), (*b, r2 or r, r2 or r)], m, Y if abs(v.y) < 0.9 else Z, 1, N)


def wire(n, points, r, m, k=5, N=10, guide=Y):
    return tube(n, [(*p, r, r) for p in points], m, guide, k, N)


def axle(n, p, w, r, m, N=40, axis=Y):
    return rod(n, V(p) - axis * w / 2, V(p) + axis * w / 2, r, m, N)


def bevel(o, w, steps=3):
    q = o.modifiers.new("Edge radius", "BEVEL")
    q.width = w * 0.001
    q.segments = steps
    o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def block(n, p, d, m, w=1, angle=0):
    r = [
        V((i * d[0] / 2, j * d[1] / 2, k * d[2] / 2))
        for k in [-1, 1]
        for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    o = mesh(
        n,
        r,
        [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4) for j in range(4)],
        m,
        False,
    )
    o.location = V(p) * 0.001
    o.rotation_euler.y = -radians(angle)
    if w:
        bevel(o, w)
    return o


def fuse(n, items, m, res, iterations):
    bpy.ops.object.select_all(action="DESELECT")
    for o in items:
        o.select_set(True)
    bpy.context.view_layer.objects.active = items[0]
    bpy.ops.object.join()
    o = items[0]
    o.name = n
    o.data.name = n
    o.data.remesh_voxel_size = res * 0.001
    bpy.ops.object.voxel_remesh()
    q = o.modifiers.new("Mould fillets", "SMOOTH")
    q.factor = 1.1
    q.iterations = iterations
    bpy.ops.object.modifier_apply(modifier=q.name)
    q = o.modifiers.new("Surface", "DECIMATE")
    q.ratio = 0.42
    bpy.ops.object.modifier_apply(modifier=q.name)
    for p in o.data.polygons:
        p.use_smooth = True
    o.select_set(False)
    return o


def trim(o, point, normal):
    """True headset parting plane. Remove protruding overhangs and close the mould."""
    b = bmesh.new()
    b.from_mesh(o.data)
    result = bmesh.ops.bisect_plane(
        b,
        geom=list(b.verts) + list(b.edges) + list(b.faces),
        dist=0.000001,
        plane_co=point * 0.001,
        plane_no=normal,
        clear_outer=True,
    )
    edges = [x for x in result["geom_cut"] if isinstance(x, bmesh.types.BMEdge) and x.is_boundary]
    bmesh.ops.holes_fill(b, edges=edges)
    bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    b.to_mesh(o.data)
    b.free()
    o.data.update()


def artwork(o, part):
    me = o.data
    verts = [v.co * 1000 for v in me.vertices]
    if part == "frame":
        uv = me.uv_layers.new(name="Fade")

        def mask(p):
            x, y, z = p
            if z > 320 and x > 330:
                key = "top"
                a = x
            elif (x < 265 and z < 0.46 * x - 3) or (x <= 60 and z < 45):
                key = "chain"
                a = x
            elif x < 260:
                return 1
            elif x < 372 and z > 25 and x < 410 - 0.26 * z:
                key = "seat"
                a = z
            elif x < 390 and z > 180:
                return 1
            else:
                return 0
            lo, hi = paint["masks"][key]
            f = max(0, min(1, (a - lo) / (hi - lo)))
            return f if key == "seat" else 1 - f

        vals = [(mask(p), 0.5) for p in verts]
        uv.data.foreach_set("uv", [c for l in me.loops for c in vals[l.vertex_index]])
    uv = me.uv_layers.new(name="Artwork")
    data = [0.0] * (2 * len(me.loops))
    for d in paint["decals"]:
        if d["part"] != part:
            continue
        a = radians(d["angle"])
        C = cos(a)
        s = sin(a)
        cx, cy = d["center"]
        w, h = d["size"]
        x0, y0, ww, hh = atlas[d["mark"]]
        if part == "crank":
            a += theta - radians(65)
            C = cos(a)
            s = sin(a)
            cx += B.x - 402 + 84 * (cos(theta) - cos(radians(65)))
            cy += B.z + 70 + 84 * (sin(theta) - sin(radians(65)))
        if part == "lever":
            cx += A.x - 844
            cy += A.z - 540
        if part == "fork":
            cx += W - 980

        def project(p):
            x, y, z = p
            if d["plane"] == "front":
                x = y
            if d["plane"] == "top":
                z = y
            return ((x - cx) * C + (z - cy) * s) / w, ((z - cy) * C - (x - cx) * s) / h

        ps = [project(p) for p in verts]
        for f in me.polygons:
            x, y, z = f.center * 1000
            if d["plane"] == "top" and (z < 405 or f.normal.z < 0.3):
                continue
            if d["plane"] == "front" and (x < 790 or f.normal.x < 0.25):
                continue
            if part == "fork" and f.normal.y * y < 12:
                continue
            if part == "frame" and d["mark"] == "giant" and abs(y) < 5:
                continue
            if d.get("opposite") == "innerLeft" and (y < 0 or f.normal.y > -0.35):
                continue
            if d["plane"] == "side" and y > 0 and d["opposite"] == "omit":
                continue
            u, v = project((x, y, z))
            if abs(u) > 0.5 + 3 / w or abs(v) > 0.5 + 3 / h:
                continue
            r = -1 if d.get("opposite") == "reverse" and y > 0 else 1
            for l in f.loop_indices:
                u, v = ps[me.loops[l].vertex_index]
                data[l * 2] = (x0 + (0.5 + max(-0.5 - 10 / ww, min(0.5 + 10 / ww, u * r))) * ww) / 2048
                data[l * 2 + 1] = 1 - (y0 + (0.5 - max(-0.5 - 10 / hh, min(0.5 + 10 / hh, v))) * hh) / 1024
    uv.data.foreach_set("uv", data)


# Frame, aerofoil-like sections and dropped stays
group("frame")


def st(p, a, b):
    return (*p, a, b)


def section(a, b, steps):
    return [st(a.lerp(b, t), r, w) for t, r, w in steps]


pieces = []


def mould(n, rows, e=0.8):
    pieces.append(tube(n, rows, frame, e=e))


mould("Head", section(H, U, [(0, 37, 29), (0.21, 39, 28), (0.55, 40, 25), (0.88, 35, 26), (1, 34, 26)]))
mould(
    "Top",
    section(
        S - Q * 16,
        U - D * 29,
        [(0, 16, 17), (0.07, 11.3, 14), (0.45, 10.6, 15), (0.81, 13.7, 20), (0.91, 16.4, 22), (1, 23, 25)],
    ),
)
mould(
    "Seat",
    section(
        B,
        S,
        [
            (0, 40, 34),
            (0.14, 27, 23),
            (0.28, 21.5, 16),
            (0.46, 21, 14),
            (0.70, 21.5, 14),
            (0.91, 23, 15),
            (1, 27, 16),
        ],
    ),
    0.72,
)
# Headset coordinates: u follows the parting plane, v the steering axis.
# Control both edges independently. The underside is tangent to the bearing seat.
bearing_axis = Y.cross(D).normalized()


def head_point(u, y, v):
    return H + bearing_axis * u + Y * y + D * v


def headset_section(name, stations, material, along_tube=False, exponent=0.77):
    """Loft [station, centre, half depth, half width, lateral offset] in the local headset basis."""
    rows = []
    for t, center, radius, width, offset in spline(stations, 5):
        row = []
        for i in range(48):
            a = i * 2 * pi / 48
            h = radius * power(cos(a), exponent)
            y = offset + width * power(sin(a), exponent)
            row.append(head_point(t, y, center - h) if along_tube else head_point(center + h, y, t))
        rows.append(row)
    return rings(name, rows, material)


bu, bv = (B - H).dot(bearing_axis), (B - H).dot(D)
down_stations = [
    (bu, bv, 41, 35, 0),
    (bu * 0.89, bv * 0.89 + 7, 38, 29, 0),
    (bu * 0.70, bv * 0.70 + 21, 36, 24, 0),
    (-258, -85.6, 36.3, 23, 0),
    (-198, -48, 36, 23, 0),
    (-139, -13, 36.5, 23.5, 0),
    (-88, 16.4, 36.5, 24, 0),
    (-62, 29.7, 35.7, 25, 0),
    (-48, 34.5, 35.5, 26, 0),
    (-36, 37.1, 36.6, 26.3, 0),
    (-20, 39, 37.5, 26.4, 0),
    (-3, 41, 36, 26.5, 0),
]
pieces.append(headset_section("Down", down_stations, frame, True, 0.71))
pieces.append(axle("Shell", B, 85, 32, frame))
for s in [-1, 1]:
    mould(
        "Chainstay",
        [
            (0, s * 76, 0, 13, 6),
            (45, s * 71, -6, 12.8, 7),
            (138, s * 58, -20, 14, 8),
            (270, s * 43, -43, 16, 10),
            (337, s * 29, -59, 17, 9),
            (B.x, s * 23, B.z, 28, 16),
        ],
    )
    mould(
        "Stay",
        [
            (0, s * 76, 0, 12, 6.5),
            (27, s * 73, 28, 9, 6),
            (187, s * 45, 168, 8, 5),
            (254, s * 26, 225, 8, 6),
            st(B.lerp(S, 0.703) + s * 9 * Y, 12, 8),
        ],
    )
    pieces.append(axle("Drop", Y * s * 76, 13, 14, frame))
    axle("Rear • through bolt", Y * s * 83, 6, 10, black)
    axle("Rear • hex", Y * s * 86.2, 1, 4, gun, 6)
body = fuse("Frame | Propel S", pieces, frame, 1.35, 44)
artwork(body, "frame")
group("fork")
axle("Headset | seal", H, 3, 25, black, 64, D)
# The crown tapers from the headset into both blades. Its rear edge and
# the blade edges share stations so there is no shelf behind the wheel.
crown_sections = [
    (-26, 10, 18, 10, 0),
    (-22, 9, 25, 17, 0),
    (-16, 6, 30, 23, 0),
    (-9, 3, 33.5, 26.4, 0),
    (0, 0, 36, 28.5, 0),
    (6, 0, 36, 28.5, 0),
]
pieces = [headset_section("Crown", crown_sections, fork)]
fu, fv = (F - H).dot(bearing_axis), (F - H).dot(D)
for s in [-1, 1]:
    blades = [
        (fv, fu, 19.7, 6.8, 56),
        (fv + 48, fu + 1, 20, 7, 55),
        (-260, 41, 21, 7.5, 51),
        (-180, 30, 22, 8.5, 46),
        (-100, 23, 23.3, 9.5, 40),
        (-61, 20, 24, 10, 35.5),
        (-40, 16, 26, 11, 32),
        (-26, 12, 28.8, 12.8, 28.8),
        (-15, 7.5, 30, 14.6, 22),
        (-6, 3, 31, 15.5, 15),
        (1, 0, 31, 15.5, 11),
        (7, 0, 30, 15, 9),
    ]
    pieces.append(headset_section("Blade", [(v, c, r, w, s * y) for v, c, r, w, y in blades], fork))
    pieces.append(axle("Drop", F + Y * s * 56, 14, 14, fork))
    axle("Fork • axle", F + Y * s * 63, 4, 7, black)
    axle("Fork • hex", F + Y * s * 65, 2, 4, gun, 6)
fo = fuse("Fork | composite", pieces, fork, 1.0, 25)
trim(fo, H - D * 0.60, D)
# Match the crown rim to the oval lower bearing. Blend out before the fork splits.
for vertex in fo.data.vertices:
    offset = vertex.co * 1000 - H
    depth = -offset.dot(D)
    if depth >= 31:
        continue
    y = offset.y
    factor = max(0, min(1, (31 - depth) / 30))
    weight = factor * factor * (3 - 2 * factor)
    # Preserve the straight sloping face of the crown in side view.
    vertex.co -= Y * (y * 0.001 * 0.086 * weight)
fo.data.update()
artwork(fo, "fork")


def radial(t):
    return X * cos(t) + Z * sin(t)


def lathe(n, p, profile, m, N=160):
    return rings(n, [[p + radial(j * 2 * pi / N) * r + Y * y for j in range(N)] for r, y in profile], m, True)


def hoop(n, p, r, w, h, m, N=144):
    a = min(h * 0.25, w * 0.25, 0.42)
    return lathe(
        n,
        p,
        [
            (r - h / 2, w / 2 - a),
            (r - h / 2 + a, w / 2),
            (r + h / 2 - a, w / 2),
            (r + h / 2, w / 2 - a),
            (r + h / 2, a - w / 2),
            (r + h / 2 - a, -w / 2),
            (r - h / 2 + a, -w / 2),
            (r - h / 2, a - w / 2),
        ],
        m,
        N,
    )


def link(n, a, b, r, w, m):
    v = V(b) - V(a)
    return block(
        n, (V(a) + V(b)) * 0.5, (v.length + r, w, r), m, min(r, w) * 0.34, math.degrees(atan2(v.z, v.x))
    )


for idx, p in enumerate([F, O]):
    front = idx == 0
    loc = "front" if front else "rear"
    group("wheel." + loc)
    width = 50 if front else 71
    h = g["tyreRadius"]
    rt = R - h
    rr = rt - h + 2
    ri = rr - g["rimDepth"]
    lathe(
        "Tyre | " + loc, p, [(rt + h * cos(i * pi / 18), -h * sin(i * pi / 18)) for i in range(36)], tire, 240
    )
    lathe(
        "Aero rim | " + loc,
        p,
        [
            (ri, 0),
            (ri + 0.35, 4),
            (ri + 2, 8),
            (ri + 6, 11),
            (ri + 13, 13),
            (rr - 9, 14.6),
            (rr - 2, 14.2),
            (rr, 13.3),
            (rr, 10),
            (rr - 3, 8),
            (rr - 3, -8),
            (rr, -10),
            (rr, -13.3),
            (rr - 2, -14.2),
            (rr - 9, -14.6),
            (ri + 13, -13),
            (ri + 6, -11),
            (ri + 2, -8),
            (ri + 0.35, -4),
        ],
        rim,
        240,
    )
    for s in [-1, 1]:
        hoop("Tyre | bead", p + s * Y * 10.25, rt - 9, 1, 1.1, satin, 240)
        hoop("Rim | edge", p + s * Y * 14.15, rr - 3, 1.05, 0.7, black, 240)
    axle("Hub | through", p, width * 2, 8.5, black)
    left, right = (23, -30) if front else (34, -20)
    lathe(
        "Hub | barrel",
        p,
        [
            (8, left + 4),
            (14, left + 4),
            (19, left + 2),
            (20, left),
            (19, left - 3),
            (13, left - 7),
            (11, 0),
            (12, right + 7),
            (19, right + 3),
            (20, right),
            (19, right - 3),
            (13, right - 5),
            (8, right - 5),
        ],
        gloss,
        56,
    )
    count = g["spokes"][idx]
    for i in range(count):
        t = 2 * pi * i / count + 0.04
        side = left if i % 2 else right
        a = p + Y * side + radial(t + (0.91 if i % 4 < 2 else -0.91)) * 17
        b = p + radial(t) * (ri + 1)
        rod("Spoke.%02d" % (i + 1), a, b, 1.02, black, 8)
        rod("Nipple.%02d" % (i + 1), b, b.lerp(a, 0.026), 1.72, gun, 8)
    tv = pi / 2 + (0.5 if front else -1) * 2 * pi / count + 0.04
    rod("Valve", p + radial(tv) * ri, p + radial(tv) * (ri - 32), 2.8, black)
    rod("Valve cap", p + radial(tv) * (ri - 32), p + radial(tv) * (ri - 22), 3.6, gun)
    group("brakes")
    c = p + Y * (39 if front else 58)
    rr = 80 if front else 70
    axle("Disc | spline", c - Y * 6, 18, 16, gun)
    axle("Disc | lock", c + Y * 3, 4, 13, black)
    hoop("Rotor | outer", c, rr - 2, 1.9, 4, steel)
    hoop("Rotor | track", c, rr - 13, 1.9, 3.4, steel)
    for i in range(30):
        a = i * 2 * pi / 30
        link("Rotor | bridge", c + radial(a) * (rr - 13), c + radial(a + 0.099) * (rr - 2), 3.9, 1.88, steel)
        if i % 5 == 0:
            for j in [-1, 1]:
                link(
                    "Rotor | spider",
                    c + radial(a) * 14,
                    c + radial(a + j * 0.26 + 0.17) * (rr - 13),
                    5,
                    2.15,
                    steel,
                )
            axle("Rotor | rivet", c + radial(a) * (rr - 9), 2.4, 2.8, gun, 16)
    a = radians(147 if front else 29)
    pos = c + radial(a) * (rr - 5)
    block(loc + " | caliper", pos, (37, 27, 56), black, 10, math.degrees(a))
    block(loc + " | cover", pos + Y * 14, (24, 6, 41), satin, 2, math.degrees(a))
    for i in [-1, 1]:
        point = pos + radial(a + pi / 2) * i * 17
        axle("Brake | bolt", point + Y * 17, 3, 4, gun, 12)
        mount = p + V((-23, 52, 73) if front else (79, 66, -12))
        link("Brake | adapter", point + Y * 9, mount + Y * (pos.y + 9 - mount.y), 10, 12, black)
group("seatpost")
tube("Seat | collar", [st(S - Q * 3, 26, 16), st(S + Q * 2, 26, 16), st(S + Q * 4, 21, 14)], black, e=0.75)
tube(
    "Post | aero",
    [
        st(S - Q * 7, 18, 12),
        st(S + Q * 70, 18, 11),
        st(S + Q * 124, 18, 11),
        st(rail - X * 4 - Z * 11, 24, 15),
        st(rail, 27, 18),
    ],
    post,
    e=0.75,
)
group("saddle")
axle("Saddle | pivot", rail - Z * 3, 42, 9, gun)
block("Rail clamp", rail, (44, 44, 14), black, 5)
for s in [-1, 1]:
    axle("Saddle | bolt", rail + Y * 22 * s, 4, 5, steel, 6)
    wire(
        "Saddle | rail",
        [
            T + V((x, y * s, z))
            for x, y, z in [
                (-108, 48, -13),
                (-86, 42, -24),
                (-45, 24, -39),
                (9, 21, -40),
                (68, 21, -37),
                (103, 13, -19),
            ]
        ],
        3.7,
        black,
    )


def pad(s, base):
    rows = []
    for x, inner, outer, z, h in spline(
        [
            (-127, 22, 36, 2, 3),
            (-118, 15, 56, 1, 8),
            (-91, 8, 71, -2, 11),
            (-55, 9, 72, -6, 13),
            (-18, 15, 62, -8, 13),
            (16, 15, 43, -8, 12),
            (73, 10, 25, -7, 10),
            (99, 1, 22, -6, 9),
            (122, -0.8, 19, -7, 9),
            (130, -0.5, 12, -10, 6),
            (133, 1, 6, -11, 2),
        ],
        4,
    ):
        row = []
        for j in range(28):
            a = j * 2 * pi / 28
            v = power(cos(a), 0.73)
            y = s * ((outer + inner) / 2 + v * (outer - inner) / 2)
            dz = z + 0.94 * h * power(sin(a), 0.81) - v * v * 3
            if base:
                dz = z - h - 1 + 3 * sin(a) - 2 * v * v
            row.append(T + V((x, y, dz)))
        rows.append(row[::s])
    rings("Saddle | " + ("shell" if base else "pad"), rows, black if base else rubber)


for s in [-1, 1]:
    pad(s, True)
    pad(s, False)
for x, w, z in [(-98, 64, -17), (102, 35, -19)]:
    block("Saddle | bridge", T + V((x, 0, z)), (24, w, 8), satin, 3)
group("cockpit")
for j in range(6):
    v = U + D * (5 + j * 9)
    tube(
        "Headset | spacer",
        [st(v + D * a, 31 + b, 24 + b) for a, b in [(-4.7, -0.7), (-4, 0), (4, 0), (4.7, -0.7)]],
        satin,
        e=0.83,
    )
M = U + D * 72
A = M + X * g["stemLength"] + Z * 5
axle("Stem | cap", M + D * 18, 4, 20, black, 48, D)
axle("Stem | bolt", M + D * 20, 3, 5, gun, 6, D)
for z in [-7, 7]:
    axle("Stem | pinch", M - X * 21 + Z * z - Y * 16, 8, 4, gun, 16)
parts = [
    tube("Neck", [st(M + D * i, 32, 23) for i in [-18, 18]], satin, e=0.75),
    tube("Stem", section(M, A, [(0, 18, 22), (0.55, 14, 19), (1, 11, 29)]), satin, e=0.68),
]
bar = g["barWidth"] / 2
parts.append(
    tube(
        "Wing",
        [
            st(A + V((dx, u * bar, dz)), a, b)
            for u, dx, dz, a, b in [
                (-0.93, 9, -2, 17, 13),
                (-0.66, 0, 0, 21, 10),
                (-0.23, 0, 1, 25, 10),
                (0, 0, 0, 30, 11),
                (0.23, 0, 1, 25, 10),
                (0.66, 0, 0, 21, 10),
                (0.93, 9, -2, 17, 13),
            ]
        ],
        satin,
        Z,
        e=0.75,
    )
)
fuse("Integrated | wing stem", parts, satin, 1.15, 19)
for s in [-1, 1]:

    def grip(x, y, z):
        return A + V((x, s * (bar + y), z))

    def hand(n, rows, m, e=0.85, guide=Y):
        return tube(n, [st(grip(x, y, z), a, b) for x, y, z, a, b in rows], m, guide, e=e)

    hand(
        "Bar | tops",
        [
            (-1, -64, 0, 21, 11),
            (2, -37, 0, 20, 12),
            (12, -18, -1, 18, 14),
            (34, -11, -3, 16, 15),
            (59, -10, -4, 15, 15),
        ],
        tape,
        0.92,
        Z,
    )
    path = [
        (46, -10, -5),
        (68, -9, -17),
        (77, -6, -40),
        (72, -3, -69),
        (51, 0, -94),
        (14, 1, -114),
        (-29, 2, -122),
        (-83, 3, -122),
    ]
    curve = [grip(*v) for v in spline(path, 7)]
    tube("Drop | wrapped", [st(p, 15.3, 15.3) for p in curve], tape, k=1)
    spiral = []
    a = 0
    for i, p in enumerate(curve[:-1]):
        d = curve[i + 1] - p
        axis = Y.cross(d).normalized()
        for j in range(9):
            spiral.append(p + d * (j / 9) + 15.26 * (axis * cos(a) + Y * sin(a)))
            a += d.length * 2 * pi / 14 / 9
    wire("Drop | tape seam", spiral, 0.42, black, k=1, N=6, guide=Z)
    rod("Bar | plug", curve[-1], curve[-1] - 4 * X, 15.7, black, 32)
    hand(
        "Shifter | hood",
        [
            (50, -10, -4, 16, 15),
            (76, -11, -8, 22, 18),
            (101, -13, -4, 20, 16),
            (123, -16, 6, 21, 16),
            (138, -21, 24, 22, 17),
            (147, -23, 36, 17, 15),
            (151, -23, 42, 10, 11),
            (153, -23, 45, 5, 6),
            (154, -23, 46, 1, 2),
        ],
        rubber,
        0.79,
    )
    hand(
        "Shifter | body",
        [(106, -13, -10, 10, 13), (133, -18, -2, 18, 15), (150, -22, 13, 16, 16), (158, -23, 24, 12, 14)],
        black,
    )
    lever = hand(
        "Lever | brake",
        [
            (144, -18, 4, 11, 10),
            (150, -17, -14, 8, 9),
            (141, -15, -44, 7, 8),
            (135, -11, -75, 7, 8),
            (137, -7, -103, 6, 7),
            (142, -5, -110, 4, 6),
        ],
        levermat,
        0.68,
    )
    artwork(lever, "lever")
    hand(
        "Lever | shift",
        [(138, -17, -28, 5, 4), (126, -16, -49, 6, 7), (121, -14, -63, 8, 8), (129, -10, -85, 4, 6)],
        black,
    )
    axle("Lever pivot", grip(138, -18, 0), 34, 3.3, steel, 20)
p = A + V((112, 0, -12))
block("Computer | bracket", A + V((64, 0, -14)), (110, 22, 7), satin, 3)
axle("Computer | mount", p, 10, 23, black, 48, Z)
axle("Computer | insert", p + Z * 5, 2, 18, gun, 48, Z)
for s in [-1, 1]:
    block("Computer | lock", p + V((0, 14 * s, 7)), (17, 5, 3), black, 1)
axle("Computer | hinge", p - 20 * Z, 19, 9, black, 24)
rod("Computer | arm", p, p - Z * 20, 7, black)
group("drive")


def cog(n, p, teeth, w, m, inner):
    r = teeth * 12.7 / (2 * pi)
    rows = []
    for rad, depth in [
        (inner, w / 2),
        (r - 4, w / 2),
        (r, w * 0.28),
        (r, -w * 0.28),
        (r - 4, -w / 2),
        (inner, -w / 2),
    ]:
        row = []
        for i in range(teeth * 6):
            dr = [-2.6, -2.6, 1.9, 1.9, -2.6, -2.6][i % 6] if rad == r else 0
            row.append(p + radial(i * pi / 3 / teeth) * (rad + dr) + Y * depth)
        rows.append(row)
    rings(n, rows, m, True)
    return r


def spider(n, p, r1, r2, num, w, h, m, offset=0):
    for i in range(num):
        a = 2 * pi * i / num + offset
        link(n, p + radial(a) * r1, p + radial(a + 0.21) * r2, w, h, m)


axle("BB | spindle", B, 138, 13, gun)
for s in [-1, 1]:
    axle("BB | bearing", B + Y * s * 44, 5, 25, black)
    axle("BB | seal", B + Y * s * 47, 2, 19, gun)
outer, inner = g["rings"]
chainline = -52
bc = B + chainline * Y
rf = cog("Ring | outer", bc, outer, 3.4, black, 79)
cog("Ring | inner", bc + Y * 7, inner, 2.3, gun, 55)
hoop("Ring | lip", bc - Y * 1.9, 87, 4, 12, gloss)
spider("Spider", bc, 8, 85, 4, 24, 10, gloss, 0.24)
axle("Spider | center", bc, 16, 24, gloss)
for i in range(4):
    axle("Ring | bolt", bc + radial(i * pi / 2 + 0.45) * 60 + Y * 5, 9, 5, gun, 16)
theta = radians(g["crankAngle"])
for s in [-1, 1]:
    a = radial(theta) * (-s)
    loc = lambda d, off: B + a * d + Y * s * off
    arm = tube(
        "Crank | " + ("R" if s < 0 else "L"),
        [
            st(loc(d, off), r, h)
            for d, off, r, h in [
                (-16, 61, 8, 6),
                (-9, 61, 17, 8),
                (12, 62, 21, 9),
                (68, 65, 15, 9),
                (137, 71, 12.5, 8),
                (g["crankLength"], 72, 14, 7),
                (g["crankLength"] + 13, 72, 4, 5),
            ]
        ],
        crank if s < 0 else gloss,
        e=0.6,
    )
    if s < 0:
        artwork(arm, "crank")
    axle("Crank | bolt", loc(0, 71), 4, 11, black)
    axle("Crank | cap", loc(0, 73), 2, 6, gun, 8)
    p = loc(g["crankLength"], 72)

    def ped(x, y, z=0):
        return p + V((x, y * s, z))

    axle("Pedal | spindle", ped(0, 57), 118, 6, steel)
    axle("Pedal | barrel", ped(0, 68), 90, 8, black)
    axle("Pedal | sleeve", ped(0, 67), 18, 8.6, red)
    axle("Pedal | cap", ped(0, 117), 4, 6, amber)
    for j in [-1, 1]:
        block("Pedal | rail", ped(j * 39, 68), (10, 91, 13), black, 3)
        for y in [29, 53, 85, 107]:
            axle("Pedal | pin", ped(j * 39, y), 19, 2.5, steel, 8, Z)
        for y in [42, 92]:
            rod("Pedal | brace", ped(j * 38, y), ped(0, 68 + (y - 68) * 0.47), 4.6, gun, 8)
    for y in [25, 111]:
        block("Pedal | end", ped(0, y), (81, 8, 14), black, 3)
# Variable-width sprockets and jockey cage
axle("Freehub", -Y * 45, 45, 16, gun)
for i, teeth in enumerate(g["cassette"]):
    c = -Y * (25 + 3.55 * i)
    r = cog("Cassette | %02d" % i, c, teeth, 1.65, chain, max(13, teeth * 2.02 - 9))
    if r > 22:
        spider("Cassette | web", c, 13, r - 7, 6, 6, 1.6, steel, i * 0.06)
    if i == 6:
        target = c
        rt = r
axle("Freehub | lock", -Y * 67, 4, 17, gun)
low = target + V((77, 0, -155))
high = target + V((58, 0, -63))
for p in [low, high]:
    cog("Pulley", p, 11, 3, black, 11)
    axle("Pulley | bearing", p, 14, 11, gun)
    axle("Pulley | cap", p - 8 * Y, 3, 5, steel, 8)
for s in [-1, 1]:
    wire(
        "Cage | long",
        [high + s * 7 * Y, high + V((10, s * 7, -24)), low + V((-11, s * 7, 17)), low + Y * s * 7],
        5,
        black,
    )
    link("Cage | rib", high + s * 7 * Y, low + s * 7 * Y, 6, 3, gloss)
link("Rear | hanger", V((0, -78, 0)), V((-25, -78, -32)), 17, 10, gun)
link("Rear | bracket", V((-25, -82, -32)), V((5, -82, -49)), 23, 14, black)
rod("Rear | pivot", (41, -82, -49), high, 13, gloss)
for x, z in [(-25, -32), (0, -24), (40, -52)]:
    axle("Rear | joint", (x, -80, z), 22, 10, black)
    axle("Rear | joint bolt", (x, -92, z), 3, 5, steel, 12)
    axle("Rear | socket", (x, -94, z), 2, 3, black, 6)
o = tube(
    "Derailleur | 105",
    [
        (-15, -85, -46, 7, 7),
        (-5, -85, -50, 12, 9),
        (24, -85, -49, 13, 10),
        (45, -83, -51, 16, 12),
        (58, -77, -56, 10, 7),
    ],
    der,
    e=0.62,
)
artwork(o, "drive")
wire(
    "Rear | cable",
    [(75, -62, -10), (0, -70, 13), (-46, -78, 11), (-62, -79, -4), (-57, -81, -25), (-31, -81, -40)],
    2.6,
    black,
)
block("Front | support", (369, -23, 35), (24, 31, 36), black, 6, 16)
block("Front | mech", (366, -41, 56), (32, 24, 30), gloss, 6, 12)
axle("Front | lock", (366, -55, 58), 5, 5, steel)
for y in [-59, -40]:
    tube(
        "Front | guide",
        [(304, y, -8, 3, 1), (337, y, 22, 6, 1.4), (374, y, 36, 8, 1.5), (411, y, 38, 4, 1.5)],
        steel,
        e=0.5,
    )
# Construct one continuous chain on common tangents, including reverse bend at upper jockey.
centers = [bc, low, high, target]
radii = [rf, 22, -22, rt]


def tangent(i):
    v = centers[(i + 1) % 4] - centers[i]
    v.y = 0
    return atan2(v.z, v.x) + acos((radii[i] - radii[(i + 1) % 4]) / v.length)


path = []
for i, (p, r) in enumerate(zip(centers, radii)):
    a, b = tangent(i - 1), tangent(i)
    delta = -((a - b) % (2 * pi)) if r > 0 else (b - a) % (2 * pi)
    path.extend(p + radial(a + delta * t / 80) * r for t in range(81))
path.append(path[0])
dist = [0]
for a, b in zip(path, path[1:]):
    dist.append(dist[-1] + (b - a).length)
n = round(dist[-1] / 25.4) * 2
pts = []
j = 0
for i in range(n):
    d = dist[-1] * i / n
    while d > dist[j + 1]:
        j += 1
    pts.append(path[j].lerp(path[j + 1], (d - dist[j]) / (dist[j + 1] - dist[j])))
for i, b in enumerate(pts):
    a = pts[i - 1]
    axle("Chain | roller", b, 5.4, 3.65, gun, 12)
    axle("Chain | pin", b, 8, 2.1, polish, 10)
    for s in [-1, 1]:
        q = Y * s * (2.35 + 0.95 * (i % 2))
        tube(
            "Chain | plate",
            [
                st(a.lerp(b, t) + q, r, 0.48)
                for t, r in [
                    (-0.28, 1.2),
                    (-0.19, 3.25),
                    (0, 4.1),
                    (0.5, 2.6),
                    (1, 4.1),
                    (1.19, 3.25),
                    (1.28, 1.2),
                ]
            ],
            chain,
            k=1,
            N=8,
            e=0.52,
        )
group("accessories")
for seat in [True, False]:
    axis = Q if seat else (head_point(-258, 0, -85) - B).normalized()
    normal = Y.cross(axis) * (1 if seat else -1)
    foot = B + axis * (112 if seat else 164) + normal * (23 if seat else 31)

    def cage(u, v, y=0):
        return foot + axis * u + normal * v + Y * y

    tube(
        "Cage | spine",
        [
            st(cage(u, v), h, w)
            for u, v, h, w in [(-6, 12, 3, 9), (2, 5, 3, 12), (54, 4, 3, 11), (117, 4, 3, 12), (134, 8, 3, 9)]
        ],
        satin,
        e=0.58,
    )
    for u in [28, 92]:
        rod("Cage | screw", cage(u, -5), cage(u, 9), 4, gun, 12)
    for s in [-1, 1]:
        tube(
            "Cage | wing",
            [
                st(cage(u, v, y * s), 2.8, h)
                for u, v, y, h in [
                    (66, 5, 5, 17),
                    (88, 10, 24, 20),
                    (106, 29, 37, 10),
                    (105, 57, 32, 6),
                    (96, 75, 14, 4),
                    (92, 80, 6, 2.4),
                ]
            ],
            satin,
            axis,
            e=0.72,
        )
    wire("Cage | stop", [cage(3, 7), cage(0, 16), cage(0, 33), cage(6, 39)], 3.3, satin)
# Centre mesh pivots while retaining the world-space mount empties for future exports.
bpy.context.view_layer.update()
for c in bike.children:
    spec = next(m for m in model["components"] if m["id"] == c.name[3:])
    c["part_id"] = spec["id"]
    c["mount"] = "mount." + spec["mount"]
    for o in c.objects:
        o["part_id"] = spec["id"]
        if o.location.length < 1e-8:
            center = sum((V(p) for p in o.bound_box), V((0, 0, 0))) / 8
            if center.length > 1e-6:
                from mathutils import Matrix

                o.data.transform(Matrix.Translation(-center))
                o.location = center
sc["vehicle"] = model["id"]
sc["revision"] = model["revision"]
sc["paint"] = paint["id"]
exec((ROOT / "scripts/studio.py").read_text())
