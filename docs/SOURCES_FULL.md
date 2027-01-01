# Every source, one section each

Read on 31 December 2026, with AI help. No person has checked this list yet. Every section has the same fields, so you can follow a figure back to its paper. The short list is in [SOURCES.md](../SOURCES.md).

To add a source, copy a section, fill in every field, and write "Not checked" where you did not look.

- Terms are in our own words, except one short quotation. Open the terms page before you rely on them.
- "Not found" means we looked and saw no reuse terms. "Not checked" means the terms were not read. Neither means yes.
- "By hand" means no script reads the source. A person or AI typed or copied the entry.
- "Shown on" comes from links in the built English pages.
- This is not legal advice.

## Legal note: Copyright Act 1957, section 52(1)(q)

Read at https://www.copyright.gov.in/Copyright_Act_1957/chapter_xi.html. This copy may not carry later amendments. The section lists acts that do not infringe copyright. Two matter here:

- (i) reproducing matter published in an Official Gazette, except an Act of a Legislature;
- (iii) reproducing a report of a committee, commission, council, board or similar body appointed by the Government, if it was laid before the Legislature and the Government has not prohibited it.

Whether a CAG report fits (iii) is a question for a lawyer. The section does not clearly cover budget books, web tables or press releases.

# A. Auditor and accounts

## 1. CAG: monthly accounts

- **Publisher and host:** Principal Accountant General (A&E), Tamil Nadu. `cag.gov.in`; files on `d1jmc0u14z2tmp.cloudfront.net`, which CAG's own site links to
- **What is taken:** Receipts, spending, deficits and borrowing, year to date, unaudited
- **Data files:** `data/accounts/monthly-accounts.json`; `dist/data/finance.json`; links in `data/village/village.json` and `dist/data/sectors.json`
- **Read by:** `scripts/monthly_accounts.py`, `scripts/fiscal_feed.py`
- **Shown on:** /finances/, /periods/, /moneymap/, /decide/, /cm/, /now/, /alerts/, /brief/, /sectors/, front page
- **Latest period:** November 2026 in `monthly-accounts.json` (from April 2010); September 2026 in `finance.json`
- **Format:** PDF with text. The August 2017 text is scrambled and not read
- **Find the original and the page:** Open https://cag.gov.in/ae/tamil-nadu/en/state-accounts-report?defuat_account_report_type=360 and choose the month. Each value stores its report and page. Compare the SHA-256 in `reports[]`
- **Reuse terms:** Free to reproduce. Must be accurate, not derogatory or misleading, with the source shown prominently. Not for third-party material
- **Terms page:** https://cag.gov.in/en/page-copyright (updated 14/10/2020). The Tamil Nadu office page has a Copyright Policy label that leads nowhere

## 2. CAG: Finance Accounts, Volumes I and II

- **Publisher and host:** CAG and Principal Accountant General (A&E), Tamil Nadu. `cag.gov.in`
- **What is taken:** Audited receipts and spending by head (Volume II); debt, guarantees, reserve funds and cash (Volume I)
- **Data files:** `data/accounts/finance-accounts.json`, `data/accounts/liabilities.json`; ids in `data/registry/sources.json`
- **Read by:** `scripts/finance_accounts.py`, `scripts/liabilities.py`; compiled by `scripts/accounts_history.py`
- **Shown on:** /moneymap/, /decide/, /cm/, /now/
- **Latest period:** 2024-25. Books read: 2017-18 to 2022-23, and 2024-25. The 2023-24 book is page images, so that year comes from the 2024-25 book
- **Format:** PDF with text
- **Find the original and the page:** Same CAG index, Finance Accounts. File names are in `BOOKS` in each script. Page numbers are PDF pages
- **Reuse terms:** As in section 1
- **Terms page:** https://cag.gov.in/en/page-copyright

## 3. CAG: Appropriation Accounts

- **Publisher and host:** CAG and Principal Accountant General (A&E), Tamil Nadu. `cag.gov.in`
- **What is taken:** Grant, spending, and saving or excess for each demand; named works whose money was withdrawn
- **Data files:** `data/accounts/appropriation-2024-25.json`, `data/accounts/unspent-works.json`; `works` in `data/village/village.json`
- **Read by:** `scripts/appropriation.py`; checked by `scripts/unspent_works.py verify`
- **Shown on:** /moneymap/ (with /moneymap/grants/), /works/, /decide/, /earlier/, front page
- **Latest period:** 2024-25
- **Format:** PDF with text, in thousands of rupees
- **Find the original and the page:** The address is `URL` in `scripts/appropriation.py`. The summary is PDF pages 8-28. Each work has its own `#page=`
- **Reuse terms:** As in section 1
- **Terms page:** https://cag.gov.in/en/page-copyright

