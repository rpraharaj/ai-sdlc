#!/usr/bin/env python3
"""Record project decisions and resolve their links against the current checkout."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import uuid
from collections import Counter, defaultdict, deque
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

if sys.version_info < (3, 9):
    sys.exit("memory.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


STORE = ".agents/knowledge/records"
KINDS = {"answer", "decision", "question", "document", "task", "implementation", "issue", "fix",
         "review", "release", "checkpoint", "lesson", "rollup"}
BUILD_KINDS = {"implementation", "checkpoint", "task", "test-run", "review", "release", "fix", "document", "rollup"}
LOG_KINDS = ("all", "build", "decisions", "issues", "bugs", "questions", "lessons")
ISSUE_CATEGORIES = {"bug", "issue", "blocker", "tech_debt", "risk", "doc_gap"}
NON_BUG_CATEGORIES = {"risk", "doc_gap"}
ISSUE_DETAIL_FIELDS = ("repro", "expected", "actual", "environment", "root_cause")
DECISION_DETAIL_FIELDS = ("question", "reason", "decided_by")
DETAIL_LIMIT = 1000
REF_LIST_FIELDS = ("resolves", "reopens", "supersedes", "contradicts", "refines")
BRANCH_SCOPES = ("all", "merged", "current")
SEARCH_STOP_WORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "what",
    "your", "our", "use", "only", "not", "are", "was", "were", "have", "has", "had",
    "can", "will", "should", "how", "about", "need", "want", "before", "after",
    "all", "any", "one", "out", "new", "more", "but", "its", "they", "them",
})
SEARCH_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
CAMEL_SPLIT_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
SHORT_REF = re.compile(r"(?:event:|[A-Z]{1,4}-)?([0-9a-f]{8,63})")
HANDLE_PREFIXES = {"decision": "DEC", "question": "Q"}
CHECKPOINT_STATUSES = {"in_progress", "blocked", "ready_for_review", "handoff"}
REVIEW_VERDICTS = {"approved", "changes_requested", "blocked", "ready", "not_ready"}
RELATIONS = {"informs", "constrains", "implements", "verifies", "fixes", "depends_on",
             "relates_to", "supersedes", "contains", "produced", "affects", "runs", "checks", "based_on",
             "discovered_from"}
EVENT_ID = re.compile(r"event:[0-9a-f]{64}")
COMMIT_SHA = re.compile(r"[0-9a-f]{7,64}")
SEVERITIES = {"S1", "S2", "S3", "S4"}
DECISION_STATUSES = ("proposed", "accepted", "rejected")
CLOSURE_RESOLUTIONS = {"wont_fix", "duplicate", "not_reproducible", "accepted_risk"}
CLOSED_DECISION_STATES = {"superseded", "closed", "rejected"}
SINCE_REL = re.compile(r"^(\d+)([hdw])$")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")
PHONE_CANDIDATE_RE = re.compile(r"(?<![\w./:#@-])\+?\(?\d[\d ().-]{7,}\d(?![\w/:-])")
NANP_PHONE_RE = re.compile(r"^\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}$")
ISO_DATE_IN_TEXT_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SSN_US_RE = re.compile(r"(?<![\w-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\w-])")
CREDIT_CARD_CANDIDATE_RE = re.compile(r"(?<![\w-])(?:\d[ -]?){13,19}(?![\w-])")

# Unified Memory Defense secret patterns (matched before email/phone so credential URLs classify accurately).
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("openai_project_key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{20,}\b")),
    ("openai_admin_key", re.compile(r"\bsk-admin-[A-Za-z0-9_-]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("google_oauth_token", re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}\b")),
    ("xai_key", re.compile(r"\bxai-[A-Za-z0-9]{20,}\b")),
    ("groq_key", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("replicate_token", re.compile(r"\br8_[A-Za-z0-9]{20,}\b")),
    ("perplexity_key", re.compile(r"\bpplx-[A-Za-z0-9]{20,}\b")),
    ("databricks_token", re.compile(r"\bdapi[0-9a-f]{32}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("aws_session_token", re.compile(r"\bASIA[0-9A-Z]{16}\b")),
    ("digitalocean_token", re.compile(r"\bdop_v1_[0-9a-f]{64}\b")),
    ("github_fg_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("github_token", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("github_app_token", re.compile(r"\bghs_[A-Za-z0-9]{36}\b")),
    ("github_user_token", re.compile(r"\bghu_[A-Za-z0-9]{36}\b")),
    ("github_refresh", re.compile(r"\bghr_[A-Za-z0-9]{36}\b")),
    ("github_oauth", re.compile(r"\bgho_[A-Za-z0-9]{36}\b")),
    ("gitlab_pat", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("npm_token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}\b")),
    ("pypi_token", re.compile(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{20,}\b")),
    ("npm_auth_token", re.compile(r"_authToken\s*=\s*\S+")),
    ("stripe_secret", re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("stripe_restricted", re.compile(r"\brk_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("square_token", re.compile(r"\bsq0(?:atp|csp)-[A-Za-z0-9_-]{20,}\b")),
    ("shopify_token", re.compile(r"\bshpat_[0-9a-f]{32}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("slack_webhook", re.compile(r"https://hooks\.slack\.com/services/T[A-Za-z0-9_]+/B[A-Za-z0-9_]+/[A-Za-z0-9_]+")),
    ("sendgrid_key", re.compile(r"\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\b")),
    ("mailgun_key", re.compile(r"\bkey-[0-9a-f]{32}\b")),
    ("twilio_api_key", re.compile(r"\bSK[0-9a-f]{32}\b")),
    ("twilio_account_sid", re.compile(r"\bAC[0-9a-f]{32}\b")),
    ("telegram_bot", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")),
    ("db_url_postgres", re.compile(r"postgres(?:ql)?://[^/\s:@]+:[^/\s@]+@[^\s'\"]*")),
    ("db_url_mysql", re.compile(r"(?:mysql|mariadb)://[^/\s:@]+:[^/\s@]+@[^\s'\"]*")),
    ("db_url_mongodb", re.compile(r"mongodb(?:\+srv)?://[^/\s:@]+:[^/\s@]+@[^\s'\"]*")),
    ("db_url_redis", re.compile(r"rediss?://[^/\s:@]+:[^/\s@]+@[^\s'\"]*")),
    ("credential_url", re.compile(r"(?:https?|amqps?)://[^/\s:@]+:[^/\s@]+@[^\s'\"]*")),
    ("private_key_pem", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("bearer_token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}")),
)
EXCLUDABLE_DEFENSE_PATTERNS = frozenset({"email", "phone", "ssn_us", "credit_card"})
LEGACY_PII_KINDS = frozenset({"email", "phone"})
ANSI_ESC_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
    r"|\x1b[PX^_][^\x1b\x07]*(?:\x07|\x1b\\)"
    r"|\x9b[0-?]*[ -/]*[@-~]"
    r"|\x1b\[[0-?]*[ -/]*[@-~]"
    r"|\x1b(?:[ -/]+[@-~]|[@-Z\\-_]|.)?"
)
CTRL_CHARS_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
BIDI_AND_TAG_RE = re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]")
REF = re.compile(r"[a-z][a-z0-9-]*:[^\s\x00-\x1f]+")
REQUIREMENT_ID = re.compile(r"R-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*")
REQUIREMENT_TABLE = re.compile(r"^ {0,3}\|\s*id\s*\|\s*statement\s*\|", re.IGNORECASE)
TABLE_SEPARATOR = re.compile(r"^ {0,3}\|(?:[ \t]*:?-+:?[ \t]*\|){2,}[ \t]*$")
TABLE_FIRST_CELL = re.compile(r"^ {0,3}\|([^|]*)\|")
MARKDOWN_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+([^\s:]+)")
MARKDOWN_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def git(root: Path, *args: str, allow_missing: bool = False) -> bytes:
    result = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, capture_output=True, timeout=30)
    if allow_missing and result.returncode == 1:
        return b""
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip() or "Git command failed")
    return result.stdout


def digest(value: object) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def sanitize_untrusted_text(value: str) -> str:
    """Strip ANSI escapes, control chars, bidi overrides, and invisible Unicode tags from external text."""
    cleaned = ANSI_ESC_RE.sub("", value)
    cleaned = cleaned.replace("\r\n", " ").replace("\r", " ")
    cleaned = CTRL_CHARS_RE.sub("", cleaned)
    return BIDI_AND_TAG_RE.sub("", cleaned)


def text(value: object, field: str, limit: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be a nonempty string of up to {limit} characters")
    if any(ord(char) < 32 for char in value):
        raise ValueError(f"{field} must fit on one line")
    if BIDI_AND_TAG_RE.search(value):
        raise ValueError(f"{field} must not contain invisible Unicode tags or bidi overrides")
    return value.strip()


def relpath(value: object) -> str:
    if text(value, "path", 1024) != value:
        raise ValueError("path must omit leading or trailing whitespace")
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or path.as_posix() != value or ".." in path.parts or "\\" in value:
        raise ValueError(f"expected a normalized repository-relative path: {value}")
    if memory_path(value) or path.parts[0] == ".git":
        raise ValueError("project paths must point outside Git metadata and project memory")
    return value


def memory_path(path: str) -> bool:
    return path == ".agents/knowledge" or path.startswith(".agents/knowledge/")


def pack_install_paths(root: Path) -> set[str]:
    """Paths the AI SDLC installer wrote, read from its inventory; empty when the pack is absent."""
    manifest = root / ".agents/ai-sdlc-install.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    if not isinstance(data, dict):
        return set()
    paths = {".agents/ai-sdlc-install.json"}
    for entry in data.get("files", []) if isinstance(data.get("files"), list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("installed"), str):
            paths.add(entry["installed"])
    paths.update(p for p in data.get("adapter_files", []) if isinstance(p, str))
    # AGENTS.md and context/ are the team's own facts once installed; their edits are real work in progress.
    return {p for p in paths if p != "AGENTS.md" and not p.startswith("context/")}


def secret_path(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    return (
        (name.startswith(".env") and name != ".env.example")
        or name in {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials", "credentials.json", "secrets.json"}
        or PurePosixPath(name).suffix in {".pem", ".key", ".p12", ".pfx", ".keystore"}
    )


def reference(value: object) -> str:
    ref = text(value, "reference", 1024)
    if ref.startswith("file:"):
        relpath(ref[5:])
        if secret_path(ref[5:]):
            raise ValueError("reference names a credentials file")
    elif not REF.fullmatch(ref):
        raise ValueError(f"expected a typed reference such as req:checkout#R-1: {ref}")
    return ref


def work_ref(value: object) -> str:
    ref = reference(value)
    if not ref.startswith(("work:", "issue:", "task:")):
        raise ValueError("work must be a work:, issue:, or task: reference")
    return ref


def source_ref(value: object) -> str:
    value = text(value, "source", 1024)
    if value.startswith(("https://", "http://")):
        parsed = urlsplit(value)
        if not parsed.hostname or parsed.username or parsed.password or parsed.query:
            raise ValueError("evidence URL must omit credentials and query parameters")
        return value
    return reference(value)


def file_state(root: Path, filename: str) -> str | None:
    """Hash project content without following links outside the checkout."""
    path = root / filename
    if not path.parent.resolve().is_relative_to(root):
        return "unavailable"
    if path.is_symlink():
        return "link:" + hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
    if path.is_file():
        state = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                state.update(chunk)
        mode = "x:" if path.stat().st_mode & 0o111 else "f:"
        return mode + state.hexdigest()
    if path.exists():
        return "unavailable"
    return None


def names(output: bytes) -> list[str]:
    return [os.fsdecode(item) for item in output.split(b"\0") if item]


def snapshot(root: Path, base: str | None = None) -> dict:
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True).decode().strip() or None
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD", allow_missing=True).decode().strip() or None
    status = names(git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames",
                       "--ignore-submodules=none"))
    dirty_paths = sorted({item[3:] for item in status if not memory_path(item[3:])})
    uncommitted_records = sorted({
        item[3:] for item in status
        if item[3:].startswith(f"{STORE}/") and item[3:].endswith(".json")
    })
    changes = {}
    omitted = 0
    for path in dirty_paths:
        if secret_path(path):
            omitted += 1
            continue
        changes[path] = file_state(root, path)
    fingerprint = None
    if not omitted and "unavailable" not in changes.values():
        fingerprint = digest({"head": head, "changes": changes})
    baseline_paths: list[str] = []
    if base:
        base = git(root, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}").decode().strip()
        if head:
            baseline_paths = sorted({path for path in names(git(root, "diff", "--name-only", "-z", "--no-renames",
                                                                base, head, "--"))
                                     if not memory_path(path) and not secret_path(path)})
    return {"head": head, "branch": branch, "base": base, "fingerprint": fingerprint, "dirty": bool(dirty_paths),
            "omitted_paths": omitted, "working_changes": changes, "baseline_changes": baseline_paths,
            "uncommitted_records": uncommitted_records}


def list_field(value: dict, name: str) -> list:
    items = value.get(name, [])
    if not isinstance(items, list) or len(items) > 250:
        raise ValueError(f"{name} must be a list with at most 250 entries")
    return items


def _luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not 13 <= len(digits) <= 19:
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        val = ord(ch) - 48
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def find_sensitive_data(value: str, exclude: set[str] | None = None) -> list[tuple[str, str]]:
    """Return (kind, match) pairs for secrets, credentials, and PII without overlapping double-matches."""
    skip = exclude or set()
    hits: list[tuple[int, int, str, str]] = []

    def overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e, _, _ in hits)

    for label, pattern in SECRET_PATTERNS:
        for m in pattern.finditer(value):
            if not overlaps(m.start(), m.end()):
                hits.append((m.start(), m.end(), label, m.group(0)))

    if "email" not in skip:
        for m in EMAIL_RE.finditer(value):
            if not overlaps(m.start(), m.end()):
                hits.append((m.start(), m.end(), "email", m.group(0)))

    if "ssn_us" not in skip:
        for m in SSN_US_RE.finditer(value):
            if not overlaps(m.start(), m.end()):
                hits.append((m.start(), m.end(), "ssn_us", m.group(0)))

    if "credit_card" not in skip:
        for m in CREDIT_CARD_CANDIDATE_RE.finditer(value):
            cand = m.group(0).strip()
            digits = "".join(ch for ch in cand if ch.isdigit())
            if _luhn_valid(digits) and not overlaps(m.start(), m.end()):
                hits.append((m.start(), m.end(), "credit_card", cand))

    if "phone" not in skip:
        for m in PHONE_CANDIDATE_RE.finditer(value):
            cand = m.group(0).strip()
            digits = sum(ch.isdigit() for ch in cand)
            if not 10 <= digits <= 15 or ISO_DATE_IN_TEXT_RE.search(cand):
                continue
            if (cand.startswith("+") or NANP_PHONE_RE.match(cand)) and not overlaps(m.start(), m.end()):
                hits.append((m.start(), m.end(), "phone", cand))

    hits.sort(key=lambda item: item[0])
    return [(kind, match) for _, _, kind, match in hits]


def find_pii(value: str) -> list[tuple[str, str]]:
    """Back-compat alias returning (kind, match) pairs for secrets and PII."""
    return find_sensitive_data(value)


def mask(value: str) -> str:
    return value[:2] + "*" * max(1, len(value) - 4) + value[-2:] if len(value) > 4 else "*" * len(value)


def guard_pii(field: str, value: str, redact: bool, exclude: set[str] | None = None) -> str:
    hits = find_sensitive_data(value, exclude=exclude)
    if not hits:
        return value
    if redact:
        for kind, match in hits:
            replacement = "[redacted]" if kind in LEGACY_PII_KINDS else f"[REDACTED:{kind}]"
            value = value.replace(match, replacement, 1)
        return value
    kind, match = hits[0]
    category = "personal data" if kind in LEGACY_PII_KINDS else "sensitive data"
    raise ValueError(
        f"{field} looks like {category} ({kind} {mask(match)!r}); remove it, "
        "or re-run `memory.py capture --redact` to mask it"
    )


def validate_exclude_patterns(patterns: list[str] | None) -> set[str]:
    if not patterns:
        return set()
    known_secrets = {label for label, _ in SECRET_PATTERNS}
    result: set[str] = set()
    for pat in patterns:
        if pat in EXCLUDABLE_DEFENSE_PATTERNS:
            result.add(pat)
        elif pat in known_secrets:
            raise ValueError(f"--exclude-pattern cannot exclude credential/secret pattern {pat!r}")
        else:
            allowed = ", ".join(sorted(EXCLUDABLE_DEFENSE_PATTERNS))
            raise ValueError(f"unknown --exclude-pattern {pat!r} (excludable PII patterns: {allowed})")
    return result


def reject_extra(raw: dict, restricted: set[str], allowed: set[str], kind: str) -> None:
    extra = sorted(set(raw) & (restricted - allowed))
    if extra:
        accepted = ", ".join(sorted(allowed)) or "no kind-specific fields"
        raise ValueError(
            f"unsupported field(s) for {kind} record: {', '.join(extra)} "
            f"({kind} accepts {accepted} besides work, kind, summary, source, paths, artifacts, and links)"
        )


def evidence_field(raw: dict, redact: bool, exclude: set[str] | None = None) -> list[str]:
    items = list_field(raw, "evidence")
    if len(items) > 20:
        raise ValueError("evidence must list at most 20 entries")
    return [guard_pii("evidence", text(item, "evidence entry", 300), redact, exclude=exclude) for item in items]

def is_bug(item: dict) -> bool:
    """Bugs are `category: bug`, or issues with a severity unless they are risks or doc gaps."""
    return item.get("category") == "bug" or (
        item.get("severity") in SEVERITIES and item.get("category") not in NON_BUG_CATEGORIES)


def is_severe(item: dict) -> bool:
    return item.get("severity") in {"S1", "S2"} and item.get("category") not in NON_BUG_CATEGORIES


def handle_prefix(item: dict) -> str:
    if item.get("kind") == "issue":
        return "BUG" if is_bug(item) else "ISS"
    return HANDLE_PREFIXES.get(item.get("kind", ""), "EV")


def handle_map(records: list[dict]) -> dict[str, str]:
    """Readable handles such as `BUG-1a2b3c4d`: the shortest unique hash prefix of at least 8 characters."""
    hexes = sorted(rec["id"].split(":", 1)[1] for rec in records)

    def common(a: str, b: str) -> int:
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        return n

    width: dict[str, int] = {}
    for i, value in enumerate(hexes):
        neighbours = [common(value, hexes[j]) for j in (i - 1, i + 1) if 0 <= j < len(hexes)]
        width[value] = max([8] + [n + 1 for n in neighbours])
    return {rec["id"]: f"{handle_prefix(rec['data'])}-{rec['id'][6:6 + width[rec['id'][6:]]]}" for rec in records}


def resolve_event_ref(value: object, ids: list[str]) -> str:
    """Expand a handle (`BUG-1a2b3c4d`) or hash prefix (`event:1a2b3c4d`) to the one full event ID it names."""
    if isinstance(value, str) and EVENT_ID.fullmatch(value):
        return value
    match = SHORT_REF.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError(f"expected a record reference (event ID, hash prefix, or handle such as BUG-1a2b3c4d): {value!r}")
    found = [ref for ref in ids if ref[6:].startswith(match.group(1))]
    if len(found) != 1:
        raise ValueError(f"{'ambiguous' if found else 'unknown'} record reference {value}")
    return found[0]


def prepare_capture(root: Path, raw: dict) -> dict:
    """Expand short references and fill fields derived from earlier records (reopen and verify inheritance)."""
    raw = dict(raw)
    needs_store = raw.get("reopens") or (
        raw.get("kind") == "fix" and raw.get("status") == "verified"
        and not (raw.get("fix_commit") and raw.get("regression_test"))) or any(
        isinstance(item, str) and not EVENT_ID.fullmatch(item)
        for field in REF_LIST_FIELDS for item in (raw.get(field) if isinstance(raw.get(field), list) else []))
    if not needs_store:
        return raw
    records = read_records(root)
    ids = [rec["id"] for rec in records]
    by_id = {rec["id"]: rec for rec in records}
    for field in REF_LIST_FIELDS:
        if isinstance(raw.get(field), list):
            raw[field] = [resolve_event_ref(item, ids) for item in raw[field]]
    if raw.get("kind") == "issue" and raw.get("reopens"):
        _, resolved_issues, _, _ = resolution_sets(records)
        for target in raw["reopens"]:
            prior = by_id[target]["data"]
            if prior.get("kind") != "issue":
                raise ValueError(f"reopens must name issue records: {target}")
            if target not in resolved_issues:
                raise ValueError(f"issue {target} is still open; reopen only a resolved issue")
        first = by_id[raw["reopens"][0]]["data"]
        for field in ("severity", "category"):
            if field not in raw and field in first:
                raw[field] = first[field]
    if raw.get("kind") == "fix" and raw.get("status") == "verified" and raw.get("resolves") and not (
            raw.get("fix_commit") and raw.get("regression_test")):
        targets = set(raw["resolves"])
        earlier = [rec for rec in sorted(records, key=lambda r: (r["at"], r["id"]))
                   if rec["data"].get("kind") == "fix" and targets & set(rec["data"].get("resolves", []))
                   and (rec["data"].get("fix_commit") or rec["data"].get("regression_test"))]
        has_verifies = any(isinstance(link, dict) and link.get("relation") == "verifies" for link in raw.get("links", []) or [])
        if not earlier and not has_verifies:
            raise ValueError("a verified fix needs fix_commit and regression_test, or an earlier `fixed` fix record "
                             "that resolves the same issue")
        for rec in reversed(earlier):
            for field in ("fix_commit", "regression_test"):
                if not raw.get(field) and rec["data"].get(field):
                    raw[field] = rec["data"][field]
    return raw


def capture_payload(raw: object, redact: bool = False, exclude: set[str] | None = None) -> dict:
    fields = {
        "work", "kind", "summary", "source", "paths", "artifacts", "links", "task", "feature",
        "topic", "status", "supersedes", "severity", "category", "blocks", "resolves",
        "fix_commit", "regression_test", "contradicts", "refines", "next_step", "discovered_from", "compacts", "evidence",
        "verdict", "resolution", "reopens", "options", "checks", "tasks", "waivers", *ISSUE_DETAIL_FIELDS, *DECISION_DETAIL_FIELDS,
    }
    restricted = {
        "topic", "status", "supersedes", "severity", "category", "blocks",
        "resolves", "fix_commit", "regression_test", "contradicts", "refines", "next_step", "discovered_from", "compacts",
        "evidence", "verdict", "resolution", "reopens", "options", "checks", "tasks", "waivers", *ISSUE_DETAIL_FIELDS, *DECISION_DETAIL_FIELDS,
    }
    if not isinstance(raw, dict):
        raise ValueError("expected a JSON object with documented capture fields")
    unknown = sorted(set(raw) - fields)
    if unknown:
        raise ValueError(f"unknown capture field(s): {', '.join(unknown)} (documented fields: {', '.join(sorted(fields))})")
    kind = raw.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError(f"unknown record kind {kind!r} (expected one of {', '.join(sorted(KINDS))})")
    summary = guard_pii("summary", text(raw.get("summary"), "summary"), redact, exclude=exclude)
    data = {"kind": kind, "work": work_ref(raw.get("work")), "summary": summary}
    if "source" in raw:
        data["source"] = source_ref(raw["source"])
    if "task" in raw:
        data["task"] = text(raw["task"], "task", 128)
    if "feature" in raw:
        data["feature"] = text(raw["feature"], "feature", 128)
    if kind == "decision":
        data["topic"] = text(raw.get("topic"), "decision topic")
        status = raw.get("status")
        if status not in DECISION_STATUSES:
            raise ValueError("decision status must be proposed, accepted, or rejected")
        if status == "accepted" and "source" not in data:
            raise ValueError("an accepted decision needs a source reference")
        data["status"] = status
        for item in list_field(raw, "supersedes"):
            if status != "accepted" or not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                raise ValueError("only accepted decisions may supersede decision event IDs")
        data["supersedes"] = sorted(set(raw.get("supersedes", [])))
        reject_extra(raw, restricted, {"topic", "status", "supersedes", "options", *DECISION_DETAIL_FIELDS}, kind)
        for field in DECISION_DETAIL_FIELDS:
            if field in raw:
                data[field] = guard_pii(field, text(raw[field], field, DETAIL_LIMIT), redact, exclude=exclude)
        if "options" in raw:
            options = list_field(raw, "options")
            if not 2 <= len(options) <= 8:
                raise ValueError("options must list 2 to 8 choices")
            data["options"] = [guard_pii("options", text(item, "option", 300), redact, exclude=exclude) for item in options]
    elif kind == "issue":
        reject_extra(raw, restricted, {"severity", "category", "blocks", "discovered_from", "reopens", *ISSUE_DETAIL_FIELDS}, kind)
        for field in ISSUE_DETAIL_FIELDS:
            if field in raw:
                data[field] = guard_pii(field, text(raw[field], field, DETAIL_LIMIT), redact, exclude=exclude)
        if "reopens" in raw:
            reopens = list_field(raw, "reopens")
            if not reopens or any(not isinstance(item, str) or not EVENT_ID.fullmatch(item) for item in reopens):
                raise ValueError("reopens must contain event:<sha256> IDs, hash prefixes, or handles")
            data["reopens"] = sorted(set(reopens))
        if "severity" in raw:
            sev = raw["severity"]
            if sev not in SEVERITIES:
                raise ValueError("severity must be S1, S2, S3, or S4")
            data["severity"] = sev
        if "category" in raw:
            cat = raw["category"]
            if cat not in ISSUE_CATEGORIES:
                raise ValueError("category must be bug, issue, blocker, tech_debt, risk, or doc_gap")
            data["category"] = cat
        if "blocks" in raw:
            data["blocks"] = sorted({reference(item) for item in list_field(raw, "blocks")})
        if "discovered_from" in raw:
            data["discovered_from"] = reference(raw["discovered_from"])
    elif kind == "task":
        reject_extra(raw, restricted, {"discovered_from"}, kind)
        if "discovered_from" in raw:
            data["discovered_from"] = reference(raw["discovered_from"])
    elif kind == "fix":
        reject_extra(raw, restricted, {"status", "fix_commit", "regression_test", "resolves"}, kind)
        if "status" in raw:
            if raw["status"] not in ("fixed", "verified"):
                raise ValueError("fix status must be fixed or verified")
            data["status"] = raw["status"]
        if "fix_commit" in raw:
            sha = text(raw["fix_commit"], "fix_commit", 64)
            if not COMMIT_SHA.fullmatch(sha):
                raise ValueError("fix_commit must be a 7-64 character lowercase hex commit SHA")
            data["fix_commit"] = sha
        if "regression_test" in raw:
            data["regression_test"] = reference(raw["regression_test"])
        if "resolves" in raw:
            for item in list_field(raw, "resolves"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("resolves must contain event:<sha256> IDs")
            data["resolves"] = sorted(set(raw["resolves"]))
    elif kind == "review":
        reject_extra(raw, restricted, {"resolves", "verdict", "resolution", "checks", "tasks", "waivers"}, kind)
        if "tasks" in raw and "task" in raw:
            raise ValueError("use task or tasks, not both")
        for field in ("tasks", "checks"):
            if field in raw:
                data[field] = sorted({text(v, field, 128) for v in list_field(raw, field)})
        if "waivers" in raw:
            data["waivers"] = []
            for row in list_field(raw, "waivers"):
                if not isinstance(row, dict) or raw.get("verdict") != "ready":
                    raise ValueError("a waiver requires a Ready review and a structured approval")
                waiver = {k: text(row.get(k), k, 256) for k in ("case", "by", "revision", "expires", "reason")}
                waiver["source"] = source_ref(row.get("source"))
                waiver["expires"] = datetime.strptime(waiver["expires"], "%Y-%m-%d").date().isoformat()
                if not re.fullmatch("[0-9a-f]{40,64}", waiver["revision"]):
                    raise ValueError("a waiver needs the full approved commit ID")
                data["waivers"].append(waiver)
        if "resolution" in raw:
            if raw["resolution"] not in CLOSURE_RESOLUTIONS:
                raise ValueError(f"review resolution must be one of {', '.join(sorted(CLOSURE_RESOLUTIONS))} "
                                 "(a verified fix records a fixed bug)")
            if "source" not in data:
                raise ValueError("a review resolution needs a source reference to the human decision or evidence")
            data["resolution"] = raw["resolution"]
        if "resolves" in raw:
            for item in list_field(raw, "resolves"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("resolves must contain event:<sha256> IDs")
            data["resolves"] = sorted(set(raw["resolves"]))
        if "verdict" in raw:
            verdict = raw["verdict"]
            if verdict not in REVIEW_VERDICTS:
                raise ValueError(f"review verdict must be one of {', '.join(sorted(REVIEW_VERDICTS))}")
            data["verdict"] = verdict
    elif kind == "answer":
        reject_extra(raw, restricted, {"resolves"}, kind)
        if "resolves" in raw:
            for item in list_field(raw, "resolves"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("resolves must contain event:<sha256> IDs")
            data["resolves"] = sorted(set(raw["resolves"]))
    elif kind == "checkpoint":
        reject_extra(raw, restricted, {"status", "next_step", "evidence"}, kind)
        if "status" in raw:
            if raw["status"] not in CHECKPOINT_STATUSES:
                raise ValueError("checkpoint status must be in_progress, blocked, ready_for_review, or handoff")
            data["status"] = raw["status"]
        if "next_step" in raw:
            data["next_step"] = guard_pii("next_step", text(raw["next_step"], "next_step"), redact, exclude=exclude)
        if "evidence" in raw:
            data["evidence"] = evidence_field(raw, redact, exclude=exclude)
    elif kind == "implementation":
        reject_extra(raw, restricted, {"evidence"}, kind)
        if "evidence" in raw:
            data["evidence"] = evidence_field(raw, redact, exclude=exclude)
    elif kind == "lesson":
        reject_extra(raw, restricted, {"topic", "contradicts", "refines"}, kind)
        data["topic"] = text(raw.get("topic"), "lesson topic")
        if "contradicts" in raw:
            for item in list_field(raw, "contradicts"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("contradicts must contain lesson event:<sha256> IDs")
            data["contradicts"] = sorted(set(raw["contradicts"]))
        if "refines" in raw:
            for item in list_field(raw, "refines"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("refines must contain lesson event:<sha256> IDs")
            data["refines"] = sorted(set(raw["refines"]))
    elif kind == "rollup":
        reject_extra(raw, restricted, {"compacts"}, kind)
        comp = list_field(raw, "compacts")
        if not comp:
            raise ValueError("rollup requires a non-empty compacts list of event:<sha256> IDs")
        for item in comp:
            if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                raise ValueError("compacts must contain event:<sha256> IDs")
        data["compacts"] = sorted(set(comp))
    else:
        reject_extra(raw, restricted, set(), kind)
    data["paths"] = sorted({relpath(value) for value in list_field(raw, "paths")})
    artifacts = {}
    for item in list_field(raw, "artifacts"):
        if not isinstance(item, dict) or set(item) - {"id", "path", "anchor"}:
            raise ValueError("artifact needs an ID, path, and optional anchor")
        ref = reference(item.get("id"))
        if ref.startswith(("file:", "event:")) or ref in artifacts:
            raise ValueError(f"expected a unique logical artifact ID: {ref}")
        entry = {"path": relpath(item.get("path"))}
        if "anchor" in item:
            entry["anchor"] = text(item["anchor"], "anchor")
        artifacts[ref] = entry
    data["artifacts"] = artifacts
    if any(secret_path(path) for path in data["paths"] + [entry["path"] for entry in artifacts.values()]):
        raise ValueError("records may not reference credentials files")
    links = set()
    for item in list_field(raw, "links"):
        if not isinstance(item, dict) or set(item) != {"from", "relation", "to"}:
            raise ValueError("link needs from, relation, and to")
        relation = text(item["relation"], "relation")
        if relation not in RELATIONS - {"supersedes"}:
            raise ValueError(f"unknown relation: {relation}")
        links.add((reference(item["from"]), relation, reference(item["to"])))
    data["links"] = [{"from": start, "relation": relation, "to": end}
                     for start, relation, end in sorted(links)]
    if kind == "fix" and data.get("status") == "verified":
        has_test = bool(data.get("regression_test")) or any(l["relation"] == "verifies" for l in data["links"])
        if not data.get("fix_commit") or not has_test:
            raise ValueError("verified fix requires fix_commit and regression_test (or a verifies link)")
    return data


def store_path(root: Path) -> Path:
    store = root / STORE
    for part in (root / ".agents", store.parent, store):
        if part.is_symlink():
            raise ValueError("project memory store must stay in the checkout without symlinks")
    return store


def record_id(record: dict) -> str:
    fields = ("data", "paths", "source_state", "basis")
    return "event:" + digest({field: record[field] for field in fields})


def scan_records(root: Path) -> tuple[list[dict], list[dict]]:
    """Read project-memory records, separating valid records from any corrupt or hash-mismatched files."""
    records: list[dict] = []
    corrupt: list[dict] = []
    store = store_path(root)
    if not store.exists():
        return records, corrupt
    if not store.is_dir():
        raise ValueError("project memory records path is not a directory")
    for path in sorted(p for p in store.iterdir() if p.suffix == ".json"):
        if path.is_symlink() or not path.is_file():
            corrupt.append({"file": path.name, "error": f"invalid record path {path.name}"})
            continue
        try:
            if path.stat().st_size > 1024 * 1024:
                raise ValueError(f"record is too large: {path.name}")
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict) or record.get("schema") != 1 or not isinstance(record.get("data"), dict):
                raise ValueError("unsupported record schema")
            if any(not isinstance(record.get(field), dict) for field in ("paths", "snapshot", "basis")):
                raise ValueError("missing record paths, snapshot, or basis")
            if record.get("id") != f"event:{path.stem}" or record["id"] != record_id(record):
                raise ValueError("record ID does not match its content")
            if not isinstance(record.get("at"), str) or not all(
                    isinstance(record["data"].get(k), str) for k in ("kind", "work", "summary")):
                raise ValueError("missing event time or identity")
            parse_timestamp(record["at"])
            if not {"head", "branch", "fingerprint", "dirty"} <= record["snapshot"].keys():
                raise ValueError("incomplete event snapshot")
            basis = record["basis"]
            if "snapshot" in basis and record["snapshot"]["fingerprint"] != basis["snapshot"]:
                raise ValueError("record evidence differs from its content key")
            for filename in record["paths"]:
                relpath(filename)
        except (KeyError, TypeError, ValueError, OSError, UnicodeDecodeError) as exc:
            corrupt.append({"file": path.name, "error": str(exc)})
            continue
        records.append(record)
    return records, corrupt


def read_records(root: Path) -> list[dict]:
    records, corrupt = scan_records(root)
    if corrupt:
        first = corrupt[0]
        raise ValueError(f"{first['file']}: {first['error']}")
    return records


def save(root: Path, data: dict, state: dict, basis: dict) -> dict:
    files = {path: file_state(root, path) for path in data.get("paths", [])}
    source = data.get("source", "")
    record = {"schema": 1, "at": datetime.now(timezone.utc).isoformat(), "basis": basis,
              "data": data, "paths": files, "source_state": file_state(root, source[5:]) if source.startswith("file:") else None,
              "snapshot": {field: state[field] for field in ("head", "branch", "fingerprint", "dirty")}}
    record["id"] = record_id(record)
    if source.startswith("file:") and record["source_state"] and record["source_state"][:2] in {"f:", "x:"}:
        # Lets a later check tell an append-only edit (approval ledgers, logs) from a rewrite of the cited text.
        record["source_size"] = (root / source[5:]).stat().st_size
    store = store_path(root)
    store.mkdir(parents=True, exist_ok=True)
    destination = store / f"{record['id'].split(':', 1)[1]}.json"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=store, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(record, stream, indent=2, sort_keys=True)
            stream.write("\n")
        # Publish the complete file only if no concurrent process has published this event.
        os.link(temporary, destination)
    except FileExistsError:
        if destination.is_symlink() or not destination.is_file():
            raise ValueError("invalid destination record")
        existing = json.loads(destination.read_text(encoding="utf-8"))
        if existing.get("id") != record["id"] or record_id(existing) != record["id"]:
            raise ValueError("record identity conflict")
        record = existing
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return record


def capture(root: Path, raw: object, redact: bool = False, exclude: set[str] | None = None) -> dict:
    if isinstance(raw, dict):
        raw = prepare_capture(root, raw)
    data = capture_payload(raw, redact, exclude=exclude)
    similar_hint: list[dict] = []
    if data["kind"] == "lesson":
        try:
            existing = read_records(root)
            similar_hint = find_similar_lesson_topics(data["topic"], existing)
        except ValueError:
            similar_hint = []
    state = snapshot(root)
    key = {}
    if data["paths"] or data["artifacts"] or data["kind"] in {"review", "checkpoint", "release"}:
        key["snapshot"] = state["fingerprint"]
    if data["kind"] == "review" and data.get("verdict"):
        # Re-verifying the same checkout after a failure must create a new ordered verdict.
        key["previous"] = max((r["at"] for r in read_records(root)
                               if r["data"].get("kind") in {"test-run", "review"}
                               and r["data"].get("work") == data["work"]
                               and r["data"] != data), default="")
    saved = save(root, data, state, key)
    if similar_hint:
        # Non-persisted advisory hint returned to the caller; never written into the SHA-256 record file.
        return {**saved, "similar_topics": similar_hint}
    return saved


def evidence(record: dict, state: dict) -> str:
    if record["data"]["kind"] != "test-run":
        return "recorded"
    saved = record["snapshot"]["fingerprint"]
    if not saved or not state["fingerprint"]:
        return "unverified"
    if saved != state["fingerprint"]:
        return "stale"
    return record["data"]["result"]


def markdown_lines(contents: str) -> Iterator[str]:
    """Skip fenced blocks and standalone HTML comments, preserving breaks."""
    fence = ""
    in_comment = False
    for line in contents.splitlines():
        if in_comment:
            in_comment = "-->" not in line
            yield ""
            continue
        marker = MARKDOWN_FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            yield ""
        elif marker:
            fence = marker[1]
            yield ""
        elif line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            yield ""
        else:
            yield line


def markdown_requirement_ids(path: Path) -> set[str] | None:
    """Read local IDs from the pack's requirements table or ID-led headings."""
    if path.suffix.lower() not in {".md", ".markdown"} or path.is_symlink():
        return None
    try:
        if path.resolve() != path:
            return None
        lines = list(markdown_lines(path.read_text(encoding="utf-8-sig")))
    except (OSError, UnicodeError):
        return None
    ids = set()
    found_table = in_table = False
    for index, line in enumerate(lines):
        heading = MARKDOWN_HEADING.match(line)
        if heading:
            local_id = heading[1].strip("`")
            if REQUIREMENT_ID.fullmatch(local_id):
                ids.add(local_id)
        cell = TABLE_FIRST_CELL.match(line)
        if REQUIREMENT_TABLE.match(line) and index + 1 < len(lines) and TABLE_SEPARATOR.fullmatch(lines[index + 1]):
            found_table = in_table = True
        elif in_table and cell:
            local_id = cell[1].strip().strip("`")
            if REQUIREMENT_ID.fullmatch(local_id):
                ids.add(local_id)
        else:
            in_table = False
    return ids if found_table or ids else None


