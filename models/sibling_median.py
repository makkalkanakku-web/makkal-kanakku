"""Baseline: a body's posts are guessed from its siblings (same parent). Built to be beaten.

Value: median of the siblings' reported posts. Range: their lower and upper quartile.
Fewer than 3 siblings with data: fall back to all bodies of the same kind; fewer than 3 of those: no estimate.
"""
import statistics

MODEL = {
    'id': 'sibling-median',
    'version': '1',
    'metric': 'posts',
    'description': 'Median posts of sibling bodies (same parent); quartile range. Naive baseline.',
}


def _band(xs):
    q1, q2, q3 = statistics.quantiles(sorted(xs), n=4, method='inclusive')
    return q2, q1, q3


def estimate(view, targets):
    nodes = view['nodes']
    posts = {o['node']: o['value'] for o in view['observations']
             if o['metric'] == 'posts' and o['method'] == 'reported' and isinstance(o['value'], (int, float))}
    out = {}
    for nid in targets:
        me = nodes.get(nid, {})
        sib = [v for n, v in posts.items() if n != nid and nodes.get(n, {}).get('parent') == me.get('parent')]
        if len(sib) < 3:
            sib = [v for n, v in posts.items() if n != nid and nodes.get(n, {}).get('kind') == me.get('kind')]
        if len(sib) >= 3:
            value, low, high = _band(sib)
            out[nid] = {'value': round(value), 'low': round(low), 'high': round(high)}
    return out
