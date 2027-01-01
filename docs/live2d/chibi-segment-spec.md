# Tamsin chibi Live2D segment and anchor specification

All coordinates use the 832×1248 canonical source canvas, top-left origin. Normalized values are derived from pixel anchors. Character-left is viewer-right; character-right is viewer-left. L/R parameters are character-anatomical: `Param*` L = character-left (viewer-right), `Param*` R = character-right (viewer-left) — so the wink in `wink-s90008.png` (viewer-left eye closed) is `ParamEyeROpen`, never `ParamEyeLOpen`. Anchors are measured visual landmarks checked against the canonical source non-white mask (RGB any channel <245) and a pixel coordinate grid; hidden boundaries are flagged as uncertain.

**NO invented arm-bend segments.** Hands-out and thinking are whole-arm variants, not bends. C1 assigns only parameters already present in `guide-service/widget/live2d-driver.js` `RANGES`; no driver changes or range changes are part of C1.

## Backdrop and registration

Exactly 12 of the 13 authored pose/expression PNGs (canonical hands-out plus the 11 non-neutral s90 references) share one identical rounded cyberpunk street-scene card, approximately x49–735, y210–1080, and the same body/hood design. The thinking reference changes arm pose. `neutral-s90001.png` is the sole clean white-background base without a scene card. It is background, not character, and must be segmented out during rig work. `neutral-s90001.png` is a clean white-background facial baseline. Face references are not registered canonical body texture swaps.

## Segment table

