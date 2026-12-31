"""从已验收 BLEND 派生 190 mm 摆件。内部构造单位为 mm，发布场景使用 m。"""

import hashlib
import json
import math
import os
import struct
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/giant/propel-s"
OUT = Path(os.environ.get("PROPEL_PRINT_OUT", MODEL / "print/v1"))
SOURCE = MODEL / "source/Propel-S.blend"
SOURCE_HASH = "8ae554d6a7e87bc2da51eb57b8ccb00a06c2da6b01556c0b5e97cc05c9013f58"
assert Path(bpy.data.filepath).resolve() == SOURCE
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_HASH
CONFIG = json.loads((MODEL / "model.json").read_text())
SCALE = 190 / (CONFIG["parameters"]["wheelbase"] + 2 * CONFIG["parameters"]["wheelRadius"])
RADIUS = CONFIG["parameters"]["wheelRadius"] * SCALE
Y = Vector((0, 1, 0))
Z = Vector((0, 0, 1))
original_scene = bpy.context.scene
bpy.context.view_layer.update()
source_matrices = {obj.name: obj.matrix_world.copy() for obj in original_scene.objects}
mounts = {obj.name: obj.matrix_basis.copy() for obj in bpy.data.collections["Mounts"].objects}
rear, front, lower, upper, seat, rails, bb = (
    mounts["mount." + key].translation * (1000 * SCALE)
    for key in ("origin", "frontAxle", "headLower", "headUpper", "seat", "rails", "bb")
)
assert abs((front - rear).length - CONFIG["parameters"]["wheelbase"] * SCALE) < 0.001
head_axis = (upper - lower).normalized()
seat_axis = (seat - bb).normalized()
source_groups = {col["part_id"]: col for col in original_scene.collection.children["PROPEL S • 01"].children}

scene = bpy.data.scenes.new("Propel S · 190 mm")
bpy.context.window.scene = scene
collection = bpy.data.collections.new("Print assembly")
scene.collection.children.link(collection)
parts = {}


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def geometry(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return obj


def source_meshes(group, *prefixes, expand=0):
    items = []
    for original in source_groups[group].objects:
        if original.type != "MESH" or not original.name.startswith(prefixes):
            continue
        mesh = original.data.copy()
        mesh.transform(Matrix.Scale(1000 * SCALE, 4) @ source_matrices[original.name])
        if expand:
            offsets = [vertex.normal * expand for vertex in mesh.vertices]
            for vertex, offset in zip(mesh.vertices, offsets):
                vertex.co += offset
            mesh.update()
        obj = bpy.data.objects.new(original.name, mesh)
        collection.objects.link(obj)
        items.append(obj)
    assert items, (group, prefixes)
    return items


def shaft(a, b, radius, tip=None):
    a, b = Vector(a), Vector(b)
    vector = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=48, radius1=radius, radius2=radius if tip is None else tip,
        depth=vector.length, location=(a + b) / 2,
    )
    obj = bpy.context.object
    obj.rotation_euler = vector.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def box(center, dimensions, axis=Z):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.scale = dimensions
    obj.rotation_euler = Vector(axis).to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def boolean(obj, cutter, operation="DIFFERENCE"):
    activate(obj)
    modifier = obj.modifiers.new("Machined clearance", "BOOLEAN")
    modifier.operation = operation
    modifier.solver = "MANIFOLD"
    modifier.object = cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def solid(name, items, voxel=0.15, triangles=None):
    activate(items[0])
    for item in items:
        item.select_set(True)
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    obj.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    if triangles:
        initial = sum(len(face.vertices) - 2 for face in obj.data.polygons)
        if initial > triangles:
            modifier = obj.modifiers.new("Reduce voxel mesh", "DECIMATE")
            modifier.ratio = triangles / initial
            bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.data.materials.clear()
    return obj


