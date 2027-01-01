#!/usr/bin/env python3
"""Recover the shark hood from the source cutout, including the front rim."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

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
# The left side starts inside the hood rim: the rim's pink-white edge highlight is not hair.
ImageDraw.Draw(pink_sides).polygon(
    [(215, 328), (251, 316), (306, 390), (321, 485), (286, 555), (215, 550)], fill=255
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
# The left flap and its narrow inner rim are shaded too dark for the broad shell threshold. Keep the
# relaxed test inside those drawn teal regions so it cannot collect the nearby pink lock or dark outline.
dark_teal = (g > r * 1.10) & (b > r * 1.20) & (g > 35) & (b > 45)
left_patch = Image.new("L", source.size)
ImageDraw.Draw(left_patch).polygon([(110, 470), (120, 355), (170, 310), (218, 350), (220, 485), (165, 510)], fill=255)
rim_patch = Image.new("L", source.size)
ImageDraw.Draw(rim_patch).polygon([(165, 300), (235, 285), (270, 350), (248, 455), (205, 480), (190, 385)], fill=255)
dark_regions = (np.asarray(left_patch) > 0) | (np.asarray(rim_patch) > 0)
shell_mask = alpha & ((shell & teal) | (dark_regions & dark_teal) | eyes)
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
# Keep the shaded, anti-aliased tips opaque too; they are still teeth, not a see-through green notch.
tooth_holes = rim & (mx > 120) & (sat < 110) & (yy < 285)
tooth_backing = rim & opening & (yy < 285) & (rgba[..., 3] <= 32)
_, (dy, dx) = ndimage.distance_transform_edt(~(alpha & dark_blue), return_indices=True)
rgba[tooth_backing, :3] = rgba[dy[tooth_backing], dx[tooth_backing], :3]
rgba[..., 3] = np.where(tooth_holes | tooth_backing, 255, rgba[..., 3]).astype(np.uint8)
alpha = rgba[..., 3] > 32
# Dark-blue edging counts only beside the band's teeth/cyan/pink; dark fringe hair below it is hair, not band.
band_core = alpha & rim & ((teeth & (yy < 285)) | cyan | pink)
band_cyan = alpha & rim & cyan
band_bottom = np.where(band_cyan.any(axis=0), band_cyan.shape[0] - 1 - np.argmax(band_cyan[::-1], axis=0), -1)
edging = dark_blue & (ndimage.binary_dilation(band_core, iterations=6) | (yy <= band_bottom[None, :]))
front_mask = band_core | (alpha & rim & edging) | tooth_backing
# The cut band and the fringe meet on anti-aliased boundaries; this tiny overlap seals the moving tooth tips.
tooth_overlap = ndimage.binary_dilation(front_mask, iterations=22) & rim & (yy < 300)
# Invent colour only where the drawing is see-through; drawn teeth and the navy gaps between them keep their own.
tooth_fill = tooth_overlap & (rgba[..., 3] <= 32)
_, (by, bx) = ndimage.distance_transform_edt(~front_mask, return_indices=True)
rgba[tooth_fill, :3] = rgba[by[tooth_fill], bx[tooth_fill], :3]
rgba[tooth_fill, 3] = 255
front_mask |= tooth_overlap
# Only the band itself (its one big piece): stray islands would be cut from the face/fringe and lost as holes.
labels, count = ndimage.label(front_mask, structure=np.ones((3, 3)))
if count:
    front_mask = labels == 1 + int(np.argmax(ndimage.sum(front_mask, labels, range(1, count + 1))))
underlayer_mask = alpha & (opening | pink_sides) & (r > 110) & (r > 1.4 * g) & (b > 1.1 * g)
drawn_pink = underlayer_mask & pink_sides  # vivid pink in the drawing: the face must not cover it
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
        # Hidden-area painting: the pink runs on a little behind her side locks, in each side's own drawn pink, so
        # a lock that swings aside shows pink hair under it, not the hood.
        for side in (xx < source.width // 2, xx >= source.width // 2):
            seen = drawn_pink & side
            if seen.any():
                extra = ndimage.binary_dilation(seen, iterations=8) & pink_sides & side & alpha & ~mask
                pixels[extra, :3] = np.median(rgba[seen, :3], axis=0).astype(np.uint8)
                pixels[extra, 3] = 255
                mask = mask | extra
    frame_layer(mask, pixels).save(parts / f"{name}.png", optimize=True)

# The face layer was extended over the pink inner hair beside the cheeks; open it where the drawing is pink,
# so the underlayer (now behind the face) shows there as drawn. face@head is the sharp copy the build draws.
pink_cut = np.asarray(frame_layer(drawn_pink, np.full_like(rgba, 255)).getchannel("A")) > 96
sharp = json.loads((folder / "sharp.json").read_text(encoding="utf-8")) if (folder / "sharp.json").exists() else {}
for name, path in (("face", parts / "face.png"), ("face@head", parts / "face@head.png")):
    if not path.exists():
        continue
    layer = np.asarray(Image.open(path).convert("RGBA")).copy()
    if name == "face":
        hole = pink_cut
    else:
        (ax, ay), (px, py) = sharp["face"]["at"], sharp["face"]["per"]
        vv, uu = np.indices(layer.shape[:2])
        fx = np.clip(np.round(ax + uu * px).astype(int), 0, width - 1)
        fy = np.clip(np.round(ay + vv * py).astype(int), 0, height - 1)
        hole = pink_cut[fy, fx]
    layer[..., 3] = np.where(hole, 0, layer[..., 3]).astype(np.uint8)
    Image.fromarray(layer).save(path, optimize=True)

# The reconstructed band owns these pixels; remove duplicate fringe/face edges beneath it.
cutout = frame_layer(front_mask).getchannel("A")
cut = np.asarray(cutout)
# Hidden-area painting for the fringe: under the band and a rim below it, paint hair colour (inpainted from the
# fringe around it) instead of cutting it, so a head turn that slides the band shows hair, not a gap or the
# band's outline doubled on the fringe.
band_rim = ndimage.binary_dilation(cut > 0, iterations=10)
# Only the goggle band's stretch: the hood rim running down beside the cheeks keeps its pink underlayer gaps.
goggle_rows = np.flatnonzero(np.asarray(frame_layer(band_cyan & (xx > 280) & (xx < 560)).getchannel("A")).any(axis=1))
band_rim[(goggle_rows.max() + 12 if goggle_rows.size else 0):] = False
for name in ("front hair", "face"):
    path = parts / f"{name}.png"
    if not path.exists():
        continue
    layer = np.asarray(Image.open(path).convert("RGBA")).copy()
    if name == "front hair":
        hair = layer[..., 3] > 200
        cols = ndimage.binary_dilation(hair.any(axis=0), iterations=4)
        inside = ndimage.binary_fill_holes(ndimage.binary_closing(hair | band_rim, iterations=6))
        paint = band_rim & cols[None, :] & inside
        known = hair & ~paint
        bgr = np.ascontiguousarray(layer[..., 2::-1])
        filled = cv2.inpaint(bgr, (~known & paint).astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)
        layer[paint, :3] = filled[paint][:, ::-1]
        layer[paint, 3] = 255
    else:
        layer[..., 3] = np.where(cut > 0, 0, layer[..., 3]).astype(np.uint8)
    Image.fromarray(layer).save(path, optimize=True)

order = [
    name for name in info["order"] if name not in {"headwear", "headwear_front", "back hair", "hood fin", "hair_side"}
]
head_index = order.index("face")
order.insert(head_index, "headwear")
order.insert(head_index + 1, "hood fin")
# The pink underlayer sits behind the face and fringe, so it only shows in the gaps beside the face (as drawn).
order.insert(head_index + 2, "hair_side")
order.insert(order.index("front hair") + 1, "headwear_front")
# The torso is under the articulated sleeves, which cover the hidden shoulder fill at rest.
order.remove("topwear")
order.insert(order.index("handwear"), "topwear")
order.insert(order.index("handwear"), "elbow fill")
order.insert(order.index("handwear"), "elbow fill right")
info["order"] = order
(parts / "back hair.png").unlink(missing_ok=True)
info.setdefault("changes", []).append(
    "2026-12-31: rebuilt hood shell/fin/teeth/goggles and pink side-hair underlayer from source masks"
)
info_path.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

hand_path, top_path = parts / "handwear.png", parts / "topwear.png"
hand, top = Image.open(hand_path).convert("RGBA"), Image.open(top_path).convert("RGBA")
# This separate piece is drawn underneath both sleeve halves and is weighted to the upper arm.
elbow_region = Image.new("L", source.size)
ImageDraw.Draw(elbow_region).polygon([(650, 767), (665, 771), (669, 779), (661, 786), (649, 778)], fill=255)
elbow_mask = np.asarray(elbow_region) > 0
elbow_pixels = np.zeros_like(rgba)
elbow_pixels[..., :3] = rgba[760, 650, :3]
elbow_pixels[..., 3] = 255
frame_layer(elbow_mask, elbow_pixels).save(parts / "elbow fill.png", optimize=True)
right_elbow_region = Image.new("L", source.size)
ImageDraw.Draw(right_elbow_region).polygon([(source.width - x, y) for x, y in
                                             [(650, 767), (665, 771), (669, 779), (661, 786), (649, 778)]], fill=255)
right_elbow_pixels = np.zeros_like(rgba)
right_elbow_pixels[..., :3] = rgba[760, source.width - 650, :3]
right_elbow_pixels[..., 3] = 255
frame_layer(np.asarray(right_elbow_region) > 0, right_elbow_pixels).save(parts / "elbow fill right.png", optimize=True)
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

# Hidden-area painting for holes: spots every layer left see-through inside her silhouette (the hood's black gill
# stripes, the hood lining beside her side locks, gaps at her chin) get the drawing's own pixels, on the hood shell
# above her chin and on her neck below it; both sit behind her face and hair.
skip = {"mouth_pout", "mouth_open", "mouth_oh", "eye_close"}
union = np.zeros((height, width), dtype=bool)
for name in info["order"]:
    if name not in skip and (parts / f"{name}.png").exists():
        union |= np.asarray(Image.open(parts / f"{name}.png").getchannel("A")) > 40
drawn = np.asarray(frame_layer(alpha)).copy()
# Closing first also catches slits that open onto her outline (between the gill stripes on the hood's edge).
holes = ndimage.binary_fill_holes(ndimage.binary_closing(union, iterations=4)) & ~union
# Where the drawing itself is see-through there, continue its colours from around the spot.
clear = drawn[..., 3] <= 32
# Invent colour only in slits beside the hood shell (its gill stripes); where the cut-out is see-through elsewhere
# (the slit under her chin) inpainting smears streaks, so those stay as drawn.
shell_alpha = np.asarray(Image.open(parts / "headwear.png").getchannel("A")) > 40
holes &= ~clear | ndimage.binary_dilation(shell_alpha, iterations=16)
drawn[..., :3] = cv2.inpaint(np.ascontiguousarray(drawn[..., :3]), (clear & holes).astype(np.uint8) * 255, 5,
                             cv2.INPAINT_TELEA)
chin = int(np.flatnonzero((np.asarray(Image.open(parts / "face.png").getchannel("A")) > 40).any(axis=1)).max())
for name, rows in (("headwear", slice(None, chin)), ("neck", slice(chin, None))):
    path = parts / f"{name}.png"
    if not path.exists():
        continue
    layer = np.asarray(Image.open(path).convert("RGBA")).copy()
    fill = np.zeros_like(holes)
    fill[rows] = holes[rows]
    layer[fill] = drawn[fill]
    layer[fill, 3] = 255
    if name == "headwear":
        # The shell also runs on 16 px under what lies over it (hidden at rest, in its nearest edge colour), so a
        # head turn that slides her fringe/band/face along its rim shows hood, not a slit.
        own = layer[..., 3] > 200
        grow = ndimage.binary_dilation(own, iterations=16) & union & ~(layer[..., 3] > 0)
        grow[chin:] = False
        _, (iy, ix) = ndimage.distance_transform_edt(~own, return_indices=True)
        layer[grow, :3] = layer[iy[grow], ix[grow], :3]
        layer[grow, 3] = 255
    Image.fromarray(layer).save(path, optimize=True)

print(
    f"tamsin-chibi: source masks recovered (shell={int(shell_mask.sum())}, fin={int(fin_mask.sum())}, "
    f"front={int(front_mask.sum())}, pink={int(underlayer_mask.sum())})",
)
