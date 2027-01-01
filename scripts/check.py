#!/usr/bin/env python3
"""Run the project's checks and say in one line each what passed and what did not.

  python3 scripts/check.py --fast   the data only: every figure adds up. It changes no file.
  python3 scripts/check.py          the data, the estimate models, the build and every test. The build writes dist/.
Needs Python 3.12 or newer. The full run also needs Node 22 or newer. Nothing goes online."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = [
    ('Expert readings are well formed', 'readings.py check'),
    ('Evidence records are well formed', 'evidence.py validate'),
    ('Department list and figures', 'registry.py validate'),
    ('Budget books', 'budget_books.py check'),
    ('Audited accounts', 'finance_accounts.py check'),
    ('Debt and guarantees', 'liabilities.py check'),
    ('Money not spent, by department', 'appropriation.py check'),
    ('Fiscal rules table', 'fiscal_rules.py check'),
    ('What happened after each audit', 'audit_followup.py check'),
    ('Earlier audit reports', 'audit_history.py check'),
    ('Monthly accounts', 'monthly_accounts.py check'),
    ('Photographs and portfolios', 'people.py check'),
    ('What this government announced', 'this_government.py check'),
    ('Two records side by side', 'two_records.py check'),
    ('Works whose money went back', 'unspent_works.py check'),
    ('Village pages data', 'village.py'),
]
REST = [
    ('Estimate models', 'models.py score'),
    ('Build the site', 'build.py'),
    ('Python tests', '-m unittest discover -s tests'),
    ('Assistant tests', 'node tests/test_agent.js'),
    ('Assistant questions', 'node scripts/assistant_eval.cjs'),
    ('Departments page', 'node tests/test_departments.js'),
    ('Answers service', 'node tests/test_answers.js'),
]


def missing(fast, version=sys.version_info, node=shutil.which('node')):
    """Why the checks cannot start on this computer, or nothing."""
    if tuple(version[:2]) < (3, 12):
        return 'This needs Python 3.12 or newer. You have %d.%d. Get it from python.org, then run: python3.12 scripts/check.py' % tuple(version[:2])
    if not fast:
        if not node:
            return 'The full check needs Node 22 or newer, and it is not installed. Get it from nodejs.org, or run the data checks only: python3 scripts/check.py --fast'
        said = subprocess.run([node, '--version'], capture_output=True, text=True).stdout.strip()
        if not said.startswith('v') or int(said[1:].split('.')[0]) < 22:
            return 'The full check needs Node 22 or newer. You have %s.' % (said or 'an unknown version')
    return ''


def command(step):
    words = step.split()
    if words[0] == 'node':
        return words
    return [sys.executable] + (words if words[0] == '-m' else ['scripts/' + words[0]] + words[1:])


def run(steps, root=ROOT, seconds=1800):
    failed = []
    for name, step in steps:
        try:
            p = subprocess.run(command(step), cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds)
            code, said = p.returncode, p.stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:
            code, said = 1, 'stopped after %d minutes' % (seconds // 60)
        print(('ok    ' if code == 0 else 'FAIL  ') + name, flush=True)
        if code:
            failed.append(name)
            for line in [x for x in said.splitlines() if x.strip()][-12:]:
                print('        ' + line[:300])
            print('      Run it alone: ' + ' '.join(['python3' if w == sys.executable else w for w in command(step)]), flush=True)
    print('\nAll %d checks passed.' % len(steps) if not failed else '\n%d of %d checks failed: %s' % (len(failed), len(steps), '; '.join(failed)))
    return 1 if failed else 0


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--fast', action='store_true', help='data checks only')
    fast = a.parse_args().fast
    why = missing(fast)
    if why:
        sys.exit(why)
    sys.exit(run(DATA if fast else DATA + REST))