def publish(key, obj, ids, mount, color, rotation=None, supports=False):
    obj.name = key
    obj.data.name = key
    group = bpy.data.collections.new(key)
    collection.children.link(group)
    group.objects.link(obj)
    for parent in list(obj.users_collection):
        if parent != group:
            parent.objects.unlink(obj)
    group["part_id"] = ids[0]
    group["mount"] = mount
    obj["part_id"] = ids[0]
    obj["source_part_ids"] = ",".join(ids)
    obj["mount"] = mount
    material = bpy.data.materials.get(color)
    if material is None:
        material = bpy.data.materials.new(color)
        srgb = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
        linear = tuple((v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in srgb)
        material.diffuse_color = (*linear, 1)
        material.roughness = 0.48
        material.use_nodes = True
        surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        surface.inputs["Base Color"].default_value = material.diffuse_color
        surface.inputs["Roughness"].default_value = material.roughness
    obj.data.materials.clear()
    obj.data.materials.append(material)
    parts[key] = (obj, rotation or Matrix.Identity(3), supports)


# 车架与前叉沿原转向轴固定合并，后下叉、前叉脚和五通保留实体。
body = source_meshes("frame", "Frame |", expand=0.22)
body += source_meshes("fork", "Fork | composite", expand=0.20)
body.append(shaft(lower - 2.4 * head_axis, lower + 2.4 * head_axis, 2.45))
for center, width in ((front, 6.4), (rear, 8.7)):
    for sign in (-1, 1):
        p = center + sign * width * Y
        body.append(shaft(p - 1.5 * Y, p + 1.5 * Y, 2.85))

# 以实体齿盘和两段链条保留侧面传动轮廓，连接到五通和后叉脚。
drive_y = -8.35
ring, cog = bb + drive_y * Y, rear + drive_y * Y
body.extend((
    shaft(bb - 10 * Y, bb + 8.8 * Y, 2.1),
    shaft(ring - 0.80 * Y, ring + 0.8 * Y, 9.9),
    shaft(cog - 0.85 * Y, cog + 0.85 * Y, 4.9),
))
cross = (ring - cog).cross(Y).normalized()
for sign in (-1, 1):
    body.append(shaft(cog + sign * 4.35 * cross, ring + sign * 9.32 * cross, 0.92))
body += source_meshes("drive", "Crank | R", "Crank | L", expand=0.24)
for name in ("Pedal | spindle", "Pedal | spindle.001"):
    original = bpy.data.objects[name]
    p = source_matrices[original.name].translation * (1000 * SCALE)
    sign = math.copysign(1, p.y)
    body.append(shaft(p - 5.8 * sign * Y, p + 4.4 * sign * Y, 1.12))
    body.append(box(p + 0.8 * sign * Y, (8.8, 8.1, 1.95)))
frame = solid("frame", body, triangles=140_000)
for center in (front, rear):
    boolean(frame, shaft(center - 15 * Y, center + 15 * Y, 1.38))

# 阶梯定位座和插销独立建模，控制 FDM 装配余量。
joint_specs = (
    ("cockpit", upper, head_axis, 1.64, 1.38, 4.2, 0.80),
    ("saddle-seatpost", seat, seat_axis, 1.38, 1.12, 3.7, 0.80),
)
for key, point, axis, hole_radius, pin_radius, depth, shoulder in joint_specs:
    boolean(frame, shaft(point - depth * axis, point + 2.5 * axis, hole_radius))
    if key == "cockpit":
        items = source_meshes(
            "cockpit", "Integrated |", "Bar | tops", "Drop | wrapped", "Shifter | hood",
            "Shifter | body", "Lever | brake", expand=0.18,
        )
        items.append(shaft(point + shoulder * axis, point + 7.5 * axis, 2.7))
    else:
        items = source_meshes("seatpost", "Post |", expand=0.19)
        boolean(items[0], box(point + (shoulder - 8) * axis, (16, 16, 16), axis))
        items += source_meshes("saddle", "Saddle | pad", "Saddle | shell", "Rail clamp", expand=0.25)
        items.append(shaft(rails - 1.6 * Z, rails + 3.5 * Z, 2.4))
        items.append(shaft(point + (shoulder - 0.02) * axis, point + 2.0 * axis, 2.0))
    items.append(shaft(point - (depth - 0.48) * axis, point + (shoulder + 1.16) * axis, pin_radius))
    accessory = solid(key, items, 0.125, triangles=64_000 if key == "cockpit" else 38_000)
    publish(key, accessory, [key] if key == "cockpit" else ["seatpost", "saddle"],
            "mount.headUpper" if key == "cockpit" else "mount.seat", "#25242C", supports=True)

sideways = Matrix.Rotation(-math.pi / 2, 3, "X")
publish("frame", frame, ["frame", "fork", "drive"], "mount.origin", "#572578", sideways, True)


def wheel(center, name, half_hub):
    # 轮辋与胎合为实心截面，外缘保留原模型缩放后的半径。
    profile = [
        (31.25, -1.15), (32.2, -1.65), (36.85, -1.65), (38.25, -1.20),
        (38.72, -0.75), (RADIUS, 0), (38.72, 0.75), (38.25, 1.20),
        (36.85, 1.65), (32.2, 1.65), (31.25, 1.15),
    ]
    count = 192
    vertices = [
        center + Vector((r * math.cos(t * math.tau / count), y, r * math.sin(t * math.tau / count)))
        for t in range(count) for r, y in profile
    ]
    n = len(profile)
    faces = [
        (t*n + i, t*n + (i+1)%n, ((t+1)%count)*n + (i+1)%n, ((t+1)%count)*n + i)
        for t in range(count) for i in range(n)
    ]
    items = [geometry(name, vertices, faces)]
    items.append(shaft(center - 1.7 * Y, center + 1.7 * Y, 4.35))
    for sign in (-1, 1):
        items.append(shaft(center + sign * 1.5 * Y, center + sign * half_hub * Y, 4.25, 2.85))
    for i in range(12):
        t = math.tau * i / 12 + math.pi / 24
        u = t + (0.42 if i % 2 else -0.42)
        p = center + Vector((3.1 * math.cos(u), 0, 3.1 * math.sin(u)))
        q = center + Vector((32.8 * math.cos(t), 0, 32.8 * math.sin(t)))
        # 扁圆截面在轮侧平放时厚约 1.9 mm，侧视宽约 2 mm。
        items.append(shaft(p, q, 1.02))
    obj = solid(name, items, 0.125, triangles=70_000)
    # 体素化后用实际外径校准，避免影响两轮轴距。
    for idx in (0, 2):
        coords = [v.co[idx] for v in obj.data.vertices]
        midpoint = (max(coords) + min(coords)) / 2
        factor = 2 * RADIUS / (max(coords) - min(coords))
        for v in obj.data.vertices:
            v.co[idx] = center[idx] + (v.co[idx] - midpoint) * factor
    boolean(obj, shaft(center - 11 * Y, center + 11 * Y, 1.38))
    position = "front" if name == "front-wheel" else "rear"
    publish(name, obj, ["wheel." + position], "mount.frontAxle" if position == "front" else "mount.origin",
            "#252732", sideways, True)


wheel(front, "front-wheel", 4.30)
wheel(rear, "rear-wheel", 6.55)


def axle_pin(name, center, outer):
    # 大端在驱动侧，外翻法兰提供止挡，另一端保留倒角。
    start = center - outer * Y
    end = center + outer * Y
    profile = [(start.y - 0.9, 2.12), (start.y, 2.12), (start.y, 1.11),
               (end.y - 0.6, 1.11), (end.y, 0.82)]
    count = 48
    vertices = [
        (center.x + r * math.cos(i * math.tau / count), y, center.z + r * math.sin(i * math.tau / count))
        for y, r in profile for i in range(count)
    ]
    faces = [tuple(reversed(range(count))), tuple(range((len(profile) - 1) * count, len(profile) * count))]
    for j in range(len(profile) - 1):
        faces.extend((j*count+i, j*count+(i+1)%count, (j+1)*count+(i+1)%count, (j+1)*count+i)
                     for i in range(count))
    publish(name, geometry(name, vertices, faces), [name],
            "mount.frontAxle" if center == front else "mount.origin",
            "#ACB0BE", Matrix.Rotation(math.pi / 2, 3, "X"))


axle_pin("front-axle", front, 8.18)
axle_pin("rear-axle", rear, 10.50)

# 底座承托两条轮胎，轮托槽上方开口，整车可以直接竖直放入。
ground = -RADIUS - 0.045
center_x = front.x / 2
corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
outline = []
for (sx, sy), quadrant in zip(corners, range(4)):
    for i in range(13):
        t = (quadrant + i / 12) * math.pi / 2
        outline.append((center_x + sx * 80 + 5 * math.cos(t), sy * 13 + 5 * math.sin(t)))
n = len(outline)
base = geometry("base",
                [(x, y, z) for z in (ground - 4.4, ground) for x, y in outline],
                [tuple(reversed(range(n))), tuple(range(n, 2*n))] +
                [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)])
