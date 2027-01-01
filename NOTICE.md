# NOTICE

Makkal Kanakku Tamil Nadu · மக்கள் கணக்கு தமிழ்நாடு
Copyright (c) 2026 Makkal Kanakku Tamil Nadu contributors

A volunteer project, made with a lot of help from AI. It is not a government website.

## The short answer

| What | Licence |
|---|---|
| Code: `scripts/`, `src/*.js`, `src/*.css`, `src/village/`, `service/`, `models/`, `tests/` | GNU AGPL 3.0 (`LICENSE`) |
| Our own words, and our own selection, arrangement and notes in the data | Creative Commons Attribution 4.0 (`LICENSES/CC-BY-4.0.txt`) |
| Everything listed under "What CC BY 4.0 does not cover" | Its own terms, not ours |

`REUSE.toml` gives the licence of each file. The full texts are in `LICENSES/`. If this page and `REUSE.toml` differ, tell us, and follow the stricter one until we fix it.

**How to credit us:** "Makkal Kanakku Tamil Nadu contributors, makkalkanakku.org, CC BY 4.0", with the date you copied it and what you changed. Credit the official source of each figure too.

## What CC BY 4.0 does not cover

We can only license what is ours. CC BY 4.0 does not cover:

- single facts and figures, which nobody owns
- words and tables taken from government papers
- the district map, village names, photographs, fonts and chart code listed below
- newspaper text, which we link to and do not copy
- government emblems, and party names or symbols
- the rights of the people shown in photographs
- the name Makkal Kanakku Tamil Nadu. You may say your work is based on ours. Do not present it as ours.

## Government records

The figures come from the Comptroller and Auditor General of India, the Tamil Nadu budget papers, the Tamil Nadu Gazette, the Jal Jeevan Mission, the Press Information Bureau, and department and district websites. Each figure names its source. What we know about each publisher's terms is in `SOURCES.md`.

We found no reuse licence for some of these, and have not checked others. We cannot give you permission on their behalf. These files are marked `LicenseRef-Source-Record`.

**Jal Jeevan Mission tables** (`data/village/places/`, `service/villages.json`): the publisher asks for permission before reuse. We asked by email on 30 December 2026. **No reply yet, as of 31 December 2026.** Our licence does not cover these tables. If the publisher objects, we take them out. Full notice: `data/village/README.md`.

## District map: ODbL 1.0

File: `dist/data/district-map.json`, and the copies inside `dist/index.html` and `dist/data/release.json`.

Contains information from geoBoundaries gbOpen India ADM2 (IND-ADM2-76128533; Pathways Data Pvt. Ltd. and Local Government Directory), which is made available here under the Open Database License (ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/

Changes: Tamil Nadu only, simplified, and drawn as flat shapes. The complete adapted database is `dist/data/district-map.json`, free to download. Boundaries are indicative.

## Names of places

- Tamil village and union names in `data/village/places/`: from lists on Tamil Wikipedia, by Tamil Wikipedia contributors, https://ta.wikipedia.org, CC BY-SA 4.0. Matched by a program; some were not matched. Page versions are recorded in the files where known.
- Tamil names of Assembly seats in `data/i18n/ta/00-names.json`: Wikidata labels, CC0 1.0. Six were set by hand.

## Photographs

All were resized, and all except the first were also cropped. If you change a CC BY-SA photograph, share your version under the same licence.

| File in `src/people/` | Shows | By | Licence | Source |
|---|---|---|---|---|
| `ac-12.webp` | C. Joseph Vijay | Prime Minister's Office | GODL-India | [Commons](https://commons.wikimedia.org/wiki/File:JosephVijay.jpg). We have not yet confirmed the original release |
| `ac-170.webp` | Chezhiaan Govi | Chathirathan | CC0 1.0 | [Commons](https://commons.wikimedia.org/wiki/File:Govichelian.jpg) |
| `ac-171.webp` | R. Vinoth | Chathirathan | CC BY-SA 3.0 | [Commons](https://commons.wikimedia.org/wiki/File:R_Vinoth.jpg) |
| `ac-173.webp` | Durai Chandrasekaran | Chathirathan | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:Durai_Chandrasekaran.jpg) |
| `ac-174.webp` | R. Vijaysaravanan | Chathirathan | CC BY-SA 3.0 | [Commons](https://commons.wikimedia.org/wiki/File:Vijay_Saravanan.jpg) |
| `ac-181.webp` | S. Regupathy | Government of India | GODL-India | [Commons](https://commons.wikimedia.org/wiki/File:S._Regupathy_in_2004_(cropped).jpg) |
| `ac-188.webp` | P. Viswanathan | Chathirathan | CC BY 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:%E0%AE%B5%E0%AE%BF%E0%AE%9A%E0%AF%81%E0%AE%B5%E0%AE%A8%E0%AE%BE%E0%AE%A4%E0%AE%A9%E0%AF%8D.png) |
| `ac-207.webp` | K.K.S.S.R. Ramachandran | Ministry of Health and Family Welfare | GODL-India | Link in `data/people/photos.json` |
| `ac-229.webp` | N. Thalavai Sundaram | Balurbala | CC BY-SA 4.0 | [Commons](https://commons.wikimedia.org/wiki/File:ThalavaiSundaram.jpg) |

A photograph does not mean that the person supports this project.

## Pictures made with AI

The six scenes in `src/scenes/` were made with AI and are labelled so on the site (`data/scenes/scenes.json`). We claim no more rights in them than the law gives us. Any rights we hold are under CC BY 4.0.

`src/village/still.webp`, the picture used when a village page is shared: we have no written record of how it was made.

## Fonts: SIL Open Font License 1.1

The files in `src/fonts/` were cut down to the letters in use. Full text: `src/fonts/OFL.txt`.

- Noto Serif Tamil: Copyright 2022 The Noto Project Authors (https://github.com/notofonts/tamil)
- Newsreader: Copyright 2020 The Newsreader Project Authors (http://github.com/productiontype/Newsreader)
- Hanken Grotesk: Copyright 2021 The Hanken Grotesk Project Authors (https://github.com/marcologous/hanken-grotesk)
- Catamaran: Copyright 2020 The Catamaran Project Authors (https://github.com/VanillaandCream/Catamaran-Tamil)

## Chart code: `src/vendor/charts-lite.js`

Full texts: `src/vendor/LICENSES.txt`.

- Apache ECharts 6.1.0, Apache License 2.0. Copyright 2017-2026 The Apache Software Foundation. This product includes software developed at The Apache Software Foundation (https://www.apache.org/).
- d3 code inside ECharts, BSD 3-Clause. Copyright 2010-2016 Mike Bostock.
- zrender 6.1.0, BSD 3-Clause. Copyright (c) 2017, Baidu Inc.
- tslib 2.3.0, 0BSD. Copyright (c) Microsoft Corporation.

We bundled and shortened these files.

## Built files

`dist/index.html` and `dist/data/release.json` hold several of the things above in one file. Each part keeps its own licence. To reuse one part, take it from its own file.

## Found a mistake?

If something here is yours and the credit or licence is wrong, tell us through the route in `SECURITY.md`. We will take it down first and check after.
