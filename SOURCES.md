# Where the figures come from

We try to give every figure its source, page and date. Tell us if one is missing. Most sources are government and auditor papers. A few are newspapers or other public pages.

This is the short list. Every source, with its files and pages, is in [docs/SOURCES_FULL.md](docs/SOURCES_FULL.md).

**"Not found" means we looked and saw no reuse terms. "Not checked" means we have not read them. Neither one means yes.** This is our reading on 31 December 2026, not legal advice.

## Waiting for permission

| Source | Used for | Where it stands |
|---|---|---|
| Jal Jeevan Mission: tap tables (`ejalshakti.gov.in`) and survey reports (`jaljeevanmission.gov.in`) | Tap connections by village, water tests, surveys | Its main site [asks for permission first](https://jaljeevanmission.gov.in/website-policies), for copying and for links. **We asked by email on 30 December 2026. No reply yet.** If they object, we take the data out. [Full notice](data/village/README.md) |
| National Crime Records Bureau (`ncrb.mha.gov.in`) | Road deaths, 2024 | [Asks for permission first](https://www.ncrb.mha.gov.in/copyright-statement). **Not asked yet** |
| Lok Bhavan, and the two district sites we read (Tiruvallur, Dindigul) | Oath of office, district officers | Ask for permission first. **Not asked yet.** The other 36 district sites are not checked |

## Government and auditor papers

| Source | Used for | What it says about reuse |
|---|---|---|
| Comptroller and Auditor General (`cag.gov.in`) | Accounts, audit reports, monthly figures | [Free to reproduce](https://cag.gov.in/en/page-copyright) if accurate, not derogatory or misleading, and the source is named prominently. Not for other people's material |
| Tamil Nadu budget books 2025-26 (`karuvoolam.tn.gov.in`) | Income, departments, posts | [Terms](https://www.karuvoolam.tn.gov.in/web/tnta/terms-and-conditions) cover links and framing, not copying. The footer says all rights reserved |
| 2024-25 budget memorandum (`financedept.tn.gov.in`) | Posts | Not checked |
| Budget speech of 5 August 2026 | This year's plan | Read from a copy on a newspaper's website (DT Next), because the official address did not answer. Not found |
| Electricity white paper, June 2026 | Electricity companies | Read from a copy on a newspaper's website (Daily Thanthi). Its terms limit copying. They do not say if that covers a government paper |
| Tamil Nadu Gazette (`stationeryprinting.tn.gov.in`) | Orders, ministers | The Copyright Act, [section 52(1)(q)(i)](https://www.copyright.gov.in/Copyright_Act_1957/chapter_xi.html), allows reproducing Gazette matter except Acts. The site's own policy is not read yet |
| Press Information Bureau (`pib.gov.in`) | Dated central figures | [Says](https://www.pib.gov.in/ContentPage.aspx?menuid=137&reg=3&lang=1) material may be reproduced without prior approval if accurate and credited. It also says to get authority from the department or rights holder concerned. Not settled |
| State press office (`dipr.tn.gov.in`) | Scheme announcements | Not read: the site did not answer. Its [advertisement site](https://advtdipr.tn.gov.in/terms.php) asks for written permission |
| Other departments, Parliament, Election Commission, statistics | Single figures and lists | Mostly not checked. See the full list |

## Sources that are not official

| Source | Used for | Note |
|---|---|---|
| Newspapers and news agencies | Dated events | The terms we read (IANS, India Blooms, ETV Bharat, The Indian Express) limit copying, and The Indian Express also limits summaries. Others are not checked. We link, name the paper, and state only the fact |
| Tamil Nadu Data (`tamilnadudata.org`) | First copy of the member and minister lists | Reuse terms not found. To be replaced by an official list |
| TNTrack and Wikipedia | Copies of a few announcements, a few counts | To be replaced by official papers |

## Not made by us

| What | Licence |
|---|---|
| District map: geoBoundaries gbOpen India ADM2 (Pathways Data Pvt. Ltd., Local Government Directory), simplified | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Boundaries are indicative |
| Tamil names of villages: lists on Tamil Wikipedia, matched by a program, not checked by a person | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Tamil names of Assembly seats: Wikidata | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Photographs of ministers and members | Each has its own licence and credit: `data/people/photos.json` and [NOTICE.md](NOTICE.md) |
| Fonts | [SIL Open Font License 1.1](https://openfontlicense.org): `src/fonts/OFL.txt` |
| Chart code: Apache ECharts and the parts inside it | `src/vendor/LICENSES.txt` |

## Added by this project

These are ours. They do not come from any government.

- **Our own sums, headings and labels**, such as "Rule not kept, as we read the audit report", and the colours on the Chief Minister pages.
- **Our own questions, suggested orders and suggested dates** on the decision and Chief Minister pages.
- **Matches made by us**: budget lines to ministers, village names to Tamil lists.
- **Tamil translations**, made with AI. No Tamil editor has read them yet.
- **Six drawings made with AI**, labelled on the site. Tool and date: `data/scenes/scenes.json`.
- **3D scenes**, drawn by the project's own code: `src/village/scene.js`.
- **Two election symbols** on the Now and Chief Minister pages, drawn by this project as plain outlines. They only show which party governed. No party has any link to this site.

For the picture used when a village page is shared (`src/village/still.webp`), and for the small icons, we have no written record of how they were made.
