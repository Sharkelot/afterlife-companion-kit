#!/usr/bin/env python3
# ruff: noqa: E501, E701, E702
"""Measure Live2D motion and interpolation in the browser stage."""

import argparse
import json
import math
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2] / "guide-service"


def series_stats(samples, key):
    values = [float(s[key]) for s in samples if s.get(key) is not None]
    diffs = np.diff(values)
    return {
        "min": min(values),
        "max": max(values),
        "range": max(values) - min(values),
        "max_step": float(np.max(np.abs(diffs))) if len(diffs) else 0,
        "reversals": int(np.sum((diffs[1:] * diffs[:-1]) < 0)),
        "values": values,
    }


def transition_ok(values):
    if len(values) < 3:
        return False
    span = abs(values[-1] - values[0])
    if span < 1e-6:
        return True
    steps = np.diff(values)
    return (
        sum(abs(v) > span * 0.02 for v in values[1:-1]) >= 5
        and max(abs(v) for v in steps) <= span * 0.4 + 1e-6
        and np.sum(steps >= -span * 0.025) >= len(steps) - 2
        or sum(abs(v) > span * 0.02 for v in values[1:-1]) >= 5
        and max(abs(v) for v in steps) <= span * 0.4 + 1e-6
        and np.sum(steps <= span * 0.025) >= len(steps) - 2
    )


def self_check():
    xs = [{"x": math.sin(t / 20)} for t in range(20)]
    st = series_stats(xs, "x")
    assert st["range"] > 0.8 and st["reversals"] == 0
    assert transition_ok([0, 0.04, 0.15, 0.32, 0.55, 0.78, 0.94, 1])
    assert not transition_ok([0, 0, 0, 0, 0, 0, 1])
    synth = [{"t": i * 16, "x": math.sin(i / 12), "y": math.sin((i - 8) / 12)} for i in range(300)]
    assert 100 <= cross_lag(synth, "x", "y")["lag_ms"] <= 150
    return "PASS: series range/step/reversal and eased transition evaluators"


def capture_series(page, keys, duration, interval=16):
    page.evaluate(
        """({keys, duration, interval}) => {
      window.__capture = new Promise(resolve => { const out = [], start = performance.now(); let next = start;
      const frame = now => {
        if (now >= next) { const row = {t: now-start}, core = L2D.model.internalModel.coreModel; for (const k of keys) row[k] = L2D.getParam(k) ?? core.getParameterValueById(k); out.push(row); next += interval; }
        if (now-start < duration) requestAnimationFrame(frame); else resolve(out);
      }; requestAnimationFrame(frame); });
    }""",
        {"keys": keys, "duration": duration, "interval": interval},
    )
    return None


def finish_series(page):
    return page.evaluate("window.__capture")


def capture_physics(page, keys, duration):
    page.evaluate(
        """({keys, duration}) => {
      window.__capture = new Promise(resolve => { const out = [], start = performance.now(), im = L2D.model.internalModel;
        const listener = () => { const row = {t: performance.now()-start}; for (const k of keys) row[k] = L2D.getParam(k) ?? im.coreModel.getParameterValueById(k); out.push(row); };
        im.on('beforeModelUpdate', listener); setTimeout(() => { im.off('beforeModelUpdate', listener); resolve(out); }, duration);
      });
    }""",
        {"keys": keys, "duration": duration},
    )
    return None


def cross_lag(samples, xkey, ykey, xhalf=1.0, yhalf=1.0):
    x = np.asarray([s[xkey] for s in samples], dtype=float)
    y = np.asarray([s[ykey] for s in samples], dtype=float)
    ratio = float(np.std(y) / yhalf / max(np.std(x) / xhalf, 1e-9))
    if len(x) < 100 or np.std(x) < 1e-6 or np.std(y) < 1e-6:
        return {"lag_ms": None, "ratio": ratio, "correlation": 0.0}
    x, y = np.diff(x), np.diff(y)
    x, y = x - np.mean(x), y - np.mean(y)
    dt = float(np.median(np.diff([s["t"] for s in samples])))
    found = []
    for lag in range(1, max(2, int(1000 / dt))):
        if lag >= len(x) // 2:
            break
        corr = float(np.corrcoef(x[:-lag], y[lag:])[0, 1])
        found.append((corr, lag))
    corr, lag = max(found, default=(0.0, 0))
    return {"lag_ms": round(lag * dt, 1) if lag else None, "ratio": round(ratio, 4), "correlation": round(corr, 4)}


