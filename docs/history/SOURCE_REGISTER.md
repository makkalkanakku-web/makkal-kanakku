# Source register, November 2026

> **Old record, November 2026.** Kept so that anyone can see how the first check was done. Figures and files have changed since. For today, see [SOURCES.md](../../SOURCES.md) and [ARCHITECTURE.md](../ARCHITECTURE.md). It mentions internal papers that are not in this repository.

Produced: 2026-11-20.

Method: every file in `dist/data/` was parsed programmatically (top-level structure, keys, embedded `sources[]`, `asOf`/`period` fields, record counts) and read together with `README.md`, `CONTRIBUTING.md`, `scripts/build.py`, `scripts/fiscal_feed.py`, `scripts/evidence.py` and `scripts/intake.py`. Nothing in this register comes from outside the repository.

Rules applied throughout:

- **UNKNOWN means the repository contains no evidence for that field.** No source metadata, URL, date or figure has been invented or imported from outside knowledge.
- **Snapshot-hash convention (stated once, globally):** `source_hash_sha256` is, for every entry, the SHA-256 of the snapshot file in `dist/data/` itself, computed 2026-11-20 for this register. It is NOT a hash of any upstream source document unless an entry explicitly states otherwise. Where a file *also* embeds a hash of an upstream source document (only `finance.json` does), that hash is quoted separately in the entry's notes and never conflated with the snapshot hash. Per-entry hash rows below cite this convention instead of repeating it.
- `retrieved_at_utc` is UNKNOWN for all 15 datasets: no file records a UTC retrieval timestamp. Several files record a *review* date (e.g. `reviewed: 2026-11-19`); a review date is not a retrieval timestamp and is reported in the notes instead.
- `display_name_ta` is UNKNOWN for all 15 datasets: no Tamil display name appears anywhere in `dist/data/` (a scan for Tamil script (U+0B80–U+0BFF) across all 15 files found none). One scheme name is a transliteration, not Tamil script.
- `owner_reviewed_by` is UNKNOWN for all 15 datasets: review *dates* exist for some files, but no file names a reviewer.
- `quality_status` uses the handoff values. `verified` is used only where the repository itself contains a review/validation chain for the data (finance, for figures only — see §7). Everything else is `needs_review`, with the reason in the entry. District-map was previously listed as `verified` and is downgraded to `needs_review` in this revision (see §5).

Coverage: 15 of 15 files in `dist/data/` have an entry below. A 16th dataset, `detection.json`, was added on branch `phase2/problem-detection` (Phase 2) and has entry §16 below; coverage is now 16 of 16.

## Executive summary — can a citizen rely on this today?

| # | Dataset | Can a citizen rely on this today? | What they cannot do with it |
|---|---|---|---|
| 1 | alerts.json | No — derived review signals only (`needs_review`) | Treat an alert as a verified finding about the underlying record |
| 2 | assembly.json | Only with caution — roster transcribed via a secondary source (`needs_review`) | Treat it as the official Assembly roster without checking the linked official roster |
| 3 | community-evidence.json | No — the export is empty | Conclude anything about local issues; emptiness is not evidence that no issues exist |
| 4 | context.json | Only as a list of reference links | Use it as a dataset of figures or facts |
| 5 | district-map.json | Only as an indicative map (`needs_review`) | Use boundaries for measurement, legal or administrative determinations; treat them as an official TN government source |
| 6 | districts.json | Only with the dated-listing caveats in §6 — six districts have no verified police officeholder and Chennai's police entry is unverified | Assume every Collector/police posting shown is current |
| 7 | finance.json | Yes, for the figures only — verified for figures (see §7 scope note); **not citizen-ready: `display_name_ta` missing** | Use it for per-scheme, per-district or release-date claims; treat provisional actuals as final |
| 8 | ministers.json | Only with caution — partly secondary transcription (`needs_review`) | Treat it as the Gazette alone |
| 9 | officers.json | Only as a dated civil-list snapshot (`needs_review`) | Assume a listed officer still holds that posting |
| 10 | release.json | No better than its weakest component — a derived bundle | Cite the bundle instead of the component dataset for provenance |
| 11 | schemes.json | Only as an editorial register of commitments and assessments | Treat a commitment or prose amount as a notified scheme or a money-stage figure |
| 12 | sectors.json | Only for the 13 sectors with a value, with their per-record interpretation | Display the 16 unverified placeholders as figures, or compare periods across sectors |
| 13 | service-directories.json | Only as a directory of links to registers | Treat the linked registers' contents as snapshotted or current here |
| 14 | welfare-local.json | Only as 3 illustrative examples | Treat them as a representative register of local welfare delivery |
| 15 | work.json | Only as 5 illustrative examples | Treat them as a works register, or a tender value as money spent |
| 16 | detection.json | Only as cited CAG findings with their epistemic labels (`needs_review`) | Treat a risk signal as a proven breach, or a gap card as a finding; treat the JJM chain hops marked `not_published` as values |


| # | File | Records | quality_status |
|---|---|---|---|
| 1 | `dist/data/alerts.json` | 12 | needs_review |
| 2 | `dist/data/assembly.json` | 234 | needs_review |
| 3 | `dist/data/community-evidence.json` | 0 | needs_review |
| 4 | `dist/data/context.json` | object (see entry) | needs_review |
| 5 | `dist/data/district-map.json` | object (see entry) | needs_review |
| 6 | `dist/data/districts.json` | 38 | needs_review |
| 7 | `dist/data/finance.json` | object (see entry) | verified |
| 8 | `dist/data/ministers.json` | 35 | needs_review |
| 9 | `dist/data/officers.json` | 271 | needs_review |
| 10 | `dist/data/release.json` | object (see entry) | needs_review |
| 11 | `dist/data/schemes.json` | 12 | needs_review |
| 12 | `dist/data/sectors.json` | 29 | needs_review |
| 13 | `dist/data/service-directories.json` | 3 | needs_review |
| 14 | `dist/data/welfare-local.json` | 3 | needs_review |
| 15 | `dist/data/work.json` | 5 | needs_review |
| 16 | `dist/data/detection.json` | 16 flags + 4 cards + 1 chain | needs_review |

