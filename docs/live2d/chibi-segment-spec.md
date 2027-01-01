# Tamsin chibi art audit and segment/anchor spec

Pixel coordinates use the 832×1248 `hands-out-s91001.png` canvas, origin at upper left. Anchors below are measured from the displayed source art to about ±10 px; they are starting pivots for the first rig pass, not pixel-perfect mesh vertices. Anatomical L/R means Tamsin's left/right (her left is viewer-right). Keep the complete canvas and source registration for all pieces.

## 1. Art audit

All 13 files are RGB 832×1248. `hands-out-s91001.png` is the only pose source. All s90 files are older face/mouth references and are not registered to the canonical body pose.

| PNG | Role | Background | Hands | Identity consistency | Expression delta vs neutral (eyes; brows; mouth; cheeks; tilt) |
|---|---|---|---|---|---|
| `hands-out-s91001.png` | **Pose base** | Neon city panel with white outer margin; character overlaps panel at hood/fin and shoes | Both visible, down beside body; pocket empty | Canonical: teal shark hood with teeth/fin and eyes, dark purple hair with magenta ends/cyan accents, blue goggles, teal hoodie, olive cargo shorts, white socks, black/white shoes with pink and cyan | Neutral-like open eyes; relaxed brows; tiny closed mouth; light cheek tint; nearly level. Face reference only by visual likeness, not texture registration. |
| `blink-s90012.png` | Face ref | Neon city panel | Pocketed | Hood, goggles, hair palette, hoodie, shorts and shoes match; no material identity change | Both eyes closed; brows relaxed; closed small mouth; faint cheek tint; level. |
| `happy-s90002.png` | Face ref | Neon city panel | Pocketed | Same palette and outfit silhouette; panel and pose are older | Eyes closed smiling arcs; brows relaxed/raised; broad closed smile; stronger cheek tint; slight tilt. |
| `joy-s90003.png` | Face ref | Neon city panel | Pocketed | Same hood, hair, goggles and outfit colors | Eyes squeezed into happy arcs; brows lifted; open delighted smile; flushed cheeks; slight tilt. |
| `laugh-s90006.png` | Face ref | Neon city panel | Pocketed | Same identity; expression occludes some face detail | Eyes shut; brows lifted; very wide open laugh; strong blush; head tipped back. |
| `neutral-s90001.png` | Face ref / facial baseline | Plain white (only s90 on white) | Pocketed | Same character palette and outfit; full-body but hands pocketed and not registered to the hands-out pose | Open eyes; even brows; tiny closed mouth; soft cheek tint; nearly level. Use for expression comparison, not body or texture swap. |
| `pout-s90005.png` | Face ref | Neon city panel | Pocketed | Same identity palette and clothing | Eyes lowered/soft; brows drawn upward toward center; small downturned/pursed mouth; flushed cheeks; slight tilt. |
| `sad-s90010.png` | Face ref | Neon city panel | Pocketed | Same hood/hair/outfit; shadows differ with expression | Heavy/lowered lids; inner brows lifted; small downturned mouth; muted cheek tint; head angled down. |
| `smirk-s90004.png` | Face ref | Neon city panel | Pocketed | Same identity; goggles remain at hairline | Asymmetric half-lidded eyes; one brow more arched; one-sided closed smirk; cheek tint; slight tilt. |
| `surprised-s90007.png` | Face ref | Neon city panel | Pocketed | Same colors and outfit | Very wide round eyes; high brows; round open O mouth; visible cheek tint; level to slightly raised head. |
| `talk-s90011.png` | Face/mouth ref | Neon city panel | Pocketed | Same identity and outfit; useful for open-mouth shape only | Open attentive eyes; mildly raised brows; open speaking mouth; light cheek tint; near level. |
| `thinking-s90009.png` | Face ref only (pose rejected) | Neon city panel | One hand raised to chin, other pocketed | Same identity; hand pose is unique and incompatible with canonical arm pose | Eyes glance upward; brows slightly gathered; small pensive mouth; cheek tint; slight tilt. Do not use its hand/body. |
| `wink-s90008.png` | Face ref | Neon city panel | Pocketed | Same identity palette and outfit | One eye closed, other open; brows relaxed; small smile; faint cheek tint; slight tilt. |

## 2. Matting the canonical pose

Preferred: redraw `hands-out-s91001.png` with the character unchanged on a uniform medium-grey field, retaining canvas size and placement. Run the kit's pair mode, `cutout.py <grey-redraw.png>+<hands-out-s91001.png> <out.png>`. The grey redraw supplies silhouette and edge/mask evidence; original pixels are retained inside. Do not key white: the white is an outer margin around a rectangular neon panel, and the subject overlaps that panel at the hood fin/top and shoes.

