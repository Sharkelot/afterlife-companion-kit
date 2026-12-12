# Companion end-to-end checks

`make e2e` starts the guide API on loopback, serves the widget through an ephemeral local HTTPS proxy, and uses the
configured OpenAI-compatible chat endpoint and real TTS service. The browser uses headless Chromium with SwiftShader.
The suite does not stub chat or audio. Only a second page's intentionally missing Cubism Core is used to measure the
widget's sprite fallback warning.

## Coverage

| Brief item | Assertions |
| --- | --- |
| 1. Widget modes | Sprite frame loaded; Live2D canvas loaded; forced missing-Core fallback warns once; console errors checked |
| 2. Chat | Real streamed reply is non-empty and captured in results |
| 3. TTS | Real audio plays; per-frame ParamMouthOpenY max/mean and post-speech rest are measured |
| 4. Emotion | Happy/angry parameter deltas measured against the actual page model; target table read from `AfterlifeLive2D.EXPR` |
| 5. Idle/reduced motion | Runtime parameter samples checked with reduced motion enabled; blink behavior sampled |
| 6. Public guard | Separate backend without E2E mode verifies Turnstile, rejected origin, and HTTP rate-limit responses |
| 7. Surface | `make e2e-surface E2E_SURFACE=local|public` performs an HTTP check and headless render |

Each run writes compressed screenshots, a per-frame `*-trace.json`, and `results.json` under
`tools/e2e/artifacts/<timestamp>/`. Artifacts are gitignored. A failed assertion or startup/service error exits nonzero.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `E2E_PYTHON` | `python3` | Python with Playwright and Chromium available |
| `E2E_BACKEND_PYTHON` | `.venv/bin/python` | Python environment with the guide API dependencies |
| `E2E_CHAT_URL` | loopback port 18080 `/v1/chat/completions` | OpenAI-compatible chat endpoint |
| `E2E_CHAT_MODEL` | `gemma-4-e4b-it` | Chat model name |
| `E2E_TTS_URL` | loopback port 8897 | TTS service base URL; use the B50 engine URL when it replaces the current service |
| `E2E_TTS_SECRET_FILE` | `~/.config/guide-tts/public.env` | Local KEY=VALUE file containing `GUIDE_PUBLIC_SECRET`; read only, never copied to artifacts |
| `E2E_GUARD_PYTHON` | `python3` running the backend | Python interpreter with `onnxruntime` and `transformers` for the unchanged input/output guard |
| `E2E_GUARD_MODEL_DIR` | backend guard's configured model path | Optional local directory containing the ONNX guard model |
| `E2E_BACKEND_PORT` | free loopback port | Scratch guide API port |
| `E2E_PROXY_PORT` | free loopback port | Scratch browser-facing TLS proxy port |
| `E2E_SURFACE_LOCAL_URL` | unset | URL used by `--surface local` |
| `E2E_SURFACE_PUBLIC_URL` | unset | URL used by `--surface public` |

Set both TTS variables when using another real TTS deployment. The proxy re-signs sentence/session-bound tokens for
that service, lets it choose its configured voice when the widget requests its generic `default`, and passes the
returned audio to the browser unchanged. Missing credentials fail the run with an explicit error; no TTS stub is
substituted.

## Extending

Keep browser checks framing-agnostic: assert widget state and Live2D parameter behavior rather than exact model
geometry. Record new measurements and traces in the timestamped artifacts. Do not save service secrets or bearer/TTS
tokens in logs or output. `GUIDE_E2E_MODE` is deliberately loopback-only and must stay unset in deployment.
