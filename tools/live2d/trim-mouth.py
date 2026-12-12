"""Trim See-through's mouth layer (mouth_close) to the mouth itself; the rest of it goes into face.

See-through sometimes paints most of the face (eyes, nose, skin) into its mouth layer. The kit hides mouth_close
while she talks and fits the open mouth to it, so her face goes blank and the open mouth lands near her nose.
This keeps mouth_close inside a feathered polygon round the drawn mouth, composites everything outside it onto face,
and paints the mouth's lines out of face (inpainted from the skin round them).
Run after `layers head`, before `parts mouth`.
Usage: <see-through venv python> trim-mouth.py <layers/full dir> <x y> <x y> <x y>...
  (a polygon round the mouth, in the layer frame's pixels)
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter


def mask(size, poly, feather):
    m = np.zeros((size[1], size[0]), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(poly)).astype(np.int32)], 255)
    m = Image.fromarray(m)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(feather)), np.float32)[..., None] / 255


def over(top, bottom):
    """Straight-alpha 'top over bottom', float RGBA 0..1."""
    a = top[..., 3:] + bottom[..., 3:] * (1 - top[..., 3:])
    rgb = (top[..., :3] * top[..., 3:] + bottom[..., :3] * bottom[..., 3:] * (1 - top[..., 3:])) / np.maximum(a, 1e-6)
    return np.concatenate([rgb, a], -1)


def trim(face_p, mouth_p, box, feather, face_at=(0, 0), mouth_at=(0, 0), per=1.0):
    face = np.asarray(Image.open(face_p).convert("RGBA"), np.float32) / 255
    mouth = np.asarray(Image.open(mouth_p).convert("RGBA"), np.float32) / 255
    # mouth_close in face's pixel grid (both copies share `per`; their offsets differ)
    big = Image.new("RGBA", (face.shape[1], face.shape[0]))
    off = (int(round((mouth_at[0] - face_at[0]) / per)), int(round((mouth_at[1] - face_at[1]) / per)))
    big.paste(Image.open(mouth_p).convert("RGBA"), off)
    new_face = over(np.asarray(big, np.float32) / 255, face)   # her face as drawn, mouth and all
    fpoly = [((x - face_at[0]) / per, (y - face_at[1]) / per) for x, y in box]
    # the mouth's lines and lip shade (darker or pinker than the skin round them) painted out from the skin round them
    rgb = (np.clip(new_face[..., :3], 0, 1) * 255).astype(np.uint8)
    lum = rgb.astype(np.float32).mean(-1)
    pink = rgb[..., 0].astype(np.float32) - rgb[..., 1]
    inbox = mask((lum.shape[1], lum.shape[0]), fpoly, 0)[..., 0] > 0.5
    solid = (face[..., 3] > 0.5).astype(np.uint8)
    inbox &= cv2.erode(solid, np.ones((3, 3), np.uint8), iterations=round(10 / per)) > 0  # not her jaw line
    ring = inbox & (np.abs(lum - np.median(lum[inbox])) < 8)
    skin_l = np.median(lum[ring]) if ring.any() else np.median(lum[inbox])
    lines = inbox & ((lum < skin_l - 6) | (lum > skin_l + 3) | (pink > np.median(pink[inbox]) + 6))
    lines = cv2.dilate(lines.astype(np.uint8), np.ones((5, 5), np.uint8), iterations=max(1, round(2 / per)))
    new_face[..., :3] = cv2.inpaint(rgb, lines, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    Image.fromarray((np.clip(new_face, 0, 1) * 255).round().astype(np.uint8), "RGBA").save(face_p)
    mpoly = [((x - mouth_at[0]) / per, (y - mouth_at[1]) / per) for x, y in box]
    mouth[..., 3:] *= mask((mouth.shape[1], mouth.shape[0]), mpoly, feather / per)
    Image.fromarray((np.clip(mouth, 0, 1) * 255).round().astype(np.uint8), "RGBA").save(mouth_p)
    return int(lines.sum())


def main():
    d, v = sys.argv[1], [float(a) for a in sys.argv[2:]]
    assert len(v) >= 6 and len(v) % 2 == 0, "give at least 3 x y points"
    box = list(zip(v[::2], v[1::2], strict=True))
    parts = os.path.join(d, "parts")
    feather = 4.0
    n = trim(os.path.join(parts, "face.png"), os.path.join(parts, "mouth_close.png"), box, feather)
    sharp = json.load(open(os.path.join(d, "sharp.json")))
    if os.path.exists(os.path.join(parts, "mouth_close@head.png")) and "mouth_close" in sharp and "face" in sharp:
        f, m = sharp["face"], sharp["mouth_close"]
        assert abs(f["per"][0] - m["per"][0]) < 1e-6, "face and mouth sharp copies at different scales"
        trim(os.path.join(parts, "face@head.png"), os.path.join(parts, "mouth_close@head.png"), box, feather,
             f["at"], m["at"], f["per"][0])
    print(f"mouth_close trimmed to {box}; the rest of it is on face; "
          f"{n} px of mouth line painted out of face (frame copy)")


if __name__ == "__main__":
    main()
