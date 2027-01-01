# C4 REVIEW — Tamsin chibi rig (evidence per parameter + expression disposition)

Date: 2026-12-31. Reviewer: orchestra-goblin (independent re-run, not the C3 diff).
Branch: `feat/live2d-pivot`, HEAD `c579e25` (clean tree at review start).
Evidence root: `~/.cache/l2d-work/evidence/` — `sweep-chibi-c3b/` (C3), `c4-review/` (this review),
`c4/emotions/` (clean reference emotion set), `sweep-cowboy/` + `c4-review/cowboy/` (regression).

## Verdict: NO-GO

The rig loads, every non-physics segment moves, and the tests are green — but four driver
parameters do not exist in the chibi `.moc3`, six physics outputs are dead in both independent
sweeps, and the `joy`/`laugh` emotions render a closed mouth against open-mouth source art.
This is a C5 fix list, not a re-rig. Details and acceptance numbers per item below.

## Method (what was actually run)

- Fresh sweeps with `/usr/bin/python3 tools/live2d/sweep.py` (the repo `.venv` has no
  `playwright` — a report that says `.venv/bin/python` for the sweep is wrong; user-site
  `/usr/bin/python3` is the interpreter that works):
  - `chibi` → `c4-review/chibi`: **53 params, 0 console errors, exit 1** (dead extremes).
  - `chibi --emotions` → `c4-review/chibi-emotions`: **16 emotions, 0 console errors**.
  - `cowboy` → `c4-review/cowboy`: **46 params, 0 console errors, exit 1**.
- Headless load: `live2d-stage.html?model=chibi&freeze=1` via Playwright (swiftshader).
- Pixel gate = **min vs max screenshot directly** (`ImageChops.difference`, threshold >16).
  The sweep's own default-reference numbers are *not* trusted alone: the default frame is
  captured 400 ms after `clearParam`, while `rest` still blinks (every 2.5–6 s) and physics
  integrates continuously, so the default frame flips between runs (e.g. `ParamEyeLOpen`
  default-reference 2,914 px in C3 vs 1,097,607 px in this re-run — the min/max screenshots
  themselves are byte-identical between runs). Min→max is the reproducible signal; both
  runs are tabulated so a flip is visible instead of averaged away.
- `params()` stability: called immediately, +500 ms, +2000 ms on both models — counts stable
  (cowboy 46, chibi 53). The C3-driver cowboy count of 50 included 4 phantoms
  (`ParamHandL/R`, `ParamLegLB/RB`) from the pre-`44fb7ef` `>= 0` presence check; the
  `44fb7ef` fix (`index < getParameterCount()`) is confirmed working.
- Tests: `node --test guide-service/widget/tests/*.test.js` → **55/55**;
  `.venv/bin/python -m pytest -q` → **256 passed, 1 skipped** (C3 reported 255+1 fail on a
  concurrent edit; clean now); `ruff check tools/live2d/sweep.py` clean.
- Vision: full-frame + region crops of `emotion-happy/-wink/-joy/-laugh.png` and the hood
  region; source crops of `laugh-s90006.png` / `happy-s90002.png`.

## Per-parameter evidence (chibi, 53 present of 57 RANGES)

| Parameter | min→max px (C3) | min→max px (C4 re-run) | Verdict |
|---|---:|---:|---|
| `ParamEyeLOpen` | 2766 | 2766 | moves |
| `ParamEyeROpen` | 2908 | 2908 | moves |
| `ParamEyeLSmile` | 1955 | 3270 | moves |
| `ParamEyeRSmile` | 2081 | 5205 | moves |
| `ParamBrowLY` | 640 | 272 | moves |
| `ParamBrowRY` | 552 | 2525 | moves |
| `ParamBrowLForm` | 1474 | 345 | moves |
| `ParamBrowRForm` | 371 | 371 | moves |
| `ParamMouthForm` | 115 | 81 | weak |
| `ParamMouthOpenY` | 358 | 2683 | moves |
| `ParamMouthO` | 0 | 0 | **DEAD** (both runs) |
| `ParamMouthPout` | 94 | 1313 | weak |
| `ParamCheek` | 1603 | 1603 | moves |
| `ParamCheekPuff` | 1220 | 2192 | moves |
| `ParamAngleX` | 92305 | 91311 | moves |
| `ParamAngleY` | 102258 | 102657 | moves |
| `ParamAngleZ` | 135285 | 135440 | moves |
| `ParamBodyAngleX` | 206606 | 213345 | moves |
| `ParamBodyAngleY` | 174197 | 174736 | moves |
| `ParamBodyAngleZ` | 199686 | 197593 | moves |
| `ParamEyeBallX` | 10991 | 5416 | moves |
| `ParamEyeBallY` | 3203 | 3670 | moves |
| `ParamBreath` | 49041 | 49031 | moves |
| `ParamArmLA` | 32496 | 32496 | moves |
| `ParamArmLB` | 17447 | 17447 | moves |
| `ParamArmRA` | 25386 | 25386 | moves |
| `ParamArmRB` | 15210 | 15210 | moves |
| `ParamLegLB` | 3315 | 4408 | moves |
| `ParamLegRB` | 3050 | 3050 | moves |
| `ParamLegLX` | 7650 | 1998 | moves |
| `ParamLegRX` | 1667 | 3885 | moves |
| `ParamLegLA` | 5422 | 10125 | moves |
| `ParamLegRA` | 6522 | 9252 | moves |
| `ParamHandL` | 4154 | 3156 | moves |
| `ParamHandR` | 2481 | 2473 | moves |
| `ParamBustY` | 0 | 0 | **DEAD** (both runs) |
| `ParamCloth0` | 0 | 0 | **DEAD** (both runs) |
| `ParamCloth1` | 0 | 66 | flips between runs |
| `ParamEyeBallForm` | 3985 | 3942 | moves |
| `ParamHairFront` | 0 | 32 | flips between runs |
| `ParamHairFrontV` | 0 | 0 | **DEAD** (both runs) |
| `ParamSkirtL` | 0 | 181 | flips between runs |
| `ParamSkirtC` | 5129 | 1367 | moves |
| `ParamSkirtR` | 0 | 0 | **DEAD** (both runs) |
| `ParamSkirtT1` | 0 | 4652 | flips between runs |
| `ParamAcc0` | 0 | 0 | **DEAD** (both runs) |
| `ParamAcc1` | 0 | 1061 | flips between runs |
| `ParamAcc2` | 543 | 1504 | moves |
| `ParamAcc3` | 0 | 0 | **DEAD** (both runs) |
| `ParamAcc4` | 0 | 735 | flips between runs |
| `ParamAcc5` | 0 | 0 | **DEAD** (both runs) |
| `ParamAcc6` | 0 | 1583 | flips between runs |
| `ParamAcc7` | 24 | 0 | flips between runs |

