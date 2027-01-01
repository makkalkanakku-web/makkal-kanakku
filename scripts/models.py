#!/usr/bin/env python3
"""Estimate models: list, score against held-out reported figures, run on gaps.

A model is one file in models/ (see docs/MODELS.md). It never writes to the registry. Its output is a set of
estimates with a low-high range, which this harness checks, scores and prints. Publishing estimates on the site is an
owner decision and is not done here.

  python3 scripts/models.py list
  python3 scripts/models.py score [--model ID] [--folds 5]
  python3 scripts/models.py run --model ID          # estimates for nodes that have no reported value yet
A model's code never runs inside this program. It runs in a separate process: see docs/MODELS.md for what that does and
does not stop. Standard library only.
"""
import argparse
import ast
import functools
import hashlib
import json
import os
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry as R  # noqa: E402

ROOT = R.ROOT
MODELS = ROOT / 'models'


class ContractError(ValueError):
    pass


# The project's own models, by content. An edited copy is no longer one of them: read it, then update the line here.
OWN = {
    'carry_forward.py': '76f7b68d0d0d17dfa106f18be18ae1748c05a810cb36823bdbc660bc96ffa272',
    'kind_median.py': 'ff59b3063d9a3dccb2858feee5f9c2c836768f8de30ae4d15a716218e22118e9',
    'sibling_median.py': '0106c43765b0a4177a49b3d2dcb2cf3b93b4f512934e94c4277532fbb6fe7e3d',
}
PYTHON = os.path.realpath(sys.executable)
SOURCE_LIMIT, ANSWER_LIMIT, SECONDS = 200_000, 2_000_000, 60

# Runs inside the separate process. It gets text in and gives text back, and has no other way out that we leave open.
CHILD = """
import json, os, resource, sys
out = os.fdopen(os.dup(1), 'w')
os.dup2(2, 1)  # anything the model prints is thrown away
job = json.load(sys.stdin)
limits = [('RLIMIT_CPU', 30), ('RLIMIT_FSIZE', 0)] + ([('RLIMIT_AS', 2 << 30)] if sys.platform == 'linux' else [])
for name, most in limits:
    resource.setrlimit(getattr(resource, name), (most, most))
try:
    space = {'__name__': 'model'}
    exec(compile(job['source'], 'model', 'exec'), space)
    text = json.dumps({'answer': space['estimate'](job['view'], job['targets'])})
except BaseException as e:
    text = json.dumps({'error': (type(e).__name__ + ': ' + str(e))[:300]})
out.write(text)
out.close()
"""


def load_models(folder=MODELS, only=None):
    """Read each file's MODEL lines as text. Nothing in the file runs here."""
    out = {}
    for p in sorted(folder.glob('*.py')):
        if p.name.startswith(('_', '.')):
            continue
        try:
            mod = read_model(p)
        except ContractError:
            if only:  # a broken neighbour must not stop the model that was asked for
                continue
            raise
        mid = mod.MODEL['id']
        if only and mid != only:
            continue
        if mid in out:
            raise ContractError(f'models/{p.name}: duplicate model id {mid}')
        out[mid] = mod
    if only and only not in out:
        raise ContractError(f'no readable model with the id {only}')
    return out


def read_model(p):
    if p.is_symlink() or p.stat().st_size > SOURCE_LIMIT:
        raise ContractError(f'models/{p.name}: must be a real file under {SOURCE_LIMIT:,} bytes')
    raw, meta, ready = p.read_bytes(), None, False
    try:
        source = raw.decode('utf-8')
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and [getattr(t, 'id', None) for t in node.targets] == ['MODEL']:
                meta = ast.literal_eval(node.value)
            ready = ready or isinstance(node, ast.FunctionDef) and node.name == 'estimate'
    except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError) as e:
        raise ContractError(f'models/{p.name}: cannot be read ({type(e).__name__}). MODEL must be plain text values')
    if not (isinstance(meta, dict) and ready):
        raise ContractError(f'models/{p.name}: needs a MODEL dict and an estimate(view, targets) function')
    for k in ('id', 'version', 'metric', 'description'):
        if not (isinstance(meta.get(k), str) and meta[k] and meta[k].isprintable()):
            raise ContractError(f'models/{p.name}: MODEL needs "{k}" as one line of text')
    if meta['metric'] not in R.METRICS:
        raise ContractError(f'models/{p.name}: unknown metric {meta["metric"]}')
    return types.SimpleNamespace(MODEL=meta, source=source, own=OWN.get(p.name) == hashlib.sha256(raw).hexdigest())


