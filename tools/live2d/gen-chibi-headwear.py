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
        (205, 185),
        (300, 145),
        (405, 160),
        (510, 205),
        (555, 260),
        (525, 330),
        (450, 340),
        (355, 320),
        (275, 350),
        (210, 320),
        (185, 260),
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
eyes = np.asarray(eyes_region) > 0
# Teal/cyan shell pixels retain the fin and hood silhouette; hood-eye islands are added by region.
teal = (g > r * 1.35) & (b > r * 1.45) & (g > 65) & (b > 75)
shell_mask = alpha & ((shell & teal) | eyes)
# The front band is color-defined inside its source region: teeth, pink/cyan trim and dark-blue edging.
mx, mn = rgb.max(axis=2), rgb.min(axis=2)
sat = mx - mn
teeth = (mx > 170) & (sat < 90)
cyan = (g > r * 1.25) & (b > r * 1.3) & (g > 75) & (b > 85)
pink = (r > g * 1.18) & (b > g * 1.12) & (r > 80)
front_mask = alpha & rim & (teeth | cyan | pink)


def frame_layer(mask):
    layer = rgba.copy()
    layer[..., 3] = np.where(mask, rgba[..., 3], 0).astype(np.uint8)
    drawn_width = round(source.width * height / source.height)
    drawn_x = (width - drawn_width) // 2
    out = Image.new("RGBA", (width, height))
    out.alpha_composite(Image.fromarray(layer).resize((drawn_width, height), Image.Resampling.LANCZOS), (drawn_x, 0))
    return out


if int(shell_mask.sum()) < 10000 or int(front_mask.sum()) < 1000:
    raise SystemExit(f"tamsin-chibi: hood masks too small (shell={int(shell_mask.sum())}, rim={int(front_mask.sum())})")
for name, mask in (("headwear", shell_mask), ("headwear_front", front_mask)):
    frame_layer(mask).save(parts / f"{name}.png", optimize=True)

# Do not leave a duplicate fringe or face feature underneath the reconstructed front band.
cutout = frame_layer(front_mask).getchannel("A")
cut = np.asarray(cutout)
for name in ("front hair", "face"):
    path = parts / f"{name}.png"
    if not path.exists():
        continue
    layer = np.asarray(Image.open(path).convert("RGBA")).copy()
    layer[..., 3] = np.where(cut > 0, 0, layer[..., 3]).astype(np.uint8)
    Image.fromarray(layer).save(path, optimize=True)

order = [name for name in info["order"] if name not in {"headwear", "headwear_front", "back hair"}]
head_index = order.index("face")
order.insert(head_index, "headwear")
hair_index = order.index("front hair") + 1
order.insert(hair_index, "headwear_front")
info["order"] = order
(parts / "back hair.png").unlink(missing_ok=True)
info.setdefault("changes", []).append(
    "2026-12-31: rebuilt hood shell/eyes and front teeth/goggles from source color regions; dropped mis-split back hair"
)
info_path.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(
    f"tamsin-chibi: source hood recovered (shell={int(shell_mask.sum())}, front={int(front_mask.sum())});",
    "back hair dropped",
)