Absent from the chibi `.moc3` (in RANGES, never swept): `ParamHairFront2`, `ParamHairBack`,
`ParamHairBack2`, `ParamHairBackV`. `model.physics3.json` agrees — 17 groups / 17 outputs,
the same four missing (cowboy: 18 groups, all four present). `docs/live2d/cubism-system-chibi.md`
line 49 still claims "18 groups, 44 inputs, 18 outputs" for the chibi model — stale from the
cowboy numbers.

Reading the table: every direct (non-physics) parameter moves in both runs — head, body,
eyes, brows, gaze, arms A/B, legs A/B/X, wrist HandL/R (2,481–4,154 px), breath.
Physics outputs are overwritten by the physics phase after `setParam` writes (documented in
`driver-api.md`), so a lone physics set is expected to settle back; the dead set below is the
ones that do not move even across the full min→max span in *both* runs.

## Must-fix list (for C5, max 2 rounds)

1. **Back-hair parameters missing from the chibi rig** — add `ParamHairFront2`,
   `ParamHairBack`, `ParamHairBack2`, `ParamHairBackV` to the kit patch/build (moc3 keyforms +
   physics groups 5–6 equivalents), or drop them from `RANGES` if the chibi deliberately has
   no back-hair mass. Done = `params()` returns 57/57 on chibi and min→max > 0 for each in a
   re-run sweep; fix the "18 groups" claim in `cubism-system-chibi.md` to match reality.
2. **Six physics outputs dead in both sweeps** — `ParamBustY`, `ParamCloth0`, `ParamSkirtR`,
   `ParamAcc3`, `ParamAcc5` (min→max = 0 in C3 *and* C4) plus `ParamAcc7` (24 / 0, treat as
   dead). Give each a keyform or a physics vertex that actually displaces a drawable, or
   remove the id from `RANGES`/docs. Done = min→max > 200 px for each, or the id is gone.
   (Marginal in one run only — `ParamHairFront` 0/32, `ParamCloth1` 0/66, `ParamSkirtL` 0/181 —
   re-check after the fix with the min→max gate, not the default-reference.)
3. **Mouth missing from `joy` and `laugh`** — `EXPR.joy`/`EXPR.laugh` set eye-smile, eye-open
   and `ParamMouthForm` but no `ParamMouthOpenY`; the rendered crops show a small closed line
   while `laugh-s90006.png` is a wide open mouth with teeth. Add `ParamMouthOpenY` (≈0.8–0.9
   laugh, ≈0.5 joy, tune against the source crops) and keep `MouthForm`. Done = laugh/joy
   crops show an open mouth; `MouthForm` alone moves only 81 px (−1→+1, closed mouth).
   `ParamMouthO` is fine *with* opening: `OpenY=1`, O 0→1 = 250 px (mouth bbox only),
   re-verified independently.
4. **Cowboy regression — brows and skirt physics dead on the default model** — fresh cowboy
   sweep (46 real params): `ParamBrowLY/RY`, `ParamBrowLForm/RForm`, `ParamMouthO`,
   `ParamHairFront2/Back2/BackV`, `ParamSkirtC/R/T1` are 0 at both extremes (and `ParamSkirtL`
   only at mid); `ParamAcc1, 2, 4, 5, 6, 7` also 0 at both extremes. Cowboy was already
   reported dead on brows/MouthO in C3 — still dead, so this is not a chibi-only problem.
   Done = brows move (min→max > 200 px each) on cowboy, or the cowboy waist-up crop is
   documented as brow-less and the ids removed from its expectations. C6 must re-run the
   cowboy sweep *after* the fix; do not accept the pre-`44fb7ef` 50-param count.
