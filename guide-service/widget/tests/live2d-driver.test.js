'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { EXPR, LAYERS, lipGain, mouthParams, MouthFilter, ExpressionBlender, IdleScheduler, compose } = require('../live2d-driver.js');

test('expression table covers the chat emotion set and authored talk target', () => {
  for (const name of ['neutral', 'happy', 'joy', 'laugh', 'tsundere', 'smug', 'teasing', 'embarrassed', 'pout', 'angry', 'surprised', 'thinking', 'wink', 'sad', 'sigh', 'whisper', 'talk', 'blink']) assert.ok(EXPR[name], name);
  for (const name of ['happy', 'laugh']) {
    assert.equal(EXPR[name].ParamEyeLSmile, 1);
    assert.equal(EXPR[name].ParamEyeRSmile, 1);
    assert.ok(EXPR[name].ParamEyeLOpen < 0 && EXPR[name].ParamEyeROpen < 0);
  }
  assert.ok(EXPR.laugh.ParamMouthOpenY >= .9);
  assert.equal(EXPR.joy.ParamFxSparkle, 1);
  assert.ok(EXPR.joy.ParamMouthOpenY > .5);
  assert.equal(EXPR.joy.ParamEyeLOpen, 0, 'joy leaves both eyes fully open');
  assert.equal(EXPR.surprised.ParamMouthO, 1);
  assert.equal(EXPR.surprised.ParamMouthOpenY, 1);
  assert.equal(EXPR.surprised.ParamEyeBallForm, -1, 'shrinks the iris to expose more eye white');
  const surprised = compose({ expr: EXPR.surprised, params: new Set(['ParamEyeLOpen', 'ParamEyeROpen']) });
  assert.ok(surprised.ParamEyeLOpen >= .99 && surprised.ParamEyeROpen >= .99);
  const blinkingSurprise = compose({ idle: { ParamEyeLOpen: .5, ParamEyeROpen: .5 }, expr: EXPR.surprised, params: new Set(['ParamEyeLOpen', 'ParamEyeROpen']) });
  assert.equal(blinkingSurprise.ParamEyeLOpen, 1);
  assert.equal(blinkingSurprise.ParamEyeROpen, 1);
  assert.equal(EXPR.laugh.ParamMouthOpenY, 1);
  assert.equal(EXPR.laugh.ParamCheek, .6);
  assert.equal(EXPR.laugh.ParamAngleY, 5, 'laugh tilts the head back for a wide open cue');
  assert.equal(EXPR.thinking.ParamEyeLOpen, -.35);
  assert.equal(EXPR.thinking.ParamEyeROpen, -.35);
  assert.ok(EXPR.thinking.ParamEyeBallX > 0 && EXPR.thinking.ParamEyeBallY > 0);
  assert.notEqual(EXPR.thinking.ParamBrowLY, EXPR.thinking.ParamBrowRY);
  assert.equal(EXPR.thinking.ParamMouthForm, -.7);
  assert.equal(EXPR.thinking.ParamMouthPout, .55);
  assert.equal(EXPR.thinking.ParamAngleX, 6);
  assert.equal(EXPR.thinking.ParamAngleY, -2);
  assert.equal(EXPR.thinking.ParamAngleZ, 4.2);
  for (const name of ['pout', 'sad']) assert.equal(EXPR[name].ParamFxTears, 1);
  assert.notEqual(EXPR.smug.ParamBrowLY, EXPR.smug.ParamBrowRY);
  assert.ok(EXPR.talk.ParamMouthOpenY > .9);
});