SOURCE_HISTORY_LIMIT = 50
SOURCE_BYTES_LIMIT = 8 * 1024 * 1024


def source_only_appended(root: Path, filename: str, record: dict, current: str) -> bool:
    """True when the cited file still starts with the exact bytes the record saw, so only new text was added after it."""
    original = record.get("source_state")
    if not isinstance(original, str) or original[:2] not in {"f:", "x:"} or current[:2] != original[:2]:
        return False
    path = root / filename
    if path.is_symlink() or not path.is_file() or path.stat().st_size > SOURCE_BYTES_LIMIT:
        return False
    data = path.read_bytes()
    want = original[2:]
    size = record.get("source_size")
    if isinstance(size, int) and 0 < size <= len(data):
        return hashlib.sha256(data[:size]).hexdigest() == want
    # Records written before source_size existed: look for the cited version in the file's Git history.
    try:
        shas = git(root, "log", f"-n{SOURCE_HISTORY_LIMIT}", "--format=%H", "--", filename).decode().split()
    except ValueError:
        return False
    for sha in shas:
        try:
            blob = git(root, "show", f"{sha}:{filename}")
        except ValueError:
            continue
        if blob and len(blob) < len(data) and data.startswith(blob) and hashlib.sha256(blob).hexdigest() == want:
            return True
    return False