def make_view(nodes, obs, hide=frozenset(), metric=None):
    """What a model may see: the tree, plus every observation except the hidden (node, metric) targets.
    Estimated values are never shown, so one model cannot learn from another model's guesses."""
    tree = {nid: {k: n.get(k) for k in ('name', 'kind', 'parent', 'hodCode')} for nid, n in nodes.items()}
    seen = [R.clean(o) for o in obs
            if o['method'] != 'estimated' and not (o['metric'] == metric and o['node'] in hide)]
    return {'nodes': tree, 'observations': seen}


def box():
    """The Mac's own sandbox: everything is refused except what Python needs to start."""
    home = os.path.realpath(sys.base_prefix)
    q = json.dumps
    above = ' '.join(f'(literal {q(str(d))})' for d in Path(home).parents)
    return ['/usr/bin/sandbox-exec', '-p', f"""(version 1)(deny default)(allow sysctl-read)
(allow process-exec (literal {q(PYTHON)}) (subpath {q(home)}))
(allow file-read-metadata {above} (literal "/usr") (literal "/System"))
(allow file-read* (literal "/") (subpath {q(home)}) (subpath "/usr/lib") (subpath "/System/Library") (literal "/dev/null") (literal "/dev/urandom"))"""]


@functools.cache
def box_works():
    """Tried, not guessed: False on Linux, and on a Mac where the sandbox does not start."""
    if not os.path.exists('/usr/bin/sandbox-exec'):
        return False
    try:
        return subprocess.run([*box(), PYTHON, '-I', '-S', '-c', 'print(1)'], env={}, cwd='/', capture_output=True, timeout=30).stdout == b'1\n'
    except (OSError, subprocess.TimeoutExpired):
        return False


def ask(mod, view, targets, seconds=SECONDS):
    """Run the model's text in a separate process and return its answer. It gets no settings or keys from this one."""
    env = {k: os.environ[k] for k in ('LD_LIBRARY_PATH',) if k in os.environ}  # some Linux builds of Python need it to start
    with tempfile.TemporaryFile() as job:
        job.write(json.dumps({'source': mod.source, 'view': view, 'targets': list(targets)}).encode())
        job.seek(0)
        child = subprocess.Popen([*(box() if box_works() else []), PYTHON, '-I', '-S', '-c', CHILD], stdin=job,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, cwd='/', start_new_session=True)
        late = threading.Event()

        def stop():
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass

        def too_late():
            late.set()
            stop()
        timer = threading.Timer(seconds, too_late)
        timer.start()
        try:
            text = child.stdout.read(ANSWER_LIMIT + 1)
        finally:
            timer.cancel()
            stop()
            child.stdout.close()
            child.wait()
    mid = mod.MODEL['id']
    if late.is_set():
        raise ContractError(f'{mid}: stopped after {seconds} seconds')
    if len(text) > ANSWER_LIMIT:
        raise ContractError(f'{mid}: the answer is larger than {ANSWER_LIMIT:,} bytes')
    try:
        got = json.loads(text)
        if 'error' not in got:
            return got['answer']
        why = str(got['error'])
    except (ValueError, KeyError, TypeError, RecursionError):
        why = 'it gave no readable answer (it may have used too much time or memory)'
    raise ContractError(f'{mid}: failed. ' + ''.join(c if c.isprintable() else ' ' for c in why)[:300])