test('lipsync shapes map to distinct vowel tuples and drive the O mouth', () => {
  const tuple = (k) => { const p = mouthParams({ weights: { [k]: 1 }, open: 1 }, { hasMouthO: true }); return [p.ParamMouthOpenY, p.ParamMouthForm, p.ParamMouthO]; };
  assert.deepEqual(tuple('closed'), [0, 0, 0]);
  assert.equal(tuple('A')[0], 1, 'A opens fully');
  assert.equal(tuple('O')[2], 1, 'O uses the rig O mouth');
  const vowels = ['A', 'I', 'U', 'E', 'O'];
  for (const a of vowels) for (const b of vowels) if (a < b) {
    const d = Math.hypot(...tuple(a).map((v, i) => v - tuple(b)[i]));
    assert.ok(d > .3, `${a} vs ${b} too similar (${d.toFixed(2)})`);
  }
  assert.ok(tuple('I')[1] > .6 && tuple('U')[1] < -.6, 'I spreads, U rounds');
  const p = mouthParams({ weights: { A: 1 }, open: .25 });
  assert.deepEqual(p, { ParamMouthOpenY: .25, ParamMouthForm: .025 });   // Form follows sqrt(gain): a quiet syllable keeps its lip shape
  for (const v of vowels) assert.ok(tuple(v)[0] >= .5, `${v} opens enough to read at a glance`);
  // the rig's open mouth barely bends with Form, so the open/spread mouths must differ in height and the round ones in size
  assert.ok(tuple('A')[0] - tuple('E')[0] >= .3 && tuple('E')[0] - tuple('I')[0] >= .19 && tuple('O')[0] - tuple('U')[0] >= .3);
});

test('a fade to or from closed ramps the opening instead of jumping to the full shape', () => {
  const ys = [0, .1, .25, .5, .75, 1].map((t) => mouthParams({ weights: { closed: 1 - t, A: t }, open: 1 }).ParamMouthOpenY);
  assert.deepEqual(ys, [0, .1, .25, .5, .75, 1]);
  assert.equal(mouthParams({ weights: {}, open: 1 }).ParamMouthOpenY, 0);
});

test('mouth filter: no one-frame steps, ~50 ms delay, settles, leaves other params alone', () => {
  const f = new MouthFilter(); let prev = f.update({ ParamMouthOpenY: 0, ParamAngleX: 3 }, 0).ParamMouthOpenY, half = null, maxStep = 0;
  for (let t = 16; t <= 400; t += 16) {
    const out = f.update({ ParamMouthOpenY: t < 200 ? 1 : 0, ParamAngleX: 3 }, t);
    assert.equal(out.ParamAngleX, 3);
    maxStep = Math.max(maxStep, Math.abs(out.ParamMouthOpenY - prev)); prev = out.ParamMouthOpenY;
    if (half === null && out.ParamMouthOpenY >= .5) half = t;
    if (t === 192) assert.ok(out.ParamMouthOpenY > .95, 'opens fully within ~190 ms');
  }
  assert.ok(maxStep <= .3, `max frame step ${maxStep.toFixed(2)}`);
  assert.ok(half <= 64, `half-open after ${half} ms (sync budget)`);
  assert.ok(prev < .05, 'closes again');
});

test('speech through lipsync -> driver -> filter is smooth, wide and shape-varied', () => {
  const L = require('../lipsync.js');
  const words = 'Hello there, I can show you around the wiki and the moon garden today.'.split(' ');
  let t = 0; const timed = words.map((w) => { const d = .09 * Math.max(2, w.length); const o = { w, start: t, end: t + d }; t += d; return o; });
  const ls = new L.Lipsync(); ls.setTimeline(L.smoothVisemes(L.visemesFromWords(timed)));
  const f = new MouthFilter(), ys = [], forms = new Set(); let prev = 0, maxStep = 0, oMax = 0;
  for (let ms = 0; ms < t * 1000; ms += 16) {
    const st = ls.update(ms / 1000, ms, .5 + .5 * Math.abs(Math.sin(ms / 90)));
    const e = L.easeInOut(st.p), w = { [st.from]: 1 - e }; w[st.to] = (w[st.to] || 0) + e;
    const out = f.update(compose({ mouth: mouthParams({ weights: w, open: st.open, active: st.active, patch: st.patch }, { hasMouthO: true }), talking: st.active, mouthBlend: st.patch }), ms);
    const y = out.ParamMouthOpenY || 0; ys.push(y); maxStep = Math.max(maxStep, Math.abs(y - prev)); prev = y;
    if (y > .2) forms.add(Math.round(out.ParamMouthForm * 5)); oMax = Math.max(oMax, out.ParamMouthO || 0);
  }
  const mean = ys.reduce((a, b) => a + b, 0) / ys.length;
  assert.ok(maxStep <= .3, `frame step ${maxStep.toFixed(2)}`);
  assert.ok(mean > .4, `speech mean OpenY ${mean.toFixed(2)} (was ~0.25)`);
  assert.ok(Math.max(...ys) > .9, 'stressed vowels open near 1');
  assert.ok(forms.size >= 4 && oMax > .5, `distinct lip shapes (${forms.size} forms, O ${oMax.toFixed(2)})`);
});

