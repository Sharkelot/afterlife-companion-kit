import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const source = await readFile(new URL('../guide.js', import.meta.url), 'utf8');
const start = source.indexOf('  const LIVE2D_MODELS = [');
const end = source.indexOf('\n\n  /* ---------- Mock API', start);
const { selectLive2DModel, nextLive2DModel, live2dModelPath } = new Function(`${source.slice(start, end)}; return { selectLive2DModel, nextLive2DModel, live2dModelPath };`)();

test('model selection uses explicit URL, then known stored id, then default', () => {
  assert.equal(selectLive2DModel('avatars/tamsin/live2d-cowboy/model.model3.json', 'chibi'), 'cowboy');
  assert.equal(selectLive2DModel('https://afterlifehigh.com/guide/avatars/tamsin/live2d-cowboy/model.model3.json?v=2', 'chibi'), 'cowboy');
  assert.equal(selectLive2DModel(null, 'chibi'), 'chibi');
  assert.equal(selectLive2DModel(null, undefined), 'chibi-cowboy');
  assert.equal(selectLive2DModel(null, 'unknown'), 'chibi-cowboy');
});

test('model cycle is chibi-cowboy, chibi, cowboy, then back to chibi-cowboy', () => {
  assert.deepEqual(['chibi-cowboy', 'chibi', 'cowboy'].map(nextLive2DModel), ['chibi', 'cowboy', 'chibi-cowboy']);
  assert.equal(nextLive2DModel('cowboy'), 'chibi-cowboy');
});

test('default model path is the waist-up chibi-cowboy bundle', () => {
  assert.equal(live2dModelPath('chibi-cowboy'), 'avatars/tamsin/live2d-chibi-cowboy/model.model3.json');
  assert.ok(source.includes('data-l2d-model="chibi-cowboy"]{aspect-ratio:4/3'));
  assert.ok(source.includes("store.set('model', this.modelId)"));
});