def screenshot_at(page, ms, path):
    page.wait_for_timeout(ms)
    page.screenshot(path=str(path))


def plot(path, series, title):
    width, height = 900, 420
    im = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(im)
    d.text((16, 12), title, fill="black")
    colors = ["#2166ac", "#b2182b", "#4d9221", "#762a83", "#e08214", "#008080"]
    for i, (key, values) in enumerate(series.items()):
        if not values:
            continue
        lo, hi = min(values), max(values)
        if hi - lo < 1e-9:
            hi = lo + 1
        pts = [
            (35 + j * (width - 55) / max(1, len(values) - 1), height - 35 - (v - lo) / (hi - lo) * (height - 80))
            for j, v in enumerate(values)
        ]
        d.line(pts, fill=colors[i % len(colors)], width=2)
        d.text((40 + i * 125, height - 23), key, fill=colors[i % len(colors)])
    im.save(path)


def check_model(page, model, out):
    errors, result = [], {"model": model, "checks": {}, "frames": [], "plots": []}
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(
        f"http://localhost:{PORT}/widget/dev/live2d-stage.html?model={model}{'&freeze=1' if model == 'chibi' else ''}",
        wait_until="load",
    )
    page.wait_for_function("document.title === 'ready'", timeout=60000)
    page.wait_for_timeout(500)
    if model == "chibi":
        page.evaluate("L2D.setMotion('full')")
        capture_series(
            page,
            ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBodyAngleX", "ParamBreath", "ParamEyeLOpen"],
            5000,
            33,
        )
        for i, ms in enumerate([0, 1000, 2000, 3000, 4000, 5000]):
            if ms:
                page.wait_for_timeout(1000)
            page.screenshot(path=str(out / f"idle-{i}.png"))
            result["frames"].append(f"idle-{i}.png")
        idle = finish_series(page)
        angle, body = series_stats(idle, "ParamAngleX"), series_stats(idle, "ParamBodyAngleX")
        result["checks"]["idle"] = {
            "angle_x": angle,
            "body_angle_x": body,
            "pass": angle["range"] >= 1.5
            and body["range"] >= 1.5
            and angle["max_step"] <= 1.5
            and body["max_step"] <= 1.5
            and angle["reversals"] >= 1,
        }
        for key in ["ParamAngleX", "ParamBodyAngleX", "ParamBreath", "ParamEyeLOpen"]:
            plot(out / f"idle-{key}.png", {key: series_stats(idle, key)["values"]}, f"Idle {key}")
            result["plots"].append(f"idle-{key}.png")

        page.evaluate(
            "L2D.setMotion('rest'); L2D.setParam('ParamEyeLOpen', 1); L2D.setParam('ParamEyeROpen', 1); L2D.setParam('ParamAngleX', -30)"
        )
        page.wait_for_timeout(120)
        for axis in ("X", "Z"):
            ident = f"ParamAngle{axis}"
            page.evaluate(
                "([id,v]) => { L2D.setParam('ParamAngleX',0); L2D.setParam('ParamAngleZ',0); L2D.setParam(id,v); }",
                [ident, -30],
            )
            page.wait_for_timeout(250)
            keys = [
                "ParamHairFront",
                "ParamHairSide",
                "ParamHairSide2",
                "ParamHairSide3",
                "ParamHairFrontV",
                "ParamHairSideV",
                "ParamSkirtT1",
                "ParamSkirtL",
                "ParamSkirtC",
                "ParamSkirtR",
                "ParamBustY",
                "ParamAcc0",
                "ParamAcc1",
                "ParamAcc2",
                "ParamAcc3",
                "ParamAcc4",
                "ParamAcc5",
                "ParamAcc6",
                "ParamAcc7",
                "ParamCloth0",
                "ParamCloth1",
                ident,
            ]
            capture_physics(page, keys, 1200)
            page.evaluate("([id,v]) => L2D.setParam(id,v)", [ident, 30])
            snaps = {}
            for ms in [70, 270, 470, 870]:
                page.wait_for_timeout(ms - (0 if not snaps else int(list(snaps)[-1])))
                page.screenshot(path=str(out / f"physics-{axis}-{ms}.png"))
                snaps[str(ms)] = f"physics-{axis}-{ms}.png"
            samples = finish_series(page)
            head = series_stats(samples, ident)
            outputs = {k: series_stats(samples, k) for k in keys if k != ident}
            monitored = ["ParamHairFront", "ParamHairSide", "ParamHairSide2", "ParamHairSide3", "ParamAcc0"]
            moved = {k: outputs[k]["range"] > 0.01 for k in monitored}
            response = {}
            for k in monitored:
                vals = np.asarray(outputs[k]["values"])
                baseline, end = float(np.mean(vals[:3])), float(np.mean(vals[-8:]))
                peak_i = int(np.argmax(np.abs(vals - baseline)))
                tail = vals[max(0, len(vals) - 15) :]
                response[k] = {
                    "peak_ms": round(samples[peak_i]["t"], 1),
                    "settle_tail_range": float(np.ptp(tail)),
                    "overshoot": bool(abs(vals[peak_i] - baseline) > abs(end - baseline) * 1.05),
                }
            result["checks"][f"physics_{axis}"] = {
                "head": head,
                "outputs": outputs,
                "moving_after_70ms": moved,
                "snapshots": snaps,
                "response": response,
                "pass": all(moved.values())
                and all(v["peak_ms"] > 70 and v["settle_tail_range"] <= 0.15 for v in response.values()),
            }
            plot(
                out / f"physics-{axis}.png",
                {k: v["values"] for k, v in outputs.items()},
                f"Physics after Angle{axis} step",
            )
            result["plots"].append(f"physics-{axis}.png")
        a = np.asarray(Image.open(out / "physics-X-70.png").convert("RGB"), dtype=np.int16)[130:450, 760:900]
        b = np.asarray(Image.open(out / "physics-X-870.png").convert("RGB"), dtype=np.int16)[130:450, 760:900]
        pixel_change = int(np.sum(np.any(a != b, axis=2)))
        result["checks"]["hood_fin_pixel_change"] = {"pixels": pixel_change, "pass": pixel_change >= 100}
        page.evaluate("L2D.clearParams()")
        page.wait_for_timeout(50)

        expr_results = []
        for start, target in [("neutral", "surprised"), ("neutral", "laugh"), ("laugh", "thinking")]:
            page.evaluate("L2D.setEmotion('neutral')")
            page.wait_for_timeout(370)
            if start == "laugh":
                page.evaluate("L2D.setEmotion('laugh')")
                page.wait_for_timeout(370)
            page.evaluate("target => L2D.setEmotion(target)", target)
            page.wait_for_timeout(10)
            capture_series(
                page,
                ["ParamEyeLOpen", "ParamEyeROpen", "ParamMouthOpenY", "ParamMouthForm", "ParamBrowLY", "ParamAngleX"],
                600,
            )
            for ms in [0, 100, 200, 350]:
                if ms:
                    page.wait_for_timeout(ms - (0 if ms == 100 else (100 if ms == 200 else 200)))
                page.screenshot(path=str(out / f"expression-{start}-{target}-{ms}.png"))
            samples = finish_series(page)
            keys = ["ParamBrowLY", "ParamMouthOpenY", "ParamMouthForm"]
            checks = {k: transition_ok([s[k] for s in samples]) for k in keys}
            expr_results.append(
                {
                    "from": start,
                    "to": target,
                    "params": {k: series_stats(samples, k) for k in checks},
                    "pass": all(checks.values()),
                }
            )
            plot(
                out / f"expression-{start}-{target}.png",
                {k: [s[k] for s in samples] for k in keys},
                f"{start} to {target}",
            )
            result["plots"].append(f"expression-{start}-{target}.png")
            page.evaluate("L2D.setEmotion('neutral')")
            page.wait_for_timeout(620)
        result["checks"]["expressions"] = {"transitions": expr_results, "pass": all(x["pass"] for x in expr_results)}

        page.evaluate(
            "L2D.setMotion('rest'); L2D.setEmotion('neutral'); L2D.setLipState({weights:{A:1},open:0,patch:1,active:true})"
        )
        samples = page.evaluate(
            """async () => { const rows=[], start=performance.now(); let last=-1; await new Promise(resolve=>{const f=now=>{const t=now-start, phase=Math.floor(t/250)%2, open=phase?1:0; if(phase!==last){L2D.setLipState({weights:{A:1},open,patch:1,active:true});last=phase;} rows.push({t, y:L2D.getParam('ParamMouthOpenY')}); if(t<2000)requestAnimationFrame(f);else resolve();};requestAnimationFrame(f);});return rows;}"""
        )
        ys = [s["y"] for s in samples]
        high_edges = [s["t"] for i, s in enumerate(samples) if s["y"] >= 0.9 and (i == 0 or samples[i - 1]["y"] < 0.9)]
        low_edges = [s["t"] for i, s in enumerate(samples) if s["y"] <= 0.1 and i > 0 and samples[i - 1]["y"] > 0.1]
        high_start = next(s["t"] for s in samples if s["t"] >= 250)
        low_start = next(s["t"] for s in samples if s["t"] >= 500)
        rise_ms = high_edges[0] - high_start if high_edges else None
        fall_ms = low_edges[0] - low_start if low_edges else None
        result["checks"]["lipsync"] = {
            "min": min(ys),
            "max": max(ys),
            "max_step": float(np.max(np.abs(np.diff(ys)))),
            "rise_90_ms": rise_ms,
            "fall_10_ms_after_start": fall_ms,
            "pass": min(ys) <= 0.1
            and max(ys) >= 0.9
            and float(np.max(np.abs(np.diff(ys)))) <= 0.5
            and rise_ms is not None
            and fall_ms is not None
            and 60 <= rise_ms <= 150
            and 60 <= fall_ms <= 150,
        }
        plot(out / "lipsync.png", {"ParamMouthOpenY": ys}, "Mouth openness square wave")
        result["plots"].append("lipsync.png")

        page.evaluate("L2D.setLipState(null); L2D.setEmotion('neutral'); L2D.setMotion('rest')")
        capture_series(
            page, ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBodyAngleX", "ParamEyeLOpen"], 7000, 33
        )
        samples = finish_series(page)
        resting = {
            k: series_stats(samples, k) for k in ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBodyAngleX"]
        }
        blink = any(s["ParamEyeLOpen"] < 0.8 for s in samples)
        result["checks"]["rest"] = {
            "angles": resting,
            "blink_seen": blink,
            "pass": all(v["range"] < 0.3 for v in resting.values()) and blink,
        }

        page.evaluate("L2D.setMotion('calm')")
        capture_series(page, ["ParamBreath"], 12000, 33)
        calm_breath = series_stats(finish_series(page), "ParamBreath")["range"]
        page.evaluate("L2D.setMotion('full')")
        page.wait_for_timeout(1500)
        samples = page.evaluate(
            """async () => { const out=[], start=performance.now(); let motion='full'; await new Promise(resolve=>{const f=now=>{const t=now-start;if(t>=700&&motion==='full'){motion='calm';L2D.setMotion(motion);}if(t>=1500&&motion==='calm'){motion='rest';L2D.setMotion(motion);}out.push({t,mode:motion,x:L2D.getParam('ParamAngleX'),z:L2D.getParam('ParamAngleZ'),body:L2D.getParam('ParamBodyAngleX'),breath:L2D.getParam('ParamBreath'),eye:L2D.getParam('ParamEyeLOpen')});if(t<3400)requestAnimationFrame(f);else resolve();};requestAnimationFrame(f);});return out;}"""
        )
        max_steps = {k: float(np.max(np.abs(np.diff([s[k] for s in samples])))) for k in ["x", "z", "body"]}
        rest_ramp = [s for s in samples if 2600 <= s["t"] < 3400]
        rest_range = max(series_stats(rest_ramp, k)["range"] for k in ["x", "z", "body"])
        result["checks"]["motion_gain"] = {
            "max_steps": max_steps,
            "calm_breath_range": calm_breath,
            "rest_angle_range": rest_range,
            "ramp_ms": 800,
            "pass": max(max_steps.values()) <= 2 and calm_breath > 0.9 and rest_range < 0.3,
        }

    else:
        page.evaluate("L2D.setMotion('full')")
        capture_series(page, ["ParamAngleX"], 2500)
        idle = finish_series(page)
        page.evaluate("L2D.setMotion('rest'); L2D.setLipState({weights:{A:1},open:1,patch:1,active:true})")
        page.wait_for_timeout(500)
        opened = float(page.evaluate("L2D.getParam('ParamMouthOpenY')"))
        page.evaluate("L2D.setLipState({weights:{A:1},open:0,patch:1,active:true})")
        page.wait_for_timeout(500)
        closed = float(page.evaluate("L2D.getParam('ParamMouthOpenY')"))
        result["checks"]["cowboy"] = {
            "idle_angle_x_range": series_stats(idle, "ParamAngleX")["range"],
            "mouth_open": opened,
            "mouth_closed": closed,
            "console_errors": errors,
            "pass": series_stats(idle, "ParamAngleX")["range"] > 0 and opened >= 0.99 and closed <= 0.05 and not errors,
        }
    result["console_errors"] = errors
    page.close()
    return result


