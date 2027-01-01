#!/usr/bin/env python3
"""Department registry: validate, compile, reconcile, coverage, diff, watch.

Source of truth lives in data/registry/ (see docs/ARCHITECTURE.md):
  sources.json, paylevels.json, departments/<id>.json, observations/<id>.jsonl
Observations are append-only; the newest one per (node, metric, period, source) wins.
Standard library only.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / 'data' / 'registry'
OUT = ROOT / 'dist' / 'data' / 'departments.json'

ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
KINDS = {'department', 'hod', 'field_level', 'office', 'psu', 'board', 'university',
         'temple_group', 'local_body_group', 'central_pointer', 'scheme_body'}
STATUS = {'verified', 'needs_review', 'unverified'}
METHODS = {'reported', 'computed', 'estimated'}
METRICS = {'posts', 'cost_per_post', 'sanctioned_posts', 'working_posts', 'vacant_posts', 'pay_level', 'salary_spend',
           'employee_cost', 'headcount', 'units', 'budget_estimate', 'actual_spend'}
OBJECT_HEAD = re.compile(r'object_head:[a-z0-9_]+')
# Small-cell floor: money per post on a body with very few posts is close to one person's salary.
# Below this many posts or working staff, per-post and salary figures are withheld. OWNER / legal decision: the value 10
# is a placeholder until legal review sets it.
SMALL_CELL_MIN = 10
SALARY_METRICS = {'salary_spend', 'employee_cost', 'cost_per_post'}
# Object heads that are pay: TN budget 301 salaries, 302 wages, 303 dearness allowance, and their sub-heads (301_01 ...).
SALARY_HEADS = ('301', '302', '303', 'salar', 'wage', 'dearness', 'allowance', 'pay', 'pension', 'gratuity')
# Bodies big by nature: a salary total with no stated staff count is still shown for these kinds. Any other kind with
# no stated count is withheld (fail closed).
LARGE_KINDS = {'department', 'psu', 'board', 'university', 'local_body_group', 'temple_group', 'central_pointer'}
PERIOD = re.compile(r'\d{4}-\d{2}(?:-(?:BE|RE|AC|\d{2}))?|\d{4}-\d{2}-\d{2}')

OBS_FIELDS = {'node', 'metric', 'value', 'unit', 'period', 'source', 'page', 'table', 'method', 'low', 'high', 'by', 'at', 'status', 'note', '_file', '_line'}
NODE_FIELDS = {'id', 'name', 'kind', 'parent', 'status', 'sources', 'demand', 'hodCode', 'note', 'aliases'}
SOURCE_FIELDS = {'id', 'title', 'publisher', 'url', 'period', 'confidence', 'note', 'sha256', 'watch', 'watchSha256', 'snapshot', 'official'}
MACHINE = re.compile(r'\s*(?:agent|claude|ai|bot)\s*:', re.I)
PAGE = re.compile(r'[1-9]\d{0,3}(?:-[1-9]\d{0,3})?')
# 26 printed figures from 24 Nov 2026 came in without a page. They are known by content, so nothing new can join them.
NO_PAGE = set('''
5f624e3e2497 ccbf7b27b82c bb846f7d819c 1045e671c50d 3abb4b3607e2 06e0be811477 fb14ab1de8d2 5dd626e2388c 16dd9126810a c8c92fe16a68
86e1dc32ef2b f3d3c0c39fe6 39a93a82b765 381dfe409f72 bea86457db62 952a7a246a55 20b27020e60e 4756a3c4f1db 003c75034817 9b93d44daa6b
fea3a3c220b4 74a400babe44 e5a4e0bec9bc b4a6d14ada0a 7d2737ac743e beeed4e99421'''.split())


class RegistryError(ValueError):
    pass


def need(cond, msg, errors):
    if not cond:
        errors.append(msg)


def real_day(text):
    try:
        return date.fromisoformat(text) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text) else None
    except (ValueError, TypeError):
        return None


def real_period(text):
    """A real day, a real month, or two years in a row (2025-26, with BE, RE or AC after it if needed)."""
    if not PERIOD.fullmatch(text) or not 1900 <= int(text[:4]) <= 2100:
        return False
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        return real_day(text) is not None
    years = int(text[5:7]) == (int(text[:4]) + 1) % 100
    return years or (len(text) == 7 and 1 <= int(text[5:7]) <= 12)


def plain(text, most):
    """One short line that is safe in a page and in a spreadsheet."""
    return isinstance(text, str) and 0 < len(text.strip()) <= most and text.isprintable() and not re.search(r'^\s*[=+@-]|[<>]', text)


def known(row, allowed, at, errors):
    extra = sorted(set(row) - allowed)
    need(not extra, f'{at}: unknown field {", ".join(map(repr, extra))}', errors)


def load_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise RegistryError(f'{path.relative_to(ROOT)}: invalid JSON ({e})')


def load(reg=REG):
    sources = load_json(reg / 'sources.json') if (reg / 'sources.json').is_file() else {'sources': []}
    pay = load_json(reg / 'paylevels.json') if (reg / 'paylevels.json').is_file() else {'levels': []}
    depts = {}
    for p in sorted((reg / 'departments').glob('*.json')):
        depts[p.stem] = load_json(p)
    obs = []
    for p in sorted((reg / 'observations').glob('*.jsonl')):
        for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            if line.strip():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as e:
                    raise RegistryError(f'{p.name}:{n}: invalid JSON line ({e})')
                row['_file'], row['_line'] = p.stem, n
                obs.append(row)
    return sources, pay, depts, obs


def validate(sources, pay, depts, obs):
    errors = []
    src_ids = set()
    for s in sources.get('sources', []):
        sid = s.get('id', '')
        need(ID.fullmatch(sid or ''), f'source id invalid: {sid!r}', errors)
        need(sid not in src_ids, f'duplicate source id {sid}', errors)
        src_ids.add(sid)
        known(s, SOURCE_FIELDS, f'source {sid}', errors)
        url = s.get('url', '')
        need(urlsplit(url).scheme == 'https', f'source {sid}: url must be https', errors)
        need(s.get('confidence') in {'OPENED', 'SEEN-IN-SEARCH', 'UNKNOWN'},
             f'source {sid}: confidence must be OPENED, SEEN-IN-SEARCH or UNKNOWN', errors)
    levels = {}
    for lv in pay.get('levels', []):
        levels[str(lv.get('level'))] = lv
        need(lv.get('source') in src_ids, f'pay level {lv.get("level")}: unknown source', errors)
        need(isinstance(lv.get('min'), (int, float)) and isinstance(lv.get('max'), (int, float))
             and 0 < lv['min'] <= lv['max'], f'pay level {lv.get("level")}: min/max invalid', errors)
    nodes = {}
    for did, d in depts.items():
        need(d.get('id') == did, f'departments/{did}.json: id must equal file name', errors)
        for n in d.get('nodes', []):
            nid = n.get('id', '')
            need(ID.fullmatch(nid or ''), f'{did}: node id invalid {nid!r}', errors)
            need(nid not in nodes, f'duplicate node id {nid}', errors)
            need(n.get('kind') in KINDS, f'{nid}: kind {n.get("kind")!r} not allowed', errors)
            need(n.get('status') in STATUS, f'{nid}: status {n.get("status")!r} not allowed', errors)
            known(n, NODE_FIELDS, nid, errors)
            need(plain(n.get('name'), 200), f'{nid}: name missing, too long, or it has < > or starts with = + - @', errors)
            for s in n.get('sources', []):
                need(s in src_ids, f'{nid}: unknown source {s}', errors)
            need(n.get('status') == 'unverified' or n.get('sources'),
                 f'{nid}: a node marked {n.get("status")} needs at least one source', errors)
            nodes[nid] = {**n, '_dept': did}
        need(any(n.get('id') == did for n in d.get('nodes', [])),
             f'departments/{did}.json: must contain a root node with id {did}', errors)
    for nid, n in nodes.items():
        parent = n.get('parent')
        if n['kind'] == 'department':
            need(parent in (None, 'tn'), f'{nid}: department parent must be null', errors)
            continue
        need(parent in nodes, f'{nid}: parent {parent!r} does not exist', errors)
        seen, cur = set(), nid
        while cur in nodes and nodes[cur].get('parent') in nodes:
            if cur in seen:
                errors.append(f'{nid}: cycle in parents')
                break
            seen.add(cur)
            cur = nodes[cur]['parent']
    keys = set()
    for o in obs:
        at = f'observations/{o["_file"]}.jsonl:{o["_line"]}'
        known(o, OBS_FIELDS, at, errors)
        need(o.get('node') in nodes, f'{at}: unknown node {o.get("node")!r}', errors)
        if o.get('node') in nodes:
            need(nodes[o['node']]['_dept'] == o['_file'], f'{at}: node belongs to {nodes[o["node"]]["_dept"]}', errors)
        m = o.get('metric', '')
        need(m in METRICS or OBJECT_HEAD.fullmatch(m), f'{at}: metric {m!r} not allowed', errors)
        need(o.get('source') in src_ids, f'{at}: unknown source {o.get("source")!r}', errors)
        need(o.get('method') in METHODS, f'{at}: method must be reported, computed or estimated', errors)
        need(real_period(str(o.get('period', ''))), f'{at}: period {o.get("period")!r} invalid', errors)
        need(o.get('status') in STATUS, f'{at}: status must be needs_review, unverified or verified', errors)
        need(not (o.get('status') == 'verified' and MACHINE.match(str(o.get('by')))), f'{at}: only a person may mark a figure verified', errors)
        page = o.get('page')
        need(page is None or (type(page) in (int, str) and PAGE.fullmatch(str(page))), f'{at}: page must be a number or a range such as 12-14', errors)
        need(o.get('method') != 'reported' or page is not None or content_key(o)[:12] in NO_PAGE, f'{at}: a printed figure needs a page', errors)
        need(o.get('table') in (None, 'government', 'psu_board'), f'{at}: table must be government or psu_board', errors)
        v = o.get('value')
        if m == 'pay_level':
            need(str(v) in levels, f'{at}: pay level {v!r} not in paylevels.json', errors)
        else:
            need(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < math.inf, f'{at}: value must be a number >= 0', errors)
            need(plain(o.get('unit'), 40), f'{at}: unit missing or not plain text', errors)
        if o.get('method') == 'estimated':
            lo, hi = o.get('low'), o.get('high')
            need(isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and lo <= (v or 0) <= hi,
                 f'{at}: an estimate needs low <= value <= high', errors)
        need(isinstance(o.get('by'), str) and o['by'], f'{at}: by (who added it) missing', errors)
        day = real_day(o.get('at'))
        need(day and day <= date.today() + timedelta(days=1), f'{at}: at (date added) must be a real date, not in the future', errors)
        k = content_key(o)
        need(k not in keys, f'{at}: exact duplicate observation', errors)
        keys.add(k)
    return errors, nodes, levels


def content_key(o):
    core = {k: o.get(k) for k in ('node', 'metric', 'value', 'unit', 'period', 'source', 'page', 'method', 'low', 'high')}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()


def newer(o):
    """Which of two lines for the same thing wins: one a person verified, then the later one."""
    return o.get('status') == 'verified', o.get('at', ''), o['_line']


def latest(obs):
    """Newest observation per (node, metric, period, source); then pick one per (node, metric).
    A figure that a person verified stays until a person verifies the next one, even if a newer unchecked line exists."""
    best = {}
    for o in obs:
        k = (o['node'], o['metric'], str(o['period']), o['source'])
        if k not in best or newer(o) >= newer(best[k]):
            best[k] = o
    per = {}
    rank = {'verified': 2, 'needs_review': 1, 'unverified': 0}
    meth = {'reported': 2, 'computed': 1, 'estimated': 0}
    for o in best.values():
        k = (o['node'], o['metric'])
        # A printed or computed figure always beats an estimate, whatever the periods: an estimate fills a gap,
        # it never replaces a sourced number on the page.
        score = (o['method'] != 'estimated', o.get('status') == 'verified', str(o['period']), rank.get(o.get('status', 'needs_review'), 0),
                 meth[o['method']])
        if k not in per or score > per[k][0]:
            per[k] = (score, o)
    return {k: v[1] for k, v in per.items()}


def cite(o):
    return o['source'] + (f', p.{o["page"]}' if o.get('page') else '')


def inr(o):
    if not o:
        return None
    return {'INR': 1, 'INR lakh': 1e5, 'INR crore': 1e7}.get(o.get('unit'), 0) * o['value'] or None


def clean(o):
    return {k: v for k, v in o.items() if not k.startswith('_')}


def headcount(node_id, vals):
    """Smallest stated staff count for a node (working, sanctioned or posts), or None if none is stated."""
    counts = [vals[(node_id, m)]['value'] for m in ('working_posts', 'headcount', 'sanctioned_posts', 'posts')
              if (node_id, m) in vals and isinstance(vals[(node_id, m)]['value'], (int, float))]
    return min(counts) if counts else None


def is_salary_metric(metric):
    if metric in SALARY_METRICS:
        return True
    return metric.startswith('object_head:') and metric.split(':', 1)[1].startswith(SALARY_HEADS)


def small_cell(node_id, vals, kind=None):
    """True when a pay figure for this node could reveal one person's pay."""
    n = headcount(node_id, vals)
    if n is None:
        return kind not in LARGE_KINDS
    return n < SMALL_CELL_MIN


