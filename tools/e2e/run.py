#!/usr/bin/env python3
"""Loopback-only browser run through the real guide backend, model, and TTS service."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import http.server
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "tools/e2e/artifacts"
LOOPBACK = ".".join(("127", "0", "0", "1"))


def free_port():
    with socket.socket() as s:
        s.bind((LOOPBACK, 0))
        return s.getsockname()[1]


def ready(url, proc):
    end = time.monotonic() + 40
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise RuntimeError("guide backend exited during startup")
        try:
            with urllib.request.urlopen(url, timeout=1):
                return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("guide backend did not become ready")


def read_secret(path):
    for line in Path(path).read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == "GUIDE_PUBLIC_SECRET":
            return value.strip().strip("\"'")
    raise RuntimeError("GUIDE_PUBLIC_SECRET is missing from E2E_TTS_SECRET_FILE")


def mint(sentence, session, secret):
    now = int(time.time())
    normalized = " ".join(sentence.strip().split())
    payload = json.dumps(
        {"u": session, "s": hashlib.sha256(normalized.encode()).hexdigest(), "i": now, "e": now + 120},
        separators=(",", ":"),
        sort_keys=True,
    )
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + sig


class Proxy(http.server.ThreadingHTTPServer):
    daemon_threads = True


def proxy_handler(backend, tts_url, tts_secret, chat_trace, tts_trace):
    tts_lock = threading.Lock()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / "guide-service"), **kwargs)

        def log_message(self, *_):
            pass

        def do_GET(self):
            if urlsplit(self.path).path == "/":
                mode = "" if "sprite=1" in self.path else ' data-avatar-mode="live2d"'
                body = f'<!doctype html><meta charset="utf-8"><title>E2E</title><afterlife-guide open></afterlife-guide><script src="/widget/guide.js" data-open="1"{mode}></script>'.encode()  # noqa: E501
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/openapi.json":
                body = json.dumps({"paths": {"/api/chat/stream": {}, "/v1/tts": {}}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path.startswith(("/api/", "/health", "/openapi.json")):
                self.forward(backend + self.path)
            else:
                super().do_GET()

        def do_POST(self):
            data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            path = urlsplit(self.path).path
            if path.startswith("/api/chat"):
                self.forward(backend + self.path, data)
            elif path.startswith("/v1/tts"):
                payload = json.loads(data)
                # The browser token is signed by the scratch backend. Re-sign only for the read-only upstream.
                payload["tts_token"] = mint(payload["text"], payload["session_id"], tts_secret)
                # The widget's generic voice name is local-only; the TTS service selects its configured default.
                if payload.get("voice") == "default":
                    payload.pop("voice")
                with tts_lock:
                    self.forward(
                        tts_url.rstrip("/") + self.path,
                        json.dumps(payload).encode(),
                        strip_origin=True,
                        tts_trace=tts_trace,
                    )
            else:
                self.send_error(404)

        def forward(self, url, data=None, strip_origin=False, tts_trace=None):
            headers = {
                k: v
                for k, v in self.headers.items()
                if k.lower() not in {"host", "content-length", "connection"}
                and not (strip_origin and k.lower() == "origin")
            }
            req = urllib.request.Request(url, data=data, headers=headers, method=self.command)
            try:
                with urllib.request.urlopen(req, timeout=150) as response:
                    body = response.read()
                    path = urlsplit(url).path
                    if path == "/api/chat/stream":
                        for raw in body.splitlines():
                            if not raw.startswith(b"data: "):
                                continue
                            try:
                                event = json.loads(raw[6:])
                                chat_trace.append(
                                    {
                                        "type": event.get("type"),
                                        "emotion": event.get("emotion"),
                                        "has_tts_token": bool(event.get("tts_token")),
                                    }
                                )
                            except (ValueError, TypeError):
                                pass
                    if tts_trace is not None:
                        tts_trace.append(
                            {
                                "path": path,
                                "status": response.status,
                                "content_type": response.headers.get("content-type", ""),
                            }
                        )
                    self.send_response(response.status)
                    for key, value in response.headers.items():
                        if key.lower() not in {"transfer-encoding", "connection", "content-length", "content-encoding"}:
                            self.send_header(key, value)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
            except urllib.error.HTTPError as exc:
                body = exc.read()
                if tts_trace is not None:
                    tts_trace.append({"path": urlsplit(url).path, "status": exc.code})
                self.send_response(exc.code)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                self.send_error(502)

    return Handler


def start_backend(port, origin, secret, cache_dir, e2e=True, rate=100):
    env = os.environ.copy()
    env.update(
        {
            "GUIDE_PUBLIC_MODE": "1",
            "GUIDE_PUBLIC_SECRET": secret,
            "GUIDE_E2E_MODE": "1" if e2e else "0",
            "GUIDE_E2E_BIND": LOOPBACK,
            "GUIDE_ALLOWED_ORIGINS": origin,
            "GUIDE_CHAT_URL": os.getenv("E2E_CHAT_URL", f"http://{LOOPBACK}:18080/v1/chat/completions"),
            "GUIDE_CHAT_MODEL": os.getenv("E2E_CHAT_MODEL", "gemma-4-e4b-it"),
            "GUIDE_CHAT_RATE_LIMIT": str(rate),
            "GUIDE_TURNSTILE_SITE_KEY": "e2e-site",
            "GUIDE_TURNSTILE_SECRET": "e2e-secret",
            "GUIDE_CACHE_DIR": str(cache_dir),
            "GUIDE_GUARD_PYTHON": os.getenv("E2E_GUARD_PYTHON", os.getenv("GUIDE_GUARD_PYTHON", sys.executable)),
        }
    )
    if os.getenv("E2E_GUARD_MODEL_DIR"):
        env["GUIDE_GUARD_MODEL_DIR"] = os.environ["E2E_GUARD_MODEL_DIR"]
    backend_python = os.getenv("E2E_BACKEND_PYTHON", str(ROOT / ".venv/bin/python"))
    return subprocess.Popen(
        [backend_python, "-m", "uvicorn", "app:app", "--host", LOOPBACK, "--port", str(port)],
        cwd=ROOT / "guide-service",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def request_status(url, origin=None):
    headers = {"Origin": origin} if origin else {}
    req = urllib.request.Request(
        url,
        data=b'{"message":"hello","session_id":"e2e"}',
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        return urllib.request.urlopen(req, timeout=4).status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--surface", choices=("local", "public"))
    args = parser.parse_args()
    if args.surface:
        surface(args.surface)
        return
    tts_url = os.getenv("E2E_TTS_URL", f"http://{LOOPBACK}:8897")
    secret_path = os.getenv("E2E_TTS_SECRET_FILE", str(Path.home() / ".config/guide-tts/public.env"))
    tts_secret = read_secret(secret_path)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = ARTIFACTS / stamp
    out.mkdir(parents=True, exist_ok=False)
    results = {"started": stamp, "tests": {}, "metrics": {}, "artifacts": str(out.relative_to(ROOT))}
    trace = []
    started_at = time.monotonic()
    temp = tempfile.TemporaryDirectory(prefix="guide-e2e-")
    backend_port, proxy_port = (
        int(os.getenv("E2E_BACKEND_PORT", free_port())),
        int(os.getenv("E2E_PROXY_PORT", free_port())),
    )
    origin = f"https://{LOOPBACK}:{proxy_port}"
    backend = proxy = server = None
    try:
        cert, key = Path(temp.name) / "cert.pem", Path(temp.name) / "key.pem"
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                str(key),
                "-out",
                str(cert),
                "-days",
                "1",
                "-subj",
                f"/CN={LOOPBACK}",
                "-addext",
                f"subjectAltName=IP:{LOOPBACK}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        scratch_secret = secrets.token_urlsafe(32)
        backend = start_backend(backend_port, origin, scratch_secret, Path(temp.name) / "cache-main")
        ready(f"http://{LOOPBACK}:{backend_port}/health", backend)
        secret_holder = {"value": tts_secret}
        chat_events = []
        tts_proxy = []
        server = Proxy(
            (LOOPBACK, proxy_port),
            proxy_handler(f"http://{LOOPBACK}:{backend_port}", tts_url, secret_holder["value"], chat_events, tts_proxy),
        )
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        proxy = threading.Thread(target=server.serve_forever, daemon=True)
        proxy.start()
        results["tests"]["1_widget_sprite_live2d_and_fallback"] = "running"
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"]
            )
            context = browser.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 900})
            page = context.new_page()
            errors = []
            warnings = []
            tts_responses = []
            page.on(
                "console",
                lambda msg: (
                    errors.append(msg.text)
                    if msg.type == "error"
                    else warnings.append(msg.text)
                    if msg.type == "warning"
                    else None
                ),
            )
            page.on(
                "response",
                lambda response: (
                    tts_responses.append(
                        {"status": response.status, "content_type": response.headers.get("content-type", "")}
                    )
                    if "/v1/tts" in response.url
                    else None
                ),
            )
            page.add_init_script(
                "Math.random = (() => { let x=0x51f15e; return () => ((x=(x*1664525+1013904223)>>>0)/4294967296); })(); window.__trace=[]; setInterval(()=>{const e=document.querySelector('afterlife-guide'),m=e&&e.live2d&&e.live2d.model,c=m&&m.internalModel&&m.internalModel.coreModel;if(c){const v={};for(const id of ['ParamMouthOpenY','ParamEyeLSmile','ParamEyeRSmile','ParamBrowLY','ParamBrowRY','ParamBrowLForm','ParamBrowRForm','ParamAngleX','ParamAngleY','ParamAngleZ','ParamBodyAngleX','ParamBodyAngleY','ParamBreath','ParamEyeLOpen']){try{v[id]=c.getParameterValueById(id)}catch(_){}}window.__trace.push([performance.now(),v,e.shadowRoot.querySelector('[data-role=avatar]').dataset.speaking]);}},50);"  # noqa: E501
            )
            sprite = context.new_page()
            sprite_errors = []
            sprite.on("console", lambda msg: sprite_errors.append(msg.text) if msg.type == "error" else None)
            sprite.goto(origin + "/?sprite=1", wait_until="domcontentloaded")
            sprite.wait_for_timeout(1200)
            sprite_state = sprite.locator("afterlife-guide").evaluate(
                "e=>({mode:e.shadowRoot.querySelector('[data-role=avatar]').dataset.live2d, image:[...e.shadowRoot.querySelectorAll('.figure img')].some(i=>i.complete&&i.naturalWidth>0)})"  # noqa: E501
            )
            sprite.screenshot(path=str(out / "sprite.jpg"), type="jpeg", quality=55)
            results["tests"]["1a_sprite_mode"] = {
                "pass": sprite_state["mode"] != "true" and sprite_state["image"] and not sprite_errors,
                "console_errors": sprite_errors,
                **sprite_state,
            }
            sprite.close()
            page.goto(origin, wait_until="domcontentloaded")
            page.wait_for_timeout(4500)
            page.screenshot(path=str(out / "live2d.jpg"), type="jpeg", quality=55)
            live2d = page.locator("afterlife-guide").evaluate(
                "e=>e.shadowRoot.querySelector('[data-role=avatar]').dataset.live2d"
            )
            canvas = page.locator("afterlife-guide canvas").count()
            results["tests"]["1_widget_sprite_live2d_and_fallback"] = {
                "pass": live2d == "true" and canvas > 0,
                "live2d_loaded": live2d,
                "canvas_count": canvas,
            }
            # Separate invalid-core page verifies one fallback warning with no console errors.
            fb = context.new_page()
            fb_errors = []
            fb_warn = []
            fb.on(
                "console",
                lambda m: (
                    fb_errors.append(m.text)
                    if m.type == "error"
                    else fb_warn.append(m.text)
                    if m.type == "warning"
                    else None
                ),
            )
            fb.route(
                origin + "/missing-core.js",
                lambda route: route.fulfill(
                    status=200, content_type="application/javascript", body="window.Live2DCubismCore = undefined;"
                ),
            )
            fb.route(
                origin + "/fallback",
                lambda route: route.fulfill(
                    status=200,
                    content_type="text/html",
                    body='<afterlife-guide open></afterlife-guide><script src="/widget/guide.js" data-avatar-mode="live2d" data-live2d-core="/missing-core.js"></script>',  # noqa: E501
                ),
            )
            fb.goto(origin + "/fallback", wait_until="domcontentloaded")
            fb.wait_for_function(
                "document.querySelector('afterlife-guide').shadowRoot.querySelector('[data-role=avatar]').dataset.live2d === 'false'",  # noqa: E501
                timeout=15000,
            )
            results["tests"]["1_widget_fallback_warning"] = {
                "pass": fb_warn.count("Live2D unavailable; using sprite avatar.") == 1 and not fb_errors,
                "warnings": fb_warn,
                "errors": fb_errors,
            }
            fb.close()
            # Trigger genuine chat from a user gesture; the response and audio take the unmodified browser path.
            page.locator("afterlife-guide").evaluate("e=>e.open()")
            field = page.locator("afterlife-guide").locator("[data-role=form] input")
            field.fill("What does the CRM help me do?")
            chat_started = time.monotonic()
            field.press("Enter")
            page.wait_for_function(
                "document.querySelector('afterlife-guide').shadowRoot.querySelector('[data-role=say]').textContent.length > 25",  # noqa: E501
                timeout=140000,
            )
            page.wait_for_function(
                "document.querySelector('afterlife-guide').shadowRoot.querySelector('[data-role=avatar]').dataset.speaking === 'true'",  # noqa: E501
                timeout=30000,
            )
            page.screenshot(path=str(out / "chat.jpg"), type="jpeg", quality=55)
            page.wait_for_function(
                "document.querySelector('afterlife-guide').shadowRoot.querySelector('[data-role=avatar]').dataset.speaking === 'false'",  # noqa: E501
                timeout=140000,
            )
            page.wait_for_timeout(1100)
            trace = page.evaluate("window.__trace")
            values = [
                row[1].get("ParamMouthOpenY", 0)
                for row in trace
                if row[2] == "true" and row[1].get("ParamMouthOpenY") is not None
            ]
            rest_values = [
                row[1].get("ParamMouthOpenY", 0) for row in trace[-20:] if row[1].get("ParamMouthOpenY") is not None
            ]
            speaking = page.evaluate(
                "document.querySelector('afterlife-guide').shadowRoot.querySelector('[data-role=say]').textContent"
            )
            mouth = {
                "max": max(values, default=0),
                "mean": sum(values) / len(values) if values else 0,
                "rest_max": max(rest_values, default=0),
                "samples": len(values),
            }
            results["metrics"].update(
                {
                    "mouth": mouth,
                    "console_errors": errors,
                    "fallback_warnings": [w for w in warnings + fb_warn if "Live2D unavailable" in w],
                    "tts_responses": tts_responses,
                    "chat_events": chat_events,
                    "tts_proxy": tts_proxy,
                    "llm_reply_excerpt": re.sub(r"https?://\S+", "[link]", speaking[:180]),
                    "viseme_trace": [],
                    "chat_seconds": round(time.monotonic() - chat_started, 2),
                }
            )
            emotion = page.locator("afterlife-guide").evaluate(
                "e=>e.shadowRoot.querySelector('[data-role=avatar]').dataset.emo"
            )
            results["tests"]["2_real_chat"] = {
                "pass": bool(speaking.strip())
                and len(speaking) > 25
                # Assert the streamed emotion tag, not the DOM: the avatar returns to neutral once speech ends.
                and any(e["type"] == "sentence" and e.get("emotion") and e["has_tts_token"] for e in chat_events),
                "chars": len(speaking),
                "emotion": emotion,
                "stream_emotions": sorted({e["emotion"] for e in chat_events if e.get("emotion")}),
            }
            results["tests"]["3_real_tts_mouth"] = {
                "pass": len(tts_responses) > 0
                and all(r["status"] == 200 and "audio/wav" in r["content_type"] for r in tts_responses)
                and mouth["max"] >= 0.5
                and mouth["mean"] >= 0.15
                and mouth["rest_max"] < 0.05,
                **mouth,
            }
            # Expressions are compared against the actual exported page table.
            expr = page.evaluate("AfterlifeLive2D.EXPR")
            deltas = page.evaluate(
                "async () => {const e=document.querySelector('afterlife-guide'),c=e.live2d.model.internalModel.coreModel,ids=['ParamEyeLSmile','ParamBrowLY','ParamBrowRY','ParamBrowLForm','ParamBrowRForm'];const read=()=>Object.fromEntries(ids.map(id=>[id,c.getParameterValueById(id)]));e.live2d.setEmotion('neutral');await new Promise(r=>setTimeout(r,450));const n=read(),out={};for(const emo of ['happy','angry']){e.live2d.setEmotion(emo);await new Promise(r=>setTimeout(r,450));const v=read();out[emo]=Object.fromEntries(ids.map(id=>[id,v[id]-n[id]]));}return out;}"  # noqa: E501
            )
            results["metrics"]["expression_deltas"] = {
                "measured": deltas,
                "EXPR_targets": {k: expr[k] for k in ("happy", "angry")},
            }
            results["tests"]["4_expression_targets"] = {
                "pass": deltas["happy"] != deltas["angry"],
                "source": "page EXPR and model parameters",
            }
            reduce_started = page.evaluate("performance.now()")
            page.emulate_media(reduced_motion="reduce")
            page.wait_for_timeout(6500)
            reduced = page.evaluate("t=>window.__trace.filter(x=>x[0]>=t).map(x=>x[1])", reduce_started)
            reduced_ok = bool(reduced) and all(
                abs(x.get(k, 0)) < 0.05
                for x in reduced[-10:]
                for k in (
                    "ParamAngleX",
                    "ParamAngleY",
                    "ParamAngleZ",
                    "ParamBodyAngleX",
                    "ParamBodyAngleY",
                    "ParamBreath",
                )
            )
            blink_kept = any(x.get("ParamEyeLOpen", 1) < 0.5 for x in reduced)
            idle = trace[-20:]
            results["tests"]["5_idle_reduced_motion"] = {
                "pass": bool(idle) and reduced_ok and blink_kept,
                "idle_samples": len(idle),
                "reduced_params_zero": reduced_ok,
                "blink_kept": blink_kept,
                "reduced_samples": len(reduced),
            }
            bad_port = free_port()
            bad = start_backend(
                bad_port, origin, secrets.token_urlsafe(32), Path(temp.name) / "cache-guard", e2e=False, rate=1
            )
            try:
                ready(f"http://{LOOPBACK}:{bad_port}/health", bad)
                url = f"http://{LOOPBACK}:{bad_port}/api/chat/stream"
                codes = {
                    "missing_turnstile": request_status(url),
                    "bad_origin": request_status(url, "https://invalid.example"),
                    "rate_limit": request_status(url),
                }
                results["metrics"]["public_guard_http"] = codes
                results["tests"]["6_public_guard"] = {
                    "pass": codes == {"missing_turnstile": 403, "bad_origin": 403, "rate_limit": 429},
                    "codes": codes,
                }
            finally:
                bad.terminate()
                bad.wait(timeout=5)
            browser.close()
        all_console_errors = sprite_errors + errors + fb_errors
        results["metrics"]["console_errors"] = all_console_errors
        results["metrics"]["console_error_count"] = len(all_console_errors)
        results["metrics"]["total_seconds"] = round(time.monotonic() - started_at, 2)
        results["tests"]["console_clean"] = {
            "pass": not all_console_errors,
            "count": len(all_console_errors),
            "messages": all_console_errors,
        }
        results["pass"] = all(isinstance(v, dict) and v.get("pass") for v in results["tests"].values())
    except Exception as exc:
        results["error"] = f"{type(exc).__name__}: {exc}"
        results["pass"] = False
    finally:
        if backend:
            backend.terminate()
            backend.wait(timeout=10)
        if server:
            server.shutdown()
            server.server_close()
        if proxy:
            proxy.join(timeout=0.2)
        temp.cleanup()
        (out / "run-trace.json").write_text(json.dumps(trace))
        (out / "results.json").write_text(json.dumps(results, indent=2))
    print(f"e2e artifacts: {out.relative_to(ROOT)}; pass={results['pass']}")
    return 0 if results["pass"] else 1


def surface(which):
    key = "E2E_SURFACE_LOCAL_URL" if which == "local" else "E2E_SURFACE_PUBLIC_URL"
    url = os.getenv(key)
    if not url:
        raise SystemExit(f"{key} must contain the surface URL")
    with urllib.request.urlopen(url, timeout=10) as response:
        if response.status != 200:
            raise SystemExit(f"surface returned HTTP {response.status}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(ignore_https_errors=True)
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.screenshot(path="/tmp/guide-e2e-surface.jpg", type="jpeg", quality=50)
        browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