stand = base
for point in (rear, front):
    boolean(stand, box((point.x, 0, ground + 1.30), (37, 11, 3.20)), "UNION")
boolean(stand, box((center_x, 0, ground + 8), (166, 4.30, 16)))
publish("base", stand, ["base"], "mount.origin", "#393A48")


def weld_and_triangulate(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0001)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bad_edges = [edge for edge in bm.edges if not edge.is_manifold or not edge.is_contiguous]
    assert not bad_edges, (obj.name, len(bad_edges), [tuple(e.verts[0].co) for e in bad_edges[:4]])
    seen = set()
    pending = [next(iter(bm.verts))]
    while pending:
        v = pending.pop()
        if v not in seen:
            seen.add(v)
            pending.extend(edge.other_vert(v) for edge in v.link_edges)
    assert len(seen) == len(bm.verts), (obj.name, "disconnected", len(seen), len(bm.verts))
    assert all(f.calc_area() > 1e-10 for f in bm.faces), (obj.name, "degenerate faces")
    volume = bm.calc_volume(signed=True)
    assert volume > 0, (obj.name, volume)
    bm.to_mesh(obj.data)
    bm.free()
    return volume


def write_stl(obj, rotation, path):
    mesh = obj.data
    coords = [rotation @ v.co for v in mesh.vertices]
    lows = [min(v[i] for v in coords) for i in range(3)]
    highs = [max(v[i] for v in coords) for i in range(3)]
    # STL 以 X/Y 中心和 Z=0 为基准，导入切片器时无需再旋转或缩放。
    shift = Vector((-(lows[0]+highs[0])/2, -(lows[1]+highs[1])/2, -lows[2]))
    coords = [v + shift for v in coords]
    with path.open("wb") as stream:
        stream.write(("GIANT PROPEL S | 190 mm | " + obj.name).encode().ljust(80, b" "))
        stream.write(struct.pack("<I", len(mesh.polygons)))
        for face in mesh.polygons:
            a, b, c = (coords[i] for i in face.vertices)
            normal = (b-a).cross(c-a).normalized()
            stream.write(struct.pack("<12fH", *normal, *a, *b, *c, 0))
    return [round(hi-lo, 4) for lo, hi in zip(lows, highs)]


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "stl").mkdir(exist_ok=True)
report = {"source_sha256": SOURCE_HASH, "scale": SCALE, "parts": {}}
trees = {}
vertices_by_part = {}
faces_by_part = {}
for name, (obj, rotation, support) in parts.items():
    volume = weld_and_triangulate(obj)
    mesh = obj.data
    report["parts"][name] = {
        "triangles": len(mesh.polygons), "solid_volume_mm3": round(volume, 3),
        "print_xyz_mm": write_stl(obj, rotation, OUT / "stl" / (name + ".stl")),
        "supports": support,
    }
    vertices_by_part[name] = [v.co.copy() for v in mesh.vertices]
    faces_by_part[name] = [p.vertices[:] for p in mesh.polygons]
    trees[name] = BVHTree.FromPolygons(vertices_by_part[name], faces_by_part[name], all_triangles=True)
    for face in mesh.polygons:
        face.use_smooth = name != "base"