Fallback: run BiRefNet on the original to get a subject mask, manually trace/refine the mask where subject contours cross the panel, then unmix the panel colour from antialiased edge pixels. Preserve the actual white margin as transparent too. Do not treat the panel rectangle as a background colour key because it touches/overlaps the character.

Inspect alpha and composite over both white and dark checkerboard at 100%: teeth and jaw, hoodie drawstrings and their light highlights, white socks, hood top/fin where it crosses the panel edge, and every shoe edge. Reject white/panel-coloured fringe, clipped outlines, holes, and accidental removal of white teeth, strings, or socks. Keep the grey redraw, source, mask and final cutout separately; source art remains read-only.

## 3. Drawable segments and anchors

`Head` deformer follows `ParamAngleX/Y/Z`; `Body` follows `ParamBodyAngleX/Y/Z` and `ParamBreath`. Pivots are in source-canvas pixels. Expected layer names are proposed stable See-through split labels (not claimed to be generated output); split/repair must preserve these separations. Where one painted source region must become multiple drawables, duplicate/cut only within the same canonical base and paint hidden overlap behind it.

| Drawable segment | Anchor (x,y) | Parent deformer | Driving parameter(s) | Expected See-through layer | Source PNG |
|---|---:|---|---|---|---|
| Face | (405, 447) | Head | `ParamAngleX/Y/Z`; face expression keys below | face | hands-out-s91001.png; s90001.png face reference |
| Eye white L | (485, 407) | Head/Face | `ParamEyeLOpen`, `ParamEyeLSmile`, `ParamEyeBallX/Y` | eye_white_L | hands-out-s91001.png + s90001.png |
| Iris L | (485, 409) | Head/Face | `ParamEyeLOpen`, `ParamEyeBallX/Y`, `ParamEyeBallForm` | iris_L | hands-out-s91001.png + s90001.png |
| Lash L | (485, 407) | Head/Face | `ParamEyeLOpen`, `ParamEyeLSmile` | eyelash_L | hands-out-s91001.png + s90001.png |
| Eye white R | (310, 421) | Head/Face | `ParamEyeROpen`, `ParamEyeRSmile`, `ParamEyeBallX/Y` | eye_white_R | hands-out-s91001.png + s90001.png |
| Iris R | (310, 422) | Head/Face | `ParamEyeROpen`, `ParamEyeBallX/Y`, `ParamEyeBallForm` | iris_R | hands-out-s91001.png + s90001.png |
| Lash R | (310, 421) | Head/Face | `ParamEyeROpen`, `ParamEyeRSmile` | eyelash_R | hands-out-s91001.png + s90001.png |
| Brow L | (487, 373) | Head/Face | `ParamBrowLY`, `ParamBrowLForm` | eyebrow_L | hands-out-s91001.png + s90001.png |
| Brow R | (313, 388) | Head/Face | `ParamBrowRY`, `ParamBrowRForm` | eyebrow_R | hands-out-s91001.png + s90001.png |
| Mouth | (401, 477) | Head/Face | `ParamMouthOpenY`, `ParamMouthForm`, `ParamMouthO`, `ParamMouthPout` | mouth | hands-out-s91001.png; s90001.png baseline; s90002.png–s90012.png face/mouth targets |
| Nose | (384, 436) | Head/Face | `ParamAngleX/Y/Z` | nose | hands-out-s91001.png + s90001.png |
| Fringe | (404, 337) | Head | `ParamAngleX/Y/Z`, hair physics outputs | hair_front | hands-out-s91001.png + s90001.png |
| Side hair L | (528, 456) | Head | `ParamAngleX/Y/Z`, hair physics outputs | hair_side_L | hands-out-s91001.png + s90001.png |
| Side hair R | (267, 468) | Head | `ParamAngleX/Y/Z`, hair physics outputs | hair_side_R | hands-out-s91001.png + s90001.png |
| Back hair | (404, 482) | Head | `ParamAngleX/Y/Z`, hair physics outputs | hair_back | hands-out-s91001.png + s90001.png |
| Hood shell | (444, 214) | Head | `ParamAngleX/Y/Z`; hood physics outputs | hood_shell | hands-out-s91001.png |
| Hood fin | (689, 323) | Head/Hood | `ParamAngleX/Y/Z`; hood physics outputs | hood_fin | hands-out-s91001.png |
| Hood teeth/jaw | (407, 295) | Head/Hood | `ParamAngleX/Y/Z`; `ParamMouthOpenY` only if jaw is intentionally coupled | hood_teeth_jaw | hands-out-s91001.png |
| Hood eyes | (507, 129) | Head/Hood | `ParamAngleX/Y/Z`; hood physics outputs | hood_eyes | hands-out-s91001.png |
| Goggles | (399, 284) | Head | `ParamAngleX/Y/Z` | glasses | hands-out-s91001.png + s90001.png |
| Hoodie body | (409, 718) | Body | `ParamBodyAngleX/Y/Z`, `ParamBreath` | topwear | hands-out-s91001.png |
| Drawstrings | (380, 647) | Body/Hoodie | `ParamBodyAngleX/Y/Z`, `ParamBreath` | drawstrings (split from topwear) | hands-out-s91001.png |
| **Empty front pocket** | (411, 761) | Body/Hoodie | `ParamBodyAngleX/Y/Z`, `ParamBreath`; no hand occupancy parameter | hoodie_pocket_front | hands-out-s91001.png |
| Upper arm L | (582, 625) | Body/Arm L | `ParamArmLA` | arm_L_upper | hands-out-s91001.png |
| Forearm L | (635, 774) | Body/Arm L | `ParamArmLB` | arm_L_forearm | hands-out-s91001.png |
| Cuff/sleeve L | (634, 840) | Body/Arm L | `ParamArmLA`, `ParamArmLB` | sleeve_L_cuff | hands-out-s91001.png |
| Hand L | (627, 889) | Body/Arm L | `ParamArmLB` | hand_L | hands-out-s91001.png |
| Upper arm R | (224, 625) | Body/Arm R | `ParamArmRA` | arm_R_upper | hands-out-s91001.png |
| Forearm R | (190, 773) | Body/Arm R | `ParamArmRB` | arm_R_forearm | hands-out-s91001.png |
| Cuff/sleeve R | (185, 840) | Body/Arm R | `ParamArmRA`, `ParamArmRB` | sleeve_R_cuff | hands-out-s91001.png |
| Hand R | (199, 889) | Body/Arm R | `ParamArmRB` | hand_R | hands-out-s91001.png |
| Shorts + cargo pockets | (409, 964) | Body | `ParamBodyAngleX/Y/Z`; proposed `ParamLegLX/RX` only for hip follow | legwear (split cargo pockets if they need parallax) | hands-out-s91001.png |
| Leg L | (480, 1020) | Body/Leg L | proposed `ParamLegLX` | leg_L | hands-out-s91001.png |
| Leg R | (321, 1020) | Body/Leg R | proposed `ParamLegRX` | leg_R | hands-out-s91001.png |
| Socks | (405, 1081) | Body/Leg L+R | `ParamLegLX/RX` | legwear_sock_L/R | hands-out-s91001.png |
| Shoe L | (553, 1169) | Body/Leg L | `ParamLegLX` | footwear_L | hands-out-s91001.png |
| Shoe R | (278, 1169) | Body/Leg R | `ParamLegRX` | footwear_R | hands-out-s91001.png |

