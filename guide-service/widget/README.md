# Website guide widget

A no-build Web Component with Shadow DOM, accessible controls, theme preferences, site tours, text chat, optional speech input/output, captions, and lip-sync mouth frames, and eye tracking. It is served from `/widget/` by the companion API or can be hosted as static files.

## Embed

```html
<script src="/widget/guide.js" data-tour="/widget/tours/tours.json"></script>
```

The script creates `<afterlife-guide>` once the document is ready. Add `data-api="https://guide.example"` when the API is on a different origin. Cross-origin API use requires an explicit matching server-side origin configuration and HTTPS.

## Script attributes

All are optional:

- `data-api`: API origin (default: the widget script's origin).
- `data-tour`: tour JSON URL (default: `tours/tours.json` beside the script).
- `data-tour-site`: tour key to use instead of hostname matching.
- `data-avatar`: registered avatar id (default: `tamsin-rook`).
- `data-avatar-mode="live2d"`: opt into the Live2D rig; sprite frames remain the default.
- `data-live2d-model`: Cubism 4 model JSON URL/path (default `avatars/tamsin/live2d-chibi-cowboy/model.model3.json`, waist-up chibi). The guide bar's model button cycles Chibi (waist-up) → Full (full-body chibi) → Adult (cowboy) and persists the choice as `ahg.model`; an explicit `data-live2d-model` overrides the stored choice. A missing model falls back to sprites.
- `data-live2d-core`: URL/path for separately installed `live2dcubismcore.min.js`; defaults to `vendor/live2dcubismcore.min.js`.
- `data-avatar-focus="x,y,zoom"`: normalized crop focus and zoom for the minimised head bubble.
- `data-style`: `prism-mint`, `signal-coral`, `neon-magenta`, `acid-volt`, or `holo-violet`.
- `data-mode`: `auto`, `dark`, or `light`.
- `data-persona`: `tsundere` or `plain`.
- `data-mock="1"`: always use the local preview replies and disable real API calls.
- `data-open="1"`: start with the panel open.

A site may register other avatars before the element is created. An avatar is a folder of transparent WebP frames
(`<dir>/<style>-<mode>/<frame>.webp`, plus an untinted `<dir>/base/`); the frame names are the ones listed in `TAMSIN_FRAMES`
in `guide.js` (expressions and `blink`; lip-sync uses the separate mouth sprites in `avatars/tamsin/mouth/`):

```js
window.AfterlifeGuide.registerAvatar('my-guide', {
  name: 'My Guide', role: 'Site guide', dir: 'avatars/my-guide', frames: [/* frame names */], aspect: 1.0,
  alt: 'A guide character', focus: { x: 0.5, y: 0.3, zoom: 2 }, hit: null
});
```

Then set `data-avatar="my-guide"`. Supply art you have the rights to use.

## Eye tracking

Tamsin's eyes follow the pointer, a tap, the focused element, the speech bubble, or (while she talks) the viewer with glances at the
element a tour is highlighting. Each eye has its own layers (sclera mask, full iris, pupil, upper and lower lids with the lash line), the
iris is clipped to the sclera mask, both eyes aim at the same 3D target point (so they converge when the pointer is near her face),
saccades take 40-80 ms, blinks come every 2-6 s, and the head group turns up to 6 degrees toward far targets while the body stays put.
It runs inside the widget's single animation loop, pauses when she is minimised, off-screen or the tab is hidden, and under
`prefers-reduced-motion` only does a slow partial follow. Details, limits and how it is verified: [docs/eye-tracking.md](../../docs/eye-tracking.md).

## Tours

The tour file is JSON with a `sites` object. Each site has a title and ordered steps containing `title`, a CSS `selector`, `say`, `say_plain`, and `emotion`. The repo includes a neutral `default` tour and a `demo` tour. Replace selectors and narration for your own pages; do not include private URLs, selectors, or account-specific content in public tour files. A step may optionally use `href` to navigate to another same-origin page and resume.

## API contract

Feature detection uses `/openapi.json`; calls degrade to a visible mock indicator when appropriate.

- `POST /api/chat/stream`: server-sent events for text and sentences.
- `POST /api/chat`: non-streaming fallback.
- `POST /v1/tts`: WAV or JSON timing/audio metadata, depending on server configuration.
- `POST /v1/tts/stream`: mono PCM stream.
- `POST /v1/stt`: multipart speech recognition.

The API is optional. The static mock demo can be used without a backend. The reference backend and its public-mode controls are experimental; see the repository security warning before connecting a public site.

## Lip-sync (mouth only)
`lipsync.js` (UMD, tests in `tests/lipsync.test.js`) drives six small mouth sprites (`avatars/tamsin/mouth/{closed,A,I,E,O,U}.webp`,
anchored by `mouth.json`) that cross-fade over a static expression frame; expression changes cross-fade over 180 ms and each expression has a
skin patch that hides its own mouth while she talks. Shapes come from server visemes that name vowel shapes, otherwise from the words' letters.
Smoothing: merge < 50 ms, min hold 70 ms, one-viseme look-ahead, 75 ms ease-in-out cross-fade, audio-RMS envelope (attack 30 ms / release 120 ms)
scaling openness, scaleY 0.92-1.0 and a 0-1.5 px jaw offset of the mouth layer only. Reduced motion: open/closed only, no scaleY or jaw.

## Live2D (opt-in)

Set `data-avatar-mode="live2d"` on the widget script to use the Live2D runtime. It consumes the same expression tags, smoothed lip-sync state and gaze target as the sprite avatar. The default path remains the sprite rig. PixiJS is vendored under `vendor/`. Cubism Core and `cubism4.min.js` (pixi-live2d-display, which bundles the Live2D Cubism Framework) are Live2D-licensed and excluded. Install Core only after accepting Live2D's licence by running `tools/live2d/fetch-core.sh` from the repository root. A missing Core or model silently falls back to sprites (with one console warning).

### Embed migration notes (Live2D)

- Nothing changes for existing embeds: without `data-avatar-mode="live2d"` the widget never loads PixiJS, Core or the model.
- To opt in: add `data-avatar-mode="live2d"`. Serve the model folder (`avatars/tamsin/live2d/`, ~14 MB, loaded only in this mode) and a Cubism Core
  script from a source the site owner has cleared (`data-live2d-core="<url>"`). **Do not self-host Core on a public site** without checking Live2D's
  licence terms: the EULA counts server hosting for third parties as distribution (`docs/live2d-pivot.md`).
- `data-live2d-model` lets an integrator point at another Cubism 4 model. A site that lets visitors pick or load arbitrary models is more likely
  to be a Live2D "Expandable Application" (needs Live2D review): keep to first-party models.
- Emotion tags, TTS (`words`, optional Rhubarb `cues` `[start, end, shape]` in the `/v1/tts` JSON), gaze and reduced motion drive the rig with no API change.
- Idle motion has three levels (`live2d-driver.js` `MOTION`): **full** (default: breath, blinks, head/body sway at the rig's authored idle
  amplitude, gaze), **calm** (when the host page sets `<html data-motion="safe">`, the afterlife ds SAFE FX switch: full breath and blinks,
  sway and gaze damped to 45%, never frozen) and **rest** (OS `prefers-reduced-motion`: rest pose plus blinks). Changes to `data-motion`
  apply live. The kit and the afterlife hub fork share this logic (`live2dMotion()` in guide.js). Only the hub's shell actually sets
  `data-motion`, so a standalone kit page runs **full** unless the host sets it.
- Dev stage: `dev/live2d-stage.html?zoom=4` renders the model at face scale through the same `live2d.js` + driver.