test('expression fades monotonically and wink closes the viewer-left eye (ParamEyeL on the kit rigs)', () => {
  const b = new ExpressionBlender(); b.set('happy', 0);
  const values = [0, 50, 100, 175, 250, 350].map((t) => b.at(t).ParamMouthForm);
  assert.deepEqual(values, [...values].sort((a, z) => a - z));
  assert.equal(values.at(-1), .65);
  b.set('wink', 400); const wink = b.at(750);
  assert.equal(wink.ParamEyeROpen || 0, 0); assert.equal(wink.ParamEyeLOpen, -1);
  const winkPose = compose({ expr: wink, params: new Set(['ParamEyeLOpen', 'ParamEyeROpen']) });
  assert.ok(winkPose.ParamEyeLOpen <= .05);
  assert.ok(winkPose.ParamEyeROpen >= .9);
});

test('instant expression changes clear omitted marks and preserve default-open eyes', () => {
  const b = new ExpressionBlender({ reduced: true });
  b.set('joy', 0); assert.equal(b.at(0).ParamFxSparkle, 1);
  b.set('pout', 1); const pout = b.at(1);
  assert.equal(pout.ParamFxSparkle, 0); assert.equal(pout.ParamFxTears, 1);
  b.set('neutral', 2);
  const neutral = compose({ expr: b.at(2), params: new Set(['ParamEyeLOpen', 'ParamEyeROpen', 'ParamFxTears', 'ParamFxSparkle']) });
  assert.equal(neutral.ParamEyeLOpen, 1); assert.equal(neutral.ParamEyeROpen, 1);
  assert.equal(neutral.ParamFxTears, 0); assert.equal(neutral.ParamFxSparkle, 0);
});

test('rest keeps the thinking expression tilt while suppressing idle and other expression angles', () => {
  const b = new ExpressionBlender({ reduced: true });
  b.set('thinking', 0); const thinking = b.at(0);
  assert.equal(thinking.ParamAngleX, 6); assert.equal(thinking.ParamAngleZ, 4.2);
  b.set('joy', 1); const joy = b.at(1);
  assert.equal(joy.ParamAngleZ, undefined);
});

test('idle blink timing is seeded and reduced motion holds sway, gaze, arms and breath at rest', () => {
  const idle = new IdleScheduler({ rng: () => 0 });
  assert.equal(idle.update(0).ParamBreath !== undefined, true);
  assert.equal(idle.update(2499).ParamEyeLOpen, undefined);
  assert.equal(idle.update(2500).ParamEyeLOpen, 1);
  assert.ok(idle.update(2535).ParamEyeLOpen < 1);
  const reduced = new IdleScheduler({ reduced: true, rng: () => 0 });
  const pose = reduced.update(0);
  for (const k of ['ParamBreath', 'ParamAngleX', 'ParamAngleY', 'ParamAngleZ', 'ParamBodyAngleX', 'ParamEyeBallX', 'ParamEyeBallY', 'ParamArmLA', 'ParamArmRA']) assert.equal(pose[k], 0, k);
});

test('switching to reduced motion ramps to explicit rest values (runtime keeps last values otherwise)', () => {
  const idle = new IdleScheduler({ rng: () => 0.5 });
  let moving = {}; for (let t = 0; t < 3000; t += 16) moving = idle.update(t, { x: 1, y: 1 });
  moving = idle.update(3000, { x: 1, y: 1 });
  assert.ok(Math.abs(moving.ParamAngleX) > 0.5 && moving.ParamBreath > 0, 'starts from a moving, looking pose');
  idle.reduced = true;
  let prev = moving, duration = 0, rest;
  for (let t = 3016; t <= 6000; t += 16) {
    const next = idle.update(t, { x: 1, y: 1 });
    for (const k of ['ParamAngleX', 'ParamAngleZ', 'ParamBodyAngleX']) assert.ok(Math.abs(next[k] - prev[k]) <= 2, `${k}: ${prev[k]} -> ${next[k]}`);
    if (t <= 3500 && Object.values(next).some((v) => v !== 0)) duration = t - 3000;
    prev = next; rest = next;
  }
  assert.ok(duration >= 250, `ramp lasted ${duration} ms`);
  for (const k of ['ParamBreath', 'ParamAngleX', 'ParamAngleY', 'ParamAngleZ', 'ParamBodyAngleX', 'ParamEyeBallX', 'ParamEyeBallY']) assert.equal(rest[k], 0, k);
});