def allowed(mod, read_it):
    if not (mod.own or box_works() or read_it):
        raise ContractError(f'{mod.MODEL["id"]}: this is not one of the project\'s own models, and this computer has no closed box to run it in. '
                            'Read every line of the file first. Then add --i-read-this-code, on a computer with nothing private on it.')


def call_model(mod, view, targets):
    """Run a model twice, each time in a new process; check the output contract and that both answers agree."""
    first, second = ask(mod, view, targets), ask(mod, view, targets)
    mid = mod.MODEL['id']
    if not isinstance(first, dict):
        raise ContractError(f'{mid}: estimate() must return a dict of node id -> {{value, low, high}}')
    if json.dumps(first, sort_keys=True, default=str) != json.dumps(second, sort_keys=True, default=str):
        raise ContractError(f'{mid}: output differs between two runs on the same input (must be deterministic)')
    wanted = set(targets)
    for nid, e in first.items():
        if nid not in wanted:
            raise ContractError(f'{mid}: estimated {nid}, which was not asked for')
        if not isinstance(e, dict):
            raise ContractError(f'{mid}: {nid}: each estimate must be a dict')
        vals = [e.get(k) for k in ('value', 'low', 'high')]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e300 for v in vals):
            raise ContractError(f'{mid}: {nid}: value, low and high must all be finite numbers')
        if not (0 <= e['low'] <= e['value'] <= e['high']):
            raise ContractError(f'{mid}: {nid}: needs 0 <= low <= value <= high')
    return first


def fold_of(node_id, folds):
    return int(hashlib.sha256(node_id.encode()).hexdigest(), 16) % folds


def truth_set(obs, metric):
    """Reported (never computed or estimated) values per node for one metric, one per node via registry precedence."""
    vals = R.latest([o for o in obs if o['metric'] == metric and o['method'] == 'reported'])
    return {nid: o['value'] for (nid, m), o in vals.items()
            if m == metric and isinstance(o['value'], (int, float)) and o['value'] > 0}


def score(mod, nodes, obs, folds=5):
    """k-fold holdout: hide each fold's reported values, ask the model for them, compare."""
    metric = mod.MODEL['metric']
    truth = truth_set(obs, metric)
    preds = {}
    for f in range(folds):
        hide = frozenset(n for n in truth if fold_of(n, folds) == f)
        if hide:
            preds.update(call_model(mod, make_view(nodes, obs, hide, metric), sorted(hide)))
    errs, inside, widths = [], 0, []
    for nid, true in truth.items():
        e = preds.get(nid)
        if not e:
            continue
        errs.append(abs(e['value'] - true) / true)
        inside += e['low'] <= true <= e['high']
        widths.append((e['high'] - e['low']) / true)
    n = len(errs)
    return {'model': f'{mod.MODEL["id"]}@{mod.MODEL["version"]}', 'metric': metric, 'folds': folds,
            'truthValues': len(truth), 'predicted': n,
            'medianAbsPctError': round(statistics.median(errs) * 100, 1) if n else None,
            'within10Pct': round(sum(x <= 0.10 for x in errs) / n * 100, 1) if n else None,
            'intervalCoverage': round(inside / n * 100, 1) if n else None,
            'medianIntervalWidthPct': round(statistics.median(widths) * 100, 1) if n else None}


def score_temporal(mod, nodes, obs):
    """Forecast test: hide the newest period of reported figures for the metric, predict it from older periods."""
    metric = mod.MODEL['metric']
    rep = [o for o in obs if o['metric'] == metric and o['method'] == 'reported'
           and isinstance(o['value'], (int, float)) and o['value'] > 0]
    periods = sorted({str(o['period']) for o in rep})
    if len(periods) < 2:
        return {'model': f'{mod.MODEL["id"]}@{mod.MODEL["version"]}', 'metric': metric, 'test': 'forecast',
                'truthValues': 0, 'note': 'needs reported figures from at least two periods'}
    latest_p = periods[-1]
    truth = truth_set([o for o in rep if str(o['period']) == latest_p], metric)
    seen = [o for o in obs if not (o['metric'] == metric and str(o['period']) == latest_p)]
    preds = call_model(mod, make_view(nodes, seen), sorted(truth))
    res = _metrics(truth, preds)
    before = truth_set([o for o in rep if str(o['period']) == periods[-2]], metric)
    changed = {n: v for n, v in truth.items() if n in before and before[n] != v}
    return {'model': f'{mod.MODEL["id"]}@{mod.MODEL["version"]}', 'metric': metric, 'test': 'forecast',
            'trainPeriods': periods[:-1], 'testPeriod': latest_p, 'truthValues': len(truth), **res,
            'changedOnly': {'truthValues': len(changed), **_metrics(changed, preds)}}


