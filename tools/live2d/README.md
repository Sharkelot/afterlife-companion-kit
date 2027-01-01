# Live2D tools

| File | What |
|---|---|
| `build-tamsin.sh` | Rebuilds Tamsin's Live2D model from the repo's matted master: inputs → commands → `guide-service/widget/avatars/tamsin/live2d/`. |
| `fetch-core.sh` | Downloads the Live2D-licensed runtime files (Cubism Core and the pinned `cubism4.min.js`, which bundles the Cubism Framework) into gitignored `guide-service/widget/vendor/` for local development. Running it means **you** accept Live2D's Core licence. Never commit the file. |
| `demo_proxy.py` | Dev server: serves `guide-service/` and forwards `/api/chat`, `/v1/*` to a local guide backend (`--api`), so the demo page talks to one origin. |
| `trim-mouth.py` | Trims See-through's mouth layer to the drawn mouth and bakes the rest into the face (otherwise talking blanks her face). |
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

`POSE=chibi` builds the full-body hands-out cutout from `characters/tamsin-rook/chibi/hands-out-cutout.png` (832×1248 RGBA), as kit character `tamsin-chibi`, installed to `avatars/tamsin/live2d-chibi/`. `art` keeps the RGBA cutout and stages light-grey `base.png`, `base-2x.png`, and `out/upscale/tamsin-chibi-full-4x.png` analysis drawings. The owner alpha is cleaned by `tools/live2d/fix-chibi-alpha.py`; the build does not re-key it or make a grey redraw. The chibi path does not apply cowboy's crop-specific mouth trim. Set `MOUTH_SIZE` to adjust generated open/O mouth size after checking the split (default `2.0` for chibi, so laugh/talk read at face scale; `1` otherwise).

`POSE=chibi-cowboy` reuses the chibi split and crops it at the hips to a 2560×1920 waist-up model, installed to `avatars/tamsin/live2d-chibi-cowboy/`. Its `art` step drops legwear/footwear and keeps the shorts' top as its own layer down to the frame edge; the build sets `TAMSIN_NO_LEGS=1` (in `tamsin-chibi-kit.patch`), which clears every `ParamLeg*` move, so leg params and the Legs_* motions are no-ops (the kit rigs her hands as legs, and a shorts layer merged into the hoodie tore the cuffs). `check-chibi-seams.py --model {chibi,chibi-cowboy}` and `check-chibi-motion.py --model {chibi,chibi-cowboy}` select the gate target; both default to `chibi`.

The chibi `parts` step rebuilds the hood from the source cutout's teal shell/eye regions and colored teeth/goggle band. `headwear` sits behind the face and `headwear_front` sits above the fringe, with overlapping pixels removed from face/hair.

Before a build, the script applies `patches/*.patch` to the pinned kit idempotently (`git apply --check`, or reverse-check when already applied). `tamsin-chibi-kit.patch` (one patch against kit 77db55c, regenerate with `git -C $L2D_SRC/live2d diff`) adds `ParamHandL/R` (hand + cuff edge turn at the wrist), keeps brow motion when a brow overlaps the eye-top anchor, and adds the hip-slide controls (`ParamLeg?X`) to the kit's knee rig. Keep it in sync with any kit update. Each split pass polls ComfyUI every 3 seconds for an empty queue, posts `/free`, waits 20 seconds, and requires at least 9 GiB free after one optional 10-second recheck. A completed body pass is recorded before the head pass starts, so a head retry does not repeat it.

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