test('composition clamps values, overrides mouth during speech, and remains frame-smooth', () => {
  const params = new Set(['ParamEyeLOpen', 'ParamEyeROpen', 'ParamMouthOpenY', 'ParamMouthForm', 'ParamAngleX']);
  const clamped = compose({ idle: { ParamAngleX: 100, ParamEyeLOpen: 0 }, expr: { ParamEyeLOpen: .5 }, params });
  assert.equal(clamped.ParamAngleX, 30); assert.equal(clamped.ParamEyeLOpen, 0);
  let previous = compose({ expr: { ParamMouthOpenY: .7 }, params }).ParamMouthOpenY;
  for (let i = 0; i < 20; i++) {
    const t = (i + 1) / 20;
    const mouth = mouthParams({ weights: { A: t, closed: 1 - t }, open: t });
    const next = compose({ expr: { ParamMouthOpenY: .7 }, mouth, talking: true, mouthBlend: t, params }).ParamMouthOpenY;
    assert.ok(Math.abs(next - previous) <= .2, `${previous} -> ${next}`); previous = next;
  }
});

test('explicit overrides clamp to rig bounds, win over all composed values, and ignore unknown IDs', () => {
  const params = new Set(['ParamArmLA', 'ParamHairFront', 'ParamMouthOpenY']);
  assert.deepEqual(compose({ idle: { ParamArmLA: 1 }, expr: { ParamArmLA: 2 }, mouth: { ParamMouthOpenY: 1 }, talking: true, override: { ParamArmLA: 40, ParamHairFront: 2, ParamMouthOpenY: -3, ParamNoSuchThing: 2 }, params }), { ParamArmLA: 10, ParamHairFront: 1, ParamMouthOpenY: 0 });
  assert.deepEqual(compose({ override: { ParamArmLB: 4, ParamUnknown: 1 }, params: new Set(['ParamArmLA']) }), {});
});

test('idle arm sway is small, counter-phase, and motion-scaled', () => {
  const full = new IdleScheduler({ motion: 'full' }).update(2500), calm = new IdleScheduler({ motion: 'calm' }).update(2500);
  assert.ok(Math.abs(full.ParamArmLA) <= 1.5 && Math.abs(full.ParamArmRA) <= 1.5);
  assert.ok(Math.abs(full.ParamArmLA + full.ParamArmRA) < 1e-9);
  assert.ok(Math.abs(calm.ParamArmRA - full.ParamArmRA * .45) < 1e-9);
  assert.equal(new IdleScheduler({ motion: 'rest' }).update(2500).ParamArmLA, 0);
});

test('idle body sway clears 1.5 degrees within five seconds', () => {
  const idle = new IdleScheduler({ motion: 'full', rng: () => .5 });
  const values = []; for (let t = 0; t <= 5000; t += 50) values.push(idle.update(t, { x: 0, y: 0 }).ParamBodyAngleX);
  assert.ok(Math.max(...values) - Math.min(...values) >= 1.5);
});

test('calm (ds SAFE) stays alive: full breath, damped sway; full mode sways visibly', () => {
  const range = (motion, k) => { const idle = new IdleScheduler({ motion, rng: () => 0.5 }), v = []; for (let t = 0; t < 12000; t += 50) v.push(idle.update(t, { x: 0, y: 0 })[k]); return Math.max(...v) - Math.min(...v); };
  assert.ok(range('calm', 'ParamBreath') > .9 && range('full', 'ParamBreath') > .9);
  assert.ok(range('full', 'ParamAngleX') > 6, 'full head sway is visible (authored idle is ±5.9)');
  assert.ok(range('calm', 'ParamAngleX') > 2.5 && range('calm', 'ParamAngleX') < range('full', 'ParamAngleX'));
  assert.equal(range('rest', 'ParamAngleX'), 0); assert.equal(range('rest', 'ParamBreath'), 0);
  assert.equal(new IdleScheduler({ reduced: true }).motion, 'rest');
});