def withheld(o):
    return {k: v for k, v in clean(o).items() if k not in ('value', 'low', 'high', 'note')} | {
        'suppressed': f'Withheld: fewer than {SMALL_CELL_MIN} posts, so a per-post or salary figure could reveal '
                      'one person\'s pay.'}


def reconcile(node_id, vals, levels, factor, alts=None, kind='department'):
    """posts x pay vs salary spend; filled-post estimate with a low-high range."""
    posts = vals.get((node_id, 'sanctioned_posts')) or vals.get((node_id, 'posts'))
    working = vals.get((node_id, 'working_posts'))
    lvl = vals.get((node_id, 'pay_level'))
    spend = vals.get((node_id, 'salary_spend')) or vals.get((node_id, 'employee_cost'))
    spend_inr = inr(spend)
    if spend_inr and small_cell(node_id, vals, kind):  # every branch below uses spend; on a tiny body it is one person's pay
        return {'suppressed': f'Pay comparison withheld: fewer than {SMALL_CELL_MIN} stated posts.'}
    if not (lvl and str(lvl['value']) in levels and factor):
        if (node_id, 'cost_per_post') in vals:
            return None
        same = [o for o in (alts or {}).get((node_id, 'working_posts'), [])
                if spend and o['source'] == spend['source'] and o['method'] != 'estimated']
        if same:  # pair cost and headcount from the same document, so periods match
            working = max(same, key=lambda o: (o.get('status') == 'verified', str(o['period']), o.get('at', '')))
        if spend_inr and working and 0 < working['value'] < SMALL_CELL_MIN:  # same-source headcount may differ
            return {'suppressed': f'Cost per working post withheld: fewer than {SMALL_CELL_MIN} working posts.'}
        if spend_inr and working and working['value'] > 0:
            return {'costPerWorkingPost': round(spend_inr / working['value']), 'unit': 'INR per year', 'method': 'computed',
                    'basis': f'{spend["metric"].replace("_", " ")} ({spend["period"]}, {cite(spend)}) / '
                             f'working posts ({working["period"]}, {cite(working)}). '
                             'Includes allowances, pensions and terminal benefits if the source does.'}
        return None
    L = levels[str(lvl['value'])]
    lo_cost, hi_cost = L['min'] * 12 * factor['value'], L['max'] * 12 * factor['value']
    out = {'payLevel': str(lvl['value']), 'annualCostPerPost': {'low': round(lo_cost), 'high': round(hi_cost)},
           'method': 'computed', 'basis': f'basic pay min/max x 12 x allowance factor {factor["value"]} ({factor["source"]})'}
    if posts:
        out['expectedSalary'] = {'low': round(posts['value'] * lo_cost), 'high': round(posts['value'] * hi_cost), 'unit': 'INR'}
    if spend_inr:
        out['filledPostsEstimate'] = {'low': int(spend_inr // hi_cost), 'high': int(spend_inr // lo_cost)}
        if posts:
            exp = out['expectedSalary']
            out['salaryCheck'] = ('within range' if exp['low'] <= spend_inr <= exp['high'] else
                                  'below range (vacancies or lower levels?)' if spend_inr < exp['low'] else
                                  'above range (extra allowances or posts not listed?)')
    return out


def compile_registry(sources, pay, depts, obs, nodes, levels):
    vals = latest(obs)
    alts = {}
    for o in obs:
        alts.setdefault((o['node'], o['metric']), []).append(o)
    factor = pay.get('allowanceFactor')
    children = {}
    for nid, n in nodes.items():
        children.setdefault(n.get('parent'), []).append(nid)
    by_node = {}
    for (nid, metric), o in vals.items():
        hide = is_salary_metric(metric) and small_cell(nid, vals, nodes.get(nid, {}).get('kind'))
        by_node.setdefault(nid, {})[metric] = withheld(o) if hide else clean(o)
    rollup_src = sources.get('rollupSource')  # one document only, so totals never mix sources or dates
    prev_src = sources.get('rollupPrevious')  # the previous edition of the same table, for year-on-year change

    def posts_from(src):
        """Newest posts line per node from one document, read from all observations (not only the headline value)."""
        best = {}
        for o in obs:
            if o['metric'] == 'posts' and o['source'] == src and not o.get('method') == 'estimated':
                k = o['node']
                if k not in best or newer(o) >= newer(best[k]):
                    best[k] = o
        return best

    def make_roll(own):
        def low_conf(nid):
            return 'low confidence' in (nodes[nid].get('note') or '') or 'low confidence' in (own[nid].get('note') or '')

        def roll(nid):
            acc = {'government': 0, 'psu_board': 0, 'lowConfidence': 0, 'count': 0}
            if nid in own:
                acc[own[nid].get('table', 'government')] += own[nid]['value']
                acc['lowConfidence'] += own[nid]['value'] if low_conf(nid) else 0
                acc['count'] += 1
            for k in children.get(nid, []):
                for key, v in roll(k).items():
                    acc[key] += v
            return acc
        return roll

    def summary(acc, src, own):
        return {'value': acc['government'] + acc['psu_board'], 'government': acc['government'],
                'psuBoard': acc['psu_board'], 'lowConfidence': acc['lowConfidence'], 'bodiesCounted': acc['count'],
                'source': src, 'period': next(iter(own.values()))['period'], 'method': 'computed'}
    own = posts_from(rollup_src) if rollup_src else {}
    own_prev = posts_from(prev_src) if prev_src else {}
    roll, roll_prev = make_roll(own), make_roll(own_prev)
    out_nodes = []
    for did in sorted(depts):
        for n in depts[did]['nodes']:
            row = {k: n[k] for k in ('id', 'name', 'kind', 'parent', 'status') if k in n}
            for k in ('demand', 'sources', 'note', 'aliases'):
                if n.get(k):
                    row[k] = n[k]
            row['children'] = sorted(children.get(n['id'], []))
            if n['id'] in by_node:
                row['values'] = by_node[n['id']]
            if rollup_src and (n['kind'] == 'department' or children.get(n['id'])):
                acc = roll(n['id'])
                if acc['count']:
                    row['postsRollup'] = summary(acc, rollup_src, own)
                    prev = roll_prev(n['id']) if own_prev else None
                    if prev and prev['count']:
                        row['postsRollupPrevious'] = summary(prev, prev_src, own_prev)
            rec = reconcile(n['id'], vals, levels, factor, alts, n.get('kind'))
            if rec:
                row['reconciliation'] = rec
            out_nodes.append(row)
    cov = coverage(nodes, vals)
    return {
        'schemaVersion': 1,
        'description': 'Public bodies in Tamil Nadu that we have listed so far: tree, posts, pay levels, spending by object head. '
                       'Values carry source, page, period and method (reported/computed/estimated). No named individuals.',
        'coverage': cov['summary'],
        'sources': sources.get('sources', []),
        'payLevels': pay.get('levels', []),
        'allowanceFactor': factor,
        'nodes': out_nodes,
    }


def coverage(nodes, vals):
    has = lambda nid, ms: any((nid, m) in vals for m in ms)
    rows = []
    for nid, n in nodes.items():
        rows.append({'node': nid, 'kind': n['kind'], 'status': n['status'],
                     'posts': has(nid, ['posts', 'sanctioned_posts', 'working_posts', 'headcount']),
                     'pay': has(nid, ['pay_level']),
                     'spend': has(nid, ['salary_spend', 'employee_cost', 'actual_spend', 'budget_estimate'])
                     or any(k[0] == nid and k[1].startswith('object_head:') for k in vals),
                     'sourced': bool(n.get('sources'))})
    total = len(rows)
    summary = {'nodes': total,
               'departments': sum(r['kind'] == 'department' for r in rows),
               'withSource': sum(r['sourced'] for r in rows),
               'withPosts': sum(r['posts'] for r in rows),
               'withPay': sum(r['pay'] for r in rows),
               'withSpend': sum(r['spend'] for r in rows),
               'verified': sum(r['status'] == 'verified' for r in rows)}
    return {'summary': summary, 'rows': rows}


def cmd_validate(args):
    sources, pay, depts, obs = load()
    errors, nodes, _ = validate(sources, pay, depts, obs)
    for e in errors:
        print('ERROR', e)
    if not errors:
        vals = latest(obs)
        for o in obs:
            if is_salary_metric(o['metric']) and small_cell(o['node'], vals, nodes[o['node']].get('kind')):
                print(f'WARN {o["_file"]}.jsonl:{o["_line"]}: pay figure for a body with fewer than {SMALL_CELL_MIN} '
                      'stated posts. It is hidden on the site but stays in the repository; reviewers should refuse it.')
    print(f'{len(depts)} departments, {len(nodes)} nodes, {len(obs)} observations, '
          f'{len(sources.get("sources", []))} sources: {"FAIL" if errors else "OK"}')
    return 1 if errors else 0


def cmd_compile(args):
    sources, pay, depts, obs = load()
    errors, nodes, levels = validate(sources, pay, depts, obs)
    if errors:
        for e in errors:
            print('ERROR', e)
        return 1
    data = compile_registry(sources, pay, depts, obs, nodes, levels)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)}: {data["coverage"]}')
    return 0


