# Money coverage: what the ledger holds, what it does not, and what was reviewed

Date: 9 December 2026.

## The question

"Have we covered all the sources of income and all the distributions properly?"

Before this work: no. The ledger held about 31 state-total lines for six months, posts for 262 of 366 bodies, and spending for 2 bodies.

After this work: yes for the state government's own budget at head level; no below that, and no for money outside the state budget.

## What is loaded now (2025-26 budget books, Finance Department)

| What | Lines | Check |
|---|---|---|
| Revenue receipts | 67 major heads | add up to the printed total in all four columns |
| Borrowing | 18 lender lines | add up to the printed sub-totals and grand total |
| Spending | 455 major heads in 57 appropriations (55 demands, debt charges, debt repayment) | add up to each printed demand total |

Four columns each: 2023-24 actual, 2024-25 budget, 2024-25 revised, 2025-26 budget. Every line carries its PDF page. Each source PDF carries a SHA-256 hash. `scripts/budget_books.py check` fails the build if any sum drifts from its printed total.

Budget estimate 2025-26, rupees crore: revenue receipts 3,31,568.76; borrowing 1,52,039.70; all appropriations 4,86,564.63.

## Three coverage measures, never one

All three reviews said the same thing: a single "98-99% traceable" figure would be false for every meaning a citizen would assume. The site now publishes three, each with its denominator.

| Measure | Result | Denominator |
|---|---|---|
| Accounting: tied to a cited line that adds up | 100% | budgeted revenue, borrowing and spending of the state government |
| Purpose: under a named minor head, not the catch-all "Other expenditure" (800) | 94.7% | budgeted spending |
| Final use: followed to a district, office or payee | 0% | budgeted spending |

Limits on the purpose figure: it is measured on budget provisions, not audited spending, and a named minor head is still not a named scheme. CAG's own count for 2024-25 actuals is in the reviews and has not been re-read in the primary report.

## Audited history (loaded 9 December 2026)

Source: CAG Finance Accounts, Volume II, Statements 14, 15 and 16, seven books. They give nine audited years, 2016-17 to 2024-25, for every major head of revenue, revenue expenditure and capital expenditure. Reader: `scripts/finance_accounts.py`. Data: `data/accounts/finance-accounts.json`. Page: Money map, "audited actuals".

Script checks that support our reading:

- 42 of 42 printed grand totals equal the sum of the heads read (each statement, each book, own year and previous year).
- 1,024 head-level comparisons between a year's own book and the next book's previous-year column: 0 differ.
- 2023-24 against the budget book's "Accounts 2023-24" column: all 70 receipt heads agree. Two spending heads differ (2701 and 4702); the difference is shown on the page, not adjusted.
- The build and CI fail if any of these stop holding.

What it shows:

- 2024-25 revenue receipts: budget estimate Rs 299,010 crore, revised Rs 293,906 crore, audited Rs 282,829 crore (-5.4% against budget).
- 2024-25 revenue expenditure: budget Rs 348,289 crore, revised Rs 340,374 crore, audited Rs 328,669 crore (-5.6% against budget).
- 27 heads where the audited 2024-25 actual was 15% or more from the budget estimate, and 2 income heads where the 2025-26 estimate asks for a rise larger than any audited year delivered. These are prompts to read the source.

Limits:

- Nine years, not ten. 2015-16 and earlier use the Plan and Non-Plan layout and are not reconciled.
- The 2023-24 book is page images only; 2023-24 comes from the 2024-25 book's previous-year column.
- The 2019-20, 2020-21 and 2024-25 books store text in fonts without a Unicode map (character codes 29 below the real ones). The reader decodes this; the reconciliations above are the proof.
- 15 rows needed care (clipped digit, split row, or a printed change column that disagrees with its own figures). Each is flagged in the data file.
- By major head, not by department. Department actuals need the Appropriation Accounts.
- Loans and advances, public debt, the Public Account, guarantees and the appendix on Union money sent directly to agencies are in the same books and are not loaded yet.
- Nominal rupees. GST (July 2017) and 2020-21 are marked as breaks.
- Heads can change meaning between books. From 2024-25 the CAG shows coal and lignite royalties under a new head (0803) that the budget book does not have; the comparison adds it to head 0853 and says so. Heads present in only one book are listed on the page. CAG footnotes on a flagged figure's page are quoted with the check (for example Rs 15,075 crore of interest on DCPS deposits with LIC inside 2024-25 interest receipts).

