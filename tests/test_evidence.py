import hashlib
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import evidence


URL = "https://www.tn.gov.in/synthetic-test.pdf"
CASE = {
    "schemaVersion": 1, "id": "test-case", "title": "Synthetic test fixture",
    "sectorId": "tests", "district": "Test district", "locality": "Test locality",
    "responsibleOffice": "Test office", "period": "Test period", "claim": "Synthetic claim",
    "events": [{"label": "Test event", "at": None, "office": "Test office", "sourceUrl": URL}],
    "gaps": ["The test fixture does not specify a time."],
    "sources": [{"title": "Fixture document", "url": URL, "locator": "Page 1"}],
    "status": "pending",
}
SOURCE_CHECK = {
    "url": URL, "resolvedUrl": URL, "statusCode": 200, "mediaType": "application/pdf",
    "sha256": "a" * 64, "checkedAt": "2024-01-01T00:00:00Z",
}
REVIEW = {
    "reviewer": "simulated-checker", "submittedBy": "simulated-submitter",
    "submissionPr": "https://github.com/example/evidence-test/pull/1",
    "claimAssessment": "Synthetic reviewer assessment for testing only.",
    "checks": [{"url": URL, "sha256": SOURCE_CHECK["sha256"], "note": "Checked synthetic locator."}],
}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def add_case(root, case=CASE):
    write(root / "dist/data/sectors.json", [{"id": "tests"}])
    write(root / evidence.EVIDENCE / "pending" / f"{case['id']}.json", case)


class EvidenceTest(unittest.TestCase):
    def test_publication_requires_matching_review_and_exports_only_verified(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            add_case(root)
            add_case(root, {**CASE, "id": "unreviewed"})
            review_file = root / "review.json"
            write(review_file, REVIEW)
            with patch.object(evidence, "inspect_sources", return_value=[{**SOURCE_CHECK, "sha256": "b" * 64}]):
                with self.assertRaisesRegex(evidence.EvidenceError, "reviewed digest"):
                    evidence.verify(root, CASE["id"], review_file)
            self.assertFalse((root / evidence.EVIDENCE / "verified").exists())
            with patch.object(evidence, "inspect_sources", return_value=[SOURCE_CHECK]):
                verified_path = evidence.verify(root, CASE["id"], review_file)
            evidence.export(root)
            published = evidence.read_json(root / "dist/data/community-evidence.json")
            self.assertEqual(published, [evidence.read_json(verified_path)])
            self.assertEqual(published[0]["events"][0]["at"], None)
            self.assertTrue((root / evidence.EVIDENCE / "pending" / "test-case.json").is_file())

    def test_requires_timestamp_precision_only_when_supplied_and_existing_target(self):
        event = {**CASE["events"][0], "at": "2026-11-19T08:30:00"}
        with self.assertRaisesRegex(evidence.EvidenceError, "event at"):
            evidence.validate_case({**CASE, "events": [event]}, "pending")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            add_case(root, {**CASE, "sectorId": "absent"})
            with self.assertRaisesRegex(evidence.EvidenceError, "unknown sectorId"):
                evidence.validate_repository(root)

    def test_history_is_append_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            add_case(root / "before")
            add_case(root / "after", {**CASE, "claim": "Changed claim"})
            with self.assertRaisesRegex(evidence.EvidenceError, "append-only"):
                evidence.check_transition(root / "after", root / "before", None)

    def test_distinguishes_scheduled_events_and_cited_labor(self):
        labor = {"personHours": 0.5, "office": "Test office", "sourceUrl": URL, "locator": "Table 1"}
        event = {**CASE["events"][0], "kind": "scheduled"}
        evidence.validate_case({**CASE, "events": [event], "labor": labor}, "pending")
        for invalid in (True, -1, float("inf"), float("nan"), "3"):
            with self.subTest(person_hours=invalid), self.assertRaisesRegex(evidence.EvidenceError, "personHours"):
                evidence.validate_case({**CASE, "labor": {**labor, "personHours": invalid}}, "pending")
        with self.assertRaisesRegex(evidence.EvidenceError, "labor sourceUrl"):
            evidence.validate_case({**CASE, "labor": {**labor, "sourceUrl": URL + "?other"}}, "pending")
        with self.assertRaisesRegex(evidence.EvidenceError, "event kind"):
            evidence.validate_case({**CASE, "events": [{**event, "kind": "inferred"}]}, "pending")

    def test_official_url_policy_and_non_public_dns(self):
        evidence.official_url(URL)
        evidence.official_url("https://d1jmc0u14z2tmp.cloudfront.net/uploads/test%20document.pdf")
        for invalid in (
            "https://tn.gov.in.example.org/test",
            "https://tn.gov.in@example.org/test",
            "https://www.tn.gov.in:8080/test",
            "http://www.tn.gov.in/test",
            "https://d1jmc0u14z2tmp.cloudfront.net/uploads/%2e%2e/test",
        ):
            with self.subTest(url=invalid), self.assertRaises(evidence.EvidenceError):
                evidence.official_url(invalid)
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))
        with patch.object(evidence.socket, "getaddrinfo", return_value=[record]):
            with self.assertRaisesRegex(evidence.EvidenceError, "non-public"):
                evidence.public_addresses("www.tn.gov.in")

    def test_validates_redirect_before_connection_and_hashes_downloaded_bytes(self):
        redirect = Mock(status=302)
        redirect.getheader.return_value = "https://example.org/test"
        with patch.object(evidence, "connect_source", return_value=(Mock(), redirect)) as connect:
            with self.assertRaisesRegex(evidence.EvidenceError, "official allowlist"):
                evidence.inspect_source(URL)
            connect.assert_called_once()
        pdf = b"%PDF-synthetic unit test fixture"
        response = Mock(status=200)
        response.getheader.side_effect = lambda header, default=None: {
            "Content-Type": "application/octet-stream",
        }.get(header, default)
        response.read.return_value = pdf
        with patch.object(evidence, "connect_source", return_value=(Mock(), response)):
            with tempfile.TemporaryDirectory() as folder:
                checked = evidence.inspect_source(URL, Path(folder))
                self.assertEqual(checked["sha256"], hashlib.sha256(pdf).hexdigest())
                self.assertEqual((Path(folder) / f"{checked['sha256']}.pdf").read_bytes(), pdf)

    def test_requires_named_independent_approval_on_exact_revision(self):
        event = {"pull_request": {
            "base": {"repo": {"full_name": "example/evidence-test"}},
            "head": {"sha": "current-revision"}, "number": 2,
            "user": {"login": "simulated-submitter"},
        }}
        publication = {**CASE, "review": REVIEW}
        approval = {
            "state": "APPROVED", "commit_id": "current-revision",
            "author_association": "COLLABORATOR", "user": {"login": REVIEW["reviewer"]},
        }
        original = {"merged": True, "user": {"login": REVIEW["submittedBy"]}}
        files = [{"filename": "data/evidence/pending/test-case.json", "status": "added"}]
        with patch.object(evidence, "github_api", side_effect=[[approval], original, files]):
            evidence.check_github_review(event, [publication])
        with patch.object(evidence, "github_api", return_value=[{**approval, "commit_id": "old-revision"}]):
            with self.assertRaisesRegex(evidence.EvidenceError, "exact revision"):
                evidence.check_github_review(event, [publication])
        with self.assertRaisesRegex(evidence.EvidenceError, "different GitHub users"):
            evidence.validate_review({**REVIEW, "reviewer": REVIEW["submittedBy"]}, {URL})


if __name__ == "__main__":
    unittest.main()
