# How this project works

This page shows how a number travels from an official paper to a web page. Read it before you move or rename a file.

There is no server and no database. The website is a folder of plain files. One command makes all of it.

## The path of a number

```
official paper (PDF or web page, not kept here)
      |  a reader script reads it, or a person types it in with its page
      v
data file (data/)
      |  scripts/build.py checks every file; if a total is wrong, it stops
      v
dist/data/release.json   (all the data in one file)
      |
      +--> dist/index.html          one page that holds everything
      |        |  scripts/sitegen.py and prerender.cjs draw each page
      |        v
      |    dist/site/               the website, in English and Tamil
      |
data/village/ --> scripts/village.py --> dist/site/village, cm, now, works, rupee
```

`dist/site/` is what gets published. Git does not track it.

The papers are not in this repository. They are large, and each publisher has its own rules. You do not need them to build the site or run the tests. You need them only to read a new edition.

## Two kinds of data file

**Reader-made.** A script read the paper and wrote the file. Do not edit it by hand. The next run would wipe out your change. If the paper is right and we are wrong, fix the reader. If you cannot run it, open an issue with the page number.

**Hand-kept.** No script writes it. Open the source, change the file, and update the page and the date.

## How to correct a figure

| What is wrong | Where to change it | Kind | Then run |
|---|---|---|---|
| Posts, bodies or spending of a department | Add a line to `data/registry/observations/<department>.jsonl`. Never edit an old line | Add only | `python3 scripts/registry.py validate` |
| Budget books 2025-26 | `scripts/budget_books.py` | Reader-made | `python3 scripts/budget_books.py check` |
| Audited accounts | `scripts/finance_accounts.py` | Reader-made | same script, `check` |
| Debt and guarantees | `scripts/liabilities.py` | Reader-made | same script, `check` |
| Spending against each grant | `scripts/appropriation.py` | Reader-made | same script, `check` |
| Fiscal rules | `scripts/fiscal_rules.py` | Reader-made | same script, `check` |
| The auditor's open items | `scripts/audit_followup.py`, `scripts/audit_history.py` | Reader-made | same script, `check` |
| Monthly accounts since 2010 | `scripts/monthly_accounts.py` | Reader-made | same script, `check` |
| This year's monthly page | `dist/data/finance.json` | Hand-kept. `fiscal_feed.py` prints the values from the PDF | the build |
| This year's plan, from the budget speech | `data/accounts/plan-2026-27.json` | Hand-kept | `python3 scripts/village.py check` |
| Promises and later reports | `data/accounts/this-government.json` | Hand-kept | `python3 scripts/this_government.py check` |
| Named works with money taken back | `data/accounts/unspent-works.json` | Hand-kept | `python3 scripts/unspent_works.py check` |
| Two records compared | `data/accounts/two-records.json` | Hand-kept | `python3 scripts/two_records.py check` |
| Ministers, members, officers, districts | the file in `dist/data/` | Hand-kept | `python3 scripts/people.py check`, then the build |
| Schemes, sectors, cases, audit flags | the file in `dist/data/` | Hand-kept | the build |
| Homes with a tap | `data/village/places/<code>.json` | Read once by `village_fetch.py`, then shaped by hand | `python3 scripts/village.py check` |
| Decisions for the Chief Minister | `data/village/village.json` | Hand-kept | `python3 scripts/village.py check` |
| Photos | `data/people/photos.json` and `src/people/` | Hand-kept | `python3 scripts/people.py check` |
| Tamil on most pages | a part in `data/i18n/ta/` | Hand-kept | `python3 scripts/i18n.py join ta` |
| Tamil on village and Chief Minister pages | `data/village/ta.json` | Hand-kept, no join | `python3 scripts/village.py check` |

Always finish with the build, then the tests.

If you add or change a post count, one test may fail. It holds the printed totals from the book. Do not change the test just to make it pass. Say in your pull request which printed total you checked.

## Every data file

Money is in crore rupees unless the file says otherwise. "Shape" shows the main parts.

### data/accounts/

