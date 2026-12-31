"""重新打开打印 BLEND，回读 GLB，与毫米制 STL 和网格报告互查。"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

import bpy
from mathutils import Vector

FOLDER = Path(bpy.data.filepath).parent
REPORT = json.loads((FOLDER / "mesh-check.json").read_text())
KEYS = set(REPORT["parts"])
TOLERANCE = 0.003  # mm


def measure(objects):
    bpy.context.view_layer.update()
    measurements = {}
    for obj in objects:
        if obj.type != "MESH":
            continue
        points = [1000 * (obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]
        span = [f(p[i] for p in points) for f in (min, max) for i in range(3)]
        assert all(len(face.vertices) == 3 for face in obj.data.polygons), obj.name
        measurements[obj.name] = (span, len(obj.data.polygons))
    return measurements


def validate_stl(path, expected):
    data = path.read_bytes()
    count, = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + count * 50 and count == expected["triangles"], path
    edges = Counter()
    lows = [float("inf")] * 3
    highs = [-float("inf")] * 3
    volume = 0
    for nx, ny, nz, ax, ay, az, bx, by, bz, cx, cy, cz, _ in struct.iter_unpack("<12fH", data[84:]):
        a, b, c = (ax, ay, az), (bx, by, bz), (cx, cy, cz)
        cross = (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a))
        assert cross.dot(Vector((nx, ny, nz))) > 0, path
        volume += Vector(a).dot(Vector(b).cross(Vector(c))) / 6
        for start, end in ((a, b), (b, c), (c, a)):
            edges[start, end] += 1
            for i in range(3):
                lows[i] = min(lows[i], start[i])
                highs[i] = max(highs[i], start[i])
    assert all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items()), path
    assert abs(lows[2]) < TOLERANCE and volume > 0, path
    assert abs(volume - expected["solid_volume_mm3"]) < max(0.005, volume * 0.0001), path
    actual = [high - low for low, high in zip(lows, highs)]
    assert all(abs(a-b) < TOLERANCE for a, b in zip(actual, expected["print_xyz_mm"])), path
    return {"triangles": count, "xyz_mm": [round(v, 4) for v in actual],
            "volume_mm3": round(volume, 3), "sha256": hashlib.sha256(data).hexdigest()}


blend_objects = list(bpy.context.scene.objects)
blend = measure(blend_objects)
assert set(blend) == KEYS
assert len([o for o in blend_objects if o.type == "EMPTY" and o.name.startswith("mount.")]) == 7
assert set(o.type for o in blend_objects) == {"MESH", "EMPTY"}
assert not bpy.data.images or all(image.name == "Render Result" for image in bpy.data.images)
for obj in blend_objects:
    bpy.data.objects.remove(obj, do_unlink=True)
glb_file = FOLDER / "Propel-S-print-v1.glb"
bpy.ops.import_scene.gltf(filepath=str(glb_file))
imported_objects = list(bpy.context.scene.objects)
glb = measure(imported_objects)
assert set(glb) == KEYS
assert len([o for o in imported_objects if o.type == "EMPTY" and o.name.startswith("mount.")]) == 7
assert set(o.type for o in imported_objects) == {"MESH", "EMPTY"}
for name in KEYS:
    bounds, triangles = glb[name]
    expected_bounds, expected_triangles = blend[name]
    assert all(abs(a-b) < TOLERANCE for a, b in zip(bounds, expected_bounds)), name
    assert triangles == expected_triangles == REPORT["parts"][name]["triangles"], name
    assert bpy.data.objects[name]["part_id"] and bpy.data.objects[name]["mount"], name
bike = [bounds for name, (bounds, _) in glb.items() if name != "base"]
length = max(bounds[3] for bounds in bike) - min(bounds[0] for bounds in bike)
assert abs(length - 190) < TOLERANCE

result = {
    "blender": bpy.app.version_string,
    "glb_sha256": hashlib.sha256(glb_file.read_bytes()).hexdigest(),
    "glb_bike_length_mm": round(length, 4),
    "glb_mesh_parts": len(glb),
    "glb_mounts": 7,
    "stl": {name: validate_stl(FOLDER / "stl" / f"{name}.stl", REPORT["parts"][name])
            for name in REPORT["parts"]},
}
(FOLDER / "export-check.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print("验证通过：BLEND、GLB、8 个 STL", flush=True)
