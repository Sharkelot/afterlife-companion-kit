## REPORT

**Commit:** `67428f14724cb23f3dec25e1cadd5a2e06405256` (`feat/live2d-pivot`, pushed to `origin/feat/live2d-pivot`). No merge or deploy.

### Fixes and evidence

- **Tooth/fringe notch:** Sol measured 86–102 px in all nine head poses (X-mid bbox `[494,280,508,290]`). The generated headwear now fills the boundary using adjacent drawing/band color. Current nine `ParamAngle*` keyframes measure **0–1 px max enclosed hole**; all nine have **0 px exposed strip**. Evidence: `/home/coreys/.cache/l2d-work/evidence/c10r/seams/ParamAngleX-mid-key.png` and `seam-check.json`.
- **Laugh and thinking:** laugh now uses a stronger open-mouth tilt; thinking has narrower eyes, asymmetric brows, off-centre upward gaze, and a more pursed mouth. The 12 emotion frames captured without errors; the paired comparison is `/home/coreys/.cache/l2d-work/evidence/c10r/faces/pairs.jpg` (including s90006 laugh and s90009 thinking references). Talk and lipsync checks remain passing.
- **Right elbow:** added a mirrored upper-arm-weighted fill drawable. The prior white V/double contour at RB +10 is absent; all **12 arm frames** measure **0 px exposed strip**, including `ParamArmRB-max-key.png` in the seams evidence directory. Existing LB repair remains at 0 px.
- **Seam gate:** `--max-strip 10` also gates enclosed holes (defaulting `--max-hole` to that threshold), and self-check covers a 6 px hole and a rotated intact outline. Current LA-min/LA-max/LB-min are 0 px. Against C5r2, current frames remain 0 px while the old regressions are still detected at **16 px** (`ParamAngleY-max`), **30 px** (`ParamAngleZ-min`), and **52 px** (`ParamAngleZ-max`). Comparison evidence: `/home/coreys/.cache/l2d-work/evidence/c10r/seams-c5r2/seam-check.json`.
- **Motion gate:** expression transitions run in full motion; idle setup settles for one second before uninterrupted sampling; physics sampling excludes the first 70 ms and ends at 870 ms; outputs stay under `--out`. Both prescribed motion runs exited 0 with chibi idle, physics X/Z, fin lag, expressions, lipsync, rest and motion-gain checks passing; cowboy check passed too. Output: `/home/coreys/.cache/l2d-work/evidence/c10r/motion/`.
- **Preserved checks:** mouth O ROI 967 px; fin lag 2032 px; pink and tooth counts recorded in `/home/coreys/.cache/l2d-work/evidence/c10r/measure/`; no console errors in seam or face captures.

### Commands and results

- `POSE=chibi tools/live2d/build-tamsin.sh parts && POSE=chibi tools/live2d/build-tamsin.sh build && POSE=chibi tools/live2d/build-tamsin.sh install` — completed; installed chibi rig includes both elbow-fill drawables.
- `python3 tools/live2d/check-chibi-seams.py --out /home/coreys/.cache/l2d-work/evidence/c10r/seams --max-strip 10` — exit 0, 42 frames, 0 console errors.
- `python3 tools/live2d/check-chibi-seams.py --out /home/coreys/.cache/l2d-work/evidence/c10r/seams-c5r2 --max-strip 10 --before-head /home/coreys/.cache/l2d-work/evidence/c5r2/seam-check-final --before-arms /home/coreys/.cache/l2d-work/evidence/c5r2/seam-check-final` — exit 0, 42 frames, 0 console errors; preserves the C5 detections above.
- `python3 tools/live2d/check-chibi-seams.py --self-check` — pass, including hole and rotated-outline assertions.
- `python3 tools/live2d/check-chibi-motion.py --out /home/coreys/.cache/l2d-work/evidence/c10r/motion` — run twice, both exit 0.
- `make check PYTHON=.venv/bin/python` — exit 0: Ruff clean, 256 passed / 1 skipped, compileall clean, widget suite 57 passed, diff check clean.
- `node --test guide-service/widget/tests/*.test.js` — exit 0: 60 passed.
- `bash /home/coreys/.cache/l2d-work/evidence/c7o/tools/m.sh /home/coreys/.cache/l2d-work/evidence/c10r/measure` — passed; `git diff --check` — passed.

**Open questions:** none. The live idle physics cross-correlation remains diagnostic-only; the prescribed motion gate passes twice.

## Lessons

- A green-key seam gate needs to enforce enclosed-hole size as well as exposed-strip size.
- Sleeve outlines can rotate substantially between poses; compare against rotated rest outlines to avoid false strip alarms.
- Skipped: deployment and merge were outside this task. Risk: live idle physics cross-correlation remains diagnostic-only.
