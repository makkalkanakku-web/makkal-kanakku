# How we protect the site, the figures and the people

Checked on 31 December 2026, by AI reviewers and tests. No outside security expert has read this. Nothing can be made impossible to hack. We aim to make an attack hard, small in effect, and easy to undo.

## The main idea: leave little to attack

The website is a folder of plain files. It has no server program of ours, no database, no sign-in and no visitor accounts. A visitor sends us nothing they typed. So the real targets are elsewhere: **the figures, the owner's computer, and the accounts that can publish.**

```
 outside papers      a stranger's change       the owner's accounts
       |                     |                         |
 [1] safe reading      [2] first look             [6] two-step login
       |                     |                         |
       +------> [3] a person opens the source and approves
                             |
                    [4] strict build: stops if anything does not add up
                             |
                    [5] plain files + browser safety rules
                             |
                          visitor
```

## What we protect against

| Danger | How likely | What stops it |
|---|---|---|
| A false figure, or an accusing word, slipped in | Likely once public | 2, 3, 4 |
| A phone number or private detail sent by mistake | Likely once public | 2, 3 |
| Harmful code in a change, a model or a link | Possible once public | 2, 3, and reading before running |
| A stolen GitHub, Cloudflare, email or domain account | Low, but the worst | 6 |
| A web page or paper with hidden orders for an AI agent | Low, but serious | 1, 3, [AGENTS.md](../AGENTS.md) |
| Harmful script shown to a visitor | Low | 4, 5 |
| A fake copy of the site | Possible | 5 stops framing. It cannot stop a copy at another address |

## In place now

These are in the code and have tests. **Part 2, and the old-line check in part 3, run only when someone starts them.** GitHub does not run anything by itself yet.

**1. Safe reading of outside papers** (`scripts/evidence.py`, `scripts/pdf_text.py`)
- Evidence links, the watcher and the monthly reader accept only listed official hosts, check them again at every redirect, and refuse private addresses.
- Each page or file we fetch has a size limit and a time limit. PDF reading has them too. Looking up a website's address has no time limit of its own.
- Text inside a paper is never treated as an order. An agent goes online only when a person asks.

**2. First look at a change** (`scripts/pr_guard.py`)
- Stops on links to other files, Indian mobile numbers, private emails, and new `.claude` settings. Other tool settings are sent to the owner. It does not know landline numbers.
- Hidden or damaged text is still read.
- Says who must approve: figures, code and rules each go to a different kind of reader. It warns when a figure and its own check change together.

**3. Honest figures** (`scripts/registry.py`)
- A line needs a real date, a known source, and a page if it is new and printed.
- A line that says an AI added it cannot be marked `verified`. Someone can lie about who added it, so a person still checks.
- A check can find an old line that was edited or deleted (`registry.py append-only`). It compares two copies, and `check.py` does not run it. Until the automatic checks are on, the owner runs it by hand.

**4. Strict build** (`scripts/build.py`, `scripts/sitegen.py`)
- Stops if a total, a source or a translation does not hold together. These checks cannot be switched off by accident.
- A bad id cannot write a file outside the site folder. A cell in a CSV file cannot start a spreadsheet formula.
- Data files hold words and numbers only. If one holds an HTML tag, the build stops.
- No outside packages in the Python code. The one chart library is stored here, with fixed versions.

**5. Quiet pages**
- Browser safety rules (`_headers`) are on at makkalkanakku.org since 31 December 2026. A copy on another host has them only if that host reads the file. `scripts/serve.py` applies them on your own computer.
- No cookie of ours, and one script from another address: Cloudflare's visit counter, which the host adds to the live pages. It shows pages, countries and kinds of device, not people. [Cloudflare says](https://www.cloudflare.com/web-analytics/) it uses no cookies and does not fingerprint people. It [does not log](https://developers.cloudflare.com/web-analytics/faq/) what follows a `?` in an address. The rules allow that one script and refuse any other. The risk we accept: if that script were changed at Cloudflare, it would run on our pages. Cloudflare already serves every page, so this adds no new company to trust.
- A crafted link cannot add words to our pages, with one exception: a link to the Ask page can fill the question box, up to 300 characters. It is shown as a question, never as our answer. An address we do not know gives "Record unavailable".
- Every script written inside a page is known by its fingerprint. The rules tell a browser to refuse any other.

**Outside models** (`scripts/models.py`)
- A model sent by someone runs in a separate process with a time limit. On a Mac it also runs in a closed box with no network. **On Linux there is no box yet**, so read the file first.

## Ready, but off or not live yet

| Protection | What it waits for |
|---|---|
| Automatic checks on each change (`docs/launch-kit/ci.yml`) | The owner's yes |
| Code owner for every file (`.github/CODEOWNERS`) | GitHub enforces it only with a branch rule, which needs a public repository or a paid plan |
| The answers button (`service/`) | It stays off. It needs its own review first |

## Not in place

We say this plainly so nobody relies on it.

1. **A person approves everything** is our rule, but GitHub does not enforce it yet.
2. **Nobody independent has tested the security.**
3. **The private way to report a problem** is one mailbox, admin@makkalkanakku.org, read by one volunteer. There is no second reader yet. Mail passes through Cloudflare and Gmail, so it is private, not secret.
4. **Styles written inside pages are allowed** by the browser rules, because the charts use them. Scripts are not.
5. **Commits are not signed.**
6. **An AI agent that is fooled can return wrong or missing lines.** The only real stop is a person who opens the paper.
7. **Two marks have no check on who wrote them:** `status: verified` on an office, and `confidence` on a source. A person must look.
8. **A figure marked `needs_review` shows on the site** once it is accepted. No figure in the registry is `verified` yet.
9. **The owner's account settings** below have not been confirmed.
10. **The automatic checks have never run on GitHub.** A plain 10-digit number without +91 or 0 in front is shown to the reader, but does not stop a change, because it can also be an amount in rupees.

## What the owner switches on

| When | What |
|---|---|
| Now | Passkey or two-step login, and saved recovery codes, for GitHub, Cloudflare, the project email and the domain account |
| Now | Only the owner can write to the repository. An AI agent gets a copy, never write access |
| Not done yet | Run the automatic checks once on the owner's own test change, then make them required. Until then, every change is checked by hand on a computer |
| Done on 1 January 2027, before opening | A fresh repository with a fresh history, searched for keys, personal details and time zones |
| The hour it opens | Branch rule for `main`: pull request, one approval, code owner, no force push. Private reporting. Secret scanning. Approval before outside code runs |
| Before the site goes live | DNSSEC, a CAA record, domain lock, and one practice of going back to an older version |

**Publishing key.** None is stored on GitHub. The owner publishes from their own computer.

## If something goes wrong

1. **A key leaks:** cancel it first. Then check what it was used for. Then remove it. Deleting the file is not enough, because git keeps history.
2. **A wrong or harmful page is live:** go back to the last good version in Cloudflare, then fix it.
3. **An account is taken:** use the recovery codes, end all sessions, and change the keys from a clean computer.
4. **Afterwards:** write what happened in `CHANGELOG.md`, without personal details.

## Which good practices we followed

We used these as guides. We hold no badge from any of them, and nobody has audited us.

- [OWASP Secure Headers](https://owasp.org/www-project-secure-headers/) and [content security policy](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html) for the browser rules
- [GitHub's secure use guide](https://docs.github.com/en/actions/reference/security/secure-use) for the automatic checks
- [OpenSSF baseline](https://baseline.openssf.org) for running an open project
- [Cloudflare Pages headers](https://developers.cloudflare.com/pages/configuration/headers/) for the host
