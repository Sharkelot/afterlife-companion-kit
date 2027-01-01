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
### First chibi build: results

#### C5 round 1 corrections

The C4 reviewer ROIs and thresholds were reused. Pixel counts below come from the installed browser render; head and sleeve seam outcomes are visual checks of the requested zoomed/parameter sweep, not automated gap measurements.

| Check | C4 before | C5 round 1 after | Result |
|---|---:|---:|---|
| Upper tooth arc, ROI `(430,110,700,245)`, near-white pixels | 131 (source: 6,175) | rest 3,512; AngleX −30/+30: 3,458/3,458 | Pass (≥1,000 at all three poses) |
| Pink underlayer, left/right ROIs, vivid-pink pixels | 28/191 | rest 913/1,310; AngleX −30/+30: 913/1,281 | Partial: right passes; left is 87 below threshold |
| Head/hood/fringe/brow seams at AngleX/Y/Z min/mid/max, zoom 3 | visible gap/strip >10 px | visible dark strips/double edges remain in zoomed sweep | Fail; underfill/travel reduction did not close all seams |
| Sleeve/shoulder seam, ArmLA/LB/RA/RB min/mid/max | visible shoulder gap | LB max still shows a shoulder gap; other poses not pixel-certified | Fail/incomplete; topwear underfill is present but insufficient |
| Hood fin lag, ROI `(760,130,900,450)`, 70–870 ms after AngleX step | 0 changed px | 2,222 changed px | Pass (≥100); fin is a separate hair-side drawable with accessory physics |
| A-mouth opening area proxy, face ROI `(520,350,600,420)`, changed pixels | 307 px | 631 px | Increased 2.05× with `MOUTH_SIZE=1.4` |

The head-feature travel reduction is the chibi `turn_parts()` patch setting slide and vertical offsets to zero while retaining scale travel. It did not resolve the visible fringe/goggle seams. The headwear generator restores the white tooth arc and clipped pink underlayer; the fin is split into its own drawable. Build output retained “2 arms that bend, 2 legs that bend” and `ParamHandL/R`. Both final browser sweeps (normal and `--zoom 3`) checked 56 parameter ranges with zero console errors.

#### C5 round 2 final check

The round-2 rebuild imports the saved body PSD before regenerating the CPU head layers, so the result is repeatable without rerunning the GPU split. It keeps the kit's original left/right semantic mapping and `ParamHandL/R`.

| Check | C5 round 1 | C5 round 2 | Result |
|---|---:|---:|---|
| Teeth ROI near-white pixels, rest / AngleX −30 / +30 | 3,512 / 3,458 / 3,458 | 3,478 / 3,433 / 3,433 | Pass (≥1,000) |
| Pink left/right ROI, rest | 913 / 1,310 | 1,721 / 1,320 | Pass (≥1,000 each) |
| Pink left/right ROI, AngleX −30 | 913 / 1,281 | 1,710 / 1,280 | Pass |
| Pink left/right ROI, AngleX +30 | 913 / 1,281 | 1,760 / 1,313 | Pass |
| Head seams, AngleX/Y/Z min/mid/max at zoom 3 | Visible seams | Detached outer pink/dark strokes and edge doubles remain on the contact sheet | Fail; see frame metrics in `.agentctl/chibi-c5r2.final.md` |
| Sleeve roots/cuffs, ArmLA/LB/RA/RB min/mid/max | LB max gap | No visible shoulder gap; sleeves/cuffs remain attached | Visual pass; numeric hull proxy overcounts intentional background |
| Fin lag ROI changed pixels | 2,222 | 736 | Pass (≥100) |
| A-mouth ROI changed pixels | 631 | 603 | Pass (≥307 baseline) |

The seam checker emits the largest background-colored component inside a convex hull and the largest changed light strip for each frame. The hull spans expected empty regions, so its background area is an upper-bound proxy, not a literal gap size; the screenshots remain necessary for the pass/fail judgment. The full normal and zoom-3 sweeps reported zero browser console errors. Round 2 is not fully accepted because the head seam criterion still fails.

- Final 2560×2560 layer order has **21 layers**: `legwear`, `footwear`, `bottomwear`, `handwear`, `topwear`, `neck`, `ears`, `headwear`, `face`, `mouth_close`, `mouth_pout`, `mouth_open`, `mouth_oh`, `nose`, `eyewhite`, `eyebrow`, `irides`, `eyelash`, `eye_close`, `front hair`, `headwear_front`. The body split had 16 PSD layers and the head PSD had no headwear. The reproducible chibi helper recovers the teal hood shell/fin and hood eyes from source color regions, and the teeth/goggle band as a second layer above `front hair`; their pixels are removed from face/fringe. The head-scale rest render was compared with the source cutout: hood eyes, tooth arch, and cyan goggle frame are visible. `handwear` contains both full sleeves, arms, cuffs and hands; `topwear` retains the empty pocket.
- Kit output: **37 parts, 58 parameters, 17 physics settings**; body line: **“2 arms that bend, 2 legs that bend”**. Head calibration: **−9.4°** about the chin and **+0.0237** vertical movement. Both `ParamArmLA/RA` and `ParamArmLB/RB` move; `ParamHandL/R` are present and move. Sweep px: `ParamArmLA` **17,675/36,584**, `ParamArmLB` **17,881/16,852**, `ParamHandL` **8,926/8,763**, `ParamHandR` **1,999/1,875** at min/max. `ParamBodyAngleX` changes **182,097/180,701** pixels.
- `sweep.py` checked **53 ranges** and **16 expressions**, with **zero console errors** in either run. `ParamMouthO` has no isolated change with the mouth closed, but when `ParamMouthOpenY=1`, toggling O changed **254 px**. No non-physics range is inert in context. The zero-at-both-ends independent checks are physics-overwritten outputs: `ParamBustY`, `ParamCloth0/1`, `ParamHairFront`, `ParamSkirtL/R/T1`, and `ParamAcc0/1/3/4/6`; the chibi model's physics output IDs are `ParamAcc0`–`ParamAcc7`, `ParamBustY`, `ParamCloth0/1`, `ParamHairFront`, `ParamHairFrontV`, `ParamSkirtC/L/R/T1`. The hood follows `D_HEAD`; the fin has no independent mesh or sway output.
- Per-parameter changed px from `~/.cache/l2d-work/evidence/sweep-chibi-c3b/sweep.json` (min/max):