report["surface_intersections"] = {}
for i, (one, first) in enumerate(trees.items()):
    for two, second in list(trees.items())[i+1:]:
        count = len(first.overlap(second))
        report["surface_intersections"][one + "/" + two] = count
        if count:
            print("ASSEMBLY INTERSECTION", one, two, count, flush=True)
def insertion_test(moving, fixed, direction, distances):
    failures = {}
    for distance in distances:
        offset = direction * distance
        tree = BVHTree.FromPolygons([vertex + offset for vertex in vertices_by_part[moving]],
                                   faces_by_part[moving], all_triangles=True)
        for key in fixed:
            count = len(tree.overlap(trees[key]))
            if count:
                failures[f"{key} at {distance} mm"] = count
    return {"distances_mm": distances, "intersections": failures}


close_steps = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75]
wheel_steps = close_steps + list(range(2, 76, 2)) + [76, 78, 80]
pin_steps = close_steps + list(range(2, 26))
report["insertion_tests"] = {
    "front-wheel from below": insertion_test("front-wheel", ["frame"], -Z, wheel_steps),
    "rear-wheel from below": insertion_test("rear-wheel", ["frame"], -Z, wheel_steps),
    "front-axle from drive side": insertion_test("front-axle", ["frame", "front-wheel"], -Y, pin_steps),
    "rear-axle from drive side": insertion_test("rear-axle", ["frame", "rear-wheel"], -Y, pin_steps),
    "cockpit along steerer": insertion_test("cockpit", ["frame"], head_axis, close_steps + list(range(2, 10))),
    "saddle along seat tube": insertion_test("saddle-seatpost", ["frame"], seat_axis, close_steps + list(range(2, 10))),
    "bike lowered into base": insertion_test("base", ["front-wheel", "rear-wheel"], -Z, close_steps + [2, 2.5, 3, 4, 5]),
}

