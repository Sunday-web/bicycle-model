"""Check the review scene after saving and reopening. This does not test printing."""

import bpy, bmesh, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

base = Path(__file__).resolve().parents[2]
model = json.loads((base / "models/giant/enviliv-unicorn/model.json").read_text())
bike = bpy.data.collections["LIV ENVILIV • UNICORN"]
g = model["parameters"]
wheels = g["wheelRadius"]
w = g["wheelbase"]
report = {
    "revision": model["revision"],
    "blender": bpy.app.version_string,
    "assemblies": {c.name: len(c.objects) for c in bike.children},
    "objects": len(bike.all_objects),
    "faces": sum(len(o.data.polygons) for o in bike.all_objects),
    "cameras": len([o for o in bpy.context.scene.objects if o.type == "CAMERA"]),
    "packed": [i.name for i in bpy.data.images if i.packed_file],
    "anchors_mm": {
        o.name: [round(k * 1000, 3) for k in o.location] for o in bpy.data.collections["Mounts"].objects
    },
}
assert all(report["assemblies"].values()) and len(report["packed"]) == 2
assert all("mount." + m["mount"] in report["anchors_mm"] for m in model["components"])
for o in bike.all_objects:
    assert all(math.isfinite(v) for a in o.bound_box for v in a) and len(o.data.polygons)
coords = [o.matrix_world @ Vector(p) * 1000 for o in bike.all_objects for p in o.bound_box]
report["bounds_mm"] = [list(map(lambda x: round(x, 2), map(f, zip(*coords)))) for f in (min, max)]
tree = {}


def bv(n):
    if n not in tree:
        ob = bpy.data.objects[n]
        tree[n] = BVHTree.FromPolygons(
            [ob.matrix_world @ v.co for v in ob.data.vertices], [list(f.vertices) for f in ob.data.polygons]
        )
    return tree[n]


frame = "Frame | EnviLiv"
fork = "Fork | EnviLiv"


# Catch detached fragments at the lower headset and open boundaries left by the crown cut.
def inspect_shell(name):
    b = bmesh.new()
    b.from_mesh(bpy.data.objects[name].data)
    seen = set()
    islands = 0
    for v in b.verts:
        if v.index in seen:
            continue
        islands += 1
        pending = [v]
        while pending:
            a = pending.pop()
            if a.index in seen:
                continue
            seen.add(a.index)
            pending.extend(
                edge.other_vert(a) for edge in a.link_edges if edge.other_vert(a).index not in seen
            )
    result = dict(
        islands=islands,
        non_manifold_edges=sum(not e.is_manifold for e in b.edges),
        inconsistent_winding=sum(not e.is_contiguous for e in b.edges),
    )
    b.free()
    return result


report["shells"] = {name: inspect_shell(name) for name in (frame, fork)}
for result in report["shells"].values():
    assert result == dict(islands=1, non_manifold_edges=0, inconsistent_winding=0), result

pairs = [
    (frame, "Tyre | rear"),
    (frame, "Tyre | front"),
    (fork, "Tyre | front"),
    (frame, "Aero rim | rear"),
    (fork, "Aero rim | front"),
    (frame, fork),
    (frame, "Ring | outer"),
    (frame, "Ring | inner"),
    (frame, "Crank | R"),
    (frame, "Crank | L"),
]
report["surface_crossing_pairs"] = {a + " vs " + b: len(bv(a).overlap(bv(b))) for a, b in pairs}
report["sample_gap_mm"] = {}
for part, x0 in [(frame, 0), (frame, w), (fork, w)]:

    def clearance(v):
        x, y, z = bpy.data.objects[part].matrix_world @ v.co * 1000
        return math.hypot(math.hypot(x - x0, z) - (wheels - g["tyreRadius"]), y) - g["tyreRadius"]

    report["sample_gap_mm"][part + " / tyre x=" + str(x0)] = round(
        min(map(clearance, bpy.data.objects[part].data.vertices)), 3
    )
assert bpy.data.objects[frame].dimensions.x > 0.81 and bpy.data.objects[frame].dimensions.z > 0.49
assert not any(report["surface_crossing_pairs"].values()), report["surface_crossing_pairs"]
assert min(report["sample_gap_mm"].values()) > 0
report["note"] = (
    "Photo fit only. Crossings count overlapping BVH triangle pairs in selected mesh pairs. Gap samples use the nominal torus and frame/fork vertices. No dynamic or print validation."
)
print(json.dumps(report, indent=2))
(base / "models/giant/enviliv-unicorn/display/v1/mesh-check.json").write_text(
    json.dumps(report, indent=2) + "\n"
)