## 1. alerts.json — Derived alerts output

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.alerts.evidence-alerts.v1 |
| `display_name_en` | Evidence alerts (derived) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — derived inside this repository; no publisher is named in the file |
| `official_source_url` | UNKNOWN — no single source URL; each of the 12 alerts embeds its own `sources[]` (9 unique URLs) |
| `source_document_title` | UNKNOWN — multiple embedded titles; the most frequent title is a tie: 'Accounts at a Glance, September 2026' (3 alerts) and 'CAG · Tamil Nadu State Finances Audit 2024–25' (3 alerts) |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state and district (mixed; per-alert `office`/`period` fields) |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN — regenerated by `scripts/build.py` on each build; no schedule is recorded |
| `unit` | UNKNOWN — mixed (percent change, currency summaries in prose) |
| `definition` | Alert records generated by the deterministic agent logic (`ledgerAlerts` in `src/agent.js`, run via `scripts/query.cjs --alerts` during `scripts/build.py`): each record has `id`, `kind`, `title`, `summary`, `period`, `office`, `nextAction`, `sources` and a `rule`. Kinds in this snapshot: case-gap (8), data-gap (2), finance-variance (1), published-window (1). |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `a2aaa2da08712050f125dc342295d8487c35cb1572c3594b6a9fa2badf374e48` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — no version string for the alert rules is recorded in the repo |
| `quality_status` | needs_review |
| `known_limitations` | - Derived, not a primary source: an alert is a review signal under its stated `rule`, not a verified finding about the underlying record.<br>- Only one alert carries an `asOf` field (2026-11-19); the others carry no evidence date field.<br>- Alert periods are free-text strings (e.g. 'April–September 2026', 'Audit through FY 2024–25') and are not normalised to ISO dates. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Generated file — do not edit by hand. `scripts/build.py` overwrites `dist/data/alerts.json` with the stdout of `node scripts/query.cjs --alerts`. Record count: 12.

## 2. assembly.json — Legislative Assembly roster

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.civic.assembly-roster.v1 |
| `display_name_en` | Tamil Nadu Legislative Assembly members (17th Assembly roster snapshot) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher field; per-record sources cite the Tamil Nadu Legislative Assembly and secondary transcriptions (see notes) |
| `official_source_url` | https://www.assembly.tn.gov.in/17thassembly/members.php (embedded as a source on all 234 records) |
| `source_document_title` | Tamil Nadu Legislative Assembly, 17th Assembly members |
| `source_document_date` | UNKNOWN — per-record `asOf` dates are 2026-10-09 (2 records), 2026-10-10 (231 records) and 2026-11-19 (1 record); no document publication date is recorded |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | district (reporting district per seat) and constituency |
| `geography_code_scheme` | `constituencyNo` 1–234 (all 234 present, asserted by `scripts/build.py`); district linkage is by district name string, not a canonical district code |
| `frequency` | UNKNOWN |
| `unit` | records (seats/persons) |
| `definition` | One record per Assembly constituency (234): `id` (ac-<constituencyNo>), `name`, `office`, `area` (constituency name), `district` (reporting district), `party`, `constituencyNo`, `asOf`, `standing`, and per-record `sources[]` with title/url/locator. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `e92de699a17a81c253b0b83d10125ab5256eef76634fd216031aeaa6f7ecc23c` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Secondary transcription: the primary transcription source is a third-party site, so transcription errors cannot be ruled out from evidence in the repo.<br>- Office-holder data ages fast (Phase 0 inventory); no refresh owner or cadence is recorded.<br>- The file itself records that 'constituency boundaries may cross revenue districts', so the `district` field is a reporting grouping, not a strict geographic containment.<br>- No Tamil names are present anywhere in the file. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 234. Per-record source entries: 711 across 11 unique URLs. Record 1's `standing` states the roster is an 'Assembly roster snapshot from secondary transcription, 10 October 2026; official roster linked for reference' — i.e. the values were transcribed via Tamil Nadu Data (tamilnadudata.org), not copied directly from the official roster. Later records also cite a Gazette vacancy notice (5), ECI by-election results (2), a DIPR press release (1) and a hospital statement reported by The Indian Express (1).

## 3. community-evidence.json — Verified community evidence export (empty)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.evidence.community-evidence.v1 |
| `display_name_en` | Verified community evidence (export) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — the file names no publisher; it is exported by this repository's `scripts/evidence.py` |
| `official_source_url` | UNKNOWN |
| `source_document_title` | UNKNOWN |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | UNKNOWN — the evidence schema requires a `district` per case, but the file is empty |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN — regenerated by `scripts/evidence.py export` during every build; no schedule is recorded |
| `unit` | records (cases) |
| `definition` | Export of verified community-evidence cases from `data/evidence/verified/`, produced by `scripts/evidence.py export` (invoked by `scripts/build.py`). The case schema is defined in `scripts/evidence.py` (`validate_case`) and `CONTRIBUTING.md`. In this snapshot the export is an empty array. |
| `licence` | UNKNOWN |
| `use_restrictions` | Per `CONTRIBUTING.md`: public submissions must cite official public records and must keep personal addresses, contact details and identifying material out of submissions. |
| `source_hash_sha256` | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — the nearest evidence is the evidence schema's `schemaVersion: 1` (enforced by `scripts/evidence.py`), which is a schema version, not a transform version |
| `quality_status` | needs_review |
| `known_limitations` | - Empty dataset: there is nothing in this file to verify, and its emptiness must not be read as evidence that no local issues exist (README: 'missing records are not evidence that a service failed').<br>- No verified case has yet passed the review workflow described in `CONTRIBUTING.md`, so the workflow is untested against real submissions. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 0. `python3 scripts/evidence.py validate` reports 0 pending and 0 verified cases; `data/evidence/pending/` and `data/evidence/verified/` contain only `.gitkeep` markers. The pipeline is implemented and tested but holds no data.

## 4. context.json — Context / reference source list

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.context.reference-sources.v1 |
| `display_name_en` | Context reference sources |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; publishers inferred from source URLs/titles for the 7 listed sources: Election Commission of India, Lok Bhavan Tamil Nadu, Tamil Nadu Treasury, Government of Tamil Nadu, Tamil Nadu OGD, Mudhalvarin Mugavari (TN CM Helpline, TNeGA domain); the 7th (RTI) source's publisher is not named in its locator |
| `official_source_url` | UNKNOWN — no single URL; the file lists 7 source URLs |
| `source_document_title` | UNKNOWN — 7 titles, e.g. 'May 2026 Assembly election results', 'Chief Minister's swearing-in', 'Annual demands for grants', 'State open data catalogue' |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN |
| `unit` | records (source references) |
| `definition` | A small reference object: `reviewed` date, `repository` (null in this snapshot) and a `sources[]` list of 7 title/url/locator entries used as background context by the dashboard and agent. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `d7cd08ed97cf35f06e6a048a2015a02c1ce1350070980bec8c76d0fd219f598b` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Heterogeneous link list, not a dataset of observations: locators contain editorial notes (e.g. a warning that the School Education link under the 2026–27 heading returned a 2025–26 document during review), so entries must be re-checked before reuse.<br>- No per-source publication dates, licences or retrieval timestamps are recorded. |
| `owner_reviewed_by` | UNKNOWN — the file carries `reviewed: 2026-11-19` but names no reviewer |

