/* "Did water come to your home this week?" One small service: it adds one to a count and gives counts back.
   It keeps the village, the day and Yes or No. It never writes down who answered: no address, no name, no time of day, no hamlet.
   Written for Cloudflare Workers with a D1 database (env.DB). service/local.mjs runs the same file on one computer. */
import VILLAGES from './villages.json' with { type: 'json' };

export const DAYS = 7, ENOUGH = 10, FRESH = 3600e3, MAX = 200;
export const TABLES = [
  'CREATE TABLE IF NOT EXISTS answers (village TEXT NOT NULL, day TEXT NOT NULL, yes INTEGER NOT NULL DEFAULT 0, no INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (village, day)) WITHOUT ROWID',
  'CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, at INTEGER NOT NULL, body TEXT NOT NULL)'];

const day = ms => new Date(ms + 5.5 * 3600e3).toISOString().slice(0, 10); // the date in India
const since = now => day(now - (DAYS - 1) * 864e5);
const reply = (status, body, more = {}) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...more } });
const known = v => typeof v === 'string' && Object.hasOwn(VILLAGES, v);

/* Small counts stay hidden, so a neighbour's answer cannot be guessed. More answers than homes means someone is playing with it. */
export const show = (yes, no, homes) => yes + no < ENOUGH ? { few: true } : yes + no > homes ? { held: true } : { yes, no };

async function village(env, v, now) {
  const r = await env.DB.prepare('SELECT COALESCE(SUM(yes),0) yes, COALESCE(SUM(no),0) no FROM answers WHERE village = ? AND day >= ?').bind(v, since(now)).first();
  return show(r.yes, r.no, VILLAGES[v][0]);
}

/* The whole state is added up at most once an hour and kept, so a busy day costs little. Only villages whose own count is shown are in it. */
async function state(env, now) {
  const kept = await env.DB.prepare('SELECT at, body FROM state WHERE id = 1').first();
  if (kept && now - kept.at < FRESH) return JSON.parse(kept.body);
  const { results } = await env.DB.prepare('SELECT village, SUM(yes) yes, SUM(no) no FROM answers WHERE day >= ? GROUP BY village').bind(since(now)).all();
  const sum = { villages: 0, yes: 0, no: 0, mostlyNo: 0, districts: {} };
  for (const r of results) {
    if (!known(r.village)) continue;
    const [homes, d] = VILLAGES[r.village], x = show(r.yes, r.no, homes);
    if (x.yes == null) continue;
    sum.villages++; sum.yes += x.yes; sum.no += x.no; if (x.no > x.yes) sum.mostlyNo++;
    const y = sum.districts[d] ??= { yes: 0, no: 0 };
    y.yes += x.yes; y.no += x.no;
  }
  await env.DB.prepare('INSERT INTO state (id, at, body) VALUES (1, ?, ?) ON CONFLICT (id) DO UPDATE SET at = excluded.at, body = excluded.body').bind(now, JSON.stringify(sum)).run();
  return sum;
}

/* Online, an answer needs a passed robot check. With no key set the service takes no answers at all, so it cannot be opened by mistake without one. */
async function human(env, token, ip) {
  if (env.LOCAL_ONLY === true) return true;
  if (!env.TURNSTILE_SECRET || typeof token !== 'string' || !token) return false;
  const r = await (env.fetch || fetch)('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ secret: env.TURNSTILE_SECRET, response: token, remoteip: ip || undefined }) });
  return (await r.json()).success === true;
}

/* The stated length can be false, so the body is counted as it arrives and dropped once it is over. No body gives no words. */
async function words(request, most) {
  if (!request.body) return '';
  const reader = request.body.getReader(), text = new TextDecoder(); let size = 0, out = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return out + text.decode();
    if ((size += value.length) > most) { reader.cancel().catch(() => {}); return null; }
    out += text.decode(value, { stream: true });
  }
}

export async function handle(request, env, now = Date.now()) {
  const url = new URL(request.url);
  if (url.pathname !== '/answers') return reply(404, { error: 'not found' });
  /* Online it does nothing at all, not even counts, until a limit on requests is bound. */
  if (!env.LIMIT && env.LOCAL_ONLY !== true) return reply(503, { error: 'not working now' });
  if (request.method === 'GET') {
    const v = url.searchParams.get('village');
    if (v == null) return reply(200, await state(env, now));
    return known(v) ? reply(200, await village(env, v, now)) : reply(404, { error: 'no such village' });
  }
  if (request.method !== 'POST') return reply(405, { error: 'not allowed' }, { allow: 'GET, POST' });
  if (request.headers.get('origin') !== url.origin) return reply(403, { error: 'not from this site' });
  if (!/^application\/json\b/.test(request.headers.get('content-type') || '')) return reply(415, { error: 'not json' });
  const most = env.LOCAL_ONLY === true ? MAX : MAX + 2100; // a robot-check token can be 2,048 letters long
  const size = request.headers.get('content-length');
  if (!/^\d{1,5}$/.test(size || '') || +size > most) return reply(413, { error: 'too long' });
  /* The address is used for this check only and is not kept. Many phones share one address, so the limit is loose. */
  const ip = request.headers.get('cf-connecting-ip') || '';
  if (env.LIMIT && !(await env.LIMIT.limit({ key: ip })).success) return reply(429, { error: 'too many' }, { 'retry-after': '60' });
  let b;
  try { const t = await words(request, most); if (t == null) return reply(413, { error: 'too long' }); b = JSON.parse(t); } catch { return reply(400, { error: 'not json' }); }
  if (!b || typeof b !== 'object' || Object.keys(b).some(k => !['village', 'water', 'check'].includes(k)) || !['yes', 'no'].includes(b.water)) return reply(400, { error: 'not an answer' });
  if (!known(b.village)) return reply(404, { error: 'no such village' });
  if (!await human(env, b.check, ip)) return reply(403, { error: 'robot check not passed' });
  const yes = b.water === 'yes' ? 1 : 0;
  await env.DB.prepare('INSERT INTO answers (village, day, yes, no) VALUES (?, ?, ?, ?) ON CONFLICT (village, day) DO UPDATE SET yes = yes + excluded.yes, no = no + excluded.no').bind(b.village, day(now), yes, 1 - yes).run();
  return reply(200, await village(env, b.village, now));
}

export default {
  async fetch(request, env) {
    try { return await handle(request, env); } catch { return reply(503, { error: 'not working now' }); }
  }
};