test('silent, the expression owns the mouth; talking, speech owns all of it (no pout or O left under the talking mouth)', () => {
  assert.equal(compose({ expr: { ParamMouthOpenY: .8 }, mouth: { ParamMouthOpenY: 0 } }).ParamMouthOpenY, .8);
  assert.equal(compose({ expr: { ParamMouthOpenY: .8 }, mouth: { ParamMouthOpenY: .2 } }).ParamMouthOpenY, .8);
  const talk = compose({ expr: EXPR.thinking, mouth: mouthParams({ weights: { A: 1 }, open: 1 }), talking: true, mouthBlend: 1 });
  assert.equal(talk.ParamMouthPout, 0); assert.equal(talk.ParamMouthOpenY, 1);
});

test('MouthO never sits half-way (the rig draws both mouths there), through speech, hand-over and expression fades', () => {
  for (let t = 0; t <= 1; t += .05) {
    const o = mouthParams({ weights: { A: 1 - t, O: t }, open: .6 }, { hasMouthO: true }).ParamMouthO;
    assert.ok(o <= .02 || o >= .98 || Math.abs(t - .5) <= .1, `A->O at ${t.toFixed(2)}: MouthO ${o}`);
    const hand = compose({ expr: EXPR.surprised, mouth: { ParamMouthOpenY: .5, ParamMouthO: 0 }, talking: true, mouthBlend: t }).ParamMouthO;
    assert.ok(hand <= .02 || hand >= .98 || Math.abs(t - .5) <= .1, `hand-over ${t.toFixed(2)}: ${hand}`);
  }
  const f = new MouthFilter(); f.update({ ParamMouthO: 0 }, 0); let v; for (let t = 16; t <= 48; t += 16) v = f.update({ ParamMouthO: 1 }, t).ParamMouthO;
  assert.ok(v > .9, `MouthO crosses in ~3 frames (${v.toFixed(2)})`);
});

test('speech gain tracks the envelope: gated at silence, linear above, no plateau', () => {
  assert.equal(lipGain(0), 0); assert.equal(lipGain(.01), 0); assert.equal(lipGain(1), 1);
  const g = [.2, .4, .6, .8, 1].map(lipGain), d = g.slice(1).map((x, i) => x - g[i]);
  for (const x of d) assert.ok(Math.abs(x - .11) < 1e-9, `even steps ${d}`);   // env .2 -> 1 spans .56 -> 1 (was .81 -> 1)
  assert.equal(mouthParams({ weights: { A: 1 }, env: .5, open: 1 }).ParamMouthOpenY, lipGain(.5), 'env wins over open');
});

test('layered expression change: eyes/brows lead, mouth follows, head last; each 120-220 ms; interruptible without a jump', () => {
  for (const [, , dur] of LAYERS) assert.ok(dur >= 120 && dur <= 220);
  const b = new ExpressionBlender(); b.set('laugh', 0);
  const share = (t, k) => b.at(t)[k] / EXPR.laugh[k];
  assert.ok(share(50, 'ParamEyeLSmile') > .2 && share(50, 'ParamMouthOpenY') === 0 && share(50, 'ParamAngleY') === 0, 'at 50 ms only the eyes move');
  assert.ok(share(100, 'ParamEyeLSmile') > share(100, 'ParamMouthOpenY') && share(100, 'ParamMouthOpenY') > share(100, 'ParamAngleY'));
  assert.ok(share(200, 'ParamEyeLSmile') === 1 && share(200, 'ParamMouthOpenY') > .9 && share(200, 'ParamAngleY') < .7);
  assert.equal(share(300, 'ParamAngleY'), 1);
  // interrupt mid-transition: the pose is continuous and every layer already in motion keeps going at once
  b.set('neutral', 0); b.set('laugh', 0); const before = b.at(120); b.set('thinking', 120);
  let prev = b.at(120); for (const k of Object.keys(before)) assert.ok(Math.abs(prev[k] - before[k]) < 1e-9, k);
  for (let t = 136; t <= 500; t += 16) { const cur = b.at(t); for (const k of Object.keys(cur)) assert.ok(Math.abs(cur[k] - prev[k]) <= Math.abs(EXPR.laugh[k] - EXPR.thinking[k]) * .2 + 1e-9, `${k} at ${t}`); prev = cur; }
  assert.equal(prev.ParamAngleZ, EXPR.thinking.ParamAngleZ);
  assert.ok(b.at(136).ParamAngleY !== before.ParamAngleY, 'a moving head layer does not stall for its stagger');
});
