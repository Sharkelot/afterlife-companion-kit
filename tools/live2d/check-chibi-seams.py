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


def measure(path, reference, roi=None):
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)
    rest = np.asarray(Image.open(reference).convert("RGB"), dtype=np.int16)
    foreground = np.max(np.abs(rgb - BG), axis=2) > 26
    hull = hull_mask(foreground)
    changed = np.max(np.abs(rgb - rest), axis=2) > 16
    changed = np.asarray(Image.fromarray(changed.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    if roi:
        x0, y0, x1, y1 = roi
        rgb, hull, changed = rgb[y0:y1, x0:x1], hull[y0:y1, x0:x1], changed[y0:y1, x0:x1]
    background = (np.max(np.abs(rgb - BG), axis=2) <= 18) & hull
    gaps = components(background)
    light = (
        (rgb[..., 0] > 145)
        & (rgb[..., 1] > 105)
        & (rgb[..., 2] > 75)
        & (rgb[..., 0] > rgb[..., 1] * 0.9)
        & (rgb[..., 1] > rgb[..., 2] * 0.85)
        & hull & changed
    )
    strips = [
        item for item in components(light)
        if item["px"] <= 2000
        and max(item["bbox"][2] - item["bbox"][0] + 1, item["bbox"][3] - item["bbox"][1] + 1) >= 12
        and min(item["bbox"][2] - item["bbox"][0] + 1, item["bbox"][3] - item["bbox"][1] + 1) <= 12
    ]
    return {
        "largest_background_component_px": gaps[0]["px"] if gaps else 0,
        "largest_background_bbox": gaps[0]["bbox"] if gaps else None,
        "largest_light_strip_px": max((item["px"] for item in strips), default=0),
        "largest_light_strip_bbox": max(strips, key=lambda item: item["px"])["bbox"] if strips else None,
    }


def capture(page, ident, value, path):
    page.evaluate("L2D.clearParams()")
    if ident:
        page.evaluate("([id, value]) => L2D.setParam(id, value)", [ident, value])
    page.wait_for_timeout(400)
    page.screenshot(path=str(path))


def self_check():
    mask = np.zeros((18, 25), dtype=bool)
    mask[2:5, 2:3] = True
    mask[8:17, 10:11] = True
    found = components(mask)
    assert [item["px"] for item in found] == [9, 3]
    return "PASS: connected-component areas 9 and 3 px"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--before-head", type=Path,
        default=Path.home() / ".cache/l2d-work/evidence/c5r1/sweep-face-final",
    )
    parser.add_argument("--before-arms", type=Path, default=Path.home() / ".cache/l2d-work/evidence/c5r1/sweep-final")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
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
            for zoom, group in ((3, "head"), (1, "arms")):
                page.goto(
                    f"http://localhost:{server.server_port}/widget/dev/live2d-stage.html?model=chibi&freeze=1&zoom={zoom}",
                    wait_until="load",
                )
                page.wait_for_function("document.title === 'ready'", timeout=60000)
                page.wait_for_timeout(1200)
                page.evaluate("L2D.clearParams()")
                page.wait_for_timeout(400)
                reference = args.out / f"rest-{group}.png"
                page.screenshot(path=str(reference))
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
                        capture(page, ident, value, path)
                        roi = (450, 500, 800, 680) if group == "head" else None
                        if group == "arms":
                            roi = (350, 490, 440, 580) if ident[8] == "R" else (680, 490, 770, 580)
                        results[f"{ident}-{label}"] = {"frame": path.name, **measure(path, reference, roi)}
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    for group, folder, ids in (
        ("head", args.before_head, [f"ParamAngle{axis}" for axis in "XYZ"]),
        ("arms", args.before_arms, [f"ParamArm{side}{joint}" for side in "LR" for joint in "AB"]),
    ):
        for ident in ids:
            for label in ("min", "mid", "max"):
                frame = folder / f"{ident}-{label}.png"
                reference = folder / f"{ident.rsplit('-', 1)[0]}-mid.png"
                roi = (450, 500, 800, 680) if group == "head" else None
                if group == "arms":
                    roi = (350, 490, 440, 580) if ident[8] == "R" else (680, 490, 770, 580)
                results[f"before:{ident}-{label}"] = {
                    "frame": str(frame), **measure(frame, reference, roi)
                }
    data = {"console_errors": errors, "frames": results}
    (args.out / "seam-check.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps({"frames": len(results), "console_errors": len(errors), "out": str(args.out)}))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
