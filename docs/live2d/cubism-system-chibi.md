# Cubism system and chibi build notes

This records the current Tamsin cowboy build and the adjustments needed for the full-body chibi. The pipeline uses the pinned `~/.cache/l2d-src/live2d` kit (MysteryGodzilla/live2d at `77db55c`) and See-through at `df019de`; this is a generated Cubism bundle, not a Cubism Editor-authored rig.

## Current cowboy model

### Pipeline

1. `tools/live2d/build-tamsin.sh art` stages the art under `characters/tamsin-cowboy/full/`. The whole-body run crops the established matted master; this makes the cropped master's pixels the 1× drawing and writes its 2×/4× RGB versions (script lines 45–67).
2. `split` runs See-through twice: `body` from `full/base.png`, then `head` from `out/upscale/tamsin-cowboy-full-4x.png`. Between them `layers check` compares the layer composite with the source. The kit imports one PNG per PSD layer (kit `scripts/split.py:31–67`; `scripts/layers.py:120–126`).
3. The script's `parts` step scales layers 2× using `base-2x.png`, imports the head PSD and crop, places neck under face, generates closed eyes and open/O/pout mouth pieces, and for cowboy only trims See-through's overlarge mouth before regenerating it (`build-tamsin.sh:80–94`).
4. `build` calls kit `rig.py build`: image2live2d creates the initial parts, mesh, physics and motions; `rig.py` rewrites the rig and emits `.moc3` itself. `install` copies the generated model directory to `guide-service/widget/avatars/tamsin/live2d-cowboy/` (`rig.py:1–19,1649–1667`; script `96–103`).

### Bundle roles

The cowboy bundle lives directly in `guide-service/widget/avatars/tamsin/live2d-cowboy/` (not in a nested `model/` folder). `model.model3.json` is the manifest and references `model.moc3`, `textures/atlas.png`, `model.physics3.json`, `model.cdi3.json`, all motions, and the nine expression files. `model.moc3` contains the drawable meshes, parameter keyforms, deformers, and draw-order keyforms. `model.cdi3.json` gives inspector names/groups for parameters but no min/max fields. `model.physics3.json` contains spring settings. `*.motion3.json` contain timed parameter curves; `expressions/*.exp3.json` contain additive/multiplicative parameter overrides. `textures/atlas.png` is the packed drawable texture. The manifest also declares `EyeBlink` and `LipSync` groups and a face hit area (`model.model3.json:1–190`).

### Parameters and bounds

`model.cdi3.json` contains the named parameters below. The ranges are the kit's `irr/params.py` catalog plus the explicit additions in `scripts/rig.py`; CDI itself is display metadata, not the range source (`model.cdi3.json:1–260`; kit `vendor/image2live2d/irr/params.py:14–109`; `scripts/rig.py:560–581,634–656,712`). Defaults are zero except eye-open defaults of 1.

| Parameters | Range | Meaning |
|---|---:|---|
| `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | [-30, 30] | Head yaw, nod, and roll |
| `ParamEyeLOpen`, `ParamEyeROpen`, `ParamEyeLSmile`, `ParamEyeRSmile` | [0, 1] | Blink and smiling-eye shapes |
| `ParamEyeBallX`, `ParamEyeBallY`, `ParamEyeBallForm` | [-1, 1] | Iris gaze and iris size; `EyeBallForm` is added by the kit |
| `ParamBrowLY`, `ParamBrowRY`, `ParamBrowLForm`, `ParamBrowRForm` | [-1, 1] | Brow height and form |
| `ParamMouthForm` | [-1, 1] | Smile/frown |
| `ParamMouthOpenY`, `ParamMouthO`, `ParamMouthPout` | [0, 1] | Opening and open/O/pout mouth swaps |
| `ParamCheek`, `ParamCheekPuff` | [0, 1] | Blush visibility and cheek shape |
| `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | [-10, 10] | Body sway, bob, and lean |
| `ParamBreath` | [0, 1] | Breath |
| `ParamArmLA`, `ParamArmLB`, `ParamArmRA`, `ParamArmRB` | [-10, 10] | Shoulder swing and elbow bend, left and right |
| `ParamHairFront`, `ParamHairFront2`, `ParamHairBack`, `ParamHairBack2`, `ParamHairFrontV`, `ParamHairBackV` | [-1, 1] | Hair physics outputs |
| `ParamSkirtL`, `ParamSkirtC`, `ParamSkirtR`, `ParamSkirtT1` | [-1, 1] | Skirt physics outputs |
| `ParamAcc0`–`ParamAcc7` | [-1, 1] | Head/body accessory physics outputs |
| `ParamFxSweat`, `ParamFxAnger`, `ParamFxTears`, `ParamFxSparkle`, `ParamFxGloom` | [0, 1] | Expression-mark opacity |