def width_on_y(tree, point, offset):
    negative = tree.ray_cast(point - offset * Y, Y, offset)[0]
    positive = tree.ray_cast(point + offset * Y, -Y, offset)[0]
    assert negative is not None and positive is not None, tuple(point)
    return positive.y - negative.y


report["sampled_solid_lateral_thickness_mm"] = {}
for key, axle in (("front-wheel", front), ("rear-wheel", rear)):
    samples = []
    for i in range(12):
        angle = math.tau * i / 12 + math.pi / 24
        inner = angle + (0.42 if i % 2 else -0.42)
        spoke_root = Vector((3.1 * math.cos(inner), 0, 3.1 * math.sin(inner)))
        spoke_end = Vector((32.8 * math.cos(angle), 0, 32.8 * math.sin(angle)))
        samples.append(width_on_y(trees[key], axle + spoke_root.lerp(spoke_end, 0.52), 3))
    report["sampled_solid_lateral_thickness_mm"][key + " min of 12 spokes"] = round(min(samples), 3)

frame_samples = {
    "rear upper stay": Vector((187, 45, 168)) * SCALE,
    "rear lower stay": Vector((138, 58, -20)) * SCALE,
    "front fork blade": lower + (Y.cross(head_axis) * 30 + Y * 46 - head_axis * 180) * SCALE,
}
for label, point in frame_samples.items():
    # 从中线内侧和零件外侧各取一次表面，排除对侧支臂。
    outer = trees["frame"].ray_cast(point + 2.5 * Y, -Y, 2.5)[0]
    inner = trees["frame"].ray_cast(point - 2.5 * Y, Y, 2.5)[0]
    assert outer is not None and inner is not None, (label, tuple(point))
    report["sampled_solid_lateral_thickness_mm"][label] = round(outer.y - inner.y, 3)

report["nominal_assembly_dimensions_mm"] = {
    "wheelbase": round((front - rear).length, 4), "axle_holes_diameter": 2.76,
    "axle_pin_diameter": 2.22, "cockpit_socket_pin_diameters": [3.28, 2.76],
    "seatpost_socket_pin_diameters": [2.76, 2.24], "base_channel_width": 4.30,
    "tire_max_width": 3.30,
}
bike_points = [v.co for key, (obj, _, _) in parts.items() if key != "base" for v in obj.data.vertices]
report["bike_xyz_mm"] = [round(max(v[i] for v in bike_points) - min(v[i] for v in bike_points), 4)
                         for i in range(3)]
assert abs(report["bike_xyz_mm"][0] - 190) < 0.01
(OUT / "mesh-check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

assert not any(report["surface_intersections"].values()), "装配表面相交，见 mesh-check.json"
assert not any(test["intersections"] for test in report["insertion_tests"].values()), "插装路径相交，见 mesh-check.json"
assert min(report["sampled_solid_lateral_thickness_mm"].values()) >= 1.4, "抽检截面不足 1.4 mm"

for obj, _, _ in parts.values():
    obj.data.transform(Matrix.Scale(0.001, 4))
    center = sum((Vector(point) for point in obj.bound_box), Vector()) / 8
    obj.data.transform(Matrix.Translation(-center))
    obj.location = center
mount_col = bpy.data.collections.new("Mounts")
scene.collection.children.link(mount_col)
for name, matrix in mounts.items():
    mount = bpy.data.objects.new(name, None)
    mount_col.objects.link(mount)
    mount.matrix_world = matrix.copy()
    mount.location *= SCALE
    mount.empty_display_size = 0.002


scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "MILLIMETERS"
scene["vehicle"] = CONFIG["id"]
scene["source_revision"] = CONFIG["revision"]
scene["revision"] = "1.0-print"
scene["source_sha256"] = SOURCE_HASH
scene["nozzle_mm"] = 0.4
for other_scene in list(bpy.data.scenes):
    if other_scene != scene:
        bpy.data.scenes.remove(other_scene)
bpy.data.orphans_purge(do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.clip_start = 0.001
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False
            view.region_3d.view_location = (front.x * 0.0005, 0, 0.010)
            view.region_3d.view_distance = 0.25
            view.region_3d.view_rotation = Vector((0.15, -1, 0.34)).to_track_quat("Z", "Y")
            view.region_3d.view_perspective = "ORTHO"
bpy.ops.object.select_all(action="DESELECT")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Propel-S-print-v1.blend"), compress=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=str(OUT / "Propel-S-print-v1.glb"), export_format="GLB",
                          use_selection=True, export_extras=True)
