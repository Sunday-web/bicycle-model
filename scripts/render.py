"""Render cameras from the saved blend. Pass camera numbers after --."""

import bpy, sys, os
from pathlib import Path

sc = bpy.context.scene
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.refresh_devices()
    for device in p.devices:
        device.use = device.type == "METAL"
    if not os.getenv("CPU") and any(d.use for d in p.devices):
        sc.cycles.device = "GPU"
except Exception:
    pass
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
base = Path(__file__).resolve().parents[1] / "previews"
for o in sorted([a for a in sc.objects if a.type == "CAMERA"], key=lambda a: a.name):
    n = o.name
    if args and n[:2] not in args:
        continue
    sc.camera = o
    sc.render.resolution_x = o["width"]
    sc.render.resolution_y = o["height"]
    sc.render.resolution_percentage = int(os.getenv("SIZE", "100"))
    sc.cycles.samples = int(os.getenv("SAMPLES", "20"))
    sc.render.filepath = str(base / (os.getenv("PREFIX", "") + n + ".png"))
    bpy.ops.render.render(write_still=True)
