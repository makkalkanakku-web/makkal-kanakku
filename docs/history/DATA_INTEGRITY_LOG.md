# Data Integrity Log — Phase 2, SFAR / CAG re-verification

> In this log, "verified" and "confirmed" mean matched by a script or read by AI. No person has signed these off.
>
> 31 December 2026: the three cases in section A now say only "Not confirmed: we have not read the audit page". The older wording is kept below.

> **Old record, November 2026.** Kept so that anyone can see how the first check was done. Figures and files have changed since. For today, see [SOURCES.md](../../SOURCES.md) and [ARCHITECTURE.md](../ARCHITECTURE.md). It mentions internal papers that are not in this repository.

**Date:** 20 November 2026 · **Branch:** `phase2/problem-detection` · **Scope:** all records in
`dist/data/*.json` whose claim, amount or sources cite CAG, a State Finances Audit Report
(SFAR), an audit finding, or a fiscal aggregate that also appears in the Phase 2 research
report. Nothing was deployed and nothing was spent. No figure was invented: where evidence
is missing, the record now shows the gap.

## Sources of truth used

- Phase 2 research report (internal, 2026-11-20).
  Only figures it marks **[verified]** (read from CAG primary sources) were taken at face
  value: the SFAR 2023–24 executive summary (Report No. 2 of 2025) and the SFAR 2022–23
  executive summary. Figures it flags **[index]** (SFAR 2017–18 items, search-index text
  only) and **press-reported** figures (TN MGNREGA social audit 2024–25) were treated as
  *not* verified.
- The research report did **not** verify any SFAR 2024–25. All dashboard citations of an
  SFAR 2024–25 were therefore treated with extra care (see §A).
- Fetch attempt, 20 Nov 2026: `browser.open` on the cited chapter page
  `https://www.digitalreports.cag.gov.in/sfar/tamilnadu/chapter/2` **failed** (upstream
  fetch failed, no HTTP status returned). Per the fetch-failure rule it was not retried
  through another tool or endpoint. Web searches (see §A) were used as a secondary check
  only; absence from a search index is not proof a figure is false, and no verdict below
  claims that.

## Summary counts

| Verdict | Count |
|---|---|
| Items checked (work 5 + welfare-local 3 + schemes 12 + sector observations 29 + finance metrics 31) | **80** |
| Confirmed (finance MKI metrics 31 + sector placeholders still null/gap-labelled 16 + sector `public-finance` matching finance.json 1) | 48 |
| Unverifiable — corrected to state the evidence gap (§A) | **3** |
| Checked — no CAG/SFAR claim present, no action needed | 29 |
| Figures corrected to a *different value* because they conflicted with a verified CAG figure | **0** |
| Context sources additionally scanned (context.json, no fiscal figures) | 7 |

Headline result: **no dashboard figure demonstrably conflicts with a verified CAG figure.**
The only CAG/SFAR figures in the dashboard at all were the three §A cases, and their problem
is not contradiction but *unverifiability*: the cited SFAR 2024–25 chapter could not be
read, and none of their figures appear in the verified SFAR 2023–24 / 2022–23 summaries.

---

## A. Cases citing “CAG · Tamil Nadu State Finances Audit 2024–25” — all unverifiable, all corrected

All three cite the same URL, `https://www.digitalreports.cag.gov.in/sfar/tamilnadu/chapter/2`,
with different section locators. Common checks applied to each:

- Cited page fetch: **failed** as described above; content of §§2.6.1, 2.6.2, 2.7.1 could
  not be read.
- Research report: none of the three claims/figures appears in it; it verifies SFAR
  2023–24 and 2022–23 only.
- Web search, 20 Nov 2026: a CAG (AG-I, Tamil Nadu) list of reports submitted to the
  Governor does record a “Report of the Comptroller and Auditor General of India on State
  Finances for the year 2024-25”, submitted 27 May 2026 — so a report of that name and year
  exists in the CAG submission list. That confirms the *report's existence only*; it does
  not support any of the three claims, amounts, section numbers or dates below. Searches
  for each specific figure (see per-case notes) returned no corroborating source.