def decision_conflicts(records, superseded):
    active = defaultdict(list)
    for rec in records:
        item = rec["data"]
        if item["kind"] == "decision" and item["status"] == "accepted" and rec["id"] not in superseded:
            active[item["topic"]].append(rec)
    return {topic: sorted(rec["id"] for rec in group) for topic, group in sorted(active.items())
            if len({rec["data"]["summary"] for rec in group}) > 1}


def source_status(root, record):
    source = record["data"].get("source", "")
    if not source.startswith("file:"):
        return None
    current = file_state(root, source[5:])
    if current is None:
        return "missing"
    if current == record.get("source_state"):
        return "current"
    return "appended" if source_only_appended(root, source[5:], record, current) else "changed"


def project_view(root: Path, state: dict, records: list[dict], checks: list[dict]) -> dict:
    nodes: dict[str, dict] = {}
    edges = []
    superseded, closed_issues, closed_questions, retired = resolution_sets(records)
    closed = closed_decision_ids(records)
    covered = defaultdict(set)
    locators = defaultdict(dict)
    diagnostics = []
    by_id = {record["id"]: record for record in records}
    handles = handle_map(records)

    def node(ref: str, **details: object) -> None:
        nodes.setdefault(ref, {"id": ref}).update(details)

    def edge(start: str, relation: str, end: str, record_id: str) -> None:
        node(start)
        node(end)
        edges.append({"from": start, "relation": relation, "to": end, "source": record_id})

    tracked = names(git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z"))
    for filename in sorted(set(tracked)):
        if (memory_path(filename) or secret_path(filename) or filename.startswith(".agents/skills/")
                or filename == ".agents/ai-sdlc-install.json"):
            continue
        try:
            relpath(filename)
        except ValueError:
            continue
        folder = filename.partition("/")[0] if "/" in filename else "."
        edge(f"component:{folder}", "contains", f"file:{filename}", "git:inventory")

    for record in sorted(records, key=lambda entry: (entry["at"], entry["id"])):
        item = record["data"]
        ref = record["id"]
        details = {
            key: item[key]
            for key in ("source", "topic", "status", "severity", "category", "next_step", "exit_code", "environment", "result", "task", "feature")
            if key in item
        }
        node(ref, kind=item["kind"], label=item["summary"], handle=handles[ref], state=evidence(record, state),
             at=record["at"], branch=record["snapshot"].get("branch"),
             snapshot=record["snapshot"], **details)
        edge(item["work"], "contains", ref, ref)
        if item.get("task"):
            tref = item["task"] if item["task"].startswith("task:") else f"task:{item['task']}"
            edge(tref, "contains", ref, ref)
        if item.get("feature"):
            fref = item["feature"] if ":" in item["feature"] else f"feature:{item['feature']}"
            edge(fref, "contains", ref, ref)
        source = item.get("source")
        if source:
            source_id = f"source:{source}" if source.startswith(("https://", "http://")) else source
            edge(ref, "based_on", source_id, ref)
            if source.startswith("file:"):
                node(ref, source_status=source_status(root, record))
        head = record["snapshot"].get("head")
        if head and (record["paths"] or item["kind"] in {"test-run", "review", "release"}):
            relation = "checks" if item["kind"] == "test-run" and not record["snapshot"]["dirty"] else "based_on"
            edge(ref, relation, f"commit:{head}", ref)
        if item["kind"] == "test-run":
            edge(ref, "runs", item["case"], ref)
        if item["kind"] == "decision" and item["status"] == "accepted":
            for old in item["supersedes"]:
                prior = by_id.get(old, {}).get("data", {})
                if (prior.get("kind"), prior.get("status"), prior.get("topic")) != ("decision", "accepted", item["topic"]):
                    diagnostics.append(f"{ref} supersedes an absent or unrelated accepted decision: {old}")
                else:
                    edge(ref, "supersedes", old, ref)
        for filename, revision in record["paths"].items():
            covered[filename].add(revision)
            edge(ref, "affects", f"file:{filename}", ref)
        for identity, locator in item.get("artifacts", {}).items():
            edge(identity, "relates_to", f"file:{locator['path']}", ref)
            edge(item["work"], "contains", identity, ref)
            locators[identity][locator["path"]] = locator
        for link in item.get("links", []):
            edge(link["from"], link["relation"], link["to"], ref)
    conflicts = decision_conflicts(records, superseded)
    resolved = closed_issues | closed_questions
    for rec in records:
        ref = rec["id"]
        kind = rec["data"]["kind"]
        if kind == "decision":
            lifecycle = decision_state(rec, superseded, closed)
            if lifecycle:
                node(ref, state=lifecycle)
        elif ref in retired:
            node(ref, state="retired")
        elif ref in resolved:
            node(ref, state="resolved")
    for ref in nodes:
        if ref.startswith("event:") and ref not in by_id:
            diagnostics.append(f"missing linked event: {ref}")
        if ref.startswith("file:"):
            filename = relpath(ref[5:])
            path = root / filename
            if not path.parent.resolve().is_relative_to(root) or not path.is_file():
                node(ref, state="missing")
    artifact_conflicts = {}
    for identity, candidates in sorted(locators.items()):
        active = [locator for path, locator in candidates.items() if nodes[f"file:{path}"].get("state") != "missing"]
        node(identity, locators=list(candidates.values()))
        if len(active) == 1:
            node(identity, locator=active[0])
        elif len(active) > 1:
            artifact_conflicts[identity] = active
            node(identity, state="ambiguous")
        else:
            node(identity, state="missing")
    ids_by_path: dict[str, set[str] | None] = {}
    for identity, details in nodes.items():
        if not identity.startswith("req:") or details.get("state") in {"missing", "ambiguous"}:
            continue
        locator = details.get("locator", {})
        local_id = identity.partition("#")[2] or locator.get("anchor", "")
        if not locator or not REQUIREMENT_ID.fullmatch(local_id):
            node(identity, state="unverified")
            continue
        path = locator["path"]
        if path not in ids_by_path:
            ids_by_path[path] = markdown_requirement_ids(root / path)
        ids = ids_by_path[path]
        if ids is None:
            node(identity, state="unverified")
        elif local_id not in ids:
            node(identity, state="missing")
            diagnostics.append(f"missing requirement {identity} in {path} (expected {local_id})")
        else:
            node(identity, state="found")
    if state["head"]:
        commit = f"commit:{state['head']}"
        node(commit, state="committed-head")
        for check in checks:
            node(check["id"], label=check["name"], state=check["conclusion"] or check["status"],
                 scope=check["scope"], source=check["url"])
            edge(check["id"], "checks", commit, check["id"])
    changed = set(state["working_changes"]) | set(state["baseline_changes"])
    unlinked = [path for path in sorted(changed) if not covered[path] or file_state(root, path) not in covered[path]]
    resolved_issues: set[str] = set()
    labelled_issues: set[str] = set()
    resolved_questions: set[str] = set()
    for record in records:
        rdata = record["data"]
        verified_fix = rdata.get("kind") == "fix" and rdata.get("status") == "verified"
        if rdata.get("kind") == "review" or verified_fix:
            for target in rdata.get("resolves", []):
                resolved_issues.add(target)
                if verified_fix or rdata.get("resolution") in CLOSURE_RESOLUTIONS:
                    labelled_issues.add(target)
        if rdata.get("kind") in {"answer", "review"}:
            for target in rdata.get("resolves", []):
                resolved_questions.add(target)
    open_blockers: dict[str, list[str]] = defaultdict(list)
    open_severe_bugs: list[str] = []
    open_issues: list[str] = []
    open_bugs: list[str] = []
    open_questions: list[str] = []
    for record in records:
        ref = record["id"]
        item = record["data"]
        if item.get("kind") == "question" and ref not in resolved_questions:
            open_questions.append(ref)
            continue
        if item.get("kind") != "issue" or ref in resolved_issues:
            continue
        open_issues.append(ref)
        if is_bug(item):
            open_bugs.append(ref)
        for blocked in item.get("blocks", []):
            open_blockers[blocked].append(ref)
        if is_severe(item):
            open_severe_bugs.append(ref)
    stale_evidence = sorted(
        ref for ref, item in nodes.items()
        if item.get("state") == "stale" or item.get("source_status") in {"changed", "missing"}
    )
    return {"nodes": list(nodes.values()), "edges": edges, "unlinked_changes": unlinked,
            "uncommitted_records": state.get("uncommitted_records", []),
            "decision_conflicts": conflicts, "artifact_conflicts": artifact_conflicts,
            "open_blockers": {k: sorted(v) for k, v in sorted(open_blockers.items())},
            "open_severe_bugs": sorted(open_severe_bugs),
            "open_bugs": sorted(open_bugs),
            "open_issues": sorted(open_issues),
            "open_questions": sorted(open_questions),
            "unlabelled_severe_closures": sorted(
                record["id"] for record in records
                if record["data"].get("kind") == "issue" and is_severe(record["data"])
                and record["id"] in resolved_issues and record["id"] not in labelled_issues),
            "stale_evidence": stale_evidence,
            "missing_references": sorted(ref for ref, item in nodes.items() if item.get("state") == "missing"),
            "unverified_requirements": sorted(ref for ref, item in nodes.items()
                                              if ref.startswith("req:") and item.get("state") == "unverified"),
            "diagnostics": sorted(set(diagnostics))}


def tokenize_search_text(value: str) -> list[str]:
    """Tokenize free text and code identifiers into searchable lowercase terms."""
    tokens: list[str] = []
    for raw in SEARCH_TOKEN_RE.findall(value or ""):
        low = raw.lower().strip("._-")
        if len(low) >= 2 and low not in SEARCH_STOP_WORDS:
            tokens.append(low)
        split_camel = CAMEL_SPLIT_RE.sub(" ", raw)
        parts = [p.lower() for p in re.split(r"[^A-Za-z0-9]+", split_camel) if p]
        if len(parts) > 1:
            for part in parts:
                if len(part) >= 2 and part not in SEARCH_STOP_WORDS and part != low:
                    tokens.append(part)
    return tokens


def bm25_rank(docs: dict[str, list[str]], query_tokens: list[str], k1: float = 1.5, b: float = 0.75) -> list[tuple[str, float]]:
    """Pure-stdlib BM25 ranking over tokenized documents."""
    if not docs or not query_tokens:
        return []
    q_terms = list(dict.fromkeys(query_tokens))
    n_docs = len(docs)
    avgdl = sum(len(toks) for toks in docs.values()) / max(1, n_docs)
    df: Counter[str] = Counter()
    tf_map: dict[str, Counter[str]] = {}
    for doc_id, toks in docs.items():
        counts = Counter(toks)
        tf_map[doc_id] = counts
        for term in counts:
            df[term] += 1
    scored: list[tuple[str, float]] = []
    for doc_id, toks in docs.items():
        dl = len(toks)
        counts = tf_map[doc_id]
        score = 0.0
        for term in q_terms:
            freq = counts.get(term, 0)
            if not freq:
                continue
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            score += idf * (freq * (k1 + 1.0) / denom)
        if score > 0.0:
            scored.append((doc_id, score))
    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    return scored


def rrf_fuse(ranked_lists: list[list[str]], k: int = 60) -> dict[str, float]:
    """Reciprocal Rank Fusion (score = sum 1 / (k + rank)) across ranked ID lists."""
    scores: dict[str, float] = defaultdict(float)
    for items in ranked_lists:
        for rank, item_id in enumerate(items, start=1):
            scores[item_id] += 1.0 / (k + rank)
    return dict(scores)


def topic_similarity(a: str, b: str) -> float:
    """Blended token-Jaccard and character 3-gram Jaccard similarity for lesson topic dedup."""
    ta = set(tokenize_search_text(a))
    tb = set(tokenize_search_text(b))
    tok_sim = (len(ta & tb) / len(ta | tb)) if (ta and tb) else 0.0
    na = re.sub(r"[^a-z0-9]+", "", a.lower())
    nb = re.sub(r"[^a-z0-9]+", "", b.lower())
    ga = {na[i:i + 3] for i in range(max(0, len(na) - 2))} if len(na) >= 3 else ({na} if na else set())
    gb = {nb[i:i + 3] for i in range(max(0, len(nb) - 2))} if len(nb) >= 3 else ({nb} if nb else set())
    gram_sim = (len(ga & gb) / len(ga | gb)) if (ga and gb) else 0.0
    return max(tok_sim, 0.5 * tok_sim + 0.5 * gram_sim)


def find_similar_lesson_topics(topic: str, records: list[dict], threshold: float = 0.45) -> list[dict]:
    """Return active lesson topics lexically close to `topic` (excluding exact match)."""
    retired: set[str] = set()
    for rec in records:
        if rec["data"].get("kind") == "lesson":
            retired.update(rec["data"].get("contradicts", []))
    active_topics = sorted({
        rec["data"]["topic"]
        for rec in records
        if rec["data"].get("kind") == "lesson" and rec["id"] not in retired and rec["data"].get("topic") != topic
    })
    matches: list[dict] = []
    for existing in active_topics:
        sim = topic_similarity(topic, existing)
        if sim >= threshold:
            matches.append({"topic": existing, "similarity": round(sim, 2)})
    matches.sort(key=lambda item: (-item["similarity"], item["topic"]))
    return matches[:5]


def current_records(root, records):
    """Scope lifecycle evaluation before resolving or superseding any events."""
    if not records:
        return [], []
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True).decode().strip()
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD", allow_missing=True).decode().strip()
    scopes = branch_status_map(root, {"head": head, "branch": branch}, records)
    return ([r for r in records if scopes[r["id"]] != "other_branch"],
            [r for r in records if scopes[r["id"]] == "other_branch"])