def _metrics(truth, preds):
    errs, inside, widths = [], 0, []
    for nid, true in truth.items():
        e = preds.get(nid)
        if not e:
            continue
        errs.append(abs(e['value'] - true) / true)
        inside += e['low'] <= true <= e['high']
        widths.append((e['high'] - e['low']) / true)
    n = len(errs)
    return {'predicted': n,
            'medianAbsPctError': round(statistics.median(errs) * 100, 1) if n else None,
            'within10Pct': round(sum(x <= 0.10 for x in errs) / n * 100, 1) if n else None,
            'intervalCoverage': round(inside / n * 100, 1) if n else None,
            'medianIntervalWidthPct': round(statistics.median(widths) * 100, 1) if n else None}


def gaps(mod, nodes, obs):
    """Nodes of the kinds that carry this metric somewhere, but have no reported value for it themselves."""
    metric = mod.MODEL['metric']
    truth = truth_set(obs, metric)
    kinds = {nodes[n]['kind'] for n in truth if n in nodes} - {'department'}  # department totals are roll-ups
    return sorted(n for n, v in nodes.items() if v['kind'] in kinds and n not in truth)


def load_registry():
    sources, pay, depts, obs = R.load()
    errors, nodes, _ = R.validate(sources, pay, depts, obs)
    if errors:
        raise R.RegistryError(f'{len(errors)} registry validation errors; run scripts/registry.py validate')
    return nodes, obs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    s = sub.add_parser('score'); s.add_argument('--model'); s.add_argument('--folds', type=int, default=5)
    s.add_argument('--test', choices=['holdout', 'forecast', 'both'], default='both')
    r = sub.add_parser('run'); r.add_argument('--model', required=True)
    for x in (s, r):
        x.add_argument('--i-read-this-code', action='store_true', help='run a model from outside although there is no closed box')
    args = ap.parse_args(argv)
    try:
        models = load_models(only=getattr(args, 'model', None))
        if args.cmd == 'list':
            for mid, m in models.items():
                print(f'{mid}@{m.MODEL["version"]:<6} {m.MODEL["metric"]:<18} {m.MODEL["description"]}')
            return 0
        for m in models.values():
            allowed(m, args.i_read_this_code)
        nodes, obs = load_registry()
        if args.cmd == 'score':
            rows = []
            for m in models.values():
                if args.test in ('holdout', 'both'):
                    rows.append({'test': 'holdout', **score(m, nodes, obs, args.folds)})
                if args.test in ('forecast', 'both'):
                    rows.append(score_temporal(m, nodes, obs))
            print(json.dumps(rows, indent=1))
            return 0
        mod = models[args.model]
        targets = gaps(mod, nodes, obs)
        est = call_model(mod, make_view(nodes, obs), targets)
        for nid in sorted(est):
            print(json.dumps({'node': nid, 'metric': mod.MODEL['metric'], **est[nid], 'method': 'estimated',
                              'model': f'{mod.MODEL["id"]}@{mod.MODEL["version"]}', 'status': 'unverified'}))
        print(f'# {len(est)} estimates for {len(targets)} gaps. Not written anywhere; publishing is an owner decision.',
              file=sys.stderr)
        return 0
    except (ContractError, R.RegistryError, KeyError) as e:
        print('ERROR', e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
