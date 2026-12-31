"""回读展示 GLB，核对已验收场景的几何、涂装通道、坐标和部件。"""

import hashlib
import json
import math
import os
from pathlib import Path
import struct

import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/giant/propel-s"
OUT = Path(os.environ.get("PROPEL_DISPLAY_OUT", MODEL / "display/v1")).resolve()
ASSET = OUT / "Propel-S-display-v1.glb"
CONFIG = json.loads((MODEL / "model.json").read_text())
SOURCE = MODEL / CONFIG["source"]
BAKE = json.loads((OUT / "bake.json").read_text())
TOLERANCE_MM = 0.015
assert Path(bpy.data.filepath).resolve() == SOURCE
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == BAKE["source_sha256"]


def glb_data(path):
    data = path.read_bytes()
    magic, version, length, json_len, json_type = struct.unpack_from("<4sIIII", data)
    assert (magic, version, length, json_type) == (b"glTF", 2, len(data), 0x4E4F534A)
    document = json.loads(data[20:20+json_len])
    bin_len, bin_type = struct.unpack_from("<II", data, 20+json_len)
    assert bin_type == 0x004E4942 and 28 + json_len + bin_len == length
    return document, memoryview(data)[28+json_len:]


def geometry(objects, transform=None):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mins = np.full(3, np.inf)
    maxs = np.full(3, -np.inf)
    triangles = 0
    vertices = []
    for original in objects:
        obj = original.evaluated_get(depsgraph)
        mesh = obj.data
        mesh.calc_loop_triangles()
        triangles += len(mesh.loop_triangles)
        coords = np.empty(len(mesh.vertices)*3, dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        coords = coords.reshape((-1, 3))
        matrix = np.asarray(transform @ obj.matrix_world if transform is not None else obj.matrix_world)
        world = (coords @ matrix[:3, :3].T + matrix[:3, 3]) * 1000
        vertices.append(world)
        mins = np.minimum(mins, world.min(axis=0))
        maxs = np.maximum(maxs, world.max(axis=0))
    return np.stack((mins, maxs)), triangles, np.concatenate(vertices)


def max_vertex_delta(actual, wanted):
    greatest = 0
    for query, reference in ((actual, wanted), (wanted, actual)):
        tree = KDTree(len(reference))
        for index, coords in enumerate(reference.tolist()):
            tree.insert(coords, index)
        tree.balance()
        greatest = max(greatest, max(tree.find(coords)[2] for coords in query.tolist()))
    return greatest


def check_channels(document, data):
    assert len(document["meshes"]) == 10 and len(document["nodes"]) == 19
    assert not document.get("cameras") and not document.get("animations")
    assert not document.get("extensionsRequired")
    assert not document.get("extensions", {}).get("KHR_lights_punctual")
    assert all("uri" not in buffer for buffer in document["buffers"])
    materials = {m["name"]: m for m in document["materials"]}
    expected = {"color": ("pbrMetallicRoughness", "baseColorTexture"),
                "finish": ("pbrMetallicRoughness", "metallicRoughnessTexture"),
                "normal": ("normalTexture",)}
    uses = []
    for tag, bake in BAKE["materials"].items():
        mat = materials[bake["material"]]
        for channel in bake["channels"]:
            ref = mat
            for field in expected[channel]:
                ref = ref[field]
            img = document["images"][document["textures"][ref["index"]]["source"]]
            assert img["mimeType"] == "image/png" and "uri" not in img
            view = document["bufferViews"][img["bufferView"]]
            start = view.get("byteOffset", 0)
            assert data[start:start+8] == b"\x89PNG\r\n\x1a\n"
            width, height = struct.unpack_from(">II", data, start+16)
            assert [width, height] == bake["image_size"]
            uses.append({"material": tag, "channel": channel, "png_size": [width, height],
                         "image_bytes": view["byteLength"]})
    assert len(uses) == len(document["images"]) == 9
    for key in ("Frame • factory", "Fork • factory"):
        coat = materials[key]["extensions"]["KHR_materials_clearcoat"]
        assert abs(coat["clearcoatFactor"] - 0.48) < 0.0001
        assert abs(coat["clearcoatRoughnessFactor"] - 0.18) < 0.0001
    return uses


def render_views(scene, views, directory):
    scene.cycles.samples = 24
    scene.cycles.seed = 0
    scene.cycles.device = "CPU"
    if not os.environ.get("CPU"):
        try:
            preferences = bpy.context.preferences.addons["cycles"].preferences
            preferences.compute_device_type = "METAL"
            preferences.refresh_devices()
            for device in preferences.devices:
                device.use = device.type == "METAL"
            if any(device.use for device in preferences.devices):
                scene.cycles.device = "GPU"
        except (KeyError, RuntimeError, TypeError):
            pass
    directory.mkdir(exist_ok=True)
    for view in views:
        camera = bpy.data.objects[view]
        scene.camera = camera
        scene.render.resolution_x = camera["width"]
        scene.render.resolution_y = camera["height"]
        scene.render.resolution_percentage = 65
        scene.render.filepath = str(directory / (view + ".png"))
        assert bpy.ops.render.render(write_still=True) == {"FINISHED"}


def pixel_delta(reference, actual):
    images = [bpy.data.images.load(str(path)) for path in (reference, actual)]
    try:
        a, b = (read_pixels(img) for img in images)
        delta = np.abs(a[:, :3] - b[:, :3])
        violet = (a[:, 2] - a[:, 1] > 0.075) & (a[:, 0] - a[:, 1] > 0.035)
        return {"mean_rgb_8bit_delta": round(float(delta.mean())*255, 3),
                "violet_pixels": int(violet.sum()),
                "violet_mean_rgb_8bit_delta": round(float(delta[violet].mean())*255, 3) if violet.any() else None}
    finally:
        for img in images:
            bpy.data.images.remove(img)


def read_pixels(image):
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape((-1, 4))


scene = bpy.context.scene
reference = bpy.data.collections["PROPEL S • 01"]
groups = {col["part_id"]: col for col in reference.children}
source_mounts = {
    obj.name: obj.matrix_basis.copy() for obj in bpy.data.collections["Mounts"].objects
}
document, binary = glb_data(ASSET)
report = {
    "sha256": hashlib.sha256(ASSET.read_bytes()).hexdigest(),
    "source_sha256": BAKE["source_sha256"],
    "blender": bpy.app.version_string,
    "bytes": ASSET.stat().st_size,
    "blender_source_basis": {"X": "forward", "Y": "rider left", "Z": "up"},
    "gltf_basis": {"X": "rider left", "Y": "up", "Z": "forward"},
    "units": "m",
    "primitives": sum(len(m["primitives"]) for m in document["meshes"]),
    "textures": check_channels(document, binary),
    "parts": {},
}
original_bounds = {}
for key, collection in groups.items():
    original_bounds[key] = geometry(list(collection.objects))

original_objects = set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(ASSET))
imported = set(scene.objects) - original_objects
root = next(obj for obj in imported if obj.get("vehicle_id") == CONFIG["id"])
assert (root["paint_id"], root["source_revision"], root["origin"]) == ("factory", CONFIG["revision"], "rear axle")
assert root.parent is None
assert all(obj.type in {"EMPTY", "MESH"} for obj in imported)
objects = {obj["part_id"]: obj for obj in imported if obj.type == "MESH"}
assert len(objects) == 10 and len(imported) == 19 and set(objects) == set(groups)
mounts = {obj["mount"]: obj for obj in imported if obj.type == "EMPTY" and "mount" in obj}
assert set(mounts) == set(source_mounts)
mount_root = next(obj for obj in imported if obj.type == "EMPTY" and obj.parent == root)
assert all(obj.parent == mount_root for obj in mounts.values())
turn = Matrix.Rotation(math.pi / 2, 4, "Z")
bpy.context.view_layer.update()
to_gltf = Matrix.Rotation(-math.pi / 2, 4, "X")
report["mounts_gltf_mm"] = {}
for key, obj in mounts.items():
    expected = source_mounts[key]
    actual = turn @ obj.matrix_world
    assert (actual.translation - expected.translation).length*1000 < TOLERANCE_MM, key
    assert np.max(np.abs(np.asarray(actual.to_3x3()) - np.asarray(expected.to_3x3()))) < 1e-5, key
    position = to_gltf @ obj.matrix_world.translation
    report["mounts_gltf_mm"][key] = [round(float(value)*1000, 4) for value in position]