def branch_status_map(root: Path, state: dict, records: list[dict]) -> dict[str, str]:
    """Classify each record's Git provenance relative to HEAD: ancestor, current_branch, other_branch, or unknown."""
    head = state.get("head")
    current_branch = state.get("branch")
    ancestor_cache: dict[str, bool] = {}

    def is_ancestor(sha: str) -> bool:
        if sha == head:
            return True
        if sha in ancestor_cache:
            return ancestor_cache[sha]
        try:
            proc = subprocess.run(
                ["git", "--no-optional-locks", "merge-base", "--is-ancestor", sha, head],
                cwd=root, capture_output=True, timeout=5,
            )
            ok = proc.returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        ancestor_cache[sha] = ok
        return ok

    statuses: dict[str, str] = {}
    for rec in records:
        snap = rec.get("snapshot", {})
        rec_head = snap.get("head")
        rec_branch = snap.get("branch")
        if not head or not rec_head:
            statuses[rec["id"]] = "current_branch" if (current_branch and rec_branch == current_branch) else "unknown"
        elif is_ancestor(rec_head):
            statuses[rec["id"]] = "ancestor"
        elif current_branch and rec_branch == current_branch:
            statuses[rec["id"]] = "current_branch"
        else:
            statuses[rec["id"]] = "other_branch"
    return statuses


def matches_branch_scope(status: str, branch_scope: str) -> bool:
    if branch_scope == "all":
        return True
    if branch_scope == "merged":
        return status in {"ancestor", "unknown"}
    if branch_scope == "current":
        return status in {"ancestor", "current_branch", "unknown"}
    return True


def focus(view: dict, query: str, limit: int, hops: int = 3, active_only: bool = False) -> dict:
    index = {
        node["id"]: node for node in view["nodes"]
        if not (active_only and (node.get("state") in CLOSED_DECISION_STATES | {"resolved", "retired", "stale"}
                                 or node.get("source_status") in {"changed", "missing"}
                                 or node.get("topic") in view["decision_conflicts"]))
    }
    edges = [edge for edge in view["edges"] if edge["from"] in index and edge["to"] in index
             and (not active_only or edge["source"] == "git:inventory" or edge["source"] in index)]
    if query and SHORT_REF.fullmatch(query) and not EVENT_ID.fullmatch(query):
        hits = [ref for ref in index if ref.startswith("event:") and ref[6:].startswith(SHORT_REF.fullmatch(query).group(1))]
        if len(hits) == 1:
            query = hits[0]
    token = query.casefold()
    if query:
        exact = [ref for ref in index if ref.casefold() in {token, f"file:{token}"}]
        matched = exact or [ref for ref, node in index.items()
                            if token in ref.casefold() or token in node.get("label", "").casefold()]
        if not matched:
            q_tokens = tokenize_search_text(query)
            if q_tokens:
                docs = {ref: tokenize_search_text(f"{ref} {node.get('label', '')}") for ref, node in index.items()}
                matched = [ref for ref, _ in bm25_rank(docs, q_tokens)]
    else:
        matched = [ref for ref in reversed(index) if not ref.startswith(("component:", "file:"))] or list(index)
    selected = set(matched[:limit])
    for _ in range(hops):
        neighbors = {ref for edge in edges if (edge["source"] != "git:inventory" or token.startswith("component:"))
                     and (edge["from"] in selected or edge["to"] in selected)
                     for ref in (edge["from"], edge["to"])}
        selected.update(sorted(neighbors - selected)[:max(0, limit - len(selected))])
    scoped = {}
    for key, value in view.items():
        if key in {"nodes", "edges"}:
            continue
        if not query:
            scoped[key] = value[:limit] if isinstance(value, list) else dict(list(value.items())[:limit])
        elif isinstance(value, dict):
            scoped[key] = {target: ids for target, ids in value.items()
                           if target in selected or any(i in selected for i in ids)}
        elif isinstance(value, list):
            scoped[key] = [item for item in value if isinstance(item, str) and
                           (item in selected or f"file:{item}" in selected)]
    scoped["project_counts"] = {key: len(value) for key, value in view.items() if key not in {"nodes", "edges"}}
    return {**scoped, "nodes": [index[ref] for ref in sorted(selected)],
            "edges": [edge for edge in edges if {edge["from"], edge["to"]} <= selected]}


def github_checks(repository: str, state: dict) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("GitHub repository must be OWNER/REPO")
    if not state["head"]:
        return []
    endpoint = f"repos/{repository}/commits/{state['head']}/check-runs?filter=all&per_page=100"
    result = subprocess.run(["gh", "api", endpoint, "--paginate", "--jq", ".check_runs[]"],
                            text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "could not read GitHub check runs")
    checks = []
    for line in result.stdout.splitlines():
        entry = json.loads(line)
        if entry["head_sha"] != state["head"]:
            continue
        checks.append({"id": f"check:{repository}#{entry['id']}", "name": entry["name"], "head": entry["head_sha"],
                       "status": entry["status"], "conclusion": entry.get("conclusion"), "url": entry["html_url"],
                       "scope": "committed-head-only" if state["dirty"] else "checked-out-head"})
    return checks


TEST_SIGNAL_RE = re.compile(
    r"(?:^={3,}|^-{3,}|Traceback \(most recent call last\)|\b(?:FAIL(?:ED|URE)?|ERROR|AssertionError|Exception|Ran \d+ tests?|\d+ passed|\d+ failed|\d+ skipped|Test Suites?:|Tests:|OK\b))",
    re.I,
)


def _summarize_test_output(
    stdout: str,
    stderr: str,
    exit_code: int | None,
    intent: str | None = None,
    max_lines: int = 40,
) -> tuple[list[str], int]:
    """Filter bulky test output down to failure blocks, summary lines, or intent-matched excerpts."""
    limit = max(10, int(max_lines))
    combined = stdout
    if stderr:
        combined = f"{stdout}\n--- stderr ---\n{stderr}" if stdout else stderr
    raw_lines = combined.splitlines()
    total = len(raw_lines)
    if total <= limit:
        return raw_lines, total

    intent_tokens = [tok.lower() for tok in re.findall(r"[A-Za-z0-9_.-]{2,}", intent or "")]
    selected_idx: set[int] = set()

    if intent_tokens:
        for i, ln in enumerate(raw_lines):
            low = ln.lower()
            if any(tok in low for tok in intent_tokens):
                for j in range(max(0, i - 1), min(total, i + 2)):
                    selected_idx.add(j)

    if exit_code not in (0, None):
        in_block = 0
        for i, ln in enumerate(raw_lines):
            if TEST_SIGNAL_RE.search(ln):
                selected_idx.add(i)
                in_block = 4
            elif in_block > 0:
                selected_idx.add(i)
                in_block -= 1
    else:
        for i, ln in enumerate(raw_lines):
            if TEST_SIGNAL_RE.search(ln):
                selected_idx.add(i)

    # Always include the last few non-empty lines for summary counts.
    tail_added = 0
    for i in range(total - 1, -1, -1):
        if raw_lines[i].strip():
            selected_idx.add(i)
            tail_added += 1
            if tail_added >= 8:
                break

    ordered = sorted(selected_idx)
    if len(ordered) > limit:
        head_keep = limit // 2
        tail_keep = limit - head_keep - 1
        kept_head = [raw_lines[i] for i in ordered[:head_keep]]
        kept_tail = [raw_lines[i] for i in ordered[-tail_keep:]]
        return kept_head + [f"... ({len(ordered) - head_keep - tail_keep} matched lines omitted; see cached log) ..."] + kept_tail, total
    return [raw_lines[i] for i in ordered], total


def run_test(root: Path, args: argparse.Namespace) -> int:
    work = work_ref(args.work)
    case = reference(args.case)
    coverage = sorted({reference(value) for value in args.covers})
    junit = root / relpath(args.junit) if args.junit else None
    if junit and (junit.exists() or junit.is_symlink() or not junit.resolve().is_relative_to(root.resolve())):
        raise ValueError("Use a fresh, absent JUnit report path in this repository")
    label = text(args.label, "test label")
    environment = text(args.environment, "test environment")
    output_ref = source_ref(args.evidence) if args.evidence else None
    before = snapshot(root)
    command = args.command[1:] if args.command and args.command[0] == "--" else args.command
    if not command:
        raise ValueError("provide a test command after --")
    directory = root / relpath(args.directory) if args.directory else root
    if not directory.resolve().is_relative_to(root) or not directory.is_dir():
        raise ValueError("test directory must be inside the checkout")
    attempt = uuid.uuid4().hex
    shield = bool(getattr(args, "compact", False) or getattr(args, "intent", None))
    raw_stdout = ""
    raw_stderr = ""
    try:
        if shield:
            result = subprocess.run(
                command, cwd=directory, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.timeout,
            )
            raw_stdout = result.stdout or ""
            raw_stderr = result.stderr or ""
        else:
            result = subprocess.run(command, cwd=directory, timeout=args.timeout)
        code = result.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"project-memory: test command unavailable ({type(exc).__name__})", file=sys.stderr)
        code = None
    after = snapshot(root)
    observed = code is not None and before["fingerprint"] and before["fingerprint"] == after["fingerprint"]
    log_rel: str | None = None
    if shield:
        # Write ephemeral full log ONLY after snapshot(root) so checkout fingerprinting is never affected.
        cache_dir = root / ".agents/cache/runs"
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            log_path = cache_dir / f"{attempt[:12]}.log"
            full_text = raw_stdout + (f"\n--- stderr ---\n{raw_stderr}" if raw_stderr else "")
            log_path.write_text(full_text, encoding="utf-8", errors="replace")
            log_rel = f".agents/cache/runs/{attempt[:12]}.log"
        except OSError:
            log_rel = None
        shown, total_lines = _summarize_test_output(
            raw_stdout, raw_stderr, code,
            intent=getattr(args, "intent", None),
            max_lines=getattr(args, "max_lines", 40),
        )
        header = f"[memory.py test shield] exit={code} raw_lines={total_lines} shown={len(shown)}"
        if log_rel:
            header += f" log={log_rel}"
        print(header)
        for ln in shown:
            print(ln)
    data = {"kind": "test-run", "work": work, "summary": label,
            "environment": environment, "exit_code": code, "case": case,
            "result": ("pass" if code == 0 else "fail") if observed else "unverified",
            "links": [{"from": case, "relation": "verifies", "to": target} for target in coverage]}
    if junit and code == 0:
        try:
            from work_graph import parse_junit_files
            ids = [c.split("#")[-1] for c in coverage if c.startswith("req:")]
            if not junit.resolve().is_relative_to(root.resolve()):
                raise ValueError("Report outside repository")
            report = parse_junit_files([junit], ids)
            if not report["passed"] or report["failed"] or any(report["by_id"].get(i) != "passed" for i in ids):
                raise ValueError("Report missing passing cases for declared requirements or contains failures")
            data["junit"] = report["by_id"]
            data["report_digest"] = hashlib.sha256(junit.read_bytes()).hexdigest()
        except (ImportError, OSError, ValueError) as exc:
            print(f"project-memory: {exc}", file=sys.stderr)
            observed = False
            data["result"] = "unverified"
    if getattr(args, "task", None):
        data["task"] = text(args.task, "task", 128)
    if getattr(args, "feature", None):
        data["feature"] = text(args.feature, "feature", 128)
    if not observed:
        before["fingerprint"] = None
    data["source"] = output_ref or f"test-run:{attempt}"
    if output_ref and coverage:
        data["mapping_source"] = output_ref
    record = save(root, data, before, {"attempt": attempt, "snapshot": before["fingerprint"]})
    verdict = {"id": record["id"], "result": data["result"], "exit_code": code}
    if log_rel:
        verdict["log_path"] = log_rel
    print(json.dumps(verdict), file=sys.stderr)
    if code is None:
        return 1
    if code == 0 and not observed:
        return 2
    return code if code >= 0 else 128 - code


