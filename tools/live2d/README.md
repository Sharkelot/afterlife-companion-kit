# Live2D tools

| File | What |
|---|---|
| `build-tamsin.sh` | Rebuilds Tamsin's Live2D model from the repo's matted master: inputs → commands → `guide-service/widget/avatars/tamsin/live2d/`. |
| `fetch-core.sh` | Downloads the Live2D-licensed runtime files (Cubism Core and the pinned `cubism4.min.js`, which bundles the Cubism Framework) into gitignored `guide-service/widget/vendor/` for local development. Running it means **you** accept Live2D's Core licence. Never commit the file. |
| `demo_proxy.py` | Dev server: serves `guide-service/` and forwards `/api/chat`, `/v1/*` to a local guide backend (`--api`), so the demo page talks to one origin. |
| `trim-mouth.py` | Trims See-through's mouth layer to the drawn mouth and bakes the rest into the face (otherwise talking blanks her face). |
| `gen-chibi-system.py` | Generates the C2 chibi system: `model.cdi3.json`, `model.physics3.json`, `model.model3.json`, `expressions/`, remapped `*.motion3.json`, `chibi-deformers.json`, `chibi-travel.json` into `avatars/tamsin/live2d-chibi/`. No `.moc3`/atlas (C3 builds those). |
| `validate-chibi-system.py` | Checks the generated chibi system against the C1 segment table and driver `RANGES`: 41 CDI params, 49 segments, 9 physics settings, 16 expressions, 26 motion groups. |
| `MODEL-README.md` | Provenance note copied next to the built model. |

## Rebuild the model

```sh
tools/live2d/build-tamsin.sh setup     # clones the kit @77db55c + See-through @df019de, venv (py3.12, torch 2.8 cu128), ~13 GB of HF models
tools/live2d/build-tamsin.sh art       # stages characters/tamsin-rook/rig/preview.png as the kit's drawing, cut-out, 2x and 4x
tools/live2d/build-tamsin.sh split     # GPU, ~2 x 5 min on an RTX 4060 Ti: See-through body + head passes, plus `layers check`
tools/live2d/build-tamsin.sh parts     # CPU: head layers at 2x, neck under face, closed eyes, open/O/pout mouths
tools/live2d/build-tamsin.sh build     # CPU: rig + .moc3/.model3.json/physics/expressions/motions (+ .cmo3)
tools/live2d/build-tamsin.sh install   # copies the bundle into the widget
```

`POSE=cowboy` before any step builds the waist-up framing (kit character `tamsin-cowboy`, installed to `avatars/tamsin/live2d-cowboy/`, the widget default). `trim-mouth.py` is run by its `parts` step: it trims See-through's oversized mouth layer to the mouth.

`POSE=chibi` builds the full-body hands-out cutout from `characters/tamsin-rook/chibi/hands-out-cutout.png` (832×1248 RGBA), as kit character `tamsin-chibi`, installed to `avatars/tamsin/live2d-chibi/`. `art` keeps the RGBA cutout and stages light-grey `base.png`, `base-2x.png`, and `out/upscale/tamsin-chibi-full-4x.png` analysis drawings. The owner alpha is cleaned by `tools/live2d/fix-chibi-alpha.py`; the build does not re-key it or make a grey redraw. The chibi path does not apply cowboy's crop-specific mouth trim. Set `MOUTH_SIZE` to adjust generated open/O mouth size after checking the split (default `1`).

Before a build, the script applies `patches/*.patch` to the pinned kit idempotently (`git apply --check`, or reverse-check when already applied). `tamsin-chibi-wrist.patch` adds `ParamHandL/R` and rotates each hand plus the cuff edge at its wrist; keep the patch in sync with any kit update.

The script talks to the local ComfyUI on port 8188 by default; set `COMFY_URL` to override it.

`L2D_SRC` (default `~/.cache/l2d-src`) and `L2D_WORK` (default `~/.cache/l2d-work`) move the external checkouts and the work project.

GPU etiquette: the RTX 4060 Ti is shared with ComfyUI and guide-tts. `split` refuses to start while ComfyUI is running a job. An
idle ComfyUI can still hold several GB of cached models. If the split runs out of memory, ask it to unload them, but only
when its queue is empty: `curl -X POST $COMFY_URL/free -H 'Content-Type: application/json' -d '{"unload_models":true,"free_memory":true}'`.
It reloads them on its next job.

What to check after each step (the kit's `SKILL.md` has the full list):
- `layers check`: per-layer counts should be a few thousand px of outline. A solid red background only means transparent pixels
  of the source are counted, not that a layer is misplaced. Look at the jacket straps, belt and buckles first.
- `build` prints `head: her head turned … degrees` (Tamsin: −12.3°, straightened) and lists `2 arms that bend, 2 legs that bend`.
- In the browser: `guide-service/widget/dev/live2d-stage.html?zoom=4` (after `fetch-core.sh`) shows her at face scale through the
  widget's own `live2d.js` + driver. `window.L2D.setEmotion('wink')` and `L2D.setLipState({weights:{A:1},open:1,patch:1,active:true})` pose her.

Known kit gotchas (2026-12-11): a shared `HF_HOME` makes the kit go offline before its models exist (use the dedicated
cache the script sets). The marigold depth repo answers with an HTTP 307 redirect, which `hf download` follows. The kit targets
Windows paths, but runs on Linux with the settings this script writes.

## Demo

```sh
tools/live2d/fetch-core.sh                    # once, dev only
make demo                                      # http://localhost:8912/widget/live2d-demo.html?mock=1  (mock API)
python tools/live2d/demo_proxy.py --api http://localhost:8897   # same page against a local guide backend
```

A guide backend running in public mode (Turnstile + origin allowlist) refuses headless chat. The real-audio evidence in
`docs/live2d/` therefore plays recorded guide TTS lines (audio, word timings, Rhubarb cues) through the widget's own
`/v1/tts` playback path.
