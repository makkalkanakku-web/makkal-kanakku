# Public evidence cases

For people who want to add a case with its papers. There are none yet. This needs the repository to be open and a second person to review, so it is not in use today.

Use the dashboard’s evidence form to download a JSON submission. Submit it in a pull request as `data/evidence/pending/<id>.json`, or open a **Propose a public evidence record (not made yet)** issue if you need help. A contributor or maintainer can convert an issue into a pending pull request and link the issue. The GitHub user who opens the pending pull request is recorded as the submitter.

Cite an official public record for each claim and event. Give the page, table, paragraph, section or other locator. Describe the exact place, reporting period and responsible office the record covers. Keep personal addresses, contact details, applicant or patient identifiers and identifying attachments out of public submissions.

Use a timezone-qualified timestamp only when the evidence supplies that precision. For a date without a documented time, leave `at` as `null` and put the documented date in the event label. Set the optional event `kind` to `observed` for documented occurrences or `scheduled` for plans, appointments or published milestones. Use `gaps` for missing dates, timestamps, stages or reports.

Report staff effort only when a public timesheet or a certified aggregate explicitly records it. In that case, add `labor` with finite, nonnegative `personHours`, the `office`, a `sourceUrl` already in `sources`, and the precise `locator`. Use `gaps` if effort is unavailable. The elapsed interval between events and a scheduled duration cannot establish person-hours.

From the dashboard repository, run:

```sh
python3 scripts/evidence.py validate --file path/to/downloaded-case.json
python3 scripts/evidence.py validate
```

A pending file uses `schemaVersion: 1`, a unique lowercase hyphenated `id`, `title`, one existing `schemeId` or `sectorId`, `district`, `locality`, `responsibleOffice`, `period`, `claim` and `status: "pending"`. Its `sources` contain `title`, `url` and `locator`. Its `events` contain `label`, timestamp or null `at`, `office` and a `sourceUrl` listed in `sources`. Use strings in `gaps`. Each source URL appears once. Use an optional `supersedes` ID to publish a correction to an existing verified case.

## Review and publish

Merge the pending submission first. The review must be by a repository reviewer other than the pending pull request author and the person who opens the verification pull request. The pending pull request author may open the verification pull request after receiving the reviewer’s written assessment.

1. Use the following command to retrieve the sources and get their SHA-256 digests. It accepts HTTPS records on government hosts under `gov.in` or `nic.in` and the official CAG CloudFront host `d1jmc0u14z2tmp.cloudfront.net` under `/uploads/`. The same rules apply on every redirect. The command checks public DNS, validates TLS, and allows PDF, HTML, plain text, CSV and JSON up to 25 MiB each.

   ```sh
   python3 scripts/evidence.py inspect data/evidence/pending/<id>.json --download-dir /tmp/evidence-<id>
   ```

2. Read the source bytes identified by each digest, using the cited locators. Compare the claim and each event to the record. Confirm geography, office, date, definitions, units and any limits on interpretation. Check whether events occurred or were scheduled. Check any staff effort against the public timesheet or certified aggregate at the stated locator. If the evidence does not support the claim, explain what needs to change in the issue or PR. Ask for a new submission if the pending record has already merged.
3. Write a local review JSON object with `reviewer` and `submittedBy` set to the actual GitHub handles, `submissionPr` set to the merged pending PR URL, and `claimAssessment` describing how the record supports the claim and noting its limitations. Give every source one entry in `checks` with its exact `url`, inspected `sha256`, and a `note` describing what the reviewer read and checked. An HTTP response or digest alone cannot establish that a source supports a claim.
4. Generate the verified snapshot. This fetches the sources again and requires the bytes to match the reviewed digests. Review the new bytes if a document changed, or cite a stable public copy on an allowed official host.

   ```sh
   python3 scripts/evidence.py verify <id> --review-file /tmp/review-<id>.json
   ```

5. Open a separate pull request adding the generated `data/evidence/verified/<id>.json`. The recorded reviewer approves the exact revision through GitHub. The **Evidence validation** check (not switched on yet) confirms the named reviewer’s approval, the earlier submission pull request, the unchanged pending snapshot, and the complete audit fields.

Both snapshots remain in Git history. Submit corrections under a new ID with `supersedes`, following the same review process. The public site’s build runs `python3 scripts/evidence.py export` to regenerate `dist/data/community-evidence.json` from verified snapshots. Pending cases are excluded from the public site.

## Configure a repository

Protect the default branch using GitHub rules that require a pull request, a reviewer and the **Evidence validation** status check (not switched on yet). Dismiss stale approvals and require current review before merging. Restrict direct pushes and bypass to the project’s documented maintainers. Maintain independent review for edits to this workflow, the validator, and the publication build. The first commit containing the workflow and validator establishes the trusted base before accepting evidence pull requests.