def mermaid(view: dict, state: dict) -> str:
    workspace = "with local changes" if state["dirty"] else "clean"
    label = f"{state['branch'] or 'detached'} {state['head'] or 'unborn'} ({workspace})"
    lines = ["flowchart LR", f"    %% {label.encode('unicode_escape').decode()}"]
    ids = {node["id"]: f"n{i}" for i, node in enumerate(view["nodes"])}
    for node in view["nodes"]:
        caption = node.get("label", node["id"]) + (f" ({node['state']})" if "state" in node else "")
        caption = re.sub(r"[^a-zA-Z0-9_ .:/#()@+-]", " ", caption)
        lines.append(f'    {ids[node["id"]]}["{caption}"]')
    for edge in view["edges"]:
        lines.append(f'    {ids[edge["from"]]} -->|{edge["relation"]}| {ids[edge["to"]]}')
    return "\n".join(lines)


def dump_json(value: object, compact: bool = False) -> str:
    return json.dumps(value, separators=(",", ":")) if compact else json.dumps(value, indent=2)


def parse_timestamp(value: str) -> datetime:
    iso = value[:-1] + "+00:00" if value.endswith("Z") else value
    parsed = datetime.fromisoformat(iso)
    return parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def parse_since(spec: str | None) -> datetime | None:
    if not spec:
        return None
    raw = spec.strip()
    match = SINCE_REL.fullmatch(raw)
    if match:
        amount, unit = int(match.group(1)), match.group(2)
        if amount < 1:
            raise ValueError("--since duration must be positive")
        delta = {"h": timedelta(hours=amount), "d": timedelta(days=amount), "w": timedelta(weeks=amount)}[unit]
        return datetime.now(timezone.utc) - delta
    try:
        return parse_timestamp(raw)
    except ValueError as exc:
        raise ValueError(f"invalid --since value {spec!r}; use e.g. 24h, 7d, 2w, or YYYY-MM-DD") from exc


