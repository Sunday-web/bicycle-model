"""Lighting and review cameras. Execute through build.py."""

active = studio
sc.render.engine = "CYCLES"
sc.cycles.samples = 20
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.adaptive_threshold = 0.035
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -1.01
world = bpy.data.worlds.new("Cool studio")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.74, 0.79, 0.93, 1)
bg.inputs[1].default_value = 0.30
floor = mat("Studio • mist", "#c6c9d0", 0, 0.72)
# A small camera-only floor lift preserves a visible outline on the dark bar and saddle.
ft = floor.node_tree
fp = ft.nodes.get("Principled BSDF")
fp.inputs["Emission Color"].default_value = (0.18, 0.205, 0.26, 1)
ft.links.new(ft.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], fp.inputs["Emission Strength"])
ground = mesh(
    "Cyclorama",
    [(-50000, -50000, -R), (50000, -50000, -R), (50000, 50000, -R), (-50000, 50000, -R)],
    [(0, 1, 2, 3)],
    floor,
)


def aim(o, p, q):
    o.location = V(p)
    o.rotation_euler = (V(q) - o.location).to_track_quat("-Z", "Y").to_euler()


def soft(n, p, w, h, power, c):
    d = bpy.data.lights.new(n, "AREA")
    d.shape = "RECTANGLE"
    d.size = w
    d.size_y = h
    d.energy = power
    d.color = c
    a = obj(n, d)
    aim(a, p, (0.49, 0, 0.1))


soft("Key", (-0.52, -1.3, 2.3), 2.1, 0.72, 138, (1, 0.955, 0.9))
soft("Rim", (1.15, 1.15, 1.72), 2.5, 0.45, 185, (0.88, 0.92, 1))
soft("Edge", (2.3, -0.65, 0.62), 0.32, 1.4, 62, (1, 1, 1))
soft("Overhead", (0.5, 0.05, 2.7), 2, 0.48, 82, (1, 1, 1))
soft("Rear", (-1.45, 0.65, 0.55), 0.4, 1.2, 58, (0.9, 0.94, 1))
views = {
    "01-drive": ((0, -1, 0.049), (0.487, 0, 0.15), 1.87, 2000, 1240),
    "02-quarter": ((1.12, -1, 0.255), (0.50, 0, 0.145), 1.59, 1800, 1320),
    "03-left": ((-0.44, 1, 0.18), (0.47, 0, 0.15), 1.84, 1800, 1200),
    "04-top": ((0, -0.30, 1), (0.486, 0, 0.04), 1.9, 1700, 880),
    "05-head": ((1, -0.57, 0.23), (0.82, 0, 0.37), 0.69, 1350, 1260),
    "06-detail": ((-0.16, -1, 0.23), (0.31, 0, 0.02), 0.98, 1500, 960),
    "07-pearl": ((0.4, -1, 0.36), (0.576, 0, 0.244), 0.85, 1500, 1180),
}
cams = {}
for n, (v, t, w, x, y) in views.items():
    d = bpy.data.cameras.new(n)
    o = obj(n, d)
    d.type = "ORTHO"
    d.ortho_scale = w * max(1, y / x)
    aim(o, V(t) + V(v).normalized() * 4, t)
    cams[n] = o
    o["width"] = x
    o["height"] = y


def select(n):
    sc.camera = cams[n]
    sc.render.resolution_x, sc.render.resolution_y = views[n][-2:]
    sc.render.resolution_percentage = 100
    sc.render.filepath = "//../display/v1/preview/" + n + ".png"


select("01-drive")
for o in studio.objects:
    o.hide_set(True)
for a in bpy.context.screen.areas:
    if a.type == "VIEW_3D":
        s = a.spaces.active
        s.overlay.show_overlays = False
        s.shading.type = "MATERIAL"
        s.region_3d.view_distance = 1.63
        s.region_3d.view_location = (0.49, 0, 0.135)
        s.region_3d.view_rotation = cams["01-drive"].rotation_euler.to_quaternion()
        s.region_3d.view_perspective = "ORTHO"
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.file.pack_all()
out = BASE / model["source"]
print(
    "OBJECTS",
    len(bike.all_objects),
    "FACES",
    sum(len(o.data.polygons) for o in bike.all_objects),
    flush=True,
)
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