| Segment ID | Source PNG(s) | Anchor px (normalized) | Parameter(s) | Order | Physics / notes |
|---|---|---|---|---:|---|
| `hood-back` | `hands-out-s91001.png` | (415, 340) (0.498798, 0.272436) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, `ParamBodyAngleX`, `ParamBodyAngleZ` | 10 | Head-parented shell; keep behind face, hair and teeth; small inertial lag. **Uncertain:** Shell boundary partly occluded by hair and face. |
| `hood-face-shell` | `hands-out-s91001.png` | (410, 260) (0.492788, 0.208333) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 20 | Follow head rigidly; retain overlap over forehead and cheek edges. **Uncertain:** Face-shell seam hidden beneath fringe and cheek hair. |
| `hood-fin` | `hands-out-s91001.png` | (694, 365) (0.834135, 0.292468) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 30 | Small delayed sway relative to hood shell; no new parameter in C1. **Uncertain:** Fin root obscured by shell; tip is visible. |
| `hood-eye-viewer-left` | `hands-out-s91001.png` | (184, 254) (0.221154, 0.203526) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 31 | Static hood decoration; follow shell. |
| `hood-eye-viewer-right` | `hands-out-s91001.png` | (505, 174) (0.606971, 0.139423) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 32 | Static hood decoration; follow shell. |
| `hood-teeth` | `hands-out-s91001.png` | (411, 224) (0.493990, 0.179487) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 33 | Follow shell; teeth overlap hairline only in front-facing pose. |
| `goggles-band` | `hands-out-s91001.png` | (415, 302) (0.498798, 0.241987) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 40 | Follow head; slight damped movement with front hair. **Uncertain:** Upper band edge partly under hood shell. |
| `hair-back` | `hands-out-s91001.png` | (421, 410) (0.506010, 0.328526) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, `ParamBreath` | 45 | Behind face and torso; low amplitude lag. |
| `hair-front` | `hands-out-s91001.png` | (416, 353) (0.500000, 0.282853) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 60 | Fringe follows head; short soft secondary motion. **Uncertain:** Fringe overlap obscures forehead boundary. |
| `hair-side-character-left` | `hands-out-s91001.png` | (548, 446) (0.658654, 0.357372) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 61 | Character-left side lock (viewer-right); low amplitude lag. **Uncertain:** Lock partly occludes ear/hood edge. |
| `hair-side-character-right` | `hands-out-s91001.png` | (276, 450) (0.331731, 0.360577) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 62 | Character-right side lock (viewer-left); low amplitude lag. **Uncertain:** Lock partly occludes hood edge. |
| `hair-pink-underlayer` | `hands-out-s91001.png` | (299, 456) (0.359375, 0.365385) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 63 | Keep attached to corresponding side locks; no independent range in C1. |
| `face-base` | `hands-out-s91001.png` | (416, 421) (0.500000, 0.337340) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 70 | Head-parented; all facial features share this compact deformer. **Uncertain:** Face perimeter partly covered by hair and hood. |
| `eye-white-character-left` | `hands-out-s91001.png` | (491, 405) (0.590144, 0.324519) | `ParamEyeLOpen`, `ParamEyeLSmile`, `ParamEyeBallX`, `ParamEyeBallY` | 80 | Character-left = viewer-right; eye window deforms locally. |
| `eye-iris-character-left` | `hands-out-s91001.png` | (490, 408) (0.588942, 0.326923) | `ParamEyeLOpen`, `ParamEyeLSmile`, `ParamEyeBallX`, `ParamEyeBallY` | 81 | Keep iris within white through full gaze range. |
| `eye-lid-character-left` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (491, 389) (0.590144, 0.311699) | `ParamEyeLOpen`, `ParamEyeLSmile` | 82 | Blink lid overlays iris. |
| `eye-white-character-right` | `hands-out-s91001.png` | (329, 411) (0.395433, 0.329327) | `ParamEyeROpen`, `ParamEyeRSmile`, `ParamEyeBallX`, `ParamEyeBallY` | 80 | Character-right = viewer-left; eye window deforms locally. |
| `eye-iris-character-right` | `hands-out-s91001.png` | (331, 414) (0.397837, 0.331731) | `ParamEyeROpen`, `ParamEyeRSmile`, `ParamEyeBallX`, `ParamEyeBallY` | 81 | Keep iris within white through full gaze range. |
| `eye-lid-character-right` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (330, 394) (0.396635, 0.315705) | `ParamEyeROpen`, `ParamEyeRSmile` | 82 | Blink lid overlays iris; wink source confirms viewer-left / character-right eye closed with `ParamEyeROpen=-1` (expression offset; composed final 0). |
| `brow-character-left` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (493, 372) (0.592548, 0.298077) | `ParamBrowLY`, `ParamBrowLForm` | 85 | Character-left = viewer-right; compact vertical/form travel. |
| `brow-character-right` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (326, 380) (0.391827, 0.304487) | `ParamBrowRY`, `ParamBrowRForm` | 85 | Character-right = viewer-left; compact vertical/form travel. |
| `cheek-blush-tears` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (416, 449) (0.500000, 0.359776) | `ParamCheek`, `ParamCheekPuff`, `ParamAngleX`, `ParamAngleY`, `ParamAngleZ` | 88 | Use sparse overlays for blush/tears; do not bake scene card into face overlays. |
| `mouth-closed` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthForm`, `ParamMouthOpenY` | 90 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-A` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthOpenY`, `ParamMouthForm` | 91 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-I` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthOpenY`, `ParamMouthForm` | 92 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-U` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthOpenY`, `ParamMouthForm`, `ParamMouthO` | 93 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-E` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthOpenY`, `ParamMouthForm` | 94 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-O` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthOpenY`, `ParamMouthForm`, `ParamMouthO` | 95 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `mouth-pout` | `blink-s90012.png`, `happy-s90002.png`, `joy-s90003.png`, `laugh-s90006.png`, `neutral-s90001.png`, `pout-s90005.png`, `sad-s90010.png`, `smirk-s90004.png`, `surprised-s90007.png`, `talk-s90011.png`, `thinking-s90009.png`, `wink-s90008.png` | (414, 475) (0.497596, 0.380609) | `ParamMouthPout`, `ParamMouthForm` | 96 | Local mouth mesh; use existing vowel and form ranges; keep scale restrained. |
| `neck` | `hands-out-s91001.png` | (414, 535) (0.497596, 0.428686) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, `ParamBreath` | 100 | Tuck under face and hoodie collar. |
| `chest` | `hands-out-s91001.png` | (416, 606) (0.500000, 0.485577) | `ParamBreath`, `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | 105 | Follow torso sway; maintain necklace registration. |
| `necklace` | `hands-out-s91001.png` | (414, 549) (0.497596, 0.439904) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, `ParamBreath` | 110 | Follow neck/chest with slight secondary swing. |
| `hoodie-torso` | `hands-out-s91001.png` | (417, 704) (0.501202, 0.564103) | `ParamBreath`, `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | 120 | Main body mass; breath scale/translation should be subtle. |
| `hoodie-pocket` | `hands-out-s91001.png` | (416, 758) (0.500000, 0.607372) | `ParamBreath`, `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | 125 | Empty front pocket remains visible in canonical pose. |
| `hoodie-drawstrings` | `hands-out-s91001.png` | (416, 651) (0.500000, 0.521635) | `ParamBreath`, `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | 130 | Short secondary swing; preserve ends and grommet alignment. |
| `sleeve-character-right` | `hands-out-s91001.png` | (229, 753) (0.275240, 0.603365) | `ParamBodyAngleX`, `ParamBodyAngleZ`, `ParamBreath` | 140 | Canonical hands-out whole-arm silhouette; no elbow bend segment. |
| `arm-character-right-hand` | `hands-out-s91001.png` | (207, 875) (0.248798, 0.701122) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 145 | Canonical visible hand at side; keep wrist/cuff attached. |
| `sleeve-character-left` | `hands-out-s91001.png` | (602, 752) (0.723558, 0.602564) | `ParamBodyAngleX`, `ParamBodyAngleZ`, `ParamBreath` | 140 | Canonical hands-out whole-arm silhouette; no elbow bend segment. |
| `arm-character-left-hand` | `hands-out-s91001.png` | (624, 875) (0.750000, 0.701122) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 145 | Canonical visible hand at side; keep wrist/cuff attached. |
| `arm-variant-pocketed-default` | `neutral-s90001.png` | (416, 813) (0.500000, 0.651442) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 146 | Legacy expression references place both hands in hoodie pockets; treat as a discrete whole-arm variant, not a bend. |
| `arm-variant-hands-out` | `hands-out-s91001.png` | (416, 815) (0.500000, 0.653045) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 146 | Use complete canonical arms-down pose; both hands visible. Discrete whole-arm variant, not a bend. |
| `arm-variant-thinking-chin-hand` | `thinking-s90009.png` | (416, 472) (0.500000, 0.378205) | `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, `ParamEyeBallX`, `ParamEyeBallY`, `ParamBrowLY`, `ParamBrowRY` | 147 | Discrete whole-arm pose: one hand at chin, other pocketed; gaze/brow pose. Not a bend. |
| `cargo-shorts` | `hands-out-s91001.png` | (416, 957) (0.500000, 0.766827) | `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ` | 150 | Follow torso/hip with short travel; preserve leg connections. |
| `cargo-pocket-character-right` | `hands-out-s91001.png` | (269, 965) (0.323317, 0.773237) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 155 | Character-right = viewer-left; attached to shorts. |
| `cargo-pocket-character-left` | `hands-out-s91001.png` | (557, 965) (0.669471, 0.773237) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 155 | Character-left = viewer-right; attached to shorts. |
| `sock-character-right` | `hands-out-s91001.png` | (290, 1080) (0.348558, 0.865385) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 160 | Keep ankle and shoe planted. |
| `sock-character-left` | `hands-out-s91001.png` | (548, 1080) (0.658654, 0.865385) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 160 | Keep ankle and shoe planted. |
| `shoe-character-right` | `hands-out-s91001.png` | (290, 1159) (0.348558, 0.928686) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 170 | Grounded foot; no independent leg parameter in current RANGES. |
| `shoe-character-left` | `hands-out-s91001.png` | (552, 1158) (0.663462, 0.927885) | `ParamBodyAngleX`, `ParamBodyAngleZ` | 170 | Grounded foot; no independent leg parameter in current RANGES. |

