"""Baseline: a body's posts are guessed from every other body of the same kind (office, public company, board...).

Value: median. Range: 10th to 90th percentile. Exists so new models have two simple scores to beat.
"""
import statistics

MODEL = {
    'id': 'kind-median',
    'version': '1',
    'metric': 'posts',
    'description': 'Median posts of all bodies of the same kind; 10th-90th percentile range. Naive baseline.',
}


def estimate(view, targets):
    nodes = view['nodes']
    by_kind = {}
    for o in view['observations']:
        if o['metric'] == 'posts' and o['method'] == 'reported' and isinstance(o['value'], (int, float)):
            by_kind.setdefault(nodes.get(o['node'], {}).get('kind'), []).append(o['value'])
    out = {}
    for nid in targets:
        xs = sorted(by_kind.get(nodes.get(nid, {}).get('kind'), []))
        if len(xs) >= 3:
            d = statistics.quantiles(xs, n=10, method='inclusive')
            out[nid] = {'value': round(statistics.median(xs)), 'low': round(d[0]), 'high': round(d[-1])}
    return out
