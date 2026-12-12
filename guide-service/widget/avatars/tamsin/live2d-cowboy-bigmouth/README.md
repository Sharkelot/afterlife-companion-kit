# Tamsin Rook: Live2D model (auto-rigged)

(c) Corey, showcase only, same terms as `characters/tamsin-rook/ART-LICENSE.md`. Make your own character for your own site.

- Source art: `characters/tamsin-rook/rig/preview.png`, the matted HR master of the official art (provenance in `characters/tamsin-rook/rig/README.md`).
- Framing: `avatars/tamsin/live2d/` is head-to-boots; `avatars/tamsin/live2d-cowboy/` (the default) is a waist-up crop of the same master (`POSE=cowboy`, see `docs/live2d-pivot.md`).
- Made by `tools/live2d/build-tamsin.sh`: See-through layer split (Apache-2.0) → MysteryGodzilla/live2d kit (Apache-2.0, includes image2live2d, Apache-2.0) layer fixes, generated parts (closed eyes, open/O/pout mouths) and `build`, which writes the `.moc3` itself. No Cubism Editor was used.
- Contents: `model.moc3`, `model.model3.json`, `model.physics3.json` (5 hair sections, skirt/bust), `model.cdi3.json`, `textures/atlas.png`, `expressions/*.exp3.json`, and motion groups (`*.motion3.json`).
- Rendering needs Live2D Cubism Core, which is **not** in this repo (Live2D Proprietary Software License). See `docs/live2d-pivot.md`.
- The `.cmo3` Cubism Editor project is not committed (11 MB, rebuildable). An artist who refines the rig in Cubism Editor starts from it.

This folder: the same rig rebuilt with the open and O mouths at 1.4x (`MOUTH_SIZE=1.4 POSE=cowboy tools/live2d/build-tamsin.sh parts build`), owner feedback "mouth is too small" (2026-12-12). Candidate: the widget default is still ../live2d-cowboy/.
