#!/usr/bin/env bash
# Rebuild Tamsin's Live2D model (guide-service/widget/avatars/tamsin/live2d/) from the kit's own art.
# Inputs: characters/tamsin-rook/rig/preview.png (matted HR master, RGBA 1792x2688).
# Tools (outside this repo, pinned): MysteryGodzilla/live2d @ 77db55c, shitagaki-lab/see-through @ df019de.
# GPU: the two split steps need ~12 GB free. Check the shared ComfyUI queue first (see tools/live2d/README.md).
# Usage: [POSE=cowboy|chibi|chibi-cowboy] tools/live2d/build-tamsin.sh [setup|art|split|parts|build|install|all]   (default: all)
# POSE=full (default): head-to-boots, installed to avatars/tamsin/live2d/. POSE=cowboy: waist-up crop of the same master
# (box 325,0,1405,1620), the master's own pixels as the 1x drawing, installed to avatars/tamsin/live2d-cowboy/.
# POSE=chibi: full-body hands-out cutout, installed to avatars/tamsin/live2d-chibi/.
# POSE=chibi-cowboy: waist-up crop of the finished POSE=chibi layers (no new split), installed to avatars/tamsin/live2d-chibi-cowboy/.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
SRC=${L2D_SRC:-$HOME/.cache/l2d-src}          # kit + See-through checkouts, venv, HF cache (~25 GB)
WORK=${L2D_WORK:-$HOME/.cache/l2d-work}       # kit project: layers, out/ (rebuildable)
KIT=$SRC/live2d
COMFY_URL=${COMFY_URL:-http://127.0.0.1:8188}
POSE=${POSE:-full}
MOUTH_SIZE=${MOUTH_SIZE:-$([ "$POSE" = chibi ] && echo 2.0 || echo 1)}
CH=tamsin; [ "$POSE" = full ] || CH=tamsin-$POSE   # the pinned kit only knows the poses full/working: a framing is its own character
k() { (cd "$WORK" && python3 "$KIT/live2d.py" "$@"); }

apply_kit_patches() {
  for patch in "$REPO/tools/live2d/patches/"*.patch; do
    if git -C "$KIT" apply --reverse --check "$patch" >/dev/null 2>&1; then continue; fi
    git -C "$KIT" apply --check "$patch"
    git -C "$KIT" apply "$patch"
  done
}

setup() {
  mkdir -p "$SRC" "$WORK"
  [ -d "$KIT" ] || git clone https://github.com/MysteryGodzilla/live2d.git "$KIT"
  git -C "$KIT" checkout -q 77db55c
  [ -d "$SRC/see-through/repo" ] || git clone https://github.com/shitagaki-lab/see-through "$SRC/see-through/repo"
  git -C "$SRC/see-through/repo" checkout -q df019de
  if [ ! -x "$SRC/see-through/venv/bin/python" ]; then
    uv venv -q -p 3.12 "$SRC/see-through/venv"
    py="$SRC/see-through/venv/bin/python"
    uv pip install -q -p "$py" torch==2.8.0+cu128 torchvision==0.23.0+cu128 torchaudio==2.8.0+cu128 --index-url https://download.pytorch.org/whl/cu128
    (cd "$SRC/see-through/repo" && uv pip install -q -p "$py" -r requirements.txt -r requirements-inference-bnb.txt)
    uv pip install -q -p "$py" psd-tools scipy pydantic
  fi
  # A DEDICATED HF cache: the kit sets HF_HUB_OFFLINE once its hf_home has any model, so a shared cache breaks the first run.
  export HF_HOME=$SRC/hf-seethrough
  "$SRC/see-through/venv/bin/hf" download layerdifforg/seethroughv0.0.2_layerdiff3d >/dev/null
  "$SRC/see-through/venv/bin/hf" download 24yearsold/seethroughv0.0.1_marigold >/dev/null   # depth model (HF 307-redirects; hf follows it)
  [ -f "$WORK/live2d-kit.json" ] || (cd "$WORK" && python3 "$KIT/live2d.py" init >/dev/null)
  cat > "$WORK/live2d-kit.json" <<EOF
{ "characters": "characters", "out": "out",
  "comfyui": {"python": "", "main": "", "url": "$COMFY_URL", "models": ""},
  "seethrough": {"repo": "$SRC/see-through/repo", "python": "$SRC/see-through/venv/bin/python", "hf_home": "$SRC/hf-seethrough"} }
EOF
}

art() {   # the kit's draw/cutout/upscale steps are skipped: the repo already has a matted 2x master
  python3 - "$REPO/characters/tamsin-rook/rig/preview.png" "$WORK" <<'EOF'
import os, sys
from PIL import Image
src, work = Image.open(sys.argv[1]).convert("RGBA"), sys.argv[2]
full = os.path.join(work, "characters/tamsin/full"); os.makedirs(full, exist_ok=True); os.makedirs(os.path.join(work, "out/upscale"), exist_ok=True)
small = src.resize((896, 1344), Image.LANCZOS); small.save(f"{full}/base.png"); small.save(f"{full}/cutout.png")
src.convert("RGB").save(f"{full}/base-2x.png")   # what the kit's upscaler would write (RGB)
src.convert("RGB").resize((3584, 5376), Image.LANCZOS).save(os.path.join(work, "out/upscale/tamsin-full-4x.png"))
EOF
}

art_cowboy() {   # waist-up crop at the master's own resolution as the 1x drawing (face ~2x the full pose's pixels)
  python3 - "$REPO/characters/tamsin-rook/rig/preview.png" "$WORK" <<'EOF'
import os, sys
from PIL import Image
src, work = Image.open(sys.argv[1]).convert("RGBA").crop((325, 0, 1405, 1620)), sys.argv[2]
d = os.path.join(work, "characters/tamsin-cowboy/full"); os.makedirs(d, exist_ok=True); os.makedirs(os.path.join(work, "out/upscale"), exist_ok=True)
src.save(f"{d}/base.png"); src.save(f"{d}/cutout.png")   # the master is already matted: its alpha is the cut-out
src.convert("RGB").resize((2160, 3240), Image.LANCZOS).save(f"{d}/base-2x.png")
src.convert("RGB").resize((4320, 6480), Image.LANCZOS).save(os.path.join(work, "out/upscale/tamsin-cowboy-full-4x.png"))
EOF
}

art_chibi() {   # retain the owner-cleaned alpha; See-through gets a light-grey analysis drawing
  python3 - "$REPO/characters/tamsin-rook/chibi/hands-out-cutout.png" "$WORK" <<'EOF'
import os, sys
from PIL import Image
src, work = Image.open(sys.argv[1]).convert("RGBA"), sys.argv[2]
if src.size != (832, 1248):
    raise SystemExit(f"chibi cutout must be 832x1248, got {src.size}")
d = os.path.join(work, "characters/tamsin-chibi/full"); os.makedirs(d, exist_ok=True); os.makedirs(os.path.join(work, "out/upscale"), exist_ok=True)
grey = Image.new("RGBA", src.size, (224, 224, 224, 255)); grey.alpha_composite(src)
src.save(f"{d}/cutout.png")
grey.convert("RGB").save(f"{d}/base.png")
grey.resize((1664, 2496), Image.LANCZOS).convert("RGB").save(f"{d}/base-2x.png")
grey.resize((3328, 4992), Image.LANCZOS).convert("RGB").save(os.path.join(work, "out/upscale/tamsin-chibi-full-4x.png"))
EOF
  rm -f "$WORK/characters/$CH/layers/full/.body-split-complete" "$WORK/characters/$CH/layers/full/.head-split-complete"
}

art_chibi-cowboy() {   # reuse the GO'd chibi split/parts: crop every full-frame layer at her hips, no legs or shoes
  local from=$WORK/characters/tamsin-chibi/layers/full
  [ -f "$from/layers.json" ] || { echo "run POSE=chibi setup/art/split/parts first: $from missing" >&2; return 1; }
  rm -rf "$WORK/characters/$CH" && mkdir -p "$WORK/characters/$CH/layers"
  cp -r "$WORK/characters/tamsin-chibi/full" "$WORK/characters/$CH/full" && cp -r "$from" "$WORK/characters/$CH/layers/full"
  python3 - "$WORK/characters/$CH/layers/full" "${CHIBI_COWBOY_CUT:-1920}" <<'EOF'
import glob, json, os, sys
from PIL import Image
L, cut = sys.argv[1], int(sys.argv[2])
d = json.load(open(f"{L}/layers.json"))
if d["frame"] != [2560, 2560]:
    raise SystemExit(f"expected the chibi head pass at 2560x2560, got {d['frame']}")
# the shorts' top joins the hoodie so the rig sees no legs below the cut
top = Image.open(f"{L}/parts/bottomwear.png").convert("RGBA")
top.alpha_composite(Image.open(f"{L}/parts/topwear.png").convert("RGBA"))
top.save(f"{L}/parts/topwear.png")
for n in ("legwear", "footwear", "bottomwear"):
    os.remove(f"{L}/parts/{n}.png")
d["order"] = [n for n in d["order"] if n not in ("legwear", "footwear", "bottomwear")]
for f in glob.glob(f"{L}/parts/*.png"):   # @head crops keep their size; sharp.json anchors are top-left, so a bottom crop keeps them
    im = Image.open(f)
    if im.size == (2560, 2560):
        im.crop((0, 0, 2560, cut)).save(f)
d["frame"] = [2560, cut]
json.dump(d, open(f"{L}/layers.json", "w"), indent=1)
EOF
}

gpu_free() {   # empty ComfyUI gap, async unload, then 9 GiB free after settle
  local queue free
  while :; do
    queue=$(curl -sf "$COMFY_URL/queue") || { echo "ComfyUI queue is unavailable" >&2; return 1; }
    if printf '%s' "$queue" | python3 -c 'import json,sys; q=json.load(sys.stdin); sys.exit(0 if not q.get("queue_running") and not q.get("queue_pending") else 1)'; then break; fi
    echo "ComfyUI busy; polling again in 3s"
    sleep 3
  done
  curl -sf -X POST "$COMFY_URL/free" -H 'Content-Type: application/json' -d '{"unload_models":true,"free_memory":true}' >/dev/null || { echo "ComfyUI free failed" >&2; return 1; }
  sleep 20
  free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1 | tr -d '[:space:]')
  if [[ ! "$free" =~ ^[0-9]+$ ]]; then echo "Could not read free VRAM from nvidia-smi" >&2; return 1; fi
  if (( free < 9216 )); then
    sleep 10
    free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1 | tr -d '[:space:]')
    if [[ ! "$free" =~ ^[0-9]+$ ]]; then echo "Could not read free VRAM from nvidia-smi" >&2; return 1; fi
  fi
  echo "GPU free after settle: ${free} MiB"
  if (( free < 9216 )); then echo "Free VRAM below 9 GiB; wait for the next gap" >&2; return 1; fi
}

