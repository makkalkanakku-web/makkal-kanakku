"""Baseline: this year's posts equal last year's. Range: plus or minus 10%.

The simplest forecast. Any model that uses history should beat it. Bodies with no earlier figure get no estimate.
"""

MODEL = {
    'id': 'carry-forward',
    'version': '1',
    'metric': 'posts',
    'description': "Last reported posts for the same body; +/-10% range. Naive forecast baseline.",
}


def estimate(view, targets):
    last = {}
    for o in view['observations']:
        if o['metric'] == 'posts' and o['method'] == 'reported' and isinstance(o['value'], (int, float)):
            k = o['node']
            if k not in last or str(o['period']) >= last[k][0]:
                last[k] = (str(o['period']), o['value'])
    return {n: {'value': last[n][1], 'low': round(last[n][1] * 0.9), 'high': round(last[n][1] * 1.1)}
            for n in targets if n in last}
