#!/usr/bin/env python3
"""Validate relationships and build the site. It writes files on this computer only."""
import json
import math
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from evidence import ROOT, export

DIST = ROOT / 'dist'

def must(ok, why):
    """Stop the build. Unlike assert, `python3 -O` cannot switch this off."""
    if not ok:
        raise SystemExit(f'Build stopped: {why}')

def holds(problems, why):
    must(not problems, why + ''.join(f'\n  - {p}' for p in list(problems)[:10]))

def load(name):
    return json.loads((DIST/'data'/f'{name}.json').read_text())

def ids(rows):
    found = [r['id'] for r in rows]
    must(len(found)==len(set(found)), 'Duplicate record ID')
    holds([repr(i) for i in found if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,100}', i)], 'An id may hold only letters, numbers and hyphens')
    return set(found)

def markup(value, at=''):
    """Places where a data file holds HTML. Data is words and numbers only, so a page can never be handed a tag from it."""
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in markup(k, at) + markup(v, f'{at}.{k}')]
    if isinstance(value, list):
        return [x for i, v in enumerate(value) for x in markup(v, f'{at}[{i}]')]
    return [f'{at}: {value[:60]!r}'] if isinstance(value, str) and re.search(r'<[A-Za-z!/?]', value) else []

def main():
    must(sys.version_info >= (3, 12), f'Python 3.12 or newer is needed. This is {sys.version.split()[0]}.')
    must(shutil.which('node'), 'Node is needed. Install version 22 or newer from https://nodejs.org')
    links = [str(p.relative_to(ROOT)) for d in ('src','scripts','service','tests','models','schemas','data','dist') for p in (ROOT/d).rglob('*') if p.is_symlink()]
    must(not links, f'links to other files are not allowed here, because the build would copy what they point to: {links[:5]}')
    export(ROOT)
    finance, schemes, sectors = load('finance'), load('schemes'), load('sectors')
    works = load('work') + load('welfare-local')
    community = load('community-evidence')
    sector_ids, scheme_ids = ids(sectors), ids(schemes)
    ids(works+community)
    for r in works+community:
        must((r.get('schemeId') in scheme_ids) != (r.get('sectorId') in sector_ids), r['id'])
    for r in schemes+sectors+works+community:
        must(r['sources'], r['id'])
        for s in r['sources']:
            u = urlsplit(s['url']); must(u.scheme in {'http','https'} and u.hostname and s['locator'], r['id'])
    for m in finance['metrics']:
        must(m['actual']==finance['months'][-1][m['id']], m['id'])
    for month in finance['months']:
        pieces=sum(month[k] for k in ('ownTax','unionTaxes','nonTax','grants'))
        must(abs(pieces-month['revenueReceipts'])<0.04, month['month'])
    detection = load('detection')
    det_ids = [f['id'] for f in detection['flags']] + [c['id'] for c in detection['grantHealth']]
    must(len(det_ids)==len(set(det_ids)), 'Duplicate detection ID')
    labels = {'rule_not_kept_as_read','inconsistency','missing_evidence','risk_signal'}
    flag_fields = {'id','title','kind','surfaces','rule','thresholdSource','epistemicLabel','responsibleUnit','amountAtRiskCr','amountNote','period','firstFlagged','persistence','evidence'}
    card_fields = {'id','title','rule','thresholdSource','status','series','summary','gap','evidence'}
    hop_statuses = {'evidenced','point_evidence','not_published'}
    gap_statuses = {'not_published','point_evidence_gap'}
    def is_number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    def check_evidence(entries, owner):
        for s in entries:
            u = urlsplit(s['url']); must(u.scheme=='https' and u.hostname and not u.username and not u.password and s.get('title') and s.get('locator'), owner)
    def check_series(rows, owner):
        for row in rows or []:
            v = row.get('value')
            must(v is None or (is_number(v) and abs(v) < 1e9), owner)
    def check_value_cr(v, owner):
        must(v is None or (is_number(v) and 0 <= v < 1e9), owner)
    for f in detection['flags']:
        must(flag_fields <= set(f), (f.get('id'), flag_fields - set(f)))
        must(f['epistemicLabel'] in labels, f['id'])
        must(f['kind'] in {'exception','obligation'}, f['id'])
        must(f['surfaces'] and set(f['surfaces']) <= {'exceptions','obligations'}, f['id'])
        for key in ('title','rule','thresholdSource','responsibleUnit','amountNote','period','firstFlagged','persistence'):
            must(isinstance(f.get(key), str) and f[key].strip(), (f['id'], key))
        amount = f.get('amountAtRiskCr')
        must(amount is None or (is_number(amount) and 0 <= amount < 1e9), f['id'])
        check_series(f.get('series'), f['id'])
        must(f['evidence'], f['id'])
        check_evidence(f['evidence'], f['id'])
    for c in detection['grantHealth']:
        must(card_fields <= set(c), (c.get('id'), card_fields - set(c)))
        must(c['status'] in {'flagged','gap'}, c['id'])
        for key in ('title','rule','thresholdSource','summary','gap'):
            must(isinstance(c.get(key), str) and c[key].strip(), (c['id'], key))
        must(c['series'], c['id'])
        check_series(c.get('series'), c['id'])
        must(c['evidence'], c['id'])
        check_evidence(c['evidence'], c['id'])
    chain = detection['chain']
    for name, anchor in chain['stateAnchors'].items():
        status = anchor.get('status')
        if status is not None:
            must(status in hop_statuses | gap_statuses, name)
        if status in gap_statuses:
            must(anchor.get('valueCr') is None, name)
        if 'valueCr' in anchor:
            check_value_cr(anchor['valueCr'], name)
            must(anchor['valueCr'] is not None or status in gap_statuses, name)
        for row in anchor.get('series') or []:
            check_value_cr(row.get('valueCr'), name)
        entries = anchor.get('evidence') or []
        must(entries or status in gap_statuses, name)
        check_evidence(entries, name)
    for scheme in chain['schemes']:
        for h in scheme['hops']:
            owner = (scheme['id'], h.get('hop'))
            must(h['status'] in hop_statuses, owner)
            check_value_cr(h.get('valueCr'), owner)
            if h['status'] == 'evidenced':
                must(is_number(h.get('valueCr')), owner)
            if h['status'] == 'point_evidence':
                must(is_number(h.get('valueCr')) and 0 <= h['valueCr'] < 1e9, owner)
            if h['status'] in gap_statuses:
                must(h.get('valueCr') is None, owner)
            entries = h.get('evidence') or []
            must(entries or h['status'] in gap_statuses, owner)
            check_evidence(entries, owner)
    import registry  # compile data/registry -> dist/data/departments.json (validates first)
    must(registry.main(['compile']) == 0, 'Department registry failed validation')
    import budget_books, money_map  # reconcile the budget books, then compile dist/data/budget.json
    must(budget_books.main(['check']) == 0, 'Budget books do not reconcile to their printed totals')
    import finance_accounts  # audited CAG accounts: every printed total and every cross-book comparison must hold
    holds(finance_accounts.check(quiet=True)[0], 'Audited Finance Accounts do not reconcile to their printed totals')
    import liabilities  # debt, guarantees and reserve funds: every row must balance and every group must add up
    holds(liabilities.check(quiet=True)[0], 'Debt and guarantee statements do not reconcile')
    import appropriation  # audited spending by grant: every line, every printed total, and the Finance Accounts totals
    holds(appropriation.check(quiet=True)[0], 'Appropriation Accounts do not reconcile')
    import fiscal_rules  # the CAG's own table of fiscal targets: ratios, other tables and the Finance Accounts
    holds(fiscal_rules.check(quiet=True)[0], 'Fiscal rules table does not reconcile')
    import audit_followup  # the auditor's lists of unsettled items, spending by month, off-budget borrowing
    holds(audit_followup.check(quiet=True)[0], 'Audit follow-up tables do not reconcile')
    import audit_history  # the same lists in five earlier audit reports, with every change of counting rule
    holds(audit_history.check(quiet=True)[0], 'Earlier audit reports do not reconcile')
    import monthly_accounts  # every monthly report since 2010: sums, identities, and the forecast test
    holds(monthly_accounts.check(quiet=True)[0], 'Monthly accounts do not reconcile')
    (DIST/'data'/'monthly-accounts.json').write_text(monthly_accounts.OUT.read_text())
    must(money_map.main([]) == 0, 'check failed: money_map.main([]) == 0')
    assistant_aliases=json.loads((ROOT/'data'/'assistant'/'aliases.json').read_text())
    data=dict(finance=finance, schemes=schemes, sectors=sectors, context=load('context'), works=works, community=community, detection=detection, assistantAliases=assistant_aliases)
    for name in ('assembly','ministers','districts','district-map','officers','service-directories','departments','budget'):
        if (DIST/'data'/f'{name}.json').is_file(): data[name]=load(name)
    data['monthly'] = monthly_accounts.block()
    import people  # photographs with a checked licence, and the budget lines under each minister
    holds(people.check(quiet=True)[0], 'People data does not hold together')
    data['people'] = people.block()
    import unspent_works  # named works whose money was taken back, with the reason the book prints
    holds(unspent_works.check(quiet=True)[0], 'Named works do not add up')
    data['unspentWorks'] = unspent_works.block()
    import this_government  # promises of August 2026, the latest report on each, and the school heads a year later
    holds(this_government.check(quiet=True)[0], 'Promises do not hold together')
    data['thisGovernment'] = this_government.block()
    import two_records  # pairs of public records on one subject, those that agree included
    holds(two_records.check(quiet=True)[0], 'The paired records do not hold together')
    data['twoRecords'] = two_records.block()
    import periods  # who held office, and the same money lines for each Assembly term
    holds(periods.check(quiet=True)[0], 'Period data does not hold together')
    data['periods'] = periods.block()
    import village  # your village and the Chief Minister's page: parts add up, both languages show the same figures
    holds(village.check(quiet=True)[0], 'Village data does not hold together')
    districts, seats, officers = data['districts'], data['assembly'], data['officers']
    district_ids = ids(districts)
    must(len(district_ids) == 38 and ids(data['district-map']['areas']) == district_ids, 'District map mismatch')
    must(len(seats) == 234 and {r['constituencyNo'] for r in seats} == set(range(1, 235)), 'Assembly seat mismatch')
    district_names = {r['name'] for r in districts}
    must(all(r.get('district') in district_names for r in seats), 'Assembly district mismatch')
    ids(officers)
    for r in officers:
        must(r.get('name') and r.get('asOf') and r.get('sources'), r['id'])
        for source in r['sources']:
            u = urlsplit(source.get('url', ''))
            must(u.scheme == 'https' and u.hostname and source.get('title') and source.get('locator'), r['id'])
    js='\n'.join(p.read_text() for p in [ROOT/'src'/n for n in ('i18n.js','agent.js','ask.js','geography.js','departments.js','viz.js','budget.js','decide.js','people.js','periods.js','records.js','front.js','app.js')] if p.exists())
    holds(markup(data)[:10], 'A data file holds HTML. Write plain words')
    (DIST/'data'/'release.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    alerts = subprocess.run(['node', str(ROOT/'scripts'/'query.cjs'), '--alerts'], check=True, capture_output=True, text=True)
    (DIST/'data'/'alerts.json').write_text(alerts.stdout)
    parts={'/*__CSS__*/':(ROOT/'src/style.css').read_text(),'__DATA__':json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'),'/*__JS__*/':js}
    page=re.sub(r'/\*__CSS__\*/|__DATA__|/\*__JS__\*/',lambda m:parts[m[0]],(ROOT/'src/layout.html').read_text())  # one pass, so data can never pull in code
    (DIST/'index.html').write_text(page)
    import sitegen as site_builder  # multi-page site for crawlers and agents: dist/site/
    site_builder.build()
    print(f'Built {len(finance["metrics"])} fiscal measures, {len(schemes)} schemes, {len(sectors)} sectors and {len(works)} editorial cases.')
if __name__=='__main__': main()