## 4. Parameter contract and expression references

All existing `RANGES` keys are retained with the exact driver ranges. The cowboy CDI already contains `ParamArmLA/LB/RA/RB`, but the widget `RANGES` object does not; add these to the chibi contract at ±10° (the cowboy arm raise motion reaches 10). Add leg bend keys at ±10° and hood outputs at ±1 as proposed chibi parameters. Hair output keys already exist on the cowboy CDI and use normalized ±1 outputs. Hood/hair outputs are physics-driven values, not user-facing expression controls. Pocket remains static/empty; no pocket state key is needed.

| Parameter(s) | Range | Segments driven |
|---|---:|---|
| `ParamEyeLOpen`, `ParamEyeROpen` | [0,1] each | Eye whites, irises, lashes |
| `ParamEyeLSmile`, `ParamEyeRSmile` | [0,1] each | Eye whites, irises, lashes |
| `ParamEyeBallX`, `ParamEyeBallY` | [-1,1] each | Both irises; slight eye-window follow |
| `ParamEyeBallForm` | [-1,1] (CDI only; not in RANGES) | Both irises |
| `ParamBrowLY`, `ParamBrowRY`, `ParamBrowLForm`, `ParamBrowRForm` | [-1,1] each | Matching brows |
| `ParamMouthForm` | [-1,1] | Mouth |
| `ParamMouthOpenY`, `ParamMouthO`, `ParamMouthPout` | [0,1] each | Mouth |
| `ParamCheek`, `ParamCheekPuff` | [0,1] each | Face cheek marks/volume |
| `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | [-30,30] each | Entire Head tree: face, hair, goggles, hood |
| `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | [-10,10] each | Body tree; legs remain connected to feet |
| `ParamBreath` | [0,1] | Hoodie/torso and subtle head/shoulder rise |
| `ParamArmLA`, `ParamArmLB`, `ParamArmRA`, `ParamArmRB` | [-10,10] each (proposed; existing CDI IDs) | Upper arm and forearm/cuff/hand of corresponding side |
| `ParamLegLX`, `ParamLegRX` | [-10,10] each (proposed) | Corresponding leg, sock and shoe; shorts hip follow |
| `ParamHairFront`, `ParamHairFront2`, `ParamHairBack`, `ParamHairBack2`, `ParamHairFrontV`, `ParamHairBackV` | [-1,1] each; physics outputs (existing CDI IDs) | Fringe, side hair, back hair |
| `ParamHoodFin`, `ParamHoodSideL`, `ParamHoodSideR` | [-1,1] each (proposed physics outputs) | Hood fin and side shell; derive from head/body motion |