| File | Source | Shape | Script | Pages |
|---|---|---|---|---|
| `finance-accounts.json` | CAG Finance Accounts, Volume II, 7 books | `books[]`: year, link, sha256, heads with page | `finance_accounts.py` | `/moneymap/history/`, budget checks |
| `liabilities.json` | CAG Finance Accounts, Volume I | `books[]`: opening, receipts, repayments, closing, page | `liabilities.py` | `/moneymap/debt/`, `/decide/` |
| `appropriation-2024-25.json` | CAG Appropriation Accounts 2024-25 | `grants[]`: voted and charged lines, page | `appropriation.py` | `/moneymap/grants/`, `/decide/`, front page |
| `fiscal-rules.json` | CAG State Finances Audit Report 2024-25 | tables by year, page | `fiscal_rules.py` | `/moneymap/rules/`, `/decide/` |
| `audit-followup.json` | Same report, and 2023-24 | one block for each list: rows, page | `audit_followup.py` | `/moneymap/followup/`, `/decide/`, ministers, front page |
| `audit-history.json` | Audit reports from 2019-20 | `years`, `breaks` (where counting changed) | `audit_history.py` | `/moneymap/followup/` |
| `monthly-accounts.json` | CAG monthly reports since April 2010 | `series`, `reports[]`, `revisions[]` | `monthly_accounts.py` | `/moneymap/monthly/`, `/periods/`, `/decide/`, front page |
| `plan-2026-27.json` | Budget speech, 5 August 2026 | named amounts, `pages` | checked by `village.py` | checks the amounts on `/now/` |
| `this-government.json` | Budget speech and demand book 43 | `promises[]`: amount, quotes, later report | `this_government.py` | front page, `/decide/`, `/records/` |
| `two-records.json` | Six public records | `sources`, `water`, `gas`, `roads` | `two_records.py` | `/records/` |
| `unspent-works.json` | Appropriation Accounts 2024-25 | `works[]`: grant, page, lines, reason | `unspent_works.py` | front page, `/earlier/`, `/decide/` |

### data/budget/2025-26/ and data/coverage/

| File | Source | Shape | Script | Pages |
|---|---|---|---|---|
| `receipts.json` | Publication 60 | `heads[]`: code, name, page, 4 columns | `budget_books.py` | `/moneymap/` |
| `demands.json` | Publication 63 | `demands[]`: number, name, heads, page | `budget_books.py` | `/moneymap/<number>/`, ministers |
| `borrowing.json` | Budget books, see `source` in the file | `lines[]`, 4 columns | `budget_books.py` | `/moneymap/` |
| `totals.json` | Publication 62 | printed totals, used to check | `budget_books.py` | `/moneymap/` |
| `sources.json` | The three books | link, sha256, period | `budget_books.py` | source links |
| `coverage/channels.json` | Our own list of money routes | `channels[]`: side, status, note | `money_map.py` | `/moneymap/` |

### data/registry/

| File | Source | Shape | Script | Pages |
|---|---|---|---|---|
| `departments/*.json` (44) | Demand books, department pages | `nodes[]`: id, name, kind, sources | `registry.py` | `/departments/` |
| `observations/*.jsonl` (40) | Mostly Budget Memorandum, Appendix XV | one line: node, metric, value, period, source, page, method, status, by, at | `registry.py` | `/departments/`, `api/posts.csv` |
| `sources.json` | 88 papers | id, title, publisher, url, period, confidence | `registry.py` | source links |
| `paylevels.json` | Empty today | `levels[]` | `registry.py` | none |

### data/people/, data/village/ and words

| File | Source | Shape | Script | Pages |
|---|---|---|---|---|
| `people/photos.json` | Wikimedia Commons | `photos[]`: file, licence, author, hash | `people.py` | `/assembly/`, `/ministers/` |
| `people/portfolios.json` | Gazette order of 30 May 2026 | `ministers[]`, budget lines | `people.py` | `/ministers/` |
| `people/chief-ministers.json` | See `source` in the file | `terms[]`, `events[]` | `periods.py` | `/periods/` |
| `village/places/*.json` (37) | Jal Jeevan Mission table J5 | `blocks`, `places[]`; a part is [hamlet, homes, taps, Tamil name] | `village.py` | `/village/` |
| `village/village.json` | Orders and accounts named inside | `decisions`, `now`, `works`, `rupee`, `drought` | `village.py` | `/cm/`, `/now/`, `/works/`, `/rupee/`, `/village/` |
| `village/ta.json` | Our translation | English sentence: Tamil sentence | `village.py` | the same pages, in Tamil |
| `i18n/ta/*.json` (16) | Our translation | `names`, `strings` | `i18n.py` | all other Tamil pages |
| `i18n/ta.json` | Joined from the parts. Do not edit | `names`, `strings` | `i18n.py join` | all other Tamil pages |
| `i18n/GLOSSARY.ta.md` | Our word list | table | for people | none |

### Other folders in data/

| File | What it is | Script |
|---|---|---|
| `site.json` | Web address and data licence | `sitegen.py` |
| `assistant/aliases.json` | Words the question box knows | `build.py`, `src/ask.js` |
| `assistant/eval.jsonl`, `baseline.json` | Test questions, and those that must keep passing | `assistant_eval.cjs` |
| `scenes/scenes.json` | How the AI drawings were made | `tests/test_languages.py` |
| `readings/` | Expert readings. Empty today | `readings.py` |
| `evidence/pending/`, `evidence/verified/` | Public evidence cases. Empty today | `evidence.py` |

### dist/data/: two kinds in one folder

**Made by the build. Do not edit:** `alerts`, `budget`, `community-evidence`, `departments`, `monthly-accounts`, `release`.

**Kept by hand. The build does not overwrite these:**