Forecast: still none. A rolling one-year-ahead test on the nine years gives 5 test years. Typical miss on revenue receipts: 7.9% for "same as last year", 7.8% for average past growth. Across 53 large heads no method beats "same as last year" (15.9% against 16.2%). 5 test years cannot support an error range, so nothing is projected. The monthly accounts are the series that could pass this test.

## Debt, guarantees and emergency funds (loaded 9 December 2026)

Source: CAG Finance Accounts, Volume I: Statement 6 (public debt and other liabilities), Statement 9 (guarantees), Statements 1 and 2, and the Notes to Accounts. Seven books are read (2017-18 to 2022-23 and 2024-25); every year end from 31 March 2017 to 31 March 2025 has a figure. Reader: `scripts/liabilities.py`. Data: `data/accounts/liabilities.json`. Page: Money map, "Debt, guarantees and emergency funds".

Proof of reading: 44 rows where opening plus receipts less repayments equals closing; 24 group totals equal the sum of their parts; 0 differences between one book's closing and the next book's opening; 5 facts printed in two places agree (revenue deficit, interest paid, guarantees, revenue receipts, disaster fund shares). Build and CI fail otherwise.

What the books record for 31 March 2025 (Rs crore):

- Public debt 797,544.33 (693,026.00 a year earlier). Public debt was 1.97 times revenue receipts in 2017-18 and 2.82 times in 2024-25 (calculated here from two cited figures).
- Guarantees outstanding 145,010.94 (122,269.90 a year earlier). None invoked.
- Interest paid 59,909.29, 21.17 per cent of revenue receipts as the CAG states.
- Fiscal deficit 101,344.06; revenue deficit 45,840.12.
- State Disaster Response Fund: 1,260 paid in, 1,260 paid out, nil balance. Shown with the CAG's sentence and the other pots (NDRF money, mitigation fund, Contingency Fund, cash balance). No verdict is drawn and the pots are not added up.

Rules: only what a source tests is reported. The CAG tested the guarantee ceiling for 1 April 2024 ("within the limits prescribed"). The sinking fund contribution (256.95 against a guideline 3,555.45) is a guideline, not a law. The fiscal deficit and debt limits are tested by the CAG in its State Finances Audit Report; see the fiscal rules section below.

Limits: debt agrees between every consecutive pair of books; guarantee openings differ from the previous closing in three pairs (figures furnished by the State Government), and both are shown. For 31 March 2024 two figures are printed (7,03,925.57 in the statement of financial position; 6,93,026.00 as the corrected opening balance, after the Union repaid GST-compensation back-to-back loans). Both are shown. Only one pair of consecutive books (2021-22, 2022-23) is on hand for the closing-against-opening comparison. Debt of state companies is outside these accounts. Loan-by-loan detail and the full Public Account are not loaded.

## What is still missing

Public and loadable (ordered by value):

1. CAG Monthly Key Indicators, full back series (the route to a tested forecast). One half-year is held.
2. From the Finance Accounts already downloaded: loans and advances given, loan-by-loan debt and maturity, the full Public Account, and Union money sent directly to agencies (Appendix VI). Volume I for 2018-19 to 2020-21 to close the two empty year ends. The Medium Term Fiscal Plan and GSDP, so the deficit and debt limits can be tested from a source.
3. CAG Appropriation Accounts: audited spending by department (four years are posted).
4. The 55 Demand for Grants books: schemes and object heads (salaries, subsidies, works).
5. Budget Memorandum appendices already held as PDF: debt loan by loan, guarantees, support to boards and companies, transfers to local bodies, subsidies.
6. The 2026-27 editions of the three budget books. Not located on the treasury site.

