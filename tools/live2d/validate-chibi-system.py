#!/usr/bin/env python3
"""Validate the C2 chibi system against C1 + the driver.

Checks: every C1 segment appears once in draw order with an anchor in-canvas,
a deformer, and params in the CDI; CDI ids == RANGES ids in gen-chibi-system;
physics is closed (outputs in CDI, inputs in CDI, Meta counts match);
model3 refs all exist except the two C3 deliverables (model.moc3,
textures/atlas.png); motion curve values stay in range; expressions reference
only CDI ids; no skirt/Acc/Fx params anywhere.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "guide-service/widget/avatars/tamsin/live2d-chibi"
SPEC = ROOT / "docs/live2d/chibi-segment-spec.md"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util
spec_mod = importlib.util.spec_from_file_location("gen", Path(__file__).with_name("gen-chibi-system.py"))
gen = importlib.util.module_from_spec(spec_mod)
spec_mod.loader.exec_module(gen)

def load(p):
    return json.loads(Path(p).read_text())

def main():
    errors = []
    def check(cond, msg):
        if not cond:
            errors.append(msg)

    cdi = load(OUT / "model.cdi3.json")
    ids = [p["Id"] for p in cdi["Parameters"]]
    check(len(ids) == len(set(ids)), "CDI ids duplicated")
    check(ids == [i for i, _, _ in gen.PARAMS], "CDI order != gen.PARAMS")
    check(set(ids) == set(gen.RANGES), f"CDI != RANGES: {set(ids) ^ set(gen.RANGES)}")
    for bad in ("ParamSkirtL", "ParamSkirtC", "ParamSkirtR", "ParamSkirtT1", "ParamAcc0", "ParamFxSweat"):
        check(bad not in ids, f"unexpected param {bad} in chibi CDI")

    deformers = load(OUT / "chibi-deformers.json")
    segs = deformers["segments"]
    # Every C1 row: parse the spec table (segment, anchor, params, order).
    spec_rows = {}
    for line in SPEC.read_text().splitlines():
        m = re.match(r"\| `([^`]+)` \| (.*?) \| \((\d+), (\d+)\) \([^)]*\) \| ([^|]+) \| (\d+) \|", line)
        if m:
            spec_rows[m.group(1)] = ((int(m.group(3)), int(m.group(4))),
                                     [x.strip().strip("`") for x in m.group(5).split(",")], int(m.group(6)))
    check(len(spec_rows) == 49, f"expected 49 C1 rows, parsed {len(spec_rows)}")
    by_name = {}
    for s in segs:
        check(0 <= s["anchor_px"][0] < 832 and 0 <= s["anchor_px"][1] < 1248, f"{s['id']} anchor out of canvas")
        check(s["anchor_rig"] == gen.rig_xy(s["anchor_px"]), f"{s['id']} rig anchor mismatch")
        check(all(p in ids for p in s["params"]), f"{s['id']} params not in CDI: {s['params']}")
        check(s["deformer"] in {d["id"] for d in deformers["deformers"]}, f"{s['id']} unknown deformer")
        row = spec_rows.get(s["id"])
        check(row is not None, f"{s['id']} not in C1 table")
        if row:
            check(tuple(s["anchor_px"]) == row[0], f"{s['id']} anchor != C1 {row[0]}")
            check(s["draw_order"] == row[2], f"{s['id']} draw_order {s['draw_order']} != C1 {row[2]}")
            check(all(p in s["params"] for p in row[1]), f"{s['id']} missing C1 primary params {row[1]}")
        by_name[s["id"]] = s
    check(len(segs) == 49, f"expected 49 segments, got {len(segs)}")
    check({s["id"] for s in segs} == set(spec_rows), "segment ids != C1 rows")
    # Spot anchors from C1.
    for name, px in (("face-base", (416, 421)), ("eye-white-character-left", (491, 405)),
                     ("mouth-closed", (414, 475)), ("arm-character-left-hand", (624, 875))):
        check(name in spec_rows and spec_rows[name][0] == px, f"C1 anchor {name} != {px}")
    check(by_name["hoodie-pocket"]["params"] == ["ParamBreath", "ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ"], "pocket must stay body-only")
    check("ParamEyeBallForm" in by_name["eye-iris-character-left"]["params"], "iris L needs ParamEyeBallForm")
    # Draw-order invariants from the C1 Order column.
    order = {s["id"]: s["draw_order"] for s in segs}
    check(order["hood-back"] < order["hood-fin"] < order["face-base"], "hood over hair-back, face over hood")
    check(order["hair-front"] < order["face-base"], "hair-front under face (C1 order 60 < 70)")
    check(order["sleeve-character-left"] > order["hoodie-torso"], "sleeves over torso")
    check(order["shoe-character-left"] > order["cargo-shorts"], "shoes over shorts")

    phys = load(OUT / "model.physics3.json")
    outs = [o["Destination"]["Id"] for s in phys["PhysicsSettings"] for o in s["Output"]]
    check(len(phys["PhysicsSettings"]) == 9, "expected 9 physics settings")
    check(set(outs) == {"ParamHairFront", "ParamHairFront2", "ParamHairBack", "ParamHairBack2",
                        "ParamHairFrontV", "ParamHairBackV", "ParamHoodFin", "ParamHoodSideL", "ParamHoodSideR"},
          f"physics outputs wrong: {outs}")
    check(all(i["Source"]["Id"] in ids for s in phys["PhysicsSettings"] for i in s["Input"]), "physics input not in CDI")
    check(phys["Meta"]["PhysicsSettingCount"] == len(phys["PhysicsSettings"]), "Meta setting count")
    check(phys["Meta"]["TotalInputCount"] == sum(len(s["Input"]) for s in phys["PhysicsSettings"]), "Meta input count")
    check(phys["Meta"]["TotalOutputCount"] == len(outs), "Meta output count")
    check(phys["Meta"]["VertexCount"] == sum(len(s["Vertices"]) for s in phys["PhysicsSettings"]), "Meta vertex count")
    check(all(len(s["Vertices"]) == 2 and s["Output"][0]["VertexIndex"] == 1 for s in phys["PhysicsSettings"]), "every setting must be a 2-vertex chain")
    check(all(-1 <= 0 <= 1 for _ in []), "placeholder")

    model = load(OUT / "model.model3.json")
    fr = model["FileReferences"]
    check(fr["Moc"] == "model.moc3" and fr["Textures"] == ["textures/atlas.png"], "model3 moc/textures")
    for key, p in (("Physics", fr["Physics"]), ("DisplayInfo", fr["DisplayInfo"])):
        check((OUT / p).exists(), f"{key} {p} missing")
    check(not (OUT / "model.moc3").exists(), "model.moc3 should be a C3 deliverable, not generated in C2")
    check(set(fr["Motions"]) == set(gen.MOTION_GROUPS), "motion groups mismatch")
    check(set(e["Name"] for e in fr["Expressions"]) == set(gen.EXPR), "expression names mismatch")
    for e in fr["Expressions"]:
        check((OUT / e["File"]).exists(), f"expression file {e['File']} missing")
    for g, entries in fr["Motions"].items():
        check((OUT / entries[0]["File"]).exists(), f"motion file {entries[0]['File']} missing")

    for path in sorted((OUT / "expressions").glob("*.exp3.json")):
        d = load(path)
        check(d["Type"] == "Live2D Expression" and d["FadeInTime"] == 0.4 and d["FadeOutTime"] == 0.5, f"{path.name} header")
        for p in d["Parameters"]:
            check(p["Id"] in ids, f"{path.name}: {p['Id']} not in CDI")
            check(p["Blend"] in ("Add", "Multiply"), f"{path.name}: bad Blend")
            lo, hi = gen.RANGES[p["Id"]]
            check(lo <= p["Value"] <= hi, f"{path.name}: {p['Id']}={p['Value']} outside {lo}..{hi}")

    for path in sorted(OUT.glob("*.motion3.json")):
        d = load(path)
        check(d.get("Version") == 3 and "Curves" in d, f"{path.name} header")
        for curve in d["Curves"]:
            check(curve["Id"] in ids, f"{path.name}: {curve['Id']} not in CDI")
            lo, hi = gen.RANGES[curve["Id"]]
            vals = [curve["Segments"][1]]
            i = 2
            while i < len(curve["Segments"]):
                if curve["Segments"][i] == 1:
                    vals += [curve["Segments"][i + 2], curve["Segments"][i + 4], curve["Segments"][i + 6]]; i += 7
                else:
                    vals.append(curve["Segments"][i + 2]); i += 3
            check(all(lo <= v <= hi for v in vals), f"{path.name}: {curve['Id']} value outside {lo}..{hi} ({vals})")

    driver = (ROOT / "guide-service/widget/live2d-driver.js").read_text()
    # Driver RANGES must cover the whole CDI (arm/leg/hood/hair/Fx-less set);
    # physics outputs are written by physics after the driver, but they must
    # still be clampable via setParam()/params().
    for k in gen.RANGES:
        check(f"{k}:" in driver or f'"{k}"' in driver, f"driver RANGES missing {k}")
    check("ParamHandL" not in driver and "ParamHandR" not in driver, "no ParamHandL/R in CDI (hands follow Arm?B)")

    if errors:
        print(f"FAIL ({len(errors)}):")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK: {len(ids)} CDI params, {len(segs)} segments, {len(phys['PhysicsSettings'])} physics settings, "
          f"{len(fr['Expressions'])} expressions, {len(fr['Motions'])} motion groups")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())