The arm/keyform range is in `vendor/image2live2d/irr/params.py:67–74`; the head, body, eye, mouth, cheek, hair, skirt and accessory bounds are declared at `:14–64,100–109`. Chibi leg controls are a kit capability (`ParamLegLB/RB`, [-10,10]) but are absent from this cowboy CDI because the bust crop does not contain legs.

### Deformers and draw order

The emitted model has `D_BODY` parented to the root, a 60-row × 12-column warp over an oversized box around the canvas. It drives all body drawables with `ParamBodyAngleX/Y/Z` and `ParamBreath`. `D_HEAD` is parented under `D_BODY`; its 16-row × 8-column warp covers the detected head set and uses `ParamAngleZ` and `ParamAngleY`. Head roll is a 0.21-radian rotation about a point just under the jaw, emitted as that warp's grid; head features additionally get per-part `ParamAngleX/Y` offsets for the 2D turn illusion, while eyes use `ParamEyeBallX/Y`. Arms are converted to upper/lower triangle pieces: `ParamArm?A` rotates at the shoulder and `ParamArm?B` bends a band around the elbow. The lower arm moves above clothing when bent inward. These structures are emitted in `rig.py:243–255,314–322,375–404,938–978,1152–1256`.

Drawable base order follows the imported layer order with a gap of ten (`100 + 10*i`). Arm lower pieces receive a changing draw order so a forearm bending inward comes in front of the torso; otherwise parts retain their layer order (`rig.py:1162–1168,1233–1248`). Hair, face, eye and accessory semantics influence head turn assignment through `KINDS`; a layer called `accessory` is treated like hair for head turn (`rig.py:271–281,865–920`).

### Physics, expressions, motions

The installed physics JSON has 18 groups, 44 inputs, and 18 outputs (`model.physics3.json:1–91`). Groups 1–4 drive `ParamHairFront`, `ParamHairFront2`, `ParamHairBack`, and `ParamHairBack2` from `ParamAngleX/Z` and `ParamBodyAngleX/Z`; groups 5–6 drive `ParamHairFrontV/BackV` from `ParamAngleY` and `ParamBodyAngleY`. Groups 7–10 drive `ParamSkirtL/C/R/T1` from body X/Z. Group 11 drives `ParamAcc0` from body X/Z; groups 12–18 drive `ParamAcc1`–`ParamAcc7` from head X/Z. Hair body inputs are appended by `rig.py:sway_hair` (`rig.py:1670–1705`).

Expressions are `happy`, `tired`, `blushing`, `angry`, `pouting`, `scared`, `surprised`, `crying`, and `excited` (`model.model3.json:116–154`; files in `expressions/`). The motion manifest maps `Idle`, `Smile`, `Surprise`, `Sad`, `Angry`, `Shy`, `Head_yaw`, `Head_pitch`, `Head_roll`, `Head_shake`, `Body_sway`, `Body_bow`, `Arms_raise`, `Arms_swing`, `Talk`, `Smirk`, `Cheek`, `Look`, `Blink`, `Brows`, `Brow_form`, `Sweep`, `Happy`, `Awkward`, `TapHead`, `TapBody`, `Think`, `Question`, and `Curious` to the corresponding `model.*.motion3.json` files (`model.model3.json:7–115`). Some manifest names intentionally point to the same clip, such as `Question` → head roll and `Think` → brow form.

The widget disables Pixi Live2D's built-in blink, breath, motion update, and expression manager. On `afterMotionUpdate`, `live2d.js` builds `present` from the IDs in `RANGES` that exist in the loaded model, asks `compose()` to combine idle, expression, and mouth values, then writes the results; the hook runs before the runtime's saved-parameter and physics phases (`live2d.js:13–22,32–36`). `compose()` clamps to `RANGES`; talking mouth values blend over expression/idle values (`live2d-driver.js:88–100`). Physics then consumes the newly written head/body values and produces hair/skirt/accessory outputs. The current driver has 23 range entries (`live2d-driver.js:88`): it does not directly write arm, hair, skirt, accessory, or iris-form IDs, even though several exist in CDI and motions.

## Adapting the path for chibi

The base is `characters/tamsin-rook/chibi/hands-out-cutout.png`, the owner-supplied alpha cutout after `tools/live2d/fix-chibi-alpha.py` cleanup. Keep that RGBA cutout intact. Do not re-key it or make a grey redraw. Stage light-grey composites only as See-through analysis inputs, following the kit's requirement for a plain light-grey drawing and its `full/base.png` body input (`README.md:218–229`; `scripts/split.py:31–43`; `scripts/layers.py:120–126`).