| Parameter | min px | max px |
|---|---:|---:|
| `ParamEyeLOpen` | 2914 | 0 |
| `ParamEyeROpen` | 3321 | 89 |
| `ParamEyeLSmile` | 0 | 2152 |
| `ParamEyeRSmile` | 5745 | 4544 |
| `ParamBrowLY` | 481 | 716 |
| `ParamBrowRY` | 605 | 657 |
| `ParamBrowLForm` | 280 | 1732 |
| `ParamBrowRForm` | 390 | 397 |
| `ParamMouthForm` | 64 | 120 |
| `ParamMouthOpenY` | 0 | 397 |
| `ParamMouthO` | 0 | 0 |
| `ParamMouthPout` | 0 | 105 |
| `ParamCheek` | 0 | 2129 |
| `ParamCheekPuff` | 130 | 1538 |
| `ParamAngleX` | 79594 | 77629 |
| `ParamAngleY` | 89677 | 80278 |
| `ParamAngleZ` | 121655 | 121972 |
| `ParamBodyAngleX` | 182097 | 180701 |
| `ParamBodyAngleY` | 169313 | 127622 |
| `ParamBodyAngleZ` | 177729 | 177172 |
| `ParamEyeBallX` | 30881 | 27228 |
| `ParamEyeBallY` | 2886 | 2995 |
| `ParamBreath` | 227 | 59622 |
| `ParamArmLA` | 17675 | 36584 |
| `ParamArmLB` | 17881 | 16852 |
| `ParamArmRA` | 14491 | 29852 |
| `ParamArmRB` | 14468 | 12270 |
| `ParamLegLB` | 2026 | 2681 |
| `ParamLegRB` | 5997 | 6732 |
| `ParamLegLX` | 1461 | 7593 |
| `ParamLegRX` | 1310 | 1330 |
| `ParamLegLA` | 5075 | 2915 |
| `ParamLegRA` | 13984 | 10702 |
| `ParamHandL` | 8926 | 8763 |
| `ParamHandR` | 1999 | 1875 |
| `ParamBustY` | 0 | 0 |
| `ParamCloth0` | 0 | 0 |
| `ParamCloth1` | 0 | 0 |
| `ParamEyeBallForm` | 3125 | 3432 |
| `ParamHairFront` | 0 | 0 |
| `ParamHairFrontV` | 329 | 329 |
| `ParamSkirtL` | 0 | 0 |
| `ParamSkirtC` | 5506 | 161 |
| `ParamSkirtR` | 0 | 0 |
| `ParamSkirtT1` | 0 | 0 |
| `ParamAcc0` | 0 | 0 |
| `ParamAcc1` | 0 | 0 |
| `ParamAcc2` | 0 | 645 |
| `ParamAcc3` | 0 | 0 |
| `ParamAcc4` | 0 | 0 |
| `ParamAcc5` | 655 | 655 |
| `ParamAcc6` | 0 | 0 |
| `ParamAcc7` | 0 | 26 |

- Final browser evidence: `~/.cache/l2d-work/evidence/sweep-chibi-c3b/sheet.jpg`, `rest-face.png`, and the separate `sweep-chibi-c3b-emotions/` directory. The installed bundle has `model.moc3`, model manifest, physics, textures, expressions, and motions; no `.cmo3` or vendor files.

## C7 (2027-01-01): head seams by hidden-area painting

`gen-chibi-headwear.py` changes, each measured in `~/.cache/l2d-work/evidence/c7o/`:

- The front band mask keeps only the band (its largest piece; dark-blue edging only beside the teeth/cyan/pink or
  above the goggle's lower edge). It used to take dark fringe hair down to the chin, cut it from the face and fringe,
  and lose it as a see-through hole under the right brow, visible at rest since C5.
- Under the goggle band and a 10 px rim below it, the fringe is inpainted in hair colour instead of cut, so a head
  turn shows hair, not the band's outline doubled on the fringe.
- The pink underlayer sits behind the face, only in the two side areas (the left one starts inside the hood rim),
  runs on 8 px behind the side locks in each side's drawn pink, and the face is opened where the drawing is pink.
  The old cheek patch is gone. Fewer pink pieces leave 4 hair sections (`ParamHairSide4/5` no longer exist).
- Spots every layer left see-through inside her head (the hood's black gill stripes, the lining by the side locks)
  get the drawing's own pixels on the hood shell, and the shell runs on 16 px under the layers above it.

`check-chibi-seams.py` now also reports `largest_exposed_strip_px` (a changed light strip touching the ROI whose
surroundings match no spot of the rest frame within 24 px, found on the full frame, so moved drawing does not count)
and `largest_enclosed_hole_px` (see-through areas she encloses, from a green-backdrop copy of each frame).
`--max-strip N` exits 1 above N px.
