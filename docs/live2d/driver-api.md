# Live2D driver API

`AfterlifeLive2DLoader.create(element, { model, motion, reduced })` resolves to the public `L2D` driver. The widget still defaults to `avatars/tamsin/live2d-cowboy/model.model3.json`.

## Methods

- `setEmotion(name)` selects an expression and fades it in. Unknown names select `neutral`.
- `setLipState(state)` supplies the current lipsync state. `state` is `{ weights: { closed?, A?, I?, U?, E?, O? }, open, active?, patch? }`; shape weights are normalized by the driver and `open` is a 0–1 gain. `active` enables talking-mouth blend; `patch` is its 0–1 blend amount. Pass `null` to clear it.
- `setGaze(x, y)` sets normalized gaze coordinates; each axis is clamped to [-1, 1] during idle update.
- `setMotion(level)` selects `full`, `calm`, or `rest`. Unknown levels fall back to `full`.
- `setReduced(boolean)` selects `rest` or `full`.
- `setVisible(boolean)` pauses rendering while false.
- `setParam(id, value)` sets a persistent, clamped override for a parameter present in the model. Unknown or absent IDs are ignored.
- `setParams({ id: value, ... })` sets several overrides.
- `clearParam(id)` removes one override; `clearParams()` removes all overrides.
- `getParam(id)` returns the live model value, or `undefined` when the parameter is absent.
- `params()` returns present supported parameters as `{ id, min, max, default, value }` records.
- `destroy()` removes the model and driver resources.
- `model` is a getter for the loaded Pixi Live2D model; `motion` is a getter for the current motion level.

Explicit overrides win over idle, expression, and mouth composition, including in `rest` reduced-motion mode. They are written in `afterMotionUpdate`, before physics, so driven head/body values still feed hair and other physics. Physics output parameters (hair, skirt, and accessories) can be overridden, but physics writes them afterward and replaces the override.

## Parameters

All supported parameters have default 0 except `ParamEyeLOpen` and `ParamEyeROpen`, whose default is 1. Parameters are written only when the loaded model contains them. Arm and leg IDs below use the rig's [-10, 10] ranges; the range is the driver clamp, while the pose effect depends on the model's keyforms.

| ID | Range | Segment moved |
|---|---:|---|
| `ParamAngleX` | [-30, 30] | Head yaw; head-parented hood, hair, face, eyes, brows, and mouth follow. |
| `ParamAngleY` | [-30, 30] | Head nod; head-parented features follow. |
| `ParamAngleZ` | [-30, 30] | Head roll; head-parented features follow. |
| `ParamBodyAngleX` | [-10, 10] | Body sway, with dependent hair, skirt, and accessory physics. |
| `ParamBodyAngleY` | [-10, 10] | Body vertical/bob deformation. |
| `ParamBodyAngleZ` | [-10, 10] | Body lean, with dependent hair, skirt, and accessory physics. |
| `ParamBreath` | [0, 1] | Body breathing; hair may also use it. |
| `ParamEyeLOpen` | [0, 1] | Viewer-left eye white, iris window, and lid. |
| `ParamEyeROpen` | [0, 1] | Viewer-right eye white, iris window, and lid. |
| `ParamEyeLSmile` | [0, 1] | Viewer-left eye smile/lid shape. |
| `ParamEyeRSmile` | [0, 1] | Viewer-right eye smile/lid shape. |
| `ParamEyeBallX` | [-1, 1] | Both irises, horizontal gaze. |
| `ParamEyeBallY` | [-1, 1] | Both irises, vertical gaze. |
| `ParamEyeBallForm` | [-1, 1] | Iris size/form. |
| `ParamBrowLY` | [-1, 1] | Viewer-left brow height. |
| `ParamBrowRY` | [-1, 1] | Viewer-right brow height. |
| `ParamBrowLForm` | [-1, 1] | Viewer-left brow form. |
| `ParamBrowRForm` | [-1, 1] | Viewer-right brow form. |
| `ParamCheek` | [0, 1] | Blush/tear sparse overlays. |
| `ParamCheekPuff` | [0, 1] | Cheek shape. |
| `ParamMouthForm` | [-1, 1] | Mouth smile/frown form. |
| `ParamMouthOpenY` | [0, 1] | Mouth opening and open-mouth geometry. |
| `ParamMouthO` | [0, 1] | O-mouth form. |
| `ParamMouthPout` | [0, 1] | Pout mouth form. |
| `ParamArmLA` | [-10, 10] | Character-left shoulder/upper-arm swing. |
| `ParamArmLB` | [-10, 10] | Character-left elbow/forearm bend. |
| `ParamArmRA` | [-10, 10] | Character-right shoulder/upper-arm swing. |
| `ParamArmRB` | [-10, 10] | Character-right elbow/forearm bend. |
| `ParamLegLB` | [-10, 10] | Viewer-left knee bend (kit knee, leg comes in front). |
| `ParamLegRB` | [-10, 10] | Viewer-right knee bend. |
| `ParamLegLX` | [-10, 10] | Viewer-left hip slide; legs, socks and shoes follow, shorts hip-follow. |
| `ParamLegRX` | [-10, 10] | Viewer-right hip slide. |
| `ParamLegLA` | [-10, 10] | Viewer-left whole-leg swing about the hip. |
| `ParamLegRA` | [-10, 10] | Viewer-right whole-leg swing about the hip. |
| `ParamHandL` | [-10, 10] | Character-left wrist bend: hand and cuff edge turn about the wrist (kit patch `tools/live2d/patches/`). |
| `ParamHandR` | [-10, 10] | Character-right wrist bend. |
| `ParamBustY` | [-1, 1] | Chest bounce physics output. |
| `ParamCloth0`, `ParamCloth1` | [-1, 1] | Garment appendage physics outputs (chibi: hood/sleeve swing). |
| `ParamHairFront` | [-1, 1] | Front hair physics output. |
| `ParamHairFront2` | [-1, 1] | Secondary front hair physics output. |
| `ParamHairBack` | [-1, 1] | Back hair physics output. |
| `ParamHairBack2` | [-1, 1] | Secondary back hair physics output. |
| `ParamHairFrontV` | [-1, 1] | Vertical front hair physics output. |
| `ParamHairBackV` | [-1, 1] | Vertical back hair physics output. |
| `ParamSkirtL` | [-1, 1] | Left skirt physics output. |
| `ParamSkirtC` | [-1, 1] | Center skirt physics output. |
| `ParamSkirtR` | [-1, 1] | Right skirt physics output. |
| `ParamSkirtT1` | [-1, 1] | Upper skirt physics output. |
| `ParamAcc0`–`ParamAcc7` | [-1, 1] | Accessory physics outputs 0 through 7. |