## 4. CAG: State Finances Audit Reports

- **Publisher and host:** CAG. `cag.gov.in`, `digitalreports.cag.gov.in`
- **What is taken:** Fiscal-rule table, unsettled paperwork, arrears, off-budget borrowing, guarantees, flags
- **Data files:** `fiscal-rules.json`, `audit-followup.json` and `audit-history.json` in `data/accounts/`; `dist/data/detection.json`, `dist/data/work.json`; events in `data/people/chief-ministers.json`
- **Read by:** `scripts/fiscal_rules.py`, `scripts/audit_followup.py`, `scripts/audit_history.py`. `detection.json` and `work.json` are by hand
- **Shown on:** /moneymap/ (with /moneymap/rules/), /decide/, /exceptions/, /obligations/, /moneytrail/, /casebook/, /ministers/, /earlier/, /periods/, /cm/, /now/, /alerts/
- **Latest period:** 2024-25. Reports read: 2019-20 to 2024-25. The 2018-19 report is a scan and is not used
- **Format:** PDF with text; one web chapter
- **Find the original and the page:** 2024-25: https://www.digitalreports.cag.gov.in/states/tamilnadu/Tamilnadu.pdf plus `#page=`. Earlier years: `URLS` in `scripts/audit_history.py`. Give the table number and PDF page
- **Reuse terms:** As in section 1. No separate terms link on the `digitalreports` home page. See also the legal note, (iii)
- **Terms page:** https://cag.gov.in/en/page-copyright

# B. Tamil Nadu government papers

## 5. Budget books 2025-26

- **Publisher and host:** Finance Department, Government of Tamil Nadu. `karuvoolam.tn.gov.in`
- **What is taken:** Receipts (No. 60), state totals and borrowing (No. 62), every demand (No. 63), posts (No. 64, Appendix XV), demand books 1-55
- **Data files:** `data/budget/2025-26/*.json`; `data/registry/sources.json` and `observations/*.jsonl`; `data/accounts/this-government.json`; `docs/research/appendix_xv_*.csv`
- **Read by:** `scripts/budget_books.py`; compiled by `scripts/money_map.py` and `scripts/registry.py`; checked by `scripts/this_government.py verify`
- **Shown on:** /moneymap/, /departments/, /decide/, front page, `api/posts.csv`
- **Latest period:** Budget estimate 2025-26; posts at 31 December 2024
- **Format:** PDF with text. Names in Appendix XV were read by OCR and from page images, with AI help
- **Find the original and the page:** https://www.karuvoolam.tn.gov.in/web/tnta/budget-publication. The heading says RBE 2026-2027 but the link stamps are from April 2025, so use the year printed inside the book. Page numbers are PDF pages, except Appendix XV, which also gives printed pages
- **Reuse terms:** Not found. The terms page allows links without permission, asks to be told, and forbids framing. It says nothing about copying. The footer reserves all rights
- **Terms page:** https://www.karuvoolam.tn.gov.in/web/tnta/terms-and-conditions and https://www.karuvoolam.tn.gov.in/web/tnta/disclaimer

## 6. Finance Department site

- **Publisher and host:** Finance Department. `financedept.tn.gov.in`
- **What is taken:** Posts from the 2024-25 memorandum; the official address of the August 2026 speech
- **Data files:** `data/registry/sources.json`, `observations/*.jsonl`; `officialUrl` in `data/accounts/this-government.json`
- **Read by:** Compiled by `scripts/registry.py`
- **Shown on:** /departments/
- **Latest period:** Posts at 31 December 2023
- **Format:** PDF
- **Find the original and the page:** Printed pages 240-253. Use the archived copy in `snapshot`
- **Reuse terms:** Not checked. The site did not answer us
- **Terms page:** Not checked

## 7. Budget speech, 5 August 2026 (newspaper copy)

- **Publisher and host:** Government of Tamil Nadu. Copy hosted for DT Next on `images.assettype.com`
- **What is taken:** The 2026-27 plan: totals, debt, departments and promises
- **Data files:** `this-government.json` and `plan-2026-27.json` in `data/accounts/`; `data/village/village.json`; `dist/data/schemes.json`
- **Read by:** Checked by `scripts/this_government.py verify`
- **Shown on:** /now/, /cm/, /decide/, /records/, /welfare/, /works/, front page
- **Latest period:** Revised budget estimate 2026-27
- **Format:** PDF
- **Find the original and the page:** Compare the SHA-256 with `speech.sha256`. The main table is PDF page 108. Two addresses are in use (`q5sjjxhu`, `rxfmthp3`); only the first has a fingerprint
- **Reuse terms:** Not found
- **Terms page:** None found. https://www.dtnext.in/terms-and-conditions returned 404

