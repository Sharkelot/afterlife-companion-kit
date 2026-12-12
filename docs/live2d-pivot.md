# Live2D pivot: decision memo (2026-12-11)

Owner direction: replace the sprite/vector-mouth companion with an **AI-controlled Live2D rig**: real parameter
morphs, expression blending, and idle/blink/breath/gaze animation, driven by the existing LLM emotion tags and TTS
timeline. This memo records what was checked, what was chosen and why, and what still needs the owner.

## Decision

| Layer | Choice |
|---|---|
| Rig pipeline | MysteryGodzilla/live2d kit (Apache-2.0) run on Tamsin's existing matted HR master: See-through split → kit layer/part steps → `build`. The kit writes `.moc3` itself (vendored image2live2d + its own writer), so **no Cubism Editor is needed**. Commands: `tools/live2d/README.md`. |
| Web runtime | **pixi.js 6.5.10 + pixi-live2d-display 0.4.0 (cubism4 build)**, MIT, vendored as UMD files and loaded lazily only in Live2D mode. It is the renderer the rig kit's own viewer uses, so generated models are known to load. |
| Driver | New `guide-service/widget/live2d-driver.js` (pure maths, unit-tested). It reuses `lipsync.js` (viseme merge/hold, look-ahead, RMS envelope) and `gaze.js` targets, and turns them into Cubism parameters. The library's own motions, blink and breath are switched off, so the driver is the only thing that writes parameters. |
| Mouth design | VTube Studio vowel conventions: per-vowel (MouthOpenY, MouthForm) targets blended by `lipsync.js` weights, scaled by the audio envelope, never all vowels at 1. `ParamMouthO` is used where the rig has the kit's "O" mouth. |
| Quality bar | Cchhiillll workflow guide's core parameter set and deformer hierarchy (the kit's rig already emits AngleX/Y/Z, BodyAngleX/Y/Z, EyeL/ROpen, EyeBallX/Y, MouthOpenY/Form, BrowL/RY, Breath, plus smile, cheek, hair/skirt physics, arms, legs). |
| Cubism Core + Framework bundle | **Never committed** (`cubism4.min.js` too: it bundles the Cubism Framework). A local install script (`tools/live2d/fetch-core.sh`) writes it to a gitignored path for development. For production, the source is `data-live2d-core` (an owner-approved URL). See "Licence" below. |
| Rollout | Opt-in `data-avatar-mode="live2d"`. The sprite path stays the default until the owner approves. If Core or the model is missing, the widget falls back to sprites. |

## Source matrix

