'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { EXPR, mouthParams, ExpressionBlender, IdleScheduler, compose } = require('../live2d-driver.js');

test('expression table covers the chat emotion set', () => {
  for (const name of ['neutral', 'happy', 'joy', 'laugh', 'tsundere', 'smug', 'teasing', 'embarrassed', 'pout', 'angry', 'surprised', 'thinking', 'wink', 'sad', 'sigh', 'whisper']) assert.ok(EXPR[name], name);
});

test('lipsync cues map to normalized vowel parameters and optional O control', () => {
  for (const [key, open] of Object.entries({ closed: 0, A: 1, I: .35, E: .55, O: .75, U: .3 })) {
    const p = mouthParams({ weights: { [key]: 1 }, open: 1 }, { hasMouthO: true });
    assert.equal(p.ParamMouthOpenY, open, key);
    if (key === 'O') assert.equal(p.ParamMouthO, 1);
    if (key === 'U') assert.equal(p.ParamMouthO, .5);
  }
  assert.deepEqual(mouthParams({ weights: { A: 1 }, open: .25 }), { ParamMouthOpenY: .25, ParamMouthForm: .025 });
  const blend = mouthParams({ weights: { A: 1, I: 1, E: 1, O: 1, U: 1 }, open: 1 });
  assert.ok(blend.ParamMouthOpenY < 1);
});

test('expression fades monotonically to its target and wink closes one eye', () => {
  const b = new ExpressionBlender(); b.set('happy', 0);
  const values = [0, 50, 100, 175, 250, 350].map((t) => b.at(t).ParamMouthForm);
  assert.deepEqual(values, [...values].sort((a, z) => a - z));
  assert.equal(values.at(-1), .35);
  b.set('wink', 400); const wink = b.at(750);
  assert.equal(wink.ParamEyeLOpen, -1); assert.equal(wink.ParamEyeROpen || 0, 0);
});

test('idle blink timing is seeded and reduced motion holds sway, gaze and breath at rest', () => {
  const idle = new IdleScheduler({ rng: () => 0 });
  assert.equal(idle.update(0).ParamBreath !== undefined, true);
  assert.equal(idle.update(2499).ParamEyeLOpen, undefined);
  assert.equal(idle.update(2500).ParamEyeLOpen, 1);
  assert.ok(idle.update(2535).ParamEyeLOpen < 1);
  const reduced = new IdleScheduler({ reduced: true, rng: () => 0 });
  const pose = reduced.update(0);
  for (const k of ['ParamBreath', 'ParamAngleX', 'ParamAngleY', 'ParamAngleZ', 'ParamBodyAngleX', 'ParamEyeBallX', 'ParamEyeBallY']) assert.equal(pose[k], 0, k);
});

test('switching to reduced motion mid-session writes rest values (the runtime would otherwise keep the last pose)', () => {
  const idle = new IdleScheduler({ rng: () => 0.5 });
  let moving = {}; for (let t = 0; t < 3000; t += 16) moving = idle.update(t, { x: 1, y: 1 });
  assert.ok(Math.abs(moving.ParamAngleX) > 0.5 && moving.ParamBreath > 0, 'starts from a moving, looking pose');
  idle.reduced = true;
  const rest = compose({ idle: idle.update(3016, { x: 1, y: 1 }), expr: {} });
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

test('calm (ds SAFE) stays alive: full breath, damped sway; full mode sways visibly', () => {
  const range = (motion, k) => { const idle = new IdleScheduler({ motion, rng: () => 0.5 }), v = []; for (let t = 0; t < 12000; t += 50) v.push(idle.update(t, { x: 0, y: 0 })[k]); return Math.max(...v) - Math.min(...v); };
  assert.ok(range('calm', 'ParamBreath') > .9 && range('full', 'ParamBreath') > .9);
  assert.ok(range('full', 'ParamAngleX') > 6, 'full head sway is visible (authored idle is ±5.9)');
  assert.ok(range('calm', 'ParamAngleX') > 2.5 && range('calm', 'ParamAngleX') < range('full', 'ParamAngleX'));
  assert.equal(range('rest', 'ParamAngleX'), 0); assert.equal(range('rest', 'ParamBreath'), 0);
  assert.equal(new IdleScheduler({ reduced: true }).motion, 'rest');
});