| Step or feature | Chibi treatment | Why / check |
|---|---|---|
| Split, layer check, head pass, scale/head import, closed eyes, build/install | Keep the kit flow. | It still needs a body split and a high-resolution head pass; inspect every layer and compare `layers check` before build. |
| Head | Keep the head pass, but check its crop and generated `D_HEAD` bounds/pivot closely. | The head is about 45% of figure height, so the cowboy's broad bust-oriented feature travel may overstate movement. Check eyes, brows, mouth, hood edge and neck together at both ends of yaw/nod/roll. |
| Hood | Separate shell, fin, teeth/jaw, and hood eyes when the split merges them; keep rigid shell/face parts under `D_HEAD`. | `rig.py` knows hair, face, eyes, glasses, ears, and generic accessories; it has no named hood/headwear class. Generic accessory physics is for hanging appendages, not a rigid hood. Add or tune hood sway only for genuinely loose fin/side pieces, and inspect overlap seams. |
| Arms and sleeves | Preserve each upper arm, forearm, cuff/sleeve and hand as distinct visible geometry, then verify the generated arm semantic roles and pivots. | The rig finds left/right arm and hand roles, then requires both `ParamArm?A` and `ParamArm?B`; the custom `Arm` uses the limb mesh's own shoulder/elbow/wrist geometry and can split its draw at the elbow (`rig.py:938–978,1105–1128`). Short sleeves put cuff, wrist and elbow close together; check inward bends for sleeve gaps, doubled outlines, and hands crossing the torso. Do not copy cowboy arm arcs as proof of a good chibi bend. |
| Pocket | Keep the empty hoodie pocket as a distinct torso drawable. | No hand should occupy it; check the pocket stays visible under small body sway and never receives an arm layer. |
| Shorts, legs, socks, shoes | Keep shorts/legs and both shoes separated; verify both leg semantic roles and knee pivots. | This pose is full body, not the cowboy waist-up crop. Use knee bend controls if generated and preserve shoe grounding. Shorts do not need skirt hem physics; remove/ignore generated skirt outputs if they appear. |
| Mouth | Run `parts mouth`, `mouth-oh`, and `mouth-pout`; adjust with `MOUTH_SIZE`/`--size` after looking at the generated face. | The kit's open mouth starts at 9% of face width and `--size` scales it (kit `scripts/parts.py:170,526–640`). The chibi's resting mouth is tiny, but the high-resolution head pass may make the mouth layer accurate; avoid preshrinking without the first layer/build preview. Cowboy's hard-coded `trim-mouth.py` coordinates are crop-specific and should not run for chibi. Trim only if split output actually contains most of the face in the mouth layer. |
| See-through and framing | Give the light-grey composite the full 832×1248 canvas; preserve transparent alpha in `cutout.png`, and stage 2×/4× grey analysis images at 1664×2496 / 3328×4992. | See-through fits the long side to 1280, so the face/hand pixels are smaller than in the cowboy crop. Check thin teeth, goggles, fingers, sleeve edges, pocket seams, shorts pockets, socks, and shoe outlines after body split and head pass. The widget anchors the model at bottom center and fits the model's complete dimensions, so check that the fin and shoes remain in frame. |

Main risks after split/build: merged hood and hair; hood teeth mistaken for mouth; one arm/hand pair merged into torso; cuff/hand or sleeve assigned wrong depth; pocket omitted; both shorts legs merged; shoes/socks separated or cut; head layers too small or misregistered after scaling; face features travelling too far; generated mouth larger than the original; leftover skirt physics; foot baseline or framing clipped. The first build should be treated as a diagnostic until a parameter sweep and rendered chibi poses confirm these seams and pivots.
## Chibi system (C2, generated)

