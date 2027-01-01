/* The answers service: what it takes, what it keeps, what it hides, and that the pages stand without it. */
const assert = require('node:assert'), fs = require('node:fs'), path = require('node:path'), os = require('node:os');
process.removeAllListeners('warning');
(async () => {
  const S = await import('../service/answers.mjs'), { serve, database, limiter } = await import('../service/local.mjs');
  const places = require('../service/villages.json'), V = 'karanai-944827', at = 'http://localhost:9';
  assert.equal(places[V][0], 427); assert(!('karan-151032' in places)); // Karan has homes without a tap
  const now = Date.parse('2026-12-29T19:00:00Z'), fresh = () => ({ DB: database(':memory:'), LOCAL_ONLY: true });
  const post = (env, body, o = {}, t = now) => { const b = typeof body === 'string' ? body : JSON.stringify(body); return S.handle(new Request((o.url || at) + '/answers', { method: 'POST', body: b, headers: { origin: at, 'content-type': 'application/json', 'content-length': String(b.length), ...o.h } }), env, t); };
  const get = async (env, v, t = now) => (await S.handle(new Request(at + '/answers' + (v ? '?village=' + v : '')), env, t)).json();
  const yes = { village: V, water: 'yes' }, no = { village: V, water: 'no' };
  let env = fresh();
  // refused, and nothing written
  for (const [b, h, want] of [[{ village: 'nowhere-1', water: 'yes' }, {}, 404], [{ village: '__proto__', water: 'yes' }, {}, 404], [{ village: 'karan-151032', water: 'no' }, {}, 404], [{ village: V, water: 'maybe' }, {}, 400], [{ ...yes, name: 'x' }, {}, 400], ['[]', {}, 400], ['null', {}, 400], ['{', {}, 400],
    ["{\"village\":\"" + V + "' OR 1=1 --\",\"water\":\"yes\"}", {}, 404], [yes, { origin: 'https://other.example' }, 403], [yes, { origin: '' }, 403], [yes, { 'content-type': 'text/plain' }, 415], ['{"village":"' + 'a'.repeat(400) + '"}', {}, 413]])
    assert.equal((await post(env, b, { h })).status, want, JSON.stringify(b).slice(0, 80));
  assert.equal((await S.handle(new Request(at + '/answers', { method: 'DELETE' }), env)).status, 405);
  // the size is checked as the body arrives, whatever length it claims; an empty body is a plain refusal
  const raw = (body, length) => { const h = { origin: at, 'content-type': 'application/json' }; if (length != null) h['content-length'] = length; return S.handle(new Request(at + '/answers', { method: 'POST', body, headers: h, duplex: 'half' }), env, now); };
  assert.equal((await raw(undefined, '0')).status, 400); assert.equal((await raw('', '0')).status, 400);
  for (const n of [undefined, '', '-1', '1e2', '5, 5', '999999']) assert.equal((await raw(JSON.stringify(yes), n)).status, 413, String(n));
  let pulls = 0; const endless = new ReadableStream({ pull(c) { if (++pulls > 500) c.close(); else c.enqueue(new Uint8Array(100).fill(32)); } });
  assert.equal((await raw(endless, '50')).status, 413); assert(pulls < 10, 'read ' + pulls + ' pieces');
  assert.equal(env.DB.raw.prepare('SELECT COUNT(*) n FROM answers').get().n, 0);
  // small counts are hidden, then shown; the date is India's
  for (let i = 0; i < 9; i++) assert.deepEqual(await (await post(env, no)).json(), { few: true });
  assert.deepEqual(await get(env), { villages: 0, yes: 0, no: 0, mostlyNo: 0, districts: {} });
  assert.deepEqual(await (await post(env, yes)).json(), { yes: 1, no: 9 });
  assert.deepEqual(env.DB.raw.prepare('SELECT * FROM answers').all().map(r => ({ ...r })), [{ village: V, day: '2026-12-30', yes: 1, no: 9 }]);
  // nothing about the person has a place to be kept
  assert.deepEqual(env.DB.raw.prepare("SELECT name FROM pragma_table_info('answers')").all().map(r => r.name), ['village', 'day', 'yes', 'no']);
  // the state total is kept for an hour, and answers drop out after 7 days
  assert.equal((await get(env)).villages, 0); const d = places[V][1];
  assert.deepEqual(await get(env, '', now + S.FRESH), { villages: 1, yes: 1, no: 9, mostlyNo: 1, districts: { [d]: { yes: 1, no: 9 } } });
  assert.deepEqual(await get(env, V, now + 6 * 864e5), { yes: 1, no: 9 }); assert.deepEqual(await get(env, V, now + 7 * 864e5), { few: true });
  assert.deepEqual(S.show(300, 200, 427), { held: true });
  // online it takes nothing without a passed robot check
  const bare = { DB: database(':memory:'), TURNSTILE_SECRET: 's', fetch: async () => Response.json({ success: true }) };
  for (const e of [bare, { ...bare, LOCAL_ONLY: 'true' }]) { assert.equal((await post(e, { ...yes, check: 'good' })).status, 503); assert.equal((await S.handle(new Request(at + '/answers'), e)).status, 503); }
  assert.equal(bare.DB.raw.prepare('SELECT COUNT(*) n FROM answers').get().n, 0); // no limit bound: nothing taken, nothing given
  const online = { DB: database(':memory:'), LIMIT: limiter() }; assert.equal((await post(online, yes)).status, 403);
  let asked; Object.assign(online, { TURNSTILE_SECRET: 's', fetch: async (u, o) => { asked = JSON.parse(o.body); return Response.json({ success: asked.response === 'good' }); } });
  assert.equal((await post(online, yes)).status, 403); assert.equal((await post(online, { ...yes, check: 'bad' })).status, 403); assert.equal((await post(online, { ...yes, check: 'good' })).status, 200);
  assert.equal(online.DB.raw.prepare('SELECT SUM(yes) n FROM answers').get().n, 1);
  // a broken database gives a plain refusal, not details
  const dead = await S.default.fetch(new Request(at + '/answers?village=' + V), { LIMIT: limiter(), DB: { prepare() { throw Error('secret path'); } } }); assert.equal(dead.status, 503); assert(!(await dead.text()).includes('secret'));

  // the local server: limit, no way out of the folder, and the switch is added to the page only as it is read
  const site = fs.mkdtempSync(path.join(os.tmpdir(), 'answers-')); fs.mkdirSync(path.join(site, 'village'));
  const page = '<script>window.__SITE__={"base":"/"};</script>'; fs.writeFileSync(path.join(site, 'village', 'index.html'), page); fs.writeFileSync(path.join(site, '404.html'), 'none');
  const { server, DB, port } = await serve({ port: 0, db: ':memory:', site, limit: limiter(40) }), u = 'http://localhost:' + port, send = () => fetch(u + '/answers', { method: 'POST', headers: { origin: u, 'content-type': 'application/json' }, body: JSON.stringify(yes) });
  assert.match(await (await fetch(u + '/village/')).text(), /"answers":"\/answers"/); assert.equal(fs.readFileSync(path.join(site, 'village', 'index.html'), 'utf8'), page);
  for (const p of ['/%2e%2e%2f%2e%2e%2fetc/passwd', '/..%2f..%2fetc%2fpasswd']) assert([403, 404].includes((await fetch(u + p)).status));
  const got = (await Promise.all(Array.from({ length: 60 }, send))).map(r => r.status); assert.equal(got.filter(x => x === 200).length, 40); assert.equal(got.filter(x => x === 429).length, 20);
  assert.equal(DB.raw.prepare('SELECT SUM(yes) n FROM answers').get().n, 40); // forty at once, none lost
  server.close(); fs.rmSync(site, { recursive: true });

  // the pages: with no address they say and show nothing about answers; with one they say what is kept
  const words = { ta: require('../data/village/ta.json') }, one = path.join(__dirname, '../dist/site/village', V, 'index.html');
  if (fs.existsSync(one)) {
    const t = fs.readFileSync(one, 'utf8'), window = {}; new Function('window', fs.readFileSync(path.join(__dirname, '../dist/site/assets/village/data.js'), 'utf8'))(window);
    const D = { ...window.__VILLAGE__, ...JSON.parse(t.match(/<script type="application\/json" id="place">(.*?)<\/script>/s)[1]) };
    const off = require('../src/village/app.js')(D, words, '/'), on = require('../src/village/app.js')({ ...D, answers: '/answers' }, words, '/');
    for (const s of ['show', 'yes', 'ask']) { assert(!off.screen({ s, v: V }, 'en').includes('heard')); assert(on.screen({ s, v: V }, 'en').includes('id="heard"')); }
    assert(!t.includes('heard') && !t.includes('"answers"')); assert.match(on.screen({ s: 'show', v: V }, 'en'), /We do not save who you are/); assert(!off.screen({ s: 'show', v: V }, 'en').includes('We do not save who you are'));
    assert(!on.screen({ s: 'ask', q: 'bus', v: V }, 'en').includes('heard')); // the count is about water only
    for (const L of ['en', 'ta']) { const h = on.heard({ yes: 1, no: 9 }, { s: 'show', v: V }, L); assert(/9/.test(h) && !/\{|undefined/.test(h)); assert(h.includes(L === 'en' ? 'not official figures' : 'அரசின் எண்கள் அல்ல'));
      const c = on.heard({ villages: 2, yes: 11, no: 29, mostlyNo: 1, districts: { ariyalur: { yes: 11, no: 29 } } }, { s: 'cm', i: 0 }, L); assert(/40/.test(c) && !/\{|undefined|karanai/i.test(c)); }
  }
  console.log('answers: ok');
})().catch(e => { console.error(e); process.exit(1); });