Outside the state budget, to be kept as separate ledgers and never added to it:

- Union money sent straight to implementing agencies and to residents. The state's accounts do not record it.
- State companies' own borrowing, losses and capital spending (power, transport, water, housing, metro).
- Local bodies' own revenue and spending.
- Scheme bank accounts (single nodal agencies): released, spent, left unspent.

Not published at all: spending by district, by office and by payee. It sits in the treasury system (IFHRMS). Only a government release or Right to Information requests can open it. Person-level payments will not be shown in any case.

## What we decided, and why

Adopted:

- Two perimeters. "Government of Tamil Nadu accounts" can be reconciled. "Wider public sector" needs consolidation rules, or a grant to a state company is counted two or three times. `data/coverage/channels.json` carries a perimeter on every channel, and a test refuses an amount outside the state-accounts perimeter.
- Borrowing is financing, not income. Debt repayment is not ordinary spending. The page shows them apart.
- Checks are typed. "Ledger check" (a fixed rule) and "statistical outlier" are separate, and neither can carry the authority of an audit finding. Each check stores rule version, threshold, numbers, source page and a disclaimer.
- No isolation forest, no automatic change-point detection, no ARIMA on ten annual points, no probability fan chart. These produce impressive numbers without reliable knowledge at this data size.
- No forecast until history is loaded and a rolling back-test beats a seasonal-naive baseline. A test asserts that the build publishes no forecast. (Annual history is now loaded and tested; it does not meet this bar. See "Audited history".)
- TASMAC is a classification trap: liquor tax is already inside sales tax and excise. Adding the company's turnover would double count.

Also adopted:

- Liquor, vehicle tax and electricity duty need annotations for one-off arrears before any trend is drawn.
- Flag a variance only when it persists across three years. Not possible yet with one cycle, so every check says it rests on one budget cycle.
- A document timeliness tracker is cheap and worth adding.

Not adopted:

- Second-hand figures for company losses, off-budget borrowing and direct Union transfers. Several come from the press. None is on the site. Each must be read in the primary document first.
- Percent estimates for scheme and district traceability ("60-80%", "under 20%"). They are judgement, not measurement.

## The checks, and how to read them

22 checks come from the loaded figures: 19 ledger checks and 3 statistical outliers. Rules:

- Estimate missed, then raised: the revised estimate fell 10% or more below budget, and the next budget is not lower.
- Large planned rise or change: 25% and Rs 500 to 1,000 crore away from the revised estimate.
- Mid-year revision: 10% and Rs 500 crore away from budget.
- "Other" concentration: 25% and Rs 500 crore of a demand under minor head 800.
- Growth outlier: robust z-score of 3.5 or more across demands of Rs 500 crore or more.

A check says a number moved. It does not say why, and it does not say anyone did anything wrong. Disaster relief, a new scheme or a reclassified head are ordinary reasons.

## Open points

- Printed revenue expenditure is Rs 3,73,203.69 crore; major heads beginning 2 and 3 sum to Rs 3,73,435.84 crore. The Rs 232 crore difference is not explained yet. The split is not shown on the site.
- 8 of 455 major-head names are still cut short where the book wraps them over three lines.
- The assistant does not answer from the budget books yet.
- Reuse terms for Tamil Nadu budget documents are not stated on the treasury site. This is an owner decision with the data licence.

## Spending by department: Appropriation Accounts (2024-25)

- Source: CAG Appropriation Accounts 2024-25, Summary of Appropriation Accounts (PDF pages 8-28). Read by `scripts/appropriation.py`; page `/moneymap/grants/`.
- Covered: provision, spending and saving or excess for all 55 grants and the debt appropriations, voted and charged, revenue, capital and loan; the CAG's own lists (persistent saving for more than 5 years, surrender above saving); spending without provision or without the Legislature's authority.
- Gates: grant less spending equals saving less excess for every line; lines add to the printed voted, charged and grand totals; gross less recoveries equals the Finance Accounts revenue and capital totals; lists add to printed totals.
- Limits: one year only. Spending is gross except grants 21, 39 and 40 (net, per CAG). A grant shows which department, not where in the state. Unspent is a prompt to ask; the book does not say why.