**Evidence notes:** Record count: 7 sources. `reviewed` is 2026-11-19. `repository` is explicitly null.

## 5. district-map.json — District boundary geometry (SVG paths)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.geography.district-boundaries.v1 |
| `display_name_en` | Tamil Nadu district boundaries (geoBoundaries gbOpen IND ADM2, adapted to SVG) |
| `display_name_ta` | UNKNOWN |
| `publisher` | geoBoundaries (gbOpen) |
| Contributor / attribution note | Pathways Data Pvt. Ltd. and Local Government Directory — named in the file's embedded `source.title` and in the ODbL attribution (see `use_restrictions`); they are contributors/attribution, not the publisher |
| `official_source_url` | https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/ |
| `source_document_title` | geoBoundaries gbOpen India ADM2 · Pathways Data Pvt. Ltd. and Local Government Directory |
| `source_document_date` | UNKNOWN — the embedded locator describes '2021 district boundaries, simplified source IND-ADM2-76128533'; no publication date is recorded |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | district (ADM2) |
| `geography_code_scheme` | District slug `id`s shared with `districts.json` (identity of the two ID sets is asserted by `scripts/build.py`); no LGD or other official numeric code is present in the file |
| `frequency` | UNKNOWN |
| `unit` | SVG path coordinates in a `0 0 420 565` viewBox (projected; not a measured geographic unit) |
| `definition` | One `areas[]` entry per district (38) with `id` and an SVG `path`, plus a top-level `source` block with title, url, locator, license, licenseUrl and a pinned `downloadUrl` for the simplified GeoJSON. |
| `licence` | ODbL 1.0 (https://opendatacommons.org/licenses/odbl/1-0/) |
| `use_restrictions` | ODbL 1.0 terms with attribution to Pathways Data Pvt. Ltd. and the Local Government Directory (README 'Map attribution'); boundaries are indicative. |
| `source_hash_sha256` | `fd9810b9239b3788535d29e226a8819b19578c2e05edd577fa962a268bcd1593` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — the locator states the Tamil Nadu subset was 'simplified' and 'adapted into projected SVG paths', and `downloadUrl` pins geoBoundaries commit 9469f09, but no transform version identifier is recorded |
| `quality_status` | needs_review |
| `known_limitations` | - Downgraded from `verified` to `needs_review`: the only check evidenced in the repo is ID-set equality against `districts.json`, which is itself a `needs_review` dataset; no upstream hash is recorded, the transform is unrecorded, and the 2021 vintage has not been checked against the 2026 district set.<br>- Not an official TN government source; no TN gazette or Survey source underlies these boundaries.<br>- Boundaries are indicative (source locator and README) and date from the 2021 gbOpen ADM2 vintage; later district reorganisations are not evidenced in the file.<br>- Geometry is a simplified projection for display; it is not survey-grade and carries no coordinate reference system metadata in the file.<br>- No Tamil district names are present. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 38 areas. The ID set is exactly the `districts.json` ID set (build-asserted). See `docs/GEOGRAPHY.md` for the full geography note (TN-004).

## 6. districts.json — District directory (Collector / district police head)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.geography.district-administration.v1 |
| `display_name_en` | Tamil Nadu districts — Collector and district police head directory |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; each district record cites its own district administration site (46 unique source URLs, mostly `<district>.nic.in/about-district/whos-who/`) |
| `official_source_url` | UNKNOWN — no single URL; per-district official URLs are embedded in each record's `sources[]` and in `collector`/`police` `url` fields |
| `source_document_title` | UNKNOWN — per-district titles of the form '<District> district administration' |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | district |
| `geography_code_scheme` | District slug `id`s (38), shared with `district-map.json`; no official numeric district code scheme is recorded |
| `frequency` | UNKNOWN |
| `unit` | records (districts) |
| `definition` | One record per district (38): `id` (lowercase slug), `name` (English), `collector` {name, standing, asOf, url}, `police` {name, office, standing, asOf, url}, and `sources[]`. Collector `asOf` values are 2026-11-19 for all 38 districts. Police `asOf` values are 2026-11-19 for 37 districts; Chennai police `asOf` is 2026-06-08 (Greater Chennai Corporation release, posting unverified). Police standings: 31 of 38 read 'Listed by district administration on review date; posting date may differ'; 6 districts have `police.name` null with standing 'Office identified; current officeholder not verified' (Madurai, Pudukkottai, Ramanathapuram, Sivaganga, Thoothukudi, Virudhunagar); Chennai is the remaining one, with standing 'Named in Greater Chennai Corporation release; current posting unverified'. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `273efc0fdb3c4ad5028ea9da149542810b0e39098c66e135a4543ee54f4319a5` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - For all 38 Collector postings and 31 of 38 police postings (69 of 76 postings), the posting's `standing` states 'Listed by district administration on review date; posting date may differ' — the listing date is not the appointment date. The other 7 police postings carry the unverified standings already detailed in this entry (6 with `police.name` null and standing 'Office identified; current officeholder not verified', and Chennai with standing 'Named in Greater Chennai Corporation release; current posting unverified').<br>- Office-holder data ages fast and no refresh cadence or owner is recorded (Phase 0 inventory).<br>- The UI notes (src/geography.js) that city and district police jurisdictions can differ from the district listing.<br>- No Tamil district names (`name_ta`) are present; names are English only. No `valid_from`/`valid_to` history is tracked.<br>- Police officeholder not verified for 7 districts: `police.name` is null for Madurai, Pudukkottai, Ramanathapuram, Sivaganga, Thoothukudi and Virudhunagar, and Chennai's police entry (asOf 2026-06-08, Greater Chennai Corporation release) is recorded as posting unverified. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 38. Source entries: 47 across 46 unique URLs. Chennai's record additionally cites a Greater Chennai Corporation press release and the Greater Chennai Police news portal.

## 7. finance.json — State fiscal indicators (CAG Monthly Key Indicators)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.finance.monthly-key-indicators.v1 |
| `display_name_en` | Tamil Nadu state finances — Accounts at a Glance / Monthly Key Indicators |
| `display_name_ta` | UNKNOWN |
| `publisher` | Principal Accountant General (Accounts & Entitlements), Tamil Nadu (embedded `source.publisher`; index page is the CAG Tamil Nadu home page) |
| `official_source_url` | https://d1jmc0u14z2tmp.cloudfront.net/uploads/ae_state_accounts/MKI-SEP-2026-06afd8d7a805fc2-00528181.pdf |
| `source_document_title` | Accounts at a Glance, September 2026 |
| `source_document_date` | UNKNOWN — the statement is the September 2026 monthly statement; no day-level publication date is recorded in the file |
| `retrieved_at_utc` | UNKNOWN — the file records `reviewed: 2026-11-19` (a date, not a UTC retrieval timestamp) |
| `coverage_start` | 2026-04-01 |
| `coverage_end` | 2026-09-30 |
| `geography_level` | state |
| `geography_code_scheme` | UNKNOWN — statewide scope ('Government of Tamil Nadu, statewide'); no geography code is recorded |
| `frequency` | monthly (Monthly Key Indicator; `months[]` covers 2026-04 to 2026-09, fiscal-year-to-date) |
| `unit` | ₹ crore (file field `unit`; fiscal_feed.py extraction unit 'INR crore') |
| `definition` | 31 fiscal metrics (`metrics[]`, each with `id`, `label`, `group`, `actual`, `budget`, `prior`, `page`, `line`, a plain-language `definition` and a PDF `locator`) plus a 6-month fiscal-year-to-date series (`months[]`) with prior-year comparators. Status in file: 'Unaudited provisional actuals'. Fiscal year 2026–27. |
| `licence` | UNKNOWN — no licence for the CAG statement is recorded in the file or README |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `12434cf6f20af12a4400d6c1a9428766c14d8e888cbd30fb2a4e7a3bc196206e` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — extraction/refresh is supported by `scripts/fiscal_feed.py` and figures are manually reviewed per README, but no transform/parser version is recorded |
| `quality_status` | verified — for figures only (see the scope sentence in the evidence notes below); not citizen-ready: `display_name_ta` missing |
| `known_limitations` | - File `notes[]` (verbatim substance): the fiscal year starts 1 April and the first half includes time before the May 2026 change of government; the September statement mixes annual budget estimates with six-month provisional actuals (different time spans); total receipts include financing and cash-balance movements, while revenue receipts measure recurring income; Union tax devolution and grants are separate components; state-book receipts/expenditure do not establish a scheme's beneficiary payments or outcomes, and a slower budget share alone cannot demonstrate a delay; independently rounded components can differ by ₹0.01 crore from a printed total; the source marks salary and subsidy actuals as under compilation — those values are missing.<br>- Unaudited provisional actuals: figures may be revised in later statements.<br>- Manual monthly refresh only; the snapshot can silently age if nobody runs the review cycle (Phase 0 inventory). `scripts/fiscal_feed.py --discover` fails closed if the CAG index layout changes. |
| `owner_reviewed_by` | UNKNOWN — the file records `reviewed: 2026-11-19` but names no reviewer |

**Evidence notes:** Scope of the `verified` status: verified = figures reconciled to the cited PDF (hash + check-release + build reconciliation) on 2026-11-19; §6.2 fields listed UNKNOWN remain open. This is the strongest-evidenced dataset in the repo: the embedded `source` block carries publisher, PDF URL, the CAG index URL (https://cag.gov.in/ae/tamil-nadu/en, link text 'Monthly Key Indicator'), a page-level locator, and the source PDF's own SHA-256 `09db0cdbbdaf30f8eef1aa3537705394041d5e22656d51f6d8e96bf15eec51ae` — that hash is the upstream PDF's, distinct from this register's snapshot-file hash above. `scripts/fiscal_feed.py --check-release` asserts the release digest and supported figures match a downloaded PDF, and `scripts/build.py` reconciles metric actuals against the last month and checks that revenue components sum to revenue receipts. README documents a manual monthly review cycle.

## 8. ministers.json — Council of Ministers roster

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.civic.council-of-ministers.v1 |
| `display_name_en` | Tamil Nadu Council of Ministers roster snapshot |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher field; per-record sources cite the Tamil Nadu Government Gazette, Lok Bhavan and a secondary transcription (see notes) |
| `official_source_url` | UNKNOWN — no single URL; per-record `sources[]` include the Gazette PDF https://stationeryprinting.tn.gov.in/extraordinary/2026/264_Ex_I_2026.pdf (all 35 records) |
| `source_document_title` | Tamil Nadu Government Gazette, Council of Ministers and allocated subjects |
| `source_document_date` | UNKNOWN — the Gazette locator in the Chief Minister's record cites 'G.O. Ms. No. 366, seniority and portfolio table, 30 May 2026'; per-record `asOf` dates are 2026-10-10 (34 records) and 2026-10-15 (1 record) |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state (with per-record `district`/`area` of the member's constituency) |
| `geography_code_scheme` | `constituencyNo` linking to `assembly.json` seats; district linkage is by name string |
| `frequency` | UNKNOWN |
| `unit` | records (persons) |
| `definition` | One record per minister (35): `id`, `name`, `office`, `portfolio`, `area`, `district`, `party`, `constituencyNo`, `asOf`, `standing`, and per-record `sources[]`. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `30e0ae2667f04731417b8cc589165604573c6058db269576dc4371c5540cf14f` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Portfolios and membership change by Gazette notification; no refresh cadence or owner is recorded.<br>- Part of the evidence chain is a secondary transcription (tamilnadudata.org), not the Gazette alone.<br>- No Tamil names are present. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 35. Source entries: 79 across 6 unique URLs, including Gazette 'minister name correction' documents — 3 distinct documents cited by 8 records in total (6 records citing 316A_Ex_I_2026.pdf, 1 citing 347_Ex_I_2026.pdf, 1 citing 438_Ex_I_2026.pdf) — and a Lok Bhavan page cited by 1 (the Chief Minister, whose `standing` reads 'Chief Minister confirmed by Lok Bhavan'). Every record also cites Tamil Nadu Data's Assembly cabinet transcription (secondary source).

## 9. officers.json — Civil service officers roster (IAS/IPS)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.civic.civil-service-officers.v1 |
| `display_name_en` | Civil service officers — Tamil Nadu cadre snapshot (IPS and IAS) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher field; sources are the Ministry of Home Affairs IPS Civil List 2026 (260 records) and a Tamil Nadu Government Gazette notification (11 records) |
| `official_source_url` | https://ips.gov.in/Empanelment/CivilList2026.pdf (embedded, with page fragments, on the 260 IPS records) |
| `source_document_title` | Ministry of Home Affairs IPS Civil List 2026 |
| `source_document_date` | UNKNOWN — per-record `asOf` is 2026-01-01 for the 260 civil-list records and 2026-10-16 for the 11 Gazette records (Gazette locator: 'Tamil Nadu Government Gazette, 4 November 2026, G.O. Ms. No. 678' — the `asOf` and the Gazette date in the locator differ, and the repo does not reconcile them) |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state (cadre) — `area` is 'Tamil Nadu cadre' or a posting area |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN |
| `unit` | records (persons) |
| `definition` | One record per officer (271): `id`, `name`, `office`, `area`, `service` (IPS: 260; IAS: 11), `asOf`, `standing` ('Civil-list snapshot' for the civil-list records), and per-record `sources[]`. `scripts/build.py` asserts every officer record has a name, an `asOf` and HTTPS sources with title and locator. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `87e93185af133e9bc2688971017ad10be8d50c5906bbed689ecb43b8724260f5` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - A civil list shows cadre membership and the posting recorded at list time; transfers and deputations after the snapshot are not captured. The officers UI (src/geography.js) warns that cadre membership and the office responsible for a local case require different evidence.<br>- The 11 IAS records rest on a single Gazette notification rather than the IAS civil list itself.<br>- No refresh cadence or owner is recorded. No Tamil names are present. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 271 (260 IPS + 11 IAS). Source entries: 271 across 26 unique URLs (civil-list page fragments). The companion `service-directories.json` lists the underlying IAS/IPS/IIS registers.

## 10. release.json — Combined release bundle (generated)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.release.combined-snapshot.v1 |
| `display_name_en` | Combined release snapshot (generated bundle of the other datasets) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — generated by this repository's build; no publisher is named in the file |
| `official_source_url` | UNKNOWN — no single source; provenance is inherited from the component datasets in this register |
| `source_document_title` | UNKNOWN |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN — inherits component coverage (widest evidenced span: finance 2026-04-01 to 2026-09-30); no bundle-level coverage is declared |
| `coverage_end` | UNKNOWN |
| `geography_level` | state and district (mixed, inherited) |
| `geography_code_scheme` | Inherited: district slug IDs and constituency numbers from the component datasets |
| `frequency` | UNKNOWN — regenerated by `scripts/build.py` on each build |
| `unit` | UNKNOWN — mixed, inherited from component datasets |
| `definition` | Generated object with 12 keys — `finance`, `schemes`, `sectors`, `context`, `works` (work + welfare-local merged, 8 records), `community` (0), `assembly` (234), `ministers` (35), `districts` (38), `district-map`, `officers` (271), `service-directories` (3) — written by `scripts/build.py` and embedded into `dist/index.html` for the app and the deterministic agent. |
| `licence` | UNKNOWN — mixed/inherited; the only licence evidenced for any component is the district map's ODbL 1.0 |
| `use_restrictions` | UNKNOWN — inherited from component datasets |
| `source_hash_sha256` | `ca39d6fb8e3940a469e2774178593efa042736848417cbff24081b5c45817f90` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — produced by `scripts/build.py`; no version identifier is recorded |
| `quality_status` | needs_review |
| `known_limitations` | - Derived bundle: its quality can be no better than its weakest component (several components are `needs_review`, and 16 sector observations are explicitly unverified).<br>- Because the bundle is regenerated on every build, its snapshot hash changes whenever any component changes; cite component datasets, not the bundle, for provenance. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Generated file — do not edit by hand. `scripts/build.py` validates relationships before writing it (unique IDs, every scheme/sector/work/community record has sources with http(s) URL and locator, finance reconciliation, 38-district map/district ID match, 234 assembly seats numbered 1–234, officer source checks). Note the key names differ from file names: `works` merges `work.json` + `welfare-local.json`, and `community` is `community-evidence.json`.

## 11. schemes.json — Schemes / programmes editorial register

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.programmes.schemes-register.v1 |
| `display_name_en` | Schemes and programme commitments register (editorial) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; each scheme record cites its own mix of official and non-official sources (see notes) |
| `official_source_url` | UNKNOWN — no single URL; 27 source entries across 23 unique URLs |
| `source_document_title` | UNKNOWN — per-scheme titles include Gazette notifications, DIPR press releases, budget speech and manifesto documents |
| `source_document_date` | UNKNOWN — per-scheme `period` strings span '2026 election commitment' to 'Gazette notification 17 November 2026' and 'Launch reported 19 November 2026'; no normalised document dates |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state (schemes are statewide; district delivery appears in `welfare-local.json`) |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN |
| `unit` | records (schemes); amounts appear inside prose fields in ₹ |
| `definition` | One record per scheme/commitment (12): `id`, `name`, `sector` (free-text), `stage` (Announced / Operational / Delivered / Ordered / Budgeted), `period`, `detail`, `reason` (evidence assessment), `next` (what evidence would settle the status) and `sources[]`. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `bab71b9fc6bf6d4a4711512bb528c5a2baa03e17e411736763985d2cc093f989` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Editorial register, not an official scheme list: `stage` and `reason` are the project's assessments of the cited evidence, and several rest partly on non-official mirrors/transcriptions.<br>- A manifesto pledge is evidence of a commitment, not of a notified scheme; the magalir-2500 record itself states no government order setting the ₹2,500 rate was located by 19 November 2026.<br>- No per-scheme budget, release, utilisation or beneficiary figures are structured in this file; amounts exist only in prose. No Tamil scheme names are structured (one name is a transliteration). |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 12 schemes (magalir-2500, magalir-1000, domestic-power, universal-pds, kamarajar-breakfast, vettri-payanam, gold-ring, annapoorani-lpg, vetri-magalir, pds-wheat-pilot, vetri-laptops, annan-seer). Source quality is mixed by design: some records cite a party election manifesto and its PDF mirror (a commitment, not a government record), independent transcriptions of press releases, and document mirrors; DIPR sources annotated 'publisher link; retrieval timed out' are 5 entries across 5 of the 12 scheme records (magalir-2500, magalir-1000, vettri-payanam, annapoorani-lpg, vetri-laptops — one entry each).

## 12. sectors.json — Sector indicators

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.sectors.indicators.v1 |
| `display_name_en` | Sector indicators for Tamil Nadu (one headline metric per sector) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; each sector record names an `agency` (e.g. National Statistical Office, Ministry of Education, Principal Accountant General (A&E) Tamil Nadu) and cites that body's publication |
| `official_source_url` | UNKNOWN — no single URL; 30 source entries, each unique |
| `source_document_title` | UNKNOWN — per-sector titles, e.g. 'PLFS quarterly bulletin', 'UDISE+ tables via Rajya Sabha Q2133' |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state (one sector, `housing`, also carries 3 district rows in `districtRows[]`) |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | per-sector `frequency` field (mixed: Quarterly, Annual, Monthly, 'Live portal and dated releases', 'Irregular dated releases', 'Annual rolling estimates', 'Review with next source release', etc.) |
| `unit` | per-sector `metric`/`value` strings (mixed: %, MW, cases, lakh, crore, per lakh live births, etc.) |
| `definition` | One record per sector (29): `id`, `name`, `agency`, `metric`, `value` (string, sometimes null), `period` (free-text), `interpretation`, `target` (mostly null), `next`, `frequency` and `sources[]`. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `0b809049e7e3735fe30868a6fdd26f548ab6b3c23688fa622847fc71c316039b` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - 16 of 29 sector observations are explicitly unverified in the file itself (`value: null`, 'Observation unverified') — they are placeholders for a metric definition, not measurements, and must never be displayed as figures.<br>- Periods and frequencies are free-text and mutually inconsistent in format (financial years, crop/school years, single dates, multi-year ranges such as 2021–23), so cross-sector period comparison is unsafe without the per-record `interpretation`.<br>- Values are stored as formatted strings (e.g. '5.0%', '30,401.01 MW', '6,71,783'), not numbers, so no arithmetic should be done on them without re-parsing against the cited source. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 29 sectors. 13 records carry a value; 16 carry `value: null` with period 'Observation unverified' (industry, transport, environment, social, nutrition, fisheries, tourism, digital, pollution, police-fire, disability, disaster, pds, culture, sports, grievance — of these, the ones with null value are exactly the 'Observation unverified' set). One sector (housing) carries `districtRows[]` with 3 district-level rows.

## 13. service-directories.json — Civil service directory links

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.civic.service-directories.v1 |
| `display_name_en` | Civil service registers directory (IAS / IPS / IIS links) |
| `display_name_ta` | UNKNOWN |
| `publisher` | Per-record `publisher`: Department of Personnel and Training (IAS), Ministry of Home Affairs (IPS), Ministry of Information and Broadcasting (IIS) |
| `official_source_url` | Per-record `url`: https://iascivillist.dopt.gov.in/ (IAS), https://www.ips.gov.in/ips_civillist.aspx (IPS), https://www.mib.gov.in/en/connect/indian-information-service-page (IIS, plus `accessUrl` https://iis.mib.gov.in/) |
| `source_document_title` | Per-record `name`: Indian Administrative Service / Indian Police Service / Indian Information Service |
| `source_document_date` | UNKNOWN — `asOf` is 2026-01-01 for IAS and IPS; the IIS record's `asOf` is explicitly null (present-and-null), not absent |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | state (Tamil Nadu cadre sections of Union registers) |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN |
| `unit` | records (directory links) |
| `definition` | A link directory of 3 records: `id`, `name`, `publisher`, `url`, `asOf`, `scope` (a prose note on what the register covers and its limits); the IIS record adds `accessUrl`. |
| `licence` | UNKNOWN |
| `use_restrictions` | The IIS record's `scope` notes the complete directory requires officer login; the IAS/IPS scopes note cadre-vs-posting limits (see limitations). |
| `source_hash_sha256` | `1ef0ed5128f689fa6a7110152fd54c837ce1d56efe4b4a47974808306bb667dd` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Link directory only: contents of the linked registers are not snapshotted here, so link rot or register updates change what a reader finds without any change to this file.<br>- Recorded scope limits: the IAS list includes members on deputation and a district collector listing is what identifies a specific posting; district police appointments can include State Police Service officers not in the IPS list; there is no Tamil Nadu state cadre for the IIS. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 3. This file is a directory of registers, not a roster; the rosters derived from two of these registers live in `officers.json` and `districts.json`.

## 14. welfare-local.json — Local welfare delivery cases

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.cases.welfare-local.v1 |
| `display_name_en` | Local welfare delivery records (editorial cases) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; each case cites its district administration release (Virudhunagar, Coimbatore, Tiruvallur district sites) |
| `official_source_url` | UNKNOWN — per-case URLs on district `nic.in` sites (3 unique URLs) |
| `source_document_title` | UNKNOWN — per-case titles, e.g. 'Virudhunagar district distribution release' |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | district |
| `geography_code_scheme` | District linkage by district name string; scheme linkage by `schemeId` slug validated against `schemes.json` by `scripts/build.py` |
| `frequency` | UNKNOWN — ad hoc editorial cases; no schedule is recorded |
| `unit` | per-case `amount` strings (counts/units in prose, e.g. '3,098 children · one 1 g gold ring each') |
| `definition` | Editorial case records (3) with the same shape as `work.json`: `id`, `schemeId`, `district`, `locality`, `title`, `responsibleOffice`, `period`, `basis`, `amount`, `claim`, `events[]`, `interval`, `failure`, `gaps[]`, `sources[]`. Merged with `work.json` into `release.json`'s `works` by `scripts/build.py`, which asserts each case links to exactly one scheme or sector and carries sources. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `abd17bd4aecc6e12824c405b68b7ddefdb972fc8fd406716a4d8123b6755e84b` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Very small, illustrative sample (3 cases): not a representative register of local welfare delivery.<br>- Claims rest on district press/distribution releases (the publishing office's own account), with no independent verification recorded in the file.<br>- `events[]` is empty for these cases, so no dated event chain exists for them. |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 3 (virudhunagar-gold-rings, coimbatore-rathinapuri-breakfast, tiruvallur-vedanginallur-bus). Each case records its own `gaps[]` — e.g. the Virudhunagar case notes the release gives a district total with no facility breakdown, eligible denominator or outstanding-claims count.

