#!/usr/bin/env node
/* Score the question assistant against data/assistant/eval.jsonl and block regressions.
   node scripts/assistant_eval.cjs            report by language; exit 1 if a case in baseline.json now fails
   node scripts/assistant_eval.cjs --update   record the cases that pass today as the new baseline
   node scripts/assistant_eval.cjs --show     also print every failing case
   --base-root DIR   also hold the baseline from another checkout (CI passes the pull request's base)
   --update never drops a baseline id unless --allow-drop is given too (say why in the pull request). */
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..');
const {ledgerAnswer} = require('../src/agent.js');
globalThis.ledgerAnswer = ledgerAnswer;
const {askLedger} = require('../src/ask.js');
const db = JSON.parse(fs.readFileSync(path.join(ROOT, 'dist/data/release.json'), 'utf8'));
db.assistantAliases = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/assistant/aliases.json'), 'utf8'));
const cases = fs.readFileSync(path.join(ROOT, 'data/assistant/eval.jsonl'), 'utf8').split('\n').filter(Boolean).map(JSON.parse);
const baseFile = path.join(ROOT, 'data/assistant/baseline.json');

function check(c, out) {
  const e = c.expect, why = [], u = out.understood || {};
  if (e.intent_has && !String(u.intent || '').startsWith(e.intent_has)) why.push(`intent ${u.intent} !~ ${e.intent_has}`);
  if (e.intent && u.intent !== e.intent) why.push(`intent ${u.intent} != ${e.intent}`);
  if (e.entity && u.entity !== e.entity) why.push(`entity ${u.entity} != ${e.entity}`);
  if (e.status && out.status !== e.status) why.push(`status ${out.status} != ${e.status}`);
  if (e.status_not && out.status === e.status_not) why.push(`status must not be ${e.status_not}`);
  if (e.status_any && !e.status_any.includes(out.status)) why.push(`status ${out.status} not in ${e.status_any}`);
  if (e.same_as_old) { // questions the general assistant already handled must get the same answer
    const old = ledgerAnswer(db, c.q, {});
    if (old.status !== out.status || old.summary !== out.summary) why.push(`differs from the general assistant (${old.status}: ${old.summary.slice(0, 60)})`);
  }
  if (e.summary_has && !String(out.summary).toLowerCase().includes(e.summary_has.toLowerCase())) why.push(`summary lacks "${e.summary_has}"`);
  // Every supported answer must carry a source for every fact: an answer without a citation is a failure.
  if (out.status === 'supported' && (out.facts || []).some(f => !(f.sources || []).length)) why.push('fact without a source');
  return why;
}

const results = cases.map(c => { const out = askLedger(db, c.q); return {c, out, why: check(c, out)}; });
const byLang = {};
for (const r of results) {
  const s = byLang[r.c.lang] = byLang[r.c.lang] || {n: 0, pass: 0, draft: 0};
  s.n++; if (!r.why.length) s.pass++; if (r.c.review === 'draft') s.draft++;
}
const all = results.length, pass = results.filter(r => !r.why.length).length;
console.log(`assistant eval: ${pass}/${all} pass (${(pass / all * 100).toFixed(1)}%)`);
for (const [lang, s] of Object.entries(byLang))
  console.log(`  ${lang.padEnd(9)} ${s.pass}/${s.n} pass${s.draft ? `  (${s.draft} cases are drafts awaiting native review)` : ''}`);
const abst = results.filter(r => r.c.expect.status === 'no-evidence');
console.log(`  must-abstain: ${abst.filter(r => !r.why.length).length}/${abst.length} correctly abstained`);
const blind = results.filter(r => r.out.status === 'no-evidence' && r.out.understood && r.out.understood.intent === 'fallback' && /does not contain a matching source/.test(r.out.summary));
console.log(`  declined without understanding the question: ${blind.length} (${Object.entries(blind.reduce((a, r) => (a[r.c.lang] = (a[r.c.lang] || 0) + 1, a), {})).map(([k, v]) => k + ' ' + v).join(', ')})`);

const readBase = f => fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')).passing : [];
let baseline = readBase(baseFile);
const bi = process.argv.indexOf('--base-root');
if (bi > 0) baseline = [...new Set([...baseline, ...readBase(path.join(process.argv[bi + 1], 'data/assistant/baseline.json'))])];
const regressions = results.filter(r => r.why.length && baseline.includes(r.c.id));
if (process.argv.includes('--show') || regressions.length)
  for (const r of results.filter(x => x.why.length))
    console.log(`  ${baseline.includes(r.c.id) ? 'REGRESSION' : 'fail'} ${r.c.id}: ${r.c.q} -> ${r.why.join('; ')}`);
if (process.argv.includes('--update')) {
  if (regressions.length && !process.argv.includes('--allow-drop')) {
    console.error(`refusing to update: ${regressions.length} baseline case(s) now fail. Fix them, or rerun with --allow-drop and explain why.`);
    process.exit(1);
  }
  fs.writeFileSync(baseFile, JSON.stringify({note: 'Case ids that passed when this file was last updated. CI fails if any of them stops passing.',
    passing: results.filter(r => !r.why.length).map(r => r.c.id).sort()}, null, 1) + '\n');
  console.log('baseline updated');
} else if (regressions.length) {
  console.error(`${regressions.length} regression(s): cases that used to pass now fail`);
  process.exitCode = 1;
}