## Fiscal rules: deficit and debt limits (CAG State Finances Audit Report 2024-25)

- Source: CAG Report No. 2 of 2026, Tables 1.2 (GSDP), 1.29 (deficits), 1.31 (TNFR Act targets against achievements, 2015-16 to 2024-25), 1.32 (MTFP against actual). Read by `scripts/fiscal_rules.py`; page `/moneymap/rules/`.
- The comparison against each target is the CAG's. The site checks the arithmetic and sets or tests no target itself.
- Gates: ratios recomputed from GSDP; fiscal deficit equal across two tables; revenue deficit equal to the Finance Accounts for 9 years; liability row equal to the Statement 6 total where no back-to-back loans existed and short by the stated 3,437 crore for 2024-25; MTFP sums and differences recomputed.
- Limits: one edition; GSDP for recent years is provisional; off-budget borrowing excluded from the ratios (the CAG gives 3.27 per cent with it for 2024-25); 2020-21 to 2022-23 back-to-back loan amounts not printed in loaded sources.


## What the auditor says is still waiting (CAG State Finances Audit Report 2024-25)

`scripts/audit_followup.py` → `data/accounts/audit-followup.json` → `/moneymap/followup/`. Pages are PDF pages.

- Loaded: utilisation certificates (T3.6), advances without final bills (T3.7), late accounts (T3.13), losses (T3.15, 3.16), unfinished projects (T1.38, 1.39), revenue arrears (T1.35), spending by month (Chart 2.7, T2.11), off-budget borrowing (T3.1), guarantees (T1.34).
- Strongest gate: the twelve months add to the Appropriation Accounts grand total. Guarantees equal Statement 9, and liabilities less the printed back-to-back loans equal Statement 6, in all seven books read.
- 2024-25 has three statements in one report: above the Act's 3 per cent (page 16), not within the revised estimates (page 69), and within a target of 3.26 per cent (page 110). The rules page shows all three.
- Guarantee openings restated in four years carry the CAG's footnote reasons. The 2021-22 note says 2,559.10; Statement 9 differs by 2,489.10.
- The 2023-24 edition's table prints 3.46 per cent for 2022-23; its own figures and chart give 3.42. Kept as printed, with a note.
- Off-budget borrowing at 31 March 2024: 3,919.10 in the 2023-24 edition, 3,858.82 as the opening in the 2024-25 edition. Both shown; the reports do not explain the difference where we read.
- Counts are as at 31 March 2025. Items settled later are mentioned only where the report says so.

## Decision screen (`/decide/`, `src/decide.js`)

- Repeats figures from the gated blocks above; it holds no data file of its own. `tests/test_decide.py` compares the page with those blocks.
- "Before the year ends": seven main lines of the monthly accounts, listed when under 25 per cent of the annual estimate at the half-year. The cut-off is this site's choice and is said on the page.
- "Old files to close": seven lists in the CAG report, by rupees. Items the report says were settled later are named beside the count.
- New lists read for it: certificate and advance holders (Charts 3.2 and 3.3; label order checked on the page image), late accounts by kind of body (Appendix 3.1), loss cases by department (Appendix 3.2). The two appendices add to the printed totals; the charts name only the largest holders.
- Complaints: not connected, no numbers. No forecast, no district or office, no minister or officer beside an audited item.

## Earlier audit years (CAG State Finances Audit Reports 2019-20 to 2023-24)

`scripts/audit_history.py` → `data/accounts/audit-history.json` → `/moneymap/followup/#earlier`, and one line per list on `/decide/`.

