#!/usr/bin/env python3
"""Capture Live2D parameter extremes and report visible pixel changes."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2] / "guide-service"
LOCALHOST = ".".join(("127", "0", "0", "1"))


def diff_stats(reference, current):
    a, b = Image.open(reference).convert("RGBA"), Image.open(current).convert("RGBA")
    diff = ImageChops.difference(a, b)
    mask = diff.convert("RGB").point(lambda x: 255 if x > 16 else 0).convert("L")
    return mask.getbbox(), sum(value > 0 for value in mask.get_flattened_data())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--zoom", type=float, default=1)
    parser.add_argument("--emotions", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((LOCALHOST, 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors, results, emotions, images = [], {}, {}, []
    url = f"http://{LOCALHOST}:{server.server_port}/widget/dev/live2d-stage.html?model={args.model}&freeze=1&zoom={args.zoom}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--no-sandbox"])
            page = browser.new_page(viewport={"width": 1100, "height": 1000}, device_scale_factor=1)
            page.on("console", lambda msg: errors.append(f"console: {msg.text}") if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(f"page: {exc}"))
            page.goto(url, wait_until="load")
            page.wait_for_function("document.title === 'ready'", timeout=60000)
            if args.emotions:
                names = page.evaluate("Object.keys(AfterlifeLive2D.EXPR)")
                for name in names:
                    page.evaluate("name => L2D.setEmotion(name)", name)
                    page.wait_for_timeout(400)
                    path = args.out / f"emotion-{name}.png"
                    page.screenshot(path=str(path))
                    emotions[name] = path.name
                    images.append(path)
            else:
                params = page.evaluate("L2D.params()")
                for param in params:
                    ident = param["id"]
                    page.evaluate("id => L2D.clearParam(id)", ident)
                    page.wait_for_timeout(400)
                    default = args.out / f".{ident}-default.png"
                    page.screenshot(path=str(default))
                    results[ident] = {}
                    values = (("min", param["min"]), ("mid", (param["min"] + param["max"]) / 2), ("max", param["max"]))
                    for label, value in values:
                        page.evaluate("([id, value]) => L2D.setParam(id, value)", [ident, value])
                        page.wait_for_timeout(400)
                        path = args.out / f"{ident}-{label}.png"
                        page.screenshot(path=str(path))
                        bbox, count = diff_stats(default, path)
                        results[ident][label] = {"changed_px": count, "bbox": list(bbox) if bbox else None}
                        images.append(path)
                    page.evaluate("id => L2D.clearParam(id)", ident)
                    default.unlink(missing_ok=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    data = {"model": args.model, "console_errors": errors, "params": results}
    if args.emotions:
        data["emotions"] = emotions
    (args.out / "sweep.json").write_text(json.dumps(data, indent=2) + "\n")
    if images:
        thumbs = []
        for path in images:
            im = Image.open(path).convert("RGB")
            im.thumbnail((220, 260))
            tile = Image.new("RGB", (230, 290), "white")
            tile.paste(im, ((230 - im.width) // 2, 20))
            ImageDraw.Draw(tile).text((5, 270), path.stem[:34], fill="black")
            thumbs.append(tile)
        columns = min(5, len(thumbs))
        sheet = Image.new("RGB", (columns * 230, ((len(thumbs) + columns - 1) // columns) * 290), "#bbb")
        for i, tile in enumerate(thumbs):
            sheet.paste(tile, ((i % columns) * 230, (i // columns) * 290))
        sheet.save(args.out / "sheet.jpg", quality=88)
    failed = bool(errors) or (not args.emotions and not results) or any(
        item["min"]["changed_px"] == 0 and item["max"]["changed_px"] == 0
        for item in results.values()
    )
    print(json.dumps({"params": len(results), "emotions": len(emotions),
                      "console_errors": len(errors), "out": str(args.out)}))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
