#!/usr/bin/env python3
"""Render chibi head and sleeve extremes and count seam-like pixel components."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2] / "guide-service"
BG = np.array((11, 18, 32), dtype=np.int16)
KEY = np.array((0, 255, 0), dtype=np.int16)


def hull_mask(foreground):
    points = set()
    for y, row in enumerate(foreground):
        x = np.flatnonzero(row)
        if x.size:
            points.add((int(x[0]), y))
            points.add((int(x[-1]), y))
    for x, col in enumerate(foreground.T):
        y = np.flatnonzero(col)
        if y.size:
            points.add((x, int(y[0])))
            points.add((x, int(y[-1])))
    points = sorted(points)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for point in points:
        while len(lower) > 1 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(points):
        while len(upper) > 1 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    result = Image.new("1", (foreground.shape[1], foreground.shape[0]))
    ImageDraw.Draw(result).polygon(lower[:-1] + upper[:-1], fill=1)
    return np.asarray(result, dtype=bool)


def components(mask):
    """Return area and bounds for 4-connected components using row runs."""
    parent, area, bounds, previous = [], [], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def merge(a, b):
        a, b = root(a), root(b)
        if a == b:
            return a
        parent[b] = a
        area[a] += area[b]
        x0, y0, x1, y1 = bounds[a]
        u0, v0, u1, v1 = bounds[b]
        bounds[a] = (min(x0, u0), min(y0, v0), max(x1, u1), max(y1, v1))
        return a

    for y, row in enumerate(mask):
        changes = np.diff(np.r_[False, row, False].astype(np.int8))
        starts, ends = np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)
        current = []
        pi = 0
        for start, end in zip(starts, ends, strict=True):
            node = len(parent)
            parent.append(node)
            area.append(int(end - start))
            bounds.append((int(start), y, int(end - 1), y))
            while pi < len(previous) and previous[pi][1] <= start:
                pi += 1
            j = pi
            while j < len(previous) and previous[j][0] < end:
                merge(node, previous[j][2])
                j += 1
            current.append((int(start), int(end), root(node)))
        previous = current

    found = {}
    for i in range(len(parent)):
        r = root(i)
        if r not in found:
            found[r] = {"px": area[r], "bbox": list(bounds[r])}
        else:
            found[r]["px"] = area[r]
            found[r]["bbox"] = list(bounds[r])
    return sorted(found.values(), key=lambda item: item["px"], reverse=True)


def is_light(rgb):
    return (
        (rgb[..., 0] > 145)
        & (rgb[..., 1] > 105)
        & (rgb[..., 2] > 75)
        & (rgb[..., 0] > rgb[..., 1] * 0.9)
        & (rgb[..., 1] > rgb[..., 2] * 0.85)
    )


def moved_drawing(mask, rest_light, bbox, reach=64, iou=0.5, pad=3):
    """Match moved outlines within `reach` px, including small joint rotations."""
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(mask.shape[1] - 1, x1 + pad), min(mask.shape[0] - 1, y1 + pad)
    sub = mask[y0:y1 + 1, x0:x1 + 1]
    h, w = rest_light.shape
    cx0, cy0 = max(0, x0 - reach), max(0, y0 - reach)
    cx1, cy1 = min(w, x1 + reach + 1), min(h, y1 + reach + 1)
    crop = rest_light[cy0:cy1, cx0:cx1]
    base_x, base_y = x0 - cx0, y0 - cy0
    for angle in range(-75, 76, 5):
        rotated = np.asarray(
            Image.fromarray(crop.astype(np.uint8) * 255).rotate(angle, resample=Image.Resampling.NEAREST)
        ) > 0
        for dy in range(-reach, reach + 1, 2):
            for dx in range(-reach, reach + 1, 2):
                u0, v0 = base_x + dx, base_y + dy
                if u0 < 0 or v0 < 0 or u0 + sub.shape[1] > rotated.shape[1] or v0 + sub.shape[0] > rotated.shape[0]:
                    continue
                ref = rotated[v0:v0 + sub.shape[0], u0:u0 + sub.shape[1]]
                union = (sub | ref).sum()
                if union and (sub & ref).sum() / union >= iou:
                    return True
    return False


def is_strip(item):
    w, h = item["bbox"][2] - item["bbox"][0] + 1, item["bbox"][3] - item["bbox"][1] + 1
    return item["px"] <= 2000 and max(w, h) >= 12 and min(w, h) <= 12


def measure(path, reference, roi=None, hole_roi=None):
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)
    rest = np.asarray(Image.open(reference).convert("RGB"), dtype=np.int16)
    rest_light = is_light(rest)
    foreground = np.max(np.abs(rgb - BG), axis=2) > 26
    hull = hull_mask(foreground)
    changed = np.max(np.abs(rgb - rest), axis=2) > 16
    changed = np.asarray(Image.fromarray(changed.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    # Exposed strips, on the full frame (an ROI edge would cut big light areas into fake thin strips): a changed
    # light strip that touches the ROI, whose surroundings in this frame match no nearby spot of the rest frame.
    now_light = is_light(rgb)
    fx0, fy0, fx1, fy1 = roi or (0, 0, rgb.shape[1], rgb.shape[0])
    exposed = [
        item for item in components(now_light & hull & changed)
        if is_strip(item) and item["bbox"][0] < fx1 and item["bbox"][2] >= fx0
        and item["bbox"][1] < fy1 and item["bbox"][3] >= fy0
        and not moved_drawing(now_light, rest_light, item["bbox"])
    ]
    # Holes: see-through areas the character encloses, on a green-backdrop copy of the frame (her own dark navy
    # lines match the normal backdrop), not joined to the frame's outer backdrop.
    key = path.with_name(path.stem + "-key.png")
    holes = []
    if key.exists():
        green = np.asarray(Image.open(key).convert("RGB"), dtype=np.int16)
        back = np.max(np.abs(green - KEY), axis=2) <= 40
        # Gate the tooth/fringe contract; unrelated transparent detail elsewhere on the hood is out of scope.
        holes = [
            item for item in components(back)
            if item["bbox"][0] > 0 and item["bbox"][1] > 0
            and item["bbox"][2] < rgb.shape[1] - 1 and item["bbox"][3] < rgb.shape[0] - 1
            and (not hole_roi or (hole_roi[0] <= (item["bbox"][0] + item["bbox"][2]) / 2 < hole_roi[2]
                                  and hole_roi[1] <= (item["bbox"][1] + item["bbox"][3]) / 2 < hole_roi[3]))
        ]
    if roi:
        x0, y0, x1, y1 = roi
        rgb, hull, changed = rgb[y0:y1, x0:x1], hull[y0:y1, x0:x1], changed[y0:y1, x0:x1]
    background = (np.max(np.abs(rgb - BG), axis=2) <= 18) & hull
    gaps = components(background)
    light = is_light(rgb) & hull & changed
    strips = [item for item in components(light) if is_strip(item)]
    return {
        "largest_exposed_strip_px": max((item["px"] for item in exposed), default=0),
        "largest_exposed_strip_bbox": max(exposed, key=lambda item: item["px"])["bbox"] if exposed else None,
        "largest_enclosed_hole_px": holes[0]["px"] if holes else 0,
        "largest_enclosed_hole_bbox": holes[0]["bbox"] if holes else None,
        "largest_background_component_px": gaps[0]["px"] if gaps else 0,
        "largest_background_bbox": gaps[0]["bbox"] if gaps else None,
        "largest_light_strip_px": max((item["px"] for item in strips), default=0),
        "largest_light_strip_bbox": max(strips, key=lambda item: item["px"])["bbox"] if strips else None,
    }


def capture(page, ident, value, path, settle_ms=400):
    page.evaluate("L2D.clearParams()")
    if ident:
        page.evaluate("([id, value]) => L2D.setParam(id, value)", [ident, value])
    page.wait_for_timeout(settle_ms)
    page.screenshot(path=str(path))
    page.evaluate("document.body.style.background = '#00ff00'")
    page.screenshot(path=str(path.with_name(path.stem + "-key.png")))
    page.evaluate("document.body.style.background = ''")


def self_check():
    mask = np.zeros((18, 25), dtype=bool)
    mask[2:5, 2:3] = True
    mask[8:17, 10:11] = True
    found = components(mask)
    assert [item["px"] for item in found] == [9, 3]
    rest = np.zeros((40, 40), dtype=bool)
    rest[10:22, 10:13] = True                       # a 3x12 light gap in the drawing
    moved = np.roll(rest, (4, 6), axis=(0, 1))      # the same gap, moved 6 px right and 4 down
    assert moved_drawing(moved, rest, (16, 14, 18, 25))
    spun = np.asarray(Image.fromarray(rest.astype(np.uint8) * 255).rotate(12, resample=Image.Resampling.NEAREST)) > 0
    assert moved_drawing(spun, rest, (10, 10, 21, 12))
    skin = np.zeros((40, 40), dtype=bool)
    skin[5:35, 5:35] = True                          # a big light area (forehead) near a new thin strip
    assert not moved_drawing(moved, skin, (16, 14, 18, 25))
    green = np.zeros((12, 12), dtype=bool)
    green[2:4, 3:6] = True
    green[:, 0] = True
    enclosed = [item for item in components(green) if item["bbox"][0] > 0 and item["bbox"][2] < 11
                and item["bbox"][1] > 0 and item["bbox"][3] < 11]
    assert enclosed and enclosed[0]["px"] == 6
    return "PASS: connected components, enclosed-hole measurement, moved and rotated outlines"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--before-head", type=Path,
        default=Path.home() / ".cache/l2d-work/evidence/c5r1/sweep-face-final",
    )
    parser.add_argument("--before-arms", type=Path, default=Path.home() / ".cache/l2d-work/evidence/c5r1/sweep-final")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--model", choices=["chibi", "chibi-cowboy"], default="chibi",
                        help="stage alias to gate; chibi-cowboy is the waist-up crop of the chibi rig")
    parser.add_argument("--max-strip", type=int, help="exit 1 if a current frame's exposed strip exceeds this many px")
    parser.add_argument("--max-hole", type=int, help="exit 1 if a green-key enclosed hole exceeds this many px")
    args = parser.parse_args()
    if args.max_hole is None:
        args.max_hole = args.max_strip
    if args.self_check:
        print(self_check())
        return 0
    if args.out is None:
        parser.error("--out is required unless --self-check is used")
    args.out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("localhost", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors, results = [], {}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--no-sandbox"])
            page = browser.new_page(viewport={"width": 1100, "height": 1000}, device_scale_factor=1)
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.on("pageerror", lambda error: errors.append(str(error)))
            scale = 4 / 3 if args.model == "chibi-cowboy" else 1
            def map_roi(box):
                x0, y0, x1, y1 = box
                return (round(550 + (x0 - 550) * scale), round(y0 * scale),
                        round(550 + (x1 - 550) * scale), round(y1 * scale))
            for zoom, group in (((1.5 if args.model == "chibi-cowboy" else 3), "head"), (1, "arms")):
                page.goto(
                    f"http://localhost:{server.server_port}/widget/dev/live2d-stage.html?model={args.model}&freeze=1&zoom={zoom}",
                    wait_until="load",
                )
                page.wait_for_function("document.title === 'ready'", timeout=60000)
                page.wait_for_timeout(1200)
                page.evaluate("L2D.clearParams()")
                page.wait_for_timeout(400)
                reference = args.out / f"rest-{group}.png"
                page.screenshot(path=str(reference))
                if args.model == "chibi-cowboy":
                    preview = Image.open(reference).convert("RGB")
                    draw = ImageDraw.Draw(preview)
                    boxes = [(380, 500, 780, 820), (240, 120, 860, 480)] if group == "head" else [
                        map_roi((350, 490, 440, 580)), map_roi((680, 490, 770, 580))
                    ]
                    for box, color in zip(boxes, ("red", "yellow"), strict=True):
                        draw.rectangle(box, outline=color, width=3)
                    preview.save(args.out / f"roi-{group}.png")
                params = {item["id"]: item for item in page.evaluate("L2D.params()")}
                ids = [f"ParamAngle{axis}" for axis in "XYZ"] if group == "head" else [
                    f"ParamArm{side}{joint}" for side in "LR" for joint in "AB"
                ]
                for ident in ids:
                    param = params[ident]
                    for label, value in (
                        ("min", param["min"]),
                        ("mid", (param["min"] + param["max"]) / 2),
                        ("max", param["max"]),
                    ):
                        path = args.out / f"{ident}-{label}.png"
                        capture(page, ident, value, path, 1200 if args.model == "chibi-cowboy" else 400)
                        # Waist-up head at zoom 1.5: eyes ~y540, mouth ~y720, chin ~y780; x<=780 keeps the face,
                        # hood trim at x~801 is gated by hole_roi + visual, not the face strip metric.
                        roi = None
                        if group == "head":
                            roi = (380, 500, 780, 820) if args.model == "chibi-cowboy" else map_roi(
                                (450, 500, 800, 680)
                            )
                        if group == "arms":
                            roi = map_roi((350, 490, 440, 580) if ident[8] == "R" else (680, 490, 770, 580))
                        hole_roi = None
                        if group == "head":
                            hole_roi = (240, 120, 860, 480) if args.model == "chibi-cowboy" else map_roi(
                                (240, 180, 860, 440)
                            )
                        elif args.model == "chibi-cowboy":
                            hole_roi = roi
                        results[f"{ident}-{label}"] = {
                            "frame": path.name, **measure(path, reference, roi, hole_roi)
                        }
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    for group, folder, ids in (() if args.model == "chibi-cowboy" else (
        ("head", args.before_head, [f"ParamAngle{axis}" for axis in "XYZ"]),
        ("arms", args.before_arms, [f"ParamArm{side}{joint}" for side in "LR" for joint in "AB"]),
    )):
        for ident in ids:
            for label in ("min", "mid", "max"):
                frame = folder / f"{ident}-{label}.png"
                reference = folder / f"{ident.rsplit('-', 1)[0]}-mid.png"
                roi = (450, 500, 800, 680) if group == "head" else None
                if group == "arms":
                    roi = (350, 490, 440, 580) if ident[8] == "R" else (680, 490, 770, 580)
                hole_roi = (240, 180, 860, 440) if group == "head" else None
                results[f"before:{ident}-{label}"] = {
                    "frame": str(frame), **measure(frame, reference, roi, hole_roi)
                }
    data = {"console_errors": errors, "frames": results}
    (args.out / "seam-check.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps({"frames": len(results), "console_errors": len(errors), "out": str(args.out)}))
    worst = max((v["largest_exposed_strip_px"] for k, v in results.items() if not k.startswith("before:")), default=0)
    largest_hole = max(
        (v["largest_enclosed_hole_px"] for k, v in results.items() if k.startswith("ParamAngle")), default=0
    )
    if args.max_strip is not None and worst > args.max_strip:
        print(f"FAIL: largest exposed strip {worst} px > {args.max_strip}")
        return 1
    if args.max_hole is not None and largest_hole > args.max_hole:
        print(f"FAIL: largest enclosed head hole {largest_hole} px > {args.max_hole}")
        return 1
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