## 15. work.json — Local works / audit cases

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.cases.local-work.v1 |
| `display_name_en` | Local works and audit records (editorial cases) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — no single publisher; cases cite Tamil Nadu eProcurement and the CAG Tamil Nadu State Finances Audit 2024–25 |
| `official_source_url` | UNKNOWN — per-case URLs (3 unique): tntenders.gov.in tender pages and https://www.digitalreports.cag.gov.in/sfar/tamilnadu/chapter/2 |
| `source_document_title` | UNKNOWN — per-case titles, e.g. 'CAG · Tamil Nadu State Finances Audit 2024–25', 'Tamil Nadu eProcurement · Basin Bridge DPR' |
| `source_document_date` | UNKNOWN |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | UNKNOWN |
| `coverage_end` | UNKNOWN |
| `geography_level` | district and state (2 cases are statewide: jjm-fund-handoff, housing-unspent) |
| `geography_code_scheme` | District linkage by district name string; sector linkage by `sectorId` slug validated against `sectors.json` by `scripts/build.py` |
| `frequency` | UNKNOWN — ad hoc editorial cases; no schedule is recorded |
| `unit` | per-case `amount` strings (₹ amounts or counts in prose) |
| `definition` | Editorial case records (5) with the same shape as `welfare-local.json`: `id`, `sectorId`, `district`, `locality`, `title`, `responsibleOffice`, `period`, `basis`, `amount`, `claim`, `events[]` (with dated, timezone-qualified timestamps and observed/scheduled kinds), `interval`, `failure`, `gaps[]`, `sources[]`. Merged into `release.json`'s `works` by `scripts/build.py`. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `23ed211834b52beb3a26ae925a35bcad0a1ca20dcd192dd2919c92f589cc2ea9` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN |
| `quality_status` | needs_review |
| `known_limitations` | - Very small, illustrative sample (5 cases): not a works register.<br>- Tender/audit documents evidence specific stages only (notice, audit finding); the cases' own `gaps[]` and `failure` fields record that award, payment and completion evidence is missing — a tender value is not money spent.<br>- Periods are free-text and span different bases (tender window Oct–Nov 2026; audit through FY 2024–25; Feb 2024–Mar 2025). |
| `owner_reviewed_by` | UNKNOWN |