| # | Source | Verdict | Evidence / reason |
|---|---|---|---|
| 1 | MysteryGodzilla/live2d | **ADOPT** (as offline pipeline; not vendored into the kit) | Apache-2.0 (GitHub API; LICENSE+NOTICE in repo), commit 77db55c. It emits `model.moc3`, `model3.json`, `physics3.json`, motions and expressions, plus a `.cmo3` for later Cubism Editor work. Its parameter set is the standard Cubism names (rig.py/acting.py). Built-in expressions are happy/tired/blushing/angry/pouting/scared/surprised/crying/excited, with emotion motion groups Happy/Angry/Awkward/Surprise/Think/Question/Curious and taps TapHead/TapBody. It is written for Windows but ran on Linux with settings paths only. One kit bug was found: it forces `HF_HUB_OFFLINE` when a shared HF cache is non-empty; the workaround is a dedicated `hf_home`. GPU use is the See-through split (~12 GB class with the bnb requirements); the build is CPU. With only 1 star it has little community vetting, so outputs are checked by us. |
| 2 | shitagaki-lab/see-through | **ADOPT** (via the kit, pinned `df019de`) | Apache-2.0, ~6.2k stars. Installed locally in a uv venv (py3.12, torch 2.8 cu128). Its models (layerdiff3d + marigold) download from HF on the first run. The ComfyUI-See-through node was **not** needed and is not used: the kit drives See-through directly, and the shared ComfyUI stays untouched. |
| 3 | Live2D SDK licensing | **CONSTRAINT** (see Licence) | Proprietary EULA v2.1 (2025-02-03) and Open Software License v1.4 were read. |
| 4 | Web runtimes | **pixi-live2d-display 0.4.0 + pixi 6.5.10 chosen; the three candidates were REJECTED for now** | live2d-web (heonys): MIT, plain-JS API with optional React, Core 5.3, but its docs show only bundler/ESM install (`pnpm add`); untested with kit-generated moc3. untitled-pixi-live2d-engine: MIT, active, but Pixi v8 + `@pixi/sound` peer, 3.6 MB unpacked, ESM-first. naari3/pixi-live2d-display: MIT, Pixi v8, 7 stars, last push 2025-11. The chosen pair ships UMD browser builds (works from a plain `<script>`, no build), renders into any canvas (Shadow DOM safe), and is the exact pair the rig kit's viewer uses. Upgrade path: untitled-pixi-live2d-engine once a bundled ESM-in-browser build is proven. |
| 5 | DenchiSoft VTube Studio Lipsync wiki | **ADOPT** (parameter design) | VTS outputs VoiceA/I/U/E/O and VoiceSilence/Volume, which are "never 1 at the same time" and only mix at small values. MouthOpen→ParamMouthOpenY and MouthSmile→ParamMouthForm. We use the same idea: the vowel weights from `lipsync.js` blend fixed (open, form) targets. |
| 6 | NVIDIA Audio2Face-3D | **REJECT** | SDK MIT, but the models are "Nvidia Open Model" and Audio2Emotion is restricted to use with Audio2Face. It is C++/Python with a GPU (CPU fallback), served via NIM/gRPC, and outputs 3D mesh deformation, joints or blendshape weights. There is no browser runtime, and it would add a GPU service per visitor. Tamsin's emotion already comes from LLM tags, and the TTS already gives word timings and audio. |
| 7 | Cchhiillll/live2d-workflow-guide | **ADOPT** (quality bar) | Anything that moves gets its own layer; layer groups Head/Hair/Body; fill occluded areas. Deformers Root→Body→Head(Face/Eyes/Brows/Mouth/HairFront/HairSide)+Torso/Arms. Core params AngleX/Y/Z, BodyAngleX/Y/Z, EyeL/ROpen, EyeBallX/Y, MouthOpenY, MouthForm, BrowL/RY, Breath. |
| 8 | "ChatGPT-only Live2D" part taxonomy | **ADAPT** (fallback only) | The kit already generates the missing variants: closed eyes, open mouths, pout and "O" mouths, blushes, irises. Use the taxonomy (iris/lashes/white/eyelid; upper lip/teeth/lower lip/tongue/cavity) with `tools/concept/generate_krea2.py` only where a split part fails. |
| 9 | Open-LLM-VTuber / AIRI | **ADOPT** (architecture pattern) | Both are MIT. Their pattern: the LLM emits emotion tags → expressions/motion groups; TTS audio drives the mouth; auto-blink, idle and look-at run apart from speech. The kit's motion group names follow AIRI (`acting.py`). We keep the same split: tag → expression blend, timeline+envelope → mouth, idle scheduler → blink/breath/sway/gaze. |

## Licence: Cubism Core and publication (for the owner)

Facts (Live2D Proprietary Software License Agreement v2.1, 2025-02-03; the Japanese text prevails):

- **Core may not be distributed, disclosed or bundled except as the agreement expressly permits** (§6.2). "Distribution" includes putting the software
  on a server that third parties reach over the Internet (§1.12/§1.14). Only files listed in the SDK's
  `RedistributableFiles.txt` may be redistributed, and only under §5.2 conditions plus a Publication License.
  → `live2dcubismcore.min.js` is never committed here (a test enforces it). Self-hosting it on the live site
  also counts as distribution: do not do that without checking `RedistributableFiles.txt` and the licence terms.
