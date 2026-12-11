# Vendored Live2D runtime dependencies

| File | Version | Licence | Source | SHA-256 |
|---|---|---|---|---|
| `pixi.min.js` | pixi.js 6.5.10 | MIT (`PIXI-LICENSE.txt`) | https://cdn.jsdelivr.net/npm/pixi.js@6.5.10/dist/browser/pixi.min.js | `403f2f2ee8145fa17f60c5c89403056efe2680e5096ec2762036486914ed19c5` |
| `pixi-unsafe-eval.min.js` | @pixi/unsafe-eval 6.5.10 | MIT (`PIXI-LICENSE.txt`) | https://cdn.jsdelivr.net/npm/@pixi/unsafe-eval@6.5.10/dist/browser/unsafe-eval.min.js | `94bb4bfdbd015087772ee03bc4117e253c326e8ca73a61646bd331b22f6847ad` |
| `cubism4.min.js` (**not tracked**, fetched by `tools/live2d/fetch-core.sh`) | pixi-live2d-display 0.4.0 | MIT (`PIXILive2D-LICENSE.txt`) for the plugin; **bundles the Live2D Cubism Framework (Cubism 4), under the Live2D Open Software License** (see below) | https://cdn.jsdelivr.net/npm/pixi-live2d-display@0.4.0/dist/cubism4.min.js | `af1267e6d52759b245766c578d905bfa025b532d5c3cc727c370957c4409e21b` |

`pixi-unsafe-eval.min.js` lets Pixi run under a CSP without `'unsafe-eval'`. Cubism Core is WebAssembly, so the embedding page's CSP needs `'wasm-unsafe-eval'` in `script-src`.

Cubism Core is proprietary and is not included. Install it separately with `tools/live2d/fetch-core.sh` after accepting Live2D's licence. Its local `live2dcubismcore.min.js` is gitignored.

`cubism4.min.js` bundles Live2D Cubism SDK Framework code. That code is not MIT: it is licensed under the
[Live2D Open Software License Agreement](https://www.live2d.com/eula/live2d-open-software-license-agreement_en.html), and the minified bundle carries no
notice of its own. This public repo therefore does not redistribute it. Like Core, it is installed locally by `tools/live2d/fetch-core.sh`
(pinned to the SHA-256 above), and any public deployment is owner-gated (`docs/live2d-pivot.md`).
