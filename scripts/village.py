#!/usr/bin/env python3
"""The "Your village" pages and the Chief Minister's page: check the facts, then draw every screen as a real page.

  python3 scripts/village.py check
Data: data/village/places/<district>.json (tap-water record), data/village/village.json (decisions, with sources) and data/village/<lang>.json (words). Pages: /village/, /village/<id>/, /cm/, /cm/<n>/.
Called by scripts/sitegen.py. Standard library only, plus node, which runs the same src/village/app.js the browser runs."""
import html
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA, SRC = ROOT / 'data' / 'village', ROOT / 'src' / 'village'
SLOT = re.compile(r'\{\w+\}')
NUMBER = re.compile(r'\d[\d,.]*\d|\d')


def load():
    words = {p.stem: json.loads(p.read_text()) for p in sorted(DATA.glob('??.json'))}
    data = {**json.loads((DATA / 'village.json').read_text()), 'projects': json.loads((DATA / 'projects.json').read_text()), 'villages': {}, 'blocks': {}, 'districts': {}}
    for f in sorted((DATA / 'places').glob('*.json')):
        d = json.loads(f.read_text())
        slug = re.sub('[^a-z]+', '-', d['district']['en'].lower())
        data['districts'][slug] = {'name': d['district']}
        data['blocks'].update({k: {**b, 'district': slug} for k, b in d['blocks'].items()})
        data['villages'].update({p.pop('id'): p for p in d['places']})
    return data, words


def sentences():
    """Every sentence app.js looks up. They are all plain quoted strings inside say(), t(), E() or tr()."""
    s = (SRC / 'app.js').read_text()
    calls = re.findall(r"\b(?:say\(L,|t\(|E\(|tr\()((?:[^()']|'(?:[^'\\]|\\.)*')*)", s)
    found = {q for c in calls for q in re.findall(r"'((?:[^'\\]|\\.)*)'", c.split(',{')[0])}
    return {q for q in found if re.search(r'[A-Za-z]{2}', q)}


def numbers(s):
    return Counter(NUMBER.findall(SLOT.sub('', s)))


def money(data):
    """The money screens against this year's plan (budget speech) and the audited debt. Returns what is wrong."""
    acc = ROOT / 'data' / 'accounts'
    p, debt = json.loads((acc / 'plan-2026-27.json').read_text()), {b['fy']: b['liabilities']['total']['closing'] for b in json.loads((acc / 'liabilities.json').read_text())['books']}
    s, by, bad = p['spending'], {x['id']: x for x in data['now']}, []
    need = lambda ok, msg: ok or bad.append('money: ' + msg)
    own, union = p['ownTax'] + p['ownNonTax'], p['unionShare'] + p['unionGrants']
    need(abs(own + union - p['revenueReceipts']) <= 1, 'income does not add up')
    need(s['building'] == p['capitalOutlay'] and s['repay'] == p['loansRepaid'] and s['lending'] == p['netLending'], 'spending differs from the plan table')
    want = {'source': [own, union, p['loansTaken']], 'why': [p['capitalOutlay'] + p['netLending'], p['revenueDeficit'], p['loansRepaid']], 'use': [v for k, v in s.items() if k != 'other'], 'departments': [d[1] for d in p['departments']]}
    for k, vals in want.items():
        rows = by[k]['rows']
        need([r['crore'] for r in rows] == vals, f'{k}: amounts differ from the plan')
        if k != 'departments':
            need(sum(r['n'] for r in rows) == 100 and all(abs(r['n'] - r['crore'] / sum(vals) * 100) < 1 for r in rows), f'{k}: the parts are not right out of 100')
            need(by[k]['figure'] == f"₹{by[k]['scene'][1]}" and by[k]['scene'][1] in [r['n'] for r in rows], f'{k}: the big figure is not one of its parts')
    late, debt_text = p['later'], json.dumps([x for x in data['decisions'] if x['id'] == 'debt'], ensure_ascii=False) + by['debt']['note']['en']
    need(all(v in debt_text for v in ('₹51,058 crore', f"₹{p['revenueDeficit']:,} crore", '27.01%', '26.10%')) and late['revenueDeficit']['2028-29'] == 51058 and (late['liabilityShare']['2026-27'], late['liabilityShare']['2028-29']) == (27.01, 26.1), 'the three-year plan is quoted wrongly')
    lakh = lambda v: f'₹{v / 1e5:.2f} lakh crore'
    need(lakh(debt['2020-21']) in by['debt']['then']['text']['en'] and lakh(debt['2024-25']) in by['debt']['then']['text']['en'] and lakh(p['liabilityMarch2027']) in by['debt']['now']['text']['en'], 'debt differs from the accounts or the plan')
    need([f'₹{v} lakh crore' for v in by['debt']['amounts']] == [lakh(debt['2020-21']), lakh(debt['2024-25']), lakh(p['liabilityMarch2027'])], 'the labels on the debt stacks differ from the accounts or the plan')
    top = max(by['departments']['rows'], key=lambda r: r['crore'])
    need(top['name']['en'] == 'School Education' and f"₹{top['crore']:,} crore" in by['departments']['story'][1]['en'], 'the largest department in the story is not the largest amount')
    return bad


