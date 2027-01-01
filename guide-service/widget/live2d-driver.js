/* Pure Live2D parameter mapping and motion state. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.AfterlifeLive2D = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, Number.isFinite(x) ? x : 0));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  // [OpenY, Form, MouthO] per shape, picked from renders of the chibi-cowboy mouth (Form barely bends an open mouth, so height carries A/E/I):
  // A tall open, E medium + spread, I a narrow spread slit, O a tall oval, U a small round oval. MouthO is all-or-nothing (see sharpO).
  const VOWELS = { closed: [0, 0, 0], A: [1, .05, 0], I: [.5, 1, 0], U: [.5, -1, 1], E: [.7, .6, 0], O: [.85, -.3, 1] };
  // The rig cross-fades two mouth drawings on ParamMouthO: anything between ~.15 and .85 shows both at once (the ghost double mouth).
  const sharpO = (v) => ease((v - .4) / .2);
  // speech gain from the 0..1 line envelope: gated at silence, then linear, so the opening follows loudness for the whole line
  // (the old floor .6 + env^.4 squeezed every syllable into .85-1: one peak, then a flat plateau; replay of the hub voice lines: 45% -> 20% of open frames in .55-.75)
  const lipGain = (env) => ease((env - .02) / .06) * (.45 + .55 * clamp(env, 0, 1));
  // st: { weights: shape -> share (closed included, so a fade to/from closed ramps instead of jumping), env: 0..1 envelope, or open: gain 0..1 }
  function mouthParams(st, opts) {
    const weights = st && st.weights || {}, gain = st && st.env !== undefined ? lipGain(st.env) : clamp(st && st.open, 0, 1);
    const total = Object.keys(VOWELS).reduce((n, k) => n + clamp(weights[k], 0, 1), 0);
    let open = 0, form = 0, o = 0;
    if (total > 0) for (const [k, [y, f, r]] of Object.entries(VOWELS)) { const w = clamp(weights[k], 0, 1) / total; open += w * y; form += w * f; o += w * r; }
    // Form is lip spread, not opening: it follows sqrt(gain), so a spread I / rounded U keeps its shape on a quieter syllable
    const out = { ParamMouthOpenY: clamp(open * gain, 0, 1), ParamMouthForm: clamp(form * Math.sqrt(gain), -1, 1) };
    if (opts && (opts.hasMouthO || opts.params && opts.params.has('ParamMouthO'))) out.ParamMouthO = sharpO(o);   // not scaled by gain: a half O is the ghost; at gain 0 OpenY is 0 and the O mouth is just the closed line
    return out;
  }
  // Per-frame smoothing of the final ParamMouth* values: two cascaded first-order lags, so every shape change, open/close
  // and talk <-> idle hand-over is an S-shaped ramp (~90 ms 10-90%) instead of a one-frame step. Its ~55 ms delay is paid back by the lipsync look-ahead (leadMs).
  class MouthFilter {
    constructor(opts) { opts = opts || {}; this.attackMs = opts.attackMs || 28; this.releaseMs = opts.releaseMs || 34; this.a = {}; this.b = {}; this.last = null; }
    update(values, now) {
      const dt = this.last === null ? 16 : clamp(now - this.last, 0, 100); this.last = now;
      const out = Object.assign({}, values);
      for (const k of Object.keys(values)) {
        if (!/^ParamMouth/.test(k)) continue;
        const v = values[k];
        if (this.a[k] === undefined) { this.a[k] = this.b[k] = v; continue; }
        const tc = k === 'ParamMouthO' ? 6 : Math.abs(v) > Math.abs(this.b[k]) ? this.attackMs : this.releaseMs;   // MouthO swaps drawings: cross in ~2 frames, never linger half-way
        const c = 1 - Math.exp(-dt / tc);
        this.a[k] += (v - this.a[k]) * c; this.b[k] += (this.a[k] - this.b[k]) * c; out[k] = this.b[k];
      }
      return out;
    }
  }
  const EXPR_BASE = { ParamEyeLOpen: 0, ParamEyeROpen: 0, ParamEyeLSmile: 0, ParamEyeRSmile: 0, ParamBrowLY: 0, ParamBrowRY: 0, ParamBrowLForm: 0, ParamBrowRForm: 0, ParamMouthForm: 0, ParamMouthOpenY: 0, ParamMouthO: 0, ParamMouthPout: 0, ParamCheek: 0, ParamCheekPuff: 0, ParamEyeBallX: 0, ParamEyeBallY: 0, ParamEyeBallForm: 0, ParamFxTears: 0, ParamFxSparkle: 0, ParamFxGloom: 0, ParamAngleX: 0, ParamAngleY: 0, ParamAngleZ: 0 };
  const EXPR = {
    neutral: { ...EXPR_BASE }, happy: { ...EXPR_BASE, ParamEyeLSmile: 1, ParamEyeRSmile: 1, ParamEyeLOpen: -1, ParamEyeROpen: -1, ParamMouthForm: .65 }, joy: { ...EXPR_BASE, ParamEyeBallForm: .8, ParamFxSparkle: 1, ParamMouthOpenY: .9, ParamMouthForm: .65, ParamAngleZ: -4.8 },
    laugh: { ...EXPR_BASE, ParamEyeLSmile: 1, ParamEyeRSmile: 1, ParamEyeLOpen: -1, ParamEyeROpen: -1, ParamMouthOpenY: 1, ParamMouthForm: .4, ParamCheek: .6, ParamAngleY: 5.0 },
    tsundere: { ...EXPR_BASE, ParamBrowLY: .3, ParamBrowRY: -.2, ParamBrowLForm: -.35, ParamBrowRForm: .25, ParamAngleZ: -6.0 }, smug: { ...EXPR_BASE, ParamEyeLOpen: -.55, ParamEyeLSmile: .5, ParamBrowLY: -.25, ParamBrowRY: .75, ParamBrowLForm: -.5, ParamBrowRForm: .6, ParamMouthForm: .95 }, teasing: { ...EXPR_BASE, ParamEyeLOpen: -.15, ParamEyeROpen: -.15, ParamMouthForm: .45, ParamAngleX: 6.0 },
    embarrassed: { ...EXPR_BASE, ParamCheek: .7, ParamEyeLOpen: -.25, ParamEyeROpen: -.25, ParamBrowLY: .2, ParamBrowRY: .2, ParamAngleZ: 6.0 }, pout: { ...EXPR_BASE, ParamFxTears: 1, ParamMouthPout: .85, ParamMouthForm: -.8, ParamBrowLY: -.55, ParamBrowRY: -.55, ParamBrowLForm: .5, ParamBrowRForm: .5, ParamEyeLOpen: -.25, ParamEyeROpen: -.25, ParamAngleY: -2.4 }, angry: { ...EXPR_BASE, ParamBrowLY: -.7, ParamBrowRY: -.7, ParamBrowLForm: -.6, ParamBrowRForm: -.6, ParamMouthForm: -.4, ParamAngleZ: 7.2 },
    // wink: on the kit rigs ParamEyeL is the viewer-left eye (browser-verified); the s90 wink closes viewer-left
    surprised: { ...EXPR_BASE, ParamEyeLOpen: 1, ParamEyeROpen: 1, ParamEyeBallForm: -1, ParamBrowLY: .8, ParamBrowRY: .8, ParamMouthOpenY: 1, ParamMouthO: 1, ParamMouthForm: -.1, ParamAngleY: 3.0 }, thinking: { ...EXPR_BASE, ParamEyeLOpen: -.35, ParamEyeROpen: -.35, ParamBrowLY: .75, ParamBrowRY: -.45, ParamBrowLForm: -.35, ParamBrowRForm: .55, ParamEyeBallX: .75, ParamEyeBallY: .8, ParamMouthPout: .55, ParamMouthForm: -.7, ParamAngleX: 6.0, ParamAngleY: -2.0, ParamAngleZ: 4.2 }, wink: { ...EXPR_BASE, ParamEyeLOpen: -1, ParamEyeLSmile: .4, ParamMouthForm: .3 },
    sad: { ...EXPR_BASE, ParamFxTears: 1, ParamFxGloom: .5, ParamBrowLY: .55, ParamBrowRY: .55, ParamBrowLForm: .7, ParamBrowRForm: .7, ParamEyeLOpen: -.3, ParamEyeROpen: -.3, ParamMouthForm: -.7, ParamAngleY: -4.2 }, sigh: { ...EXPR_BASE, ParamEyeLOpen: -.4, ParamEyeROpen: -.4, ParamBrowLY: .2, ParamBrowRY: .2, ParamAngleY: -3.0 }, whisper: { ...EXPR_BASE, ParamEyeLOpen: -.15, ParamEyeROpen: -.15, ParamMouthOpenY: .12, ParamAngleZ: -2.4 }, talk: { ...EXPR_BASE, ParamMouthOpenY: 1, ParamMouthForm: .2 }, blink: { ...EXPR_BASE, ParamEyeLOpen: -1, ParamEyeROpen: -1 }
  };
  // Layered expression change, the way an animator keys it: eyes/brows lead, the mouth follows, head (and the hood physics it drives) last.
  // [pattern, delay ms, duration ms]; each layer is its own smoothstep, no global fade. An unknown param moves with the lead layer.
  const LAYERS = [[/^Param(Eye|Brow|Cheek$|Fx)/, 0, 140], [/^Param(Mouth|CheekPuff)/, 50, 170], [/^Param(Angle|BodyAngle)/, 90, 210]];
  const layerOf = (k) => Math.max(0, LAYERS.findIndex(([re]) => re.test(k)));
  class ExpressionBlender {
    constructor(opts) { this.reduced = !!(opts && opts.reduced); this.current = {}; this.from = {}; this.target = {}; this.starts = LAYERS.map(() => -1e9); }
    // interruptible: the new change starts from the live blended pose; a layer still moving restarts at once (no stall), an idle one waits its stagger
    set(name, now) { this.from = this.at(now); this.target = EXPR[name] || EXPR.neutral; this.starts = LAYERS.map(([, delay, dur], i) => now < this.starts[i] + dur ? now : now + delay); if (this.reduced) this.from = this.target; }
    progress(i, now) { return this.reduced ? 1 : ease((now - this.starts[i]) / LAYERS[i][2]); }
    at(now) { const p = LAYERS.map((_, i) => this.progress(i, now)), out = {}; for (const k of new Set([...Object.keys(this.from), ...Object.keys(this.target)])) { const thinkingTilt = this.target === EXPR.thinking && (k === 'ParamAngleX' || k === 'ParamAngleZ'); if (!(this.reduced && /^(ParamAngle|ParamBodyAngle)/.test(k) && !thinkingTilt)) out[k] = lerp(this.from[k] || 0, this.target[k] || 0, p[layerOf(k)]); } this.current = out; return out; }
  }
  const MOTION = { full: 1, calm: .45, rest: 0 };   // rest = OS prefers-reduced-motion: rest pose + blinks
  class IdleScheduler {
    constructor(opts) { opts = opts || {}; this.rng = opts.rng || Math.random; this.motion = MOTION[opts.motion] !== undefined ? opts.motion : opts.reduced ? 'rest' : 'full'; this.nextBlink = 0; this.blinkAt = 0; this.blinkLen = 190; this.double = false; this.gaze = { x: 0, y: 0 }; this.lastNow = null; this.gain = null; }
    get reduced() { return this.motion === 'rest'; }
    set reduced(v) { this.motion = v ? 'rest' : 'full'; }
    update(now, gaze) {
      const out = {};
      const dt = this.lastNow === null ? 16 : clamp(now - this.lastNow, 0, 100), target = MOTION[this.motion];
      this.gain = this.gain === null ? target : this.gain + (target - this.gain) * (1 - Math.exp(-dt / 350));
      if (Math.abs(this.gain - target) < .001) this.gain = target;
      this.lastNow = now;
      if (!this.nextBlink) this.nextBlink = now + 2500 + this.rng() * 3500;
      if (!this.blinkAt && now >= this.nextBlink) { this.blinkAt = now; this.blinkLen = 190; this.double = this.rng() < .18; }
      if (this.blinkAt) {
        const p = (now - this.blinkAt) / this.blinkLen;
        if (p < 1) out.ParamEyeLOpen = out.ParamEyeROpen = p < .37 ? 1 - ease(p / .37) : ease((p - .37) / .63);
        else { this.blinkAt = 0; this.nextBlink = now + (this.double ? 150 : 2500 + this.rng() * 3500); this.double = false; }
      }
      {
        const a = 1 - Math.exp(-dt / 180), gx = this.reduced ? 0 : clamp(gaze && gaze.x, -1, 1), gy = this.reduced ? 0 : clamp(gaze && gaze.y, -1, 1);
        this.gaze.x += (gx - this.gaze.x) * a; this.gaze.y += (gy - this.gaze.y) * a;
        const t = now / 1000, k = this.gain;   // calm (ds SAFE) keeps breath + blinks and damps sway/gaze; it never freezes
        out.ParamBreath = this.reduced ? k * (.5 + .5 * Math.sin(t * 2 * Math.PI / 3.5)) : .5 + .5 * Math.sin(t * 2 * Math.PI / 3.5);
        // amplitudes follow the rig's authored idle (model.idle.motion3.json: AngleX ±5.9, AngleZ ±3.9, BodyAngleX ≈±3)
        out.ParamAngleX = k ? k * (4.5 * Math.sin(t * .53) + 1.4 * Math.sin(t * 1.31 + 1) + this.gaze.x * 12) : 0;
        out.ParamAngleY = k ? k * (2 * Math.sin(t * .41 + 2) + this.gaze.y * 9) : 0;
        out.ParamAngleZ = k ? k * (3.2 * Math.sin(t * .29) + .8 * Math.sin(t * .83)) : 0;
        out.ParamBodyAngleX = k ? k * (4.8 * Math.sin(t * .21 + .5) + this.gaze.x * 3) : 0;
        out.ParamBodyAngleZ = k ? k * 1.6 * Math.sin(t * .17 + 1.3) : 0;
        out.ParamArmLA = k ? k * 1.5 * Math.sin(t * .21 + .5 + Math.PI) : 0;
        out.ParamArmRA = k ? k * 1.5 * Math.sin(t * .21 + .5) : 0;
        out.ParamEyeBallX = k ? k * this.gaze.x * .9 : 0; out.ParamEyeBallY = k ? k * this.gaze.y * .9 : 0;
      }
      return out;
    }
  }
  const RANGES = { ParamEyeLOpen: [0, 1], ParamEyeROpen: [0, 1], ParamEyeLSmile: [0, 1], ParamEyeRSmile: [0, 1], ParamBrowLY: [-1, 1], ParamBrowRY: [-1, 1], ParamBrowLForm: [-1, 1], ParamBrowRForm: [-1, 1], ParamMouthForm: [-1, 1], ParamMouthOpenY: [0, 1], ParamMouthO: [0, 1], ParamMouthPout: [0, 1], ParamCheek: [0, 1], ParamCheekPuff: [0, 1], ParamAngleX: [-30, 30], ParamAngleY: [-30, 30], ParamAngleZ: [-30, 30], ParamBodyAngleX: [-10, 10], ParamBodyAngleY: [-10, 10], ParamBodyAngleZ: [-10, 10], ParamEyeBallX: [-1, 1], ParamEyeBallY: [-1, 1], ParamBreath: [0, 1], ParamArmLA: [-10, 10], ParamArmLB: [-10, 10], ParamArmRA: [-10, 10], ParamArmRB: [-10, 10], ParamLegLB: [-10, 10], ParamLegRB: [-10, 10], ParamLegLX: [-10, 10], ParamLegRX: [-10, 10], ParamLegLA: [-10, 10], ParamLegRA: [-10, 10], ParamHandL: [-10, 10], ParamHandR: [-10, 10], ParamBustY: [-1, 1], ParamCloth0: [-1, 1], ParamCloth1: [-1, 1], ParamEyeBallForm: [-1, 1], ParamFxTears: [0, 1], ParamFxSparkle: [0, 1], ParamFxGloom: [0, 1], ParamHairFront: [-1, 1], ParamHairFront2: [-1, 1], ParamHairBack: [-1, 1], ParamHairBack2: [-1, 1], ParamHairFrontV: [-1, 1], ParamHairBackV: [-1, 1], ParamSkirtL: [-1, 1], ParamSkirtC: [-1, 1], ParamSkirtR: [-1, 1], ParamSkirtT1: [-1, 1], ParamAcc0: [-1, 1], ParamAcc1: [-1, 1], ParamAcc2: [-1, 1], ParamAcc3: [-1, 1], ParamAcc4: [-1, 1], ParamAcc5: [-1, 1], ParamAcc6: [-1, 1], ParamAcc7: [-1, 1] };
  function compose({ idle = {}, expr = {}, mouth = {}, override = {}, params, talking = false, mouthBlend = 1 } = {}) {
    const keys = new Set([...Object.keys(idle), ...Object.keys(expr), ...Object.keys(mouth), ...Object.keys(override)]), out = {};
    for (const k of keys) {
      if (!RANGES[k]) continue;
      if (params && !params.has(k)) continue;
      const range = RANGES[k] || [-1, 1], blink = k === 'ParamEyeLOpen' || k === 'ParamEyeROpen';
      let v = (idle[k] || 0) + (expr[k] || 0);
      if (blink) v = (idle[k] === undefined ? 1 : idle[k]) * (1 + (expr[k] || 0));
      // speech owns the whole mouth: an expression's pout / O left under a talking mouth drew a second mouth. Silent, the expression owns it.
      if (talking && /^ParamMouth/.test(k)) v = lerp(v, mouth[k] || 0, clamp(mouthBlend, 0, 1));
      if (k === 'ParamMouthO') v = sharpO(v);
      out[k] = clamp(override[k] === undefined ? v : override[k], range[0], range[1]);
    }
    return out;
  }
  return { VOWELS, EXPR, LAYERS, MOTION, lipGain, mouthParams, MouthFilter, ExpressionBlender, IdleScheduler, compose, RANGES };
});