**Evidence notes:** Record count: 5 (basin-bridge-dpr — Chennai/transport; kakkivadanpatti-drain — Virudhunagar/water; jjm-fund-handoff — statewide/water; housing-unspent — statewide/housing; chennai-autism-centre — Chennai/social). Each case lists explicit `gaps[]` (e.g. Basin Bridge: 'Award and work order', 'Consultant hours and invoice', 'Accepted report and payment voucher').

## 16. detection.json — Problem-detection flags, grant health and money chain (Phase 2)

| §6.2 field | Value |
|---|---|
| `dataset_id` | tn.detection.problem-detection.v1 |
| `display_name_en` | Problem-detection flags, grant health cards and CSS/SNA money chain (derived) |
| `display_name_ta` | UNKNOWN |
| `publisher` | UNKNOWN — derived inside this repository; the underlying publishers are named per evidence entry (Comptroller and Auditor General of India; Parliament of India (Lok Sabha); Press Information Bureau; Jal Jeevan Mission / JJM-IMIS) |
| `official_source_url` | UNKNOWN — no single URL; the primary source is the SFAR 2023-24 executive summary https://cag.gov.in/webroot/uploads/download_audit_report/2025/5_Executive-Summary-068f705993d63b5.26103778.pdf, with per-flag `evidence[]` URLs |
| `source_document_title` | UNKNOWN — multiple embedded titles; the most frequent is 'State Finances Audit Report 2023-24 (Report No. 2 of 2025), Executive Summary' |
| `source_document_date` | UNKNOWN — the SFAR 2023-24 was tabled 17 October 2025 (recorded in the `audit-report-timeliness` flag); no day-level publication date is recorded for the other source documents |
| `retrieved_at_utc` | UNKNOWN |
| `coverage_start` | 2022-23 (earliest flag series period; one gap card also carries a clearly labelled 2013-18 historical benchmark) |
| `coverage_end` | 2024-25 (the chain's all-CSS release series; all flags proper end at 2023-24) |
| `geography_level` | state |
| `geography_code_scheme` | UNKNOWN |
| `frequency` | UNKNOWN — hand-maintained snapshot (`reviewed: 2026-11-20`); no refresh schedule is recorded |
| `unit` | ₹ crore (`amountAtRiskCr` and most `series` values); ratio series carry their own `unit` per entry (e.g. '% of GSDP', '% of revenue expenditure') |
| `definition` | Derived detection layer for Phase 2 P0 items 1, 2, 4 and 5. Top level: `reviewed`, `scope`, `flags[]`, `grantHealth[]`, `chain{}`. Each of the 16 flags has `id`, `title`, `kind` (exception / obligation), `surfaces` (exceptions / obligations), `rule`, `thresholdSource`, `epistemicLabel` (rule_breached / inconsistency / missing_evidence / risk_signal), `responsibleUnit`, `amountAtRiskCr` (number or null), `amountNote`, `period`, `firstFlagged`, `persistence`, optional `series[]` and optional `gap`, and `evidence[]` of {title, publisher, url, locator}. The 4 grant-health cards have `id`, `title`, `rule`, `thresholdSource`, `status` (flagged / gap), `series[]`, `summary`, `gap`, `evidence[]`. The chain has state anchors and one scheme (Jal Jeevan Mission) with 5 hops (allocated, released_centre, received_state, transferred_sna, spent), each hop with a `status` of evidenced / point_evidence / not_published. |
| `licence` | UNKNOWN |
| `use_restrictions` | UNKNOWN |
| `source_hash_sha256` | `ac200dac823e8f64fadea1a51e46ecaad18ea51c0e920844eaabeb5a432df748` (snapshot hash — see the global snapshot-hash convention above) |
| `transform_version` | UNKNOWN — validated by `scripts/build.py` and `tests/test_detection.py`; no version identifier is recorded |
| `quality_status` | needs_review |
| `known_limitations` | - Derived dataset, not a primary source: every figure is a CAG-reported (or Parliament/PIB/JJM-IMIS-reported) value with its epistemic label; a `risk_signal` is a pattern, not a finding, and must never be displayed as a breach.<br>- Executive-summary granularity: where the SFAR executive summary does not name a grant, head or Controlling Officer, the flag's `responsibleUnit` says so and a `gap` names the Appropriation Accounts / full-report extraction as the next step. Per-grant cards do not yet exist.<br>- One card (`grant-health-persistent-savings`) is an evidence-gap card: its only benchmark (26 grants + 4 appropriations, 2013-18, SFAR 2017-18) is labelled 'index-only, historical benchmark' in the data itself.<br>- SNA transfer totals (₹13,487.29 crore Centre share + ₹12,198.81 crore State share) are snippet-corroborated only and are encoded as a point-evidence gap with `valueCr: null`, never as values; a fetch of the SFAR 2023-24 executive summary PDF failed on 2026-11-20, so they could not be verified there.<br>- The JJM chain rests on JJM-IMIS Format C16 as opened for the PFMS inventory (2026-11-20) plus PIB answers seen at snippet level; the file carries the inventory's year-labelling caution verbatim in the scheme's `yearLabellingCaution` field. The Lok Sabha UQ 142 release totals were likewise seen in search-result text, not opened as a PFMS report.<br>- Press-reported figures (notably the TN MGNREGA social-audit 2024-25 figures in the Phase 2 research) are excluded by rule and asserted absent by `tests/test_detection.py`.<br>- TANGEDCO non-additivity: CAG's reported figures do not sum: collected − remitted = ₹527.28 crore, which is ₹19.85 crore above the reported retained ₹507.43 crore; the retained figure is quoted as reported, not derived.<br>- Audit-report timeliness label: the `audit-report-timeliness` flag keeps the label `missing_evidence` because the 18-month IBP figure is a benchmark, not a legal rule; the flag's note states the SFAR was tabled ≈18.5 months after year-end, just beyond the IBP 18-month outer limit (17 days past the 30 September 2025 date). |
| `owner_reviewed_by` | UNKNOWN — the file records `reviewed: 2026-11-20` but names no reviewer |

**Evidence notes:** Record counts: 16 flags (5 rule_breached, 6 risk_signal, 4 missing_evidence, 1 inconsistency; 13 kind=exception, 3 kind=obligation; surfaces: 13 flags on the exceptions surface, 4 on the obligations surface and 0 on the grants surface — the `grants` surface was removed in Round 2 remediation — with `unregularised-excess-expenditure` single-sourced across both the exceptions and obligations surfaces), 4 grant-health cards (3 flagged, 1 gap) and 1 chain with 1 scheme (Jal Jeevan Mission; 5 hops, of which received_state and transferred_sna are `not_published`). Figures were taken only from the SFAR 2023-24 and 2022-23 executive summaries as verified in the Phase 2 research report and from the PFMS inventory note of 2026-11-20; see `docs/DATA_INTEGRITY_LOG.md` for the companion re-verification of the pre-existing datasets. `scripts/build.py` validates this file on every build (unique IDs across flags and cards, epistemic-label enum, HTTPS evidence with title and locator, non-empty rule / thresholdSource / responsibleUnit / persistence, `amountAtRiskCr` number-or-null) and publishes it in `release.json` under the `detection` key.

## Gaps — §6.2 fields missing across datasets

Fields missing for **all 16** datasets:

- `display_name_ta` — no Tamil name exists for any dataset in the repo (see rules above). This is also the TN-008 localisation gap recorded in the Phase 0 inventory.
- `retrieved_at_utc` — no retrieval timestamp is recorded anywhere; only review dates (`reviewed`) and per-record evidence dates (`asOf`) exist, and they are not the same thing.
- `owner_reviewed_by` — review dates exist for finance/context; no reviewer identity is recorded for any dataset.
- `transform_version` — no parser/transform version string exists for any dataset. The nearest evidence is the evidence schema's `schemaVersion: 1` (community-evidence) and the geoBoundaries pinned download commit (district-map).
- `source_document_date` — UNKNOWN in every entry: no dataset records a (day-level) source document publication date; per-record `asOf` dates are evidence dates, not document dates.

Fields missing for **most** datasets:

- `licence` — evidenced for exactly 1 of 16 datasets (district-map: ODbL 1.0). The other 15 record no licence, so reuse rights are UNKNOWN for them, including for the CAG finance statement.
- `use_restrictions` — evidenced only for district-map (ODbL attribution / indicative boundaries), community-evidence (CONTRIBUTING.md submission rules) and service-directories (register scope notes). UNKNOWN for the other 13.
- `official_source_url` / `source_document_title` as *single* values — most files are multi-source collections whose records each carry their own `sources[]`; there is no dataset-level source document, and per-record `asOf` dates are evidence dates, not document publication dates. Only finance and district-map have a single identifiable source document.
- `publisher` — UNKNOWN for 12 of 15 datasets (alerts, assembly, community-evidence, context, districts, ministers, officers, release, schemes, sectors, welfare-local, work). A publisher is evidenced only for finance (Principal Accountant General (Accounts & Entitlements), Tamil Nadu), district-map (geoBoundaries (gbOpen)) and service-directories (per-record publishers).
- `coverage_start` / `coverage_end` — declared only by finance (2026-04-01 → 2026-09-30). Every other dataset has, at best, free-text `period` strings or per-record `asOf` dates.
- `geography_code_scheme` — no canonical code scheme (LGD codes or equivalent) is used anywhere. Districts are identified by lowercase English slugs, assembly seats by `constituencyNo` 1–234, and district linkage in several files is by English name string (normalised in the UI by `placeKey()` in `src/geography.js`, which hard-codes several spelling variants — a sign the name-string linkage is fragile).
- `frequency` — declared only inside finance (monthly) and inside each sectors record (per-sector, free-text). All rosters and case files record no refresh frequency, and no dataset records a refresh *owner*.
- `unit` — declared only by finance (₹ crore). Sectors, schemes, work and welfare-local store amounts/values as formatted prose strings, so they cannot be aggregated safely.

Quality gaps:

- Only 1 of 16 datasets is `verified` under the rule used here (finance, for figures only); 15 are `needs_review`.
- 16 of 29 sector observations are explicitly unverified placeholders (`value: null`, 'Observation unverified').
- Assembly, ministers and (partly) officers rest partly on secondary transcriptions (tamilnadudata.org) rather than solely on the official roster/Gazette/civil list.
- Community-evidence is an implemented-but-empty pipeline (0 pending, 0 verified).
- Schemes, work and welfare-local are small editorial registers (12 / 5 / 3 records), not comprehensive official lists; their `stage`/`reason`/`claim` fields are project assessments of cited evidence.

No values in `dist/data/*.json` were changed to produce this register.