def cmd_coverage(args):
    sources, pay, depts, obs = load()
    errors, nodes, _ = validate(sources, pay, depts, obs)
    if errors:
        print(f'{len(errors)} validation errors; run validate first')
        return 1
    cov = coverage(nodes, latest(obs))
    print(json.dumps(cov['summary']))
    for r in cov['rows']:
        missing = [k for k in ('sourced', 'posts', 'pay', 'spend') if not r[k]]
        if missing and (not args.kind or r['kind'] == args.kind):
            print(f'{r["node"]:<48} {r["kind"]:<16} missing: {", ".join(missing)}')
    return 0


def cmd_diff(args):
    """Observations and nodes added since a git ref (for release notes and updates)."""
    def at_ref(rel):
        r = subprocess.run(['git', 'show', f'{args.ref}:{rel}'], cwd=ROOT, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ''
    added_obs, added_nodes = [], []
    for p in sorted((REG / 'observations').glob('*.jsonl')):
        old = set(at_ref(str(p.relative_to(ROOT))).splitlines())
        added_obs += [l for l in p.read_text(encoding='utf-8').splitlines() if l.strip() and l not in old]
    for p in sorted((REG / 'departments').glob('*.json')):
        old_txt = at_ref(str(p.relative_to(ROOT)))
        old_ids = {n['id'] for n in json.loads(old_txt).get('nodes', [])} if old_txt else set()
        added_nodes += [n['id'] for n in load_json(p).get('nodes', []) if n['id'] not in old_ids]
    print(json.dumps({'since': args.ref, 'newNodes': added_nodes,
                      'newObservations': [json.loads(l) for l in added_obs]}, ensure_ascii=False, indent=1))
    return 0


def append_only_errors(base_reg, new_reg=REG):
    """Every observation line in the base tree must still be there, unchanged and in order, in the new tree."""
    errors = []
    base_dir = Path(base_reg) / 'observations'
    for p in sorted(base_dir.glob('*.jsonl')) if base_dir.is_dir() else []:
        old = [l for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
        q = Path(new_reg) / 'observations' / p.name
        if not q.is_file():
            errors.append(f'observations/{p.name}: file deleted ({len(old)} observations lost)')
            continue
        new = [l for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
        for i, line in enumerate(old):
            if i >= len(new) or new[i] != line:
                errors.append(f'observations/{p.name}: observation {i + 1} was edited, moved or deleted. '
                              'Add a new line instead; the newest line wins.')
                break
    return errors


def cmd_append_only(args):
    errors = append_only_errors(Path(args.base_root) / 'data' / 'registry', Path(args.head_root) / 'data' / 'registry')
    for e in errors:
        print('ERROR', e)
    print('append-only check:', 'FAIL' if errors else 'OK')
    return 1 if errors else 0


def watch(reg, fetch=None, wait=time.sleep):
    """Fetch each watched address once, compare its hash, write a queue notice on change. Never edits figures."""
    from evidence import EvidenceError, inspect_source, official_url
    sources, pay, depts, obs = load(reg)
    errors = validate(sources, pay, depts, obs)[0]
    if errors:
        print(f'{len(errors)} validation errors; run validate first. Nothing was fetched.')
        return 1
    queue, seen, changed = reg / 'queue', {}, 0
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for s in sources['sources']:
        url = s.get('watch')
        if not url:
            continue
        if url not in seen:
            try:
                official_url(url)
                if seen:
                    wait(2)
                seen[url] = None
                seen[url] = (fetch or inspect_source)(url)['sha256']
            except (EvidenceError, OSError, HTTPException) as e:  # unreachable hosts are common; record, never fail the run
                print(f'not read {s["id"]}: {type(e).__name__}: {e}')
        digest = seen.get(url)
        if digest and digest != s.get('watchSha256'):
            changed += 1
            notice = {'source': s['id'], 'url': url, 'oldSha256': s.get('watchSha256'), 'newSha256': digest, 'seen': now,
                      'action': 'Open the source, extract new or changed figures as observations with status needs_review.'}
            queue.mkdir(exist_ok=True)
            (queue / f'{s["id"]}-{digest[:12]}.json').write_text(json.dumps(notice, indent=1) + '\n')
            print(f'changed {s["id"]}' if s.get('watchSha256') else f'no earlier fingerprint to compare {s["id"]}')
    print(f'{changed} source(s) changed or not compared before')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('validate')
    sub.add_parser('compile')
    c = sub.add_parser('coverage'); c.add_argument('--kind')
    d = sub.add_parser('diff'); d.add_argument('ref')
    sub.add_parser('watch')
    a = sub.add_parser('append-only', help='fail if any observation in the base checkout was edited or deleted')
    a.add_argument('--base-root', required=True, help='checkout of the base revision (CI uses base/)')
    a.add_argument('--head-root', default=ROOT, help='the proposed copy, so that a trusted copy of this script can check it')
    args = ap.parse_args(argv)
    try:
        return {'validate': cmd_validate, 'compile': cmd_compile, 'coverage': cmd_coverage,
                'diff': cmd_diff, 'watch': lambda _: watch(REG), 'append-only': cmd_append_only}[args.cmd](args)
    except RegistryError as e:
        print('ERROR', e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
