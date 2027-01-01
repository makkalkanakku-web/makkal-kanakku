/* Question router: understands a question without a language model and answers only with stored, cited figures.
   Steps: normalise (English, Tamil script, Tanglish) -> find entities with a word list (data/assistant/aliases.json)
   -> pick an intent -> fill an answer template from the data -> or abstain. Falls back to ledgerAnswer (agent.js)
   for state accounts, schemes, sectors and cases. Never guesses a figure. */
(function (root) {
  'use strict';

  // Fold Tanglish spelling variants together: aa->a, zh->l, th->t, double letters, w->v. Tamil script is kept as is.
  function fold(s) {
    return String(s || '').normalize('NFC').toLowerCase()
      .replace(/[“”"'’‘`.,!?;:()\[\]{}|/\\+*=<>~^]/g, ' ').replace(/[-_]/g, ' ')
      .replace(/zh/g, 'l').replace(/aa/g, 'a').replace(/ee/g, 'i').replace(/oo/g, 'u').replace(/th/g, 't')
      .replace(/dh/g, 'd').replace(/w/g, 'v').replace(/([a-z])\1+/g, '$1').replace(/\s+/g, ' ').trim();
  }
  const words = s => fold(s).split(' ').filter(Boolean);
  const STOP = new Set([].concat(...['the', 'of', 'and', 'department', 'dept', 'tamil', 'nadu', 'tn', 'directorate', 'in', 'for', 'a',
    'an', 'to', 'is', 'are', 'how', 'many', 'what', 'la', 'le', 'enna', 'evlo', 'ena', 'thurai', 'turai', 'துறை',
    'welfare', 'board', 'corporation', 'limited', 'ltd', 'office', 'secretariat', 'commissionerate', 'government'].map(words)));

  function edit1(a, b) { // true when a and b differ by at most one edit
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, e = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++e > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return e + (a.length - i) + (b.length - j) <= 1;
  }

  // Does the phrase occur in the question? Multi-word phrases must appear in order; long words allow one typo.
  function hasPhrase(qw, phrase) {
    const pw = words(phrase);
    if (!pw.length) return false;
    for (let i = 0; i + pw.length <= qw.length; i++) {
      let ok = true;
      for (let k = 0; k < pw.length; k++) {
        const a = qw[i + k], b = pw[k];
        if (!(a === b || (b.length >= 7 && a.length >= 7 && edit1(a, b)))) { ok = false; break; }
      }
      if (ok) return true;
    }
    // Tamil words take suffixes (பள்ளிக் கல்வித் துறையில்): allow a Tamil-script phrase as a prefix of a question word.
    if (pw.length === 1 && /[஀-௿]/.test(pw[0])) return qw.some(w => w.startsWith(pw[0].replace(/்$/, '')));
    return false;
  }
  const anyPhrase = (qw, list) => (list || []).some(p => hasPhrase(qw, p));

  function index(db) {
    if (db.__askIndex) return db.__askIndex;
    const A = db.assistantAliases || {departments: {}, metrics: {}};
    const nodes = (db.departments && db.departments.nodes) || [];
    const byId = new Map(nodes.map(n => [n.id, n]));
    const entities = [];
    for (const n of nodes) {
      const names = [n.name, ...(n.aliases || [])];
      if (n.kind === 'department') names.push(...(A.departments[n.id] || []));
      const core = words(n.name).filter(w => !STOP.has(w));
      entities.push({node: n, names, core, isDept: n.kind === 'department'});
    }
    return (db.__askIndex = {A, byId, entities});
  }

  // Score each body against the question. A full alias phrase beats overlapping core words.
  function findBodies(db, qw) {
    const {entities} = index(db);
    const scored = [];
    for (const e of entities) {
      let s = 0;
      for (const nm of e.names) if (hasPhrase(qw, nm)) s = Math.max(s, 10 + words(nm).length * 2);
      if (!s && e.core.length) {
        const hit = e.core.filter(w => qw.includes(w) || (w.length >= 7 && qw.some(x => x.length >= 7 && edit1(x, w)))).length;
        if (hit === e.core.length && hit >= 1) s = 4 + hit * 2;
        else if (hit >= 2) s = 2 + hit;
      }
      if (s) scored.push({e, s: s + (e.isDept ? 1 : 0)});
    }
    return scored.sort((a, b) => b.s - a.s);
  }

  const fmtN = n => Number(n).toLocaleString('en-IN');
  function srcOf(db, o) {
    const s = ((db.departments || {}).sources || []).find(x => x.id === o.source) || {title: o.source, url: ''};
    return {title: s.title, url: s.url, locator: o.page ? `p. ${o.page}` : ''};
  }
  const base = (db, question, extra) => Object.assign({schemaVersion: 1, question, asOf: (db.finance || {}).asOf || null,
    scope: {}, gaps: [], nextAction: null}, extra);
  const abstain = (db, question, why, gaps) => base(db, question, {status: 'no-evidence', topic: 'posts',
    summary: why, facts: [], gaps: gaps || [], nextAction: 'Open the Departments page to browse every body, or rephrase with the department name.',
    route: 'departments'});

  function postsAnswer(db, question, node, wantChange) {
    const roll = node.postsRollup, own = node.values && node.values.posts;
    const facts = [];
    if (roll) {
      const prev = node.postsRollupPrevious;
      const ch = prev ? roll.value - prev.value : null;
      facts.push({label: `${node.name}: posts`, value: `${fmtN(roll.value)} posts across ${roll.bodiesCounted} offices and bodies` +
        (roll.psuBoard ? ` (${fmtN(roll.government)} government, ${fmtN(roll.psuBoard)} in public companies and boards)` : ''),
        period: `as on ${roll.period}`, office: node.name, method: 'computed: sum of the printed rows',
        sources: [srcOf(db, {source: roll.source})]});
      if (prev) facts.push({label: 'A year earlier', value: `${fmtN(prev.value)} posts (change ${ch > 0 ? '+' : ch < 0 ? '−' : ''}${fmtN(Math.abs(ch))})`,
        period: `as on ${prev.period}`, office: node.name, method: 'computed', sources: [srcOf(db, {source: prev.source})]});
      const summary = wantChange && prev ? `${node.name}: ${fmtN(roll.value)} posts as on ${roll.period}, ${ch > 0 ? 'up' : ch < 0 ? 'down' : 'unchanged'} ${ch ? fmtN(Math.abs(ch)) + ' ' : ''}from ${fmtN(prev.value)} a year earlier.`
        : `${node.name} has ${fmtN(roll.value)} posts as on ${roll.period}, adding up its offices, companies and boards in the Budget Memorandum` +
          (roll.psuBoard ? ` (${fmtN(roll.psuBoard)} of them are public-company and board rows printed as "total employees")` : '') +
          '. These are sanctioned posts, not a count of people in service.';
      return base(db, question, {status: 'supported', topic: 'posts', summary, facts, route: 'departments/' + node.id,
        gaps: ['Filled versus vacant posts, and posts by post name, are not published at this level.']});
    }
    if (own && own.value != null) {
      facts.push({label: `${node.name}: posts`, value: `${fmtN(own.value)} ${own.table === 'psu_board' ? 'posts or employees (the table does not say which)' : 'posts'}`,
        period: `as on ${own.period}`, office: node.name, method: own.method, sources: [srcOf(db, own)]});
      const dept = topDept(db, node);
      return base(db, question, {status: 'supported', topic: 'posts', facts, route: dept ? 'departments/' + dept.id : 'departments',
        summary: `${node.name}: ${fmtN(own.value)} as on ${own.period} (Budget Memorandum, Appendix XV, p. ${own.page}).`,
        gaps: ['Filled versus vacant posts are not published at this level.']});
    }
    return abstain(db, question, `No post count is published for ${node.name} in this release.`,
      [`${node.name} has no row in the posts table (Budget Memorandum, Appendix XV).`]);
  }
  function topDept(db, node) {
    const {byId} = index(db);
    let n = node;
    while (n && n.parent) n = byId.get(n.parent);
    return n && n.kind === 'department' ? n : null;
  }

  function rankAnswer(db, question) {
    const roots = ((db.departments || {}).nodes || []).filter(n => n.kind === 'department' && n.postsRollup)
      .sort((a, b) => b.postsRollup.value - a.postsRollup.value).slice(0, 5);
    if (!roots.length) return null;
    const p = roots[0].postsRollup;
    return base(db, question, {status: 'supported', topic: 'posts', route: 'departments',
      summary: `Departments with the most posts, as on ${p.period}: ` + roots.map((r, i) => `${i + 1}. ${r.name} (${fmtN(r.postsRollup.value)})`).join('; ') +
        '. Counts are sanctioned posts, plus public-company and board rows printed as "total employees"; not people in service.',
      facts: roots.map(r => ({label: r.name, value: `${fmtN(r.postsRollup.value)} posts`, period: `as on ${r.postsRollup.period}`,
        office: r.name, method: 'computed: sum of the printed rows', sources: [srcOf(db, {source: r.postsRollup.source})]})),
      gaps: ['Some bodies are placed in a department with low confidence; the Departments page marks them.']});
  }

  function totalAnswer(db, question) {
    const roots = ((db.departments || {}).nodes || []).filter(n => n.kind === 'department' && n.postsRollup);
    if (!roots.length) return null;
    const g = roots.reduce((a, r) => a + r.postsRollup.government, 0), pb = roots.reduce((a, r) => a + r.postsRollup.psuBoard, 0);
    const p = roots[0].postsRollup, src = srcOf(db, {source: p.source});
    return base(db, question, {status: 'supported', topic: 'posts', route: 'departments',
      summary: `${fmtN(g)} posts in government departments and ${fmtN(pb)} in public companies and statutory boards, as on ${p.period}.`,
      facts: [{label: 'Government departments', value: `${fmtN(g)} posts (printed grand total)`, period: `as on ${p.period}`, office: 'Finance Department', method: 'reported', sources: [src]},
        {label: 'Public companies and statutory boards', value: `${fmtN(pb)} (printed as "total employees"; posts or people not stated)`, period: `as on ${p.period}`, office: 'Finance Department', method: 'reported', sources: [src]}],
      gaps: ['These are sanctioned posts for government departments, not a count of people in service.']});
  }

  function whoAnswer(db, question, qw) {
    const officers = db.officers || [];
    const skip = new Set(words('who is the of yaar yaaru heads holds name current present now tamil nadu tn'));
    const want = qw.filter(w => !skip.has(w) && w.length > 1);
    if (!want.length) return null;
    const scored = officers.map(o => {
      const ow = words(o.office || '');
      const hit = want.filter(w => ow.includes(w) || (w.length >= 6 && ow.some(x => x.length >= 6 && edit1(x, w)))).length;
      return {o, hit};
    }).filter(x => x.hit >= Math.max(2, Math.ceil(want.length * 0.7))).sort((a, b) => b.hit - a.hit).slice(0, 5);
    if (!scored.length) return null; // not a civil-list post: let the general assistant try (collectors, schemes...)
    return base(db, question, {status: 'limited', topic: 'officers', route: 'officers',
      summary: `Civil-list entries matching that post: ` + scored.map(x => `${x.o.office} — ${x.o.name} (as of ${x.o.asOf})`).join('; ') + '. Postings change; check the latest order.',
      facts: scored.map(x => ({label: x.o.office, value: x.o.name, period: `as of ${x.o.asOf}`, office: x.o.service, sources: x.o.sources || []})),
      gaps: ['A civil list is a dated snapshot, not live posting data.']});
  }


  // ---- Guards: decline instead of substituting a different year, measure or person. ----
  const MONTHS = {jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12,
    'ஜன': 1, 'பிப்': 2, 'மார்ச்': 3, 'ஏப்': 4, 'மே': 5, 'ஜூன்': 6, 'ஜூலை': 7, 'ஆக': 8, 'செப்': 9, 'அக்': 10, 'நவ': 11, 'டிச': 12};
  // Financial years asked for, as start years (2025-26 -> 2025); a plain date counts for the FY it falls in.
  function askedYears(q) {
    const out = new Set(), t = String(q);
    for (const m of t.matchAll(/(20\d\d)\s*[-–\/]\s*(20)?(\d\d)(?!\d)/g)) out.add(+m[1]);
    for (const m of t.matchAll(/(\d{1,2})[-\/.](\d{1,2})[-\/.](20\d\d)/g)) out.add(+m[2] >= 4 ? +m[3] : +m[3] - 1);
    for (const m of t.matchAll(/(\d{1,2})\s*([A-Za-z஀-௿]+)\s*(20\d\d)/g)) {
      const k = Object.keys(MONTHS).find(x => m[2].toLowerCase().startsWith(x));
      if (k) out.add(MONTHS[k] >= 4 ? +m[3] : +m[3] - 1);
    }
    if (!out.size) for (const m of t.matchAll(/\b(20\d\d)\b/g)) out.add(+m[1]);
    return out;
  }
  // Financial years an answer covers, read from its facts' periods.
  function answerYears(out) {
    const ys = new Set();
    for (const f of out.facts || []) {
      const t = String(f.period || '');
      for (const m of t.matchAll(/(20\d\d)-(\d\d)-(\d\d)/g)) ys.add(+m[2] >= 4 ? +m[1] : +m[1] - 1);
      for (const m of t.matchAll(/(20\d\d)\s*[-–]\s*(20)?(\d\d)(?!\d)/g)) ys.add(+m[1]);
      const mm = t.match(/(January|February|March|April|May|June|July|August|September|October|November|December)[^0-9]*(20\d\d)/);
      if (mm && !/(20\d\d)\s*[-–]/.test(t)) { const mo = MONTHS[mm[1].slice(0, 3).toLowerCase()]; ys.add(mo >= 4 ? +mm[2] : +mm[2] - 1); }
      if (/April.{0,12}(September|March)\s*(20\d\d)/.test(t)) ys.add(+t.match(/(20\d\d)/)[1]);
    }
    return ys;
  }
  function askedDate(q) {
    const t = String(q);
    let m = t.match(/(\d{1,2})[-\/.](\d{1,2})[-\/.](20\d\d)/);
    if (m) return `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`;
    m = t.match(/(\d{1,2})\s*([A-Za-z\u0B80-\u0BFF]+)\s*(20\d\d)/);
    if (m) { const k = Object.keys(MONTHS).find(x => m[2].toLowerCase().startsWith(x)); if (k) return `${m[3]}-${String(MONTHS[k]).padStart(2, '0')}-${m[1].padStart(2, '0')}`; }
    return null;
  }
  const fy = y => `${y}-${String((y + 1) % 100).padStart(2, '0')}`;
  const UNPUBLISHED_MEASURE = ['filled', 'vacant', 'vacancy', 'vacancies', 'working', 'in position', 'nirappa', 'kali', 'kaali',
    'velai senj', 'நிரப்பப்பட்ட', 'காலி', 'பணிபுரி', 'பணிபுரிந்த'];
  // Tanglish stems (word starts) for the same measures: nirappappatta, kaali, velai senjukittirundha, panipurinda.
  const UNPUBLISHED_STEM = / (nirap|kali |kali$|velai senj|velai seiy|panipuri|filled|vacan|working)/;
  const PERSONAL = /\b(my|mine|en|enaku|ennoda)\b[^?]*\b(payment|account|bank|credited|credit|kaasu|amount|application|status)\b|எனது|என்\s.*(வங்கி|கணக்கு)/i;

  // Main entry point. Returns the same answer shape as ledgerAnswer, plus `route` and `understood` (for the eval loop).
  function askLedger(db, question, scope) {
    const q = String(question || '').slice(0, 300);
    const qw = words(q);
    if (PERSONAL.test(q)) return Object.assign(base(db, q, {status: 'no-evidence', topic: 'personal', facts: [],
      summary: 'This ledger holds public records only. It cannot see any individual payment, account or application.',
      nextAction: 'Ask the scheme office or check the official portal with your own login.', route: null}),
      {understood: {intent: 'personal', entity: null, entityScore: 0}});
    const {A} = index(db);
    // 'staff hours' is about effort (handled by the general assistant), not about posts.
    const isPosts = anyPhrase(qw, (A.metrics || {}).posts) && !anyPhrase(qw, ['hours', 'hour', 'person hours', 'time taken']);
    const isRank = anyPhrase(qw, A.rank), isTotal = anyPhrase(qw, A.total), isChange = anyPhrase(qw, A.change);
    const isWho = anyPhrase(qw, A.who);
    const bodies = findBodies(db, qw);
    const namesBody = anyPhrase(qw, ['department', 'dept', 'துறை', 'thurai', 'turai', 'board', 'corporation', 'directorate', 'office']);
    const top = bodies[0];
    let out = null, intent = 'fallback';
    if (isWho && !isPosts) { out = whoAnswer(db, q, qw); intent = out ? 'who' : 'fallback'; }
    else if (isPosts && isRank && !(top && top.s >= 10)) { intent = 'posts_rank'; out = rankAnswer(db, q); }
    else if (isPosts && top) { intent = isChange ? 'posts_change' : 'posts_lookup'; out = postsAnswer(db, q, top.e.node, isChange); }
    else if (isPosts && !namesBody && (isTotal || qw.length <= 4)) { intent = 'posts_total'; out = totalAnswer(db, q); }
    else if (isPosts) { intent = 'posts_unresolved'; out = abstain(db, q, 'I could not tell which department or office you mean.'); }
    if (!out && typeof root.ledgerAnswer === 'function') out = Object.assign({route: null}, root.ledgerAnswer(db, q, scope || {}));
    if (!out) out = base(db, q, {status: 'no-evidence', summary: 'This release does not contain a matching source for that question.', facts: []});
    // A different measure than the one published (filled, working, vacant posts): decline.
    if (out.topic === 'posts' && (anyPhrase(qw, UNPUBLISHED_MEASURE) || UNPUBLISHED_STEM.test(' ' + fold(q)))) {
      out = abstain(db, q, 'Filled, working and vacant posts are not published in this release; only sanctioned posts (Budget Memorandum, Appendix XV).',
        ['Filled versus vacant posts need the department\'s establishment register or an RTI reply.']);
      intent = 'posts_unpublished_measure';
    }
    // A year the answer does not cover: decline rather than show another year's figure.
    const asked = askedYears(q);
    if (asked.size && out.status !== 'no-evidence' && (out.facts || []).length) {
      const has = answerYears(out);
      if (has.size && ![...asked].every(y => has.has(y))) {
        const nearest = [...has].sort((a, b) => b - a).map(fy).join(', ');
        out = Object.assign(base(db, q, {status: 'no-evidence', topic: out.topic, facts: [], route: out.route,
          summary: `No figure for ${[...asked].map(fy).join(', ')} is in this release.`,
          gaps: [`This release covers ${nearest} for this question. It does not substitute one year for another.`]}));
        intent += '+period_mismatch';
      }
    }
    // Same financial year but a different date (posts are counted on a date): answer, but say so plainly.
    const day = askedDate(q), on = ((out.facts || [])[0] || {}).period || '';
    const pub = (on.match(/(20\d\d-\d\d-\d\d)/) || [])[1];
    if (day && pub && day !== pub && out.status === 'supported') {
      out.status = 'limited';
      out.summary = `No count is published for ${day}. The nearest published count is as on ${pub}: ` + out.summary;
      intent += '+date_mismatch';
    }
    out.understood = {intent, entity: top ? top.e.node.id : null, entityScore: top ? top.s : 0};
    return out;
  }

  const api = {askLedger, fold, words};
  if (typeof module === 'object' && module.exports) module.exports = api;
  Object.assign(root, api);
})(globalThis);