The driver currently exposes 23 `RANGES` keys: the rows above cover each exactly. `ParamEyeBallForm` is present in the cowboy CDI but absent from `RANGES`; the kit's rig uses it for iris shape, so expose it for the chibi. Arm IDs likewise exist in the CDI but require explicit widget ranges. Avoid exposing skirt parameters for this shorts outfit.

| EXPR key | Reference target / disposition |
|---|---|
| `neutral` | `neutral-s90001` baseline; canonical pose/art remains hands-out |
| `happy` | `happy-s90002` |
| `joy` | `joy-s90003` |
| `laugh` | `laugh-s90006` |
| `tsundere` | `smirk-s90004` as nearest asymmetrical brow/eye target |
| `smug` | `smirk-s90004` |
| `teasing` | `smirk-s90004` |
| `embarrassed` | `pout-s90005` as nearest blush/eye target |
| `pout` | `pout-s90005` |
| `angry` | No exact angry PNG; `pout-s90005` is only a nearby brow/mouth reference, not a match |
| `surprised` | `surprised-s90007` |
| `wink` | `wink-s90008` |
| `sad` | `sad-s90010` |
| `sigh` | `sad-s90010` as nearest lowered-eye target |
| `whisper` | `talk-s90011` for mouth-open target; no whisper-specific PNG |

Image disposition: `hands-out-s91001.png` is the sole body/pose source; `neutral-s90001` is face baseline only; the other 11 s90 files are face/mouth references only. `thinking-s90009` is explicitly rejected as a pose source because its raised hand conflicts with canonical arms-down; `blink-s90012` informs a both-eyes-closed face target, and `talk-s90011` informs mouth movement. None of the 12 old images is a direct body texture swap. `angry`, `sigh`, and `whisper` have no exact target image; do not invent equivalence.

## 5. Chibi proportions vs cowboy rig

- Head is about 45% of total figure height, so head motion needs a compact head deformer and smaller feature travel than the cowboy bust.
- The shark hood is the dominant mass over head and shoulders. Hood shell, fin, eyes, teeth/jaw, hair and goggles need an explicit draw order and overlap; a single hair/hood layer will expose seams during head turns.
- Limbs are short. Arm bends must use the visible hands-out limbs, with sleeve/cuff/hand pivots close together and low angle ranges; do not transplant cowboy arm arcs unchanged.
- This is a full-body 1248 px composition, unlike the waist-up cowboy crop. Body sway must preserve shoe grounding and leg-to-short continuity; do not let body motion drag legs or shoes independently.
- The mouth is tiny at rest. Keep open/pout deformation local and restrained; older mouth PNGs are expression references only because they are not registered to this pose.
- Arms hang straight down. Keep empty pocket visible and independently drawable; do not put hands into it or inherit the old pocketed-arm posture.

## REPORT

- Files changed: `docs/live2d/chibi-segment-spec.md` (new).
- Commands run: source image inventory and dimension audit (13 PNGs, all 832×1248 RGB); contact sheet render and visual inspection; read `live2d-driver.js`, cowboy `model.cdi3.json`, kit `SKILL.md`, `README.md`, and `scripts/cutout.py`; `graphify explain/path` (both reported graph file absent); `recall` (command unavailable); `ctxpack identify/build` (invoked; no output returned).
- Relevant check: pending at authoring time; run a structural assertion for all requested sections, every segment row's anchor/parameter/source, and the full image inventory before handoff.
- Open questions: confirm exact See-through layer labels after the actual split; tune proposed arm/leg/hood ranges against a rendered chibi sweep; identify exact anger/sigh/whisper artwork if those expressions need dedicated targets.
