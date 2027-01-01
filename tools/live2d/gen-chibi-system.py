#!/usr/bin/env python3
"""Generate the chibi Cubism system (C2) from docs/live2d/chibi-segment-spec.md (C1).

Outputs under guide-service/widget/avatars/tamsin/live2d-chibi/:
  model.cdi3.json, model.physics3.json, model.model3.json,
  expressions/*.exp3.json, *.motion3.json (remapped from the cowboy model),
  chibi-deformers.json, chibi-travel.json

The .moc3 and textures/atlas.png are intentionally NOT generated here: C3 builds
them with the kit once the hands-out split exists. model.model3.json references
them so C3 only has to drop the files in.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COWBOY = ROOT / "guide-service/widget/avatars/tamsin/live2d-cowboy"
OUT = ROOT / "guide-service/widget/avatars/tamsin/live2d-chibi"
W, H = 832, 1248

# (Id, GroupId, Name) -- order is the CDI order. 41 entries.
PARAMS = [
    ("ParamEyeLOpen", "Eyes", "Eye Open L"),
    ("ParamEyeROpen", "Eyes", "Eye Open R"),
    ("ParamEyeLSmile", "", "ParamEyeLSmile"),
    ("ParamEyeRSmile", "", "ParamEyeRSmile"),
    ("ParamMouthOpenY", "Mouth", "Mouth Open"),
    ("ParamMouthForm", "Mouth", "Mouth Form"),
    ("ParamCheek", "", "ParamCheek"),
    ("ParamAngleX", "Head", "Angle X"),
    ("ParamAngleY", "Head", "Angle Y"),
    ("ParamAngleZ", "Head", "Angle Z"),
    ("ParamEyeBallX", "Eyes", "Eyeball X"),
    ("ParamEyeBallY", "Eyes", "Eyeball Y"),
    ("ParamBrowLY", "Eyes", "Brow L Y"),
    ("ParamBrowLForm", "", "ParamBrowLForm"),
    ("ParamBrowRY", "Eyes", "Brow R Y"),
    ("ParamBrowRForm", "", "ParamBrowRForm"),
    ("ParamHairFront", "Physics", "Hair Front"),
    ("ParamHairFront2", "", "ParamHairFront2"),
    ("ParamHairBack", "Physics", "Hair Back"),
    ("ParamHairBack2", "", "ParamHairBack2"),
    ("ParamHairFrontV", "", "ParamHairFrontV"),
    ("ParamHairBackV", "", "ParamHairBackV"),
    ("ParamHoodFin", "Physics", "Hood Fin"),
    ("ParamHoodSideL", "Physics", "Hood Side L"),
    ("ParamHoodSideR", "Physics", "Hood Side R"),
    ("ParamBodyAngleX", "Body", "Body Angle X"),
    ("ParamBodyAngleY", "Body", "Body Angle Y"),
    ("ParamBodyAngleZ", "Body", "Body Angle Z"),
    ("ParamArmLA", "Limbs", "Arm L"),
    ("ParamArmLB", "", "ParamArmLB"),
    ("ParamArmRA", "Limbs", "Arm R"),
    ("ParamArmRB", "", "ParamArmRB"),
    ("ParamLegLX", "Limbs", "Leg L X"),
    ("ParamLegLB", "", "ParamLegLB"),
    ("ParamLegRX", "Limbs", "Leg R X"),
    ("ParamLegRB", "", "ParamLegRB"),
    ("ParamBreath", "Body", "Breath"),
    ("ParamEyeBallForm", "", "ParamEyeBallForm"),
    ("ParamMouthO", "", "ParamMouthO"),
    ("ParamMouthPout", "", "ParamMouthPout"),
    ("ParamCheekPuff", "", "ParamCheekPuff"),
]
assert len(PARAMS) == 41

# C1 section 4 ranges, extended: kit Leg?B knees and chibi LX/RX hips.
RANGES = {
    "ParamEyeLOpen": [0, 1], "ParamEyeROpen": [0, 1],
    "ParamEyeLSmile": [0, 1], "ParamEyeRSmile": [0, 1],
    "ParamEyeBallX": [-1, 1], "ParamEyeBallY": [-1, 1], "ParamEyeBallForm": [-1, 1],
    "ParamBrowLY": [-1, 1], "ParamBrowRY": [-1, 1],
    "ParamBrowLForm": [-1, 1], "ParamBrowRForm": [-1, 1],
    "ParamMouthForm": [-1, 1], "ParamMouthOpenY": [0, 1],
    "ParamMouthO": [0, 1], "ParamMouthPout": [0, 1],
    "ParamCheek": [0, 1], "ParamCheekPuff": [0, 1],
    "ParamAngleX": [-30, 30], "ParamAngleY": [-30, 30], "ParamAngleZ": [-30, 30],
    "ParamBodyAngleX": [-10, 10], "ParamBodyAngleY": [-10, 10], "ParamBodyAngleZ": [-10, 10],
    "ParamBreath": [0, 1],
    "ParamArmLA": [-10, 10], "ParamArmLB": [-10, 10],
    "ParamArmRA": [-10, 10], "ParamArmRB": [-10, 10],
    "ParamLegLX": [-10, 10], "ParamLegLB": [-10, 10],
    "ParamLegRX": [-10, 10], "ParamLegRB": [-10, 10],
    "ParamHairFront": [-1, 1], "ParamHairFront2": [-1, 1],
    "ParamHairBack": [-1, 1], "ParamHairBack2": [-1, 1],
    "ParamHairFrontV": [-1, 1], "ParamHairBackV": [-1, 1],
    "ParamHoodFin": [-1, 1], "ParamHoodSideL": [-1, 1], "ParamHoodSideR": [-1, 1],
}

# Mirrors EXPR in guide-service/widget/live2d-driver.js (same values, so C3's
# .exp3.json files and the driver never drift on sign conventions).
EXPR = {
    "neutral": {},
    "happy": {"ParamEyeLSmile": .65, "ParamEyeRSmile": .65, "ParamMouthForm": .35},
    "joy": {"ParamEyeLSmile": .9, "ParamEyeRSmile": .9, "ParamEyeLOpen": -.18,
            "ParamEyeROpen": -.18, "ParamMouthForm": .55, "ParamAngleZ": -4.8},
    "laugh": {"ParamEyeLSmile": 1, "ParamEyeRSmile": 1, "ParamEyeLOpen": -.65,
              "ParamEyeROpen": -.65, "ParamMouthForm": .55, "ParamAngleY": 3.0},
    "tsundere": {"ParamBrowLY": .3, "ParamBrowRY": -.2, "ParamBrowLForm": -.35,
                 "ParamBrowRForm": .25, "ParamAngleZ": -6.0},
    "smug": {"ParamEyeLOpen": -.2, "ParamEyeROpen": -.2, "ParamEyeLSmile": .3,
             "ParamEyeRSmile": .3, "ParamMouthForm": .5},
    "teasing": {"ParamEyeLOpen": -.15, "ParamEyeROpen": -.15, "ParamMouthForm": .45,
                "ParamAngleX": 6.0},
    "embarrassed": {"ParamCheek": .7, "ParamEyeLOpen": -.25, "ParamEyeROpen": -.25,
                    "ParamBrowLY": .2, "ParamBrowRY": .2, "ParamAngleZ": 6.0},
    "pout": {"ParamMouthPout": .7, "ParamMouthForm": -.6, "ParamBrowLY": -.4,
             "ParamBrowRY": -.4, "ParamAngleY": -2.4},
    "angry": {"ParamBrowLY": -.7, "ParamBrowRY": -.7, "ParamBrowLForm": -.6,
              "ParamBrowRForm": -.6, "ParamMouthForm": -.4, "ParamAngleZ": 7.2},
    "surprised": {"ParamEyeLOpen": .3, "ParamEyeROpen": .3, "ParamBrowLY": .6,
                  "ParamBrowRY": .6, "ParamMouthOpenY": .35, "ParamAngleY": 3.0},
    "thinking": {"ParamBrowLY": .25, "ParamBrowRY": .1, "ParamEyeBallX": .25,
                 "ParamEyeBallY": .2, "ParamAngleX": -4.2},
    "wink": {"ParamEyeLOpen": -1, "ParamEyeROpen": 0, "ParamEyeLSmile": .4,
             "ParamMouthForm": .3},
    "sad": {"ParamBrowLY": .35, "ParamBrowRY": .35, "ParamBrowLForm": .5,
            "ParamBrowRForm": .5, "ParamEyeLOpen": -.2, "ParamEyeROpen": -.2,
            "ParamAngleY": -4.2},
    "sigh": {"ParamEyeLOpen": -.4, "ParamEyeROpen": -.4, "ParamBrowLY": .2,
             "ParamBrowRY": .2, "ParamAngleY": -3.0},
    "whisper": {"ParamEyeLOpen": -.15, "ParamEyeROpen": -.15, "ParamMouthOpenY": .12,
                "ParamAngleZ": -2.4},
}

# (segment, layer, anchor px, deformer, params, source) -- C1 segment table
# (docs/live2d/chibi-segment-spec.md @ HEAD, 49 rows, numeric draw order
# 10-170, ties kept). Draw order is the spec "Order" column, not list
# position; the validator enforces it exactly. C2 additions beyond C1's
# primary params: physics outputs lag the hair/hood drawables, Arm/leg
# keyforms deform the whole-arm/leg drawables (C1 invented no bend
# segments: these are secondary deformation on the same drawable), and
# ParamEyeBallForm reshapes both irises.
SEGMENTS = [
    ("hood-back", "hood_back", (415, 340), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBodyAngleX", "ParamBodyAngleZ", "ParamHoodSideL", "ParamHoodSideR"], "hands-out-s91001.png"),
    ("hood-face-shell", "hood_face_shell", (410, 260), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHoodSideL", "ParamHoodSideR"], "hands-out-s91001.png"),
    ("hood-fin", "hood_fin", (694, 365), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHoodFin"], "hands-out-s91001.png"),
    ("hood-eye-viewer-left", "hood_eye_viewer_left", (184, 254), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("hood-eye-viewer-right", "hood_eye_viewer_right", (505, 174), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("hood-teeth", "hood_teeth", (411, 224), "hood", ["ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("goggles-band", "goggles_band", (415, 302), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("hair-back", "hair_back", (421, 410), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBreath", "ParamHairBack", "ParamHairBack2", "ParamHairBackV"], "hands-out-s91001.png"),
    ("hair-front", "hair_front", (416, 353), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHairFront", "ParamHairFront2", "ParamHairFrontV"], "hands-out-s91001.png"),
    ("hair-side-character-left", "hair_side_L", (548, 446), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHairBack", "ParamHairBack2"], "hands-out-s91001.png"),
    ("hair-side-character-right", "hair_side_R", (276, 450), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHairBack", "ParamHairBack2"], "hands-out-s91001.png"),
    ("hair-pink-underlayer", "hair_pink_underlayer", (299, 456), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamHairBack", "ParamHairBack2"], "hands-out-s91001.png"),
    ("face-base", "face", (416, 421), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("eye-white-character-left", "eye_white_L", (491, 405), "head", ["ParamEyeLOpen", "ParamEyeLSmile", "ParamEyeBallX", "ParamEyeBallY"], "hands-out-s91001.png"),
    ("eye-iris-character-left", "iris_L", (490, 408), "head", ["ParamEyeLOpen", "ParamEyeLSmile", "ParamEyeBallX", "ParamEyeBallY", "ParamEyeBallForm"], "hands-out-s91001.png"),
    ("eye-lid-character-left", "eyelash_L", (491, 389), "head", ["ParamEyeLOpen", "ParamEyeLSmile"], "hands-out-s91001.png"),
    ("eye-white-character-right", "eye_white_R", (329, 411), "head", ["ParamEyeROpen", "ParamEyeRSmile", "ParamEyeBallX", "ParamEyeBallY"], "hands-out-s91001.png"),
    ("eye-iris-character-right", "iris_R", (331, 414), "head", ["ParamEyeROpen", "ParamEyeRSmile", "ParamEyeBallX", "ParamEyeBallY", "ParamEyeBallForm"], "hands-out-s91001.png"),
    ("eye-lid-character-right", "eyelash_R", (330, 394), "head", ["ParamEyeROpen", "ParamEyeRSmile"], "hands-out-s91001.png"),
    ("brow-character-left", "eyebrow_L", (493, 372), "head", ["ParamBrowLY", "ParamBrowLForm"], "hands-out-s91001.png"),
    ("brow-character-right", "eyebrow_R", (326, 380), "head", ["ParamBrowRY", "ParamBrowRForm"], "hands-out-s91001.png"),
    ("cheek-blush-tears", "cheek", (416, 449), "head", ["ParamCheek", "ParamCheekPuff", "ParamAngleX", "ParamAngleY", "ParamAngleZ"], "hands-out-s91001.png"),
    ("mouth-closed", "mouth", (414, 475), "head", ["ParamMouthForm", "ParamMouthOpenY"], "hands-out-s91001.png"),
    ("mouth-A", "mouth_open", (414, 475), "head", ["ParamMouthOpenY", "ParamMouthForm"], "hands-out-s91001.png"),
    ("mouth-I", "mouth_open", (414, 475), "head", ["ParamMouthOpenY", "ParamMouthForm"], "hands-out-s91001.png"),
    ("mouth-U", "mouth_open", (414, 475), "head", ["ParamMouthOpenY", "ParamMouthForm", "ParamMouthO"], "hands-out-s91001.png"),
    ("mouth-E", "mouth_open", (414, 475), "head", ["ParamMouthOpenY", "ParamMouthForm"], "hands-out-s91001.png"),
    ("mouth-O", "mouth_oh", (414, 475), "head", ["ParamMouthOpenY", "ParamMouthForm", "ParamMouthO"], "hands-out-s91001.png"),
    ("mouth-pout", "mouth_pout", (414, 475), "head", ["ParamMouthPout", "ParamMouthForm"], "hands-out-s91001.png"),
    ("neck", "neck", (414, 535), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBreath"], "hands-out-s91001.png"),
    ("chest", "chest", (416, 606), "body", ["ParamBreath", "ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ"], "hands-out-s91001.png"),
    ("necklace", "necklace", (414, 549), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBreath"], "hands-out-s91001.png"),
    ("hoodie-torso", "topwear", (417, 704), "body", ["ParamBreath", "ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ"], "hands-out-s91001.png"),
    ("hoodie-pocket", "hoodie_pocket_front", (416, 758), "body", ["ParamBreath", "ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ"], "hands-out-s91001.png"),
    ("hoodie-drawstrings", "drawstrings", (416, 651), "body", ["ParamBreath", "ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ"], "hands-out-s91001.png"),
    ("sleeve-character-right", "arm_R_upper", (229, 753), "arm_R", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamBreath", "ParamArmRA", "ParamArmRB"], "hands-out-s91001.png"),
    ("arm-character-right-hand", "hand_R", (207, 875), "arm_R", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamArmRB"], "hands-out-s91001.png"),
    ("sleeve-character-left", "arm_L_upper", (602, 752), "arm_L", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamBreath", "ParamArmLA", "ParamArmLB"], "hands-out-s91001.png"),
    ("arm-character-left-hand", "hand_L", (624, 875), "arm_L", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamArmLB"], "hands-out-s91001.png"),
    ("arm-variant-pocketed-default", "arm_variant_pocketed", (416, 813), "body", ["ParamBodyAngleX", "ParamBodyAngleZ"], "neutral-s90001.png"),
    ("arm-variant-hands-out", "arm_variant_hands_out", (416, 815), "body", ["ParamBodyAngleX", "ParamBodyAngleZ"], "hands-out-s91001.png"),
    ("arm-variant-thinking-chin-hand", "arm_variant_thinking", (416, 472), "head", ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamEyeBallX", "ParamEyeBallY", "ParamBrowLY", "ParamBrowRY"], "thinking-s90009.png"),
    ("cargo-shorts", "legwear", (416, 957), "body", ["ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ", "ParamLegLX", "ParamLegRX"], "hands-out-s91001.png"),
    ("cargo-pocket-character-right", "cargo_pocket_R", (269, 965), "body", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegRX"], "hands-out-s91001.png"),
    ("cargo-pocket-character-left", "cargo_pocket_L", (557, 965), "body", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegLX"], "hands-out-s91001.png"),
    ("sock-character-right", "legwear_sock_R", (290, 1080), "leg_R", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegRX", "ParamLegRB"], "hands-out-s91001.png"),
    ("sock-character-left", "legwear_sock_L", (548, 1080), "leg_L", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegLX", "ParamLegLB"], "hands-out-s91001.png"),
    ("shoe-character-right", "footwear_R", (290, 1159), "leg_R", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegRX", "ParamLegRB"], "hands-out-s91001.png"),
    ("shoe-character-left", "footwear_L", (552, 1158), "leg_L", ["ParamBodyAngleX", "ParamBodyAngleZ", "ParamLegLX", "ParamLegLB"], "hands-out-s91001.png"),
]

# C1 draw order (spec "Order" column); ties are distinct L/R or mouth
# variants sharing one order slot -- the validator checks this mapping.
DRAW_ORDER = {
    "hood-back": 10, "hood-face-shell": 20, "hood-fin": 30, "hood-eye-viewer-left": 31,
    "hood-eye-viewer-right": 32, "hood-teeth": 33, "goggles-band": 40, "hair-back": 45,
    "hair-front": 60, "hair-side-character-left": 61, "hair-side-character-right": 62,
    "hair-pink-underlayer": 63, "face-base": 70,
    "eye-white-character-left": 80, "eye-iris-character-left": 81, "eye-lid-character-left": 82,
    "eye-white-character-right": 80, "eye-iris-character-right": 81, "eye-lid-character-right": 82,
    "brow-character-left": 85, "brow-character-right": 85, "cheek-blush-tears": 88,
    "mouth-closed": 90, "mouth-A": 91, "mouth-I": 92, "mouth-U": 93, "mouth-E": 94,
    "mouth-O": 95, "mouth-pout": 96, "neck": 100, "chest": 105, "necklace": 110,
    "hoodie-torso": 120, "hoodie-pocket": 125, "hoodie-drawstrings": 130,
    "sleeve-character-right": 140, "arm-character-right-hand": 145, "sleeve-character-left": 140,
    "arm-character-left-hand": 145, "arm-variant-pocketed-default": 146, "arm-variant-hands-out": 146,
    "arm-variant-thinking-chin-hand": 147, "cargo-shorts": 150,
    "cargo-pocket-character-right": 155, "cargo-pocket-character-left": 155,
    "sock-character-right": 160, "sock-character-left": 160,
    "shoe-character-right": 170, "shoe-character-left": 170,
}
assert len(DRAW_ORDER) == len(SEGMENTS) == 49

def rig_xy(px):
    return [round(px[0] / W, 6), round(1 - px[1] / H, 6)]

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")

def vert(y, mobility, delay, accel):
    return [{"Position": {"X": 0.0, "Y": 0.0}, "Mobility": 1.0, "Delay": 1.0, "Acceleration": 1.0, "Radius": 0.0},
            {"Position": {"X": 0.0, "Y": y}, "Mobility": mobility, "Delay": delay, "Acceleration": accel, "Radius": y}]

def setting(n, output, inputs, vertices, scale):
    return {"Id": f"PhysicsSetting{n}", "Input": inputs, "Output": [
        {"Destination": {"Target": "Parameter", "Id": output}, "VertexIndex": 1,
         "Scale": scale, "Weight": 100.0, "Type": "Angle", "Reflect": False}],
        "Vertices": vertices,
        "Normalization": {"Position": {"Minimum": -10.0, "Default": 0.0, "Maximum": 10.0},
                          "Angle": {"Minimum": -10.0, "Default": 0.0, "Maximum": 10.0}}}

def inp(pid, weight, kind, reflect=False):
    return {"Source": {"Target": "Parameter", "Id": pid}, "Weight": weight, "Type": kind, "Reflect": reflect}

# Hair chains copied from the cowboy physics (same 2-vertex chains, chibi
# inputs below differ only in that hood settings are added).
HAIR = [
    ("ParamHairFront", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                        inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(10.836, 0.9, 0.7784, 1.5856236786469344), 1.52),
    ("ParamHairFront2", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                         inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(14.364, 0.9, 0.9016, 1.1961722488038276), 1.52),
    ("ParamHairBack", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                       inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(17.544, 0.94, 1.0, 1.0), 2.06),
    ("ParamHairBack2", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                        inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(23.256, 0.94, 1.0, 1.0), 2.06),
    ("ParamHairFrontV", [inp("ParamAngleY", 60, "Angle"), inp("ParamBodyAngleY", 40, "Angle")],
     vert(12.6, 0.9, 0.84, 1.3636363636363635), 1.52),
    ("ParamHairBackV", [inp("ParamAngleY", 60, "Angle"), inp("ParamBodyAngleY", 40, "Angle")],
     vert(20.4, 0.94, 1.0, 1.0), 2.06),
]
HOOD = [
    ("ParamHoodFin", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                      inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(12.0, 0.85, 0.9, 1.3), 1.35),
    ("ParamHoodSideL", [inp("ParamAngleX", 60, "X"), inp("ParamAngleZ", 60, "Angle"),
                        inp("ParamBodyAngleX", 40, "X"), inp("ParamBodyAngleZ", 40, "Angle")],
     vert(10.0, 0.9, 1.0, 1.2), 1.0),
    ("ParamHoodSideR", [inp("ParamAngleX", 60, "X", True), inp("ParamAngleZ", 60, "Angle", True),
                        inp("ParamBodyAngleX", 40, "X", True), inp("ParamBodyAngleZ", 40, "Angle", True)],
     vert(10.0, 0.9, 1.0, 1.2), 1.0),
]

MOTION_SCALE = {
    "ParamAngleX": 0.6, "ParamAngleY": 0.6, "ParamAngleZ": 0.6,
    "ParamBodyAngleX": 0.7, "ParamBodyAngleY": 0.7, "ParamBodyAngleZ": 0.7,
    "ParamMouthOpenY": 0.75, "ParamBreath": 1.0,
}
MOTION_GROUPS = ["Idle", "Smile", "Surprise", "Sad", "Angry", "Shy", "Head_yaw",
                 "Head_pitch", "Head_roll", "Head_shake", "Body_sway", "Body_bow",
                 "Arms_raise", "Arms_swing", "Talk", "Smirk", "Cheek", "Look",
                 "Blink", "Brows", "Brow_form", "Sweep", "Happy", "Awkward",
                 "TapHead", "TapBody"]
# cowboy model3.json motion group -> file (same names, remapped values)
COWBOY_GROUPS = json.load(open(COWBOY / "model.model3.json"))["FileReferences"]["Motions"]

def remap_motion(data):
    # Drop curves for params the chibi CDI does not carry (ParamFx* marks);
    # C3 re-adds FX only if it re-enables them in chibi-travel.json.
    data["Curves"] = [c for c in data.get("Curves", []) if c.get("Id") in RANGES]
    for curve in data.get("Curves", []):
        f = MOTION_SCALE.get(curve.get("Id"), 1.0)
        if f != 1.0:
            # Segments: [t0, v0], then per segment [type, ...]: Linear/Stepped
            # [type, t, v], Bezier [1, c1t, c1v, c2t, c2v, t, v]. Scale only
            # the value slots (v0, c1v, c2v, v), never times or type ids.
            seg = list(curve["Segments"])
            seg[1] *= f
            i = 2
            while i < len(seg):
                if seg[i] == 1:
                    seg[i + 2] *= f; seg[i + 4] *= f; seg[i + 6] *= f; i += 7
                else:
                    seg[i + 2] *= f; i += 3
            curve["Segments"] = seg
    return data

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    # CDI
    dump(OUT / "model.cdi3.json", {"Version": 3, "Parameters": [
        {"Id": i, "GroupId": g, "Name": n} for i, g, n in PARAMS]})
    # Physics: 6 hair + 3 hood settings, 2 vertices each.
    settings = []
    for n, (out_id, inputs, vertices, scale) in enumerate(HAIR + HOOD, 1):
        settings.append(setting(n, out_id, inputs, vertices, scale))
    dump(OUT / "model.physics3.json", {
        "Version": 3,
        "Meta": {"PhysicsSettingCount": len(settings),
                 "TotalInputCount": sum(len(s["Input"]) for s in settings),
                 "TotalOutputCount": len(settings),
                 "VertexCount": sum(len(s["Vertices"]) for s in settings),
                 "EffectiveForces": {"Gravity": {"X": 0.0, "Y": -1.0}, "Wind": {"X": 0.0, "Y": 0.0}},
                 "PhysicsDictionary": [{"Id": s["Id"], "Name": s["Output"][0]["Destination"]["Id"]} for s in settings]},
        "PhysicsSettings": settings})
    # Expressions from EXPR (Open -> Multiply 1+v, else Add).
    (OUT / "expressions").mkdir()
    for name, vals in EXPR.items():
        params = []
        for k, v in vals.items():
            if k in ("ParamEyeLOpen", "ParamEyeROpen"):
                params.append({"Id": k, "Value": round(max(0.0, min(1.0, 1 + v)), 4), "Blend": "Multiply"})
            else:
                params.append({"Id": k, "Value": v, "Blend": "Add"})
        dump(OUT / f"expressions/{name}.exp3.json",
             {"Type": "Live2D Expression", "FadeInTime": 0.4, "FadeOutTime": 0.5, "Parameters": params})
    # Motions remapped from cowboy.
    motions = {}
    for group in MOTION_GROUPS:
        src = COWBOY_GROUPS[group][0]["File"]
        data = remap_motion(json.load(open(COWBOY / src)))
        dump(OUT / src, data)
        motions[group] = [{"File": src}]
    dump(OUT / "model.model3.json", {
        "Version": 3,
        "FileReferences": {"Moc": "model.moc3", "Textures": ["textures/atlas.png"],
                           "Physics": "model.physics3.json", "DisplayInfo": "model.cdi3.json",
                           "Motions": motions,
                           "Expressions": [{"Name": n, "File": f"expressions/{n}.exp3.json"} for n in EXPR]},
        "Groups": [{"Target": "Parameter", "Name": "EyeBlink", "Ids": ["ParamEyeLOpen", "ParamEyeROpen"]},
                   {"Target": "Parameter", "Name": "LipSync", "Ids": ["ParamMouthOpenY"]}],
        "HitAreas": [{"Id": "10_face_base", "Name": "Head"}, {"Id": "20_hoodie_body", "Name": "Body"},
                     {"Id": "30_hand_L", "Name": "HandL"}, {"Id": "31_hand_R", "Name": "HandR"}],
    })
    # Deformers: C1 segments in draw order, pivots in rig units.
    dump(OUT / "chibi-deformers.json", {
        "canvas_px": [W, H], "coordinate_system": "kit rig units: x = px/832, y = 1 - py/1248",
        "deformers": [
            {"id": "body", "type": "warp", "grid": [60, 12], "box": [-0.25, -0.25, 1.5, 1.5],
             "note": "kit BODY_BOX/BODY_GRID unchanged; all points take the same body move"},
            {"id": "head", "type": "warp", "grid": [16, 8],
             "pivot_rig": rig_xy((405, 447)), "note": "pivot at face anchor; chin falloff uses back_hair anchor (404,482) as provisional chin proxy"},
            {"id": "hood", "type": "warp", "grid": [12, 6],
             "pivot_rig": rig_xy((415, 340)), "note": "new: hood-back anchor (415,340) pivot; shell/fin/teeth/eyes deform as one mass, then hood physics outputs lag it"},
            {"id": "arm_L", "type": "chain", "pivot_rig": rig_xy((602, 752)), "note": "sleeve anchor (602,752) provisional; shoulder/elbow from split mesh"},
            {"id": "arm_R", "type": "chain", "pivot_rig": rig_xy((229, 753)), "note": "sleeve anchor (229,753) provisional; shoulder/elbow from split mesh"},
            {"id": "leg_L", "type": "chain", "pivot_rig": rig_xy((548, 1080)), "note": "sock anchor (548,1080) provisional; hip/knee from split mesh"},
            {"id": "leg_R", "type": "chain", "pivot_rig": rig_xy((290, 1080)), "note": "sock anchor (290,1080) provisional; hip/knee from split mesh"},
        ],
        "segments": [{"id": sid, "layer": layer, "anchor_px": list(px), "anchor_rig": rig_xy(px),
                      "deformer": deformer, "params": params, "source": src,
                      "draw_order": DRAW_ORDER[sid]} for (sid, layer, px, deformer, params, src) in SEGMENTS],
    })
    # Travel: C3 rig constants (units: face width / picture height, per full param swing).
    dump(OUT / "chibi-travel.json", {
        "note": "keyform counts and full-swing travel for C3; scale vs kit cowboy values in docs/live2d/chibi-cubism-system.md",
        "params": {
            "ParamAngleX": {"keyforms": [-30, -20, -10, 0, 10, 20, 30], "feature_slide_face_width": {"eye": 0.045, "brow": 0.045, "nose": 0.05, "mouth": 0.037, "goggles": 0.045, "hood": 0.02}},
            "ParamAngleY": {"keyforms": [-30, -20, -10, 0, 10, 20, 30], "nod_face_height": {"up": 0.018, "down": 0.026}},
            "ParamAngleZ": {"keyforms": [-30, -20, -10, 0, 10, 20, 30], "roll_degrees": 12.0},
            "ParamBodyAngleX": {"keyforms": [-10, -5, 0, 5, 10], "sway_picture_height": 0.018},
            "ParamBodyAngleY": {"keyforms": [-10, -5, 0, 5, 10], "rise_picture_height": 0.005, "dip_picture_height": 0.01},
            "ParamBodyAngleZ": {"keyforms": [-10, -5, 0, 5, 10], "lean_degrees": 4.0},
            "ParamBreath": {"keyforms": [0, 0.5, 1], "rise_picture_height": 0.003},
            "ParamArmLA": {"keyforms": [-10, -5, 0, 2.5, 5, 7.5, 10], "shoulder_degrees": {"out": 18.0, "in": 6.0}},
            "ParamArmRA": {"keyforms": [-10, -5, 0, 2.5, 5, 7.5, 10], "shoulder_degrees": {"out": 18.0, "in": 6.0}},
            "ParamArmLB": {"keyforms": [-10, -8, -6, -4, -2, -0.5, 0, 2, 4, 6, 8, 10], "elbow_degrees": {"out": 45.0, "in": 55.0}},
            "ParamArmRB": {"keyforms": [-10, -8, -6, -4, -2, -0.5, 0, 2, 4, 6, 8, 10], "elbow_degrees": {"out": 45.0, "in": 55.0}},
            "ParamLegLX": {"keyforms": [-10, -5, 0, 5, 10], "hip_slide_picture_height": 0.012},
            "ParamLegRX": {"keyforms": [-10, -5, 0, 5, 10], "hip_slide_picture_height": 0.012},
            "ParamLegLB": {"keyforms": [-10, -5, 0, 5, 10], "knee_picture_height": {"in": 0.022, "out": 0.014}},
            "ParamLegRB": {"keyforms": [-10, -5, 0, 5, 10], "knee_picture_height": {"in": 0.022, "out": 0.014}},
            "ParamEyeLOpen": {"keyforms": [0, 0.5, 1]}, "ParamEyeROpen": {"keyforms": [0, 0.5, 1]},
            "ParamEyeLSmile": {"keyforms": [0, 1]}, "ParamEyeRSmile": {"keyforms": [0, 1]},
            "ParamEyeBallX": {"keyforms": [-1, 0, 1]}, "ParamEyeBallY": {"keyforms": [-1, 0, 1]},
            "ParamEyeBallForm": {"keyforms": [-1, 1]},
            "ParamBrowLY": {"keyforms": [-1, 0, 1]}, "ParamBrowRY": {"keyforms": [-1, 0, 1]},
            "ParamBrowLForm": {"keyforms": [-1, 0, 1]}, "ParamBrowRForm": {"keyforms": [-1, 0, 1]},
            "ParamMouthOpenY": {"keyforms": [0, 0.5, 1], "mouth_height_scale": 0.55},
            "ParamMouthForm": {"keyforms": [-1, 0, 1]}, "ParamMouthO": {"keyforms": [0, 1]},
            "ParamMouthPout": {"keyforms": [0, 1]}, "ParamCheek": {"keyforms": [0, 1]},
            "ParamCheekPuff": {"keyforms": [0, 1], "puff_face_width": 0.025},
            "ParamHairFront": {"keyforms": [-1, 0, 1]}, "ParamHairFront2": {"keyforms": [-1, 0, 1]},
            "ParamHairBack": {"keyforms": [-1, 0, 1]}, "ParamHairBack2": {"keyforms": [-1, 0, 1]},
            "ParamHairFrontV": {"keyforms": [-1, 0, 1]}, "ParamHairBackV": {"keyforms": [-1, 0, 1]},
            "ParamHoodFin": {"keyforms": [-1, 0, 1]}, "ParamHoodSideL": {"keyforms": [-1, 0, 1]},
            "ParamHoodSideR": {"keyforms": [-1, 0, 1]},
        },
    })
    print(f"generated {OUT}")

if __name__ == "__main__":
    main()