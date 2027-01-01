# Decision 1: keep Python and plain JavaScript

**Date:** 31 December 2026. **Status:** decided for now. The owner said a rewrite is optional.

**Answer: do not rewrite in Rust, and do not move to a framework for AI agents.** Fix the unsafe parts in Python now. The slow step, writing many small files, can be made faster in Python later.

## Why not Rust

- **It would not help visitors.** No Python runs on the website. Visitors get plain files.
- **It would save little.** A whole build takes about 9 seconds when the disk has space, and 25 to 68 seconds when it is nearly full. Python's own work is about 3 to 5 seconds of that. Most of the rest is writing and comparing about 13,800 small files.
- **Our main risks are different:** a wrong figure, a bad change that gets approved, a stolen account. Rust fixes none of these.
- **It could change figures.** The two languages do not round an exact half the same way, and our scripts and models round 118 times.
- **It would add outside packages.** Today the scripts use none. Rust would need some for JSON, web requests and text patterns.
- **Fewer people could help.** We want accountants, students and data people. This is our judgement, not a survey.

## Why not a framework for AI agents

Such a framework helps a program use an AI model. Our build only reads files and writes pages, so it needs no model. An AI tool may help a person write the code. The site must build without one.

## When to look again

- The public can upload files that our computers open by themselves.
- One calculation takes over a minute, and a simpler Python fix has failed.
- At least two active maintainers know Rust well, **and** both versions give identical files through three data updates.
