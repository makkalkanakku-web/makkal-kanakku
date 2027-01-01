# How to help

Start with the smallest job that fits you.

> It is not proof, not a government website, and takes no party's side. A person approves every change: [GOVERNANCE.md](GOVERNANCE.md).

## 1. A figure is wrong or missing (anyone)

Use the form **A figure is wrong or missing**. Give the page, what is wrong, and the official paper if you have it. If you have no paper, write "not found".

Never write a private person's name, phone, address or complaint. For your own case, use the government helpline.

## 2. The Tamil could be simpler (Tamil readers)

The words are in `data/i18n/ta/` and `data/village/ta.json`. Change the Tamil only. Never type a number into a translation: the build puts it in.

```sh
python3 scripts/i18n.py join ta
```

## 3. Correct or add a figure (people who can open the paper)

1. Find the file in the table in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#how-to-correct-a-figure).
2. Open the official paper yourself. Copy the number as printed, with its page, date and unit.
3. If a script made the file, fix the script, not the file.
4. For posts and spending of a department, add one line to `data/registry/observations/`. Never edit or delete an old line. Steps: [docs/AGENT_DAILY_UPDATE.md](docs/AGENT_DAILY_UPDATE.md).
5. A new source also needs a section in [docs/SOURCES_FULL.md](docs/SOURCES_FULL.md), with its reuse terms. Write "Not checked" where you did not look.

## 4. Fix the code or the design

Plain JavaScript, CSS and Python. No framework and no packages to install, so please do not add one without asking first. Add a test for what you change.

## 5. Bigger jobs

- A new year's edition of a paper: [docs/READING_A_NEW_EDITION.md](docs/READING_A_NEW_EDITION.md)
- A public evidence case: [docs/EVIDENCE_CASES.md](docs/EVIDENCE_CASES.md)
- An estimate model: [docs/MODELS.md](docs/MODELS.md)
- What your profession can check: [docs/CONTRIBUTION_LAYERS.md](docs/CONTRIBUTION_LAYERS.md)

## Before you send it

```sh
python3 scripts/check.py
```

- One kind of change at a time: figures, words, or code.
- Say if AI helped, and read all of it yourself.
- Say if you have a job, party or money link to the subject.

**Licence of what you send.** By sending a change you agree that code you wrote is under AGPL-3.0, and that words, notes and arrangement you wrote are under CC BY 4.0. Figures and text copied from an official paper stay under that paper's terms, so name the source. Only send what you have the right to send.