- Action taken for each (commit `f519cac`): `basis` → `CAG audit finding · unverified`;
  `period` → `Observation unverified · cited period: …`; claim rewritten to state the
  evidence gap; the source locator annotated “Unverified: cited page could not be fetched
  on 20 November 2026”; a verification item prepended to `gaps[]`. Unverified amounts and
  events were removed from display fields (they remain quoted in this log as the audit
  trail). Nothing was silently kept and nothing was silently deleted.

### A1. `jjm-fund-handoff` (work.json) — UNVERIFIABLE → corrected

- **Claim as recorded:** “CAG found delays of 6–104 days beyond the due date for onward
  transfers of the Union share. State-share delays ranged from 14–313 days through
  2022–23. The audit recorded timely state-share transfers in the final two years.”
  Amount: null.
- **Stated source:** “CAG · Tamil Nadu State Finances Audit 2024–25”, §2.6.1,
  “Jal Jeevan Mission, Delayed release of Central Assistance”.
- **Checked against:** cited page (fetch failed); verified SFAR 2023–24 / 2022–23
  summaries via the research report; web search for the JJM delay ranges.
- **Findings:** (i) The verified SFAR 2023–24 SNA-delay figure is a *different measure*:
  delays of **1–106 days in 7 shared schemes and 1–24 days in 3 central schemes**
  (2023–24, schemes generally) — it neither matches nor refutes a JJM-specific
  6–104 / 14–313 range, and was not substituted for it. (ii) Search did surface a
  *different* CAG report that contains a JJM SNA-delay table — the Performance Audit on
  Jal Jeevan Mission, Report No. 10 of 2025, Appendix 4.1 “Delay in Release of Centre and
  State Share to ‘Single Nodal Account’” (p. 67), covering **2019–24**. That is not the
  cited source, its period ends FY 2023–24 (the case claims “audit through FY 2024–25”),
  and its table values were not read, so it does not verify this claim as cited.
- **Action:** claim and `failure` rewritten to state the gap; the verified SFAR 2023–24
  scheme-wide delay figure was added to the claim *explicitly labelled as a different,
  scheme-wide measure, not a JJM figure*, with the SFAR 2023–24 executive summary added
  as a second source. Title unchanged (“Rural water fund transfers” — neutral).

### A2. `housing-unspent` (work.json) — UNVERIFIABLE → corrected

- **Claim as recorded:** “CAG recorded an unspent balance under PMAY in its review of
  Grant 42. The audit explains that the Union released no further funds during the year
  because earlier balances were available.” **Amount as recorded: “₹690.22 crore unspent
  at 31 March 2025”.**
- **Stated source:** “CAG · Tamil Nadu State Finances Audit 2024–25”, §2.6.2, “Grant 42,
  PMAY unspent balance and reason for no further Union release”.
- **Checked against:** cited page (fetch failed); verified SFAR 2023–24 / 2022–23
  summaries; web search for “690.22” + PMAY + Grant 42 — no corroborating result (the
  only PMAY CAG report returned was the PMAY-G Performance Audit, Report No. 6 of 2022,
  period 2016–21, which does not contain this figure).
- **Findings:** the verified SFAR 2023–24 unspent-SNA figure is **₹10,083.87 crore at
  31 March 2024, across all schemes** — a different year, scope and measure; it neither
  matches nor refutes a PMAY/Grant-42 balance at 31 March 2025, and was not substituted.
- **Action:** `amount`: “₹690.22 crore unspent at 31 March 2025” → **null** (figure removed
  from display; preserved here). Claim and `failure` rewritten to state the gap, with the
  verified ₹10,083.87 crore scheme-wide 2023–24 figure added *explicitly labelled as a
  different year and scope*, and the SFAR 2023–24 executive summary added as a second
  source. Title: “Rural housing funding carried forward” → “Rural housing funding
  balance” (old title asserted the unverified carry-forward).