- **Publication License:** individuals and Small-Scale Enterprises (latest annual sales under ¥10M, §1.22) are
  exempt from licence and payment **except for Expandable Applications** (the exemption is discretionary, §2.2).
- **Expandable Application** (§1.5: "any work having significant expandability"; Live2D's examples include
  **avatars** and live-streaming apps). **Every** Expandable Application needs Live2D's review, including from exempt
  small businesses (form: https://www.live2d.jp/eng/application-publication-license/).
- `vendor/cubism4.min.js` (pixi-live2d-display) bundles the **Cubism Framework**, which is under the Live2D Open Software License
  (redistributable only on its §2.2 conditions, with its notices intact, §5.7; publication still needs the Publication License, §2.3).
  The minified bundle carries no notice, so **it is not tracked here either**. `tools/live2d/fetch-core.sh` installs it locally (pinned SHA-256), next to Core.
- Nothing read addresses `.moc3` files made by tools other than Cubism Editor. Running them still needs Core, so the
  terms above apply.

Assessment: a website guide showing **one fixed first-party character** is closest to an ordinary embedded
use. The kit as published lets an integrator point `data-live2d-model` at **any** model and choose among
characters. That is close to "avatar"-style expandability, so **treat it as a possible Expandable Application**.

Mitigation, chosen by default in this repo:
1. Core is not in git. Development uses `tools/live2d/fetch-core.sh`, which the developer runs and so accepts Live2D's terms themselves.
2. Production loads Core only from `data-live2d-core`, an owner-approved source. Loading from Live2D's own CDN
   (`cubism.live2d.com/sdk-web/cubismcore/…`) means Live2D is the distributor, but it does **not** by itself grant the site a
   Publication License. It is **owner-gated** together with the Framework bundle's source.
3. Live2D mode is opt-in and off by default. The public kit ships only Tamsin's first-party model.
4. **Owner action before any public deploy:** submit the Expandable Application review (or get written confirmation
   that a single-character site guide is not one), and decide the Core source. Desktop-companion use is a separate
   review (it is clearly an avatar app).

## Risks and limits

- Auto-rig quality is below a hand-rigged artist model: meshes and deformers are generated. The kit also writes a `.cmo3`, so an
  artist can open the model in Cubism Editor and refine it (upgrade path).
- Tamsin's face is small in the full-body art (eyes ~70×50 px at 2×). The kit's head pass re-splits from a 4× image.
  Ours is Lanczos-upscaled from the HR master: no RealESRGAN-anime model is installed locally.
- The guide TTS returns word timings, but the server's visemes are coarse. Mouth shapes come from
  `lipsync.js` letters→vowels over the word timings, scaled by the live RMS envelope.

## Result (2026-12-11, local only)

- **Model:** `guide-service/widget/avatars/tamsin/live2d/` (14 MB). See-through split Tamsin into 18 layers; the head pass
  re-split her face at 4×; the kit added closed eyes, open/"O"/pout mouths and expression marks. `build` produced 38 parts, 52 parameters,
  15 physics groups (5 hair sections), 9 expressions and 24 motion groups. It straightened her head by 12.3°. `layers check`:
  every layer ≤ 6.4k px of outline difference; the jacket straps and buckles are clean.
- **Runtime:** loads in the widget's Shadow DOM (Core 5.1, PixiJS 6.5.10, WebGL2). The driver sets parameters before
  physics, so hair and skirt physics react to head sway. Canvas renders at devicePixelRatio (capped at 2).
- **Evidence** (`docs/live2d/`): `widget.jpg` (in the widget) vs `before-sprites.jpg`; `expressions.jpg` (12 emotions);
  `vowels.jpg` (closed/A/I/U/E/O mouth morphs); `talking-real-tts.jpg` + trace (four recorded guide TTS lines, 25 s,
  played through the widget's `/v1/tts` path: mouth OpenY max 0.98, mean 0.35 while speaking, expression switching per
  sentence); `idle.jpg` + trace (blink, breath 0–1, head/body sway); `reduced-motion.jpg` + trace (blink only: breath,
  sway and head-follow all exactly 0). The default embed and a missing Core both stay on sprites (checked in Chromium).
- **Quality limits seen:** the auto-generated open mouth is small, with a light cavity. Pick another with the kit's
  `parts mouth-sheet` (owner's taste). The blush (`embarrassed`) is faint. Expression offsets live in `live2d-driver.js`
  `EXPR` and are tuned by eye; the model's own `exp3.json` files are not used, so the driver stays the only source of truth.

## Owner-gated follow-ups

1. Public deploy (live site / hub): GO needed. Before it: decide the Core source and file the Live2D Expandable
   Application review (or get written confirmation that it isn't one).
2. Artist upgrade path: commission a hand-rigged model, or have an artist refine the kit's `.cmo3` in Cubism Editor
   (Editor licence and the artist's terms apply). The driver works with any model that uses standard parameter IDs.
3. Desktop companion: a separate Live2D licence review (it is clearly an avatar app) plus the open items in `docs/desktop-companion.md`.
4. Mouth/blush art choice (kit sheets), and whether to commit the `.cmo3` (11 MB) for editor work.

## Deploy note (2026-12-11)

The owner gave GO for the two Afterlife High surfaces. The deploy record (serving chain, rollback, evidence) lives in the
private frontend repo, not here. Two findings apply to any embed. Pixi 6 needs `vendor/pixi-unsafe-eval.min.js` (now loaded
after `pixi.min.js`) under a CSP without `'unsafe-eval'`. Cubism Core is WebAssembly, so the page CSP needs
`'wasm-unsafe-eval'` in `script-src`. Without it the widget falls back to sprites. The Expandable Application review is
still an open owner follow-up.

## Cowboy-shot re-rig (2026-12-11)

The default model is now a **waist-up (VTuber cowboy-shot)** Tamsin: `guide-service/widget/avatars/tamsin/live2d-cowboy/`.
The full-body model stays at `avatars/tamsin/live2d/` for rollback.

- **Art provenance:** the crop path, with no regeneration and no ComfyUI. It is a crop (box `325,0,1405,1620`, mid-thigh, below the hands) of the same
  matted master `characters/tamsin-rook/rig/preview.png`. That master is already matted, so its alpha is the cut-out. The crop at the master's own pixels is the
  1x drawing (LANCZOS 2x/4x as before), so every pass sees the face at **2x the full-body run's density**. The face is ~360 px wide
  in the master, within the gate. Identity is unchanged: same pixels.
- **Rebuild:** `POSE=cowboy tools/live2d/build-tamsin.sh art|split|parts|build|install`. The pinned kit only takes the poses
  `full`/`working`, so the cowboy framing is its own kit character, `tamsin-cowboy`. Split timings were 8m43s for the body pass and 8m41s for the head pass on the 4060 Ti.
- **Fix found on the way:** See-through's `mouth` layer held most of the face (eyes, nose, skin) as well as the mouth. The kit hides that
  layer (`mouth_close`) while she talks and fits the open mouth to it, so talking blanked her face to the inpainted grey base
  and drew the open mouth by her nose. `tools/live2d/trim-mouth.py` keeps `mouth_close` to a polygon round the drawn
  mouth and bakes the rest into `face`, with the mouth lines inpainted out. `build-tamsin.sh` runs it for the cowboy pose. The
  full-body rig has the same flaw on a smaller layer and was left as it was (it is only the rollback now).

| | full-body | cowboy |
|---|---|---|
| parts / params / physics groups | 38 / 52 / 15 | 35 / 51 / 18 |
| limbs that bend | 2 arms, 2 legs | 2 arms, 0 legs |
| hair sections | 5 | 4 |
| open mouth (generated, 2560 frame) | 27×24 px | 48×42 px (3.1× area) |
| blush (2560 frame) | 177×63 px | 297×105 px (2.8× area) |
| iris travel L/R | 0.0048 / 0.0039 | 0.0081 / 0.0071 |
| head turn read | −12.3° | −12.4° |

**Rollback:** set `data-live2d-model="…/avatars/tamsin/live2d/model.model3.json"` on the widget script, or revert the default path in
`guide.js`. The hub fork's swap and release rollback are recorded in afterlife-frontend `docs/live2d-deploy/deploy-2026-12-11.md`.

## Mouth naturalness (2026-12-12, owner feedback "jerky, same shape for every sound, barely opens")

**Cause (measured, not guessed).** The deployed path asks `/v1/tts` for `with_timing:false`, so there are no server
word timings, server visemes or Rhubarb cues. The widget spreads the words over the clip by letter count. The hub's lip-sync v2
turns letters into ARPAbet and then Rhubarb shapes; the kit turns letters into vowels. Neither feeds Rhubarb data. The jerk came from the driver:
`mouthParams()` left `closed` out of its normalisation, so any fade to or from a closed shape jumped straight to the full
vowel. Nothing smoothed the parameters between frames, and the talk→idle hand-over switched the mouth blend in one frame. Amplitude was
`shape × max(0.5, env)` with a small consonant shape for most sounds: speech mean OpenY 0.30.

**Fix (shared `live2d-driver.js` + `live2d.js`, byte-identical in kit and hub):**
- Per-shape `[OpenY, Form, MouthO]` targets (VTube Studio convention): A `[1, .05, 0]`, I `[.42, .9, 0]`, U `[.38, -.8, .55]`,
  E `[.66, .45, 0]`, O `[.82, -.45, 1]`. Each pair is at least 0.3 apart. U and O drive the rig's `ParamMouthO`.
- `closed` counts in the blend, so opening and closing ramp with the cross-fade.
- `MouthFilter`: two cascaded first-order lags (attack 28 ms / release 40 ms) on the final `ParamMouth*` values. Each change
  is an S-ramp of about 90 ms (10–90 %). Its ~55 ms delay is repaid by a 40 ms shape look-ahead (kit `leadMs`, now also in hub lip-sync v2).
- Gain: floor 0.6 + 0.4 × RMS envelope on both adapters. Kit and hub now pass shape shares plus the gain, not gain-scaled weights.
- Not changed: the server timing (the widget does not request it), the sprite path, idle, expressions, gaze, blinks and reduced motion.

**Evidence** (afterlife-frontend `docs/live2d-deploy/mouth-20261212/`): the same recorded guide-TTS lines before and after,
run through the hub widget on the local hub surface in the desktop Chromium mobile profile (390×844).
| | before | after |
|---|---|---|
| 60 fps (hardware GL, like a phone): largest one-frame OpenY step | 0.59 | 0.145 |
| 60 fps: one-frame jumps > 0.25 | 28 | 0 |
| speech OpenY mean / P90 | 0.32 / 0.52 | 0.47 / 0.72 |
| ParamMouthO peak | 0.81 | 0.84 |
| mouth-vs-audio lag (cross-correlation) | 0 ms | 17 ms (one frame) |
| swiftshader (~27 fps): jumps > 0.25 / mean | 31 / 0.30 | 8 / 0.46 |
| `check_live2d.py --viewport mobile --motion full` `talk_real.open` (silent timed path) | 0.60 | 0.84 |
The tests in `live2d-driver.test.js` check that the vowel tuples are distinct, that the closed fade ramps, the filter's frame-step and delay bounds,
and a mean/peak/shape-variety band for a whole sentence. All four fail on the old driver.

**Art limit (owner decision):** at OpenY = 1 the cowboy rig's generated open mouth is still small (48×42 px in the 2560 frame).
More opening now needs a bigger open-mouth morph from the kit mouth sheets (`parts mouth-sheet`) and a rig rebuild. Parameters alone cannot do it.