- Gates: each table adds to its printed total; the two loss tables agree; the sentence on late accounts equals its table; what four reports say about the previous year's advances equals that year's own table. The 2024-25 figures come from `audit-followup.json`.
- Comparable: advances, all six year-ends (no report states a change; the 2024-25 report does not restate the year before, so that last step is not cross-checked). Losses, only from March 2023, because the auditor reworked past cases. Projects, March 2023 with March 2024. Bodies, 2020 to 2024. Certificates, March 2021 to 2023 (“15 months” in 2022-23 is the same end-of-June rule).
- Not comparable: the latest count of certificates, projects, late bodies, uncollected revenue and committee findings with any earlier one. The page draws a line there and quotes the reason.
- Missing: uncollected revenue at March 2022 to 2024, and unfinished projects before March 2023 (2019-20 and 2020-21 use other bases). Left empty.
- The 2020-21 report is scanned; its figures were read from page images with AI help against the page images. The 2018-19 report has no text layer and is not used.
- Committee findings, 2024-25: the report prints 273 pending and 31 discussed. The site shows that pair and does not subtract.

## Monthly accounts back series and the forecast test (22 December 2026)

Test design, written before the test was run:

- Question: with the accounts up to a given month, how close could anyone have come to the year's final figure?
- Cut-off months: September, November and December. Target: March (Supplementary) of the same year, provisional against provisional.
- Lines: revenue receipts, revenue spending, capital spending, and the revenue balance (receipts less spending).
- Only what was already printed counts: the year to date as first printed, and earlier years as printed in reports up to that month.
- Three methods, fixed in advance. (S) baseline: year to date plus last year's remaining months. (P) last year's pace: year to date divided by the share of the year that was done by the same month last year. (M) the same with the middle share of the last five years.
- Pass: at least 10 test years, and a lower average miss than the baseline, both with and without 2020-21. The count is test years, not years times months.
- Whatever the result, no projection is published in this round. The owner decides after seeing it.

What was loaded: `scripts/monthly_accounts.py` reads 200 of 202 "Accounts at a Glance / Monthly Key Indicator" reports (August 2017 has a scrambled text layer; the server refuses July 2026). Both months come from later reports. 17 lines, April 2010 to November 2026, no month missing in the seven main lines. 80,004 printed sums checked, 751 did not add up; five figures nothing could confirm are left out. Two identities hold in 215 months apart from three explained cases (`EXPLAINED`). 25 later corrections are kept beside the first print. PDFs are outside the repo in `source-pdfs/cag-mki/`.

Result: no method passed for any line at any cut-off (11 test years, 10 without 2020-21). Average miss at November, all years:

| Line | Last year's remaining months (baseline) | Last year's pace | Five-year pace |
|---|---|---|---|
| Revenue receipts | 3.2% | 4.3% | 3.8% |
| Revenue spending | 5.2% | 5.3% | 6.9% |
| Capital spending | 12.2% | 19.5% | 19.6% |
| Revenue balance (share of receipts) | 4.8% | not tested | not tested |

- Pace methods were not run for the balance: it can change sign, so a share of it means nothing. This was settled in code, not in the design above.
- Without 2020-21 the five-year pace beat the baseline for receipts at September and November, and last year's pace did at December. None beat it with 2020-21 in, so none passed.
- Reports are ordered by the month they cover. The index gives no release dates. Each cut-off report itself prints last year's March (Supplementary) figure, except in 2022-23 and 2023-24, where the test uses the March (Preliminary) figure those reports print.
- Income and the revenue balance are added up here. The balance equals the printed summary in 199 of 200 reports (April 2019 prints the income total on its tax line; the May report corrects it). `NO_TOTAL` lists three reports whose income total is blank or wrong. Reports before 2014-15 leave the income total blank.
- The build stops if a method ever starts to pass, so the owner sees it first.
- March (Supplementary) against the audited Finance Accounts, 2016-17 to 2024-25: receipts 0.4% to 2.0% lower; revenue spending within 0.9%; capital spending within 0.3% except 2018-19 (2.3% higher). The reason was not found. The two series are never merged.
- The State accounts page has reached November 2026 since 31 December 2026, the same month as this page.

