"""在内存副本上按组件合并，直接导出原生 PBR 贴图和装配点。"""

import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "models/giant/enviliv-unicorn"
OUT = MODEL / "display/v1"
CONFIG = json.loads((MODEL / "model.json").read_text())
source = MODEL / CONFIG["source"]
assert Path(bpy.data.filepath).resolve() == source
scene = bpy.context.scene
bike = bpy.data.collections["LIV ENVILIV • UNICORN"]
mounts = bpy.data.collections["Mounts"]
parts = {col["part_id"]: col for col in bike.children}
assert set(parts) == {p["id"] for p in CONFIG["components"]}
BAKE_UV = "Artwork"
SOURCE_HASH = hashlib.sha256(source.read_bytes()).hexdigest()
OUT.mkdir(parents=True, exist_ok=True)


def select(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


# 合并前固化源场景的倒角与加权法线。
depsgraph = bpy.context.evaluated_depsgraph_get()
evaluated_meshes = {
    obj: bpy.data.meshes.new_from_object(
        obj.evaluated_get(depsgraph), depsgraph=depsgraph, preserve_all_data_layers=True
    )
    for obj in bike.all_objects
    if obj.modifiers
}
for obj, mesh in evaluated_meshes.items():
    obj.modifiers.clear()
    obj.data = mesh

# 每个安装组使用一个带原装配原点的网格节点，合并批次而保留材质与三角面。
root = bpy.data.objects.new("Liv EnviLiv • 独角兽", None)
bike.objects.link(root)
root["vehicle_id"] = CONFIG["id"]
root["source_revision"] = CONFIG["revision"]
root["revision"] = "1.0-display"
root["paint_id"] = CONFIG["defaultPaint"]
root["origin"] = "rear axle"
mount_root = bpy.data.objects.new("Mounts", None)
bike.objects.link(mount_root)
mount_root.parent = root
mount_positions = {obj.name: obj.location.copy() for obj in mounts.objects}
mounts.hide_viewport = False
bpy.context.view_layer.update()
for mount in mounts.objects:
    mount.hide_set(False)
    mount.parent = mount_root
    mount["mount"] = mount.name

for part_id, collection in parts.items():
    objs = list(collection.objects)
    source_count = len(objs)
    for item in objs:
        layers = item.data.uv_layers
        for key in list(layers.keys()):
            if key != BAKE_UV:
                layers.remove(layers[key])
    select(objs)
    if source_count > 1:
        bpy.ops.object.join()
    obj = bpy.context.object
    if BAKE_UV in obj.data.uv_layers:
        uv = obj.data.uv_layers[BAKE_UV]
        obj.data.uv_layers.active = uv
        uv.active_render = True
        if any(len(face.vertices) > 4 for face in obj.data.polygons):
            modifier = obj.modifiers.new("Triangulate", "TRIANGULATE")
            modifier.keep_custom_normals = True
            bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.name = part_id
    obj.data.name = part_id
    obj["part_id"] = part_id
    obj["mount"] = collection["mount"]
    obj["source_object_count"] = source_count
    scene.cursor.location = mount_positions[obj["mount"]]
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.parent = root

# Blender Z-up 到 glTF Y-up，令前轮方向变为 glTF +Z。
root.matrix_world = Matrix.Rotation(-math.pi / 2, 4, "Z")
bpy.context.view_layer.update()
select([root, mount_root, *mounts.objects, *(c.objects[0] for c in parts.values())])
result = bpy.ops.export_scene.gltf(
    filepath=str(OUT / "EnviLiv-Unicorn.glb"),
    export_format="GLB",
    use_selection=True,
    export_extras=True,
    export_yup=True,
    export_cameras=False,
    export_lights=False,
    export_animations=False,
    export_tangents=False,
    export_image_format="AUTO",
    export_keep_originals=False,
)
assert result == {"FINISHED"}, result
(OUT / "export.json").write_text(
    json.dumps({"source_sha256": SOURCE_HASH, "blender": bpy.app.version_string}, indent=2) + "\n"
)


def compact_static_glb(path):
    """只针对本车的静态 PBR 网格，去掉合并部件时向纯色图元补齐的空 UV。"""
    import struct

    buf = path.read_bytes()
    n = struct.unpack_from("<I", buf, 12)[0]
    doc = json.loads(buf[20 : 20 + n])
    raw = memoryview(buf)[28 + n :]
    assert not any(k in doc for k in ("animations", "skins", "extensionsRequired"))
    assert len(doc["buffers"]) == 1
    prims = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    used = set()
    textures = []
    for mat in doc["materials"]:
        pbr = mat["pbrMetallicRoughness"]
        for key in ("baseColorTexture", "metallicRoughnessTexture"):
            if key in pbr:
                ref = pbr[key]
                tex = doc["textures"][ref["index"]]
                if tex not in textures:
                    textures.append(tex)
                ref["index"] = textures.index(tex)
    assert len(textures) == 2
    doc["textures"] = textures
    for p in prims:
        assert "targets" not in p
        mat = doc["materials"][p["material"]]
        if "baseColorTexture" not in mat["pbrMetallicRoughness"]:
            p["attributes"].pop("TEXCOORD_0", None)
        used.add(p["indices"])
        used.update(p["attributes"].values())
    indices = {old: new for new, old in enumerate(sorted(used))}
    doc["accessors"] = [doc["accessors"][i] for i in indices]
    for p in prims:
        p["indices"] = indices[p["indices"]]
        p["attributes"] = {key: indices[i] for key, i in p["attributes"].items()}
    binary = bytearray()
    views = []
    mapping = {}
    for item in doc["accessors"] + doc["images"]:
        old = item["bufferView"]
        if old not in mapping:
            view = doc["bufferViews"][old]
            pos = view.get("byteOffset", 0)
            view["byteOffset"] = len(binary)
            binary.extend(raw[pos : pos + view["byteLength"]])
            binary.extend(bytes(-len(binary) % 4))
            mapping[old] = len(views)
            views.append(view)
        item["bufferView"] = mapping[old]
    doc["bufferViews"] = views
    doc["buffers"][0]["byteLength"] = len(binary)
    meta = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    meta += b" " * (-len(meta) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), b"JSON")
        + meta
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )


compact_static_glb(OUT / "EnviLiv-Unicorn.glb")
