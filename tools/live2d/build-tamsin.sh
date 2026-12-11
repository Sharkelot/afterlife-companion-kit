#!/usr/bin/env bash
# Rebuild Tamsin's Live2D model (guide-service/widget/avatars/tamsin/live2d/) from the kit's own art.
# Inputs: characters/tamsin-rook/rig/preview.png (matted HR master, RGBA 1792x2688).
# Tools (outside this repo, pinned): MysteryGodzilla/live2d @ 77db55c, shitagaki-lab/see-through @ df019de.
# GPU: the two split steps need ~12 GB free. Check the shared ComfyUI queue first (see tools/live2d/README.md).
# Usage: tools/live2d/build-tamsin.sh [setup|art|split|parts|build|install|all]   (default: all)
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
SRC=${L2D_SRC:-$HOME/.cache/l2d-src}          # kit + See-through checkouts, venv, HF cache (~25 GB)
WORK=${L2D_WORK:-$HOME/.cache/l2d-work}       # kit project: layers, out/ (rebuildable)
KIT=$SRC/live2d
COMFY_URL=${COMFY_URL:-http://127.0.0.1:8189}
k() { (cd "$WORK" && python3 "$KIT/live2d.py" "$@"); }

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

gpu_free() {   # refuse to start while the shared ComfyUI is running a job
  if curl -sf "$COMFY_URL/queue" | grep -q '"queue_running": \[\]'; then return 0; fi
  if curl -sf "$COMFY_URL/queue" >/dev/null; then echo "ComfyUI is busy: wait for its queue to empty" >&2; exit 1; fi
}

split() {
  gpu_free; PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True k split tamsin body
  k layers check tamsin
  gpu_free; PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True k split tamsin head
}

parts() {
  L=$WORK/characters/tamsin/layers/full
  psd=$(ls -t "$L"/*-seethrough-head.psd | head -1)
  k layers scale tamsin 2
  k layers head tamsin "$psd" "$L/head-crop.json"
  k layers under tamsin neck face
  k parts closed-eyes tamsin
  k parts mouth tamsin
  k parts mouth-oh tamsin
  k parts mouth-pout tamsin
}

build() { k build tamsin; }

install() {
  dst=$REPO/guide-service/widget/avatars/tamsin/live2d
  rm -rf "$dst" && mkdir -p "$dst" && cp -r "$WORK/out/live2d/tamsin-full/model/." "$dst/"
  cp "$REPO/tools/live2d/MODEL-README.md" "$dst/README.md"
  echo "installed: $dst ($(du -sh "$dst" | cut -f1))"
}

case "${1:-all}" in
  setup|art|split|parts|build|install) "$1" ;;
  all) setup; art; split; parts; build; install ;;
  *) echo "usage: $0 [setup|art|split|parts|build|install|all]" >&2; exit 2 ;;
esac
