"""根据用户提供的 Liv 产品图手描标记，生成网页直接读取的基础色与金属度/粗糙度 UV 图集。"""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor
from math import sin

root = Path(__file__).resolve().parents[2]
folder = root / "models/giant/enviliv-unicorn/paint/factory"
cfg = json.loads((folder / "paint.json").read_text())
paths = json.loads((folder / cfg["textures"]["vectors"]).read_text())
cfg105 = paths["105"]
c = cfg["colors"]
layout = {}
N = 2048


def finish(k):
    m, r = cfg["finish"][k]
    return (255, round(255 * r), round(255 * m))


base = Image.new("RGB", (N, N), c["frame"])
mr = Image.new("RGB", (N, N), finish("frame"))
# 同底色图块按 mipmap 的边界对齐，远看时避免轮圈和变速器采到白漆。
for top, bottom, bg in [(1024, 1280, "105"), (1280, 1664, "rim"), (1664, 2048, "tyre")]:
    base.paste(c[bg], (0, top, N, bottom))
    mr.paste(finish(bg), (0, top, N, bottom))


def rect(k, box, bg):
    x, y, w, h = box
    layout[k] = list(box)
    for im, col in [(base, c[bg]), (mr, finish(bg))]:
        im.paste(col, (max(x - 26, 0), max(y - 26, 0), min(N, x + w + 26), min(N, y + h + 26)))


def stamp(k, box, bg, mask, color, coat=None):
    rect(k, box, bg)
    x, y, w, h = box
    a = mask.resize((w, h), Image.Resampling.LANCZOS)
    base.paste(color, (x, y, x + w, y + h), a)
    mr.paste(finish(coat or bg), (x, y, x + w, y + h), a)


def vector(polys, holes=()):
    im = Image.new("L", (3800, 1800))
    d = ImageDraw.Draw(im)
    for paths, ink in [(polys, 255), (holes, 0)]:
        for p in paths:
            d.polygon([(a * 4, b * 4) for a, b in p], fill=ink)
    return im.crop(im.getbbox())


def title(text, size=160, f="Arial Bold Italic.ttf"):
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/" + f, size)
    im = Image.new("L", (4000, 450))
    ImageDraw.Draw(im).text((32, 15), text, font=font, fill=255)
    return im.crop(im.getbbox())


for key, box in [("Liv", (45, 45, 1300, 440)), ("head", (1440, 50, 534, 540))]:
    _, _, w, h = box
    foil = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(foil)
    tint = ImageColor.getrgb(c["silver"])
    for x in range(w):
        f = x / w
        t = round(24 * sin(13 * f - 1) + 14 * sin(32 * f) + 5 * sin(1.78 * x))
        d.line((x, 0, x, h), fill=tuple(v + t for v in tint))
    stamp(key, box, "frame", vector(paths[key]), foil, "silver")
stamp("ENVILIV", (48, 555, 810, 123), "frame", title("ENVILIV", 160, "Times New Roman Bold.ttf"), "#343038")
stamp(
    "gold",
    (45, 761, 1650, 88),
    "frame",
    vector(
        [
            [
                (0, 7),
                (107, 1),
                (252, 3),
                (393, 13),
                (760, 17),
                (850, 24),
                (710, 26),
                (462, 19),
                (249, 18),
                (104, 14),
            ]
        ]
    ),
    c["gold"],
    "gold",
)
tag = Image.new("L", (240, 500), 255)
stamp("UCI", (1800, 720, 132, 264), "frame", tag, "#eef0ec")
d = ImageDraw.Draw(base)
d.rectangle((1800, 720, 1931, 772), fill="#2c3039")
for i, col in enumerate(["#2285b6", "#e6413c", "#12121a", "#ebc139", "#49a965"]):
    d.rectangle((1800, 780 + 12 * i, 1833, 790 + 12 * i), fill=col)
base.paste("#14151a", (1840, 785, 1929, 836), title("UCI").resize((89, 51)))
d.rectangle((1802, 849, 1928, 911), fill="#939598")
for key, box, bg in [
    ("white", (1090, 560, 160, 96), "frame"),
    ("dark", (1640, 1130, 100, 100), "105"),
    ("carbon", (1810, 1420, 110, 100), "rim"),
    ("rubber", (1810, 1800, 120, 100), "tyre"),
]:
    rect(key, box, bg)
stamp("105", (48, 1086, 620, 145), "105", vector(cfg105[2], cfg105[3]), "#a5a6aa", "silver")
stamp("warning", (765, 1081, 162, 114), "105", vector([[(0, 0), (90, 0), (90, 55), (0, 55)]]), "#ec7422")
d.polygon([(805, 1169), (843, 1098), (881, 1169)], fill="#191820")
# 缩短字宽给末尾银色数字让位
rect("SLR2", (45, 1347, 930, 206), "rim")
base.paste("#09090e", (56, 1351, 706, 1549), title("SLR", 166, "Arial.ttf").resize((650, 198)))
base.paste("#b0b0b4", (765, 1351, 958, 1548), title("2", 166, "Arial Bold.ttf").resize((193, 197)))
stamp("rimTag", (1055, 1317, 460, 251), "rim", vector([[(0, 0), (70, 0), (70, 40), (0, 40)]]), "#12141c")
base.paste("#a0a1a8", (1135, 1398, 1430, 1474), title("SLR 2").resize((295, 76)))
stamp("COURSE", (49, 1801, 1610, 110), "tyre", title("GIANT    COURSE  1"), "#84858b")
base.save(folder / "artwork.png", optimize=True)
mr.save(folder / "finish.png", optimize=True)
(folder / "atlas.json").write_text(json.dumps(layout, indent=2) + "\n")