### A3. `chennai-autism-centre` (work.json) — UNVERIFIABLE → corrected

- **Claim as recorded:** “The centre began operating in December 2024. CAG found that the
  Contingency Fund sanction followed on 28 March 2025, and that the advance was used in
  the following year.” **Amount as recorded: “₹25 crore proposed cost”.** Events as
  recorded: Budget proposal (Feb 2024), Centre began operating (Dec 2024), Contingency
  Fund sanction (28 March 2025).
- **Stated source:** “CAG · Tamil Nadu State Finances Audit 2024–25”, §2.7.1,
  “Contingency Fund advance No. 8”.
- **Checked against:** cited page (fetch failed); verified SFAR 2023–24 / 2022–23
  summaries; web search for the centre + Contingency Fund + 28 March 2025 + ₹25 crore —
  no corroborating result (search returned Finance Accounts 2024–25 material confirming
  only that TN's Contingency Fund for 2024–25 is ₹500 crore, which says nothing about
  this centre, advance or sequence).
- **Action:** `amount`: “₹25 crore proposed cost” → **null**; `events`: 3 recorded events
  → **[]** (unverified dates no longer displayed as a recorded timeline; preserved here);
  claim and `failure` rewritten to state the gap. Title: “Centre opened before financial
  sanction” → “Autism centre — sanction sequence unverified” (old title asserted the
  unverified sequence). No verified substitute figure exists, so none was added.

---

## B. Verified-anchor sweep — do the research report's verified figures appear in the dashboard?

Every verified anchor (SFAR 2023–24, Report No. 2 of 2025, executive summary, unless
noted) was searched across all `dist/data/*.json` editorial files (generated
`release.json`/`alerts.json` excluded; they are rebuilt from these files).

| Verified anchor (CAG primary) | In dashboard data? | Verdict |
|---|---|---|
| SNA unspent ₹10,083.87 cr at 31 Mar 2024 | Not present before this audit; added in §A1/A2 corrections as labelled context only | No conflict |
| Pending UCs 111 / ₹2,805.94 cr at Mar 2024 (48 / ₹1,435.43 cr at Mar 2023) | Not present | No conflict |
| Unnecessary supplementaries ₹1,078 cr / 81 cases / 26 grants, 2023–24 (₹441 cr / 59 cases, 2022–23) | Not present | No conflict |
| Expenditure without provision ₹42.42 cr in 9 heads, 2023–24 | Not present (see false-positive note below) | No conflict |
| Unregularised excess ₹968.12 cr (2019–23) at Aug 2024; earlier stock ₹2,854.07 cr (2014–22) | Not present | No conflict |
| TANGEDCO electricity tax: collected ₹1,985.03 cr, remitted ₹1,457.75 cr, ₹507.43 cr retained (Mar 2024) — CAG's reported figures do not sum: collected − remitted = ₹527.28 crore, which is ₹19.85 crore above the reported retained ₹507.43 crore; the retained figure is quoted as reported, not derived | Not present | No conflict |
| Committed + inflexible expenditure 68.68% of revenue expenditure, 2023–24 | Not present | No conflict |
| Guarantees ₹1,22,269.91 cr at Mar 2024 = 4.49% of GSDP = 50.16% of prior-year revenue receipts, up from ₹90,709 cr (+35%) | Not present | No conflict |
| Off-budget borrowings raised ₹1,672.01 cr, 2023–24 | Not present | No conflict |
| CAG-adjusted liabilities incl. OBB 28.00% of GSDP vs TNFR limit 29.10% | Not present | No conflict |
| Fiscal deficit 3.32% of GSDP vs 3% TNFR target, 2023–24 | Not present | No conflict |
| Domar gap +5.80, 2023–24 | Not present | No conflict |
| Unreconciled 2.89% of revenue expenditure, 6.14% of revenue receipts, 2023–24 (~41% of CCOs) | Not present (see false-positive note below) | No conflict |
| Temporary advances 383 / ₹216.46 cr at Mar 2024 (₹181.58 cr pre-2023–24) | Not present | No conflict |
| SNA transfer delays 1–106 days (7 shared schemes), 1–24 days (3 central schemes), 2023–24 | Not present before this audit; added in §A1 as labelled context only | No conflict |
| PAC: 207 SFAR paras selected 2008–22, only 22 discussed by Sep 2023 | Not present | No conflict |
| Capex 11.28% of total expenditure, 31% of borrowings, 2023–24 | Not present | No conflict |
| SFAR 2023–24 tabled 17 Oct 2025 | Not stated in dashboard data | No conflict |

