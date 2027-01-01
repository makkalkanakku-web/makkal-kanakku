# Estimate models: how to contribute one

Models fill gaps, for example the posts of an office that no published table lists. They never replace a printed figure,
and nothing they produce reaches the public site until the owner decides how estimates are shown.

## The contract

A model is one Python file in `models/`, using the standard library only:

```python
MODEL = {'id': 'my-model', 'version': '1', 'metric': 'posts', 'description': 'One line: what it does.'}

def estimate(view, targets):
    # view['nodes']        {node_id: {name, kind, parent, hodCode}}
    # view['observations'] reported and computed figures (never estimates), with the targets' own values hidden
    # targets              node ids to estimate
    return {node_id: {'value': 120, 'low': 80, 'high': 170}}
```

The harness (`scripts/models.py`) enforces these rules:

1. **A range every time.** `0 <= low <= value <= high`, all finite numbers.
2. **Only what was asked.** Estimating a node outside `targets` fails.
3. **Deterministic.** The model runs twice on the same input, each time in a new process, and must give the same output. Seed any randomness.
4. **On its own.** The model runs in a separate process, with no settings or keys, and gets only `view` and `targets`. It has
   60 seconds and may answer with at most 2 MB. What it prints is thrown away. See "What the separate process stops" below.
5. **Never sees other estimates.** Models learn only from reported and computed figures.
6. **`MODEL` is plain text values**, all four of them text. They are read without running the file.
7. **Bump `version`** whenever the output changes, so scores stay comparable.

## What the separate process stops, and what it does not

A model is a program written by someone else. **A person reads every line before it runs anywhere.**

| Where | What happens |
|---|---|
| A Mac with Apple's `sandbox-exec` | A closed box: everything is refused except what Python needs to start. In our tests the model could not read the project, the home folder or temporary folders, write a file, open a connection or start another program. Tested on one Mac with Python 3.12 and 3.14. |
| Linux, and a Mac where the box does not start | **No closed box.** The model has no keys and a time limit, but it could read files and go online. So only the project's own three models run. Any other model is refused, also an edited copy of ours. |

On a computer with nothing private on it, a person who has read the file can add `--i-read-this-code`. The plan for the automatic check on
GitHub does this too, on a machine that holds no key and is thrown away after. That plan has never been run.

Still open:

- Apple calls `sandbox-exec` outdated and may remove it. If it stops working, outside models are refused again.
- In the box a model can still read Python's own files and some of the Mac's system files. Memory is limited on Linux only.
- **A perfect score proves nothing by itself.** The answers are public, so a model can carry them inside its own code. Look for long
  lists of numbers in the file, and score it again on an edition published after the model arrived.
- When one of our own models is edited, its fingerprint in `scripts/models.py` must be updated too, by the person who read the change.

## Scoring

```sh
python3 scripts/models.py list
python3 scripts/models.py score            # every model; add --model ID for one
python3 scripts/models.py run --model ID   # estimates for current gaps, printed only
```

`score` runs 5-fold holdout. The reported figures are split into five groups by a fixed hash of the node id. Each group
is hidden in turn and the model estimates it from everything else. The output always shows how many figures were scored.

| Field | Meaning |
|---|---|
| `truthValues` | Reported figures available to score against. Low n means a weak score. |
| `predicted` | How many of them the model estimated |
| `medianAbsPctError` | Typical miss, as a percentage of the true figure (lower is better) |
| `within10Pct` | Share of estimates within 10% of the truth |
| `intervalCoverage` | Share of true figures inside `low`–`high`. An honest 50% range should cover about 50%. |
| `medianIntervalWidthPct` | How wide the ranges are. A huge range always "covers" but tells nobody anything. |

A new model is worth merging when it beats the baselines on error **and** keeps coverage honest at a useful width.

## Baselines (26 Nov 2026, posts as on 31 Dec 2023 and 31 Dec 2024)

`score` runs two tests. **Holdout**: hide a fifth of the bodies (both years) and guess them from the other bodies.
**Forecast**: hide the newest year (31 Dec 2024, 257 figures) and predict it from the older one.

| Model | Test | Scored | Typical miss | Within 10% | Range covers truth | Range width |
|---|---|---|---|---|---|---|
| `carry-forward@1` | forecast | 254 | 0.0% | 90.9% | 91.7% | 20% |
| `kind-median@1` | holdout | 254 | 91.5% | 6.7% | 78.0% | 1,981% |
| `kind-median@1` | forecast | 252 | 92.2% | 7.5% | 79.8% | 1,357% |
| `sibling-median@1` | holdout | 256 | 97.3% | 5.1% | 39.8% | 342% |
| `sibling-median@1` | forecast | 256 | 97.5% | 3.9% | 37.1% | 370% |

`carry-forward` makes no holdout guesses by design: it only repeats a body's own earlier figure.

**The bar to beat: bodies whose figure changed** (`changedOnly` in the forecast output, 103 bodies):

| Model | Typical miss | Within 10% | Range covers truth |
|---|---|---|---|
| `carry-forward@1` | 4.0% | 77.7% | 79.6% |
| `kind-median@1` | 95.0% | 4.9% | 79.4% |
| `sibling-median@1` | 97.5% | 2.9% | 32.0% |

**What this shows.** 151 of the 254 bodies present in both editions printed exactly the same post count, so the 0.0%
typical miss for `carry-forward` says the table mostly repeats itself; it is not a measure of accuracy. The real
problems are the 103 bodies that changed, and bodies with no history. Largest changes: Electricity Board −4,018;
TNSTC Coimbatore −1,451, Kumbakonam −979, Villupuram −863, Tirunelveli −568, Madurai −513, Salem −399; MTC Chennai −746;
SETC +433; Land Administration +2,420; Arasu Cable TV +968. A forecasting model is worth merging only if it beats
`carry-forward` on `changedOnly`. Identical figures may also mean a department re-sent last year's return; the book
does not say.

Scope: these tests measure post counts in one published table. They say nothing about pay, or about how many posts
are actually filled.

## What limits accuracy today

- **Ground truth is thin.** Only `posts` has enough reported figures (511 across two years) to score. Working posts, headcount and
  employee cost have 2 to 4 each, too few for any accuracy claim.
- **Two periods only.** 31 Dec 2023 and 31 Dec 2024, both from Budget Memorandum Appendix XV. Each earlier edition
  added (Publication No. 64 of past years) makes forecast scores more reliable.
- **Leakage to watch.** A hidden node's other metrics (for example `sanctioned_posts`) stay visible. A model that copies
  them is not predicting anything.
- **Small cells.** On a body with fewer than 10 stated posts, every pay figure (salary, wages, DA, cost per post) and
  any pay comparison is hidden on the site, because it could reveal one person's pay. A small body with no stated count
  is hidden too; only large kinds (departments, public companies, boards) are shown without a count. The raw line still
  sits in the repository, so `registry.py validate` warns and reviewers must refuse it. The threshold of 10 is a
  placeholder for legal review.
