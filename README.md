# Makkal Kanakku Tamil Nadu · மக்கள் கணக்கு தமிழ்நாடு

**Where does Tamil Nadu's public money come from, where does it go, and which office can answer for it?** This project shows it in plain Tamil and English, and we try to link the source of every figure.

> **Read this first.** This is a volunteer project, made with a lot of help from AI. AI makes mistakes, and no person has checked every figure yet. It is not proof. Please do not use it to accuse anyone. Open the source before you repeat a number. It is not a government website and takes no party's side. Full text: [DISCLAIMER.md](DISCLAIMER.md).

Website: [makkalkanakku.org](https://makkalkanakku.org), open since 31 December 2026. Write to us: admin@makkalkanakku.org

## To the people and the departments of Tamil Nadu

This is done for the people. It brings together public information, mostly from government and audit papers, so that anyone can read it in one place.

We respect the departments: these figures come from their work. We hope they will support this effort to bring public information to the public. **No department has approved it or taken part in it.** We aim to follow the law of India, and we respect the sovereignty, unity and security of the country. If something here is wrong, or should not be here, tell us and we will look at it first.

Full letter, in English and Tamil: [TO_THE_DEPARTMENTS.md](TO_THE_DEPARTMENTS.md).

## Water and tap data: permission asked, no reply yet

The tap figures for each village come from the Jal Jeevan Mission. Its website asks for permission before its material is reused or linked. **We asked by email on 30 December 2026. We have no reply yet, as of 31 December 2026.** We share it as a volunteer effort for the people. If the Mission objects, we will take the data out. Our licence does not cover it. [Full notice](data/village/README.md).

## What is in it

- **Money:** this year's plan, past accounts, debt, spending by department, and what auditors found.
- **Your village:** tap connections on the record, and what to ask if there is no water.
- **For the Chief Minister:** open decisions, each with its source and what is not known.
- **People and offices:** seats, ministers and departments. Pay is shown by post, never by person.

A missing figure stays empty. We try never to guess one.

**Some things are our own**, not from any government: our sums, headings, questions, suggested orders, matches, drawings and Tamil words. [The full list](SOURCES.md#added-by-this-project).

## Run it on your computer

You need Python 3.12 or newer and Node 22 or newer. There is nothing else to install.

```sh
python3 scripts/build.py
python3 scripts/serve.py
```

Then open `http://localhost:8000`. To check your work:

```sh
python3 scripts/check.py          # everything
python3 scripts/check.py --fast   # the data only
```

## Find your way

| You want to | Open |
|---|---|
| Fix or question a figure | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Use the data in your own work | [docs/INTEGRATE.md](docs/INTEGRATE.md) |
| See how a number travels from a paper to a page | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| See every source, and what its publisher allows | [SOURCES.md](SOURCES.md) |
| Work here with an AI agent | [AGENTS.md](AGENTS.md) |
| See what protects the site, and what does not yet | [docs/SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) |
| Read the plan for live data and reports from people (a proposal, not switched on) | [docs/LIVE_DATA_AND_REPORTS.md](docs/LIVE_DATA_AND_REPORTS.md) |
| Report a security or privacy problem | [SECURITY.md](SECURITY.md) |
| Know who decides | [GOVERNANCE.md](GOVERNANCE.md) |

| Folder | What it holds |
|---|---|
| `data/` | The figures, each with its source, and the Tamil words |
| `src/` | The pages. Plain JavaScript and CSS |
| `scripts/` | Readers for official papers, checks, and the build |
| `schemas/` | The shape a new figure must have |
| `tests/` | The checks that must pass |
| `models/` | Estimate models, for study only. Not shown on the site |
| `service/` | An optional answers button. It is off |
| `dist/` | The built page, and data files. **Some are kept by hand**: see [ARCHITECTURE.md](docs/ARCHITECTURE.md) |

## Licence

- **Code:** [GNU AGPL 3.0](LICENSE). If you run a changed version as a website, you must share your changes.
- **Our own words and our own arrangement of the data:** [CC BY 4.0](LICENSES/CC-BY-4.0.txt).
- **Everything else keeps its own terms**, including government papers, tap data, the map, photographs and fonts: [NOTICE.md](NOTICE.md).

This is our own summary, not legal advice.
