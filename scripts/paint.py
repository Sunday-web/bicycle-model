"""Build the factory UV assets from normalized, hand-traced paths. No source photos required."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parents[1] / "models/giant/propel-s/paint/factory"
cfg = json.loads((base / "paint.json").read_text())
tex = cfg["textures"]
marks = json.loads((base / tex["vectors"]).read_text())
atlas = Image.new("RGBA", (2048, 1024))
areas = {}


def put(k, im, x, y, w, h):
    atlas.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x, y))
    areas[k] = [x, y, w, h]


for k, x, y, w, h in [
    ("giant", 16, 16, 2016, 250),
    ("badge", 16, 300, 360, 510),
    ("105", 420, 520, 800, 195),
]:
    W, H, pos, neg = marks[k]
    im = Image.new("RGBA", (4 * W, 4 * H))
    d = ImageDraw.Draw(im)
    for polys, c in [(pos, "white"), (neg, (0, 0, 0, 0))]:
        for poly in polys:
            d.polygon([(4 * a, 4 * b) for a, b in poly], fill=c)
    put(k, im, x, y, w, h)


def font(n):
    for name in ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(name, n)
        except OSError:
            pass
    raise ValueError("Arial Black or DejaVu Sans Bold required")


im = Image.new("RGBA", (1180, 200))
d = ImageDraw.Draw(im)
for i, l in enumerate("PROPEL"):
    d.text((105 + 190 * i, 96), l, font=font(185), anchor="mm", fill="white", stroke_width=3)
im = im.transform(im.size, Image.Transform.AFFINE, (1, 0.34, -36, 0, 1, 0), Image.Resampling.BICUBIC)
put("propel", im.crop(im.getbbox()), 425, 300, 1220, 165)
im = Image.new("RGBA", (240, 300))
d = ImageDraw.Draw(im)
d.rounded_rectangle((1, 1, 238, 298), 25, outline="black", width=17)
d.text((120, 148), "S", font=font(170), anchor="mm", fill="black")
put("size", im, 1300, 540, 240, 300)
im = Image.new("RGBA", (360, 360), "white")
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 360, 103), fill="black")
d.text((180, 49), "GIANT", font=font(76), anchor="mm", fill="white")
for j, c in enumerate(["#2081bb", "#cf3032", "black", "#edc336", "#549752"]):
    d.rectangle((0, 125 + j * 25, 110, 146 + j * 25), fill=c)
d.text((238, 185), "UCI", font=font(105), fill="black", anchor="mm")
d.rectangle((5, 275, 355, 355), fill="#929292")
put("uci", im, 1610, 540, 360, 360)
im = Image.new("RGBA", (1030, 160))
d = ImageDraw.Draw(im)
try:
    thin = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 155)
except OSError:
    thin = font(136)
d.text((160, 62), "Advanced", font=thin, anchor="lm", fill="white")
for i in [0, 32, 64]:
    d.polygon([(i, 126), (i + 52, 18), (i + 74, 18), (i + 22, 126)], fill="white")
put("advanced", im.crop(im.getbbox()), 20, 870, 830, 112)
im = Image.new("RGBA", (900, 140))
ImageDraw.Draw(im).text((450, 68), "SHIMANO", font=font(137), anchor="mm", fill="white")
put("shimano", im.crop(im.getbbox()), 900, 870, 570, 102)
atlas.save(base / tex["decals"])
(base / "atlas.json").write_text(json.dumps(areas, indent=2) + "\n")
im = Image.new("L", (512, 16))
for x in range(512):
    t = x / 511
    ImageDraw.Draw(im).line((x, 0, x, 15), fill=round(255 * t * t * (3 - 2 * t)))
im.save(base / tex["mask"])