def records(data):
    """The decisions that come from this year's accounts, the budget speech and the auditor. Returns what differs from those records."""
    acc, by, bad = ROOT / 'data' / 'accounts', {x['id']: x for x in data['decisions']}, []
    need = lambda ok, msg: ok or bad.append('records: ' + msg)
    book, plan = json.loads((acc / 'monthly-accounts.json').read_text()), {m['id']: m['budget'] for m in json.loads((ROOT / 'dist' / 'data' / 'finance.json').read_text())['metrics']}
    last = book['reports'][-1]
    need((last['fy'], last['at']) == (2026, 7), 'a newer monthly account is here: read the works and grants decisions again')
    for k, series, metric in (('works', 'capitalSpending', 'capitalExpenditure'), ('grants', 'grants', 'grants')):
        v, of, before = (book['series'][series]['2026']['v'][7], plan[metric], book['series'][series]['2025']['v'][7])
        share = round(v / of * 100)
        need(by[k]['figure'] == f'₹{share}' and by[k]['scene'] == ['coins', f'{share},{100 - share}'], f'{k}: the share is not {share}')
        need(all(f'₹{round(n):,} crore' in by[k]['doing']['en'] for n in (v, of, before)), f'{k}: an amount differs from the monthly accounts')
        need(by[k]['links'] == [last['url'] + '#page=1', f"{last['url']}#page={book['series'][series]['2026']['cite'][7][1]}"], f'{k}: the source is not that page')
    said = {p['id']: p for p in json.loads((acc / 'this-government.json').read_text())['promises']}
    s, h = said['schools'], said['homes']
    need(by['schools']['figure'] == f"{s['counts']['schools']:,}" and all(f'₹{n:,} crore' in by['schools']['doing']['en'] for n in (s['crore'], s['totalCrore'])) and by['schools']['scene'][1].split(',')[0] == str(round(s['crore'] / s['totalCrore'] * 100)), 'schools differ from the speech')
    need(by['homes']['figure'] == f"{h['counts']['finish']:,}" and f"₹{h['crore']:,} crore" in by['homes']['doing']['en'] and f"{h['counts']['start']:,}" in by['homes']['doing']['en'], 'homes differ from the speech')
    u = json.loads((acc / 'audit-followup.json').read_text())['utilisation']
    need(by['proofs']['figure'] == str(u['rows'][-1]['n']) and f"₹{round(u['rows'][-1]['amount']):,} crore" in by['proofs']['doing']['en'] and '₹800 crore' in by['proofs']['doing']['en'] and '₹800 crore' in u['later']['text'], 'proofs differ from the audit report')
    later = json.loads((acc / 'plan-2026-27.json').read_text())['later']['revenueDeficit']
    need(all(f'₹{v:,} crore' in by['debt']['doing']['en'] for v in later.values()) and later['2027-28'] > later['2028-29'], 'the plan for later years differs')
    homes, taps = (sum(b[k] for b in data['blocks'].values()) for k in ('homes', 'taps'))
    need(by['taps']['figure'].replace(',', '') == str(homes - taps) and f'{round(taps / homes * 100)} of every 100' in by['taps']['doing']['en'], 'taps differ from the official block totals')
    n, m = len(data['decisions']) - 2, len(by['missing']['missing']['en'])
    need(all(w in by['opening']['head'][l] for l, w in {12: {'en': 'twelve', 'ta': 'பன்னிரண்டு'}}.get(n, {'en': '?'}).items()), f'the opening does not say {n} decisions')
    need(all(w in by['missing']['head'][l] for l, w in {5: {'en': 'Five', 'ta': 'ஐந்து'}}.get(m, {'en': '?'}).items()), f'the last screen does not say {m} facts')
    return bad