The chibi segment spec defines head, hood, hair, face, eyes, brows, cheeks, and mouth ownership. Arm meanings follow the rig's `ParamArm?A`/`?B` controls (shoulder/elbow) plus `ParamHand?` (wrist, chibi only). Legs take `ParamLeg?X` (hip) plus `ParamLeg?B` (knee). The kit-built chibi model also carries `ParamSkirt*`, `ParamAcc0`–`6` and `ParamFx*` ids (physics outputs / expression marks). Models without a listed ID skip it.

## Left / right

The kit rigs do not use one convention. Measured on the chibi (centre of the changed pixels, 2027-01-01) and matching the cowboy eyes:

| Parameters | `L` moves | `R` moves |
|---|---|---|
| `ParamEye*`, `ParamBrow*` | viewer-left | viewer-right |
| `ParamLeg*` | viewer-left | viewer-right |
| `ParamArm*`, `ParamHand*` | viewer-right (character-left) | viewer-left (character-right) |

## Expressions

`setEmotion` accepts: `neutral`, `happy`, `joy`, `laugh`, `tsundere`, `smug`, `teasing`, `embarrassed`, `pout`, `angry`, `surprised`, `thinking`, `wink`, `sad`, `sigh`, `whisper`, `talk`, and `blink`. The wink closes the viewer-left eye (`ParamEyeLOpen`: the kit rigs name L/R by viewer side); `blink` closes both. Happy/laugh use both eye-smile controls; laugh also opens the mouth fully, adds blush, and tilts the head back. Surprised opens both eyes and mouth and shrinks the irises to expose more eye white. Thinking looks up toward viewer-right with narrowed eyes, asymmetric brows, a small pout, and a tilted, slightly turned head. Joy adds sparkle; pout/sad use tear effects. `talk` supplies a wide idle mouth target, while active lipsync blends over expression mouth values.

On the chibi rig, `ParamMouthOpenY` tops out at `1`, and the rig has no separate mouth-size or fang control; the open/O mouths are built at `MOUTH_SIZE=2.0` (the chibi default in `build-tamsin.sh`, was 1.4) so laugh and talk open wide at face scale. Laugh still renders a little smaller than the s90006 target.

## Motion levels

- `full`: full idle sway, breath, gaze, and blinks.
- `calm`: damped body/head/arm sway and gaze, with breath and blinks.
- `rest`: zero idle sway, gaze, and breath, with blinks; the thinking expression retains its small fixed head tilt. Explicit parameter overrides still apply.

## Examples

```js
L2D.setEmotion('happy');
L2D.setLipState({ weights: { A: 0.7, O: 0.3 }, open: 0.8, active: true, patch: 1 });
L2D.setMotion('calm');
L2D.setParams({ ParamArmLB: 4, ParamEyeBallX: -0.4 });
console.log(L2D.params());
L2D.clearParam('ParamArmLB');
L2D.clearParams();
```
