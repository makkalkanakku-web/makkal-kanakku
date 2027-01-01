# Districts and the map

| File | What it holds |
|---|---|
| `districts.json` | 38 districts: name, collector and police posts, sources |
| `district-map.json` | One shape for each of the 38 districts |

Both use the same 38 ids, such as `tiruchirappalli`. The build stops if they differ. The ids are ours, not official codes. We do not hold official codes, or the dates when districts were made or split.

## Where the shapes come from

- geoBoundaries gbOpen, India, ADM2 (IND-ADM2-76128533), by Pathways Data Pvt. Ltd. and the Local Government Directory. [Dataset](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- We kept Tamil Nadu only and turned the shapes into simple drawings. The tool and settings used were not written down.

## What the map is not

**It is only a guide. It is not a Survey of India map and does not show legal boundaries.** Nobody has compared it with one yet. Do not measure with it, and do not use it to settle where a border is.

**To do before launch:** compare the state's edge and the small islets with the Survey of India map. Do not add a map of India, or any other border, without the same check.