| File | Source | Shape | Pages |
|---|---|---|---|
| `finance.json` | CAG monthly report, September 2026 | `metrics[]`, `months[]`, `source` | `/finances/`, `/decide/` |
| `detection.json` | CAG reports | `flags[]`, `grantHealth[]`, `chain` | `/exceptions/`, `/obligations/`, `/moneytrail/` |
| `schemes.json` (12) | Named in each row | list: stage, period, sources | `/welfare/` |
| `sectors.json` (29) | Named in each row | list: metric, value, period, sources | `/sectors/` |
| `work.json` (5), `welfare-local.json` (3) | Named in each row | list: claim, events, gaps, sources | `/casebook/` |
| `context.json` | Reference links | `sources[]` | `/sources/`, `/method/` |
| `assembly.json` (234) | Roster, second-hand copy | list: seat, name, party, date | `/assembly/` |
| `ministers.json` (35) | Named in each row | list: name, portfolio, date | `/ministers/` |
| `officers.json` (271) | Civil lists | list: post, service, date | `/officers/` |
| `districts.json` (38) | District websites | list: collector, police, date | `/geography/` |
| `district-map.json` | geoBoundaries, ODbL 1.0 | `areas[]`: shapes | `/geography/` |
| `service-directories.json` (3) | Links to official lists | list: name, link | `/officers/` |


## Every script

| Script | What it does | Run by |
|---|---|---|
| `build.py` | Checks everything, joins the data, starts the site | you |
| `sitegen.py` | Writes `dist/site/`, the data API, the sitemap | build |
| `prerender.cjs` | Draws the main pages without a browser | sitegen |
| `village.py` | Checks and draws village and Chief Minister pages. Also writes `service/villages.json` | sitegen |
| `money_map.py` | Makes `budget.json` from the budget and account files | build |
| `accounts_history.py` | Works out the history block from audited accounts | money_map |
| `registry.py` | Checks and joins department data. `coverage` lists gaps. `watch` looks for new editions | build, you |
| `budget_books.py`, `finance_accounts.py`, `liabilities.py`, `appropriation.py`, `fiscal_rules.py`, `audit_followup.py`, `audit_history.py`, `monthly_accounts.py` | Readers. `extract` needs the PDF and `pdftotext`. `check` needs neither | build runs the checks |
| `this_government.py`, `two_records.py`, `unspent_works.py` | Check hand-kept files. `verify` compares them with the PDF | build runs the checks |
| `people.py`, `periods.py` | Check photos, portfolios and terms of office | build |
| `fiscal_feed.py` | Reads one monthly PDF and prints its values. Changes nothing | you |
| `village_fetch.py` | Reads one district's tap table, slowly. Stops if refused | you, by hand |
| `i18n.py` | Finds, joins and checks translations | you |
| `evidence.py` | Checks and exports evidence cases | build, you |
| `intake.py` | Optional local form for evidence cases | you |
| `readings.py` | Checks expert readings | you, CI later |
| `models.py` | Scores the estimate models in `models/`. Nothing goes on the site | you, CI later |
| `pr_guard.py` | First look at a change. Never approves | CI later |
| `query.cjs` | Ask a question from the command line. Also makes `alerts.json` | build, you |
| `assistant_eval.cjs` | Tests the question box | you, CI later |

## The page code

`src/` is plain JavaScript and CSS. `build.py` joins 13 files in a fixed order, so **a new file in `src/` does nothing until you add its name to that list.**

| File | Pages |
|---|---|
| `app.js` | Router, state accounts, schemes, sectors, cases, sources, method, flags |
| `front.js` | Front page, earlier years |
| `budget.js` | Money map and its sub-pages |
| `decide.js` | Decision screen |
| `departments.js`, `people.js`, `periods.js`, `records.js`, `geography.js` | The pages in their names. `geography.js` also holds officers, ask and alerts |
| `ask.js`, `agent.js` | The question box |
| `i18n.js` | Swaps English sentences for Tamil |
| `viz.js` | Extra charts. Every figure is also on the page as text |
| `village/` | Village and Chief Minister pages, a separate small app |

The question box does not use a language model. It matches words to a list and gives a stored figure with its source.

## Which pictures and words are ours

Our own sums, headings, questions, suggested orders, drawings and translations are listed in [SOURCES.md](../SOURCES.md#added-by-this-project). Everything else names its source.

## Adding another state

Make a new repository from this one. Do not add a second state here: the free hosting plan allows 20,000 files and this site has about 13,800, and each state prints its books differently.

## Things that break quietly

1. A two-letter JSON file in `data/i18n/` or `data/village/` becomes a language on the site.
2. In `data/i18n/ta/`, files that start with `0` hold names. The rest hold sentences.
3. The year `2025-26` is written into four scripts: `budget_books`, `money_map`, `finance_accounts` and `accounts_history`. A new budget year means changing them.
4. `village.py` stops the build when a newer monthly report is loaded. This is on purpose. Someone must read two decisions again.
5. `pr_guard.py` chooses who must approve a change by its folder name. If you move a folder, change its list too.
6. Some tests read the last build. Build first, then test.