assert np.allclose(report["mounts_gltf_mm"]["mount.origin"], (0, 0, 0), atol=TOLERANCE_MM)
assert np.allclose(report["mounts_gltf_mm"]["mount.frontAxle"], (0, 0, 980), atol=TOLERANCE_MM)
assert root.matrix_world.to_3x3().determinant() > 0.9999
basis = [to_gltf.to_3x3() @ root.matrix_world.to_3x3() @ Vector(axis)
         for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
assert np.allclose(np.asarray(basis), [(0, 0, 1), (1, 0, 0), (0, 1, 0)], atol=1e-5)

for key, obj in objects.items():
    collection = groups[key]
    assert obj.parent == root and obj["mount"] == collection["mount"]
    assert obj["source_object_count"] == len(collection.objects)
    assert (obj.matrix_world.translation - mounts[obj["mount"]].matrix_world.translation).length*1000 < TOLERANCE_MM
    bounds, triangles, vertices = geometry([obj], turn)
    wanted_bounds, wanted_triangles, wanted_vertices = original_bounds[key]
    vertex_delta = max_vertex_delta(vertices, wanted_vertices)
    assert vertex_delta < TOLERANCE_MM, (key, vertex_delta)
    assert abs(bounds - wanted_bounds).max() < TOLERANCE_MM, (key, bounds, wanted_bounds)
    assert triangles == wanted_triangles, (key, triangles, wanted_triangles)
    report["parts"][key] = {"mount": obj["mount"], "source_objects": obj["source_object_count"],
                            "triangles": triangles, "bounds_source_axes_mm": bounds.round(4).tolist(),
                            "max_bounds_delta_mm": round(float(abs(bounds-wanted_bounds).max()), 6),
                            "max_vertex_delta_mm": round(vertex_delta, 6)}

model_bounds, triangles, _ = geometry(list(objects.values()), turn)
report["size_source_axes_mm"] = (model_bounds[1] - model_bounds[0]).round(4).tolist()
report["triangles"] = triangles
report["mesh_nodes"] = len(objects)
assert abs(report["size_source_axes_mm"][0] - 1660) < TOLERANCE_MM

views = [v for v in os.environ.get("PROPEL_DISPLAY_VIEWS", "").split(",") if v]
if views:
    for obj in objects.values():
        obj.hide_render = True
    render_views(scene, views, OUT / "reference-render")
    for obj in original_objects.intersection(reference.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    for obj in objects.values():
        obj.hide_render = False
    root.matrix_world = turn @ root.matrix_world
    render_views(scene, views, OUT / "preview")
    report["render_comparison"] = {
        view: pixel_delta(OUT / "reference-render" / (view + ".png"), OUT / "preview" / (view + ".png"))
        for view in views
    }
(OUT / "display-check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print("展示 GLB 回读验证通过", report["size_source_axes_mm"], report["triangles"], flush=True)