## 8. Energy white paper, June 2026 (newspaper copy)

- **Publisher and host:** Energy Department, Government of Tamil Nadu. Copy hosted for Daily Thanthi on `images.assettype.com`
- **What is taken:** Electricity company figures
- **Data files:** `data/registry/sources.json`, `observations/energy.jsonl`
- **Read by:** Compiled by `scripts/registry.py`
- **Shown on:** /departments/
- **Latest period:** 31 March 2026
- **Format:** PDF
- **Find the original and the page:** Source id `tn-energy-white-paper-2026`. Each observation has a page. No official copy has been found
- **Reuse terms:** Daily Thanthi claims copyright, bars unauthorised copying, and allows personal, non-commercial extracts. It does not say if this covers a government paper it hosts
- **Terms page:** https://www.dailythanthi.com/terms-and-conditions

## 9. Department policy notes

- **Publisher and host:** Tamil Nadu departments. `cms.tn.gov.in`, `tnrd.tn.gov.in`
- **What is taken:** Offices, units and posts for Energy, HR&CE, Municipal Administration, Minorities, and Rural Development
- **Data files:** `data/registry/sources.json`, `observations/*.jsonl`
- **Read by:** Compiled by `scripts/registry.py`
- **Shown on:** /departments/
- **Latest period:** 2023-24 to 2026-27, by department
- **Format:** PDF
- **Find the original and the page:** Use `snapshot` where there is one. The page is on each observation
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 10. Tamil Nadu Government Gazette

- **Publisher and host:** Stationery and Printing Department. `stationeryprinting.tn.gov.in`
- **What is taken:** Ministers and subjects, Assembly vacancies, IAS appointments, the drought order, two scheme orders, electricity restructuring
- **Data files:** `data/people/portfolios.json`; `ministers.json`, `assembly.json`, `officers.json` and `schemes.json` in `dist/data/`; `data/village/village.json`; `data/registry/sources.json`
- **Read by:** By hand; portfolios checked by `scripts/people.py check`
- **Shown on:** /ministers/, /assembly/, /welfare/, /cm/
- **Latest period:** Extraordinary No. 538, 22 December 2026
- **Format:** PDF
- **Find the original and the page:** The issue number, part and year are in the file name, for example `extraordinary/2026/538_Ex_II_1_2026.pdf`
- **Reuse terms:** The site policy is a PDF and has not been read. Section 52(1)(q)(i) covers Gazette matter except Acts. See the legal note
- **Terms page:** https://www.stationeryprinting.tn.gov.in/portalpolicies.pdf (not read)

## 11. DIPR press releases

- **Publisher and host:** Department of Information and Public Relations. `dipr.tn.gov.in`
- **What is taken:** Scheme announcements; one condolence release
- **Data files:** `dist/data/schemes.json`, `dist/data/assembly.json`
- **Read by:** By hand. Five scheme citations (four files) are marked "retrieval timed out"
- **Shown on:** /welfare/, /assembly/, /brief/
- **Latest period:** 19 November 2026
- **Format:** PDF
- **Find the original and the page:** The release number and date are in the file name. The host timed out on 31 December 2026
- **Reuse terms:** DIPR's advertisement portal: free after written permission from the department concerned; accurate, not misleading, source shown. The terms on `dipr.tn.gov.in` itself were not read
- **Terms page:** https://advtdipr.tn.gov.in/terms.php

## 12. Tamil Nadu Electricity Regulatory Commission

- **Publisher and host:** TNERC. `tnerc.tn.gov.in`
- **What is taken:** Staff numbers and tariff orders for electricity companies
- **Data files:** `data/registry/sources.json`, `observations/energy.jsonl`
- **Read by:** Compiled by `scripts/registry.py`
- **Shown on:** /departments/
- **Latest period:** 2023-24
- **Format:** PDF
- **Find the original and the page:** Use the archived copy in `snapshot`. The page is on each observation
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 13. Tamil Nadu tenders