def projects(data):
    """What the government has started. A filled step needs a date and a source; a colour needs a reason; "done" needs proof that it reached people."""
    p, bad, ids = data['projects'], [], [x['id'] for x in data['projects']['list']]
    need = lambda ok, msg: ok or bad.append('projects: ' + msg)
    def source(who, s):
        need('2026-05-10' <= s.get('date', '') <= p['checkedOn'], f'{who}: no date, or a date outside this government')
        if s.get('basis') == 'speech':
            need(type(s.get('page')) is int and 1 <= s['page'] <= 130 and s['date'] == '2026-08-05', f'{who}: no page of the speech')
        elif s.get('basis') == 'order':
            need(s.get('no', '').startswith('G.O.') and urlsplit(s.get('link', '')).hostname == 'www.tamilnadudata.org', f'{who}: an order needs its number and a copy to read')
        else:
            need(s.get('basis') == 'news' and s.get('by') and urlsplit(s.get('link', '')).scheme == 'https' and urlsplit(s['link']).hostname, f'{who}: no source')
    need(p['status'] == 'needs_review' and p['speech'].startswith('https://'), 'say that nobody has reviewed it, and link the speech')
    need(len(set(ids)) == len(ids), 'an id is used twice')
    for x in p['list']:
        who, st, steps = x['id'], x.get('state', {}), x.get('steps', {})
        need(x['kind'] in ('ai', 'big') and st.get('is') in ('done', 'part', 'set', 'unknown') and st.get('why'), f'{who}: no kind, no state or no reason')
        need(list(steps) == [k for k in ('announced', 'money', 'order', 'moving', 'reached') if k in steps] and 'announced' in steps, f'{who}: the steps are wrong')
        for f in (x['figure'], x['name'], x['money'], x['left'], st.get('why') or {}, *([x['before']] if 'before' in x else []), *(s['say'] for s in steps.values() if 'say' in s)):
            need(all(f.get(l) and numbers(f[l]) == numbers(f['en']) for l in ('en', 'ta')), f"{who}: words are missing, or figures differ: {f.get('en')}")
        for s in steps.values():
            source(who, s)
        need((st.get('is') == 'done') == ('reached' in steps), f'{who}: green and the last step, reaching people, go together. A launch alone is work begun')
        need((st.get('is') == 'part') == ('part' in st), f'{who}: orange needs both amounts')
        if 'part' in st:
            n, of = st['part']
            need(0 < n < of and all(f'₹{v} crore' in (st.get('why') or {}).get('en', '') for v in (n, of)) and x['figure']['en'] == f'₹{of} crore', f'{who}: the amounts differ from the reason')
    for s in p['small']:
        source(s['name']['en'], s)
        need(all(f.get(l) and numbers(f[l]) == numbers(f['en']) for f in (s['name'], s['money']) for l in ('en', 'ta')), f"{s['name']['en']}: words are missing, or figures differ")
    return bad


