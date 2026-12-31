"""从已验收源场景烘焙展示 GLB。在 Blender 后台运行，依赖 xatlas 0.0.11。"""

import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix
import numpy as np
import xatlas

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/giant/propel-s"
OUT = Path(os.environ.get("PROPEL_DISPLAY_OUT", MODEL / "display/v1")).resolve()
SOURCE_HASH = "8ae554d6a7e87bc2da51eb57b8ccb00a06c2da6b01556c0b5e97cc05c9013f58"
CONFIG = json.loads((MODEL / "model.json").read_text())
source = MODEL / CONFIG["source"]
assert Path(bpy.data.filepath).resolve() == source
assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_HASH
assert bpy.context.scene["paint"] == CONFIG["defaultPaint"]

BAKE_UV = "Display"
BAKE_MATERIALS = {
    "Frame • factory": ("frame", 4096, "color/finish"),
    "Fork • factory": ("fork", 2048, "color"),
    "105 • crank": ("crank", 1024, "color"),
    "105 • lever": ("levers", 1024, "color"),
    "105 • mech": ("derailleur", 1024, "color"),
    "Tyre • tread": ("tyres", 2048, "normal"),
    "Rubber • hood": ("hoods", 1024, "normal"),
    "Bar tape": ("bar-tape", 1024, "normal"),
}
scene = bpy.context.scene
bike = bpy.data.collections["PROPEL S • 01"]
mounts = bpy.data.collections["Mounts"]
parts = {col["part_id"]: col for col in bike.children}
assert set(parts) == {item["id"] for item in CONFIG["components"]}
assert all(obj.type == "MESH" for obj in bike.all_objects)
assert all(obj.parent is None for obj in (*bike.all_objects, *mounts.objects))
scene.cycles.samples = 8
scene.cycles.device = "CPU"