- **Publisher and host:** Government of Tamil Nadu eProcurement. `tntenders.gov.in`
- **What is taken:** Two tenders
- **Data files:** `dist/data/work.json`
- **Read by:** By hand
- **Shown on:** /casebook/, /alerts/, /brief/
- **Latest period:** November 2026 (tender reference)
- **Format:** Web page
- **Find the original and the page:** Search by tender ID. A saved link may expire
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 14. District administration sites

- **Publisher and host:** 38 district administrations on `nic.in`; also Chennai Corporation, two police pages and `tn.nic.in`
- **What is taken:** Collectors, police heads, local scheme releases, where to take a petition
- **Data files:** `districts.json`, `welfare-local.json`, `schemes.json` and `officers.json` in `dist/data/`; `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /geography/, /casebook/, /welfare/, /alerts/, /brief/
- **Latest period:** Postings at 19 November 2026 (Chennai police: 8 June 2026)
- **Format:** Web page; two PDFs
- **Find the original and the page:** `<district>.nic.in/about-district/whos-who/`. Record the date you read it
- **Reuse terms:** Two of 38 read (Tiruvallur, Dindigul). Both: permission first, by mail; accurate, not misleading, source shown prominently
- **Terms page:** https://tiruvallur.nic.in/website-policies/ and https://dindigul.nic.in/website-policies/

## 15. Tamil Nadu Legislative Assembly

- **Publisher and host:** Assembly Secretariat. `assembly.tn.gov.in`; list of business on `cms.neva.gov.in`
- **What is taken:** Members list, past Chief Ministers, list of business
- **Data files:** `dist/data/assembly.json`, `data/people/chief-ministers.json`, `data/registry/sources.json`
- **Read by:** By hand; checked by `scripts/periods.py check`
- **Shown on:** /assembly/, /periods/, /departments/
- **Latest period:** List of business dated 24 August 2026
- **Format:** Web page, PDF
- **Find the original and the page:** Match by constituency number, never by name alone. For past Chief Ministers use the archived copy
- **Reuse terms:** Not checked. The Assembly site timed out
- **Terms page:** Not checked

## 16. Lok Bhavan, Tamil Nadu

- **Publisher and host:** Office of the Governor. `lokbhavan.tn.gov.in`
- **What is taken:** The swearing-in and office of the Chief Minister
- **Data files:** `dist/data/context.json`, `dist/data/ministers.json`
- **Read by:** By hand
- **Shown on:** /method/, /ministers/
- **Latest period:** 15 October 2026
- **Format:** Web page
- **Find the original and the page:** The gallery page named in the record
- **Reuse terms:** Permission first, by mail; accurate, not misleading, source shown prominently
- **Terms page:** https://lokbhavan.tn.gov.in/website-policies/

## 17. Other state and central pages

- **Publisher and host:** `tn.gov.in`, `tn.data.gov.in`, `tncsc.tn.gov.in`, `nfsa.gov.in`, `dvac.tn.gov.in`
- **What is taken:** Department list, reference links, ration rules, one office holder
- **Data files:** `data/registry/sources.json`; `context.json`, `schemes.json` and `officers.json` in `dist/data/`
- **Read by:** By hand
- **Shown on:** /departments/, /welfare/. No link to `dvac` or `tn.data.gov.in` was found on an English page
- **Latest period:** Department list of 20 September 2024 (archived)
- **Format:** Web page
- **Find the original and the page:** Open the page. Use `snapshot` where there is one
- **Reuse terms:** Not checked
- **Terms page:** Not checked

# C. Union government and Parliament

## 18. Jal Jeevan Mission live tables

- **Publisher and host:** National Jal Jeevan Mission, Ministry of Jal Shakti. `ejalshakti.gov.in`
- **What is taken:** Homes and tap connections by habitation (Format J5), scheme money (Format C16), water tests, village certification
- **Data files:** `data/village/places/*.json` (37 districts), `data/village/village.json`, `data/accounts/two-records.json`, `dist/data/detection.json`
- **Read by:** `scripts/village_fetch.py`, run by hand; checked by `scripts/village.py check`
- **Shown on:** /village/, /cm/, /records/, /moneytrail/
- **Latest period:** Read on 27-28 December 2026. Water tests at 26 December 2026
- **Format:** Live web form. No permanent page for each village
- **Find the original and the page:** Open https://ejalshakti.gov.in/JJM/JJMReports/Physical/JJMRep_FHTCCoverage.aspx and choose state, district and block. Figures change, so record the date
- **Reuse terms:** Not found on this host's home or dashboard page, which show only copyright notices. The Mission's main site asks for permission (next section). **Permission was asked by email on 30 December 2026. No reply yet, as of 31 December 2026.** See `data/village/README.md`
- **Terms page:** None found on this host

## 19. Jal Jeevan Mission survey reports

- **Publisher and host:** Department of Drinking Water and Sanitation. `jaljeevanmission.gov.in`
- **What is taken:** Whether taps work, and water quality: state report 2024, Madurai report 2022
- **Data files:** `data/accounts/two-records.json`, `data/village/village.json`
- **Read by:** Checked by `scripts/two_records.py verify`
- **Shown on:** /records/, /now/, /cm/
- **Latest period:** Survey of August to October 2024
- **Format:** PDF
- **Find the original and the page:** Links and SHA-256 are in `two-records.json`. Page numbers are PDF pages
- **Reuse terms:** Permission first. The page says material "may be reproduced free of charge after taking proper permission", by mail. It must be accurate, not misleading, with the source shown prominently. A second paragraph bars copying in part or whole without the Department's permission. The page also asks for permission before linking to it. **Asked by email on 30 December 2026. No reply yet**
- **Terms page:** https://jaljeevanmission.gov.in/website-policies

## 20. Press Information Bureau

- **Publisher and host:** PIB, Ministry of Information and Broadcasting. `pib.gov.in`
- **What is taken:** Water, rural and urban housing, justice, livestock, maternal deaths, rural jobs, sanitation; scheme money
- **Data files:** `dist/data/sectors.json`, `dist/data/detection.json`, `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /sectors/, /moneytrail/, /brief/
- **Latest period:** July 2026
- **Format:** Web page
- **Find the original and the page:** Open the address with its PRID number. The annexure and row are in `locator`
- **Reuse terms:** The page says material may be reproduced without prior approval, if accurate and the source is shown prominently. It also says authority should be obtained from the department or copyright holder concerned. We have not settled which applies. Our translation from Hindi
- **Terms page:** https://www.pib.gov.in/ContentPage.aspx?menuid=137&reg=3&lang=1

## 21. NCRB: accidental deaths

- **Publisher and host:** National Crime Records Bureau, Ministry of Home Affairs. `ncrb.mha.gov.in`
- **What is taken:** Traffic deaths, chapter 1A
- **Data files:** `data/accounts/two-records.json`
- **Read by:** Checked by `scripts/two_records.py verify`
- **Shown on:** /records/
- **Latest period:** 2024
- **Format:** PDF
- **Find the original and the page:** Link, SHA-256 and PDF page are in `two-records.json`
- **Reuse terms:** Permission first. No copying in part or whole without the Bureau's prior permission. Download is allowed. No misleading use. Our translation from Hindi
- **Terms page:** https://www.ncrb.mha.gov.in/copyright-statement

## 22. Road Accidents in India

- **Publisher and host:** Ministry of Road Transport and Highways. `morth.gov.in`
- **What is taken:** Road accidents and deaths, Tamil Nadu
- **Data files:** `data/accounts/two-records.json`, `data/village/village.json`
- **Read by:** Checked by `scripts/two_records.py verify`
- **Shown on:** /records/, /now/, /cm/
- **Latest period:** 2025
- **Format:** PDF
- **Find the original and the page:** Link, SHA-256 and PDF page are in `two-records.json`
- **Reuse terms:** Not found. The site returned an empty page to a plain reader
- **Terms page:** Not found

## 23. Lok Sabha answer on scheme releases

- **Publisher and host:** Lok Sabha. `sansad.in`
- **What is taken:** Releases to the state under centrally sponsored schemes
- **Data files:** `dist/data/detection.json`
- **Read by:** By hand
- **Shown on:** /moneytrail/
- **Latest period:** 2024-25
- **Format:** PDF
- **Find the original and the page:** Unstarred Question 142, Annexure I, Tamil Nadu row
- **Reuse terms:** Not found on the home page as seen without a browser
- **Terms page:** Not checked further

## 24. Labour force survey (PLFS)

- **Publisher and host:** Ministry of Statistics and Programme Implementation. `mospi.gov.in`
- **What is taken:** Jobs figure
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** July-September 2026
- **Format:** PDF
- **Find the original and the page:** Table 5, page A-20, Tamil Nadu
- **Reuse terms:** Not found on the home page as seen without a browser
- **Terms page:** Not checked further

## 25. School dropout answer

- **Publisher and host:** Ministry of Education. `education.gov.in`
- **What is taken:** Secondary dropout rate
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** 2024-25 school year
- **Format:** PDF
- **Find the original and the page:** Rajya Sabha Question 2133, secondary column
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 26. Renewable power capacity

- **Publisher and host:** Ministry of New and Renewable Energy. `mnre.gov.in`
- **What is taken:** Installed capacity
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** 31 October 2026
- **Format:** PDF
- **Find the original and the page:** Tamil Nadu row, total capacity
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 27. Agricultural Statistics at a Glance

- **Publisher and host:** Ministry of Agriculture and Farmers Welfare. `desagri.gov.in`
- **What is taken:** Crop production
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** 2024-25 crop year
- **Format:** PDF
- **Find the original and the page:** Table 2.4(b), page 50
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 28. Maternal deaths bulletin

- **Publisher and host:** Census of India. `censusindia.gov.in`
- **What is taken:** A link for follow-up. No figure
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** 2022-24
- **Format:** Web page
- **Find the original and the page:** Catalogue entry 47151
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 29. Election results

- **Publisher and host:** Election Commission of India. `results.eci.gov.in`
- **What is taken:** May 2026 result; October 2026 by-elections
- **Data files:** `dist/data/context.json`, `dist/data/assembly.json`
- **Read by:** By hand
- **Shown on:** /method/, /assembly/
- **Latest period:** October 2026
- **Format:** Web page
- **Find the original and the page:** The result page named in the record
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 30. IPS Civil List

- **Publisher and host:** Ministry of Home Affairs. `ips.gov.in`
- **What is taken:** 260 officers in the state cadre
- **Data files:** `dist/data/officers.json`, `dist/data/service-directories.json`
- **Read by:** By hand
- **Shown on:** /officers/
- **Latest period:** 1 January 2026
- **Format:** PDF
- **Find the original and the page:** Civil List 2026, with `#page=` on each record
- **Reuse terms:** Not checked. The site refused the connection
- **Terms page:** Not checked

## 31. IAS and IIS directories

- **Publisher and host:** Department of Personnel and Training (`iascivillist.dopt.gov.in`); Ministry of Information and Broadcasting (`mib.gov.in`, `iis.mib.gov.in`)
- **What is taken:** Links only
- **Data files:** `dist/data/service-directories.json`
- **Read by:** By hand
- **Shown on:** /officers/
- **Latest period:** 1 January 2026 (IAS). No date for IIS
- **Format:** Web page
- **Find the original and the page:** Open the directory
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 32. Candidate series with no figure loaded

- **Publisher and host:** MoSPI (industries), `morth.nic.in`, Forest Survey, NSAP, `rchiips.org`, Fisheries, Tourism, Telecom, CPCB, `des.tn.gov.in`, `scd.tn.gov.in`, `cra.tn.gov.in`, `tnpds.gov.in`, `artandculture.tn.gov.in`, `sdat.tn.gov.in`, `cmhelpline.tnega.org`
- **What is taken:** Links only. 16 sectors have no value
- **Data files:** `dist/data/sectors.json`
- **Read by:** By hand
- **Shown on:** /sectors/
- **Latest period:** None. Marked "Observation unverified"
- **Format:** Mostly home pages
- **Find the original and the page:** First find a dated Tamil Nadu table from the publisher
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 33. Citizen guides

- **Publisher and host:** Central Information Commission (`cic.gov.in`), NALSA (`nalsa.gov.in`), CM Helpline (`cmhelpline.tnega.org`)
- **What is taken:** How to ask, appeal and get legal aid
- **Data files:** `data/village/village.json`, `dist/data/context.json`
- **Read by:** By hand
- **Shown on:** CM Helpline: /records/, /decide/, /earlier/, front page. No link to the other two was found on an English page
- **Latest period:** None
- **Format:** PDF, web page
- **Find the original and the page:** Links under `path` in `village.json`
- **Reuse terms:** Not checked
- **Terms page:** Not checked

# D. Map and pictures

## 34. District map: geoBoundaries

- **Publisher and host:** William & Mary geoLab, `geoboundaries.org`. Source: Pathways Data Pvt. Ltd. and `lgdirectory.gov.in`
- **What is taken:** 38 district outlines, simplified
- **Data files:** `dist/data/district-map.json`
- **Read by:** No converter is in the repository
- **Shown on:** /geography/, front page; simplified shapes on /assembly/ and /ministers/ where there is no photograph
- **Latest period:** 2021 boundaries (IND-ADM2-76128533)
- **Format:** GeoJSON turned into SVG
- **Find the original and the page:** https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/. The exact file is in `source.downloadUrl`
- **Reuse terms:** This boundary set is under ODbL 1.0. geoBoundaries asks for its name and a link, prominent on each page that uses the data
- **Terms page:** https://www.geoboundaries.org/#usage and https://opendatacommons.org/licenses/odbl/1-0/

## 35. Photographs: Wikimedia Commons

- **Publisher and host:** Each photographer or government office. `commons.wikimedia.org`
- **What is taken:** Nine portraits
- **Data files:** `data/people/photos.json`, `src/people/*.webp`
- **Read by:** Checked by `scripts/people.py check`
- **Shown on:** /assembly/, /ministers/
- **Latest period:** Taken from 2004 to 17 November 2026
- **Format:** Image, cropped or resized
- **Find the original and the page:** `page` in each record. All nine were opened, and the licences match
- **Reuse terms:** Three GODL-India, one CC0, two CC BY-SA 3.0, two CC BY-SA 4.0, one CC BY 4.0. Follow each file's own licence: credit, name the licence, and share alike where it says so
- **Terms page:** https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia

## 36. GODL-India (licence of three photographs)

- **Publisher and host:** Government of India. `data.gov.in`
- **What is taken:** A licence, not data. No figure on the site comes from data.gov.in
- **Data files:** `licenseUrl` in `data/people/photos.json`
- **Read by:** Checked by `scripts/people.py check`
- **Shown on:** /assembly/, /ministers/
- **Latest period:** Not applicable
- **Format:** Gazette PDF
- **Find the original and the page:** https://data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf (not opened)
- **Reuse terms:** From the Commons summary: free worldwide use, commercial or not, with changes allowed. Credit the provider, source and licence, with the address. Do not suggest endorsement. It excludes personal information, logos and third-party rights
- **Terms page:** https://www.data.gov.in/Godl (gave no licence text to a plain reader) and https://commons.wikimedia.org/wiki/Template:GODL-India

# E. Newspapers and other non-official pages

## 37. DT Next

- **Publisher and host:** DT Next. `dtnext.in`
- **What is taken:** Road works, breakfast scheme, an elevated road
- **Data files:** `this-government.json`, `two-records.json` and `unspent-works.json` in `data/accounts/`; `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /cm/, /decide/, /records/, /works/, /earlier/, /now/, front page
- **Latest period:** 19 November 2026
- **Format:** Web page
- **Find the original and the page:** Open the link, then look for the order behind the report. Record paper and date
- **Reuse terms:** Not found
- **Terms page:** https://www.dtnext.in/terms-and-conditions returned 404

## 38. IANS

- **Publisher and host:** Indo-Asian News Service. `ianslive.in`
- **What is taken:** Electric buses
- **Data files:** `data/accounts/this-government.json`, `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /cm/, /decide/, front page
- **Latest period:** 10 November 2026
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** No copying, republishing or derivative use without written authorisation
- **Terms page:** https://ianslive.in/terms-of-use

## 39. India Blooms

- **Publisher and host:** India Blooms. `indiablooms.com`
- **What is taken:** Gas cylinders and bus travel
- **Data files:** `data/accounts/two-records.json`, `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /records/, /now/, /cm/
- **Latest period:** 25 August 2026
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** No copying, and no making the content available, unless authorised
- **Terms page:** https://www.indiablooms.com/cms/copyright/

## 40. ETV Bharat

- **Publisher and host:** Ushodaya Enterprises. `etvbharat.com`
- **What is taken:** New special courts
- **Data files:** `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /cm/
- **Latest period:** November 2026, judged from the web address
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** All rights kept. Copying and publishing barred
- **Terms page:** https://www.etvbharat.com/terms-of-services

## 41. The Hans India

- **Publisher and host:** The Hans India. `thehansindia.com`
- **What is taken:** Gas cylinders
- **Data files:** `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /now/, /cm/
- **Latest period:** Date not checked
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** Only a rights-reserved notice was found
- **Terms page:** https://www.thehansindia.com/terms-and-conditions returned 404

## 42. MyChengai

- **Publisher and host:** MyChengai. `mychengai.com`
- **What is taken:** Special courts
- **Data files:** `data/village/village.json`
- **Read by:** By hand
- **Shown on:** /cm/
- **Latest period:** Date not checked
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** Only a rights-reserved notice was found
- **Terms page:** None found

## 43. The Indian Express

- **Publisher and host:** The Indian Express. `indianexpress.com`
- **What is taken:** A hospital statement on one member's death
- **Data files:** `dist/data/assembly.json`
- **Read by:** By hand
- **Shown on:** /assembly/
- **Latest period:** November 2026
- **Format:** Web page
- **Find the original and the page:** As in section 37
- **Reuse terms:** Personal, non-commercial use only. Other use needs written consent
- **Terms page:** https://indianexpress.com/terms-and-conditions/

## 44. Tamil Nadu Data

- **Publisher and host:** Tamil Nadu Data, not official. `tamilnadudata.org`
- **What is taken:** Assembly roster, cabinet, constituency index
- **Data files:** `dist/data/assembly.json`, `dist/data/ministers.json`
- **Read by:** By hand
- **Shown on:** /assembly/, /ministers/
- **Latest period:** 10 October 2026
- **Format:** Web page
- **Find the original and the page:** Compare with the official list it copies
- **Reuse terms:** Not found on the home or methodology page
- **Terms page:** None found

## 45. TNTrack

- **Publisher and host:** TNTrack, not official. `tntrack.org`
- **What is taken:** Copies, some translated, of four government releases
- **Data files:** `dist/data/schemes.json`
- **Read by:** By hand
- **Shown on:** /welfare/, /brief/
- **Latest period:** 18 November 2026
- **Format:** Web page
- **Find the original and the page:** Open the page, then the DIPR release it names
- **Reuse terms:** Facts may be used with a link back. Its name, logo, design and code are its own
- **Terms page:** https://tntrack.org/terms/

## 46. Wikipedia

- **Publisher and host:** Wikipedia contributors. `en.wikipedia.org`
- **What is taken:** The 2021 and 2026 changes of Chief Minister; five counts of revenue offices, marked unverified
- **Data files:** `data/people/chief-ministers.json`, `data/registry/observations/revenue-disaster-management.jsonl`
- **Read by:** By hand; checked by `scripts/periods.py check`; compiled by `scripts/registry.py`
- **Shown on:** /periods/, /departments/
- **Latest period:** Counts dated 23 November 2026
- **Format:** Web page
- **Find the original and the page:** Use it only to find an official record, then replace it
- **Reuse terms:** Text is under CC BY-SA 4.0
- **Terms page:** Footer of https://en.wikipedia.org/wiki/Chief_Minister_of_Tamil_Nadu

## 47. TVK election manifesto

- **Publisher and host:** Tamilaga Vettri Kazhagam. `tvkvijay.com`; copy on `truetamil.in`
- **What is taken:** One election promise
- **Data files:** `dist/data/schemes.json`
- **Read by:** By hand
- **Shown on:** /welfare/
- **Latest period:** April 2026
- **Format:** Web page, PDF
- **Find the original and the page:** Section B.1, printed page 35. A promise, not a government record
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 48. Copies on Scribd and a tender archive

- **Publisher and host:** `scribd.com`; `tenders.reclaimchennai.city`
- **What is taken:** One electricity billing circular; one tender notice
- **Data files:** `dist/data/schemes.json`
- **Read by:** By hand
- **Shown on:** /welfare/
- **Latest period:** Circular of 15 May 2026
- **Format:** Document page
- **Find the original and the page:** Look for the official papers: circular D.469/2026 and tender 2682323/WW-1(1)/2026
- **Reuse terms:** Not checked
- **Terms page:** Not checked

## 49. Internet Archive copies

- **Publisher and host:** Internet Archive. `web.archive.org`
- **What is taken:** Saved copies of eight registry papers and the Assembly's list of Chief Ministers
- **Data files:** `snapshot` in `data/registry/sources.json`; `data/people/chief-ministers.json`
- **Read by:** By hand
- **Shown on:** /periods/. The other copies are in the data only
- **Latest period:** Copies made from 2023 to 2025
- **Format:** PDF, web page
- **Find the original and the page:** Open `snapshot`. The original address is inside it
- **Reuse terms:** The first publisher's terms still matter. The Archive's own terms are not checked
- **Terms page:** Not checked

# F. Not data

## 50. Fonts, chart code and AI pictures

- **Publisher and host:** Makers of Noto Serif Tamil, Newsreader, Hanken Grotesk and Catamaran; Apache ECharts; pictures made with Google Gemini
- **What is taken:** Files shipped with the site
- **Data files:** `src/fonts/README.md`, `src/vendor/README.md`, `data/scenes/scenes.json`
- **Read by:** None
- **Shown on:** Across the site
- **Latest period:** ECharts 6.1.0; pictures of 26 December 2026
- **Format:** WOFF2, JavaScript, WebP
- **Find the original and the page:** The README beside the files
- **Reuse terms:** As recorded in this repository: fonts under SIL Open Font License 1.1, ECharts under Apache-2.0. Nothing is recorded for the pictures. Not checked on the web
- **Terms page:** https://openfontlicense.org (not opened)