def git_sync_status(root: Path) -> dict:
    proc = subprocess.run(
        ["git", "--no-optional-locks", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"upstream": None, "ahead": 0, "behind": 0, "sync_warning": None}
    upstream = proc.stdout.strip()
    counts = subprocess.run(
        ["git", "--no-optional-locks", "rev-list", "--left-right", "--count", "HEAD...@{upstream}"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
    )
    ahead = behind = 0
    if counts.returncode == 0:
        parts = counts.stdout.strip().split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            ahead, behind = int(parts[0]), int(parts[1])
    warning = (
        f"Branch is {behind} commit(s) behind {upstream} — pull or rebase before editing or deciding "
        f"so teammates' latest logs and decisions are visible."
        if behind > 0 else None
    )
    return {"upstream": upstream, "ahead": ahead, "behind": behind, "sync_warning": warning}


def recent_git_commits(
    root: Path,
    records: list[dict],
    limit: int = 15,
    since: datetime | None = None,
) -> list[dict]:
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True).decode().strip()
    if not head:
        return []
    cmd = ["log", f"-n{limit}", "--format=%H%x1f%cI%x1f%s"]
    if since is not None:
        cmd.append(f"--since={since.isoformat()}")
    raw = git(root, *cmd, allow_missing=True).decode(errors="replace")
    captured_heads: set[str] = set()
    fix_commits: list[str] = []
    for rec in records:
        item = rec["data"]
        snap_head = rec["snapshot"].get("head")
        if snap_head and (rec["paths"] or item.get("kind") in BUILD_KINDS):
            captured_heads.add(snap_head)
        fc = item.get("fix_commit")
        if isinstance(fc, str):
            fix_commits.append(fc)
    commits = []
    for line in raw.splitlines():
        parts = line.split("\x1f", 2)
        if len(parts) != 3:
            continue
        sha, committed_at, subject = parts
        captured = sha in captured_heads or any(sha.startswith(fc) or fc.startswith(sha) for fc in fix_commits)
        commits.append({
            "sha": sha[:12],
            "full_sha": sha,
            "at": committed_at,
            "subject": sanitize_untrusted_text(subject).strip(),
            "captured": captured,
        })
    return commits


def closed_decision_ids(records: list[dict]) -> set[str]:
    """Proposals followed (same topic, same or later time) by an accepted or rejected decision are closed."""
    finals: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        item = rec["data"]
        if item.get("kind") == "decision" and item.get("status") in {"accepted", "rejected"}:
            finals[item.get("topic", "")].append(rec["at"])
    closed: set[str] = set()
    for rec in records:
        item = rec["data"]
        if item.get("kind") == "decision" and item.get("status") == "proposed":
            if any(at >= rec["at"] for at in finals.get(item.get("topic", ""), [])):
                closed.add(rec["id"])
    return closed


def reopened_ids(records: list[dict]) -> set[str]:
    return {target for rec in records if rec["data"].get("kind") == "issue" for target in rec["data"].get("reopens", [])}


def decision_state(record: dict, superseded: set[str], closed_decisions: set[str]) -> str | None:
    """Lifecycle label for a decision record, or None while it is still in force or awaiting a choice."""
    if record["id"] in superseded:
        return "superseded"
    if record["data"].get("status") == "rejected":
        return "rejected"
    if record["id"] in closed_decisions:
        return "closed"
    return None


def resolution_sets(records: list[dict]) -> tuple[set[str], set[str], set[str], set[str]]:
    superseded: set[str] = set()
    resolved_issues: set[str] = set()
    resolved_questions: set[str] = set()
    retired_lessons: set[str] = set()
    by_id = {rec["id"]: rec for rec in records}
    for rec in records:
        item = rec["data"]
        kind = item.get("kind")
        if kind == "decision" and item.get("status") == "accepted":
            for old in item.get("supersedes", []):
                prior = by_id.get(old, {}).get("data", {})
                if (prior.get("kind"), prior.get("status"), prior.get("topic")) == ("decision", "accepted", item.get("topic")):
                    superseded.add(old)
        if kind == "review" or (kind == "fix" and item.get("status") == "verified"):
            resolved_issues.update(item.get("resolves", []))
        if kind in {"answer", "review"}:
            resolved_questions.update(item.get("resolves", []))
        if kind == "lesson":
            retired_lessons.update(item.get("contradicts", []))
    return superseded, resolved_issues, resolved_questions, retired_lessons


def record_entry(
    record: dict,
    state: dict,
    superseded: set[str],
    resolved_issues: set[str],
    resolved_questions: set[str],
    retired_lessons: set[str],
    closed_decisions: set[str] = frozenset(),
    handles: dict[str, str] | None = None,
    reopened: set[str] = frozenset(),
    branch_statuses: dict[str, str] | None = None,
    lesson_confirmations: dict[str, int] | None = None,
) -> dict:
    item = record["data"]
    ref = record["id"]
    kind = item["kind"]
    entry_state = evidence(record, state)
    if kind == "decision" and decision_state(record, superseded, closed_decisions):
        entry_state = decision_state(record, superseded, closed_decisions)
    elif kind == "issue":
        entry_state = ("reopened" if ref in reopened else "resolved") if ref in resolved_issues else "open"
    elif kind == "question":
        entry_state = "resolved" if ref in resolved_questions else "open"
    elif kind == "lesson" and ref in retired_lessons:
        entry_state = "retired"
    entry: dict = {
        "id": ref,
        "at": record["at"],
        "kind": kind,
        "work": item["work"],
        "branch": record["snapshot"].get("branch"),
        "state": entry_state,
        "summary": item["summary"],
    }
    if branch_statuses and ref in branch_statuses:
        entry["branch_status"] = branch_statuses[ref]
    if kind == "lesson" and lesson_confirmations and item.get("topic") in lesson_confirmations:
        entry["confirmations"] = lesson_confirmations[item["topic"]]
    if handles and ref in handles:
        entry["handle"] = handles[ref]
    for field in ("topic", "status", "severity", "category", "next_step", "blocks", "resolves", "resolution", "reopens",
                  "refines", "fix_commit", "regression_test", "source", "discovered_from", "compacts", "task", "feature",
                  "verdict", *ISSUE_DETAIL_FIELDS, "options", *DECISION_DETAIL_FIELDS):
        if field in item and item[field] not in (None, [], ""):
            entry[field] = item[field]
    if record.get("paths"):
        entry["paths"] = sorted(record["paths"].keys())
    return entry


def matches_log_kind(item: dict, log_kind: str, open_only: bool) -> bool:
    kind = item.get("kind")
    if log_kind == "all":
        return True
    if log_kind == "build":
        return kind in BUILD_KINDS
    if log_kind == "decisions":
        return kind == "decision"
    if log_kind == "issues":
        return kind == "issue"
    if log_kind == "bugs":
        if kind == "issue":
            return is_bug(item)
        return (not open_only) and kind == "fix"
    if log_kind == "questions":
        return kind == "question" or ((not open_only) and kind == "answer")
    if log_kind == "lessons":
        return kind == "lesson"
    return False


def compacted_ids(records: list[dict]) -> set[str]:
    compacted: set[str] = set()
    for rec in records:
        data = rec.get("data", {})
        if data.get("kind") == "rollup":
            for cid in data.get("compacts", []) or []:
                compacted.add(cid)
    return compacted


def compact_records(root: Path, before_iso: str, apply: bool = False) -> dict:
    """Create a non-destructive rollup record for closed/historical events older than before_iso."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", before_iso):
        raise ValueError("--before must be an ISO date (YYYY-MM-DD)")
    cutoff = datetime.fromisoformat(before_iso + "T00:00:00+00:00")
    records = read_records(root)
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    already = compacted_ids(records)

    candidates: list[dict] = []
    preserved_open = 0
    for rec in sorted(records, key=lambda r: (r["at"], r["id"])):
        rid = rec["id"]
        if rid in already:
            continue
        item = rec["data"]
        kind = item.get("kind")
        if kind == "rollup":
            continue
        if parse_timestamp(rec["at"]) >= cutoff:
            continue
        # Never compact open issues/bugs, open questions, active accepted decisions, or active lessons
        if kind == "issue" and rid not in resolved_issues:
            preserved_open += 1
            continue
        if kind == "question" and rid not in resolved_questions:
            preserved_open += 1
            continue
        if kind == "decision" and not decision_state(rec, superseded, closed_decisions):
            preserved_open += 1
            continue
        if kind == "lesson" and rid not in retired_lessons:
            preserved_open += 1
            continue
        candidates.append(rec)

    candidate_ids = [r["id"] for r in candidates]
    by_kind: dict[str, int] = defaultdict(int)
    works: set[str] = set()
    for r in candidates:
        by_kind[r["data"]["kind"]] += 1
        works.add(r["data"]["work"])

    result: dict = {
        "before": before_iso,
        "applied": False,
        "candidate_count": len(candidate_ids),
        "by_kind": dict(sorted(by_kind.items())),
        "preserved_open_count": preserved_open,
        "candidate_ids": candidate_ids,
        "rollup_id": None,
    }
    if apply and candidate_ids:
        kind_desc = ", ".join(f"{k}={v}" for k, v in sorted(by_kind.items()))
        summary = f"Compacted {len(candidate_ids)} historical record(s) before {before_iso} ({kind_desc})"
        state = snapshot(root)
        # Chunk at 250 max compacts per rollup (matching list_field limit)
        payload = capture_payload({
            "work": "work:memory-compaction",
            "kind": "rollup",
            "summary": summary[:500],
            "compacts": candidate_ids[:250],
        })
        saved = save(root, payload, state, {"head": state["head"], "before": before_iso})
        result["applied"] = True
        result["rollup_id"] = saved["id"]
    return result


def matches_task_filter(item: dict, task_filter: str) -> bool:
    want = task_filter[5:] if task_filter.startswith("task:") else task_filter
    for candidate in (item.get("task", ""), item.get("work", "")):
        norm = candidate[5:] if isinstance(candidate, str) and candidate.startswith("task:") else str(candidate or "")
        if norm and norm == want:
            return True
    for blk in (item.get("blocks") or []):
        norm = blk[5:] if isinstance(blk, str) and blk.startswith("task:") else str(blk or "")
        if norm and norm == want:
            return True
    return False


def _matches_feature_filter(item: dict, feature_filter: str) -> bool:
    want = feature_filter.split(":", 1)[1] if feature_filter.startswith("feature:") else feature_filter
    cand = str(item.get("feature") or "")
    norm = cand.split(":", 1)[1] if cand.startswith("feature:") else cand
    return bool(norm and norm == want)


def build_log(
    root: Path,
    state: dict,
    records: list[dict],
    log_kind: str = "all",
    open_only: bool = False,
    since: datetime | None = None,
    work_filter: str | None = None,
    branch_filter: str | None = None,
    limit: int = 30,
    include_commits: bool = False,
    task_filter: str | None = None,
    feature_filter: str | None = None,
    branch_scope: str = "all",
) -> dict:
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    handles = handle_map(records)
    reopened = reopened_ids(records)
    compacted = compacted_ids(records)
    b_statuses = branch_status_map(root, state, records)
    lesson_conf = {les["topic"]: les["confirmations"] for les in summarize_lessons(records, compare_topics=False)["lessons"]}
    entries = []
    for rec in sorted(records, key=lambda r: (r["at"], r["id"]), reverse=True):
        if rec["id"] in compacted:
            continue
        item = rec["data"]
        if not matches_log_kind(item, log_kind, open_only):
            continue
        if work_filter and item.get("work") != work_filter:
            continue
        if task_filter and not matches_task_filter(item, task_filter):
            continue
        if feature_filter and not _matches_feature_filter(item, feature_filter):
            continue
        if branch_filter and rec["snapshot"].get("branch") != branch_filter:
            continue
        if not matches_branch_scope(b_statuses.get(rec["id"], "unknown"), branch_scope):
            continue
        if since is not None and parse_timestamp(rec["at"]) < since:
            continue
        entry = record_entry(rec, state, superseded, resolved_issues, resolved_questions, retired_lessons,
                             closed_decisions, handles, reopened, b_statuses, lesson_conf)
        if open_only and entry["state"] in {"resolved", "reopened", "retired"} | CLOSED_DECISION_STATES:
            continue
        entries.append(entry)
        if len(entries) >= limit:
            break
    result: dict = {
        "kind": log_kind,
        "open_only": open_only,
        "since": since.isoformat() if since else None,
        "work": work_filter,
        "task": task_filter,
        "feature": feature_filter,
        "branch": branch_filter,
        "branch_scope": branch_scope,
        "count": len(entries),
        "entries": entries,
    }
    if include_commits or log_kind in {"build", "all"}:
        commits = recent_git_commits(root, records, limit=limit, since=since)
        result["recent_commits"] = commits
        result["uncaptured_commits"] = [c for c in commits if not c["captured"]]
    return result


def md_cell(value: object) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()


def render_log_markdown(log_data: dict) -> str:
    title_map = {
        "all": "Project Log",
        "build": "Build Log",
        "decisions": "Decisions Log",
        "issues": "Issues Log",
        "bugs": "Bugs Log",
        "questions": "Questions Log",
        "lessons": "Lessons Log",
    }
    lines = [f"# {title_map.get(log_data['kind'], 'Project Log')}"]
    meta = []
    if log_data.get("open_only"):
        meta.append("open/active only")
    if log_data.get("since"):
        meta.append(f"since {log_data['since'][:10]}")
    if log_data.get("work"):
        meta.append(f"work `{log_data['work']}`")
    if log_data.get("branch"):
        meta.append(f"branch `{log_data['branch']}`")
    if meta:
        lines.append(f"_{', '.join(meta)}_")
    lines.append("")
    entries = log_data.get("entries", [])
    if not entries:
        lines.append("_(No matching project-memory records.)_")
    else:
        lines.append("| Date (UTC) | Handle | Kind | State | Work | Details | Summary |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for e in entries:
            details_parts = []
            for key in ("severity", "category", "status", "topic"):
                if e.get(key):
                    details_parts.append(f"{key}={e[key]}")
            if e.get("confirmations"):
                details_parts.append(f"confirmed={e['confirmations']}w")
            if e.get("branch_status") == "other_branch":
                details_parts.append(f"unmerged:{e.get('branch') or 'other'}")
            if e.get("next_step"):
                details_parts.append(f"next: {e['next_step']}")
            lines.append(
                f"| {md_cell(e['at'][:16])} | `{md_cell(e.get('handle', e['id']))}` | {md_cell(e['kind'])} | {md_cell(e['state'])} "
                f"| `{md_cell(e['work'])}` | {md_cell('; '.join(details_parts) or '-')} | {md_cell(e['summary'])} |"
            )
    detailed = [e for e in entries if any(e.get(f) for f in (*ISSUE_DETAIL_FIELDS, "options", *DECISION_DETAIL_FIELDS))]
    if detailed:
        lines.extend(["", "## Details"])
        for e in detailed:
            lines.append(f"- **`{e.get('handle', e['id'])}`** {md_cell(e['summary'])}")
            for field in (*ISSUE_DETAIL_FIELDS, *DECISION_DETAIL_FIELDS):
                if e.get(field):
                    lines.append(f"  - {field.replace('_', ' ')}: {md_cell(e[field])}")
            if e.get("options"):
                lines.append(f"  - options: {md_cell('; '.join(e['options']))}")
            if e.get("reopens"):
                lines.append(f"  - reopens: {', '.join(e['reopens'])}")
    commits = log_data.get("recent_commits")
    if commits is not None:
        lines.extend(["", "## Recent Git commits"])
        if not commits:
            lines.append("_(No commits in window.)_")
        else:
            lines.append("| Commit | Date | Memory captured? | Subject |")
            lines.append("| --- | --- | --- | --- |")
            for c in commits:
                cap = "yes" if c["captured"] else "no (git-only)"
                lines.append(
                    f"| `{md_cell(c['sha'])}` | {md_cell(c['at'][:16])} | {cap} | {md_cell(c['subject'])} |"
                )
    return "\n".join(lines)


def severity_rank(entry: dict) -> int:
    return {"S1": 0, "S2": 1, "S3": 2, "S4": 3}.get(entry.get("severity", ""), 4)


def build_resume(
    root: Path,
    state: dict,
    records: list[dict],
    view: dict,
    since: datetime | None = None,
    work_filter: str | None = None,
    branch_filter: str | None = None,
    limit: int = 15,
    task_filter: str | None = None,
    feature_filter: str | None = None,
    branch_scope: str = "all",
) -> dict:
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    handles = handle_map(records)
    reopened = reopened_ids(records)
    compacted = compacted_ids(records)
    b_statuses = branch_status_map(root, state, records)
    lesson_summary = summarize_lessons(records, compare_topics=False)
    lesson_conf = {les["topic"]: les["confirmations"] for les in lesson_summary["lessons"]}
    sync = git_sync_status(root)
    ordered = sorted(records, key=lambda r: (r["at"], r["id"]), reverse=True)

    latest_checkpoints: list[dict] = []
    seen_checkpoint_work: set[str] = set()
    recent_build: list[dict] = []
    open_issues: list[dict] = []
    open_bugs: list[dict] = []
    open_questions: list[dict] = []
    active_decisions: list[dict] = []
    open_decisions: list[dict] = []
    recent_lessons: list[dict] = []
    seen_accepted: set[tuple] = set()
    other_branch_count = 0

    for rec in ordered:
        if rec["id"] in compacted:
            continue
        item = rec["data"]
        if work_filter and item.get("work") != work_filter:
            continue
        if task_filter and not matches_task_filter(item, task_filter):
            continue
        if feature_filter and not _matches_feature_filter(item, feature_filter):
            continue
        if branch_filter and rec["snapshot"].get("branch") != branch_filter:
            continue
        b_stat = b_statuses.get(rec["id"], "unknown")
        if b_stat == "other_branch":
            other_branch_count += 1
        if not matches_branch_scope(b_stat, branch_scope):
            continue
        entry = record_entry(rec, state, superseded, resolved_issues, resolved_questions, retired_lessons,
                             closed_decisions, handles, reopened, b_statuses, lesson_conf)
        kind = item["kind"]
        in_window = since is None or parse_timestamp(rec["at"]) >= since

        if kind == "checkpoint" and item["work"] not in seen_checkpoint_work and len(latest_checkpoints) < limit:
            seen_checkpoint_work.add(item["work"])
            latest_checkpoints.append(entry)
        if kind in BUILD_KINDS and in_window and len(recent_build) < limit:
            recent_build.append(entry)
        if kind == "issue" and entry["state"] == "open":
            open_issues.append(entry)
            if is_bug(item):
                open_bugs.append(entry)
        if kind == "question" and entry["state"] == "open":
            open_questions.append(entry)
        if kind == "decision" and entry["state"] not in CLOSED_DECISION_STATES:
            # Re-recording the same accepted choice on a topic is one decision; keep the newest copy.
            same = (item.get("status"), item.get("topic"), item["summary"])
            if item.get("status") == "accepted" and same in seen_accepted:
                continue
            seen_accepted.add(same)
            if item["topic"] in view["decision_conflicts"] or rec["id"] in view["stale_evidence"]:
                continue
            if len(active_decisions) < limit:
                active_decisions.append(entry)
            if item.get("status") == "proposed" and len(open_decisions) < limit:
                open_decisions.append(entry)
        if kind == "lesson" and entry["state"] != "retired" and len(recent_lessons) < limit:
            recent_lessons.append(entry)

    # Sort open bugs/issues by severity (S1..S4, then unassigned), preserving newest-first within each tier
    open_bugs.sort(key=severity_rank)
    open_issues.sort(key=severity_rank)

    commits = recent_git_commits(root, records, limit=limit, since=since)
    promotable_count = sum(1 for les in lesson_summary["lessons"] if les["promotable"])
    # Uncommitted pack files would otherwise bury real work in progress, so they are reported as one count.
    pack_paths = pack_install_paths(root)
    dirty_all = sorted(state["working_changes"].keys())
    pack_dirty = [p for p in dirty_all if p in pack_paths]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "since": since.isoformat() if since else None,
        "branch_scope": branch_scope,
        "other_branch_records": other_branch_count,
        "workspace": {
            "branch": state["branch"],
            "head": state["head"],
            "dirty": state["dirty"],
            "upstream": sync["upstream"],
            "ahead": sync["ahead"],
            "behind": sync["behind"],
            "sync_warning": sync["sync_warning"],
            "dirty_files": [p for p in dirty_all if p not in pack_paths],
            "pack_install_dirty_count": len(pack_dirty),
            "unlinked_changes": [p for p in view["unlinked_changes"] if p not in pack_paths],
            "uncommitted_records": state.get("uncommitted_records", []),
        },
        "latest_checkpoints": latest_checkpoints,
        "recent_build": recent_build,
        "recent_commits": commits,
        "uncaptured_commits": [c for c in commits if not c["captured"]],
        "open_bugs": open_bugs[:limit],
        "open_issues": open_issues[:limit],
        "open_blockers": view["open_blockers"],
        "open_questions": open_questions[:limit],
        "active_decisions": active_decisions,
        "open_decisions": open_decisions,
        "decision_conflicts": view["decision_conflicts"],
        "unlabelled_severe_closures": view["unlabelled_severe_closures"],
        "stale_evidence": view["stale_evidence"],
        "recent_lessons": recent_lessons,
        "promotable_lessons_count": promotable_count,
        "diagnostics": view["diagnostics"],
    }


def render_resume_markdown(brief: dict) -> str:
    ws = brief["workspace"]
    lines = ["# Project Resume Brief", ""]
    if brief.get("delivery"):
        lines.extend(["## Next delivery action", "", brief["delivery"]["summary"], ""])
        for task in brief["delivery"].get("tasks", []):
            lines.append(f"- {task['id']} ({task['status']}) — {task['path']}")
        for key in ("pending", "approval_gaps", "files"):
            if brief["delivery"].get(key):
                lines.append(f"- {key}: " + ", ".join(brief["delivery"][key]))
    lines.append("## Workspace")
    lines.append(f"- **Branch:** `{ws['branch'] or 'detached'}` (`{(ws['head'] or 'unborn')[:12]}`)")
    if ws["upstream"]:
        lines.append(f"- **Upstream (`{ws['upstream']}`):** ahead {ws['ahead']}, behind {ws['behind']}")
    if ws["sync_warning"]:
        lines.append(f"- **Sync warning:** {ws['sync_warning']}")
    lines.append(f"- **Dirty files:** {', '.join(f'`{p}`' for p in ws['dirty_files']) or '(clean)'}")
    if ws.get("pack_install_dirty_count"):
        lines.append(f"- **Uncommitted AI SDLC pack files:** {ws['pack_install_dirty_count']} - commit the install on its own")
    if ws["unlinked_changes"]:
        lines.append(f"- **Unlinked changes:** {', '.join(f'`{p}`' for p in ws['unlinked_changes'])}")
    if ws["uncommitted_records"]:
        lines.append(f"- **Uncommitted memory records:** {len(ws['uncommitted_records'])} file(s) — stage with your next commit")

    lines.extend(["", "## Latest checkpoints"])
    if not brief["latest_checkpoints"]:
        lines.append("- _(none)_")
    else:
        for cp in brief["latest_checkpoints"]:
            status = f" [{cp['status']}]" if cp.get("status") else ""
            nxt = f" — **Next:** {cp['next_step']}" if cp.get("next_step") else ""
            lines.append(f"- `{cp['work']}` ({cp['at'][:16]}){status}: {cp['summary']}{nxt}")

    lines.extend(["", "## Open bugs & issues"])
    if not brief["open_issues"]:
        lines.append("- _(none)_")
    else:
        for iss in brief["open_issues"]:
            tags = [t for t in (iss.get("severity"), iss.get("category")) if t]
            tag_str = f" [{' / '.join(tags)}]" if tags else ""
            lines.append(f"- `{iss['work']}`{tag_str}: {iss['summary']} (`{iss.get('handle', iss['id'])}`)")

    if brief["open_questions"]:
        lines.extend(["", "## Open questions"])
        for q in brief["open_questions"]:
            lines.append(f"- `{q['work']}` ({q['at'][:16]}): {q['summary']} (`{q['id']}`)")

    if brief.get("open_decisions"):
        lines.extend(["", "## Open decisions (awaiting a choice)"])
        for dec in brief["open_decisions"]:
            lines.append(f"- **{dec.get('topic', '-')}**: {dec['summary']} (`{dec.get('handle', dec['id'])}`)")

    lines.extend(["", "## Active decisions"])
    if not brief["active_decisions"]:
        lines.append("- _(none)_")
    else:
        for dec in brief["active_decisions"]:
            branch_note = f" [unmerged branch: `{dec.get('branch')}`]" if dec.get("branch_status") == "other_branch" else ""
            lines.append(f"- **{dec.get('topic', '-')}** ({dec.get('status', '-')}){branch_note}: {dec['summary']}")
    if brief["decision_conflicts"]:
        lines.append(f"- **Decision conflicts:** {', '.join(brief['decision_conflicts'].keys())}")

    lines.extend(["", "## Recent build activity & Git commits"])
    if brief["recent_build"]:
        for ev in brief["recent_build"][:8]:
            lines.append(f"- [{ev['kind']} / {ev['state']}] `{ev['work']}` ({ev['at'][:16]}): {ev['summary']}")
    if brief["uncaptured_commits"]:
        lines.append(f"- **Git-only commits (not captured in memory):** {len(brief['uncaptured_commits'])}")
        for c in brief["uncaptured_commits"][:5]:
            lines.append(f"  - `{c['sha']}` ({c['at'][:16]}): {c['subject']}")
    if not brief["recent_build"] and not brief["uncaptured_commits"]:
        lines.append("- _(no recent activity in window)_")

    if brief["stale_evidence"] or brief["recent_lessons"] or brief["diagnostics"]:
        lines.extend(["", "## Alerts & lessons"])
        if brief["stale_evidence"]:
            lines.append(f"- **Stale evidence:** {len(brief['stale_evidence'])} item(s) — re-verify before Ready")
        if brief["diagnostics"]:
            lines.append(f"- **Diagnostics:** {'; '.join(brief['diagnostics'])}")
        for les in brief["recent_lessons"][:5]:
            conf = les.get("confirmations")
            proof = f" (confirmed: {conf} {'work' if conf == 1 else 'works'})" if conf else ""
            branch_note = f" [unmerged: `{les.get('branch')}`]" if les.get("branch_status") == "other_branch" else ""
            lines.append(f"- **Lesson (`{les.get('topic', '-')}`)**{proof}{branch_note}: {les['summary']}")
        if brief["promotable_lessons_count"]:
            lines.append(f"- **Promotable lessons:** {brief['promotable_lessons_count']} ready for `AGENTS.md` review (`memory.py lessons --promotable`)")

    return "\n".join(lines)


def summarize_lessons(records: list[dict], min_confirmations: int = 3, promotable_only: bool = False,
                      *, compare_topics: bool = True) -> dict:
    """Aggregate repo micro-skills (lessons): track evolution history, proof counts, near-duplicate topics, and promotion."""
    handles = handle_map(records)
    retired: set[str] = set()
    for rec in records:
        if rec["data"].get("kind") == "lesson":
            retired.update(rec["data"].get("contradicts", []))
    by_topic: dict[str, dict] = {}
    for rec in sorted(records, key=lambda r: (r["at"], r["id"])):
        item = rec["data"]
        if item.get("kind") != "lesson" or rec["id"] in retired:
            continue
        topic = item["topic"]
        bucket = by_topic.setdefault(
            topic,
            {"topic": topic, "summary": item["summary"], "works": set(), "events": [], "history": []},
        )
        bucket["summary"] = item["summary"]
        bucket["works"].add(item["work"])
        bucket["events"].append(rec["id"])
        hist_item = {
            "id": rec["id"],
            "handle": handles.get(rec["id"], rec["id"]),
            "at": rec["at"],
            "work": item["work"],
            "summary": item["summary"],
        }
        if item.get("refines"):
            hist_item["refines"] = item["refines"]
        bucket["history"].append(hist_item)
    entries = []
    for topic in sorted(by_topic):
        b = by_topic[topic]
        count = len(b["works"])
        promotable = count >= min_confirmations
        if promotable_only and not promotable:
            continue
        entries.append({
            "topic": topic,
            "summary": b["summary"],
            "confirmations": count,
            "evolution_count": len(b["history"]),
            "promotable": promotable,
            "works": sorted(b["works"]),
            "events": b["events"],
            "history": b["history"],
        })
    similar_pairs: list[dict] = []
    # Pairwise similarity is needed only for explicit lesson and metrics reports.
    topics_sorted = sorted(by_topic) if compare_topics else []
    for i, left in enumerate(topics_sorted):
        for right in topics_sorted[i + 1:]:
            sim = topic_similarity(left, right)
            if sim >= 0.45:
                similar_pairs.append({"topics": [left, right], "similarity": round(sim, 2)})
    similar_pairs.sort(key=lambda item: (-item["similarity"], item["topics"]))
    return {
        "min_confirmations": min_confirmations,
        "retired_count": len(retired),
        "similar_topics": similar_pairs[:10],
        "lessons": entries,
    }


def parse_until(value: str) -> datetime:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
        raise ValueError("--until must be an ISO date (YYYY-MM-DD)")
    return datetime.fromisoformat(value.strip() + "T23:59:59+00:00")


def _record_search_tokens(rec: dict, handle: str) -> list[str]:
    item = rec["data"]
    parts = [
        rec["id"],
        handle,
        item.get("kind", ""),
        item.get("work", ""),
        item.get("task", ""),
        item.get("feature", ""),
        item.get("topic", ""),
        item.get("topic", ""),
        item.get("summary", ""),
        item.get("summary", ""),
        item.get("next_step", ""),
        *(item.get(f, "") for f in ISSUE_DETAIL_FIELDS),
        *(item.get(f, "") for f in DECISION_DETAIL_FIELDS),
        *(item.get("options") or []),
        *(item.get("evidence") or []),
        *rec.get("paths", {}).keys(),
        *item.get("artifacts", {}).keys(),
    ]
    return tokenize_search_text(" ".join(str(p) for p in parts if p))


def search_records(
    root: Path,
    state: dict,
    records: list[dict],
    view: dict,
    query: str = "",
    log_kind: str = "all",
    active_only: bool = False,
    since: datetime | None = None,
    until: datetime | None = None,
    branch_scope: str = "all",
    hops: int = 2,
    budget_tokens: int = 2048,
) -> dict:
    """Deterministic 3-way hybrid search (BM25 + Graph neighborhood + Temporal) fused via RRF and token-budgeted."""
    if budget_tokens < 256:
        raise ValueError("--budget must be at least 256 tokens")
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    handles = handle_map(records)
    reopened = reopened_ids(records)
    compacted = compacted_ids(records)
    b_statuses = branch_status_map(root, state, records)
    lesson_conf = {les["topic"]: les["confirmations"] for les in summarize_lessons(records, compare_topics=False)["lessons"]}

    candidates: dict[str, dict] = {}
    entries_by_id: dict[str, dict] = {}
    for rec in records:
        rid = rec["id"]
        if rid in compacted:
            continue
        item = rec["data"]
        if not matches_log_kind(item, log_kind, active_only):
            continue
        if not matches_branch_scope(b_statuses.get(rid, "unknown"), branch_scope):
            continue
        rec_ts = parse_timestamp(rec["at"])
        if since is not None and rec_ts < since:
            continue
        if until is not None and rec_ts > until:
            continue
        entry = record_entry(rec, state, superseded, resolved_issues, resolved_questions, retired_lessons,
                             closed_decisions, handles, reopened, b_statuses, lesson_conf)
        if active_only and (entry["state"] in {"resolved", "reopened", "retired", "stale"} | CLOSED_DECISION_STATES
                            or rid in view["stale_evidence"] or item.get("topic") in view["decision_conflicts"]):
            continue
        candidates[rid] = rec
        entries_by_id[rid] = entry

    q_clean = query.strip()
    q_tokens = tokenize_search_text(q_clean)
    doc_tokens = {rid: _record_search_tokens(rec, handles.get(rid, "")) for rid, rec in candidates.items()}

    # 1. BM25 keyword signal
    bm25_hits = bm25_rank(doc_tokens, q_tokens) if q_tokens else []
    bm25_ids = [rid for rid, _ in bm25_hits]
    bm25_scores = dict(bm25_hits)

    # Exact handle / ID / work / path seed hits
    q_low = q_clean.casefold()
    exact_ids: list[str] = []
    if q_low:
        for rid, rec in candidates.items():
            handle = handles.get(rid, "").casefold()
            item = rec["data"]
            if (q_low in {rid.casefold(), handle, str(item.get("work", "")).casefold(),
                          str(item.get("task", "")).casefold(), str(item.get("topic", "")).casefold()}
                    or any(q_low == p.casefold() for p in rec.get("paths", {}))):
                exact_ids.append(rid)

    # 2. Graph neighborhood signal (BFS from exact + top BM25 seeds across view edges)
    graph_ids: list[str] = []
    graph_scores: dict[str, float] = {}
    seeds = list(dict.fromkeys(exact_ids + bm25_ids[:5]))
    if seeds and hops > 0:
        adj: dict[str, set[str]] = defaultdict(set)
        for edge in view.get("edges", []):
            if edge.get("source") == "git:inventory":
                continue
            adj[edge["from"]].add(edge["to"])
            adj[edge["to"]].add(edge["from"])
        for seed in seeds:
            dist_map: dict[str, int] = {seed: 0}
            queue: deque[str] = deque([seed])
            while queue:
                cur = queue.popleft()
                d = dist_map[cur]
                if d >= hops:
                    continue
                for nb in adj.get(cur, ()):
                    if nb not in dist_map:
                        dist_map[nb] = d + 1
                        queue.append(nb)
            for node_id, d in dist_map.items():
                if node_id in candidates:
                    graph_scores[node_id] = graph_scores.get(node_id, 0.0) + (1.0 / (1.0 + d))
        graph_ids = [rid for rid, _ in sorted(graph_scores.items(), key=lambda kv: (-kv[1], kv[0]))]

    # 3. Temporal signal (recency or midpoint-spread within explicit [since, until] window)
    if since is not None and until is not None and len(candidates) > 1:
        mid_ts = (since.timestamp() + until.timestamp()) / 2.0
        span = max(1.0, until.timestamp() - since.timestamp())
        buckets: dict[int, list[tuple[float, str]]] = defaultdict(list)
        for rid, rec in candidates.items():
            ts = parse_timestamp(rec["at"]).timestamp()
            b_idx = min(3, max(0, int(4 * (ts - since.timestamp()) / span)))
            prox = 1.0 - min(1.0, abs(ts - mid_ts) / (span / 2.0))
            rel = bm25_scores.get(rid, 0.0)
            buckets[b_idx].append((rel + 0.1 * prox, rid))
        for b_list in buckets.values():
            b_list.sort(key=lambda pair: (-pair[0], pair[1]))
        temporal_ids: list[str] = []
        depth = 0
        while len(temporal_ids) < len(candidates):
            added = False
            for b_idx in sorted(buckets):
                if depth < len(buckets[b_idx]):
                    temporal_ids.append(buckets[b_idx][depth][1])
                    added = True
            if not added:
                break
            depth += 1
    else:
        temporal_ids = [
            rid for rid, _ in sorted(candidates.items(), key=lambda kv: (kv[1]["at"], kv[0]), reverse=True)
        ]

    # Fuse via RRF (when query is given, restrict pool to lexically or structurally matched items)
    if q_clean:
        pool = set(exact_ids) | set(bm25_ids) | set(graph_ids)
        ranked_lists = [
            exact_ids,
            bm25_ids,
            graph_ids,
            [rid for rid in temporal_ids if rid in pool],
        ]
        rrf_scores = rrf_fuse([lst for lst in ranked_lists if lst], k=60)
        ordered_ids = [rid for rid, _ in sorted(rrf_scores.items(), key=lambda kv: (-kv[1], kv[0])) if rid in pool]
    else:
        rrf_scores = rrf_fuse([temporal_ids], k=60)
        ordered_ids = temporal_ids

    # Token-budgeted selection
    used_tokens = 0
    results: list[dict] = []
    for rid in ordered_ids:
        item_entry = dict(entries_by_id[rid])
        signals = []
        if rid in exact_ids:
            signals.append("exact")
        if rid in bm25_scores:
            signals.append("bm25")
        if rid in graph_scores:
            signals.append("graph")
        if rid in temporal_ids:
            signals.append("temporal")
        item_entry["score"] = round(rrf_scores.get(rid, 0.0), 5)
        item_entry["signals"] = signals
        est = max(20, len(json.dumps(item_entry, separators=(",", ":"))) // 4)
        if results and used_tokens + est > budget_tokens:
            break
        results.append(item_entry)
        used_tokens += est

    return {
        "query": q_clean,
        "kind": log_kind,
        "active_only": active_only,
        "branch_scope": branch_scope,
        "since": since.isoformat() if since else None,
        "until": until.isoformat() if until else None,
        "budget_tokens": budget_tokens,
        "used_tokens_approx": used_tokens,
        "total_matched": len(ordered_ids),
        "returned": len(results),
        "results": results,
    }


def bounded_search(data, render):
    """A result is either complete or omitted. Count the entire rendered output."""
    while True:
        for _ in range(4):
            output = render(data).rstrip("\n") + "\n"
            used = (len(output) + 3) // 4
            if data["used_tokens_approx"] == used:
                break
            data["used_tokens_approx"] = used
        if used <= data["budget_tokens"]:
            return output
        if len(data["results"]) <= 1:
            raise ValueError(f"Increase --budget to at least {used} for this search result")
        data["results"].pop()
        data["returned"] = len(data["results"])


def render_search_markdown(data: dict) -> str:
    lines = [f"# Project Memory Search: `{data['query'] or '(all)'}`", ""]
    lines.append(
        f"_Returned {data['returned']} of {data['total_matched']} match(es) "
        f"(~{data['used_tokens_approx']}/{data['budget_tokens']} tokens, scope={data['branch_scope']})_"
    )
    lines.append("")
    if not data["results"]:
        lines.append("_(No matching records.)_")
        return "\n".join(lines)
    for item in data["results"]:
        handle = item.get("handle", item["id"])
        tags = [item["kind"], item["state"]]
        if item.get("topic"):
            tags.append(f"topic={item['topic']}")
        if item.get("confirmations"):
            tags.append(f"confirmed:{item['confirmations']}w")
        if item.get("branch_status") == "other_branch":
            tags.append(f"unmerged:{item.get('branch') or 'other'}")
        lines.append(
            f"- **`{handle}`** [{' | '.join(tags)}] (`{item['work']}`, {item['at'][:10]}, "
            f"signals={','.join(item.get('signals', []))}): {item['summary']}"
        )
    return "\n".join(lines)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "general").lower()).strip("-")
    return (slug or "general")[:64]


def export_memory_tree(
    root: Path,
    state: dict,
    records: list[dict],
    out_dir: Path | None = None,
    branch_scope: str = "all",
) -> dict:
    """Project active decisions, consolidated lessons, and open issues into a deterministic OKF v0.3 Markdown tree."""
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    handles = handle_map(records)
    reopened = reopened_ids(records)
    compacted = compacted_ids(records)
    b_statuses = branch_status_map(root, state, records)

    scoped_records = [
        rec for rec in sorted(records, key=lambda r: (r["at"], r["id"]))
        if rec["id"] not in compacted and matches_branch_scope(b_statuses.get(rec["id"], "unknown"), branch_scope)
    ]
    lesson_summary = summarize_lessons(scoped_records, compare_topics=False)
    lesson_conf = {les["topic"]: les["confirmations"] for les in lesson_summary["lessons"]}

    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    stale_after = (datetime.now(timezone.utc) + timedelta(days=90)).strftime("%Y-%m-%d")

    def okf_header(title: str, desc: str, tags: list[str]) -> str:
        return "\n".join([
            "---",
            "type: wiki",
            f"title: {json.dumps(title)}",
            f"description: {json.dumps(desc)}",
            "status: draft",
            f'stale_after: "{stale_after}"',
            f"tags: [{', '.join(tags)}]",
            "sources: []",
            "generated:",
            '  by: "memory.py export-tree"',
            f'  at: "{today_iso}"',
            "verified: []",
            "---",
            "",
        ])

    files: list[dict] = []

    # 1. Lessons grouped by topic
    lesson_links: list[str] = []
    for les in lesson_summary["lessons"]:
        slug = _slugify(les["topic"])
        rel = f"lessons/{slug}.md"
        body_lines = [
            okf_header(f"Lesson: {les['topic']}", les["summary"], ["memory-tree", "lesson"]),
            f"# Lesson: {les['topic']}",
            "",
            f"- **Current rule:** {les['summary']}",
            f"- **Confirmations:** {les['confirmations']} work(s) ({', '.join(les['works'])})",
            f"- **Promotable:** {'yes' if les['promotable'] else 'no'}",
            "",
            "## Evolution history",
            "",
        ]
        for h in les["history"]:
            body_lines.append(f"- `{h['handle']}` ({h['at'][:10]}, `{h['work']}`): {h['summary']}")
        files.append({"path": rel, "content": "\n".join(body_lines) + "\n"})
        lesson_links.append(f"- [{les['topic']}]({slug}.md) — confirmed {les['confirmations']}x: {les['summary']}")
    if lesson_links:
        files.append({
            "path": "lessons/index.md",
            "content": okf_header("Lessons Index", "Consolidated project lessons grouped by topic.", ["memory-tree", "lesson"])
            + "# Lessons Index\n\n" + "\n".join(lesson_links) + "\n",
        })

    # 2. Active decisions grouped by feature or topic
    dec_groups: dict[str, list[dict]] = defaultdict(list)
    for rec in scoped_records:
        if rec["data"].get("kind") != "decision":
            continue
        entry = record_entry(rec, state, superseded, resolved_issues, resolved_questions, retired_lessons,
                             closed_decisions, handles, reopened, b_statuses, lesson_conf)
        if entry["state"] in CLOSED_DECISION_STATES:
            continue
        area = entry.get("feature") or entry.get("topic") or "general"
        dec_groups[_slugify(area)].append(entry)
    dec_links: list[str] = []
    for area_slug in sorted(dec_groups):
        rel = f"decisions/{area_slug}.md"
        body_lines = [
            okf_header(f"Decisions: {area_slug}", f"Active decisions for {area_slug}.", ["memory-tree", "decision"]),
            f"# Active Decisions — {area_slug}",
            "",
        ]
        for d in dec_groups[area_slug]:
            b_note = f" [unmerged: `{d.get('branch')}`]" if d.get("branch_status") == "other_branch" else ""
            body_lines.append(f"- **`{d.get('handle', d['id'])}`** ({d.get('topic', '-')}, `{d.get('status', '-')}`){b_note}: {d['summary']}")
            if d.get("reason"):
                body_lines.append(f"  - Reason: {d['reason']}")
        files.append({"path": rel, "content": "\n".join(body_lines) + "\n"})
        dec_links.append(f"- [{area_slug}]({area_slug}.md) ({len(dec_groups[area_slug])} active)")
    if dec_links:
        files.append({
            "path": "decisions/index.md",
            "content": okf_header("Decisions Index", "Active project decisions grouped by area.", ["memory-tree", "decision"])
            + "# Active Decisions Index\n\n" + "\n".join(dec_links) + "\n",
        })

    # 3. Open issues & bugs
    open_items: list[dict] = []
    for rec in scoped_records:
        if rec["data"].get("kind") != "issue":
            continue
        entry = record_entry(rec, state, superseded, resolved_issues, resolved_questions, retired_lessons,
                             closed_decisions, handles, reopened, b_statuses, lesson_conf)
        if entry["state"] == "open":
            open_items.append(entry)
    if open_items:
        open_items.sort(key=severity_rank)
        body_lines = [
            okf_header("Open Issues & Bugs", "Active unresolved issues and bugs.", ["memory-tree", "issue"]),
            "# Open Issues & Bugs",
            "",
        ]
        for iss in open_items:
            sev = iss.get("severity") or "-"
            cat = iss.get("category") or "issue"
            body_lines.append(f"- **`{iss.get('handle', iss['id'])}`** [{sev} / {cat}] (`{iss['work']}`): {iss['summary']}")
        files.append({"path": "issues/open.md", "content": "\n".join(body_lines) + "\n"})

    # Root index.md
    root_lines = [
        okf_header("Project Memory Tree", "Deterministic OKF projection of project memory.", ["memory-tree"]),
        "# Project Memory Tree",
        "",
        f"- **Branch:** `{state.get('branch') or 'detached'}` (scope: `{branch_scope}`)",
        f"- **Active lessons:** {len(lesson_summary['lessons'])}",
        f"- **Active decision groups:** {len(dec_groups)}",
        f"- **Open issues/bugs:** {len(open_items)}",
        "",
    ]
    if lesson_links:
        root_lines.append("- [Lessons](lessons/index.md)")
    if dec_links:
        root_lines.append("- [Active Decisions](decisions/index.md)")
    if open_items:
        root_lines.append("- [Open Issues & Bugs](issues/open.md)")
    files.insert(0, {"path": "index.md", "content": "\n".join(root_lines) + "\n"})

    written: list[str] = []
    if out_dir is not None:
        resolved_out = (root / out_dir).resolve() if not out_dir.is_absolute() else out_dir.resolve()
        if not resolved_out.is_relative_to(root):
            raise ValueError("--out must stay inside the repository root (recommended: .agents/cache/memory-tree)")
        for item in files:
            dest = resolved_out / item["path"]
            if dest.is_symlink():
                raise ValueError(f"refusing to write through symlink: {dest}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(item["content"], encoding="utf-8")
            written.append(dest.relative_to(root).as_posix())

    return {
        "branch_scope": branch_scope,
        "file_count": len(files),
        "written": written,
        "files": files if out_dir is None else [{"path": f["path"]} for f in files],
    }


def compute_stats(root: Path, state: dict, since: datetime | None = None) -> dict:
    """Compute local-only project memory health and velocity metrics (zero telemetry)."""
    records, corrupt = scan_records(root)
    view = project_view(root, state, records, [])
    superseded, resolved_issues, resolved_questions, retired_lessons = resolution_sets(records)
    closed_decisions = closed_decision_ids(records)
    b_statuses = branch_status_map(root, state, records)
    lesson_summary = summarize_lessons(records)
    by_kind: Counter[str] = Counter()
    active_decisions = 0
    open_decisions = 0
    for rec in records:
        item = rec["data"]
        k = item.get("kind", "unknown")
        by_kind[k] += 1
        if k == "decision":
            ds = decision_state(rec, superseded, closed_decisions)
            if ds not in CLOSED_DECISION_STATES:
                active_decisions += 1
                if item.get("status") == "proposed":
                    open_decisions += 1
    commits = recent_git_commits(root, records, limit=50, since=since)
    uncaptured = sum(1 for c in commits if not c["captured"])
    coverage_pct = round(100.0 * (len(commits) - uncaptured) / len(commits), 1) if commits else 100.0
    other_branch = sum(1 for st in b_statuses.values() if st == "other_branch")
    return {
        "branch": state.get("branch"),
        "head": state.get("head"),
        "total_records": len(records),
        "corrupt_records_count": len(corrupt),
        "by_kind": dict(sorted(by_kind.items())),
        "active_decisions": active_decisions,
        "open_decisions": open_decisions,
        "decision_conflicts": len(view["decision_conflicts"]),
        "open_issues": len(view["open_issues"]),
        "open_bugs": len(view["open_bugs"]),
        "open_severe_bugs": len(view["open_severe_bugs"]),
        "open_blockers": sum(len(v) for v in view["open_blockers"].values()),
        "open_questions": len(view["open_questions"]),
        "stale_evidence_count": len(view["stale_evidence"]),
        "active_lessons": len(lesson_summary["lessons"]),
        "promotable_lessons": sum(1 for les in lesson_summary["lessons"] if les["promotable"]),
        "similar_lesson_pairs": len(lesson_summary["similar_topics"]),
        "other_branch_records": other_branch,
        "recent_commits_total": len(commits),
        "uncaptured_commits_count": uncaptured,
        "capture_coverage_pct": coverage_pct,
    }


def configure_stdio() -> None:
    """Write UTF-8 even when a Windows console or pipe defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new_id = commands.add_parser("id", help="allocate a local work or artifact ID")
    new_id.add_argument("kind")
    entry = commands.add_parser("capture", help="capture a durable event from a JSON file or stdin (-)")
    entry.add_argument("input")
    entry.add_argument("--redact", action="store_true", help="mask detected secrets ([REDACTED:<type>]) and PII instead of rejecting the record")
    entry.add_argument("--exclude-pattern", action="append", default=[], metavar="LABEL",
                       help="skip a specific PII pattern (email, phone, ssn_us, credit_card); credential patterns cannot be excluded")
    ls = commands.add_parser("lessons", help="list confirmed repo micro-skills (lessons) ready for promotion")
    ls.add_argument("--promotable", action="store_true", help="only return lessons meeting confirmation threshold")
    ls.add_argument("--min-confirmations", type=int, default=3)
    ls.add_argument("--compact", action="store_true")
    res = commands.add_parser("resume", help="generate a chronological catch-up brief fusing Git and project memory")
    res.add_argument("--since", default="7d", help="time window for recent build activity and commits (e.g. 24h, 7d, 2w, YYYY-MM-DD, or 'all')")
    res.add_argument("--work", help="optional work/issue/task ID filter")
    res.add_argument("--task", help="optional task ID filter (e.g. TASK-CRM-05)")
    res.add_argument("--feature", help="optional feature/requirement doc ID filter (e.g. FEAT-01 or REQ-AUTH)")
    res.add_argument("--branch", help="optional branch name filter")
    res.add_argument("--branch-scope", choices=BRANCH_SCOPES, default="all",
                     help="filter by Git ancestry: all (default), merged (ancestor of HEAD), or current (ancestor + current branch)")
    res.add_argument("--limit", type=int, default=15, help="maximum entries per section")
    res.add_argument("--format", choices=("json", "markdown"), default="json")
    res.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    lg = commands.add_parser("log", help="render filterable build, decisions, issues, bugs, questions, or lessons logs")
    lg.add_argument("--kind", choices=LOG_KINDS, default="all")
    lg.add_argument("--open-only", action="store_true", help="exclude resolved issues/questions, superseded decisions, and retired lessons")
    lg.add_argument("--since", help="optional time window (e.g. 24h, 7d, 2w, YYYY-MM-DD)")
    lg.add_argument("--work", help="optional work/issue/task ID filter")
    lg.add_argument("--task", help="optional task ID filter (e.g. TASK-CRM-05)")
    lg.add_argument("--feature", help="optional feature/requirement doc ID filter (e.g. FEAT-01 or REQ-AUTH)")
    lg.add_argument("--branch", help="optional branch name filter")
    lg.add_argument("--branch-scope", choices=BRANCH_SCOPES, default="all",
                    help="filter by Git ancestry: all (default), merged (ancestor of HEAD), or current (ancestor + current branch)")
    lg.add_argument("--limit", type=int, default=30)
    lg.add_argument("--include-commits", action="store_true", help="include recent Git commits alongside memory entries")
    lg.add_argument("--format", choices=("json", "markdown"), default="json")
    lg.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    srch = commands.add_parser("search", help="ranked 3-way hybrid search (BM25 + graph + temporal via RRF) with token budget")
    srch.add_argument("query", nargs="?", default="", help="free-text terms, topic, handle, work ID, or path")
    srch.add_argument("--kind", choices=LOG_KINDS, default="all")
    srch.add_argument("--active-only", action="store_true", help="exclude resolved issues/questions, closed decisions, and retired lessons")
    srch.add_argument("--since", help="optional start window (e.g. 7d, 2w, YYYY-MM-DD)")
    srch.add_argument("--until", help="optional end date (YYYY-MM-DD)")
    srch.add_argument("--branch-scope", choices=BRANCH_SCOPES, default="all",
                      help="filter by Git ancestry: all (default), merged, or current")
    srch.add_argument("--hops", type=int, default=2, help="graph neighborhood hops around matched seeds (default: 2)")
    srch.add_argument("--budget", type=int, default=2048, help="approximate token budget (default: 2048, min: 256)")
    srch.add_argument("--format", choices=("json", "markdown"), default="json")
    srch.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    tree = commands.add_parser("export-tree", help="project active decisions, lessons, and open issues into an OKF Markdown tree")
    tree.add_argument("--out", type=Path, help="optional repo-relative output dir (recommended: .agents/cache/memory-tree)")
    tree.add_argument("--branch-scope", choices=BRANCH_SCOPES, default="all")
    tree.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    st = commands.add_parser("stats", help="local-only project memory health and commit-capture metrics")
    st.add_argument("--since", default="14d", help="commit coverage window (e.g. 7d, 14d, YYYY-MM-DD, or 'all')")
    st.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    cmp = commands.add_parser("compact", help="roll up closed historical records older than an ISO date (non-destructive)")
    cmp.add_argument("--before", required=True, help="ISO date cutoff YYYY-MM-DD")
    cmp.add_argument("--apply", action="store_true", help="write the rollup record (default is dry-run)")
    cmp.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
    for name in ("context", "graph", "check"):
        view = commands.add_parser(name)
        view.add_argument("--base", help="optional Git base for changes already committed on this branch")
        view.add_argument("--github", metavar="OWNER/REPO", help="read check runs from the existing GitHub CLI login")
        view.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
        if name != "check":
            view.add_argument("query", nargs="?", default="")
            view.add_argument("--limit", type=int, default=30)
            view.add_argument("--hops", type=int, default=3, help="neighborhood hop depth around matched seeds")
            view.add_argument("--active-only", action="store_true", help="exclude closed, superseded, rejected, retired and stale records")
        if name == "graph":
            view.add_argument("--format", choices=("json", "mermaid"), default="json")
    test = commands.add_parser("test", help="run an existing check and record its exact checkout evidence")
    test.add_argument("--work", required=True)
    test.add_argument("--task", help="optional task ID this test run proves (e.g. TASK-CRM-05)")
    test.add_argument("--feature", help="optional feature/requirement doc ID this test run proves")
    test.add_argument("--timeout", type=int, default=1800, help="test timeout in seconds (default 1800)")
    test.add_argument("--case", required=True)
    test.add_argument("--covers", action="append", default=[])
    test.add_argument("--junit", help="fresh, previously absent JUnit output path relative to the repository")
    test.add_argument("--label", required=True)
    test.add_argument("--environment", required=True)
    test.add_argument("--directory", help="optional working directory relative to the repo root")
    test.add_argument("--evidence", help="optional reference to the command output in an existing evidence home")
    test.add_argument("--compact", action="store_true", help="shield bulky output into .agents/cache/runs/ and print only summary/failure excerpts")
    test.add_argument("--intent", help="optional keyword filter (implies --compact) to return matching excerpts from bulky test output")
    test.add_argument("--max-lines", type=int, default=40, help="maximum filtered lines shown under --compact/--intent (default: 40)")
    test.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.action == "id":
            if not re.fullmatch(r"[a-z][a-z0-9-]*", args.kind) or args.kind in {"event", "file"}:
                raise ValueError("ID kind must be a prefix such as work, doc, or req")
            print(f"{args.kind}:{uuid.uuid4().hex}")
            return 0
        root = Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel")).strip()).resolve()
        if args.action == "capture":
            exclude = validate_exclude_patterns(args.exclude_pattern)
            raw = json.load(sys.stdin) if args.input == "-" else json.loads(Path(args.input).read_text(encoding="utf-8"))
            print(json.dumps(capture(root, raw, args.redact, exclude=exclude), indent=2))
            return 0
        if args.action == "lessons":
            if args.min_confirmations < 1:
                raise ValueError("--min-confirmations must be positive")
            records = read_records(root)
            print(dump_json(summarize_lessons(records, args.min_confirmations, args.promotable), args.compact))
            return 0
        if args.action == "compact":
            print(dump_json(compact_records(root, args.before, apply=args.apply), args.compact))
            return 0
        if args.action == "log":
            if args.limit < 1:
                raise ValueError("--limit must be positive")
            since_dt = None if (not args.since or args.since == "all") else parse_since(args.since)
            state = snapshot(root)
            records = read_records(root)
            log_data = build_log(
                root, state, records,
                log_kind=args.kind,
                open_only=args.open_only,
                since=since_dt,
                work_filter=args.work,
                branch_filter=args.branch,
                limit=args.limit,
                include_commits=args.include_commits,
                task_filter=args.task,
                feature_filter=args.feature,
                branch_scope=args.branch_scope,
            )
            if args.format == "markdown":
                print(render_log_markdown(log_data))
            else:
                print(dump_json(log_data, args.compact))
            return 0
        if args.action == "search":
            if args.hops < 0:
                raise ValueError("--hops must be non-negative")
            since_dt = None if (not args.since or args.since == "all") else parse_since(args.since)
            until_dt = parse_until(args.until) if args.until else None
            state = snapshot(root)
            records = read_records(root)
            if args.branch_scope != "all":
                scopes = branch_status_map(root, state, records)
                records = [r for r in records if matches_branch_scope(scopes[r["id"]], args.branch_scope)]
            view = project_view(root, state, records, [])
            result = search_records(
                root, state, records, view,
                query=args.query,
                log_kind=args.kind,
                active_only=args.active_only,
                since=since_dt,
                until=until_dt,
                branch_scope=args.branch_scope,
                hops=args.hops,
                budget_tokens=args.budget,
            )
            render = render_search_markdown if args.format == "markdown" else lambda d: dump_json(d, args.compact)
            print(bounded_search(result, render), end="")
            return 0
        if args.action == "export-tree":
            state = snapshot(root)
            records = read_records(root)
            result = export_memory_tree(root, state, records, out_dir=args.out, branch_scope=args.branch_scope)
            print(dump_json(result, args.compact))
            return 0
        if args.action == "stats":
            since_dt = None if (not args.since or args.since == "all") else parse_since(args.since)
            state = snapshot(root)
            print(dump_json(compute_stats(root, state, since=since_dt), args.compact))
            return 0
        if args.action == "resume":
            if args.limit < 1:
                raise ValueError("--limit must be positive")
            since_dt = None if (not args.since or args.since == "all") else parse_since(args.since)
            state = snapshot(root)
            records = read_records(root)
            if args.branch_scope != "all":
                scopes = branch_status_map(root, state, records)
                records = [r for r in records if matches_branch_scope(scopes[r["id"]], args.branch_scope)]
            view = project_view(root, state, records, [])
            brief = build_resume(
                root, state, records, view,
                since=since_dt,
                work_filter=args.work,
                branch_filter=args.branch,
                limit=args.limit,
                task_filter=args.task,
                feature_filter=args.feature,
                branch_scope=args.branch_scope,
            )
            # Recompute on this checkout. Never let an old checkpoint authorize new work.
            if (root / "context/definition-of-done.md").exists() or (root / ".agents/ai-sdlc-install.json").exists():
                try:
                    from work_graph import compute_dispatch, load_bundle
                    bundle = load_bundle(root)
                    decision = compute_dispatch(root, bundle)
                    brief["delivery"] = {key: decision[key] for key in ("action", "stage", "summary", "human_gate")}
                    brief["delivery"]["tasks"] = [{key: task[key] for key in ("id", "status", "path", "packet_command")}
                                                    for task in decision["tasks"] if "packet_command" in task]
                    brief["delivery"]["pending"] = sorted(bundle["open_decisions"])
                    brief["delivery"]["approval_gaps"] = bundle["approval_gaps"]
                    brief["delivery"]["files"] = sorted({path for t in bundle["tasks"].values()
                                                         if t["status"] in {"in_progress", "changes_requested", "in_review"}
                                                         and (not args.work or t["work"] == args.work)
                                                         and (not args.task or t["id"] == args.task)
                                                         for path in t["files_to_touch"]})
                    brief["delivery"]["artifacts"] = [
                        {k: row[k] for k in ("work", "role", "state", "paths")}
                        for row in bundle["artifact_plan"]["rows"] if row["state"] != "not applicable"]
                except (ImportError, OSError, ValueError, subprocess.SubprocessError):
                    brief["delivery"] = {"action": "fix_validation", "summary": "Cannot verify the current artifact plan."}
            if args.format == "markdown":
                print(render_resume_markdown(brief))
            else:
                print(dump_json(brief, args.compact))
            return 0
        if args.action == "test":
            return run_test(root, args)
        state = snapshot(root, args.base)
        corrupt: list[dict] = []
        if args.action == "check":
            records, corrupt = scan_records(root)
        else:
            records = read_records(root)
            if args.active_only:
                records, _ = current_records(root, records)
        checks = []
        unavailable = None
        if args.github:
            try:
                checks = github_checks(args.github, state)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                unavailable = str(exc)
        view = project_view(root, state, records, checks)
        if corrupt:
            view["diagnostics"] = list(view["diagnostics"]) + [
                f"{item['file']}: {item['error']}" for item in corrupt
            ]
        report = {"snapshot": state, **view}
        if corrupt:
            report["corrupt_records"] = corrupt
        if args.github:
            report["ci_checks"] = checks
        if unavailable:
            report["ci_unavailable"] = unavailable
        if args.action == "check":
            report.pop("nodes")
            report.pop("edges")
            if corrupt:
                for item in corrupt:
                    print(f"project-memory: {item['file']}: {item['error']}", file=sys.stderr)
            print(dump_json(report, args.compact))
            return 1 if corrupt or view["diagnostics"] or view["decision_conflicts"] or view["artifact_conflicts"] or unavailable else 0
        if args.limit < 1 or args.hops < 1:
            raise ValueError("--limit and --hops must be positive")
        if args.action == "graph" and not args.query and not args.active_only:
            selected = view
        else:
            selected = focus(view, args.query, args.limit, hops=args.hops, active_only=args.active_only)
            report["snapshot"] = {k: (v[:args.limit] if isinstance(v, list) else dict(list(v.items())[:args.limit])
                                      if isinstance(v, dict) else v) for k, v in state.items()}
            report["snapshot"]["working_change_count"] = len(state["working_changes"])
        if args.action == "graph" and args.format == "mermaid":
            print(mermaid(selected, state))
        else:
            print(dump_json({**report, **selected}, args.compact))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"project-memory: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