split() {
  if [ "$POSE" = chibi-cowboy ]; then echo "chibi-cowboy reuses the chibi split"; return; fi
  L=$WORK/characters/$CH/layers/full; mkdir -p "$L"
  if [ ! -f "$L/.body-split-complete" ]; then
    gpu_free; PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True k split $CH body
    k layers check $CH
    touch "$L/.body-split-complete"
  else
    echo "body split already complete; preserving it"
  fi
  if [ ! -f "$L/.head-split-complete" ]; then
    gpu_free; PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True k split $CH head
    touch "$L/.head-split-complete"
  else
    echo "head split already complete"
  fi
}

parts() {
  if [ "$POSE" = chibi-cowboy ]; then echo "chibi-cowboy reuses the chibi parts"; return; fi
  L=$WORK/characters/$CH/layers/full
  if [ "$POSE" = chibi ]; then
    psd=$(ls -t "$L"/*-seethrough.psd | head -1)
    k layers import $CH "$psd"
  fi
  if [ "$POSE" = chibi ] && [ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["frame"][0])' "$L/layers.json")" = 2560 ]; then
    echo "chibi head pass already applied at 2560x2560"
  else
    psd=$(ls -t "$L"/*-seethrough-head.psd | head -1)
    k layers scale $CH 2
    k layers head $CH "$psd" "$L/head-crop.json"
    k layers under $CH neck face
  fi
  k parts closed-eyes $CH
  k parts mouth $CH --size "$MOUTH_SIZE"
  if [ "$POSE" = cowboy ]; then   # See-through's mouth layer held most of her face: trim it to the mouth, then refit
    "$SRC/see-through/venv/bin/python" "$REPO/tools/live2d/trim-mouth.py" "$L" 1276 598 1394 571 1410 580 1362 640 1300 642
    k parts mouth $CH --size "$MOUTH_SIZE"
  fi
  k parts mouth-oh $CH --size "$MOUTH_SIZE"
  k parts mouth-pout $CH
  if [ "$POSE" = chibi ]; then "$SRC/see-through/venv/bin/python" "$REPO/tools/live2d/gen-chibi-headwear.py" "$REPO" "$WORK"; fi
}

build() {
  apply_kit_patches
  if [ "$POSE" = chibi ] || [ "$POSE" = chibi-cowboy ]; then TAMSIN_CHIBI_HEAD_DAMP=1 k build "$CH"; else k build "$CH"; fi
}

install() {
  dst=$REPO/guide-service/widget/avatars/tamsin/live2d; [ "$POSE" = full ] || dst=$dst-$POSE
  rm -rf "$dst" && mkdir -p "$dst" && cp -r "$WORK/out/live2d/$CH-full/model/." "$dst/"
  cp "$REPO/tools/live2d/MODEL-README.md" "$dst/README.md"
  echo "installed: $dst ($(du -sh "$dst" | cut -f1))"
}

case "${1:-all}" in
  art) if [ "$POSE" = full ]; then art; else "art_$POSE"; fi ;;
  setup|split|parts|build|install) "$1" ;;
  all) setup; if [ "$POSE" = full ]; then art; else "art_$POSE"; fi; split; parts; build; install ;;
  *) echo "usage: $0 [setup|art|split|parts|build|install|all]" >&2; exit 2 ;;
esac