def select(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def read_array(collection, attr, size, dtype):
    data = np.empty(len(collection) * size, dtype=dtype)
    collection.foreach_get(attr, data)
    return data.reshape((-1, size))


def triangulate_for_bake(obj):
    # 使用原网格的实际渲染三角切分，并复制每个角的法线和输入 UV。
    original = obj.data
    original.calc_loop_triangles()
    positions = read_array(original.vertices, "co", 3, np.float32)
    triangles = read_array(original.loop_triangles, "vertices", 3, np.int32)
    loops = read_array(original.loop_triangles, "loops", 3, np.int32).ravel()
    normals = read_array(original.corner_normals, "vector", 3, np.float32)
    polygons = read_array(original.loop_triangles, "polygon_index", 1, np.int32).ravel()
    smooth = read_array(original.polygons, "use_smooth", 1, np.bool_).ravel()
    mesh = bpy.data.meshes.new(original.name + " • display")
    mesh.from_pydata(positions.tolist(), [], triangles.tolist())
    mesh.polygons.foreach_set("use_smooth", smooth[polygons])
    mesh.normals_split_custom_set(normals[loops].tolist())
    for layer in original.uv_layers:
        values = read_array(layer.uv, "vector", 2, np.float32)
        mesh.uv_layers.new(name=layer.name).uv.foreach_set("vector", values[loops].ravel())
    assert len(original.materials) == 1, obj.name
    mesh.materials.append(original.materials[0])
    mesh.update()
    obj.data = mesh
    return positions, triangles


def unwrap(objects, resolution):
    atlas = xatlas.Atlas()
    charts = []
    loop_uvs = {}
    for obj in objects:
        positions, triangles = triangulate_for_bake(obj)
        loop_uvs[obj] = np.empty((len(triangles), 3, 2), dtype=np.float32)
        if len(triangles) > 75_000:
            # 大型融合件按 160 mm 的空间区间分组，限制复杂曲面的展开计算规模。
            cells = np.floor(positions[triangles].mean(axis=1) / 0.16).astype(np.int32)
            _, cell_ids = np.unique(cells, axis=0, return_inverse=True)
            batches = [np.flatnonzero(cell_ids == cell_id) for cell_id in np.unique(cell_ids)]
        else:
            batches = [np.arange(len(triangles))]
        for batch in batches:
            vertex_ids, indices = np.unique(triangles[batch], return_inverse=True)
            indices = indices.reshape((-1, 3)).astype(np.uint32)
            atlas.add_mesh(positions[vertex_ids], indices)
            charts.append((obj, batch, indices))
    options = xatlas.PackOptions()
    options.resolution = resolution
    options.padding = 14
    options.bilinear = True
    atlas.generate(pack_options=options)
    assert atlas.atlas_count == 1, atlas.atlas_count
    for i, (obj, batch, indices) in enumerate(charts):
        vertices, faces, coords = atlas[i]
        assert np.array_equal(vertices[faces], indices), obj.name
        assert np.all(np.isfinite(coords)) and np.all((coords >= 0) & (coords <= 1))
        loop_uvs[obj][batch] = coords[faces]
    for obj, coords in loop_uvs.items():
        uv = obj.data.uv_layers.new(name=BAKE_UV)
        uv.uv.foreach_set("vector", coords.ravel())
        uv.active_render = True
        obj.data.uv_layers.active = uv
    return atlas.chart_count


def bake_image(tree, target, tag, resolution, path, color, normal=False):
    image = bpy.data.images.new(tag, resolution, resolution, alpha=False)
    image.colorspace_settings.name = "sRGB" if color else "Non-Color"
    target.image = image
    tree.nodes.active = target
    result = bpy.ops.object.bake(type="NORMAL" if normal else "EMIT", uv_layer=BAKE_UV,
                                margin=12, margin_type="EXTEND", use_clear=True)
    assert result == {"FINISHED"}, (tag, result)
    image.file_format = "PNG"
    image.filepath_raw = str(path / f"{tag}.png")
    image.save()
    image.pack()
    return image


def bake_material(material, objects, name, resolution, kind, path):
    print("烘焙", name, len(objects), resolution, flush=True)
    chart_count = unwrap(objects, resolution)
    print("UV", name, chart_count, flush=True)
    select(objects)
    tree = material.node_tree
    nodes, links = tree.nodes, tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    target = nodes.new("ShaderNodeTexImage")
    baked = {}
    if kind == "normal":
        baked["normal"] = bake_image(tree, target, name + "-normal", resolution, path, False, True)
    else:
        emission = nodes.new("ShaderNodeEmission")
        links.new(emission.outputs[0], output.inputs["Surface"])
        links.new(bsdf.inputs["Base Color"].links[0].from_socket, emission.inputs[0])
        baked["color"] = bake_image(tree, target, name + "-color", resolution, path, True)
        if kind == "color/finish":
            channels = nodes.new("ShaderNodeCombineColor")
            channels.inputs[0].default_value = 1
            for channel, socket in ((1, "Roughness"), (2, "Metallic")):
                links.new(bsdf.inputs[socket].links[0].from_socket, channels.inputs[channel])
            links.new(channels.outputs[0], emission.inputs[0])
            baked["finish"] = bake_image(tree, target, name + "-metallic-roughness", resolution, path, False)

    for node in list(nodes):
        if node not in (bsdf, output):
            nodes.remove(node)
    links.new(bsdf.outputs[0], output.inputs["Surface"])
    uv_map = nodes.new("ShaderNodeUVMap")
    uv_map.uv_map = BAKE_UV
    for channel, image in baked.items():
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        texture.extension = "EXTEND"
        links.new(uv_map.outputs[0], texture.inputs["Vector"])
        if channel == "color":
            links.new(texture.outputs["Color"], bsdf.inputs["Base Color"])
        elif channel == "finish":
            split = nodes.new("ShaderNodeSeparateColor")
            links.new(texture.outputs["Color"], split.inputs[0])
            links.new(split.outputs[1], bsdf.inputs["Roughness"])
            links.new(split.outputs[2], bsdf.inputs["Metallic"])
        else:
            normal_map = nodes.new("ShaderNodeNormalMap")
            normal_map.uv_map = BAKE_UV
            links.new(texture.outputs["Color"], normal_map.inputs["Color"])
            links.new(normal_map.outputs[0], bsdf.inputs["Normal"])
    for obj in objects:
        layers = obj.data.uv_layers
        for name in [layer.name for layer in layers if layer.name != BAKE_UV]:
            layers.remove(layers[name])
        layers.active = layers[BAKE_UV]
        layers[BAKE_UV].active_render = True
    return {"material": material.name, "source_objects": len(objects), "uv_charts": chart_count,
            "image_size": [resolution, resolution], "channels": list(baked)}


OUT.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(prefix="propel-display-textures-") as temp:
    baked_materials = {}
    for key, (tag, size, kind) in BAKE_MATERIALS.items():
        material = bpy.data.materials[key]
        objects = [o for o in bike.all_objects if material in list(o.data.materials)]
        assert objects and all(len(obj.data.materials) == 1 for obj in objects)
        baked_materials[tag] = bake_material(material, objects, tag, size, kind, Path(temp))

    # 合并前固化已验收场景的倒角与加权法线。
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated_meshes = {
        obj: bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph,
                                            preserve_all_data_layers=True)
        for obj in bike.all_objects if obj.modifiers
    }
    for obj, mesh in evaluated_meshes.items():
        obj.modifiers.clear()
        obj.data = mesh

    # 每个安装组使用一个带原装配原点的网格节点，合并批次而保留材质与三角面。
    root = bpy.data.objects.new("GIANT PROPEL S", None)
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
        select(objs)
        if source_count > 1:
            bpy.ops.object.join()
        obj = bpy.context.object
        if BAKE_UV in obj.data.uv_layers:
            uv = obj.data.uv_layers[BAKE_UV]
            obj.data.uv_layers.active = uv
            uv.active_render = True
            if any(len(face.vertices) > 4 for face in obj.data.polygons):
                modifier = obj.modifiers.new("Triangulate for tangent export", "TRIANGULATE")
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
        filepath=str(OUT / "Propel-S-display-v1.glb"), export_format="GLB",
        use_selection=True, export_extras=True, export_yup=True,
        export_cameras=False, export_lights=False, export_animations=False,
        export_tangents=True, export_image_format="AUTO", export_keep_originals=False,
    )
    assert result == {"FINISHED"}, result
(OUT / "bake.json").write_text(json.dumps({"source_sha256": SOURCE_HASH, "blender": bpy.app.version_string,
                                         "materials": baked_materials}, indent=2) + "\n")