def check(data=None, words=None, quiet=False):
    base = load()
    data, words, bad = data or base[0], words or base[1], []
    need = lambda ok, msg: ok or bad.append(msg)
    link = lambda u: urlsplit(u).scheme == 'https' and bool(urlsplit(u).hostname)
    langs = ('en', *words)
    need(link(data['record']['url']), 'record: no source link')
    need(not re.search(r'<[A-Za-z!/?]', json.dumps([data, words], ensure_ascii=False)), 'a data or translation file holds HTML. Write plain words')
    need(all(v in data['villages'] for v in data['alias'].values()), 'an old address leads nowhere')
    for side, rows in data['rupee'].items():
        need(sum(r['n'] for r in rows) == 100 and all(r['name'].get(l) for r in rows for l in langs), f'rupee: {side} is not 100 coins, or a name is missing')
    for w in data['works']:
        need(0 < w['back'] <= w['given'] and abs(100 - w['back'] / w['given'] * 100 - w['spentOf100']) <= 1 and all(map(link, w['links'])) and all(x.get(l) for x in (w['name'], w.get('note', w['name'])) for l in langs), f"works: {w['id']} does not add up, or a name or source is missing")
    gs = {k: v['gs'] for k, v in data['villages'].items() if 'gs' in v}
    need(all(n in (0, 1) for n in gs.values()) and all(p[1] == p[2] for k in gs for p in data['villages'][k]['parts']), 'sabha: a village on the list still has a home with no tap')
    need(all(map(link, data['sabha']['links'])) and [list(gs.values()).count(n) for n in (0, 1)] == [data['sabha']['waiting'], data['sabha']['confirmed']], 'sabha: the villages do not add up to the list')
    rec = json.loads((ROOT / 'data' / 'accounts' / 'two-records.json').read_text())
    year, gas = rec['roads']['byYear'], rec['gas']
    true = {'roads': (str(round(year['2025'] / 365)), f"{year['2025']:,}", ''), 'water': (str(round(100 - rec['water']['survey']['passed'])), f"{round(100 - rec['water']['survey']['passed'])} / 100", ''), 'gas': (str(gas['announced']), str(gas['promised']), str(gas['announced']))}
    bad += money(data) + records(data) + projects(data)
    for x in data['moving']:
        need(link(x['link']) and x['basis'] in ('official', 'news') and all(x['text'].get(l) and numbers(x['text'][l]) == numbers(x['text']['en']) for l in langs), f"moving: {x['text']['en']}: no source, or the languages differ")
    ordered = rec['roads']['ordered']
    road = [x for x in data['now'] if x['id'] == 'roads'][0]
    said = [road['now']['text']['en'], *(x['order']['en'] for x in data['decisions'] if x['id'] == 'roads')]
    need(all(str(ordered['works']) in s for s in said) and f"₹{ordered['crore']:.0f} crore" in said[0] and ordered['url'] in road['links'], 'roads: the works ordered differ from the record')
    need(data['decisions'][0]['links'], 'opening: money figures with no source link')
    for x in data['now']:
        need(x['links'] and all(map(link, x['links'])), f"now: {x['id']} has no source")
        need(x['id'] not in true or (x['figure'], x['then']['big'], x['now']['big']) == true[x['id']] and x['scene'][1] == int(x['figure']), f"now: {x['id']} differs from the two records")
        for f in (x['tag'], x['head'], x['ask'], x['note'], *([x['more']] if 'more' in x else []), *(r['name'] for r in x.get('rows', [])), *(x[k][j] for k in ('then', 'now') if k in x for j in ('when', 'text'))):
            need(all(f.get(l) and numbers(f[l]) == numbers(f['en']) for l in langs), f"now: {x['id']}: words or figures differ between languages: {f['en']}")
    dry = data['drought']['districts']
    need(all(map(link, data['drought']['links'])) and len(set(dry)) == len(dry) == data['drought']['count'] == 24, 'drought: not 24 different districts with a source')
    need(len(data['districts']) < 37 or set(dry) <= set(data['districts']), f'drought: unknown district {sorted(set(dry) - set(data["districts"]))}')
    seen = {b: [0, 0, 0] for b in data['blocks']}
    for k, v in data['villages'].items():
        need(re.fullmatch(r'[a-z0-9-]+-\d+', k), f'{k}: bad address')
        need(v['name'].get('en') and v['parts'], f'{k}: no name or no hamlets')
        need(len({p[0] for p in v['parts']}) == len(v['parts']), f'{k}: two hamlets with one name')
        need(not re.search(r'[A-Za-z/]', v['name'].get('ta', '')), f'{k}: Tamil name is not Tamil')
        for p in v['parts']:
            need(all(type(n) is int for n in p[1:3]) and 0 <= p[2] <= p[1] and p[1] > 0, f'{k}: {p[0]}: homes and taps do not make sense')
            seen[v['block']] = [a + b for a, b in zip(seen[v['block']], (1, *p[1:3]))]
    for b, x in data['blocks'].items():
        need(seen[b] == [x['hamlets'], x['homes'], x['taps']], f'{x["name"]["en"]}: the villages do not add up to the official block total')
        need(not re.search(r'[A-Za-z/]', x['name'].get('ta', '')), f'{b}: Tamil name is not Tamil')
    for k, x in data['districts'].items():
        need(all(x['name'].get(l) for l in langs), f'{k}: district name is missing in a language')
    now = {x['id']: x for x in data['now']}
    # A colour is a claim: each decision needs a reason in every language, and a small graph may only draw figures the decision already gives.
    for x in data['decisions'][1:-1]:
        st = x.get('state', {})
        need(st.get('is') in ('done', 'part', 'set', 'unknown') and st.get('why'), f"{x['id']}: no state, or no reason for it")
        for f in filter(None, (st.get('why'), st.get('say'))):
            need(all(f.get(l) and numbers(f[l]) == numbers(f['en']) for l in langs), f"{x['id']}: the reason differs between languages")
        said = json.dumps({k: v for k, v in x.items() if k != 'state'} | {'from': now.get(x.get('from'), {})}, ensure_ascii=False)
        need(all(n in said for n in NUMBER.findall(st.get('why', {}).get('en', ''))), f"{x['id']}: the reason has a figure the decision does not give")
        if 'part' in st:
            n, of = st['part']
            fig = re.sub(r'\D', '', x.get('figure') or now.get(x.get('from'), {}).get('figure', ''))
            need(0 < n < of and (str(n) == fig or 'say' in st and str(n) in st['say']['en']) and (of == 100 or str(of) in said), f"{x['id']}: the small graph is not the figure beside it")
    for i, x in enumerate(data['decisions']):
        need('from' not in x or x['from'] in now, f"{x['id']}: comes from a screen that does not exist")
        if 'from' in x and x['from'] not in now:
            continue
        x = {**now.get(x.get('from'), {}), **({'source': now[x['from']]['note']} if x.get('from') in now else {}), **x}
        need(not i or 'missing' in x or 'tag' in x, f"{x['id']}: no short name")
        for f in ('head', 'source', *(f for f in ('tag', 'due') if f in x), *(('order', 'office', *(['missing'] if 'missing' in x else ['stuck'] if 'stuck' in x or 'from' not in x else [])) if i else ('intro',))):
            vals = [x[f].get(l) for l in langs]
            need(all(vals), f'{x["id"]}: {f} is missing in a language')
            if all(vals):
                ns = [numbers(' '.join(v) if isinstance(v, list) else v) for v in vals]
                need(all(n == ns[0] for n in ns), f'{x["id"]}: {f} shows different figures in two languages')
        if i:
            told = [x['proof'], *(x[k] for k in ('doing',) if k in x), *x.get('ways', [])]
            need(all(f.get(l) and numbers(f[l]) == numbers(f['en']) for f in told for l in langs), f'{x["id"]}: words are missing, or figures differ between languages')
            need(x.get('basis') in ('official', 'copy', 'mixed', 'news') and ('ways' in x) == ('missing' not in x), f'{x["id"]}: say what it rests on, and give the two ways')
            need('due' in x or x.get('group') in ('people', 'money') or 'missing' in x, f'{x["id"]}: is in no list on the first screen')
        need(all(map(link, x['links'])), f'{x["id"]}: a source link is not https')
        need(not x['figure'] or x['links'], f'{x["id"]}: a figure with no source link')
        need(not i or isinstance(x.get('officeIsOurReading'), bool), f'{x["id"]}: say whether the office is cited or our reading')
    for x in data['now']:
        told = [*x['story'], *(r['what'] for r in x.get('rows', []) if 'what' in r)]
        need(told and all(f.get(l) and numbers(f[l]) == numbers(f['en']) for f in told for l in langs), f"now: {x['id']}: the story differs between languages, or is missing")
        own = json.dumps([v for k, v in x.items() if k not in ('story', 'rows', 'amounts')] + [[r['name'], r.get('n'), f"{r['crore']:,}"] for r in x.get('rows', [])], ensure_ascii=False)
        loose = set().union(*(numbers(f['en']) for f in told)) - set(numbers(own)) - {'100', *(x.get('amounts') or [])}
        need(not loose, f"now: {x['id']}: the story uses a figure that is not on the screen: {sorted(loose)}")
        need(all(f"₹{r['n']} " in r['what']['en'] for r in x.get('rows', []) if 'what' in r), f"now: {x['id']}: a part is explained with another figure")
    need('path' in data and all(data['path']['address'].get(l) for l in langs) and all(data['path'][k] and all(map(link, data['path'][k])) for k in ('local', 'collector', 'cm', 'rti', 'court')), 'path: a step has no official source')
    for l, table in words.items():
        for s in sentences():
            need(s in table, f'{l}: not translated: {s}')
        for s, v in table.items():
            need(numbers(s) == numbers(v), f'{l}: figures differ: {s}')
            extra = set(SLOT.findall(v)) - set(SLOT.findall(s)) - {'{at}'}
            need(not extra and set(SLOT.findall(s)) - {'{name}'} <= set(SLOT.findall(v)), f'{l}: slots differ: {s}')
    if not quiet:
        print('\n'.join(bad) or f'{len(data["villages"])} villages and {len(data["decisions"])} Chief Minister screens hold together')
    return bad, data


