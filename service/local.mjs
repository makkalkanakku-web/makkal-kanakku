/* The site with the answers switched on, for this computer only.
   node service/local.mjs [--port 8794] [--db file] [--site dist/site]
   The pages on disk are not changed: the switch is added to each page as it is read. */
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';
import service, { TABLES } from './answers.mjs';

const TYPES = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2', txt: 'text/plain; charset=utf-8', csv: 'text/csv; charset=utf-8', xml: 'application/xml' };

/* The few D1 calls the service uses, on the database built into Node. */
export function database(file) {
  const db = new DatabaseSync(file);
  TABLES.forEach(t => db.exec(t));
  const bound = (q, v) => ({ bind: (...w) => bound(q, w), first: async () => q.get(...v) ?? null, all: async () => ({ results: q.all(...v) }), run: async () => q.run(...v) });
  return { prepare: s => bound(db.prepare(s), []), raw: db };
}

export function limiter(most = 30, span = 60e3) {
  let from = 0, seen = new Map();
  return { async limit({ key }) { const t = Date.now(); if (t - from > span) { from = t; seen = new Map(); } const n = (seen.get(key) || 0) + 1; seen.set(key, n); return { success: n <= most }; } };
}

export function serve({ port = 8794, db, site, limit = limiter() }) {
  const DB = database(db), env = { DB, LOCAL_ONLY: true, LIMIT: limit }, root = path.resolve(site);
  const server = createServer(async (q, s) => {
    try {
      const host = q.headers.host || '';
      if (!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host)) { s.writeHead(403); return s.end(); }
      const url = new URL(q.url, 'http://' + host);
      if (url.pathname === '/answers') {
        const parts = []; let size = 0;
        for await (const c of q) { size += c.length; if (size < 5000) parts.push(c); }
        const h = new Headers(); for (const [k, v] of Object.entries(q.headers)) if (typeof v === 'string') h.set(k, v);
        h.set('cf-connecting-ip', q.socket.remoteAddress);
        const r = await service.fetch(new Request(url, { method: q.method, headers: h, body: ['GET', 'HEAD'].includes(q.method) ? undefined : Buffer.concat(parts) }), env);
        s.writeHead(r.status, Object.fromEntries(r.headers)); return s.end(await r.text());
      }
      let f = path.join(root, decodeURIComponent(url.pathname));
      if (f !== root && !f.startsWith(root + path.sep)) { s.writeHead(403); return s.end(); }
      if (!path.extname(f)) { if (!url.pathname.endsWith('/')) { s.writeHead(301, { location: url.pathname + '/' + url.search }); return s.end(); } f = path.join(f, 'index.html'); }
      let status = 200, body = await readFile(f).catch(() => null);
      if (!body) { status = 404; f = path.join(root, '404.html'); body = await readFile(f); }
      if (f.endsWith('.html')) body = body.toString().replace('window.__SITE__={', 'window.__SITE__={"answers":"/answers",');
      s.writeHead(status, { 'content-type': TYPES[path.extname(f).slice(1)] || 'application/octet-stream', 'cache-control': 'no-store' }); s.end(body);
    } catch { if (!s.headersSent) s.writeHead(500); s.end(); }
  });
  return new Promise(ok => server.listen(port, '127.0.0.1', () => ok({ server, DB, port: server.address().port })));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; }, here = path.dirname(fileURLToPath(import.meta.url));
  const db = arg('db', path.join(here, '..', '..', 'answers-local', 'local.db'));
  mkdirSync(path.dirname(db), { recursive: true });
  const { port } = await serve({ port: +arg('port', 8794), db, site: arg('site', path.join(here, '..', 'dist', 'site')) });
  console.log(`http://localhost:${port}/village/  answers kept in ${db}`);
}
