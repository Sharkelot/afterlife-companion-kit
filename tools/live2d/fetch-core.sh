#!/bin/sh
# Local development install of the Live2D-licensed runtime files the widget's opt-in Live2D mode needs.
# Neither file may be committed to this public repo (both are gitignored):
#   - live2dcubismcore.min.js: Cubism Core, Live2D Proprietary Software License (no redistribution, EULA 6.2)
#   - cubism4.min.js: pixi-live2d-display 0.4.0 (MIT) bundling the Cubism Framework (Live2D Open Software License)
# Running this download means you accept Live2D's licences. Public deployment is owner-gated: docs/live2d-pivot.md.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
vendor="$root/guide-service/widget/vendor"
get() {   # url dest [sha256]
  tmp="$2.tmp"; trap 'rm -f "$tmp"' EXIT
  curl -fL "$1" -o "$tmp"
  if [ -n "${3:-}" ]; then echo "$3  $tmp" | sha256sum -c --quiet - || { echo "sha256 mismatch: $1" >&2; exit 1; }; fi
  mv "$tmp" "$2"; sha256sum "$2"
}
get https://cubism.live2d.com/sdk-web/cubismcore/live2dcubismcore.min.js "$vendor/live2dcubismcore.min.js"   # unversioned upstream URL: hash printed, not pinned
get https://cdn.jsdelivr.net/npm/pixi-live2d-display@0.4.0/dist/cubism4.min.js "$vendor/cubism4.min.js" \
  af1267e6d52759b245766c578d905bfa025b532d5c3cc727c370957c4409e21b