FIRST = 'ta'  # the language a village page is written in; the page itself can switch to any other


def routes(data, langs):
    """(language, route) of every page. A village has one page for all languages, so the whole state fits a free host's 20,000 files."""
    lists = ['village', *(f'village/in-{d}' for d in data['districts']), 'projects', 'rupee', *(f'now/{i}' if i else 'now' for i in (0, *range(2, len(data['now']) + 1))), 'works', *(f'works/{i}' for i in range(2, len(data['works']) + 1)), 'cm', *(f'cm/{i}' for i in range(1, len(data['decisions'])))]
    return [(l, r) for l in langs for r in lists] + [(FIRST, f'village/{k}') for k in [*data['villages'], *data['alias']]]


def answer_places(data):
    """Villages the water question is asked in: every home has a tap on record. {village: [homes, district]}, for service/answers.mjs."""
    out = {}
    for k, v in data['villages'].items():
        homes, taps = (sum(p[i] for p in v['parts']) for i in (1, 2))
        if homes == taps:
            out[k] = [homes, data['blocks'][v['block']]['district']]
    return out


def is_place(route):
    return route.startswith('village/') and not route.startswith('village/in-')


# A village page is written in Tamil. Opened with ?l=en it waits for app.js to change it; if that never comes, the Tamil page shows after 3 seconds.
WAIT = '(function(d,l){if(l&&l!==__SITE__.lang&&__SITE__.langs.includes(l)){d.lang=l;d.classList.add("wait");setTimeout(function(){d.classList.remove("wait")},3000)}})(document.documentElement,new URLSearchParams(location.search).get("l"))'

