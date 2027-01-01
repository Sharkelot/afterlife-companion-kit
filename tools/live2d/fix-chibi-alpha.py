#!/usr/bin/env python3
"""Repair the owner's chibi cut-out with fixed, reviewable pixel masks."""
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path.home() / "Projects/afterlife-guide/concepts-r3/tamsin-chibi"
OUT = ROOT / "characters/tamsin-rook/chibi"
CUTOUT = SOURCE / "hands-out-alpha-s91001.png"
ORIGINAL = SOURCE / "hands-out-s91001.png"
SIZE = (832, 1248)


def inside_polygon(size: tuple[int, int], points: list[tuple[int, int]]) -> np.ndarray:
    mask = Image.new("1", size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=1)
    return np.asarray(mask, dtype=bool)


def drop_small_components(alpha: np.ndarray) -> tuple[int, int, int]:
    """Clear 8-connected alpha>0.05 pieces smaller than 2% of the largest piece."""
    h, w = alpha.shape
    core = alpha > 12  # 12/255 <= 0.05; 13/255 > 0.05.
    flat_core = np.flatnonzero(core)
    visited = bytearray(h * w)
    components: list[list[int]] = []
    for start in flat_core:
        start = int(start)
        if visited[start]:
            continue
        visited[start] = 1
        queue = deque([start])
        points = []
        while queue:
            pos = queue.popleft()
            points.append(pos)
            y, x = divmod(pos, w)
            for ny in range(max(0, y - 1), min(h, y + 2)):
                row = ny * w
                for nx in range(max(0, x - 1), min(w, x + 2)):
                    neighbor = row + nx
                    if core[ny, nx] and not visited[neighbor]:
                        visited[neighbor] = 1
                        queue.append(neighbor)
        components.append(points)
    largest = max(map(len, components), default=0)
    cutoff = int(np.ceil(largest * 0.02))
    dropped = [component for component in components if len(component) < cutoff]
    for component in dropped:
        alpha.flat[component] = 0
    return largest, cutoff, sum(map(len, dropped))