## PNG disposition

| PNG | Base disposition | Face disposition | Arm disposition | Body / usable-for |
|---|---|---|---|---|
| `hands-out-s91001.png` | canonical full-body base; shared body/hood design; scene card is background | neutral-like facial appearance only; not expression texture swap | canonical both-hands-at-sides pose | canonical body and outfit; pose/texture source for all drawable body segments; backdrop must be segmented out |
| `blink-s90012.png` | both-eyes-closed face source | both-eyes-closed face source | pocketed arms in s90002-s90012 references | shared scene card; blink lid/eye reference |
| `happy-s90002.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `joy-s90003.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `laugh-s90006.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `neutral-s90001.png` | clean facial baseline | clean facial baseline | pocketed arms | plain white background; no scene card; expression comparison only; not body/texture source |
| `pout-s90005.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `sad-s90010.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `smirk-s90004.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `surprised-s90007.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `talk-s90011.png` | face/mouth morph source | face/mouth morph source | pocketed arms in s90002-s90012 references | shared scene card; facial feature and expression source only; no body texture swap |
| `thinking-s90009.png` | face plus gaze/brow pose | face plus gaze/brow pose | thinking chin-hand variant | shared scene card; face pose reference; chin-hand is a discrete whole-arm variant; not canonical body base |
| `wink-s90008.png` | one-eye-closed face source | one-eye-closed face source | pocketed arms in s90002-s90012 references | shared scene card; wink face reference; viewer-left / character-right eye is closed; driver `ParamEyeROpen=-1` (expression offset; composed final 0) |
| `hands-out-alpha-s91001.png` | derived matting/test output; not one of 13 authored pose/expression PNGs | none | none | derived foreground/matting evidence; do not use as authored face/body reference; C2 matting review only; inspect against canonical source before using alpha |
| `hands-out-white-s91001.png` | derived matting/test output; not one of 13 authored pose/expression PNGs | none | none | derived foreground/matting evidence; do not use as authored face/body reference; C2 matting review only; inspect against canonical source before using alpha |

## Chibi proportions and C2 checks

- Head plus hood dominates the upper approximately 55% of the 1248 px frame; verify against the final model bounds in C2.
- Torso reads as one hoodie mass; legs and shoes are short relative to the head and torso.
- `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`, and `ParamBodyAngleX/Y/Z` ranges from the existing driver must be re-validated for chibi in C2. Do not change `RANGES` in C1.
- Keep shoes grounded and torso breath subtle. Local face and tiny mouth travel should be restrained.

## Open questions for C2

- Which matte pipeline yields the cleanest transparent character edge where the shared scene card touches hood and shoes? The source RGB images do not provide clean alpha.
- Confirm segment topology, mesh boundaries, and seam coverage from the final cutout; hair/hood/face overlap occludes some source boundaries.
- Re-validate chibi Angle and BodyAngle travel, plus gaze limits, with a rendered parameter sweep before shipping.
- Decide whether expression references are reconstructed as localized face meshes or retained as expression textures after registration; they are not canonical body swaps.
- Confirm whether the two derived alpha/test PNGs are retained as C2 evidence or removed from the read-only source directory by its owner.