`tools/live2d/gen-chibi-system.py` is the source of truth for the chibi
bundle in `guide-service/widget/avatars/tamsin/live2d-chibi/`:
`model.cdi3.json`, `model.physics3.json`, `model.model3.json`,
`expressions/*.exp3.json` (16, from the driver's `EXPR` table),
`*.motion3.json` (26 groups remapped from the cowboy model), plus
`chibi-deformers.json` and `chibi-travel.json`. `tools/live2d/validate-chibi-system.py`
checks the bundle against the C1 segment table and the driver `RANGES`
(41 CDI params, 49 segments, 9 physics settings, 16 expressions, 26
motion groups — all pass). Re-run both after any edit to the generator.

The `.moc3` and `textures/atlas.png` are deliberately not generated in C2:
C3 builds them with the kit (`POSE=chibi`) and drops them into the same
directory; `model.model3.json` already references them.

### Parameter set (41)

Cowboy's 51 minus `ParamSkirtL/C/R/T1` and `ParamAcc0`–`ParamAcc7`
(shorts, no skirt/accessory physics) and `ParamFx*` (expression marks are
`ParamCheek`/`ParamCheekPuff` only), plus three hood physics outputs
`ParamHoodFin`, `ParamHoodSideL`, `ParamHoodSideR` (±1, physics-driven).
`ParamLegLX`/`ParamLegRX` (±10) are new hip controls; `ParamLegLB`/`RB`
are the kit's knee bends. Legs, socks and shoes take both: hip slide
from `LX`/`RX`, knee from `LB`/`RB`. Hands follow `ParamArm?B` only —
there is no `ParamHandL`/`R` (the earlier driver API draft had them;
removed). `ParamEyeBallForm` (±1) is in the CDI and driver `RANGES`
(now covering all 41 CDI ids; the driver keeps cowboy-only
`ParamSkirt*`/`ParamAcc*` entries so `params()` still works for both
models).

### Deformers and draw order

Draw order is exactly C1's `Order` column (10–170, ties are distinct
L/R or mouth variants in one slot; e.g. `hair-front` 60 sits *under*
`face-base` 70). Deformers: `body` warp 60×12 over
`[-0.25, -0.25, 1.5, 1.5]` (kit `BODY_BOX`/`BODY_GRID`, unchanged —
every body point takes the same body move, so feet stay planted);
`head` warp 16×8 pivoted at the `face-base` anchor (416, 421); a new
`hood` warp 12×6 pivoted at `hood-back` (415, 340) so shell, fin,
teeth and hood eyes deform as one mass and then lag through hood
physics; `arm_L`/`arm_R` chains pivoted provisionally at the sleeve
anchors (602, 752)/(229, 753) and `leg_L`/`leg_R` at the sock anchors
(548, 1080)/(290, 1080) — shoulders, elbows, hips and knees come from
the split mesh in C3, not from the ±10 px C1 anchors. C1 invented no
bend segments: arm/leg keyforms are *secondary* deformation on the
whole-arm/leg drawables, which is why `sleeve-*` takes
`ParamArm?RA/RB` and `hand-*` takes `ParamArm?RB` in addition to its
primary body parameters. The seven C1 mouth rows collapse onto three
drawables: `mouth` (closed), `mouth_open` (A/I/E and U), `mouth_oh`
(O) and `mouth_pout` (pout). `hoodie-pocket` stays body-only: empty,
never hand-occupied.

### Travel (chibi vs cowboy)

Head and body ranges are unchanged (±30 / ±10), so the driver's idle
amplitudes stay valid; what shrinks is the *feature travel* inside the
range, in `chibi-travel.json` for C3: head feature slide ×0.82
(eye/brow 0.045 of face width, mouth 0.037), nod 0.018 up / 0.026
down of face height, roll 12° (cowboy 12° equivalent at 0.21 rad),
body sway 0.018 of picture height (cowboy 0.025), lean 4° (cowboy
5°), breath 0.003 (cowboy 0.004). Arms: shoulder 18° out / 6° in
(cowboy 35°/10°), elbow 45°/55° (cowboy 70°/80°), elbow band 0.07
unchanged; knees 0.022 in / 0.014 out (cowboy 0.030/0.018), hip
slide 0.012. Mouth height ×0.55 (the resting mouth is tiny; the
`parts mouth --size` step re-checks it on the head pass). Cheek puff
0.025 of face width (cowboy 0.036). Keyform counts: head 7
(−30..30), hood 5, body 5, arms 7 shoulder / 12 elbow, legs 5,
eyes/brows/iris 3, mouth 3 (open/form) or 2 (O/pout), physics
outputs 3 (−1, 0, 1).

### Physics

9 settings, 2-vertex chains each (same chain shapes as the cowboy
hair settings). Hair: front/front2/back/back2 from
`ParamAngleX/Z` + `ParamBodyAngleX/Z` (60/40), frontV/backV from
`ParamAngleY` + `ParamBodyAngleY`; scales 1.52 front, 2.06 back.
Hood (new): `ParamHoodFin` (scale 1.35, 12.0-vertex chain) from the
same head+body inputs; `ParamHoodSideL`/`R` (scale 1.0, 10.0-vertex
chain) from the same inputs, the R side with `Reflect: true` on all
four inputs so it mirrors. No skirt, drawstring or pocket settings —
drawstrings and pocket ride the body warp directly. Physics outputs
are not user controls; the driver writes them at 0 and physics
overwrites them after `afterMotionUpdate`.

### Motions

All 26 cowboy groups remapped by value: head ×0.6, body ×0.7,
`ParamMouthOpenY` ×0.75, breath ×1.0; curves for parameters the chibi
CDI dropped (`ParamFxAnger`) are removed. `Sweep` is the C3/C4
verification sweep: it now covers the chibi ranges, so a value outside
±30/±10/±1 fails `validate-chibi-system.py`. C3 re-authors `Idle` on
top of the driver idle rather than relying on this clip.