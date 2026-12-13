const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '..', 'guide.js'), 'utf8');
const methods = source.slice(source.indexOf('    async getTurnstileToken('), source.indexOf('    /* ----- audio ----- */'));
const store = new Map();
const sandbox = {
  localStorage: { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) },
  SD: { turnstileSiteKey: 'test-site-key' }, API: 'https://example.test', Date, TextDecoder, DOMException,
  fetch: null, stripTags: (s) => s,
};
const Guide = vm.runInNewContext(`(class Guide { ${methods} })`, sandbox);

function widget() {
  store.clear();
  const guide = new Guide();
  guide.prefs = { persona: 'plain' };
  guide.sessionId = 'session';
  guide.getTurnstileToken = async () => 'good';
  return guide;
}

function stream(expires) {
  const data = [
    { type: 'grant', expires }, { type: 'text', delta: 'Hi. ' }, { type: 'done' },
  ].map((event) => `data: ${JSON.stringify(event)}\n\n`).join('');
  let read = false;
  return { ok: true, status: 200, body: { getReader: () => ({ read: async () => read ? { done: true } : (read = true, { value: new TextEncoder().encode(data), done: false }) }) } };
}

const chat = (guide) => guide.streamChat('Hi', new AbortController().signal, () => {}, () => {});
const futureExpiry = () => Math.floor(Date.now() / 1000) + 3600;

test('one Turnstile challenge covers eleven turns; only the expiry hint reaches storage', async () => {
  const guide = widget(), bodies = []; let challenges = 0, cookie = null;
  guide.getTurnstileToken = async () => { challenges++; return 'good'; };
  sandbox.fetch = async (_url, init) => {
    const body = JSON.parse(init.body); bodies.push(body);
    assert.equal(init.credentials, undefined);
    assert.equal(body.turnstile, cookie ? undefined : 'good');
    cookie = `grant-${bodies.length}`; // browser stores the server's HttpOnly Set-Cookie automatically
    return stream(futureExpiry());
  };
  for (let i = 0; i < 11; i++) await chat(guide);
  assert.equal(challenges, 1);
  assert.deepEqual(Object.keys(bodies[0]).sort(), ['message', 'plain', 'session_id', 'turnstile']);
  assert.ok(bodies.slice(1).every((body) => !Object.hasOwn(body, 'turnstile') && !Object.hasOwn(body, 'grant')));
  assert.equal(guide.loadGrant(), true);
  assert.deepEqual([...store.keys()], ['ahg.grantExp']);
  assert.ok([...store.values()].every((value) => /^\d+$/.test(value)));
  assert.ok(![...store.values()].some((value) => value.includes('grant-')));
});

test('a rejected grant cookie gets exactly one fresh Turnstile challenge', async () => {
  const guide = widget(), bodies = []; let challenges = 0;
  guide.saveGrant({ expires: futureExpiry() }); // JavaScript has an expiry hint but the cookie may be gone.
  guide.getTurnstileToken = async () => { challenges++; return 'fresh'; };
  sandbox.fetch = async (_url, init) => {
    const body = JSON.parse(init.body); bodies.push(body);
    return bodies.length === 1 ? { ok: false, status: 403 } : stream(futureExpiry());
  };
  await chat(guide);
  assert.equal(challenges, 1);
  assert.ok(!Object.hasOwn(bodies[0], 'turnstile'));
  assert.equal(bodies[1].turnstile, 'fresh');
  assert.ok(bodies.every((body) => !Object.hasOwn(body, 'grant')));
});

test('expired hint skips to Turnstile and a rejected challenge fails closed', async () => {
  const guide = widget(), bodies = [];
  guide.saveGrant({ expires: Math.floor(Date.now() / 1000) - 1 });
  assert.equal(guide.loadGrant(), false);
  guide.getTurnstileToken = async () => 'bad';
  sandbox.fetch = async (_url, init) => {
    bodies.push(JSON.parse(init.body));
    return { ok: false, status: 403 };
  };
  await assert.rejects(chat(guide), (error) => error.status === 403);
  assert.equal(bodies.length, 1);
  assert.equal(bodies[0].turnstile, 'bad');
});