def main() -> None:
    with Image.open(CUTOUT) as im:
        cutout = im.convert("RGBA")
    with Image.open(ORIGINAL) as im:
        original = im.convert("RGB")
    if cutout.size != SIZE or original.size != SIZE:
        raise ValueError(f"expected both sources to be {SIZE}")
    if cutout.convert("RGB").tobytes() != original.tobytes():
        raise ValueError("owner alpha RGB no longer matches the original")

    rgba = np.array(cutout)
    rgb = np.array(original)
    alpha = rgba[:, :, 3]
    h, w = alpha.shape
    yy, xx = np.mgrid[:h, :w]
    before = alpha.copy()
    regions = {
        "neon sign": (110, 175, 170, 310),
        "hood panel corner": (620, 140, 800, 320),
        "hood fin keep": (620, 215, 800, 320),
        "left hood edge panel": (100, 280, 140, 330),
        "panel post left of hand": (560, 840, 600, 960),
        "road below viewer-right hand": (560, 960, 780, 1045),
        "road by viewer-right hand": (590, 830, 780, 1010),
        "viewer-left hand restore": (145, 820, 275, 960),
        "leg gap": (330, 980, 500, 1120),
        "arm/body gaps": (230, 500, 600, 700),
    }

    # The sign is wholly outside the character silhouette.
    alpha[inside_polygon((w, h), [(108, 176), (168, 176), (168, 312), (108, 312)])] = 0

    # Remove blue/purple and pale city-panel pixels, then restore the fin by color and outline geometry.
    corner = (xx >= 620) & (xx < 800) & (yy >= 185) & (yy < 320)
    r0, g0, b0 = (rgb[:, :, i].astype(int) for i in range(3))
    panel_blue = (b0 > g0 * 1.15) & (r0 > 20) & (g0 < 135)
    panel_light = (rgb.min(axis=2) > 140) & (rgb.max(axis=2) > 185) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 115)
    alpha[corner & (panel_blue | panel_light)] = 0

    # Keep every teal fin pixel and the owner alpha along its black/white diagonal outline.
    fin_region = (xx >= 620) & (xx <= 800) & (yy >= 215) & (yy <= 330)
    fin_teal = (g0 > r0 * 1.6) & (g0 > 95) & (b0 > g0 * 0.9)
    fin_stripe = inside_polygon((w, h), [
        (620, 215), (640, 221), (660, 229), (680, 242), (700, 259),
        (720, 278), (740, 296), (760, 313), (780, 325), (780, 332),
        (760, 324), (740, 312), (720, 300), (700, 287), (680, 276),
        (660, 265), (640, 255), (620, 247),
    ])
    fin_keep = fin_region & (fin_teal | fin_stripe)
    alpha[fin_keep] = before[fin_keep]

    # These small disconnected fragments sit just outside the hood and pocket silhouettes.
    alpha[inside_polygon((w, h), [(100, 280), (138, 280), (138, 329), (100, 329)])] = 0
    post = (xx >= 560) & (xx < 600) & (yy >= 840) & (yy < 960)
    panel_light = rgb[:, :, 0].astype(int)  # RGB light post; avoid the dark shorts pocket.
    panel_light = (panel_light > 165) & (rgb[:, :, 1] > 135) & (rgb[:, :, 2] > 135)
    alpha[post & panel_light] = 0

    # Remove purple/pink road pixels beside the hand while retaining peach skin and teal cuff.
    road = (xx >= 590) & (xx < 780) & (yy >= 830) & (yy < 1010)
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    panel_pink = (r > g * 1.18) & (b > g * 1.12) & (r > 75) & (b > 75)
    skin_color = (r > g * 1.04) & (g >= b * 0.96) & (r > 135) & (xx < 665) & (yy < 940)
    teal_color = (g > r * 1.04) & (g > b * 1.03) & (g > 65)
    olive_color = (r > b * 1.12) & (g > b * 1.12) & (r > 45) & (g > 45)
    outline_color = (r < 65) & (g < 65) & (b < 75)
    cuff = inside_polygon((w, h), [(570, 800), (635, 800), (654, 830), (650, 850), (625, 858), (590, 850), (570, 838)])
    viewer_right_hand = inside_polygon((w, h), [
        (595, 842), (635, 840), (650, 850), (653, 872), (649, 895),
        (638, 916), (625, 930), (612, 925), (602, 910), (596, 890),
    ])
    alpha[road & ~(skin_color | teal_color | olive_color | outline_color | cuff | viewer_right_hand)] = 0

    # Clear the road fragments below the hand while retaining dark/olive shorts and pocket pixels.
    road_below = (xx >= 560) & (xx < 780) & (yy >= 960) & (yy < 1045)
    alpha[road_below & ~(teal_color | olive_color | outline_color)] = 0

    # Fill skin inside the drawn hand silhouette from the source RGB; its original dark
    # outline and antialiasing remain wherever the owner's alpha already retained them.
    hand = inside_polygon((w, h), [
        (171, 849), (208, 846), (235, 851), (234, 861), (243, 869),
        (245, 883), (239, 898), (230, 910), (220, 917), (211, 918),
        (198, 914), (185, 906), (176, 894), (171, 881), (169, 865),
    ])
    alpha[hand] = 255

    # The leg gap and arm/body openings are transparent; remove only city-like purple spill.
    for box in (regions["leg gap"], regions["arm/body gaps"]):
        x0, y0, x1, y1 = box
        gap = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        alpha[gap & panel_pink] = 0

    largest, cutoff, dropped = drop_small_components(alpha)
    print(f"alpha>0.05 pieces: main {largest}px; 2% cutoff {cutoff}px; cleared {dropped}px")

    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(OUT / "hands-out-cutout.png", optimize=True)
    repaired = Image.fromarray(rgba, "RGBA")
    # Three complete 832x1248 views: repaired on black, repaired on magenta, owner alpha on magenta.
    triptych = Image.new("RGB", (SIZE[0] * 3, SIZE[1]), "magenta")
    for i, (im, bg) in enumerate(((repaired, "black"), (repaired, "magenta"), (cutout, "magenta"))):
        layer = Image.new("RGBA", SIZE, (0, 0, 0, 255) if bg == "black" else (255, 0, 255, 255))
        triptych.paste(Image.alpha_composite(layer, im).convert("RGB"), (i * SIZE[0], 0))
    triptych.save(OUT / "check.png", optimize=True)
    crop_box = (560, 120, 832, 420)
    fin_check = Image.new("RGB", (544, 300), "magenta")
    for i, im in enumerate((repaired, cutout)):
        crop = im.crop(crop_box)
        layer = Image.new("RGBA", crop.size, (255, 0, 255, 255))
        fin_check.paste(Image.alpha_composite(layer, crop).convert("RGB"), (i * 272, 0))
    fin_check.save(OUT / "fin-check.png", optimize=True)

    for name, (x0, y0, x1, y1) in regions.items():
        old = int(np.count_nonzero(before[y0:y1, x0:x1]))
        new = int(np.count_nonzero(alpha[y0:y1, x0:x1]))
        print(f"{name}: opaque {old} -> {new} (delta {new-old:+d})")


if __name__ == "__main__":
    main()