5. **Hood teeth are a dark zigzag, no white fill** — crop of `emotion-happy.png` shows the
   teeth arch as outline only, and pink panel shards beside the goggles. Restore the white
   tooth fill in `gen-chibi-headwear.py` (the C3 open item) and remove the panel shards.
   Done = hood crop shows white teeth + no stray shards. Hood fin and hood eyes render
   correctly — do not re-split the hood.
6. **Wink side label** — rendered wink closes the viewer's-left eye, matching the source
   (`wink-s90008.png`) and the C1 spec note, but `EXPR.wink` sets `ParamEyeLOpen: -1`
   (character-left per `driver-api.md`, i.e. viewer-right). The rig's L/R mapping is swapped
   relative to the docs (or the spec note's `ParamEyeROpen=-1` is the intended id). Pick one
   convention and make driver, docs and spec agree; the visual is already correct.
   Minor: `ParamMouthForm` at a closed mouth is only 81 px (−1→+1) — keep, but note it in
   C5 acceptance for item 3.
7. **Sweep harness first-frame race** — the first screenshot after `title === 'ready'` can be
   a blank/white frame (this review's `emotion-neutral.png` is 1,099,896 white px vs 377 in
   the clean set; C3's first `ParamEyeLOpen` default showed the same whole-frame effect).
   Add a settle wait / wait for a non-blank frame before the first capture in `sweep.py`.
   Done = neutral + first-param default frames are never blank across two runs.
   (Also fix the stale bundle README: `live2d-chibi/README.md` still describes the cowboy
   master and "5 hair sections" — the installed chibi bundle is 44 files / 18 MB, no `.cmo3`,
   no vendor files, verified.)

## Expression disposition

Driver `EXPR` (16) renders via parameter morphs only — `live2d.js` sets
`expressionManager = null`, so the 9 `expressions/*.exp3.json` files in the bundle are
**inert**: present, loadable, never applied. Every emotion moved only the face bbox
(467,250)–(672,384) vs neutral, 3,650–6,687 px — distinct, no body/hood drift.

| Source PNG (12) | Disposition |
|---|---|
| `neutral-s90001.png` | Base. Keep. Driver `neutral` = rest pose; renders correctly (use the clean `c4/emotions` set — this review's neutral frame raced blank, item 7). |
| `happy-s90002.png` | Morph OK, mouth too small (closed-smile source, but `ParamMouthForm: .35` ≈ invisible). Keep; tie to must-fix 3. |
| `joy-s90003.png` | **Fix** (must-fix 3): source is open-mouthed; driver renders a closed line. |
| `laugh-s90006.png` | **Fix** (must-fix 3): source wide open with teeth; driver has no `ParamMouthOpenY`. |
| `pout-s90005.png` | Keep — `ParamMouthPout` renders (min→max 94–1,313 px), face-only. |
| `sad-s90010.png` | Keep — face-only, distinct vs neutral. |
| `smirk-s90004.png` | No `smirk`/`teasing` distinction in driver: `smug` is the nearest (`MouthForm .5`); source smirk is a one-sided closed smile. Map `smirk → smug` or add a smirk entry. |
| `surprised-s90007.png` | Keep — `ParamMouthOpenY .35` gives a real opening; face-only. |
| `talk-s90011.png` | Not an emotion — lipsync source. Keep as vowel/mouth reference (driver `VOWELS`); no `setEmotion('talk')` needed. |
| `thinking-s90009.png` | Keep — gaze/brow morph renders; the C1 hand-to-chin pose is correctly *not* a pose. |
| `wink-s90008.png` | Keep, visual correct (viewer-left closed); fix the L/R label (must-fix 6). |
| `blink-s90012.png` | Not an emotion — both-eyes-closed lid reference. Keep as blink/eye-lid anchor; idle blink already covers it. |

Driver-only emotions with no source PNG (accept as parameter compositions, or drop):
`tsundere`, `teasing`, `embarrassed`, `angry`, `sigh`, `whisper` — all render face-only and
distinct, so keep them; none of them is blocking. The 9 `exp3.json` files (happy, tired,
blushing, angry, pouting, scared, surprised, crying, excited) are unused by the widget:
either wire `expressionManager` in `live2d.js` or delete the files — do not leave them as
dead weight that a future reader mistakes for the emotion system.

## What passes (do not re-fix in C5)

- Head (AngleX/Y/Z), body sway, breath: 27k–213k px min→max both runs.
- Arms A/B both sides and wrist HandL/R, legs A/B/X: all move both runs.
- Eyes, brows, gaze, `ParamMouthOpenY`/`Pout`, cheek/puff: move both runs.
- Hands-out pose: both hands, empty pocket, hood up — matches the canonical
  `hands-out-white-s91001` base; GPU rails untouched (C3 record).
- 0 console errors in every sweep/emotion run; node 55/55; pytest 256 passed.