**False positives checked and cleared:** the strings “42.42” and “6.14” do occur in
`finance.json`, but only as substrings of unrelated Monthly Key Indicator tax rows
(`priorSales: 25542.42`, `priorSgst: 28546.14`) — not as SFAR figures. Similar substring
hits in `district-map.json` are SVG path coordinates, not figures.

## C. Off-budget borrowing / debt / guarantee hunt (research §2 conflict warning)

The research report found a third-party summary site whose OBB figures conflict with CAG
primary reports and excluded it. Hunt result for this dashboard: **no OBB, debt-stock,
guarantee-stock, debt/GSDP or fiscal-deficit-as-%-of-GSDP figure exists anywhere in
`dist/data/*.json`.** The only “guarantee” string in the data is a source title in
schemes.json, “Tamilaga Vettri Kazhagam election guarantees” (a party manifesto, not a
fiscal guarantee figure). No dashboard record cites the conflicting third-party summary,
and no record cites any secondary summary of SFAR figures at all — the only SFAR
citations in the data are the three §A cases, which cite CAG directly. **Verdict: the
conflict the research found does not propagate into this dashboard. No correction.**

## D. finance.json — CAG Monthly Key Indicators (not SFAR)

- **Records:** 31 metrics, period April–September 2026, source “Accounts at a Glance,
  September 2026”, Principal Accountant General (A&E), Tamil Nadu, with PDF URL, page/line
  locators and SHA-256 `09db0cdbbdaf30f8eef1aa3537705394041d5e22656d51f6d8e96bf15eec51ae`
  recorded in the file.
- **Checked against:** the research report's verified anchors (§B) and its source list.
  This is a *monthly provisional* CAG statement for FY 2026–27, not an SFAR; none of its
  figures is an SFAR aggregate and none overlaps an anchor for the same period/measure,
  so no anchor can confirm or refute them. Phase 1 already reconciled these figures to
  the cited PDF (hash + `fiscal_feed.py --check-release` + build reconciliation; see
  `docs/SOURCE_REGISTER.md` §7) — this audit did not re-download the PDF and does not
  claim to have.
- **Gap-labelling confirmed:** `salaries` and `subsidies` metrics have `actual: null`
  (“under compilation” in the source), matching the last month row and the file's notes;
  the build asserts metric actuals equal the final month row and that revenue components
  sum to revenue receipts.
- **Verdict: confirmed as internally consistent, correctly sourced MKI data; no SFAR
  figure present; no correction.**

## E. sectors.json — 29 observations

- **16 unverified placeholders — confirmed still gap-labelled.** IDs: `industry`,
  `transport`, `environment`, `social`, `nutrition`, `fisheries`, `tourism`, `digital`,
  `pollution`, `police-fire`, `disability`, `disaster`, `pds`, `culture`, `sports`,
  `grievance`. Each still has `value: null`, `period: “Observation unverified”` and
  interpretation “A comparable Tamil Nadu value is pending source verification.” No
  placeholder has acquired a value. **Verdict: confirmed.**
