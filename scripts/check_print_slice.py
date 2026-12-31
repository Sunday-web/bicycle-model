"""用 PrusaSlicer 逐件切片并检查实际挤出路径。G-code 保存在临时目录。"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CENTER = 110
SETTINGS = [
    "--nozzle-diameter", "0.4",
    "--filament-diameter", "1.75",
    "--layer-height", "0.16",
    "--first-layer-height", "0.20",
    "--perimeters", "3",
    "--fill-density", "15%",
    "--bed-shape", "0x0,220x0,220x220,0x220",
    "--center", f"{CENTER},{CENTER}",
    "--gcode-flavor", "marlin",
    "--use-relative-e-distances",
    "--layer-gcode", "G92 E0",
    "--extrusion-width", "0.45",
    "--gcode-comments",
    "--start-gcode", "",
    "--end-gcode", "",
]
PATH_FIELDS = re.compile(r"([XYZE])([-+]?(?:\d+(?:\.\d*)?|\.\d+))")


def spoke_segment(before, after):
    p = [coord - CENTER for coord in before]
    q = [coord - CENTER for coord in after]
    if math.hypot(*p) > math.hypot(*q):
        p, q = q, p
    radius = 18
    if not math.hypot(*p) <= radius < math.hypot(*q):
        return None
    dx, dy = (b - a for a, b in zip(p, q))
    a = dx * dx + dy * dy
    b = 2 * (p[0] * dx + p[1] * dy)
    c = p[0] ** 2 + p[1] ** 2 - radius ** 2
    t = (-b + math.sqrt(b*b - 4*a*c)) / (2*a)
    angle = math.atan2(p[1] + t*dy, p[0] + t*dx)
    return round((angle - math.pi/24) / (math.tau/12)) % 12


def inspect_gcode(path, wheel):
    layer = -1
    role = ""
    roles = Counter()
    spokes = defaultdict(set)
    layers = set()
    x = y = 0.0
    with path.open(encoding="utf-8") as stream:
        for raw_line in stream:
            if raw_line.startswith(";LAYER_CHANGE"):
                layer += 1
            if raw_line.startswith(";TYPE:"):
                role = raw_line[6:].strip()
            line = raw_line.split(";", 1)[0].strip()
            if not line.startswith(("G0 ", "G1 ")):
                continue
            fields = {k: float(v) for k, v in PATH_FIELDS.findall(line)}
            next_x, next_y = fields.get("X", x), fields.get("Y", y)
            if (layer >= 0 and role and fields.get("E", 0) > 0 and (next_x, next_y) != (x, y)):
                assert all(0 <= coord <= 220 for coord in (x, y, next_x, next_y)), path
                roles[role] += 1
                if not role.startswith(("Support", "Skirt")):
                    layers.add(layer)
                    if wheel:
                        sector = spoke_segment((x, y), (next_x, next_y))
                        if sector is not None:
                            spokes[layer].add(sector)
            x, y = next_x, next_y
    assert layers and any("perimeter" in role.lower() for role in roles), (path, roles)
    result = {"model_layers_with_extrusion": len(layers), "extruding_moves_by_role": dict(roles)}
    if wheel:
        result["max_sectors_extruded_in_one_layer"] = max(map(len, spokes.values()), default=0)
        result["sectors_extruded"] = len(set().union(*spokes.values()))
        assert result["max_sectors_extruded_in_one_layer"] == 12, (path, result)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--slicer", required=True, help="PrusaSlicer CLI 路径")
    cli.add_argument("--directory", type=Path, default=ROOT / "models/giant/propel-s/print/v1")
    args = cli.parse_args()
    folder = args.directory
    mesh_report = json.loads((folder / "mesh-check.json").read_text())
    with tempfile.TemporaryDirectory(prefix="propel-s-slice-") as temp:
        temp = Path(temp)
        app = [args.slicer, "--datadir", str(temp)]
        help_result = subprocess.run([*app, "--help"], check=True, text=True, capture_output=True)
        version = next(line.strip() for line in help_result.stdout.splitlines() if "PrusaSlicer-" in line)
        report = {"slicer": version, "cli_settings": SETTINGS, "parts": {}}
        for part, mesh in mesh_report["parts"].items():
            stl = folder / "stl" / f"{part}.stl"
            gcode = temp / f"{part}.gcode"
            brim = "3" if mesh["supports"] else ("2" if part.endswith("-axle") else "0")
            options = ["--brim-width", brim]
            if mesh["supports"]:
                options += ["--support-material", "--support-material-threshold", "35",
                            "--support-material-contact-distance", "0.20"]
            result = subprocess.run([*app, *SETTINGS, *options, "--export-gcode", "--output",
                                     str(gcode), str(stl)], text=True, capture_output=True)
            if result.stdout:
                print(result.stdout.strip(), flush=True)
            if result.stderr:
                print(result.stderr.strip(), flush=True)
            result.check_returncode()
            if not gcode.is_file():
                raise RuntimeError(f"PrusaSlicer 没有为 {part} 生成 G-code")
            paths = inspect_gcode(gcode, part.endswith("-wheel"))
            report["parts"][part] = {
                "part_settings": options,
                "stl_sha256": hashlib.sha256(stl.read_bytes()).hexdigest(),
                "gcode_bytes": gcode.stat().st_size,
                **paths,
            }
            print(part, paths, flush=True)
    (folder / "slice-check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
