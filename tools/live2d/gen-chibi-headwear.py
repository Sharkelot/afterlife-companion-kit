#!/usr/bin/env python3
"""Recover the shark hood from the source cutout, including the front rim."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

repo, work = Path(sys.argv[1]), Path(sys.argv[2])
folder = work / "characters/tamsin-chibi/layers/full"
parts, info_path = folder / "parts", folder / "layers.json"
info = json.loads(info_path.read_text(encoding="utf-8"))
width, height = info["frame"]
source = Image.open(repo / "characters/tamsin-rook/chibi/hands-out-cutout.png").convert("RGBA")
if source.size != (832, 1248):
    raise SystemExit(f"tamsin-chibi: expected 832x1248 cutout, got {source.size}")

# These source-space regions follow the hood silhouette and its front band in the supplied art.
shell_region = Image.new("L", source.size)
ImageDraw.Draw(shell_region).polygon(
    [
        (115, 470),
        (130, 205),
        (205, 82),
        (320, 29),
        (420, 32),
        (545, 80),
        (665, 185),
        (780, 378),
        (730, 480),
        (635, 530),
        (590, 478),
        (575, 335),
        (510, 250),
        (470, 205),
        (360, 195),
        (285, 230),
        (235, 315),
        (205, 490),
    ],
    fill=255,
)
rim_region = Image.new("L", source.size)
ImageDraw.Draw(rim_region).polygon(
    [
        (210, 195),
        (265, 140),
        (340, 128),
        (430, 155),
        (520, 205),
        (565, 265),
        (535, 335),
        (450, 350),
        (355, 330),
        (275, 360),
        (205, 335),
        (170, 270),
    ],
    fill=255,
)
pink_sides = Image.new("L", source.size)
ImageDraw.Draw(pink_sides).polygon(
    [(144, 332), (251, 316), (306, 390), (321, 485), (286, 555), (184, 550), (144, 475)], fill=255
)
ImageDraw.Draw(pink_sides).polygon(
    [(515, 320), (615, 330), (655, 410), (640, 500), (585, 555), (520, 520), (500, 420)], fill=255
)
fin_region = Image.new("L", source.size)
ImageDraw.Draw(fin_region).polygon([(630, 230), (740, 275), (780, 360), (735, 430), (660, 390), (620, 325)], fill=255)
opening_region = Image.new("L", source.size)
ImageDraw.Draw(opening_region).polygon(
    [
        (165, 305),
        (245, 285),
        (320, 365),
        (370, 410),
        (450, 405),
        (520, 365),
        (585, 300),
        (645, 315),
        (650, 485),
        (595, 555),
        (525, 585),
        (445, 580),
        (345, 565),
        (260, 530),
        (195, 465),
    ],
    fill=255,
)
eyes_region = Image.new("L", source.size)
draw = ImageDraw.Draw(eyes_region)
draw.ellipse((184, 188, 239, 260), fill=255)
draw.ellipse((468, 111, 548, 207), fill=255)

rgba = np.asarray(source).copy()
rgb = rgba[..., :3].astype(np.int16)
r, g, b = rgb.transpose(2, 0, 1)
alpha = rgba[..., 3] > 32
shell = np.asarray(shell_region) > 0
rim = np.asarray(rim_region) > 0
fin = np.asarray(fin_region) > 0
opening = np.asarray(opening_region) > 0
pink_sides = np.asarray(pink_sides) > 0
xx = np.indices(alpha.shape)[1]
eyes = np.asarray(eyes_region) > 0
# Teal/cyan shell pixels retain the fin and hood silhouette; hood-eye islands are added by region.
teal = (g > r * 1.35) & (b > r * 1.45) & (g > 65) & (b > 75)
shell_mask = alpha & ((shell & teal) | eyes)
fin_mask = shell_mask & fin
shell_mask &= ~fin
# The front band is color-defined inside its source region: teeth, pink/cyan trim and dark-blue edging.
mx, mn = rgb.max(axis=2), rgb.min(axis=2)
sat = mx - mn
teeth = (mx > 170) & (sat < 90)
cyan = (g > r * 1.25) & (b > r * 1.3) & (g > 75) & (b > 85)
pink = (r > g * 1.18) & (b > g * 1.12) & (r > 80)
dark_blue = (b > r * 1.25) & (b > g * 1.05) & (b > 25) & (g < 120)
yy = np.indices(alpha.shape)[0]
tooth_holes = rim & teeth & (yy < 285)
rgba[..., 3] = np.where(tooth_holes, 255, rgba[..., 3]).astype(np.uint8)
alpha = rgba[..., 3] > 32
front_mask = alpha & rim & ((teeth & (yy < 285)) | cyan | pink | dark_blue)
underlayer_mask = alpha & (opening | pink_sides) & (r > 110) & (r > 1.4 * g) & (b > 1.1 * g)
left_pink_fill = alpha & pink_sides & (xx < 400) & (r > 80) & (r > 1.15 * g) & (b > 0.95 * g)
underlayer_mask |= left_pink_fill


def frame_layer(mask, pixels=rgba):
    layer = pixels.copy()
    layer[..., 3] = np.where(mask, pixels[..., 3], 0).astype(np.uint8)
    drawn_width = round(source.width * height / source.height)
    drawn_x = (width - drawn_width) // 2
    out = Image.new("RGBA", (width, height))
    out.alpha_composite(Image.fromarray(layer).resize((drawn_width, height), Image.Resampling.LANCZOS), (drawn_x, 0))
    return out


if int(shell_mask.sum()) < 10000 or int(front_mask.sum()) < 1000 or int(underlayer_mask.sum()) < 1000:
    raise SystemExit(
        f"tamsin-chibi: masks too small (shell={int(shell_mask.sum())}, front={int(front_mask.sum())}, "
        f"pink={int(underlayer_mask.sum())})"
    )
for name, mask in (
    ("headwear", shell_mask),
    ("hood fin", fin_mask),
    ("hair_side", underlayer_mask),
    ("headwear_front", front_mask),
):
    pixels = rgba.copy()
    if name == "hair_side":
        pixels[left_pink_fill, :3] = (220, 70, 130)
    frame_layer(mask, pixels).save(parts / f"{name}.png", optimize=True)

# The reconstructed band owns these pixels; remove duplicate fringe/face edges beneath it.
cutout = frame_layer(front_mask).getchannel("A")
cut = np.asarray(cutout)
for name in ("front hair", "face"):
    path = parts / f"{name}.png"
    if not path.exists():
        continue
    layer = np.asarray(Image.open(path).convert("RGBA")).copy()
    layer[..., 3] = np.where(cut > 0, 0, layer[..., 3]).astype(np.uint8)
    Image.fromarray(layer).save(path, optimize=True)

order = [
    name for name in info["order"] if name not in {"headwear", "headwear_front", "back hair", "hood fin", "hair_side"}
]
head_index = order.index("face")
order.insert(head_index, "headwear")
order.insert(head_index + 1, "hood fin")
hair_index = order.index("front hair") + 1
order.insert(hair_index, "hair_side")
order.insert(hair_index + 1, "headwear_front")
# The torso is under the articulated sleeves, which cover the hidden shoulder fill at rest.
order.remove("topwear")
order.insert(order.index("handwear"), "topwear")
info["order"] = order
(parts / "back hair.png").unlink(missing_ok=True)
info.setdefault("changes", []).append(
    "2026-12-31: rebuilt hood shell/fin/teeth/goggles and pink side-hair underlayer from source masks"
)
info_path.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

hand_path, top_path = parts / "handwear.png", parts / "topwear.png"
hand, top = Image.open(hand_path).convert("RGBA"), Image.open(top_path).convert("RGBA")
bounds = hand.getchannel("A").getbbox()
if bounds:
    x0, y0, x1, y1 = bounds
    root_alpha = np.zeros((hand.height, hand.width), dtype=np.uint8)
    edge = y0 + round((y1 - y0) * 0.16)
    root_alpha[y0:edge, x0:x1] = np.asarray(hand.getchannel("A"))[y0:edge, x0:x1]
    underfill = hand.copy()
    underfill.putalpha(Image.fromarray(root_alpha))
    top.alpha_composite(underfill)
    top.save(top_path, optimize=True)

print(
    f"tamsin-chibi: source masks recovered (shell={int(shell_mask.sum())}, fin={int(fin_mask.sum())}, "
    f"front={int(front_mask.sum())}, pink={int(underlayer_mask.sum())})",
)