- **13 non-null observations — checked.** None cites CAG or an SFAR; their sources are
  PLFS/NSO (`jobs`, 5.0%), UDISE+ via Rajya Sabha Q2133 (`education`, 8.5%), MNRE
  (`energy`, 30,401.01 MW), a JJM parliamentary reply (`water`, 89.93%), PMAY-G PIB
  (`housing`, 6,71,783, plus 3 PM-JANMAN district rows), a POCSO-courts Rajya Sabha reply
  (`justice`, 9,065 cases), Basic Animal Husbandry Statistics (`livestock`, 15.63%),
  Agricultural Statistics at a Glance (`agriculture`, 7.09 Mt), SRS via Lok Sabha Q3474
  (`health`, 35 per lakh), PMAY-U parliamentary reply (`urban`, 6.32 lakh), MGNREGS Rajya
  Sabha Q782 (`rural-employment`, 1,753.3 lakh person-days), SBM-G parliamentary reply
  (`sanitation`, 11,604 of 11,739 villages), and CAG MKI (`public-finance`,
  ₹1,42,895.37 crore revenue receipts, Apr–Sep 2026 — **confirmed: exactly matches
  finance.json `revenueReceipts` actual and its cited MKI source**).
  Scope note: these 12 non-CAG observations were checked for (a) any CAG/SFAR citation —
  none; (b) any match with a research-report anchor — none; their own cited PIB/ministry
  pages were **not** re-fetched in this audit, which was scoped to CAG/SFAR content.
  **Verdict: no CAG/SFAR claim, no anchor conflict; no correction.**
- **[index] / press-reported figure check:** none of the research report's [index] SFAR
  2017–18 figures (last-day surrenders ₹10,938.92 cr; revenue arrears ₹30,079 cr; ₹1,339 cr
  short transfer; persistent-savings counts) and none of its press-reported TN MGNREGA
  social-audit 2024–25 figures (17,128 non-worker payment cases; 30,068 reported cases;
  6,301 with action; ₹1.89 cr recovered; 78,784 issues) appears anywhere in the dashboard
  data. The `rural-employment` sector value above is an NREGA Soft administrative count
  from a parliamentary reply for FY 2025–26 — a different source, period and measure from
  the press-reported social-audit figures. **Verdict: nothing to label or remove.**

## F. Remaining files — checked, no CAG/SFAR content

- **work.json, other 2 cases:** `basin-bridge-dpr` (TN eProcurement tender,
  ₹19.10 lakh tender value) and `kakkivadanpatti-drain` (TN eProcurement, amount null).
  No CAG/SFAR citation or fiscal aggregate. No action.
- **welfare-local.json, 3 cases:** `virudhunagar-gold-rings`, `coimbatore-rathinapuri-breakfast`,
  `tiruvallur-vedanginallur-bus` — district press releases only. No action.
- **schemes.json, 12 records:** sources are manifestos, DIPR/district releases, Gazette
  notifications, TN budget speech and department pages. No CAG/SFAR citation; no scheme
  figure matches a research anchor. No action.
- **context.json, 7 sources:** election results, swearing-in, grant-demand index, TN
  government/OGD/helpline/RTI pages. No fiscal figures. No action.
- **Generated files** (`release.json`, `alerts.json`, `index.html`, source zip) were
  regenerated by `scripts/build.py` after the §A corrections; the §A records' alerts now
  carry the unverified wording from the corrected records.

## G. What remains open

1. Read SFAR 2024–25 Chapter II (§§2.6.1, 2.6.2, 2.7.1) from a CAG primary copy (the
   digital-reports page or the report PDF via the CAG audit-report listing) and either
   restore the three cases' original claims with page-level locators, or keep the gap
   wording. Until then all three stay marked unverified.
2. The JJM Performance Audit (Report No. 10 of 2025), Appendix 4.1, is a candidate
   *separate* case for JJM SNA delays (period 2019–24) if its table is read directly —
   it must not be merged into the SFAR 2024–25 case.

## Addendum — 2026-11-20

This log's sweep predates `dist/data/detection.json`: the detection dataset (Phase 2
problem-detection flags, grant-health cards and the CSS/SNA money chain) was added after
this sweep was completed and is not covered by the verdicts above. For that dataset's
verification, see `docs/SOURCE_REGISTER.md` §16 and `tests/test_detection.py`.