NODE = """const[D,T,base,routes,origin]=JSON.parse(require('fs').readFileSync(0,'utf8')),A=require(process.argv[1])(D,T,base),out=[];
for(const[L,r]of routes){const S=A.state('/'+r);out.push({lang:L,route:r,title:A.title(S,L),desc:A.shareText(S,L),main:A.screen(S,L,origin),foot:A.footer(S,L),strip:A.strip(L),back:A.back(S,L),backTo:A.backTo(S,L)})}
process.stdout.write(JSON.stringify(out))"""


def build(site, cfg):
    bad, data = check(quiet=True)
    if bad:
        raise SystemExit("Village data does not hold together: " + "; ".join(bad[:5]))
    _, words = load()
    base, langs = cfg['basePath'], ['en', *words]
    r = subprocess.run(['node', '-e', NODE, str(SRC / 'app.js')], input=json.dumps([data, words, base, routes(data, langs), cfg['baseUrl']]), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('village pages failed:\n' + r.stderr[-2000:])
    out = site / 'assets' / 'village'
    out.mkdir(parents=True)
    for n in ('app.js', 'scene.js', 'style.css', 'still.webp'):
        shutil.copy(SRC / n, out / n)
    js = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    (out / 'data.js').write_text(f'window.__VILLAGE__={js({k: v for k, v in data.items() if k not in ("villages", "blocks")})};window.__VILLAGE_TR__={js(words)};\n')
    # A district's finder needs every name in it; a village page carries only its own facts.
    (ROOT / 'service' / 'villages.json').write_text(json.dumps(answer_places(data), separators=(',', ':')) + '\n')
    for d in data['districts']:
        blocks = {k: b for k, b in data['blocks'].items() if b['district'] == d}
        here = {k: {**{f: x for f, x in v.items() if f != 'gs'}, 'parts': [[p[0], 0, 0, *p[3:]] for p in v['parts']]} for k, v in data['villages'].items() if v['block'] in blocks}
        (out / f'in-{d}.js').write_text(f'window.__BLOCKS__={js(blocks)};window.__PLACES__={js(here)};\n')
    names = {'en': 'English', 'ta': 'தமிழ்'}
    pages = json.loads(r.stdout)
    for p in pages:
        L, e = p['lang'], html.escape
        own = p['route'].removeprefix('village/')
        own = data['alias'].get(own, own)
        place = ''
        if own in data['villages']:
            v = data['villages'][own]
            place = f'<script type="application/json" id="place">{js({"blocks": {v["block"]: data["blocks"][v["block"]]}, "villages": {own: v}})}</script>'
        one = is_place(p['route'])
        at = lambda l: f'{base}{p["route"]}/{"" if l == FIRST else "?l=" + l}' if one else f'{base}{"" if l == "en" else l + "/"}{p["route"]}/'
        full = lambda l: cfg['baseUrl'] + at(l)
        real = full(L).replace(p['route'], f'village/{own}') if p['route'].removeprefix('village/') in data['alias'] else full(L)  # an old address names the page it leads to
        meta = [f'<title>{e(p["title"])}</title>', f'<meta name="description" content="{e(p["desc"])}">', f'<meta property="og:title" content="{e(p["title"])}">',
                f'<meta property="og:description" content="{e(p["desc"])}">', '<meta property="og:type" content="website">']
        if cfg['baseUrl']:
            meta += [f'<link rel="canonical" href="{real}">', f'<meta property="og:url" content="{real}">', f'<meta property="og:image" content="{cfg["baseUrl"]}{base}assets/village/still.webp">']
        meta += [f'<link rel="alternate" hreflang="{l}" href="{full(l)}">' for l in langs]
        switch = ''.join(f'<a data-lang="{l}" lang="{l}" href="{at(l)}"{" hidden" if l == L else ""}>{names.get(l, l)}</a>' for l in langs)
        page = (f'<!doctype html>\n<html lang="{L}">\n<head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#00303f">\n'
                + '\n'.join(meta) + f'\n<link rel="icon" href="{base}assets/icon.svg"><link rel="stylesheet" href="{base}assets/village/style.css">\n'
                f'<script>window.__SITE__={js({"base": base, "lang": L, "langs": langs, "origin": cfg["baseUrl"]})};try{{if(localStorage.getItem("theme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}{WAIT if one else ""}</script>\n'
                + place + ''.join(f'<script defer src="{base}assets/village/{n}.js"></script>' for n in ('scene', 'data', *([own] if own.startswith('in-') else []), 'app'))
                + f'\n</head>\n<body><div class="app{" wide" if p["route"] in ("cm", "projects") else ""}"><a class="skip" href="#main">{"Skip to content" if L == "en" else e(words[L]["Skip to content"])}</a><p id="strip">{e(p["strip"])}</p>'
                f'<header><a id="back" href="{p["backTo"]}">{e(p["back"])}</a><nav>{switch}</nav></header>\n<main id="main" tabindex="-1">{p["main"]}</main>\n<footer id="foot">{p["foot"]}</footer></div></body></html>\n')
        if not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)?', p['route']):  # an old address with ../ in it must never write outside the site
            raise SystemExit(f'unsafe page address: {p["route"]!r}')
        f = site / ('' if L == 'en' or one else L) / p['route'] / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(page)
    print(f'village: {len(pages)} pages')
    return [('' if L == 'en' or is_place(r) else L + '/') + r + '/' for L, r in routes(data, langs) if r.split('/')[-1] not in data['alias']]


if __name__ == '__main__':
    sys.exit(bool(check()[0]))