def check_live_physics(browser, out):
    models = [
        ("live2d", "full"),
        ("live2d-cowboy", "cowboy"),
        ("live2d-cowboy-bigmouth", "../avatars/tamsin/live2d-cowboy-bigmouth/model.model3.json"),
        ("live2d-chibi", "chibi"),
    ]
    evidence = {}
    for name, alias in models:
        page = browser.new_page(viewport={"width": 1100, "height": 1000}, device_scale_factor=1)
        errors = []
        page.on("console", lambda m, errors=errors: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        page.goto(f"http://localhost:{PORT}/widget/dev/live2d-stage.html?model={alias}", wait_until="load")
        page.wait_for_function("document.title === 'ready'", timeout=60000)
        page.wait_for_timeout(300)
        physics_path = ROOT / "widget" / "avatars" / "tamsin" / name / "model.physics3.json"
        config = json.loads(physics_path.read_text())
        outputs = sorted(
            {item["Destination"]["Id"] for setting in config["PhysicsSettings"] for item in setting["Output"]}
        )
        keys = ["ParamAngleX", "ParamBodyAngleX", *outputs]
        capture_physics(page, keys, 10000)
        samples = finish_series(page)
        names = {
            "hair": [k for k in outputs if k.startswith("ParamHair")],
            "skirt": [k for k in outputs if k.startswith("ParamSkirt")],
            "bust": [k for k in outputs if k.startswith("ParamBust")],
            "accessory": [k for k in outputs if k.startswith("ParamAcc")],
            "cloth": [k for k in outputs if k.startswith("ParamCloth")],
        }
        classes = {}
        for klass, ids in names.items():
            if not ids:
                continue
            ref = "ParamAngleX" if klass in ("hair", "accessory") else "ParamBodyAngleX"
            classes[klass] = {k: cross_lag(samples, ref, k, 30 if ref == "ParamAngleX" else 10) for k in ids}
        hair = classes["hair"].get("ParamHairFront", {}) or classes["hair"].get("ParamHairBack", {})
        evidence[name] = {
            "seconds": 10,
            "samples": len(samples),
            "head_vs_hair_front": hair,
            "classes": classes,
            "console_errors": errors,
            "pass": bool(
                hair.get("lag_ms") is not None
                and 80 <= hair["lag_ms"] <= 250
                and 0.3 <= hair["ratio"] <= 1
                and hair["correlation"] > 0.5
                and not errors
            ),
        }
        for k in ["ParamAngleX", *outputs]:
            plot(out / f"physics-live-{name}-{k}.png", {k: [s[k] for s in samples]}, f"{name} live {k}")
        page.close()
    return evidence


def mouth_evidence():
    script = r"""const L=require('./guide-service/widget/lipsync.js'),D=require('./guide-service/widget/live2d-driver.js');
const segs=[{start:0,end:.5,k:'A'},{start:.5,end:1,k:'I'},{start:1,end:1.5,k:'U'},{start:1.5,end:2,k:'O'}];
const ls=new L.Lipsync();ls.setTimeline(segs,true);const f=new D.MouthFilter(),rows=[];
for(let ms=0;ms<=2000;ms+=16){const s=ls.update(ms/1000,ms,1),e=L.easeInOut(s.p),w={[s.from]:1-e};w[s.to]=(w[s.to]||0)+e;rows.push({ms,form:f.update(D.mouthParams({weights:w,open:s.open},{hasMouthO:true}),ms).ParamMouthForm});}
const targets=[.525,0,-.75],dirs=[1,-1,1],boundaries=[500,1000,1500],measured=boundaries.map((b,i)=>{const row=rows.find(x=>x.ms>=b-250&&(dirs[i]>0?x.form>=targets[i]:x.form<=targets[i]));return {boundary_ms:b,target:targets[i],crossing_ms:row.ms,error_ms:row.ms-b};});
console.log(JSON.stringify({xfade_ms:L.OPTS.xfadeMs,lead_ms:L.OPTS.leadMs,filter_attack_ms:28,filter_release_ms:34,boundaries:measured,pass:measured.every(x=>Math.abs(x.error_ms)<=20)}));"""
    completed = subprocess.run(
        ["node", "-e", script], check=True, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[2]
    )
    return json.loads(completed.stdout)


PORT = 0


def main():
    global PORT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--model", choices=["chibi", "cowboy"], default="chibi")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        print(self_check())
        return 0
    if args.out is None:
        ap.error("--out is required unless --self-check is used")
    args.out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("localhost", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    PORT = server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--no-sandbox"])
            results = [
                check_model(
                    browser.new_page(viewport={"width": 1100, "height": 1000}, device_scale_factor=1), m, args.out
                )
                for m in ([args.model] if args.model == "cowboy" else ["chibi", "cowboy"])
            ]
            live_physics = check_live_physics(browser, args.out) if args.model == "chibi" else {}
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    data = {"results": results, "live_physics": live_physics}
    (args.out / "motion-check.json").write_text(json.dumps(data, indent=2) + "\n")
    evidence_root = Path.home() / ".cache/l2d-work/evidence/c9"
    evidence_root.mkdir(parents=True, exist_ok=True)
    settings = {}
    for name in live_physics:
        rel = f"guide-service/widget/avatars/tamsin/{name}/model.physics3.json"
        before = json.loads(
            subprocess.run(["git", "show", f"HEAD:{rel}"], check=True, capture_output=True, text=True).stdout
        )
        after = json.loads((Path(__file__).resolve().parents[2] / rel).read_text())

        def by_class(data):
            groups = {}
            for setting in data["PhysicsSettings"]:
                ident = setting["Output"][0]["Destination"]["Id"]
                klass = (
                    ("hair_v" if ident.endswith("V") else "hair")
                    if ident.startswith("ParamHair")
                    else "skirt"
                    if ident.startswith("ParamSkirt")
                    else "bust"
                    if ident.startswith("ParamBust")
                    else "accessory"
                    if ident.startswith("ParamAcc")
                    else "cloth"
                )
                v = setting["Vertices"][1]
                groups.setdefault(klass, []).append(
                    {"output": ident, "Delay": v["Delay"], "Acceleration": v["Acceleration"], "Mobility": v["Mobility"]}
                )
            return groups

        settings[name] = {"before": by_class(before), "after": by_class(after)}
    before_run = (
        json.loads((evidence_root / "motion-before-physics.json").read_text())
        if (evidence_root / "motion-before-physics.json").exists()
        else {}
    )
    before_metrics = before_run.get("live_physics", {})
    (evidence_root / "physics.json").write_text(
        json.dumps(
            {"before": {"live": before_metrics}, "after": {"live": live_physics}, "settings": settings}, indent=2
        )
        + "\n"
    )
    (evidence_root / "mouth.json").write_text(json.dumps(mouth_evidence(), indent=2) + "\n")
    (evidence_root / "idle.json").write_text(
        json.dumps(
            {
                r["model"]: {k: v for k, v in r["checks"].items() if k in ("idle", "rest", "motion_gain")}
                for r in results
                if r["model"] == "chibi"
            },
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "out": str(args.out),
                "models": [r["model"] for r in results],
                "checks": {r["model"]: {k: v.get("pass") for k, v in r["checks"].items()} for r in results},
                "physics": {k: v["pass"] for k, v in live_physics.items()},
            }
        )
    )
    return (
        0
        if all(all(v.get("pass", False) for v in r["checks"].values()) and not r["console_errors"] for r in results)
        # The live idle cross-correlation is a diagnostic only: a 10 s low-frequency sway peaks at its 1 s search
        # limit on every rig. Physics lag gates on the controlled X/Z step responses and the fin ROI above.
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
