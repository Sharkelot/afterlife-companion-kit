#!/usr/bin/env python3
"""Write a deterministic pixel audit of every PNG in the read-only chibi source set."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path.home() / "Projects/afterlife-guide/concepts-r3/tamsin-chibi"
OUTPUT = ROOT / "docs/live2d/chibi-audit.json"
WIDTH, HEIGHT = 832, 1248
BANDS = ((0, 500), (500, 900), (900, HEIGHT))


def rgb(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        if im.size != (WIDTH, HEIGHT):
            raise ValueError(f"{path.name}: expected {WIDTH}x{HEIGHT}, got {im.size}")
        return np.asarray(im.convert("RGB"), dtype=np.uint8)


def diff_stats(a: np.ndarray, b: np.ndarray) -> dict:
    delta = np.abs(a.astype(np.int16) - b.astype(np.int16)).astype(np.float64)
    return {
        "mean_abs_diff": round(float(delta.mean()), 6),
        "y_bands_0_500_500_900_900_plus": [
            round(float(delta[y0:y1].mean()), 6) for y0, y1 in BANDS
        ],
    }


def main() -> None:
    paths = sorted(SOURCE.glob("*.png"))
    if not paths:
        raise FileNotFoundError(f"no PNGs in {SOURCE}")
    refs = {name: rgb(SOURCE / name) for name in ("happy-s90002.png", "neutral-s90001.png")}
    images = {}
    records = []
    for path in paths:
        raw = path.read_bytes()
        with Image.open(path) as im:
            size, mode = list(im.size), im.mode
        arr = rgb(path)
        mask = np.any(arr < 245, axis=2)
        ys, xs = np.where(mask)
        if not len(xs):
            bbox = None
        else:
            bbox = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        thirds = [mask[y0:y1].mean() for y0, y1 in ((0, 416), (416, 832), (832, 1248))]
        records.append({
            "filename": path.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size": size,
            "mode": mode,
            "non_white_lt_245_fraction": round(float(mask.mean()), 8),
            "bbox_xyxy_exclusive": bbox,
            "vertical_thirds_non_white_fraction": [round(float(v), 8) for v in thirds],
            "pairwise_rgb_mean_abs_diff": {
                name: diff_stats(arr, ref) for name, ref in refs.items()
            },
        })
        images[path.name] = arr
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "source_directory": str(SOURCE),
        "dimensions_px": [WIDTH, HEIGHT],
        "non_white_rule": "pixel is non-white when any RGB channel is <245",
        "vertical_thirds_y_ranges": [[0, 416], [416, 832], [832, 1248]],
        "pairwise_diff": ("mean absolute RGB channel difference, 0..255, "
                          "whole image and y bands [0,500), [500,900), [900,1248)"),
        "png_count": len(records),
        "files": records,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"audited {len(records)} PNGs -> {OUTPUT}")


if __name__ == "__main__":
    main()
