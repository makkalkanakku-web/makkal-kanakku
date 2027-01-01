# When a new edition of a paper comes out

Each paper has one reader script. The table in [ARCHITECTURE.md](ARCHITECTURE.md#how-to-correct-a-figure) says which.

1. Download the paper yourself from the official address in the data file. Keep it outside this repository.
2. Install `pdftotext`. It is needed only for this job. The website does not need it.
3. Run the script's `extract` step on the paper. Each script prints its own help with `--help`.
4. Run its `check` step. It adds up the rows and compares them with the totals printed in the book. If they differ, stop and find out why.
5. Open the paper and compare at least ten figures by eye, including the first page, the last page and one in the middle. Write down which ones.
6. Keep the old year. Never replace it with the new one.
7. Add the paper's address, date and SHA-256 to the data file, and update [SOURCES_FULL.md](SOURCES_FULL.md).
8. Run `python3 scripts/check.py`.

**The budget year `2025-26` is written into four scripts:** `budget_books.py`, `money_map.py`, `finance_accounts.py` and `accounts_history.py`. A new budget year means changing all four.

**A failed total is a warning, not a nuisance.** Do not change a test or a printed total just to make it pass. A person opens the page and enters the new one.
