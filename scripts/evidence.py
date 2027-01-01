#!/usr/bin/env python3
"""Validate evidence submissions and maintain the public review history."""

import argparse
import hashlib
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = Path("data/evidence")
CASE_LIMIT = 64 * 1024
SOURCE_LIMIT = 25 * 1024 * 1024
MAX_REDIRECTS = 4
TOTAL_SECONDS = 120  # for one source, redirects included; looking up the host name is not counted
AGENT = "public-records-reader/1.0"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
DIGEST = re.compile(r"[a-f0-9]{64}")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})")
PR_URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/pull/([1-9]\d*)")
HOST = re.compile(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
BASE_FIELDS = {
    "schemaVersion", "id", "title", "district", "locality", "responsibleOffice",
    "period", "claim", "events", "gaps", "sources", "status",
}
REVIEW_FIELDS = {"reviewer", "submittedBy", "submissionPr", "claimAssessment", "checks"}
ALLOWED_MEDIA_TYPES = {"application/pdf", "text/html", "application/xhtml+xml",
                       "text/plain", "text/csv", "application/json"}
REDIRECT_CODES = {301, 302, 303, 307, 308}


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def fields(value, required, label, optional=()):
    require(isinstance(value, dict), f"{label} must be an object")
    required = set(required)
    actual = set(value)
    missing, unknown = required - actual, actual - required - set(optional)
    require(not missing and not unknown, f"{label} fields: missing {sorted(missing)}, unexpected {sorted(unknown)}")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON field: {key}")
        result[key] = value
    return result


def read_json(path, limit=CASE_LIMIT):
    require(path.is_file() and not path.is_symlink(), f"{path} must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, f"{path} exceeds its size limit")
    try:
        return json.loads(raw, object_pairs_hook=unique_fields)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise EvidenceError(f"{path}: {error}") from error


def as_text(value, label, limit=400):
    require(isinstance(value, str) and value.strip() == value and 0 < len(value) <= limit,
            f"{label} must contain between 1 and {limit} characters, without outer whitespace")
    require(not any(ord(character) < 32 and character not in "\n\t" for character in value),
            f"{label} contains a control character")
    require(not any(0xD800 <= ord(character) <= 0xDFFF for character in value),
            f"{label} contains an invalid Unicode surrogate")


def matches(pattern, value, label):
    require(isinstance(value, str) and bool(pattern.fullmatch(value)), f"{label} is invalid")


def as_slug(value, label):
    matches(SLUG, value, label)
    require(len(value) <= 100, f"{label} exceeds 100 characters")


def as_timestamp(value, label):
    matches(STAMP, value, label)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise EvidenceError(f"{label} is invalid") from error


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def as_list(value, label, lower, upper):
    require(isinstance(value, list) and lower <= len(value) <= upper,
            f"{label} must have between {lower} and {upper} entries")
    return value


def official_url(url):
    require(isinstance(url, str) and 0 < len(url) <= 2000 and
            all(33 <= ord(character) <= 126 for character in url) and "\\" not in url,
            "source URL must be an ASCII HTTPS URL (encode spaces and non-ASCII characters)")
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        port = parsed.port
    except ValueError as error:
        raise EvidenceError(f"malformed source URL: {url}") from error
    require(parsed.scheme == "https" and HOST.fullmatch(host) and ".." not in host and
            parsed.username is None and parsed.password is None and port in (None, 443) and
            parsed.netloc.lower() in {host, f"{host}:443"}, f"invalid HTTPS source authority: {url}")
    government = host in {"gov.in", "nic.in"} or host.endswith((".gov.in", ".nic.in"))
    decoded_path = unquote(parsed.path)
    cag_upload = (host == "d1jmc0u14z2tmp.cloudfront.net" and parsed.path.startswith("/uploads/") and
                  bool(decoded_path.removeprefix("/uploads/")) and
                  all(ord(character) >= 32 and character not in "\\%?#" for character in decoded_path) and
                  not any(part in {".", ".."} for part in decoded_path.split("/")))
    require(government or cag_upload, f"source host/path is outside the official allowlist: {url}")
    return parsed


def source_urls(case):
    return {source["url"] for source in case["sources"]}


def validate_case(case, status):
    required = BASE_FIELDS if status == "pending" else BASE_FIELDS | {"review", "provenance"}
    fields(case, required, "case", {"schemeId", "sectorId", "supersedes", "labor"})
    require(type(case["schemaVersion"]) is int and case["schemaVersion"] == 1,
            "schemaVersion must be 1")
    require(case["status"] == status, f"case status must be {status}")
    as_slug(case["id"], "id")
    target_keys = {"schemeId", "sectorId"} & case.keys()
    require(len(target_keys) == 1, "provide exactly one of schemeId or sectorId")
    target = next(iter(target_keys))
    as_slug(case[target], target)
    if "supersedes" in case:
        as_slug(case["supersedes"], "supersedes")
        require(case["supersedes"] != case["id"], "a case cannot supersede itself")
    for key, limit in {
        "title": 200, "district": 120, "locality": 200, "responsibleOffice": 200,
        "period": 200, "claim": 2000,
    }.items():
        as_text(case[key], key, limit)
    urls = set()
    for entry in as_list(case["sources"], "sources", 1, 12):
        fields(entry, {"title", "url", "locator"}, "source")
        as_text(entry["title"], "source title", 200)
        as_text(entry["locator"], "source locator", 400)
        official_url(entry["url"])
        require(entry["url"] not in urls, f"duplicate source URL: {entry['url']}")
        urls.add(entry["url"])
    for entry in as_list(case["events"], "events", 0, 32):
        fields(entry, {"label", "at", "office", "sourceUrl"}, "event", {"kind"})
        as_text(entry["label"], "event label", 400)
        as_text(entry["office"], "event office", 200)
        require(isinstance(entry["sourceUrl"], str) and entry["sourceUrl"] in urls,
                "event sourceUrl must appear in sources")
        if entry["at"] is not None:
            as_timestamp(entry["at"], "event at")
        if "kind" in entry:
            require(entry["kind"] in ("observed", "scheduled"), "event kind must be observed or scheduled")
    if "labor" in case:
        labor = case["labor"]
        fields(labor, {"personHours", "office", "sourceUrl", "locator"}, "labor")
        require(type(labor["personHours"]) in (int, float) and 0 <= labor["personHours"] <= sys.float_info.max,
                "labor personHours must be a finite, nonnegative number")
        as_text(labor["office"], "labor office", 200)
        as_text(labor["locator"], "labor locator", 400)
        require(isinstance(labor["sourceUrl"], str) and labor["sourceUrl"] in urls,
                "labor sourceUrl must appear in sources")
    for gap in as_list(case["gaps"], "gaps", 0, 16):
        as_text(gap, "gap", 600)
    if status == "verified":
        validate_review(case["review"], urls)
        validate_provenance(case["provenance"], case["review"])


def validate_review(review, urls):
    fields(review, REVIEW_FIELDS, "review")
    for key in ("reviewer", "submittedBy"):
        matches(LOGIN, review[key], key)
    require(review["reviewer"].lower() != review["submittedBy"].lower(),
            "reviewer and submitter must be different GitHub users")
    matches(PR_URL, review["submissionPr"], "submissionPr")
    as_text(review["claimAssessment"], "claimAssessment", 2400)
    completed = set()
    for entry in as_list(review["checks"], "checks", 1, 12):
        fields(entry, {"url", "sha256", "note"}, "review check")
        require(isinstance(entry["url"], str) and entry["url"] in urls - completed,
                "each source must receive one distinct review check")
        completed.add(entry["url"])
        matches(DIGEST, entry["sha256"], "review source sha256")
        as_text(entry["note"], "review source note", 1200)
    require(completed == urls, "review checks must cover all submission sources")


def validate_provenance(provenance, review):
    fields(provenance, {"verifiedAt", "submissionSha256", "sourceChecks"}, "provenance")
    verified_at = as_timestamp(provenance["verifiedAt"], "verifiedAt")
    matches(DIGEST, provenance["submissionSha256"], "submissionSha256")
    reviewed = {entry["url"]: entry["sha256"] for entry in review["checks"]}
    for entry in as_list(provenance["sourceChecks"], "sourceChecks", 1, 12):
        fields(entry, {"url", "resolvedUrl", "statusCode", "mediaType", "sha256", "checkedAt"},
               "source check")
        official_url(entry["url"])
        official_url(entry["resolvedUrl"])
        require(entry["statusCode"] == 200 and type(entry["statusCode"]) is int,
                "a source check must have HTTP 200")
        require(isinstance(entry["mediaType"], str) and entry["mediaType"] in ALLOWED_MEDIA_TYPES,
                "source check has an unsupported mediaType")
        matches(DIGEST, entry["sha256"], "source check sha256")
        require(reviewed.pop(entry["url"], None) == entry["sha256"],
                "source check must match the reviewed digest for that URL")
        checked_at = as_timestamp(entry["checkedAt"], "checkedAt")
        require(checked_at <= verified_at, "source check must come before verification")
    require(not reviewed, "provenance must cover all reviewed sources")


def canonical_digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """The 10-second timeout is for each wait. The timer cuts the line at the deadline, however slowly the bytes arrive."""

    def __init__(self, host, address, deadline):
        super().__init__(host, 443, timeout=10, context=ssl.create_default_context())
        self.address, self.wire = address, None
        self.timer = threading.Timer(max(0, deadline - time.monotonic()), self.cut)
        self.timer.daemon = True

    def cut(self):
        try:
            socket.socket.shutdown(self.wire, socket.SHUT_RDWR)
        except (OSError, TypeError):
            pass

    def connect(self):
        connection = socket.create_connection((self.address, self.port), self.timeout)
        try:
            self.sock = self.wire = self._context.wrap_socket(connection, server_hostname=self.host, do_handshake_on_connect=False)
            self.timer.start()
            self.sock.do_handshake()
        except Exception:
            self.finish()
            connection.close()
            raise

    def finish(self):
        """close() alone is not enough: http.client calls it early, while the body is still being read."""
        self.timer.cancel()
        self.close()


def public_addresses(host):
    records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = list(dict.fromkeys(record[4][0] for record in records))
    require(addresses, f"no DNS records for {host}")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        require(ip.is_global and not ip.is_multicast and not ip.is_reserved,
                f"non-public DNS address for {host}")
    return addresses


def connect_source(parsed, deadline):
    error = None
    target = parsed.path or "/"
    if parsed.query:
        target += "?" + parsed.query
    for address in public_addresses(parsed.hostname):
        require(time.monotonic() < deadline, f"stopped after {TOTAL_SECONDS} seconds: {parsed.hostname}")
        connection = PinnedHTTPSConnection(parsed.hostname, address, deadline)
        try:
            connection.request("GET", target, headers={
                "User-Agent": AGENT,
                "Accept-Encoding": "identity",
            })
            return connection, connection.getresponse()
        except (OSError, http.client.HTTPException) as failure:
            connection.finish()
            error = failure
    raise EvidenceError(f"could not retrieve {parsed.hostname}: {error}")


def read_source(url, hosts=None):
    """The bytes of an official source and a record of the check. With hosts, every step must also stay on one of them."""
    current, deadline = url, time.monotonic() + TOTAL_SECONDS
    for attempt in range(MAX_REDIRECTS + 1):
        parsed = official_url(current)
        require(hosts is None or parsed.hostname in hosts, f"unexpected source host: {current}")
        connection, response = connect_source(parsed, deadline)
        try:
            if response.status in REDIRECT_CODES:
                location = response.getheader("Location")
                require(location and attempt < MAX_REDIRECTS, f"cannot follow redirect from {current}")
                current = urljoin(current, location)
                continue
            require(response.status == 200, f"source returned HTTP {response.status}: {current}")
            encoding = response.getheader("Content-Encoding", "identity").strip().lower()
            require(encoding == "identity", f"source returned unsupported content encoding: {current}")
            media_type = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
            require(media_type in ALLOWED_MEDIA_TYPES | {"application/octet-stream"},
                    f"unsupported source media type: {current}")
            declared_length = response.getheader("Content-Length")
            if declared_length is not None:
                require(bool(re.fullmatch(r"[0-9]{1,9}", declared_length)) and
                        0 < int(declared_length) <= SOURCE_LIMIT,
                        f"source has an invalid or oversized content length: {current}")
            data = response.read(SOURCE_LIMIT + 1)
            require(time.monotonic() < deadline, f"stopped after {TOTAL_SECONDS} seconds: {current}")
            require(0 < len(data) <= SOURCE_LIMIT, f"source is empty or larger than 25 MiB: {current}")
            require(declared_length is None or len(data) == int(declared_length),
                    f"source did not return its full body: {current}")
            if media_type in {"application/pdf", "application/octet-stream"}:
                require(data[:1024].find(b"%PDF-") >= 0, f"source did not return PDF bytes: {current}")
                media_type = "application/pdf"
            return data, {
                "url": url, "resolvedUrl": current, "statusCode": response.status,
                "mediaType": media_type, "sha256": hashlib.sha256(data).hexdigest(),
                "checkedAt": utc_now(),
            }
        finally:
            response.close()
            connection.finish()
    raise EvidenceError(f"too many redirects from {url}")


def inspect_source(url, download_dir=None):
    data, checked = read_source(url)
    if download_dir is not None:
        artifact = download_dir / f"{checked['sha256']}{'.pdf' if checked['mediaType'] == 'application/pdf' else '.txt'}"
        try:
            with artifact.open("xb") as stream:
                stream.write(data)
        except FileExistsError:
            pass  # Another source in this inspection returned the same bytes.
    return checked


def inspect_sources(case, download_dir=None):
    if download_dir is not None:
        download_dir.mkdir(parents=True, exist_ok=False)
    return [inspect_source(entry["url"], download_dir) for entry in case["sources"]]


def case_records(workspace, status):
    directory = workspace / EVIDENCE / status
    require(not any(path.is_symlink() for path in (
        workspace / "data", workspace / EVIDENCE, directory
    )), f"symbolic links are forbidden under {EVIDENCE}")
    if not directory.exists():
        return {}
    require(directory.is_dir(), f"{directory} must be a directory")
    records = {}
    for path in sorted(directory.iterdir()):
        if path.name == ".gitkeep":
            require(path.is_file() and not path.is_symlink(), f"{path} must be a regular file")
            continue
        require(path.suffix == ".json", f"unexpected contribution file: {path}")
        try:
            case = read_json(path)
            validate_case(case, status)
            require(path.stem == case["id"], "filename must match case id")
        except EvidenceError as error:
            raise EvidenceError(f"{path}: {error}") from error
        records[case["id"]] = case
    return records


def registry_ids(workspace, field, registries):
    if field not in registries:
        name = "schemes" if field == "schemeId" else "sectors"
        require(not any((workspace / directory).is_symlink() for directory in ("dist", "dist/data")),
                "symbolic links are forbidden in registry paths")
        registry = read_json(workspace / "dist/data" / f"{name}.json", 4 * 1024 * 1024)
        if isinstance(registry, dict):
            registry = registry.get(name)
        require(isinstance(registry, list), f"{name} registry must be an array")
        registries[field] = {entry["id"] for entry in registry
                             if isinstance(entry, dict) and isinstance(entry.get("id"), str)}
    return registries[field]


def check_target(case, workspace, registries):
    field = "schemeId" if "schemeId" in case else "sectorId"
    require(case[field] in registry_ids(workspace, field, registries),
            f"{case['id']} references unknown {field} {case[field]}")


def pending_snapshot(verified):
    return {key: "pending" if key == "status" else value for key, value in verified.items()
            if key not in {"review", "provenance"}}


def validate_repository(workspace):
    pending = case_records(workspace, "pending")
    verified = case_records(workspace, "verified")
    registries = {}
    for case_id, case in pending.items():
        check_target(case, workspace, registries)
        if "supersedes" in case:
            require(case["supersedes"] in verified, f"{case_id} must supersede a previously verified case")
    for case_id, case in verified.items():
        require(pending.get(case_id) == pending_snapshot(case),
                f"{case_id} must preserve its matching pending submission")
        require(case["provenance"]["submissionSha256"] == canonical_digest(pending[case_id]),
                f"{case_id} pending submission digest does not match provenance")
        visited = {case_id}
        predecessor = case.get("supersedes")
        while predecessor is not None:
            require(predecessor not in visited, f"{case_id} has a cycle in correction history")
            visited.add(predecessor)
            predecessor = verified[predecessor].get("supersedes")
    return pending, verified


def verify(workspace, case_id, review_file):
    as_slug(case_id, "id")
    pending, verified = validate_repository(workspace)
    require(case_id in pending, f"no pending submission with id {case_id}")
    require(case_id not in verified, f"case {case_id} already has a verified snapshot")
    case = pending[case_id]
    review = read_json(review_file)
    validate_review(review, source_urls(case))
    source_checks = inspect_sources(case)
    publication = {
        **case, "status": "verified", "review": review,
        "provenance": {"verifiedAt": utc_now(), "submissionSha256": canonical_digest(case),
                       "sourceChecks": source_checks},
    }
    validate_case(publication, "verified")
    destination = workspace / EVIDENCE / "verified" / f"{case_id}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(publication, indent=2, ensure_ascii=False) + "\n"
    require(len(serialized.encode("utf-8")) <= CASE_LIMIT, "verified case exceeds its size limit")
    write_json(destination, serialized, replace=False)
    return destination


def write_json(destination, serialized, *, replace):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent,
                                     prefix=".evidence-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(serialized)
            stream.flush()
            temporary.chmod(0o644)
            if replace:
                temporary.replace(destination)
            else:
                os.link(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)


def export(workspace):
    _, verified = validate_repository(workspace)
    destination = workspace / "dist/data/community-evidence.json"
    require(not any((workspace / directory).is_symlink() for directory in ("dist", "dist/data")),
            "symbolic links are forbidden in publication paths")
    destination.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(list(verified.values()), indent=2, ensure_ascii=False) + "\n"
    write_json(destination, serialized, replace=True)
    print(f"Exported {len(verified)} verified cases to {destination}.")


def github_api(path, pages=False):
    token = os.environ.get("GH_TOKEN")
    require(token, "GH_TOKEN is required to check GitHub review and submission provenance")
    items = []
    for page in range(1, 31):
        suffix = f"?per_page=100&page={page}" if pages else ""
        request = Request(f"https://api.github.com{path}{suffix}", headers={
            "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
            "User-Agent": AGENT,
        })
        with urlopen(request, timeout=10) as response:
            result = json.load(response)
        if not pages:
            return result
        items.extend(result)
        if len(result) < 100:
            return items
    raise EvidenceError(f"GitHub pagination limit exceeded: {path}")


def check_github_review(event, additions):
    pull_request = event["pull_request"]
    repo = pull_request["base"]["repo"]["full_name"]
    number = pull_request["number"]
    author = pull_request["user"]["login"].lower()
    head = pull_request["head"]["sha"]
    approvals = {}
    for github_review in github_api(f"/repos/{repo}/pulls/{number}/reviews", pages=True):
        if github_review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            approvals[github_review["user"]["login"].lower()] = github_review
    original_prs = {}
    for case in additions:
        review = case["review"]
        reviewer = review["reviewer"].lower()
        require(reviewer != author, f"{case['id']}: reviewer cannot author the verification PR")
        approval = approvals.get(reviewer, {})
        require(approval.get("state") == "APPROVED" and approval.get("commit_id") == head and
                approval.get("author_association") in {"OWNER", "MEMBER", "COLLABORATOR"},
                f"{case['id']}: @{reviewer} must approve this exact revision as a repository reviewer")
        submission_repo, submission_number = PR_URL.fullmatch(review["submissionPr"]).groups()
        require(submission_repo.lower() == repo.lower() and int(submission_number) != number,
                f"{case['id']}: submissionPr must refer to the original PR in this repository")
        if submission_number not in original_prs:
            endpoint = f"/repos/{repo}/pulls/{submission_number}"
            original_prs[submission_number] = github_api(endpoint), github_api(f"{endpoint}/files", pages=True)
        original, changed_files = original_prs[submission_number]
        require(original["merged"] and original["user"]["login"].lower() == review["submittedBy"].lower(),
                f"{case['id']}: original PR must be merged and authored by the recorded submitter")
        pending_path = (EVIDENCE / "pending" / f"{case['id']}.json").as_posix()
        require(any(entry["filename"] == pending_path and entry["status"] == "added"
                    for entry in changed_files),
                f"{case['id']}: original PR must have added the matching pending file")


def check_transition(workspace, base_root, event_file):
    base_pending, base_verified = validate_repository(base_root)
    pending, verified = validate_repository(workspace)
    for before, after in ((base_pending, pending), (base_verified, verified)):
        for case_id, original in before.items():
            require(after.get(case_id) == original,
                    f"{case_id}: evidence history is append-only; submit a correction as a new case")
    additions = [case for case_id, case in verified.items() if case_id not in base_verified]
    for case in additions:
        require(case["id"] in base_pending, f"{case['id']}: merge the pending submission before verification")
    if additions and event_file:
        check_github_review(read_json(event_file, 4 * 1024 * 1024), additions)
    print(f"Evidence transition valid. New verified cases: {len(additions)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("--file", type=Path, help="validate a downloaded pending submission")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("file", type=Path)
    inspect.add_argument("--download-dir", type=Path,
                         help="write the retrieved source bytes to a new directory, named by SHA-256")
    promote = commands.add_parser("verify")
    promote.add_argument("id")
    promote.add_argument("--review-file", type=Path, required=True)
    transition = commands.add_parser("check-transition")
    transition.add_argument("--base-root", type=Path, required=True)
    transition.add_argument("--github-event", type=Path)
    commands.add_parser("export")
    args = parser.parse_args()
    try:
        if args.command == "validate" and not args.file:
            pending, verified = validate_repository(args.workspace)
            print(f"Evidence valid. Pending review: {len(pending) - len(verified)}. Verified: {len(verified)}.")
        elif args.command in {"validate", "inspect"}:
            case = read_json(args.file)
            validate_case(case, "pending")
            check_target(case, args.workspace, {})
            if args.command == "inspect":
                print(json.dumps(inspect_sources(case, args.download_dir), indent=2, ensure_ascii=False))
            else:
                print(f"Pending submission valid: {case['id']}")
        elif args.command == "verify":
            print(verify(args.workspace, args.id, args.review_file))
        elif args.command == "export":
            export(args.workspace)
        else:
            check_transition(args.workspace, args.base_root, args.github_event)
    except (EvidenceError, OSError, URLError, http.client.HTTPException) as error:
        print(f"Evidence check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
