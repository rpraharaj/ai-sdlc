#!/usr/bin/env python3
"""Validate OKF-aligned project documents and execute task-DAG queries (stdlib only).

Usage (from product repository root):
  python3 .agents/skills/project-memory/scripts/work_graph.py validate [--strict-okf] [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py analyze [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py artifacts [--release] [--strict] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py next [--track TRACK] [--claim --owner ID] [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py release <TASK-ID> --owner ID
  python3 .agents/skills/project-memory/scripts/work_graph.py mark <TASK-ID> --status STATUS [--evidence TEXT ...]
  python3 .agents/skills/project-memory/scripts/work_graph.py preflight [TASK-ID] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py reconcile TASK-ID [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py trace TASK-ID [--plan] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py context-for <PATH...> [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py packet <TASK-ID> [--budget N] [--format markdown|json]
  python3 .agents/skills/project-memory/scripts/work_graph.py status [--format text|json] [--brief] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py dispatch [--delegate] [--phase P] [--track T] [--max-parallel N] [--format text|json] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py evidence [--expect DIGEST] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py search <QUERY...> [--types T,...] [--budget N] [--json] [--compact]
  python3 .agents/skills/project-memory/scripts/work_graph.py coverage [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py impact <ID> [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py view [--format mermaid|json]
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

if sys.version_info < (3, 9):
    sys.exit("work_graph.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


sys.dont_write_bytecode = True
import delivery
import task_context
import memory
import shlex
import artifacts

VALID_TYPES = {
    "vision", "prd", "requirements", "feature-spec", "architecture", "design",
    "design-system", "data-model", "threat-model", "guidelines", "decision",
    "contract", "nfr", "task", "task-batch", "runbook", "rollback", "postmortem",
    "evaluation", "context", "index", "discover", "qa", "govern", "handoff",
    "concept", "metric", "wiki", "solution",
}
VALID_STATUS = {"outline", "draft", "review", "stable", "deprecated", "archived", "withdrawn"}
VALID_TASK_STATUS = {
    "outline", "draft", "ready", "in_progress", "in_review", "changes_requested", "blocked", "done", "withdrawn",
}
VALID_PRIORITIES = {"high", "medium", "low"}
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
SPLIT_FILES_THRESHOLD = 6
IN_FLIGHT = {"in_progress", "in_review", "changes_requested"}
STATUS_STYLE = {
    "outline": "#f4f6f7",
    "draft": "#f0f3f4",
    "ready": "#e5eef7",
    "in_progress": "#fbf0dc",
    "in_review": "#fbf0dc",
    "changes_requested": "#fbe7e5",
    "blocked": "#fbe7e5",
    "done": "#e4f3e9",
    "withdrawn": "#eceff1",
}
PLACEHOLDER_RE = re.compile(
    r"(?:<(?:title|YYYY-MM-DD|git-sha[^>\n]*|work-or-issue-id|one-sentence[^>\n]*|Task title|TASK-ID|what|short title|failure mode|initiative|system or area)>|\bTBD\b|\(none yet\))"
)
REQ_ID_RE = re.compile(r"^ {0,3}\|\s*(?:~~)?`?(R-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)`?(?:~~)?\s*\|", re.M)
SC_ID_RE = re.compile(r"@(SC-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)\b")
TC_TABLE_ID_RE = re.compile(r"^ {0,3}\|\s*(?:~~)?`?(TC-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)`?(?:~~)?\s*\|", re.M)
TC_TAG_ID_RE = re.compile(r"@(TC-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)\b")
BR_ID_RE = re.compile(r"^ {0,3}\|\s*(?:~~)?`?(BR-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)`?(?:~~)?\s*\|", re.M)
DECISION_ID_TABLE_RE = re.compile(r"^ {0,3}\|\s*`?(D-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)`?\s*\|", re.M)
DECISION_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_-])(D-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9_-])")
THREAT_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])((?:TM|T)(?:-[A-Z][A-Z0-9]*)*-\d+)(?![A-Za-z0-9_-])")
THREAT_TABLE_RE = re.compile(r"^\s*\|\s*`?((?:TM|T)(?:-[A-Z][A-Z0-9]*)*-\d+)`?\s*\|")
RESOLVED_DECISION_CELLS = frozenset({"resolved", "accepted", "decided", "closed", "done", "withdrawn"})
WITHDRAWN_HEADING_RE = re.compile(r"^ {0,3}#{2,4}\s+.*withdrawn\b", re.I)
OUTLINE_HEADING_RE = re.compile(r"^ {0,3}#{2,4}\s+.*outline\b", re.I)
DEFERRED_HEADING_RE = re.compile(r"^ {0,3}#{2,4}\s+.*deferred\b", re.I)
DEFERRED_TAG_RE = re.compile(r"@deferred\b", re.I)
JUNIT_MAX_BYTES = 10 * 1024 * 1024
JUNIT_UNSAFE_XML_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)\b", re.I)
COVERAGE_DOC_START = "<!-- ai-sdlc:coverage:start -->"
COVERAGE_DOC_END = "<!-- ai-sdlc:coverage:end -->"
INDEX_DOC_START = "<!-- ai-sdlc:index:start -->"
INDEX_DOC_END = "<!-- ai-sdlc:index:end -->"
DELIVERY_TIER_RE = re.compile(r"^\s*[-*]\s*\*\*Delivery tier:\*\*\s*`?(?:Tier\s+)?([SML])\b", re.M | re.I)
AC_ROW_RE = re.compile(r"^ {0,3}\|\s*`?(AC-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)`?\s*\|", re.M)
AC_REF_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:([A-Za-z][A-Za-z0-9_-]*)\.)?(AC-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9_-])")
AC_COVERED_LINE_RE = re.compile(r"\*\*PRD (?:ACs|acceptance(?: criteria)?) covered:?\*\*", re.I)
CHECKLIST_HEADING_RE = re.compile(r"^ {0,3}#{2,4}\s+.*coverage checklist", re.I)
SC_TOKEN_RE = re.compile(r"\bSC-[A-Za-z0-9]")
ENFORCING_TASK_STATUSES = frozenset({"ready", "in_progress", "in_review", "changes_requested", "blocked", "done"})
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
LEGACY_DOC_WARNING_LIMIT = 5
GIT_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$", re.I)
WEASEL_WORD_RE = re.compile(
    r"\b(fast|quickly|gracefully|appropriate|appropriately|user[- ]friendly|seamless|seamlessly|properly|efficiently|adequately|etc\.)\b",
    re.I,
)
STUB_MARKER_RE = re.compile(
    r"(?:\bNotImplementedError\b|TODO:\s*implement|FIXME:\s*implement|throw\s+new\s+Error\s*\(\s*['\"]not implemented|\bunimplemented!\s*\(|panic\s*\(\s*['\"]not implemented)",
    re.I,
)
CLAIMS_REL = ".agents/cache/claims.json"
BACKTICK_TOKEN_RE = re.compile(r"`([^`\n]+)`")
SEARCH_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
CAMEL_SPLIT_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
SEARCH_STOP_WORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "what",
    "your", "our", "use", "only", "not", "are", "was", "were", "have", "has", "had",
    "can", "will", "should", "how", "about", "need", "want", "before", "after",
    "all", "any", "one", "out", "new", "more", "but", "its", "they", "them",
})


def load_pinned_session_context(root: Path) -> list[str]:
    """Read optional `session_context:` paths from context/resources.yaml (1-10 non-secret existing repo paths)."""
    res_path = root / "context/resources.yaml"
    if not res_path.is_file() or res_path.is_symlink():
        return []
    try:
        lines = res_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []
    pinned: list[str] = []
    in_section = False
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            if stripped.startswith("session_context:"):
                val = stripped.split(":", 1)[1].strip()
                in_section = not bool(val) or val == "[]"
                if val.startswith("[") and val.endswith("]"):
                    for part in val[1:-1].split(","):
                        cand = part.strip().strip('"').strip("'")
                        if cand:
                            pinned.append(cand)
                    in_section = False
            else:
                in_section = False
            continue
        if not in_section:
            continue
        if stripped.startswith("- "):
            rest = stripped[2:].strip()
            if rest.startswith("path:"):
                cand = rest.split(":", 1)[1].strip().strip('"').strip("'")
            elif ":" not in rest:
                cand = rest.strip('"').strip("'")
            else:
                cand = ""
            if cand:
                pinned.append(cand)
        elif stripped.startswith("path:"):
            cand = stripped.split(":", 1)[1].strip().strip('"').strip("'")
            if cand:
                pinned.append(cand)
    out: list[str] = []
    for rel in pinned:
        norm = rel.replace("\\", "/").removeprefix("./")
        if not norm or ".." in PurePosixPath(norm).parts or norm.startswith("/") or memory.secret_path(norm):
            continue
        full = (root / norm).resolve()
        if full == root.resolve() / norm and full.is_file():
            if norm not in out:
                out.append(norm)
        if len(out) >= 10:
            break
    return out


def git_file_head(root: Path, rel_path: str, cache: dict[str, str | None]) -> str | None:
    if rel_path in cache:
        return cache[rel_path]
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "log", "-n", "1", "--format=%H", "--", rel_path],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
        sha = proc.stdout.strip() if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        sha = ""
    cache[rel_path] = sha or None
    return cache[rel_path]


def git_is_ancestor(root: Path, ancestor: str, descendant: str, cache: dict[tuple[str, str], bool]) -> bool:
    if ancestor == descendant:
        return True
    key = (ancestor, descendant)
    if key in cache:
        return cache[key]
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "merge-base", "--is-ancestor", ancestor, descendant],
            capture_output=True, timeout=5,
        )
        ok = proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        ok = False
    cache[key] = ok
    return ok


def git_dirty_paths(root: Path) -> set[str]:
    """Return repo-relative paths modified in the index or working tree (for pre-commit drift checks)."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "--no-optional-locks", "status", "--porcelain=v1", "-z", "--no-renames"],
            capture_output=True, timeout=5,
        )
        if proc.returncode != 0:
            return set()
    except (OSError, subprocess.SubprocessError):
        return set()
    dirty: set[str] = set()
    for entry in proc.stdout.split(b"\0"):
        if len(entry) > 3:
            dirty.add(entry[3:].decode("utf-8", errors="replace"))
    return dirty


def strip_generated_coverage(text: str) -> str:
    for start, end in ((COVERAGE_DOC_START, COVERAGE_DOC_END), (INDEX_DOC_START, INDEX_DOC_END)):
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), "", text, flags=re.S)
    return text


def delivery_tier(root: Path) -> str | None:
    """Read `- **Delivery tier:** S|M|L` from context/definition-of-done.md; None when absent or unknown."""
    path = root / "context/definition-of-done.md"
    if not path.is_file() or path.is_symlink():
        return None
    match = DELIVERY_TIER_RE.search(path.read_text(encoding="utf-8", errors="ignore"))
    return match.group(1).upper() if match else None


def checklist_gaps(body: str, require_core: bool = False) -> list[dict] | None:
    """Rows of a tiered coverage checklist that name no scenario and give no reason; None when the doc has no checklist."""
    lines = strip_code_and_comments(body).splitlines()
    start = next((i for i, line in enumerate(lines) if CHECKLIST_HEADING_RE.match(line)), None)
    if start is None:
        return None
    gaps: list[dict] = []
    declared = set(SC_ID_RE.findall(body)) | set(TC_TABLE_ID_RE.findall(body)) | set(TC_TAG_ID_RE.findall(body))
    seen = set()
    for line in lines[start + 1:]:
        if re.match(r"^ {0,3}#{1,4}\s", line):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0].lower() not in {"core", "extended"}:
            continue
        tier, category, scenarios, reason = cells[0].capitalize(), cells[1], cells[2], cells[3]
        code = re.search(r"`([^`]+)`", category)
        label = (code.group(1) if code else category.split()[0] if category else "?").split("/")[0]
        reason = re.sub(r"<[^>]*>", "", reason).strip()
        if tier == "Core":
            seen.add(label)
        refs = set(re.findall(r"\b(?:SC|TC)-[\w-]+", scenarios))
        if refs and refs <= declared:
            continue
        if refs:
            gaps.append({"tier": tier, "category": label, "unknown": sorted(refs - declared)})
            continue
        if reason and (tier == "Extended" or reason.lower().strip(" .") not in {"n/a", "na", "-", "none"}):
            continue
        gaps.append({"tier": tier, "category": label})
    if require_core:
        gaps.extend({"tier": "Core", "category": cat} for cat in
                    ("POS", "NEG", "EDGE", "PERM", "DATA", "COMPAT") if cat not in seen)
    return gaps


def strip_code_and_comments(text: str) -> str:
    text = strip_generated_coverage(text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*$", "", text, flags=re.M | re.S)


def parse_scalar(raw: str):
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        if val.startswith('"'):
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                return val[1:-1]
        return val[1:-1].replace("''", "'")
    if val == "[]":
        return []
    if val == "{}":
        return {}
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part) for part in inner.split(",")]
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False
    if val.lower() in {"null", "~"}:
        return None
    return val


def parse_okf_frontmatter(text: str) -> tuple[dict | None, str]:
    """Parse a clean YAML frontmatter subset (scalars, lists, shallow nested dicts/list-of-dicts)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise ValueError("unterminated YAML frontmatter") from exc
    meta: dict = {}
    i = 1
    while i < end:
        line = lines[i]
        i += 1
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s*(.*))?$", line)
        if not m:
            raise ValueError(f"unsupported frontmatter line: {line!r}")
        key, rest = m.group(1), (m.group(2) or "").strip()
        if rest:
            # Strip trailing inline comment outside quotes
            if not (rest.startswith(('"', "'", "["))):
                rest = re.sub(r"\s+#.*$", "", rest).strip()
            meta[key] = parse_scalar(rest)
            continue
        # Look ahead for indented block (list or mapping)
        block: list[str] = []
        while i < end and (lines[i].startswith("  ") or not lines[i].strip()):
            if lines[i].strip() and not lines[i].strip().startswith("#"):
                block.append(lines[i])
            i += 1
        if not block:
            meta[key] = []
            continue
        first = block[0].lstrip()
        if first.startswith("- "):
            items: list = []
            cur_obj: dict | None = None
            for bline in block:
                indent = len(bline) - len(bline.lstrip())
                content = bline.lstrip()
                if content.startswith("- "):
                    item_text = content[2:].strip()
                    kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", item_text)
                    if kv:
                        cur_obj = {kv.group(1): parse_scalar(kv.group(2))}
                        items.append(cur_obj)
                    else:
                        cur_obj = None
                        items.append(parse_scalar(item_text))
                elif indent >= 4 and cur_obj is not None:
                    kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", content)
                    if kv:
                        cur_obj[kv.group(1)] = parse_scalar(kv.group(2))
            meta[key] = items
        else:
            obj: dict = {}
            for bline in block:
                kv = re.match(r"^\s+([A-Za-z0-9_-]+):\s*(.*)$", bline)
                if kv:
                    obj[kv.group(1)] = parse_scalar(kv.group(2))
            meta[key] = obj
    body = "\n".join(lines[end + 1:]).lstrip("\n")
    return meta, body


def posix_rel(path: Path, root: Path) -> str:
    return PurePosixPath(*path.relative_to(root).parts).as_posix()


SEVERE_CLOSURE_RESOLUTIONS = frozenset({"wont_fix", "duplicate", "not_reproducible", "accepted_risk"})


def task_target(ref: str) -> str:
    """Map a typed task reference (`task:TASK-1`) to the bare ID tasks are keyed by; other refs pass through."""
    return ref[5:] if isinstance(ref, str) and ref.startswith("task:") else ref


def load_memory_blockers(
    root: Path, records: list[dict] | None = None,
) -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    """Read open blockers, open S1/S2 bugs, and S1/S2 bugs closed without a labelled reason, keyed by target.

    Targets are task IDs (a `task:` prefix is stripped so `task:TASK-1` gates `TASK-1`) or other work references.
    """
    if records is None:
        records = memory.read_records(root)
    blocked_by: dict[str, list[str]] = defaultdict(list)
    severe_bugs: dict[str, list[str]] = defaultdict(list)
    unlabelled: dict[str, list[str]] = defaultdict(list)
    resolved_ids = set()
    labelled_ids = set()
    for rec in records:
        data = rec["data"]
        kind = data.get("kind")
        verified_fix = kind == "fix" and data.get("status") == "verified"
        if kind == "review" or verified_fix:
            for target in data.get("resolves", []) or []:
                resolved_ids.add(target)
                if verified_fix or data.get("resolution") in SEVERE_CLOSURE_RESOLUTIONS:
                    labelled_ids.add(target)
    for rec in records:
        rid = rec.get("id", "")
        data = rec["data"]
        if data.get("kind") != "issue":
            continue
        # Risks and doc gaps carry a severity for triage only; they gate tasks through explicit `blocks`.
        severe = memory.is_severe(data)
        targets = (
            {task_target(data.get("work", "")), task_target(data.get("task", ""))}
            | {task_target(b) for b in data.get("blocks", []) or []}
        )
        for link in data.get("links", []) or []:
            if isinstance(link, dict):
                targets.add(task_target(link.get("to", "")))
        targets.discard("")
        if rid in resolved_ids:
            if severe and rid not in labelled_ids:
                for t in targets:
                    unlabelled[t].append(rid)
            continue
        for target in data.get("blocks", []) or []:
            blocked_by[task_target(target)].append(rid)
        if severe:
            for t in targets:
                severe_bugs[t].append(rid)
    return blocked_by, severe_bugs, unlabelled


BATCH_HEADING_RE = re.compile(r"^ {0,3}(#{2,4})[ \t]+(.+?)[ \t]*#*[ \t]*$")
BATCH_FIELD_RE = re.compile(r"^ {0,3}[-*][ \t]+\*\*(?P<label>[^*\n]+?):\*\*[ \t]*(?P<value>.*?)[ \t]*$")
BATCH_STATUS_LINE_RE = re.compile(r"^(?P<prefix> {0,3}[-*][ \t]+\*\*Status:\*\*)[ \t]*.*$")
BATCH_EVIDENCE_LINE_RE = re.compile(r"^(?P<prefix> {0,3}[-*][ \t]+\*\*Evidence:\*\*)[ \t]*(?P<value>.*?)[ \t]*$")
TRACE_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])((?:R|SC|TC)-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)")


def parse_requirement_entries(body: str, doc_status: str = "draft", doc_type: str = "requirements") -> list[dict]:
    """Extract requirement (R-*), scenario (@SC-*), and test-case (TC-*) entries with lifecycle status.

    Supports both legacy (`R-1`, `@SC-01`) and qualified (`R-AUTH-001`, `@SC-AUTH-01`, `TC-TASK-01-01`) IDs,
    `outline` and `withdrawn` requirement statuses, and `@deferred` tags/sections.
    """
    entries: list[dict] = []
    in_withdrawn = doc_status == "withdrawn"
    in_outline = doc_status == "outline"
    in_deferred = False
    in_fence = False
    fence_lang = ""
    fence_char = ""
    fence_len = 0

    for line in strip_generated_coverage(body).splitlines():
        stripped = line.strip()
        fm = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if fm:
            marker, info = fm.group(1), fm.group(2).strip().lower()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_lang = info.split()[0] if info else ""
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and not info:
                in_fence = False
                fence_lang = ""
                continue

        if not in_fence and re.match(r"^ {0,3}#{1,6}\s+", line):
            if WITHDRAWN_HEADING_RE.match(line):
                in_withdrawn = True
                in_outline = False
                in_deferred = False
            elif DEFERRED_HEADING_RE.match(line):
                in_deferred = True
                in_withdrawn = doc_status == "withdrawn"
                in_outline = doc_status == "outline"
            elif OUTLINE_HEADING_RE.match(line):
                in_outline = True
                in_withdrawn = doc_status == "withdrawn"
                in_deferred = False
            else:
                in_withdrawn = doc_status == "withdrawn"
                in_outline = doc_status == "outline"
                in_deferred = False
            continue

        if not in_fence:
            if doc_type in {"requirements", "feature-spec", "prd"}:
                rm = REQ_ID_RE.match(line)
                if rm:
                    rid = rm.group(1)
                    cells = [c.strip().strip("*`").lower() for c in line.split("|")]
                    struck = f"~~{rid}~~" in line or f"~~`{rid}`~~" in line
                    if in_withdrawn or struck or any(c in {"withdrawn", "(withdrawn)", "[withdrawn]"} for c in cells):
                        rstatus = "withdrawn"
                    elif in_outline or any(c in {"outline", "(outline)", "[outline]"} for c in cells):
                        rstatus = "outline"
                    else:
                        rstatus = "active"
                    deferred = (
                        rstatus != "withdrawn"
                        and (
                            in_deferred
                            or bool(DEFERRED_TAG_RE.search(line))
                            or any(c in {"deferred", "@deferred", "(deferred)", "[deferred]"} for c in cells)
                        )
                    )
                    must = any(c == "must" for c in cells)
                    entries.append({"id": rid, "kind": "R", "status": rstatus, "deferred": deferred, "must": must})
            if doc_type in {"requirements", "feature-spec", "prd", "qa"}:
                tm = TC_TABLE_ID_RE.match(line)
                if tm:
                    tid = tm.group(1)
                    cells = [c.strip().strip("*`").lower() for c in line.split("|")]
                    struck = f"~~{tid}~~" in line or f"~~`{tid}`~~" in line
                    if in_withdrawn or struck or any(c in {"withdrawn", "(withdrawn)", "[withdrawn]"} for c in cells):
                        tstatus = "withdrawn"
                    elif in_outline or any(c in {"outline", "(outline)", "[outline]"} for c in cells):
                        tstatus = "outline"
                    else:
                        tstatus = "active"
                    deferred = (
                        tstatus != "withdrawn"
                        and (
                            in_deferred
                            or bool(DEFERRED_TAG_RE.search(line))
                            or any(c in {"deferred", "@deferred", "(deferred)", "[deferred]"} for c in cells)
                        )
                    )
                    entries.append({"id": tid, "kind": "TC", "status": tstatus, "deferred": deferred, "must": False})

        # Parse @SC-* and @TC-* tags outside non-gherkin code fences (or inside gherkin/plain text)
        if (not in_fence or fence_lang in {"gherkin", "cucumber", ""}) and doc_type in {"requirements", "feature-spec", "prd", "qa"}:
            low_line = line.lower()
            tag_status = (
                "withdrawn" if (in_withdrawn or "@withdrawn" in low_line)
                else ("outline" if (in_outline or "@outline" in low_line) else "active")
            )
            tag_deferred = tag_status != "withdrawn" and (in_deferred or bool(DEFERRED_TAG_RE.search(line)))
            if doc_type in {"requirements", "feature-spec", "prd"}:
                for sc in SC_ID_RE.findall(line):
                    entries.append({"id": sc, "kind": "SC", "status": tag_status, "deferred": tag_deferred, "must": False})
            for tc in TC_TAG_ID_RE.findall(line):
                entries.append({"id": tc, "kind": "TC", "status": tag_status, "deferred": tag_deferred, "must": False})

    return entries
TASK_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_-])([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)(?![A-Za-z0-9_-])")
EMPTY_EVIDENCE_RE = re.compile(r"^(?:|n/?a\b.*|none\b.*|tbd\b.*|pending\b.*|not yet\b.*|<.*>|-+)$", re.I)
BATCH_COVER_LABELS = ("traces to", "covers", "requirement / defect / shaped acceptance", "requirement")


def _first_choice(value: str) -> str:
    """Return the chosen value of a template field (`draft | ready` means the field was never filled)."""
    val = value.replace("`", "").strip()
    if "|" in val:
        return ""
    return val.split()[0].lower() if val.split() else ""


def parse_batch_tasks(body: str, body_offset: int) -> list[dict]:
    """Parse `## Task N — <title>` sections of a `type: task-batch` document into task records.

    A section is a task only when it has a filled `- **Id:**` bullet, so the template's
    `TASK-<AREA>-01` placeholder blocks and non-task sections are ignored.
    """
    lines = body.splitlines()
    heads = [(i, m) for i, line in enumerate(lines) if (m := BATCH_HEADING_RE.match(line))]
    out: list[dict] = []
    for idx, (start, head) in enumerate(heads):
        level = len(head.group(1))
        end = len(lines)
        for nxt_start, nxt in heads[idx + 1:]:
            if len(nxt.group(1)) <= level:
                end = nxt_start
                break
        fields: dict[str, str] = {}
        for line in lines[start + 1:end]:
            if BATCH_HEADING_RE.match(line):
                break
            fm = BATCH_FIELD_RE.match(line)
            if fm:
                fields.setdefault(fm.group("label").strip().lower(), fm.group("value"))
        raw_id = fields.get("id", "").replace("`", "").strip()
        if not raw_id or "<" in raw_id or " " in raw_id:
            continue
        title = head.group(2).strip()
        title = re.sub(r"^(?:Task\s+\d+\s*[—–:-]\s*)", "", title, flags=re.I)
        title = re.sub(r"^" + re.escape(raw_id) + r"\s*[—–:-]\s*", "", title)
        depends_raw = fields.get("depends on", "")
        ticked = BACKTICK_TOKEN_RE.findall(depends_raw)
        candidates = ticked if ticked else TASK_TOKEN_RE.findall(depends_raw)
        depends = [c.strip() for c in candidates if TASK_TOKEN_RE.fullmatch(c.strip()) and c.strip() != raw_id]
        covers: list[str] = []
        for label in BATCH_COVER_LABELS:
            for cid in TRACE_ID_RE.findall(fields.get(label, "")):
                if cid not in covers:
                    covers.append(cid)
        files: list[str] = []
        for label, value in fields.items():
            if label.startswith("likely files") or label.startswith("files to touch") or label == "files":
                for tok in BACKTICK_TOKEN_RE.findall(value):
                    tok = tok.strip()
                    if tok and not tok.startswith("<") and " " not in tok and ("/" in tok or "." in tok):
                        files.append(tok)
        evidence_raw = fields.get("evidence", "").strip()
        evidence = [] if EMPTY_EVIDENCE_RE.match(evidence_raw) else [evidence_raw]
        blocked_decisions = sorted(set(DECISION_TOKEN_RE.findall(fields.get("blocked by", ""))))
        phase = fields.get("phase", "").replace("`", "").strip()
        if phase.startswith("<") or phase.lower() in {"none", "n/a"}:
            phase = ""
        qa_req_raw = _first_choice(fields.get("qa required", ""))
        qa_required = qa_req_raw in {"true", "yes", "required"}
        read_first = [tok.strip() for tok in BACKTICK_TOKEN_RE.findall(fields.get("read first", "")) if tok.strip() and not tok.strip().startswith("<")]
        verify_raw = (fields.get("verify", "") or fields.get("prove", "")).strip()
        verify = [] if (not verify_raw or EMPTY_EVIDENCE_RE.match(verify_raw)) else [verify_raw]
        landmines_raw = fields.get("landmines", "").strip()
        landmines = [] if (not landmines_raw or EMPTY_EVIDENCE_RE.match(landmines_raw)) else [landmines_raw]
        threats = sorted(set(THREAT_ID_RE.findall(fields.get("threats", ""))))
        out.append({
            "id": raw_id,
            "title": title or raw_id,
            "status_raw": fields.get("status", ""),
            "status": _first_choice(fields.get("status", "")) or "draft",
            "priority": _first_choice(fields.get("priority", "")) or "medium",
            "kind": _first_choice(fields.get("kind", "")) or "dev",
            "track": _first_choice(fields.get("track", "")) or "fullstack",
            "phase": phase,
            "qa_required": qa_required,
            "blocked_by_decisions": blocked_decisions,
            "read_first": read_first,
            "verify": verify,
            "landmines": landmines,
            "depends_on": depends,
            "covers": covers,
            "threats": threats,
            "files_to_touch": files,
            "evidence": evidence,
            "line_start": body_offset + start,
            "line_end": body_offset + end,
            "body": "\n".join(lines[start:end]).strip(),
        })
    return out

def tier_checks(root: Path, docs: dict, tasks: dict, tier: str | None, warnings: list[str]) -> tuple[dict, list[dict]]:
    """PRD acceptance coverage by features, coverage-category gaps, and (Tier L) features without a QA task.

    Results are always computed for `coverage`; warnings appear only once a delivery tier is set. A gap is
    `enforced` when its spec is `review`/`stable` or a task covering it is `ready` or later.
    """
    spec_types = {"requirements", "feature-spec"}
    prds = {rel: d for rel, d in docs.items() if d["meta"].get("type") == "prd"}
    specs = {rel: d for rel, d in docs.items() if d["meta"].get("type") in spec_types}
    label_of = {rel: str(d["meta"].get("x-sdlc-id") or Path(rel).stem) for rel, d in prds.items()}
    rel_of_label = {}
    for rel, label in label_of.items():
        rel_of_label[label] = rel
        rel_of_label.setdefault(Path(rel).stem, rel)
    acs = {rel: sorted(set(AC_ROW_RE.findall(strip_code_and_comments(d["body"])))) for rel, d in prds.items()}

    def short(item: str) -> str:
        return item.rsplit(".", 1)[-1].rsplit("#", 1)[-1]

    spec_ids = {rel: {e["id"] for e in parse_requirement_entries(d["body"], str(d["meta"].get("status") or "draft"),
                                                                 str(d["meta"].get("type")))} for rel, d in specs.items()}
    covering: dict[str, list[dict]] = defaultdict(list)
    for t in tasks.values():
        if t["status"] == "withdrawn":
            continue
        cover_ids = {short(c) for c in t["covers"]}
        for rel, ids in spec_ids.items():
            if ids & cover_ids:
                covering[rel].append(t)

    def enforced(rel: str) -> bool:
        if str(docs[rel]["meta"].get("status") or "draft") in {"review", "stable"}:
            return True
        return any(t["status"] in ENFORCING_TASK_STATUSES for t in covering.get(rel, []))

    covered: set[tuple[str, str]] = set()
    unscoped: set[str] = set()
    prd_enforced = {rel: str(d["meta"].get("status") or "draft") in {"review", "stable"} for rel, d in prds.items()}
    for rel, d in specs.items():
        scope = []
        for src in d["meta"].get("sources") or []:
            path = str(src.get("path") if isinstance(src, dict) else src or "").strip()
            if path in prds:
                scope.append(path)
        if not scope and len(prds) == 1:
            scope = list(prds)
        spec_enforced = enforced(rel)
        for line in strip_code_and_comments(d["body"]).splitlines():
            if AC_COVERED_LINE_RE.search(line):
                line = AC_COVERED_LINE_RE.sub("", line)
            elif not REQ_ID_RE.match(line) or "~~" in line or "withdrawn" in line.lower():
                continue
            for prefix, ac in AC_REF_RE.findall(line):
                targets = [rel_of_label[prefix]] if prefix and prefix in rel_of_label else ([] if prefix else scope)
                if not targets:
                    unscoped.add(f"{prefix}.{ac}" if prefix else ac)
                for prd_rel in targets:
                    if ac in acs.get(prd_rel, []):
                        covered.add((prd_rel, ac))
                        prd_enforced[prd_rel] = prd_enforced[prd_rel] or spec_enforced
    uncovered = [(rel, ac) for rel in sorted(acs) for ac in acs[rel] if (rel, ac) not in covered]
    prd_acceptance = {
        "total": sum(len(v) for v in acs.values()),
        "covered": len(covered),
        "uncovered": [f"{label_of[rel]}.{ac}" for rel, ac in uncovered],
        "enforced_uncovered": [f"{label_of[rel]}.{ac}" for rel, ac in uncovered if prd_enforced[rel]],
        "unscoped": sorted(unscoped),
        "by_prd": {rel: {"label": label_of[rel], "total": len(acs[rel]),
                         "covered": sum(1 for ac in acs[rel] if (rel, ac) in covered)} for rel in sorted(acs)},
    }

    category_gaps: list[dict] = []
    for rel, d in sorted(docs.items()):
        if d["meta"].get("type") not in spec_types | {"task"}:
            continue
        gaps = checklist_gaps(d["body"], tier in {"M", "L"})
        if gaps is None:
            if tier in {"M", "L"} and rel in specs:
                gaps = [{"tier": "Core", "category": "checklist missing"}]
            else:
                continue
        is_enforced = enforced(rel) if rel in specs else (
            str(d["meta"].get("status") or "draft") in {"review", "stable"}
            or str(d["meta"].get("x-sdlc-task-status") or "draft") in ENFORCING_TASK_STATUSES)
        category_gaps.extend({"doc": rel, **g, "enforced": is_enforced} for g in gaps)

    if tier:
        for rel, ac in uncovered:
            warnings.append(f"{rel}: acceptance criterion {ac} is not traced by any feature requirement (`Traces to`)")
        for gap in category_gaps:
            warnings.append(f"{gap['doc']}: coverage checklist row {gap['category']} ({gap['tier']}) has no scenario "
                            f"and no n/a reason")
    if tier == "L":
        for rel in sorted(specs):
            if covering.get(rel) and not any(t["kind"] in {"qa", "gate"} for t in covering[rel]):
                warnings.append(f"{rel}: feature has no QA or gate task covering its requirements (Tier L)")
    return prd_acceptance, category_gaps


def generated_only(root, path, revision):
    """A refreshed projection alone does not invalidate a downstream document."""
    if not path.endswith(".md") or not (root / path).is_file():
        return False
    try:
        current = (root / path).read_text(encoding="utf-8")
        if COVERAGE_DOC_START not in current and INDEX_DOC_START not in current:
            return False
        previous = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=root,
                                           stderr=subprocess.DEVNULL, timeout=5).decode("utf-8")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return False
    return delivery.authored(previous) == delivery.authored(current)


def load_bundle(root: Path, strict_okf: bool = False, today: datetime.date | None = None, strict: bool = False) -> dict:
    today = today or datetime.date.today()
    tier = delivery_tier(root)
    # Tier L is the edsure-depth profile: every rule that `--strict` promotes is an error.
    strict = strict or tier == "L"
    errors: list[str] = []
    warnings: list[str] = []
    stale_docs: list[dict] = []
    stale_sources: list[dict] = []
    git_sha_cache: dict[str, str | None] = {}
    ancestor_cache: dict[tuple[str, str], bool] = {}
    dirty_paths = git_dirty_paths(root)
    docs: dict[str, dict] = {}
    tasks: dict[str, dict] = {}
    by_sdlc_id: dict[str, str] = {}
    legacy_docs: list[str] = []
    task_sections: dict[str, dict] = {}

    scan_roots = [root / "docs", root / "context"]
    md_files: list[Path] = []
    for base in scan_roots:
        if not base.is_dir() or base.is_symlink():
            continue
        for p in sorted(base.rglob("*.md")):
            if p.is_symlink() or not p.is_file():
                continue
            if p.name == "README.md":
                continue
            if any(part.startswith(".") for part in p.relative_to(root).parts):
                continue
            md_files.append(p)
    root_design_md = root / "DESIGN.md"
    if root_design_md.is_file() and not root_design_md.is_symlink():
        md_files.append(root_design_md)

    for path in md_files:
        rel = posix_rel(path, root)
        text = path.read_text(encoding="utf-8")
        try:
            meta, body = parse_okf_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{rel}: {exc}")
            continue
        if meta is None:
            if rel.startswith("docs/tasks/"):
                errors.append(
                    f"{rel}: task file has no OKF frontmatter, so work_graph.py cannot track its tasks; add "
                    "'type: task-batch' (write-dev-tasks/references/dev-tasks-template.md) or 'type: task'"
                )
            legacy_docs.append(rel)
            docs[rel] = {"path": rel, "meta": {}, "body": body}
            continue

        doc_type = meta.get("type")
        if rel == "DESIGN.md" and doc_type is None and any(k in meta for k in ("colors", "typography", "components", "spacing")):
            # External DESIGN.md token spec without OKF type: frontmatter.
            meta = {**meta, "type": "design-system", "status": meta.get("status") if meta.get("status") in VALID_STATUS else "draft"}
            doc_type = "design-system"
            msg = f"{rel}: external DESIGN.md token frontmatter detected (treated as type 'design-system'; add OKF 'type: design-system' to certify)"
            (errors if strict_okf else warnings).append(msg)
        if not isinstance(doc_type, str) or doc_type not in VALID_TYPES:
            errors.append(f"{rel}: invalid or missing OKF 'type' ({doc_type!r})")
        status = meta.get("status", "draft")
        if status not in VALID_STATUS:
            errors.append(f"{rel}: invalid OKF 'status' ({status!r}); expected one of {sorted(VALID_STATUS)}")

        stale_after = meta.get("stale_after")
        if isinstance(stale_after, str) and stale_after and not stale_after.startswith("<"):
            if ISO_DATE_RE.match(stale_after):
                try:
                    due = datetime.date.fromisoformat(stale_after[:10])
                    if due < today:
                        stale_docs.append({"path": rel, "stale_after": stale_after})
                        warnings.append(f"{rel}: stale_after {stale_after} is past {today.isoformat()}")
                except ValueError:
                    errors.append(f"{rel}: invalid stale_after date {stale_after!r}")
            else:
                errors.append(f"{rel}: stale_after must be ISO 8601 date (YYYY-MM-DD), got {stale_after!r}")

        # Anti-shortcut enforcement on stable documents
        if status == "stable":
            verified = meta.get("verified")
            if not isinstance(verified, list) or not verified:
                errors.append(f"{rel}: status 'stable' requires at least one human 'verified' entry")
            if PLACEHOLDER_RE.search(strip_code_and_comments(body)):
                errors.append(f"{rel}: status 'stable' still contains unfilled placeholder text (TBD or <...>)")

        # Check relative markdown links
        for match in re.finditer(r"\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", strip_code_and_comments(body)):
            target = match.group(1).strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or target.startswith(("#", "//")):
                continue
            resolved = (path.parent / unquote(parsed.path)).resolve()
            if not resolved.is_relative_to(root.resolve()) or not resolved.exists():
                errors.append(f"{rel}: broken link {target}")

        # Validate OKF `sources:` paths and check upstream revision freshness
        for src in (meta.get("sources") or []):
            if isinstance(src, dict):
                src_path = str(src.get("path") or "").strip()
                src_rev = str(src.get("revision") or "").strip()
            elif isinstance(src, str):
                src_path = src.strip()
                src_rev = ""
            else:
                continue
            if (
                not src_path
                or src_path.startswith(("<", "http://", "https://", "waived:"))
                or src_path.lower() in {"none", "n/a", "unknown"}
            ):
                continue
            resolved_src = (root / src_path).resolve()
            if not resolved_src.is_relative_to(root.resolve()) or not resolved_src.exists():
                errors.append(f"{rel}: missing source path {src_path}")
                continue
            if (src_path in dirty_paths and (rel not in dirty_paths or generated_only(root, rel, "HEAD"))
                    and not generated_only(root, src_path, "HEAD")):
                stale_sources.append({
                    "doc": rel,
                    "source": src_path,
                    "recorded_revision": src_rev or "unpinned",
                    "current_revision": "working-tree",
                })
                warnings.append(
                    f"{rel}: source {src_path} has uncommitted edits while {rel} was not updated"
                )
            elif src_rev and GIT_SHA_RE.fullmatch(src_rev):
                latest_sha = git_file_head(root, src_path, git_sha_cache)
                if (latest_sha and not (latest_sha.startswith(src_rev) or src_rev.startswith(latest_sha))
                        and not generated_only(root, src_path, src_rev)):
                    doc_head = git_file_head(root, rel, git_sha_cache) if doc_type in {"wiki", "qa"} else None
                    if doc_head and git_is_ancestor(root, latest_sha, doc_head, ancestor_cache):
                        continue
                    stale_sources.append({
                        "doc": rel,
                        "source": src_path,
                        "recorded_revision": src_rev,
                        "current_revision": latest_sha[:12],
                    })
                    warnings.append(
                        f"{rel}: source {src_path} changed since recorded revision {src_rev} (now {latest_sha[:12]})"
                    )
            elif not src_rev and (doc_type in {"wiki", "qa"} or (tier in {"M", "L"} and
                                  doc_type in delivery.UPSTREAM)) and src_path not in dirty_paths and rel not in dirty_paths:
                latest_sha = git_file_head(root, src_path, git_sha_cache)
                doc_head = git_file_head(root, rel, git_sha_cache)
                if (latest_sha and doc_head and not git_is_ancestor(root, latest_sha, doc_head, ancestor_cache)
                        and not generated_only(root, src_path, doc_head)):
                    stale_sources.append({
                        "doc": rel,
                        "source": src_path,
                        "recorded_revision": doc_head[:12],
                        "current_revision": latest_sha[:12],
                    })
                    warnings.append(
                        f"{rel}: source {src_path} changed after {rel} was last updated ({doc_head[:12]} -> {latest_sha[:12]})"
                    )

        # Validate OKF `x-sdlc-updates:` delta-spec targets (brownfield living-spec sync)
        updates_raw = meta.get("x-sdlc-updates") or []
        if isinstance(updates_raw, list):
            for upd in updates_raw:
                upd_path = str(upd or "").strip()
                if not upd_path or upd_path.startswith("<"):
                    continue
                resolved_upd = (root / upd_path).resolve()
                if not resolved_upd.is_relative_to(root.resolve()) or not resolved_upd.exists():
                    errors.append(f"{rel}: missing x-sdlc-updates target {upd_path}")
                    continue
                if rel in dirty_paths and upd_path not in dirty_paths:
                    msg = f"{rel}: delta target {upd_path} (x-sdlc-updates) was not updated alongside {rel}"
                    if doc_type == "task" and meta.get("x-sdlc-task-status") == "done":
                        errors.append(msg)
                    else:
                        warnings.append(msg)

        sdlc_id = meta.get("x-sdlc-id")
        if isinstance(sdlc_id, str) and sdlc_id and not sdlc_id.startswith("<"):
            if sdlc_id in by_sdlc_id:
                errors.append(f"{rel}: duplicate x-sdlc-id {sdlc_id} (already in {by_sdlc_id[sdlc_id]})")
            by_sdlc_id[sdlc_id] = rel

        entry = {"path": rel, "meta": meta, "body": body}
        docs[rel] = entry

        if doc_type == "task-batch":
            body_offset = len(text.splitlines()) - len(body.splitlines())
            for bt in parse_batch_tasks(body, body_offset):
                tid = bt["id"]
                if tid in tasks:
                    errors.append(f"{rel}: duplicate task id {tid} (already in {tasks[tid]['path']})")
                    continue
                if bt["status"] not in VALID_TASK_STATUS:
                    errors.append(
                        f"{rel}: task {tid} has invalid **Status:** {bt['status_raw']!r}; "
                        f"expected one of {sorted(VALID_TASK_STATUS)}"
                    )
                if bt["priority"] not in VALID_PRIORITIES:
                    errors.append(f"{rel}: task {tid} has invalid **Priority:** {bt['priority']!r}; expected one of {sorted(VALID_PRIORITIES)}")
                if bt["status"] == "done" and not bt["evidence"]:
                    errors.append(f"{rel}: task {tid} marked 'done' without an **Evidence:** entry (commit SHA + check output)")
                tasks[tid] = {
                    "id": tid,
                    "path": rel,
                    "format": "batch",
                    "title": bt["title"],
                    "kind": bt["kind"],
                    "track": bt["track"],
                    "priority": bt["priority"],
                    "status": bt["status"],
                    "phase": bt["phase"],
                    "qa_required": bt["qa_required"],
                    "blocked_by_decisions": bt["blocked_by_decisions"],
                    "read_first": bt["read_first"],
                    "verify": bt["verify"],
                    "landmines": bt["landmines"],
                    "depends_on": bt["depends_on"],
                    "covers": bt["covers"],
                    "threats": bt["threats"],
                    "files_to_touch": bt["files_to_touch"],
                    "key_links": [],
                    "updates": [],
                    "evidence": bt["evidence"],
                    "work": meta.get("x-sdlc-work", ""),
                }
                task_sections[tid] = {"body": bt["body"], "line_start": bt["line_start"], "line_end": bt["line_end"]}
        if doc_type == "task":
            tid = str(meta.get("x-sdlc-id") or path.stem)
            if tid in tasks:
                errors.append(f"{rel}: duplicate task id {tid} (already in {tasks[tid]['path']})")
                continue
            tstatus = meta.get("x-sdlc-task-status", "draft")
            if tstatus not in VALID_TASK_STATUS:
                errors.append(f"{rel}: invalid x-sdlc-task-status {tstatus!r}")
            tpriority = str(meta.get("x-sdlc-priority") or "medium").lower()
            if tpriority not in VALID_PRIORITIES:
                errors.append(f"{rel}: invalid x-sdlc-priority {tpriority!r}; expected one of {sorted(VALID_PRIORITIES)}")
            evidence = meta.get("x-sdlc-evidence") or []
            if tstatus == "done" and (not isinstance(evidence, list) or not evidence):
                errors.append(f"{rel}: task {tid} marked 'done' without x-sdlc-evidence")
            blocked_raw = meta.get("x-sdlc-blocked-by") or []
            if isinstance(blocked_raw, str):
                blocked_raw = [blocked_raw]
            body_blocked = []
            for bl in body.splitlines():
                bm = BATCH_FIELD_RE.match(bl)
                if bm and bm.group("label").strip().lower() == "blocked by":
                    body_blocked.extend(DECISION_TOKEN_RE.findall(bm.group("value")))
            blocked_decisions = sorted(set(
                d for item in list(blocked_raw) + body_blocked
                for d in DECISION_TOKEN_RE.findall(str(item))
            ))
            tphase = str(meta.get("x-sdlc-phase") or "").strip()
            tqa_req = bool(meta.get("x-sdlc-qa-required") is True)
            tread_first = list(meta.get("x-sdlc-read-first") or []) if isinstance(meta.get("x-sdlc-read-first"), list) else []
            tverify = list(meta.get("x-sdlc-verify") or []) if isinstance(meta.get("x-sdlc-verify"), list) else []
            tlandmines = list(meta.get("x-sdlc-landmines") or []) if isinstance(meta.get("x-sdlc-landmines"), list) else []
            for bline in strip_code_and_comments(body).splitlines():
                fm_b = BATCH_FIELD_RE.match(bline)
                if not fm_b:
                    continue
                fkey = fm_b.group(1).strip().lower()
                fval = fm_b.group(2).strip()
                if fkey == "read first":
                    for tok in BACKTICK_TOKEN_RE.findall(fval):
                        if tok.strip() and not tok.strip().startswith("<") and tok.strip() not in tread_first:
                            tread_first.append(tok.strip())
                elif fkey in {"verify", "prove"}:
                    cleaned = fval.strip("`").strip()
                    if cleaned and not EMPTY_EVIDENCE_RE.match(cleaned) and cleaned not in tverify:
                        tverify.append(cleaned)
                elif fkey == "landmines":
                    if fval and not EMPTY_EVIDENCE_RE.match(fval) and fval not in tlandmines:
                        tlandmines.append(fval)
            tasks[tid] = {
                "id": tid,
                "path": rel,
                "format": "file",
                "title": meta.get("title", tid),
                "kind": meta.get("x-sdlc-kind", "dev"),
                "track": meta.get("x-sdlc-track", "fullstack"),
                "priority": tpriority,
                "status": tstatus,
                "phase": tphase,
                "qa_required": tqa_req,
                "blocked_by_decisions": blocked_decisions,
                "read_first": tread_first,
                "verify": tverify,
                "landmines": tlandmines,
                "depends_on": list(meta.get("x-sdlc-depends-on") or []),
                "covers": list(meta.get("x-sdlc-covers") or []),
                "threats": sorted(set(
                    t_id for item in (meta.get("x-sdlc-threats") or [])
                    for t_id in THREAT_ID_RE.findall(str(item))
                )),
                "files_to_touch": list(meta.get("x-sdlc-files-to-touch") or []),
                "key_links": list(meta.get("x-sdlc-key-links") or []),
                "updates": list(meta.get("x-sdlc-updates") or []),
                "evidence": list(evidence) if isinstance(evidence, list) else [],
                "work": meta.get("x-sdlc-work", ""),
            }

    # Validate requirement/scenario/test-case ID uniqueness and withdrawn ID non-reuse
    active_id_homes: dict[str, list[str]] = defaultdict(list)
    withdrawn_id_homes: dict[str, list[str]] = defaultdict(list)
    doc_strict: dict[str, bool] = {}
    for rel, doc in sorted(docs.items()):
        meta = doc["meta"]
        if meta.get("status") in {"archived", "deprecated"}:
            continue
        dtype = meta.get("type")
        doc_strict[rel] = bool(meta.get("x-sdlc-strict") is True)
        dstatus = str(meta.get("status") or "draft")
        if dtype in {"requirements", "feature-spec", "prd", "qa"}:
            seen_in_doc_active: set[str] = set()
            for ent in parse_requirement_entries(doc["body"], doc_status=dstatus, doc_type=dtype):
                eid = ent["id"]
                if ent["status"] == "withdrawn":
                    withdrawn_id_homes[eid].append(rel)
                else:
                    if eid in seen_in_doc_active:
                        msg = f"{rel}: duplicate requirement/scenario ID {eid} within document"
                        (errors if (strict or doc_strict[rel]) else warnings).append(msg)
                    seen_in_doc_active.add(eid)
                    active_id_homes[eid].append(rel)
        if dtype in {"wiki", "requirements", "feature-spec"}:
            seen_br: set[str] = set()
            for br in BR_ID_RE.findall(strip_code_and_comments(doc["body"])):
                if br in seen_br:
                    msg = f"{rel}: duplicate business rule ID {br} within document"
                    (errors if (strict or doc_strict[rel]) else warnings).append(msg)
                seen_br.add(br)
                active_id_homes[br].append(rel)

    for eid, homes in sorted(active_id_homes.items()):
        uniq = sorted(set(homes))
        if len(uniq) > 1:
            is_strict = strict or any(doc_strict.get(h, False) for h in uniq)
            msg = f"{uniq[0]}: duplicate ID {eid} (also declared in {', '.join(uniq[1:])})"
            (errors if is_strict else warnings).append(msg)
        if eid in withdrawn_id_homes:
            whomes = sorted(set(withdrawn_id_homes[eid]))
            is_strict = strict or any(doc_strict.get(h, False) for h in uniq + whomes)
            msg = f"{uniq[0]}: withdrawn ID {eid} is reused (withdrawn IDs must never be reused; withdrawn in {', '.join(whomes)})"
            (errors if is_strict else warnings).append(msg)

    # Parse open decisions (`D-<AREA>-N`) tables across docs and cross-check project-memory decisions/questions
    open_decisions: dict[str, dict] = {}
    resolved_decisions: set[str] = set()
    spec_resolved_decisions: dict[str, str] = {}
    decision_scopes = defaultdict(set)
    stale_paths = {row["doc"] for row in stale_sources} | {row["path"] for row in stale_docs}
    for rel, doc in sorted(docs.items()):
        if rel in stale_paths or doc["meta"].get("status") in task_context.INACTIVE:
            continue
        status_col = None
        for line in strip_code_and_comments(doc["body"]).splitlines():
            if not line.lstrip().startswith("|"):
                status_col = None
                continue
            cells = [c.strip().strip("*`").lower() for c in line.split("|")]
            dm = DECISION_ID_TABLE_RE.match(line)
            if not dm:
                if "status" in cells:
                    status_col = cells.index("status")
                continue
            did = dm.group(1)
            if status_col is not None and status_col < len(cells) and cells[status_col] in RESOLVED_DECISION_CELLS:
                resolved_decisions.add(did)
                spec_resolved_decisions[did] = rel
                if doc["meta"].get("x-sdlc-work"):
                    decision_scopes[did].add(doc["meta"]["x-sdlc-work"])
                open_decisions.pop(did, None)
            elif did not in resolved_decisions:
                open_decisions[did] = {"id": did, "source": rel, "status": "open"}
    try:
        mem_recs, corrupt = memory.scan_records(root)
        mem_recs, other_branch = memory.current_records(root, mem_recs)
        if other_branch:
            warnings.append(f"{len(other_branch)} unmerged memory records excluded from this checkout")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        mem_recs, corrupt = [], [{"file": "records", "error": str(exc)}]
    memory_errors = [f"Project memory {c['file']}: {c['error']}. Run memory.py check and restore or migrate the record."
                     for c in corrupt]
    errors.extend(memory_errors)
    superseded, _, answered_ids, _ = memory.resolution_sets(mem_recs)
    closed = memory.closed_decision_ids(mem_recs)
    conflicts = memory.decision_conflicts(mem_recs, superseded)
    stale_decisions = set()
    open_scopes = {did: docs[row["source"]]["meta"].get("x-sdlc-work") for did, row in open_decisions.items()}
    decision_drift: list[dict] = []
    decision_memory_drift: list[dict] = []
    if mem_recs:
        # Decisions whose topic is a `D-*` ID: the newest accepted record resolves it; a newer proposal reopens it.
        topic_latest: dict[str, dict] = {}
        topic_accepted: set[str] = set()
        for rec in mem_recs:
            rdata = rec["data"]
            if rdata["kind"] != "decision" or memory.decision_state(rec, superseded, closed):
                continue
            status = rdata["status"]
            if status == "accepted":
                if memory.source_status(root, rec) in {"changed", "missing"}:
                    stale_decisions.add(rdata["topic"])
                if rdata["topic"] not in spec_resolved_decisions:
                    decision_scopes[rdata["topic"]].add("task:" + task_target(rdata["task"])
                                                       if rdata.get("task") else rdata["work"])
            topic = str(rdata.get("topic", ""))
            if status in {"proposed", "accepted"} and DECISION_TOKEN_RE.fullmatch(topic):
                rank = (str(rec.get("at", "")), 1 if status == "accepted" else 0)
                if status == "accepted":
                    topic_accepted.add(topic)
                current = topic_latest.get(topic)
                if current is None or rank > current["rank"]:
                    topic_latest[topic] = {"rank": rank, "status": status, "id": rec.get("id", "")}
        for rec in mem_recs:
            rid = rec.get("id", "")
            rdata = rec["data"]
            if rdata.get("kind") != "question":
                continue
            dids = DECISION_TOKEN_RE.findall(str(rdata.get("summary", "")))
            for did in dids:
                if rid not in answered_ids and did not in resolved_decisions:
                    open_decisions.setdefault(did, {"id": did, "source": f"memory:{rid}", "status": "open"})
        for did, latest in sorted(topic_latest.items()):
            if latest["status"] == "accepted":
                if open_scopes.get(did) and open_scopes[did] not in decision_scopes[did]:
                    continue
                table = open_decisions.get(did)
                if table and not table["source"].startswith("memory:"):
                    decision_drift.append({"id": did, "source": table["source"], "record": latest["id"]})
                open_decisions.pop(did, None)
                resolved_decisions.add(did)
            elif did in topic_accepted:
                resolved_decisions.discard(did)
                open_decisions[did] = {"id": did, "source": f"memory:{latest['id']}", "status": "reopened"}
            elif did not in resolved_decisions:
                open_decisions.setdefault(did, {"id": did, "source": f"memory:{latest['id']}", "status": "open"})
            elif did in spec_resolved_decisions:
                decision_memory_drift.append({"id": did, "source": spec_resolved_decisions[did], "record": latest["id"]})
                resolved_decisions.discard(did)
                open_decisions[did] = {"id": did, "source": f"memory:{latest['id']}", "status": "reopened"}
    for did in sorted(set(conflicts) | stale_decisions):
        resolved_decisions.discard(did)
        open_decisions[did] = {"id": did, "source": "memory", "status": "conflict" if did in conflicts else "stale"}
    for drift in decision_drift:
        msg = (f"{drift['source']}: decision {drift['id']} is accepted in project memory ({drift['record']}) but still "
               f"open in this spec table; mark the row accepted")
        (errors if strict or doc_strict.get(drift["source"], False) else warnings).append(msg)
    for drift in decision_memory_drift:
        msg = (f"{drift['source']}: decision {drift['id']} is marked resolved in this spec table but still "
               f"`proposed` in project memory ({drift['record']}); capture an accepted decision record")
        (errors if strict or doc_strict.get(drift["source"], False) else warnings).append(msg)

    # Collect threat IDs (TM-*, T-*) from threat-model documents and validate task x-sdlc-threats links
    known_threats: dict[str, str] = {}
    for rel, doc in sorted(docs.items()):
        if doc["meta"].get("type") != "threat-model":
            continue
        for line in strip_code_and_comments(doc["body"]).splitlines():
            tm = THREAT_TABLE_RE.match(line)
            if tm:
                known_threats.setdefault(tm.group(1), rel)
    for tid, t in sorted(tasks.items()):
        t_strict = strict or doc_strict.get(t["path"], False)
        for thr in t.get("threats") or []:
            if thr not in known_threats:
                msg = f"{t['path']}: task {tid} cites unknown threat {thr} (not found in any threat-model doc)"
                (errors if t_strict else warnings).append(msg)

    # Validate task DAG edges, cycles, QA-required gates, and project-memory blockers
    blocked_by, severe_bugs, unlabelled_closures = load_memory_blockers(root, mem_recs)
    pending_qa = set()
    qa_gate_for: dict[str, list[str]] = defaultdict(list)
    for tid, t in sorted(tasks.items()):
        if t["kind"] in {"qa", "gate"} and t["status"] == "done":
            for dep in t["depends_on"]:
                qa_gate_for[dep].append(tid)
            if t["work"]:
                qa_gate_for[t["work"]].append(tid)
    for tid, t in sorted(tasks.items()):
        t_strict = strict or doc_strict.get(t["path"], False)
        for dep in t["depends_on"]:
            if dep not in tasks:
                errors.append(f"{t['path']}: task {tid} depends_on unknown task {dep}")
            elif t["status"] != "withdrawn" and tasks[dep]["status"] == "withdrawn":
                msg = f"{t['path']}: task {tid} depends_on withdrawn task {dep}"
                (errors if t_strict else warnings).append(msg)
        if t["status"] == "done":
            blocking = sorted(set(blocked_by.get(tid, []) + blocked_by.get(t["work"], [])))
            if blocking:
                errors.append(f"{t['path']}: task {tid} cannot be 'done' while open blockers exist: {blocking}")
            if severe_bugs.get(tid) or (t["work"] and severe_bugs.get(t["work"])):
                bugs = sorted(set(severe_bugs.get(tid, [])) | set(severe_bugs.get(t["work"], [])))
                errors.append(f"{t['path']}: task {tid} cannot be 'done' while open S1/S2 bugs exist: {bugs}")
            closed = sorted(set(unlabelled_closures.get(tid, [])) | set(unlabelled_closures.get(t["work"], []) if t["work"] else set()))
            if closed:
                if t_strict:
                    errors.append(f"{t['path']}: task {tid} cannot be 'done' while open S1/S2 bugs exist: {closed} "
                                  f"(closed by a review without a resolution)")
                else:
                    warnings.append(f"{t['path']}: S1/S2 bug(s) {closed} on task {tid} were closed by a review without "
                                    f"a resolution (wont_fix, duplicate, not_reproducible, or accepted_risk with a source)")
            if t.get("qa_required") and t["kind"] not in {"qa", "gate"}:
                has_qa = bool(qa_gate_for.get(tid) or (t["work"] and qa_gate_for.get(t["work"])))
                if not has_qa:
                    msg = f"{t['path']}: task {tid} has x-sdlc-qa-required: true and is 'done' without a completed QA/gate task"
                    (errors if t_strict else warnings).append(msg)
                    if t_strict:
                        pending_qa.add(tid)

    # Cycle detection (Kahn's algorithm)
    indeg = {tid: 0 for tid in tasks}
    adj: dict[str, list[str]] = defaultdict(list)
    for tid, t in tasks.items():
        for dep in t["depends_on"]:
            if dep in tasks:
                adj[dep].append(tid)
                indeg[tid] += 1
    q = deque(sorted(tid for tid, deg in indeg.items() if deg == 0))
    visited = 0
    while q:
        cur = q.popleft()
        visited += 1
        for nxt in sorted(adj[cur]):
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    if visited != len(tasks):
        cycle_nodes = sorted(tid for tid, deg in indeg.items() if deg > 0)
        errors.append(f"task dependency cycle detected involving: {', '.join(cycle_nodes)}")

    # Anti-circular wiki check: capability/topic wiki pages should stay grounded in code, tests, specs, or ADRs.
    for rel, doc in sorted(docs.items()):
        meta = doc["meta"]
        if str(meta.get("type") or "") != "wiki":
            continue
        tags = {str(t).lower() for t in (meta.get("tags") or []) if isinstance(t, str)}
        if rel.endswith(("index.md", "_index.md")) or "/personas/" in rel or tags & {"persona", "overview", "index"}:
            continue
        srcs = meta.get("sources") or []
        src_paths = [
            (s.get("path") if isinstance(s, dict) else (s if isinstance(s, str) else "")).strip()
            for s in srcs
        ]
        src_paths = [p for p in src_paths if p]
        if src_paths and all(
            p in docs and str(docs[p]["meta"].get("type") or "") == "wiki"
            for p in src_paths
        ):
            warnings.append(
                f"{rel}: wiki page cites only other wiki pages in sources ({', '.join(src_paths[:3])}); "
                "ground sources in code, tests, specs, or ADRs to prevent circular drift"
            )

    # ADR lifecycle checks: x-sdlc-supersedes integrity and approval-home parity when decision-rights.md tracks approvals
    dr_doc = docs.get("context/decision-rights.md")
    dr_approval_rows = ""
    if dr_doc:
        in_appr_table = False
        rows_buf: list[str] = []
        for line in dr_doc["body"].splitlines():
            stripped = line.strip()
            if stripped.startswith("| Decision / waiver"):
                in_appr_table = True
                continue
            if in_appr_table:
                if not stripped.startswith("|"):
                    if rows_buf:
                        break
                    continue
                if re.match(r"^\|\s*[-:]+", stripped):
                    continue
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                if any(cells):
                    rows_buf.append(stripped)
        if rows_buf:
            dr_approval_rows = "\n".join(rows_buf)

    for rel, doc in sorted(docs.items()):
        meta = doc["meta"]
        if str(meta.get("type") or "") != "decision":
            continue
        adr_strict = strict or doc_strict.get(rel, False)
        adr_status = str(meta.get("status") or "draft")
        adr_id = str(meta.get("x-sdlc-id") or "").strip()
        if adr_status == "stable" and dr_approval_rows:
            in_table = (rel in dr_approval_rows) or (bool(adr_id) and not adr_id.startswith("<") and adr_id in dr_approval_rows)
            if not in_table:
                msg = (
                    f"{rel}: stable ADR{f' ({adr_id})' if adr_id else ''} is not recorded in "
                    "`context/decision-rights.md` approval table"
                )
                (errors if adr_strict else warnings).append(msg)
        raw_sup = meta.get("x-sdlc-supersedes")
        sup_targets = [raw_sup] if isinstance(raw_sup, str) and raw_sup.strip() else (
            [str(x).strip() for x in raw_sup if str(x).strip()] if isinstance(raw_sup, list) else []
        )
        for target in sup_targets:
            if target.startswith("<"):
                continue
            target_rel = by_sdlc_id.get(target) or (target if target in docs else None)
            if not target_rel:
                errors.append(f"{rel}: x-sdlc-supersedes target {target!r} not found")
                continue
            target_doc = docs[target_rel]
            target_status = str(target_doc["meta"].get("status") or "draft")
            if adr_status == "stable" and target_status not in {"deprecated", "archived", "withdrawn"}:
                msg = (
                    f"{rel}: supersedes {target_rel} ({target}), which still has status '{target_status}' "
                    "(mark it 'deprecated' and set x-sdlc-superseded-by)"
                )
                (errors if adr_strict else warnings).append(msg)

    prd_acceptance, category_gaps = tier_checks(root, docs, tasks, tier, warnings)

    # An existing repo can hold hundreds of documents that predate the pack; one line per file would bury real warnings.
    if strict_okf or len(legacy_docs) <= LEGACY_DOC_WARNING_LIMIT:
        (errors if strict_okf else warnings).extend(
            f"{rel}: missing OKF YAML frontmatter (expected at least 'type:')" for rel in legacy_docs)
    else:
        warnings.append(
            f"{len(legacy_docs)} docs have no OKF YAML frontmatter (normal for documents that predate the pack; add it "
            f"when you next edit one): {', '.join(legacy_docs[:LEGACY_DOC_WARNING_LIMIT])}, and "
            f"{len(legacy_docs) - LEGACY_DOC_WARNING_LIMIT} more (`validate --strict-okf` lists every one)"
        )

    for doc in docs.values():
        doc["authored"] = delivery.authored(doc["body"])
    bundle = {
        "docs": docs,
        "tasks": tasks,
        "task_sections": task_sections,
        "by_sdlc_id": by_sdlc_id,
        "blocked_by": dict(blocked_by),
        "memory_records": mem_recs,
        "memory_errors": memory_errors,
        "decision_conflicts": conflicts,
        "decision_scopes": decision_scopes,
        "decision_homes": spec_resolved_decisions,
        "stale_decisions": sorted(stale_decisions),
        "severe_ids": sorted({rid for ids in severe_bugs.values() for rid in ids}),
        "task_sources": {},
        "open_decisions": open_decisions,
        "resolved_decisions": sorted(resolved_decisions),
        "known_threats": known_threats,
        "severe_bugs": dict(severe_bugs),
        "tier": tier,
        "prd_acceptance": prd_acceptance,
        "category_gaps": category_gaps,
        "unlabelled_severe_closures": sorted({rid for ids in unlabelled_closures.values() for rid in ids}),
        "decision_drift": decision_drift,
        "decision_memory_drift": decision_memory_drift,
        "stale_docs": stale_docs,
        "stale_sources": stale_sources,
        "docs_without_frontmatter": len(legacy_docs),
        "errors": sorted(errors),
        "warnings": sorted(warnings),
    }
    # A QA dependency becomes actionable once implementation finishes. It can clear
    # pending QA findings, but cannot bypass unrelated validation failures.
    bundle["qa_repairs"] = set()
    if pending_qa and len(pending_qa) == len(errors):
        pending_work = {tasks[tid]["work"] for tid in pending_qa if tasks[tid]["work"]}
        bundle["qa_repairs"] = {tid for tid, task in tasks.items()
                                if task["kind"] in {"qa", "gate"} and
                                (pending_qa.intersection(task["depends_on"]) or task["work"] in pending_work)}
    bundle["trace_homes"] = active_id_homes
    bundle["must_homes"] = defaultdict(set)
    for path, doc in docs.items():
        kind = doc["meta"].get("type")
        if kind in {"requirements", "feature-spec"}:
            for entry in parse_requirement_entries(doc["body"], doc["meta"].get("status", "draft"), kind):
                if entry["status"] == "active" and entry["must"] and not entry["deferred"]:
                    bundle["must_homes"][entry["id"]].add(path)
    for path, doc in docs.items():
        meta = doc["meta"]
        if "x-sdlc-assumptions" not in meta or meta.get("status") in {"archived", "withdrawn", "deprecated"}:
            continue
        pending = meta["x-sdlc-assumptions"]
        if not isinstance(pending, list) or any(not isinstance(x, str) or not re.fullmatch(r"D-[A-Za-z0-9_-]+", x) for x in pending):
            bundle["errors"].append(f"{path}: x-sdlc-assumptions must list D-* decision IDs")
            continue
        if pending and (not isinstance(meta.get("x-sdlc-work"), str) or meta.get("x-sdlc-work") in ("", "*")):
            bundle["errors"].append(f"{path}: scope assumptions with x-sdlc-work")
            continue
        for task in tasks.values():
            if task["work"] == meta.get("x-sdlc-work"):
                task["blocked_by_decisions"] = sorted(set(task["blocked_by_decisions"]).union(pending))
    bundle["artifact_plan"] = artifacts.plan(root, bundle)
    bundle["pending_handoffs"] = {}
    if bundle["artifact_plan"]["managed"]:
        try:
            bundle["pending_handoffs"] = changed_targets(root, {
                tid: t for tid, t in tasks.items() if t["status"] == "ready" and t["kind"] == "dev"})
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            bundle["errors"].append(f"Cannot check pending handoffs: {exc}")
    bundle["approval_gaps"] = delivery.approval_gaps(
        docs, tasks, {s["doc"] for s in stale_sources} | {d["path"] for d in stale_docs}, active_id_homes, bundle["task_sources"])
    inactive = task_context.excluded(bundle)
    for tid, task in tasks.items():
        unavailable = []
        for ref in task["read_first"]:
            if not isinstance(ref, str):
                unavailable.append("invalid read-first reference")
                continue
            if ref.startswith(("https://", "http://")):
                continue
            name = ref.split("#", 1)[0].removeprefix("./")
            path = root / name
            if (name in inactive or memory.secret_path(name) or not path.resolve().is_relative_to(root.resolve())
                    or not path.is_file()):
                unavailable.append(ref)
        if unavailable:
            bundle["approval_gaps"].setdefault(tid, []).extend(unavailable)
    bundle["proof_targets"] = {}
    if bundle["artifact_plan"]["managed"]:
        for tid, task in tasks.items():
            targets = set()
            for ref in task["covers"]:
                key = ref.rsplit("#", 1)[-1].rsplit(".", 1)[-1]
                if key.startswith(("R-", "SC-", "TC-")):
                    for path in active_id_homes.get(key, []):
                        targets.add(f"req:{path}#{key}")
            if bundle["tier"] in {"M", "L"}:
                targets.add("journey:primary")
            if any(row["role"] == "ui-spec" and row["state"] != "not applicable" and tid in row["tasks"]
                   for row in bundle["artifact_plan"]["rows"]):
                targets.add("journey:ui")
            bundle["proof_targets"][tid] = sorted(targets)
    bundle["artifact_blocks"] = {}
    for row in artifacts.blockers(bundle["artifact_plan"]):
        for tid in row["tasks"]:
            bundle["artifact_blocks"].setdefault(tid, []).append(row["role"])
    return bundle


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    i = 0
    n = len(pattern)
    out: list[str] = []
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                if i + 2 < n and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(ch))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def _glob_match(rel_posix: str, pattern: str) -> bool:
    norm_path = rel_posix.replace("\\", "/").lstrip("./")
    norm_pat = pattern.replace("\\", "/").lstrip("./").rstrip("/")
    if not norm_pat:
        return False
    if "/" not in norm_pat and "*" not in norm_pat and "?" not in norm_pat:
        return norm_path == norm_pat or norm_path.endswith("/" + norm_pat)
    if norm_path.startswith(norm_pat + "/"):
        return True
    return bool(_glob_to_regex(norm_pat).match(norm_path))


def _now_utc() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def preflight(root, claims, task=None):
    """Exercise actual write primitives without modifying a record, claim or task."""
    failures = {}
    for operation in ("claims", "records", "task") if task else ("claims", "records"):
        try:
            if operation == "claims":
                with delivery.claims_lock(claims):
                    with tempfile.NamedTemporaryFile(dir=claims.parent):
                        pass
            elif operation == "records":
                store = memory.store_path(root)
                store.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=store) as probe:
                    src = Path(probe) / "probe"
                    src.write_bytes(b"")
                    os.link(src, src.with_suffix(".link"))
            else:
                path = root / task["path"]
                if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
                    raise ValueError("Invalid task path")
                with tempfile.TemporaryDirectory(dir=path.parent) as probe:
                    src = Path(probe) / "probe"
                    src.write_bytes(b"")
                    os.replace(src, src.with_suffix(".moved"))
        except (OSError, ValueError) as exc:
            failures[operation] = str(exc)
    guidance = "Check dispatch and reserve eligible work before editing."
    if failures:
        guidance = ("Protected writes unavailable. Stop before tracked implementation unless a coordinator "
                    "reserves and starts the task and owns protected writes. Untracked planning and mockup drafts "
                    "may proceed in writable folders without protected writes. Never bypass access controls.")
    return {"writable": not failures, "failures": failures, "next": guidance}


def changed_targets(root, tasks):
    """Detect existing edits before offering a managed task to a new worker."""
    if not tasks or not (root / ".git").exists():
        return {}
    status = memory.names(memory.git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"))
    paths = [row[3:] for row in status if not memory.memory_path(row[3:])]
    result = {}
    for tid, task in tasks.items():
        matches = {path for path in paths for pattern in task["files_to_touch"]
                   if path != task["path"] and _glob_match(path, pattern.removeprefix("./"))}
        if matches:
            result[tid] = sorted(matches)
    return result


def claims_path(root: Path) -> Path:
    """Resolve local claims file: shared Git common dir (visible across worktrees) or .agents/cache/ fallback."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "--no-optional-locks", "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            raw_dir = Path(proc.stdout.strip())
            common_dir = raw_dir if raw_dir.is_absolute() else (root / raw_dir)
            common_dir = common_dir.resolve()
            if common_dir.is_dir() and not common_dir.is_symlink():
                return common_dir / "ai-sdlc-claims.json"
    except (OSError, subprocess.SubprocessError):
        pass
    fallback = (root / CLAIMS_REL).resolve()
    if not fallback.is_relative_to(root.resolve()):
        raise ValueError("claims path must stay inside repository")
    return fallback


def load_claims(root: Path, now: datetime.datetime | None = None) -> dict[str, dict]:
    """Load non-expired local claims from Git's shared common dir or gitignored .agents/cache/claims.json."""
    now = now or _now_utc()
    path = claims_path(root)
    if not path.is_file() or path.is_symlink():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("unreadable claims file") from exc
    claims_in = raw.get("claims") if isinstance(raw, dict) else None
    if not isinstance(claims_in, dict):
        raise ValueError("invalid claims file")
    active: dict[str, dict] = {}
    for tid, entry in claims_in.items():
        if not isinstance(entry, dict) or not entry.get("owner") or not isinstance(entry.get("expires_at"), str):
            raise ValueError("invalid claim entry")
        exp = entry.get("expires_at")
        if isinstance(exp, str):
            try:
                exp_dt = datetime.datetime.fromisoformat(exp.replace("Z", "+00:00"))
                if exp_dt <= now:
                    continue
            except (ValueError, TypeError) as exc:
                raise ValueError("invalid claim expiry") from exc
        active[tid] = entry
    return active


def save_claims(root: Path, claims: dict[str, dict]) -> None:
    path = claims_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"schema": 1, "claims": claims}, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".claims-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _atomic_write(path: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".wg-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _rewrite_task_file(lines: list[str], status: str, evidence: list[str]) -> list[str]:
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    head, rest = lines[1:end], lines[end:]
    out: list[str] = []
    i = 0
    status_done = evidence_done = False
    while i < len(head):
        line = head[i]
        if re.match(r"^x-sdlc-task-status:", line):
            out.append(f'x-sdlc-task-status: "{status}"')
            status_done = True
            i += 1
            continue
        if re.match(r"^x-sdlc-evidence:", line):
            i += 1
            while i < len(head) and (head[i].startswith("  ") or not head[i].strip()):
                i += 1
            if evidence:
                out.append("x-sdlc-evidence:")
                out.extend(f"  - {json.dumps(item, ensure_ascii=False)}" for item in evidence)
            else:
                out.append("x-sdlc-evidence: []")
            evidence_done = True
            continue
        out.append(line)
        i += 1
    if not status_done:
        out.append(f'x-sdlc-task-status: "{status}"')
    if not evidence_done and evidence:
        out.append("x-sdlc-evidence:")
        out.extend(f"  - {json.dumps(item, ensure_ascii=False)}" for item in evidence)
    return [lines[0], *out, *rest]


def _merge_evidence(existing: list[str], additions: list[str]) -> list[str]:
    merged: list[str] = []
    for raw in existing + additions:
        item = raw.strip()
        if not item:
            continue
        norm = " ".join(item.lower().split())
        if any(norm == " ".join(prev.lower().split()) or norm in " ".join(prev.lower().split()) for prev in merged):
            continue
        merged.append(item)
    return merged


def _rewrite_batch_section(lines: list[str], start: int, end: int, status: str, new_evidence: list[str]) -> list[str]:
    section = lines[start:end]
    status_idx = next((i for i, l in enumerate(section) if BATCH_STATUS_LINE_RE.match(l)), None)
    id_idx = next((i for i, l in enumerate(section) if re.match(r"^ {0,3}[-*][ \t]+\*\*Id:\*\*", l)), 0)
    if status_idx is None:
        indent = re.match(r"^( {0,3}[-*])", section[id_idx]).group(1) if id_idx else "-"
        section.insert(id_idx + 1, f"{indent} **Status:** {status}")
    else:
        section[status_idx] = f"{BATCH_STATUS_LINE_RE.match(section[status_idx]).group('prefix')} {status}"
    if new_evidence:
        ev_idx = next((i for i, l in enumerate(section) if BATCH_EVIDENCE_LINE_RE.match(l)), None)
        if ev_idx is None:
            anchor = next((i for i, l in enumerate(section) if BATCH_STATUS_LINE_RE.match(l)), id_idx)
            section.insert(anchor + 1, "- **Evidence:** " + "; ".join(_merge_evidence([], new_evidence)))
        else:
            m = BATCH_EVIDENCE_LINE_RE.match(section[ev_idx])
            prior = m.group("value").strip()
            existing = [] if EMPTY_EVIDENCE_RE.match(prior) else [p.strip() for p in prior.split(";") if p.strip()]
            parts = _merge_evidence(existing, new_evidence)
            section[ev_idx] = f"{m.group('prefix')} " + "; ".join(parts)
    return lines[:start] + section + lines[end:]


CITED_SHA_RE = re.compile(
    r"(?:\b(?:commit|sha|rev)\s+([0-9a-f]{7,40})\b|^([0-9a-f]{7,40})(?=[:;\s]))",
    re.IGNORECASE,
)


def _check_evidence_commit_shas(root: Path, evidence: list[str]) -> list[str]:
    """Return any cited Git commit SHAs that do not exist when `root` is a Git repository."""
    if not evidence:
        return []
    shas: list[str] = []
    for item in evidence:
        for m in CITED_SHA_RE.finditer(item):
            sha = (m.group(1) or m.group(2) or "").strip()
            if sha and sha not in shas:
                shas.append(sha)
    if not shas:
        return []
    try:
        inside = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "rev-parse", "--git-dir"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if inside.returncode != 0:
        return []
    missing: list[str] = []
    for sha in shas:
        try:
            chk = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(root), "cat-file", "-e", f"{sha}^{{commit}}"],
                capture_output=True, text=True, timeout=5,
            )
            if chk.returncode != 0:
                missing.append(sha)
        except (OSError, subprocess.SubprocessError):
            continue
    return missing


def task_trace(root, bundle, task, plan=False):
    tid = task["id"]
    declared = {ref.rsplit("#", 1)[-1].rsplit(".", 1)[-1] for ref in task["covers"]}
    body = bundle["task_sections"].get(tid, {}).get("body", bundle["docs"][task["path"]]["body"])
    homes = bundle["trace_homes"]
    required = artifacts.linked_traces(body, declared, bundle["docs"], homes, task["work"])
    gaps = {"missing task link " + key for key in required - declared}
    for key in declared:
        if key.startswith(("R-", "SC-", "TC-")) and key not in homes:
            gaps.add("unknown trace " + key)
    if not plan:
        coverage = compute_coverage(bundle, root)
        for row in coverage["items"]:
            if row.get("deferred"):
                continue
            if tid in row["covered_by"] and not row["tested_in"]:
                gaps.add("missing test link " + row["id"])
            if not row["covered_by"] and set(row["tested_in"]).intersection(task["files_to_touch"]):
                gaps.add("missing task link " + row["id"])
    return {"task": tid, "declared": sorted(declared), "gaps": sorted(gaps)}


def mark_task(root: Path, bundle: dict, task_id: str, status: str, evidence: list[str], strict: bool = False) -> dict:
    """Set a task's status (and append evidence) in its file, then re-read the file to prove the write landed."""
    if status not in VALID_TASK_STATUS:
        raise ValueError(f"invalid status {status!r}; expected one of {sorted(VALID_TASK_STATUS)}")
    evidence = [e.strip() for e in evidence if e and e.strip()]
    for item in evidence:
        if "\n" in item or "\r" in item:
            raise ValueError("each --evidence value must fit on one line")
    task = bundle["tasks"].get(task_id)
    if task is None:
        raise ValueError(f"task not found: {task_id} (run `work_graph.py validate` to see which tasks are tracked)")
    if status == "done" and not (task["evidence"] or evidence):
        raise ValueError(f"task {task_id} cannot be marked done without evidence; pass --evidence \"<commit SHA + check output>\"")
    if status == "ready" and bundle["artifact_plan"]["managed"]:
        planned = {**bundle, "tasks": {**bundle["tasks"], task_id: {**task, "status": status}}}
        missing = artifacts.blockers(artifacts.plan(root, planned), ids={task_id})
        if missing:
            raise ValueError("Resolve artifact prerequisites: " + missing[0]["reason"])
    delivery.check_transition(task, status, bundle)
    if (status == "in_review" and bundle["artifact_plan"]["managed"] and task["kind"] == "dev"
            and bundle["tier"] in {"M", "L"}):
        gaps = task_trace(root, bundle, task)["gaps"]
        if gaps:
            raise ValueError("Resolve task trace before review: " + ", ".join(gaps))
    doc_meta = (bundle.get("docs", {}).get(task["path"]) or {}).get("meta") or {}
    effective_strict = strict or bool(doc_meta.get("x-sdlc-strict") is True)
    missing_shas = _check_evidence_commit_shas(root, evidence)
    mark_warnings: list[str] = []
    if missing_shas:
        msg = f"cited commit SHA(s) not found in Git history: {', '.join(missing_shas)}"
        if effective_strict:
            raise ValueError(msg)
        mark_warnings.append(msg)
    path = root / task["path"]
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"task file is not a regular file: {task['path']}")
    original = path.read_text(encoding="utf-8")
    newline = "\r\n" if "\r\n" in original else "\n"
    lines = original.splitlines()
    if task.get("format") == "batch":
        section = bundle["task_sections"][task_id]
        lines = _rewrite_batch_section(lines, section["line_start"], section["line_end"], status, evidence)
    else:
        lines = _rewrite_task_file(lines, status, _merge_evidence(list(task["evidence"]), evidence))
    _atomic_write(path, newline.join(lines) + (newline if original.endswith(("\n", "\r\n")) else ""))
    after = load_bundle(root)
    landed = after["tasks"].get(task_id)
    if landed is None or landed["status"] != status or any(not any(e in x for x in landed["evidence"]) for e in evidence):
        _atomic_write(path, original)
        raise ValueError(f"write to {task['path']} did not land for {task_id}; the file was restored unchanged")
    task_errors = [e for e in after["errors"] if e.startswith(f"{task['path']}:") and task_id in e]
    res_mark = {
        "task": task_id,
        "path": task["path"],
        "previous_status": task["status"],
        "status": landed["status"],
        "evidence": landed["evidence"],
        "verified_write": True,
        "task_errors": task_errors,
    }
    if status == "in_review":
        res_mark["handoff"] = {
            "next": "Rerun memory.py test on this updated task snapshot before handing off. "
                    "Use the actual repository command and only map targets it exercises.",
            "work": task["work"], "task": task_id,
            "proof_targets": after["proof_targets"].get(task_id, []),
        }
    if mark_warnings:
        res_mark["warnings"] = mark_warnings
    return res_mark

def compute_next(bundle: dict, track: str | None = None, claims: dict[str, dict] | None = None,
                 owner: str | None = None) -> dict:
    tasks = bundle["tasks"]
    claims = claims or {}
    in_flight_by_track: dict[str, list[str]] = defaultdict(list)
    in_flight_files: dict[str, set[str]] = {}
    unblocks_count: dict[str, int] = defaultdict(int)
    for tid, t in sorted(tasks.items()):
        if t["status"] in IN_FLIGHT:
            in_flight_by_track[t["track"]].append(tid)
            in_flight_files[tid] = set(t["files_to_touch"])
        if t["status"] not in {"done", "withdrawn"}:
            for dep in t["depends_on"]:
                unblocks_count[dep] += 1

    for tid, claim in claims.items():
        task = tasks.get(tid, {})
        reserved = claim.get("files", task.get("files_to_touch", []))
        in_flight_files.setdefault(tid, set()).update(reserved)
        reserved_track = claim.get("track", task.get("track"))
        if reserved_track and tid not in in_flight_by_track[reserved_track]:
            in_flight_by_track[reserved_track].append(tid)
    blocked_by_open_decisions: list[dict] = []
    candidates = []
    for tid, t in sorted(tasks.items()):
        if t["status"] != "ready":
            continue
        if track and t["track"] != track:
            continue
        if delivery.unresolved(t, bundle):
            unresolved_d = delivery.pending_decisions(t, bundle)
            if unresolved_d:
                blocked_by_open_decisions.append({"task": tid, "decisions": unresolved_d})
            continue
        if tid in bundle.get("pending_handoffs", {}):
            continue
        t_files = set(t["files_to_touch"])
        overlaps = sorted(
            other for other, files in in_flight_files.items()
            if other != tid and (bool(t_files & files) or (other in claims and (not files or not t_files)))
        )
        track_busy = any(other != tid for other in in_flight_by_track.get(t["track"], []))
        files_count = len(t_files)
        claim = claims.get(tid)
        claimed_by = claim.get("owner") if isinstance(claim, dict) else None
        claimed_by_other = bool(claimed_by and (not owner or claimed_by != owner))
        candidates.append({
            "id": tid,
            "title": t["title"],
            "track": t["track"],
            "kind": t["kind"],
            "priority": t["priority"],
            "unblocks_count": unblocks_count.get(tid, 0),
            "files_count": files_count,
            "split_recommended": files_count >= SPLIT_FILES_THRESHOLD,
            "path": t["path"],
            "parallel_safe": not track_busy and not overlaps and not claimed_by_other,
            "claimed_by": claimed_by,
            "busy_track_tasks": in_flight_by_track.get(t["track"], []),
            "file_overlaps_with_in_flight": overlaps,
        })

    candidates.sort(
        key=lambda c: (not c["parallel_safe"], PRIORITY_RANK.get(c["priority"], 1), -c["unblocks_count"], c["id"])
    )

    out_next = {
        "in_flight": dict(in_flight_by_track),
        "active_claims": claims,
        "pending_handoffs": bundle.get("pending_handoffs", {}),
        "blocked_by_approvals": bundle["approval_gaps"],
        "blocked_by_artifacts": bundle["artifact_blocks"],
        "validation_errors": bundle["errors"],
        "decision_conflicts": bundle["decision_conflicts"],
        "open_severe_bugs": bundle["severe_ids"],
        "ready": candidates,
        "recommended": [c for c in candidates if c["parallel_safe"]],
    }
    if blocked_by_open_decisions:
        out_next["blocked_by_open_decisions"] = blocked_by_open_decisions
    return out_next


def claim_task(root: Path, bundle: dict, owner: str, ttl_minutes: int = 120,
               track: str | None = None, task_id: str | None = None) -> dict:
    if not owner or not owner.strip():
        raise ValueError("--owner must be a non-empty identifier")
    if ttl_minutes < 1:
        raise ValueError("--ttl must be at least 1 minute")
    now = _now_utc()
    claims = load_claims(root, now=now)
    nxt = compute_next(bundle, track=track, claims=claims, owner=owner)
    target = None
    if task_id:
        matches = [c for c in nxt["ready"] if c["id"] == task_id]
        if not matches:
            raise ValueError(f"task {task_id} is not ready or not eligible to claim")
        if matches[0]["claimed_by"] and matches[0]["claimed_by"] != owner:
            raise ValueError(f"task {task_id} is already claimed by {matches[0]['claimed_by']}")
        if not matches[0]["parallel_safe"]:
            raise ValueError(f"task {task_id} overlaps a busy track or reserved files")
        target = matches[0]
    else:
        if nxt["recommended"]:
            target = nxt["recommended"][0]
    if target is None:
        return {**nxt, "claimed": None}
    exp = now + datetime.timedelta(minutes=ttl_minutes)
    entry = {
        "task_id": target["id"],
        "owner": owner.strip(),
        "claimed_at": now.isoformat(),
        "files": bundle["tasks"][target["id"]]["files_to_touch"],
        "track": target["track"],
        "expires_at": exp.isoformat(),
    }
    claims[target["id"]] = entry
    save_claims(root, claims)
    refreshed = compute_next(bundle, track=track, claims=claims, owner=owner)
    return {**refreshed, "claimed": entry}


def release_claim(root: Path, task_id: str, owner: str | None = None) -> dict:
    claims = load_claims(root)
    existing = claims.get(task_id)
    if not existing:
        return {"released": False, "task_id": task_id, "reason": "no active claim"}
    if not owner or existing.get("owner") != owner:
        raise ValueError(f"task {task_id} is claimed by {existing.get('owner')}, not {owner}")
    del claims[task_id]
    save_claims(root, claims)
    return {"released": True, "task_id": task_id, "previous_owner": existing.get("owner")}


TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs", "e2e", "acceptance", "integration-tests", "qa"}
TEST_FILE_RE = re.compile(
    r"(?:^test_.+\.py$|_test\.(?:py|go|rb|exs?)$|\.(?:test|spec|e2e)\.[cm]?[jt]sx?$|_spec\.rb$"
    r"|Tests?\.(?:java|kt|cs|swift|scala)$|\.feature$)"
)
TEST_CODE_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rb", ".java", ".kt", ".cs",
    ".swift", ".rs", ".php", ".ex", ".exs", ".scala", ".feature",
}
TEST_SKIP_DIRS = {
    "node_modules", "vendor", "dist", "build", "target", "coverage", "out", "venv", "__pycache__",
}
TEST_SCAN_FILE_LIMIT = 5000
TEST_SCAN_BYTES_LIMIT = 512_000


def is_test_file(rel_posix: str) -> bool:
    parts = rel_posix.split("/")
    name = parts[-1]
    if TEST_FILE_RE.search(name):
        return True
    return Path(name).suffix in TEST_CODE_EXTS and any(p.lower() in TEST_DIR_NAMES for p in parts[:-1])


STATIC_READ_RE = re.compile(r"\b(?:readFileSync|readFile|read_text|read_bytes|open)\s*\(")
STATIC_ASSERT_RE = re.compile(r"\b(?:toContain|toMatch|assertIn|includes|assert\s+.*?\bin\b)")
APP_IMPORT_RE = re.compile(
    r"""(?:\bfrom\s+["'](?:\.\.?/|#/|@/|~/)|\brequire\s*\(\s*["'](?:\.\.?/|#/|@/|~/)|\bimport\s*\(\s*["'](?:\.\.?/|#/|@/|~/)|^\s*(?:from|import)\s+(?:src|app|lib|server|api|pkg|internal|core)\b|\b(?:fetch|request|supertest|subprocess\.run|page\.goto|render|mount)\s*\()""",
    re.M,
)


def _is_static_source_grep_test(content: str) -> bool:
    """True when a test file only reads source text to match strings and imports/invokes no app code."""
    return bool(STATIC_READ_RE.search(content) and STATIC_ASSERT_RE.search(content) and not APP_IMPORT_RE.search(content))


def _scan_test_references_split(
    root: Path, ids: list[str]
) -> tuple[dict[str, list[str]], dict[str, list[str]], set[str]]:
    """Map requirement/scenario/test-case IDs to active and `@deferred` test files, plus static-only test files."""
    active_found: dict[str, set[str]] = defaultdict(set)
    deferred_found: dict[str, set[str]] = defaultdict(set)
    static_only_files: set[str] = set()
    if not ids or not root.is_dir():
        return {}, {}, set()
    alternation = "|".join(re.escape(i) for i in sorted(set(ids), key=len, reverse=True))
    id_re = re.compile(r"(?<![A-Za-z0-9_-])(" + alternation + r")(?![A-Za-z0-9_-])")
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith(".") and d not in TEST_SKIP_DIRS and not (Path(dirpath) / d).is_symlink()
        )
        rel_dir = Path(dirpath).relative_to(root)
        if rel_dir.parts and rel_dir.parts[0] in {"docs", "context"}:
            continue
        for fname in sorted(filenames):
            rel_posix = PurePosixPath(*rel_dir.parts, fname).as_posix()
            if not is_test_file(rel_posix):
                continue
            fpath = Path(dirpath) / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            scanned += 1
            if scanned > TEST_SCAN_FILE_LIMIT:
                return (
                    {k: sorted(v) for k, v in active_found.items()},
                    {k: sorted(v) for k, v in deferred_found.items()},
                    static_only_files,
                )
            try:
                content = fpath.read_text(encoding="utf-8", errors="replace")[:TEST_SCAN_BYTES_LIMIT]
            except OSError:
                continue
            file_matched_active = False
            prev_deferred = False
            for line in content.splitlines():
                line_deferred = bool(DEFERRED_TAG_RE.search(line))
                if line.lstrip().startswith(("#", "//", "/*", "* ", "<!--")) and not line_deferred:
                    prev_deferred = False
                    continue
                if id_re.search(line):
                    is_def = line_deferred or prev_deferred
                    for m in id_re.finditer(line):
                        if is_def:
                            deferred_found[m.group(1)].add(rel_posix)
                        else:
                            active_found[m.group(1)].add(rel_posix)
                            file_matched_active = True
                prev_deferred = line_deferred and not line.strip().endswith("}")
            if file_matched_active and _is_static_source_grep_test(content):
                static_only_files.add(rel_posix)
    return (
        {k: sorted(v) for k, v in active_found.items()},
        {k: sorted(v) for k, v in deferred_found.items()},
        static_only_files,
    )


def scan_test_references(root: Path, ids: list[str]) -> dict[str, list[str]]:
    """Map requirement/scenario IDs to the test files whose source mentions them (e.g. `it("[R-16] ...")`)."""
    active_found, _, _ = _scan_test_references_split(root, ids)
    return active_found


def parse_junit_files(paths: list[Path], known_ids: list[str]) -> dict:
    """Parse JUnit XML files (with size cap and DOCTYPE/ENTITY rejection) and map outcomes to known IDs."""
    id_statuses: dict[str, set[str]] = defaultdict(set)
    alternation = "|".join(re.escape(i) for i in sorted(set(known_ids), key=len, reverse=True)) if known_ids else ""
    id_re = re.compile(r"(?<![A-Za-z0-9_-])(" + alternation + r")(?![A-Za-z0-9_-])") if alternation else None
    total_cases = passed = failed = skipped = 0
    file_names: list[str] = []

    for jp in paths:
        if jp.is_symlink() or not jp.is_file():
            raise ValueError(f"JUnit XML file not found or not a regular file: {jp}")
        size = jp.stat().st_size
        if size > JUNIT_MAX_BYTES:
            raise ValueError(f"JUnit XML file exceeds {JUNIT_MAX_BYTES // (1024 * 1024)} MiB size cap: {jp} ({size} bytes)")
        raw = jp.read_text(encoding="utf-8", errors="replace")
        if JUNIT_UNSAFE_XML_RE.search(raw):
            raise ValueError(f"JUnit XML rejected (DOCTYPE/ENTITY declarations are forbidden): {jp}")
        try:
            root_el = ET.fromstring(raw)
        except ET.ParseError as exc:
            raise ValueError(f"invalid JUnit XML in {jp}: {exc}") from exc
        file_names.append(jp.name)
        cases = list(root_el.iter("testcase"))
        for tc in cases:
            total_cases += 1
            has_fail = tc.find("failure") is not None or tc.find("error") is not None
            has_skip = tc.find("skipped") is not None
            if has_fail:
                outcome = "failed"
                failed += 1
            elif has_skip:
                outcome = "skipped"
                skipped += 1
            else:
                outcome = "passed"
                passed += 1
            if id_re is not None:
                blob = f"{tc.attrib.get('classname', '')} {tc.attrib.get('name', '')}"
                for m in id_re.finditer(blob):
                    id_statuses[m.group(1)].add(outcome)

    resolved: dict[str, str] = {}
    for eid, outcomes in sorted(id_statuses.items()):
        if "failed" in outcomes:
            resolved[eid] = "failed"
        elif "passed" in outcomes:
            resolved[eid] = "passed"
        elif "skipped" in outcomes:
            resolved[eid] = "skipped"

    return {
        "files": file_names,
        "total_cases": total_cases,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "by_id": resolved,
    }


def compute_coverage(bundle: dict, root: Path | None = None, junit_paths: list[Path] | None = None) -> dict:
    active_sources: dict[str, str] = {}
    item_status: dict[str, str] = {}
    must_ids: set[str] = set()
    withdrawn_ids: set[str] = set()
    outline_ids: set[str] = set()
    deferred_ids: set[str] = set()
    for rel, doc in sorted(bundle["docs"].items()):
        dtype = doc["meta"].get("type")
        if dtype in {"requirements", "feature-spec", "prd", "qa"}:
            dstatus = str(doc["meta"].get("status") or "draft")
            for ent in parse_requirement_entries(doc["body"], doc_status=dstatus, doc_type=dtype):
                eid = ent["id"]
                if ent["status"] == "withdrawn":
                    withdrawn_ids.add(eid)
                    continue
                active_sources[eid] = rel
                if ent["status"] == "outline":
                    outline_ids.add(eid)
                    item_status.setdefault(eid, "outline")
                else:
                    item_status[eid] = "active"
                if ent.get("deferred"):
                    deferred_ids.add(eid)
                if ent["must"]:
                    must_ids.add(eid)
    # Withdrawn IDs are excluded from active coverage counts and gaps
    for wid in withdrawn_ids:
        active_sources.pop(wid, None)
        item_status.pop(wid, None)
        must_ids.discard(wid)
        outline_ids.discard(wid)
        deferred_ids.discard(wid)

    covered_by: dict[str, list[str]] = defaultdict(list)
    completed_by: dict[str, list[str]] = defaultdict(list)
    verified_by: dict[str, list[str]] = defaultdict(list)
    verification = delivery.verification(root, bundle) if root else {}
    verified_tasks = set(verification.get("verified_tasks", []))
    unknown_task_covers: list[dict[str, str]] = []
    known_declared = set(active_sources) | withdrawn_ids
    for tid, t in sorted(bundle["tasks"].items()):
        if t["status"] == "withdrawn":
            continue
        for item in t["covers"]:
            short = item.rsplit(".", 1)[-1].rsplit("#", 1)[-1]
            if known_declared and item not in known_declared and short not in known_declared:
                unknown_task_covers.append({"task": tid, "id": item})
            for key in {item, short}:
                covered_by[key].append(tid)
                if t["status"] == "done" and t["evidence"]:
                    completed_by[key].append(tid)
                    if tid in verified_tasks and f"req:{active_sources.get(key)}#{key}" in verification.get(
                            "mapped", {}).get(tid, []):
                        verified_by[key].append(tid)

    all_ids = sorted(active_sources)
    if root is not None:
        tested_in, deferred_tests, static_only_files = _scan_test_references_split(root, all_ids)
    else:
        tested_in, deferred_tests, static_only_files = {}, {}, set()
    junit_data = parse_junit_files(junit_paths, all_ids) if junit_paths else None
    junit_by_id = junit_data["by_id"] if junit_data else {}

    rows = []
    for item in all_ids:
        is_def = item in deferred_ids or (bool(deferred_tests.get(item)) and not tested_in.get(item))
        row: dict = {
            "id": item,
            "source": active_sources[item],
            "must": item in must_ids,
            "covered_by": sorted(set(covered_by.get(item, []))),
            "completed_by": sorted(set(completed_by.get(item, []))),
            "verified_by": sorted(set(verified_by.get(item, []))),
            "tested_in": tested_in.get(item, []),
        }
        if item_status.get(item) == "outline":
            row["status"] = "outline"
        if is_def:
            row["deferred"] = True
        if deferred_tests.get(item):
            row["deferred_tests"] = deferred_tests[item]
        if junit_data is not None and item in junit_by_id:
            row["junit_status"] = junit_by_id[item]
        rows.append(row)

    # Two-way link checks: done tasks covering untested active IDs, and tests referencing uncovered IDs
    done_task_untested: list[dict[str, str]] = []
    tested_but_uncovered: list[dict] = []
    if root is not None:
        row_by_id = {r["id"]: r for r in rows}
        for r in rows:
            if r.get("deferred"):
                continue
            if r["tested_in"] and not r["covered_by"]:
                tested_but_uncovered.append({"id": r["id"], "tests": r["tested_in"]})
        for tid, t in sorted(bundle["tasks"].items()):
            if t["status"] != "done":
                continue
            for cid in t["covers"]:
                short = cid.rsplit(".", 1)[-1].rsplit("#", 1)[-1]
                r = row_by_id.get(cid) or row_by_id.get(short)
                if r and not r.get("deferred") and not r["tested_in"] and r.get("junit_status") != "passed":
                    done_task_untested.append({"task": tid, "id": r["id"]})

    static_by_file: dict[str, list[str]] = defaultdict(list)
    must_static_only: list[str] = []
    if root is not None and static_only_files:
        for r in rows:
            if r.get("deferred") or not r["tested_in"]:
                continue
            if all(tf in static_only_files for tf in r["tested_in"]):
                for tf in r["tested_in"]:
                    static_by_file[tf].append(r["id"])
                if r["must"]:
                    must_static_only.append(r["id"])
    static_only_tests = [{"file": f, "ids": sorted(set(ids))} for f, ids in sorted(static_by_file.items())]

    out: dict = {
        "total_items": len(rows),
        "covered": sum(1 for r in rows if r["covered_by"]),
        "completed": sum(1 for r in rows if r["completed_by"]),
        "verified": sum(1 for r in rows if r["verified_by"]),
        "tested": sum(1 for r in rows if r["tested_in"]),
        "tests_scanned": root is not None,
        "uncovered": [r["id"] for r in rows if not r["covered_by"] and not r.get("deferred")],
        "must_uncovered": [r["id"] for r in rows if r["must"] and not r["covered_by"] and not r.get("deferred")],
        "must_untested": [
            r["id"] for r in rows
            if r["must"] and not r["tested_in"] and not r.get("deferred") and r.get("junit_status") != "passed"
        ] if root is not None else [],
        "must_static_only": sorted(set(must_static_only)),
        "static_only_tests": static_only_tests,
        "outline": sorted(outline_ids),
        "deferred": sorted(r["id"] for r in rows if r.get("deferred")),
        "withdrawn": sorted(withdrawn_ids),
        "trace_mismatches": {
            "unknown_task_covers": unknown_task_covers,
            "done_task_untested_covers": done_task_untested,
            "tested_but_uncovered": tested_but_uncovered,
        },
        "items": rows,
    }
    for row in rows:
        row["evidence_level"] = ("verified" if row["verified_by"] else "implemented" if row["tested_in"]
                                 else "designed" if row["id"].startswith(("TC-", "SC-"))
                                 else "traced" if row["covered_by"] else "untraced")
    out["tier"] = bundle.get("tier")
    out["prd_acceptance"] = bundle.get("prd_acceptance") or {}
    out["category_gaps"] = bundle.get("category_gaps") or []
    if deferred_tests:
        out["deferred_tests"] = deferred_tests
    if junit_data is not None:
        out["junit_summary"] = {
            "files": junit_data["files"],
            "total_cases": junit_data["total_cases"],
            "passed": junit_data["passed"],
            "failed": junit_data["failed"],
            "skipped": junit_data["skipped"],
        }
        out["junit_passed"] = sorted(k for k, v in junit_by_id.items() if v == "passed")
        out["junit_failed"] = sorted(k for k, v in junit_by_id.items() if v == "failed")
        out["junit_skipped"] = sorted(k for k, v in junit_by_id.items() if v == "skipped")
    return out


def render_coverage_markdown(cov: dict) -> str:
    """Render deterministic generated back-links and computed totals for `coverage --doc`."""
    has_junit = "junit_summary" in cov
    lines = [
        f"- **Active items:** {cov['total_items']} | **Covered:** {cov['covered']} | **Verified:** {cov['verified']} | **Tested:** {cov['tested']}",
        f"- **Must uncovered:** {len(cov['must_uncovered'])} | **Must untested:** {len(cov['must_untested'])} | **Deferred:** {len(cov.get('deferred') or [])} | **Withdrawn:** {len(cov.get('withdrawn') or [])}",
    ]
    if has_junit:
        js = cov["junit_summary"]
        lines.append(
            f"- **JUnit:** {js['passed']} passed, {js['failed']} failed, {js['skipped']} skipped ({js['total_cases']} total)"
        )
    lines.append("")
    if has_junit:
        lines.append("| ID | Source | Priority | Status | Tasks | Tests | JUnit |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    else:
        lines.append("| ID | Source | Priority | Status | Tasks | Tests |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
    for r in cov["items"]:
        pri = "Must" if r["must"] else "Other"
        st = "deferred" if r.get("deferred") else r.get("status", "active")
        tasks_s = ", ".join(r["covered_by"]) or "-"
        tests_s = ", ".join(r["tested_in"]) or ("(deferred)" if r.get("deferred_tests") else "-")
        if has_junit:
            js_s = r.get("junit_status", "-")
            lines.append(f"| {r['id']} | {r['source']} | {pri} | {st} | {tasks_s} | {tests_s} | {js_s} |")
        else:
            lines.append(f"| {r['id']} | {r['source']} | {pri} | {st} | {tasks_s} | {tests_s} |")
    return "\n".join(lines)


def write_coverage_doc(root: Path, doc_path: Path, cov: dict) -> str:
    """Write generated coverage back-links between HTML comment markers inside a repository document."""
    return write_marked_block(root, doc_path, COVERAGE_DOC_START, COVERAGE_DOC_END, render_coverage_markdown(cov),
                              "Generated traceability (do not edit manually)")


def render_index_markdown(bundle: dict) -> str:
    """Deterministic PRD and feature index: status, requirement counts, task progress, and acceptance coverage."""
    def short(item: str) -> str:
        return item.rsplit(".", 1)[-1].rsplit("#", 1)[-1]

    prd = bundle.get("prd_acceptance", {}).get("by_prd", {})
    lines = ["| Doc | Type | Status | Requirements | Tasks done | Acceptance covered |", "| --- | --- | --- | --- | --- | --- |"]
    for rel, doc in sorted(bundle["docs"].items()):
        dtype = doc["meta"].get("type")
        if dtype not in {"prd", "requirements", "feature-spec"}:
            continue
        status = str(doc["meta"].get("status") or "draft")
        entries = [e for e in parse_requirement_entries(doc["body"], status, str(dtype)) if e["status"] != "withdrawn"]
        ids = {e["id"] for e in entries}
        reqs = sum(1 for e in entries if e["id"].startswith("R-"))
        tasks = [t for t in bundle["tasks"].values()
                 if t["status"] != "withdrawn" and ids & {short(c) for c in t["covers"]}]
        done = sum(1 for t in tasks if t["status"] == "done")
        ac = prd.get(rel)
        ac_cell = f"{ac['covered']}/{ac['total']}" if ac else "-"
        lines.append(f"| `{rel}` | {dtype} | {status} | {reqs} | "
                     f"{done}/{len(tasks)} | {ac_cell} |")
    return "\n".join(lines)


def write_marked_block(root: Path, doc_path: Path, start: str, end: str, content: str, heading: str) -> str:
    """Replace (or append) a generated block between HTML comment markers inside a repository document."""
    resolved = doc_path.resolve() if doc_path.is_absolute() else (root / doc_path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"--doc path must stay inside repository root: {doc_path}")
    if resolved.is_symlink() or not resolved.is_file():
        raise ValueError(f"--doc target must be an existing regular file: {doc_path}")
    original = resolved.read_text(encoding="utf-8")
    newline = "\r\n" if "\r\n" in original else "\n"
    block = f"{start}{newline}{content.replace(chr(10), newline)}{newline}{end}"
    has_start = start in original
    has_end = end in original
    if has_start != has_end:
        raise ValueError(f"--doc file has only one marker ({start} / {end}): {doc_path}")
    if has_start:
        s_idx = original.index(start)
        e_idx = original.index(end)
        if e_idx < s_idx:
            raise ValueError(f"--doc end marker appears before start marker: {doc_path}")
        updated = original[:s_idx] + block + original[e_idx + len(end):]
    else:
        sep = newline if original.endswith(("\n", "\r\n")) else newline * 2
        updated = f"{original}{sep}## {heading}{newline}{newline}{block}{newline}"
    _atomic_write(resolved, updated)
    return posix_rel(resolved, root)

def compute_impact(root: Path, bundle: dict, query: str, hops: int = 3) -> dict:
    tasks = bundle["tasks"]
    docs = bundle["docs"]

    files = {query.removeprefix("file:")}
    target = next(iter(files))
    code = {}
    gaps = []
    if target not in docs and PurePosixPath(target).suffix and not target.startswith("-"):
        raw = _run_sibling_helper(root, ".agents/skills/onboard-codebase/scripts/scan_repo.py",
                                  ["impact", target, "--hops", str(hops), "--compact"])
        if raw:
            try:
                code = json.loads(raw)
                files.update(item["node"] for item in code["impacted_dependents"])
            except (ValueError, TypeError, KeyError):
                code = {}
        if not code:
            gaps.append("Code graph unavailable or path outside scanner coverage. Inspect callers manually.")
        elif code.get("unknown_links") or code.get("truncated"):
            gaps.append("Scan has unresolved links or reached a file limit. Check dynamic dependencies.")
    affected_roles = [row for row in bundle["artifact_plan"]["rows"]
                      if set(row["paths"]) & files or any(
                          f == row["mockup"]["path"] or f.startswith(row["mockup"]["path"] + "/")
                          for f in files if row.get("mockup", {}).get("path"))]
    affected_docs = {path for row in affected_roles for path in row["paths"]}
    # Build transitive doc dependency adjacency via OKF `sources`
    doc_downstream: dict[str, set[str]] = defaultdict(set)
    for rel, d in docs.items():
        for s in (d["meta"].get("sources") or []):
            spath = s.get("path") if isinstance(s, dict) else (s if isinstance(s, str) else "")
            if spath:
                doc_downstream[spath].add(rel)

    seed_docs = {
        rel for rel, d in docs.items()
        if rel in affected_docs or rel in files or query in {d["meta"].get("x-sdlc-id"), d["meta"].get("x-sdlc-work")}
        or any(
            (s.get("path") if isinstance(s, dict) else s) in files
            for s in (d["meta"].get("sources") or [])
        )
    }
    matched_docs: set[str] = set(seed_docs)
    dq = deque(sorted(seed_docs))
    while dq:
        cur_doc = dq.popleft()
        cur_id = docs.get(cur_doc, {}).get("meta", {}).get("x-sdlc-id")
        next_docs = set(doc_downstream.get(cur_doc, ()))
        if cur_id:
            next_docs |= set(doc_downstream.get(cur_id, ()))
        for nxt in sorted(next_docs):
            if nxt not in matched_docs:
                matched_docs.add(nxt)
                dq.append(nxt)

    # Collect requirement/scenario IDs declared inside matched docs so tasks covering them are seeded too
    matched_req_ids: set[str] = {query}
    for rel in matched_docs:
        body = docs.get(rel, {}).get("body", "")
        matched_req_ids.update(REQ_ID_RE.findall(body))
        matched_req_ids.update(SC_ID_RE.findall(body))
        matched_req_ids.update(TC_TABLE_ID_RE.findall(body))
        matched_req_ids.update(TC_TAG_ID_RE.findall(body))

    # BFS downstream tasks depending on query, living in matched_docs, or covering matched requirements/scenarios
    seeds = set()
    for tid, t in tasks.items():
        cover_tokens = set()
        for item in t["covers"]:
            cover_tokens.add(item)
            cover_tokens.add(item.rsplit(".", 1)[-1].rsplit("#", 1)[-1])
        if (
            tid == query
            or t["path"] == query
            or t["path"] in matched_docs
            or t["work"] == query
            or bool(files.intersection(t["files_to_touch"] + t["updates"]))
            or query in t["blocked_by_decisions"]
            or bool(matched_docs.intersection(bundle["task_sources"][tid]))
            or any(tid in row["tasks"] for row in affected_roles)
            or bool(cover_tokens & matched_req_ids)
        ):
            seeds.add(tid)

    adj: dict[str, list[str]] = defaultdict(list)
    for tid, t in tasks.items():
        for dep in t["depends_on"]:
            adj[dep].append(tid)
    downstream: set[str] = set(seeds)
    q = deque(sorted(seeds))
    while q:
        cur = q.popleft()
        for nxt in sorted(adj.get(cur, [])):
            if nxt not in downstream:
                downstream.add(nxt)
                q.append(nxt)
    coverage = compute_coverage(bundle, root)
    traces = [r for r in coverage["items"] if downstream.intersection(r["covered_by"]) or r["id"] == query]
    refs = {f"task:{tid}" for tid in downstream} | {"file:" + path for path in files}
    refs.update(f"req:{r['source']}#{r['id']}" for r in traces)
    works = {tasks[t]["work"] for t in downstream}
    superseded = memory.resolution_sets(bundle["memory_records"])[0]
    related = [rec for rec in bundle["memory_records"] if files.intersection(rec["paths"])
               or task_target(rec["data"].get("task", "")) in downstream
               or any(link["from"] in refs or link["to"] in refs for link in rec["data"].get("links", []))]
    return {
        "code": code,
        "coverage_gaps": gaps + bundle["memory_errors"],
        "traces": traces,
        "tests_to_rerun": sorted({path for r in traces for path in r["tested_in"]} |
                                 {f for f in files if is_test_file(f)} |
                                 {f for tid in downstream for f in tasks[tid]["files_to_touch"] if is_test_file(f)}),
        "review_sources": sorted({path for tid in downstream for path in bundle["task_sources"][tid]} |
                                 {path for tid in downstream for path in tasks[tid]["updates"]}),
        "decisions": sorted({d for tid in downstream for d in tasks[tid]["blocked_by_decisions"]} |
                            {rec["data"]["topic"] for rec in bundle["memory_records"]
                             if rec["data"]["kind"] == "decision" and rec["data"]["status"] == "accepted"
                             and rec["id"] not in superseded and rec["data"]["work"] in works}),
        "evidence_to_recheck": [r["id"] for r in related if r["data"]["kind"] in {"review", "test-run", "release"}],
        "artifact_roles": sorted({row["role"] for row in affected_roles}),
        "query": query,
        "matched_docs": sorted(matched_docs),
        "downstream_tasks": [tasks[tid] for tid in sorted(downstream)],
    }


def render_mermaid(bundle: dict) -> str:
    tasks = bundle["tasks"]
    lines = ["flowchart LR"]
    for tid, t in sorted(tasks.items()):
        nid = re.sub(r"[^A-Za-z0-9_]", "_", tid)
        lines.append(f'  {nid}["{tid}<br/>{t["kind"]} · {t["track"]}<br/>{t["status"]}"]')
    for tid, t in sorted(tasks.items()):
        nid = re.sub(r"[^A-Za-z0-9_]", "_", tid)
        for dep in t["depends_on"]:
            if dep in tasks:
                did = re.sub(r"[^A-Za-z0-9_]", "_", dep)
                lines.append(f"  {did} --> {nid}")
    for status, colour in STATUS_STYLE.items():
        ids = [re.sub(r"[^A-Za-z0-9_]", "_", tid) for tid, t in sorted(tasks.items()) if t["status"] == status]
        if ids:
            lines.append(f"  classDef {status} fill:{colour},stroke:#46525b,color:#13191d")
            lines.append(f"  class {','.join(ids)} {status}")
    return "\n".join(lines) + "\n"


def _parse_key_link(raw: str) -> tuple[str, str] | None:
    if "->" not in raw:
        return None
    left, right = raw.split("->", 1)
    src = left.strip().strip("`")
    dst = right.strip().strip("`")
    if not src or not dst:
        return None
    return src, dst


def _file_references_target(root: Path, src_rel: str, dst_rel: str) -> bool:
    """Check whether src_rel imports or references dst_rel (stem/module path)."""
    src_path = (root / src_rel).resolve()
    if not src_path.is_relative_to(root.resolve()) or not src_path.is_file():
        return False
    try:
        content = src_path.read_text(encoding="utf-8", errors="replace")[:512_000]
    except OSError:
        return False
    dst_p = PurePosixPath(dst_rel)
    stem = dst_p.stem
    no_ext = dst_p.with_suffix("").as_posix()
    dotted = no_ext.replace("/", ".")
    candidates = {dst_rel, no_ext, dotted}
    if stem and stem not in {"index", "__init__", "mod"}:
        candidates.add(stem)
    else:
        parent_name = dst_p.parent.name
        if parent_name:
            candidates.add(parent_name)
    for tok in candidates:
        if tok and re.search(rf"(?<![A-Za-z0-9_]){re.escape(tok)}(?![A-Za-z0-9_])", content):
            return True
    return False


def compute_analyze(root: Path, bundle: dict) -> dict:
    """Cross-artifact consistency, ambiguity linting, and goal-backward wiring verification."""
    docs = bundle["docs"]
    tasks = bundle["tasks"]
    cov = compute_coverage(bundle, root)

    # 1. Duplicate R-* / SC-* / TC-* / BR-* IDs across distinct docs (excluding withdrawn IDs)
    id_homes: dict[str, list[str]] = defaultdict(list)
    for rel, doc in sorted(docs.items()):
        dtype = doc["meta"].get("type")
        dstatus = str(doc["meta"].get("status") or "draft")
        if dtype in {"requirements", "feature-spec", "prd", "qa"}:
            for ent in parse_requirement_entries(doc["body"], doc_status=dstatus, doc_type=dtype):
                if ent["status"] != "withdrawn":
                    id_homes[ent["id"]].append(rel)
        if dtype in {"wiki", "requirements", "feature-spec"}:
            for br in set(BR_ID_RE.findall(strip_code_and_comments(doc["body"]))):
                id_homes[br].append(rel)
    duplicate_ids = [
        {"id": item_id, "docs": sorted(set(homes))}
        for item_id, homes in sorted(id_homes.items())
        if len(set(homes)) > 1
    ]

    # 2. Orphan tasks (no covers and no upstream sources, excluding explicit infra/docs/chore tasks)
    orphan_tasks: list[dict] = []
    for tid, t in sorted(tasks.items()):
        if t["kind"] in {"docs", "infra", "chore"}:
            continue
        meta = docs.get(t["path"], {}).get("meta", {})
        sources = [
            s for s in (meta.get("sources") or [])
            if (isinstance(s, dict) and str(s.get("path") or "").strip() and not str(s.get("path")).startswith("<"))
            or (isinstance(s, str) and s.strip() and not s.startswith("<"))
        ]
        if not t["covers"] and not sources and not t["updates"]:
            orphan_tasks.append({"id": tid, "path": t["path"], "title": t["title"]})

    # 3. Ambiguity / weasel-word detector in requirement statements and task acceptance criteria
    ambiguity_warnings: list[dict] = []
    for rel, doc in sorted(docs.items()):
        dtype = doc["meta"].get("type")
        if dtype not in {"requirements", "feature-spec", "task"}:
            continue
        in_checked_section = False
        for lineno, line in enumerate(strip_code_and_comments(doc["body"]).splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                low_h = stripped.lower()
                in_checked_section = any(
                    kw in low_h for kw in ("functional requirement", "acceptance", "done criteria", "must-have")
                )
                continue
            if not in_checked_section or not stripped or stripped.startswith("| ---"):
                continue
            # Skip template helper lines that explicitly warn against vague words
            if "avoid vague words" in stripped.lower() or "ears syntax" in stripped.lower():
                continue
            m = WEASEL_WORD_RE.search(stripped)
            has_threshold = bool(re.search(
                r"(?:[<>]=?\s*\d+|\b\d+(?:\.\d+)?\s*(?:ms|s|sec|min|%|px|kb|mb|gb|req|rps|retries|attempts|days|hours|bytes)\b|\bHTTP\s+[1-5]\d\d\b)",
                stripped,
                re.I,
            ))
            if m and not has_threshold:
                ambiguity_warnings.append({
                    "path": rel,
                    "line": lineno,
                    "term": m.group(1),
                    "excerpt": stripped[:120],
                })

    # 4. Prerequisite status drift (referencing deprecated/archived docs, or done task referencing draft spec)
    prerequisite_drift: list[dict] = []
    for rel, doc in sorted(docs.items()):
        meta = doc["meta"]
        doc_status = meta.get("status", "draft")
        task_status = meta.get("x-sdlc-task-status")
        if doc_status in {"deprecated", "archived"}:
            continue
        for src in (meta.get("sources") or []):
            spath = src.get("path") if isinstance(src, dict) else (src if isinstance(src, str) else "")
            if not spath or spath not in docs:
                continue
            src_status = docs[spath]["meta"].get("status", "draft")
            if src_status in {"deprecated", "archived"}:
                prerequisite_drift.append({
                    "doc": rel,
                    "source": spath,
                    "reason": f"references {src_status} upstream document",
                })
            elif task_status == "done" and src_status == "draft":
                prerequisite_drift.append({
                    "doc": rel,
                    "source": spath,
                    "reason": "completed task still references a draft upstream specification",
                })

    # 5. Goal-backward verification: required artifacts, key_links wiring, and unfinished stub markers
    missing_artifacts: list[dict] = []
    broken_key_links: list[dict] = []
    stub_markers: list[dict] = []
    checked_stub_files: set[str] = set()

    for tid, t in sorted(tasks.items()):
        enforce = t["status"] in {"in_review", "done"}
        # Batch "Likely files" are planning guesses, so only per-task files_to_touch must exist.
        enforce_artifacts = enforce and t.get("format") != "batch"
        for fpath in t["files_to_touch"]:
            norm = str(fpath).strip()
            if not norm or norm.startswith("<") or "*" in norm:
                continue
            abs_p = (root / norm).resolve()
            if not abs_p.is_relative_to(root.resolve()):
                continue
            if enforce_artifacts and not abs_p.exists():
                missing_artifacts.append({"task": tid, "path": norm})
            elif abs_p.is_file() and not abs_p.is_symlink() and norm not in checked_stub_files:
                checked_stub_files.add(norm)
                try:
                    text = abs_p.read_text(encoding="utf-8", errors="replace")[:512_000]
                except OSError:
                    continue
                for lineno, fline in enumerate(text.splitlines(), 1):
                    if "shortcut:" in fline.lower():
                        continue
                    sm = STUB_MARKER_RE.search(fline)
                    if sm:
                        stub_markers.append({
                            "task": tid,
                            "path": norm,
                            "line": lineno,
                            "marker": sm.group(0),
                        })
        for raw_link in t["key_links"]:
            parsed = _parse_key_link(str(raw_link))
            if not parsed:
                broken_key_links.append({"task": tid, "link": str(raw_link), "reason": "expected 'from_file -> to_file' syntax"})
                continue
            src_rel, dst_rel = parsed
            src_abs = (root / src_rel).resolve()
            dst_abs = (root / dst_rel).resolve()
            if not enforce:
                continue
            if not src_abs.is_relative_to(root.resolve()) or not src_abs.exists():
                broken_key_links.append({"task": tid, "link": str(raw_link), "reason": f"missing source file {src_rel}"})
            elif not dst_abs.is_relative_to(root.resolve()) or not dst_abs.exists():
                broken_key_links.append({"task": tid, "link": str(raw_link), "reason": f"missing target file {dst_rel}"})
            elif not _file_references_target(root, src_rel, dst_rel):
                broken_key_links.append({"task": tid, "link": str(raw_link), "reason": f"{src_rel} does not import or reference {dst_rel}"})

    error_count = len(duplicate_ids) + len(missing_artifacts) + len(broken_key_links) + len(stub_markers)
    warning_count = (len(cov["uncovered"]) + len(cov["must_untested"]) + len(orphan_tasks)
                     + len(ambiguity_warnings) + len(prerequisite_drift))
    return {
        "summary": {
            "errors": error_count,
            "warnings": warning_count,
            "healthy": error_count == 0,
        },
        "uncovered_requirements": cov["uncovered"],
        "must_untested": cov["must_untested"],
        "orphan_tasks": orphan_tasks,
        "duplicate_ids": duplicate_ids,
        "ambiguity_warnings": ambiguity_warnings[:30],
        "prerequisite_drift": prerequisite_drift,
        "goal_backward": {
            "missing_artifacts": missing_artifacts,
            "broken_key_links": broken_key_links,
            "stub_markers": stub_markers[:30],
        },
    }


def compute_context_for(bundle: dict, query_paths: list[str]) -> dict:
    """Return path-scoped guidelines, specs, wiki pages, and past solutions matching query_paths."""
    norms = [p.replace("\\", "/").lstrip("./") for p in query_paths if p.strip()]
    solutions: list[dict] = []
    docs_matched: list[dict] = []
    inactive = task_context.excluded(bundle)
    for rel, doc in sorted(bundle["docs"].items(), key=lambda pair: (pair[1]["meta"].get("status") != "stable", pair[0])):
        if rel in inactive:
            continue
        meta = doc["meta"]
        dtype = meta.get("type") or "unknown"
        applies_to = meta.get("x-sdlc-applies-to") or []
        if isinstance(applies_to, str):
            applies_to = [applies_to]
        sources = [
            (s.get("path") if isinstance(s, dict) else s)
            for s in (meta.get("sources") or [])
        ]
        files_to_touch = meta.get("x-sdlc-files-to-touch") or []

        matched_reasons: list[str] = []
        matched_paths: set[str] = set()
        for q in norms:
            for pat in applies_to:
                if isinstance(pat, str) and _glob_match(q, pat):
                    matched_reasons.append(f"applies-to:{pat}")
                    matched_paths.add(q)
            for linked in list(sources) + list(files_to_touch):
                if isinstance(linked, str) and linked and (q == linked or _glob_match(q, linked)):
                    matched_reasons.append(f"linked:{linked}")
                    matched_paths.add(q)
        if not matched_paths:
            continue
        item = {
            "path": rel,
            "type": dtype,
            "title": meta.get("title", rel),
            "status": meta.get("status", "draft"),
            "description": meta.get("description", ""),
            "matched_paths": sorted(matched_paths),
            "reasons": sorted(set(matched_reasons)),
        }
        if dtype == "solution" or rel.startswith("docs/solutions/"):
            solutions.append(item)
        else:
            docs_matched.append(item)
    return {
        "query_paths": norms,
        "solutions": solutions,
        "docs": docs_matched,
        "next_commands": [
            f"python3 .agents/skills/project-memory/scripts/work_graph.py impact {shlex.quote(q)} --compact"
            for q in norms if not any(q in item["matched_paths"] for item in solutions + docs_matched)
        ],
    }


def _trim_to_tokens(text: str, token_budget: int) -> str:
    char_limit = max(200, token_budget * 4)
    if len(text) <= char_limit:
        return text
    return text[:char_limit].rstrip() + "\n... [truncated to fit --budget]"


def _run_sibling_helper(root: Path, rel_script: str, args: list[str], timeout: int = 15) -> str | None:
    script = root / rel_script
    if not script.is_file() or script.is_symlink() or not script.resolve().is_relative_to(root.resolve()):
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def build_task_packet(root: Path, bundle: dict, task_id: str, budget_tokens: int = 2048, owner=None) -> dict:
    """Assemble a self-contained, token-budgeted Fresh-Context Execution Packet for one task."""
    if budget_tokens < 256:
        raise ValueError("--budget must be at least 256 tokens")
    task = bundle["tasks"].get(task_id)
    if task is None:
        # Allow lookup by repo-relative path
        for t in bundle["tasks"].values():
            if t["path"] == task_id:
                task = t
                break
    if task is None:
        raise ValueError(f"task not found: {task_id}")
    if task["status"] in {"outline", "draft", "withdrawn", "blocked"}:
        raise ValueError(f"task {task['id']} is {task['status']}. Inspect its source or use status before execution.")
    reasons = delivery.unresolved(task, bundle)
    if reasons:
        raise ValueError("Resolve " + ", ".join(reasons) + " before issuing a packet")
    delivery.check_reservation(task, load_claims(root), owner)
    doc = bundle["docs"][task["path"]]
    section = bundle.get("task_sections", {}).get(task["id"])
    body = (section["body"] if section else doc["body"]).strip()

    upstream_excerpts, ui = task_context.upstream(bundle, task)
    inactive = task_context.excluded(bundle)
    # Path-scoped guides, Tier 1 wiki pages, and Tier 2 past solutions
    ctx_for = compute_context_for(bundle, task["files_to_touch"]) if task["files_to_touch"] else {
        "query_paths": [], "solutions": [], "docs": [],
    }
    wiki_paths: list[str] = []
    for d in ctx_for["docs"]:
        if d["type"] == "wiki" and d["path"] not in wiki_paths:
            wiki_paths.append(d["path"])
    for upd in (task.get("updates") or []):
        if upd not in inactive and upd in bundle["docs"] and str(bundle["docs"][upd]["meta"].get("type") or "") == "wiki" and upd not in wiki_paths:
            wiki_paths.append(upd)
    wiki_excerpts = []
    for wp in wiki_paths[:4]:
        wdoc = bundle["docs"][wp]
        wmeta = wdoc["meta"]
        wiki_excerpts.append({
            "path": wp,
            "title": str(wmeta.get("title") or wp),
            "status": str(wmeta.get("status") or "draft"),
            "answers": str(wmeta.get("x-sdlc-answers") or ""),
            "excerpt": _trim_to_tokens(wdoc["body"].strip(), 180),
        })

    solution_excerpts = []
    for sol in ctx_for["solutions"][:5]:
        sbody = bundle["docs"][sol["path"]]["body"].strip()
        solution_excerpts.append({
            "path": sol["path"],
            "title": sol["title"],
            "excerpt": _trim_to_tokens(sbody, 150),
        })

    memory_summary, confirmed_lessons = task_context.guidance(root, bundle, task)

    # Optional focused repo map from scan_repo.py (if installed)
    repo_map_text = None
    existing_touch = [f for f in task["files_to_touch"] if (root / f).is_file()]
    if existing_touch:
        map_budget = max(256, min(900, budget_tokens // 3))
        repo_map_text = _run_sibling_helper(
            root,
            ".agents/skills/onboard-codebase/scripts/scan_repo.py",
            ["map", "--focus", *existing_touch[:6], "--budget", str(map_budget), "--root", str(root)],
        )

    pinned_context = [p for p in load_pinned_session_context(root) if p not in inactive]
    path_scoped = [d for d in ctx_for["docs"] if d["path"] != task["path"]]
    read_first: list[str] = []
    for item in (
        pinned_context
        + list(task.get("read_first") or [])
        + [u["path"] for u in upstream_excerpts]
        + [w["path"] for w in wiki_excerpts]
        + [d["path"] for d in path_scoped[:10]]
    ):
        if item and item not in inactive and item not in read_first:
            read_first.append(item)

    verify_cmds: list[str] = list(task.get("verify") or [])
    agents_md = root / "AGENTS.md"
    if not verify_cmds and agents_md.is_file() and not agents_md.is_symlink():
        agents_txt = agents_md.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"^\s*-\s*\*\*(Test|Lint|Typecheck|Build):\*\*\s*`([^`]+)`", agents_txt, re.M):
            cmd_val = m.group(2).strip()
            if cmd_val and cmd_val != "(unknown)":
                verify_cmds.append(f"{m.group(1)}: `{cmd_val}`")

    landmines: list[str] = list(task.get("landmines") or [])
    for sol in solution_excerpts:
        landmines.append(f"{sol['title']} ({sol['path']})")
    if existing_touch and not repo_map_text:
        landmines.append("Code map unavailable. Inspect files and callers before editing.")
    return {
        "task": {
            "id": task["id"],
            "path": task["path"],
            "title": task["title"],
            "priority": task["priority"],
            "track": task["track"],
            "kind": task["kind"],
            "status": task["status"],
            "phase": task.get("phase", ""),
            "qa_required": bool(task.get("qa_required")),
            "blocked_by_decisions": task.get("blocked_by_decisions", []),
            "work": task["work"],
            "depends_on": task["depends_on"],
            "covers": task["covers"],
            "threats": task.get("threats", []),
            "files_to_touch": task["files_to_touch"],
            "key_links": task["key_links"],
            "updates": task["updates"],
            "body": body,
        },
        "read_first": read_first,
        "pinned_session_context": pinned_context,
        "verify": verify_cmds,
        "landmines": landmines,
        "upstream_specs": upstream_excerpts,
        "ui_guidance": ui,
        "proof_targets": bundle["proof_targets"].get(task["id"], []),
        "selection_omissions": {k: n for k, n in {
            "wiki_candidates": len(wiki_paths) - len(wiki_excerpts),
            "solution_candidates": len(ctx_for["solutions"]) - len(solution_excerpts),
            "upstream_matches": sum(item["more_matches"] for item in upstream_excerpts),
            "map_focus_files": max(0, len(existing_touch) - 6),
        }.items() if n},
        "matching_wiki": wiki_excerpts,
        "path_scoped_docs": path_scoped,
        "matching_solutions": solution_excerpts,
        "confirmed_lessons": confirmed_lessons,
        "repo_map": repo_map_text,
        "memory": memory_summary,
        "budget_tokens": budget_tokens,
    }


def render_packet_markdown(packet: dict) -> str:
    t = packet["task"]
    lines = [
        f"# Fresh-Context Task Packet: {t['id']} — {t['title']}",
        "",
        f"- **Path:** `{t['path']}`",
        f"- **Track / Kind / Priority / Status:** `{t['track']}` / `{t['kind']}` / `{t['priority']}` / `{t['status']}`",
        f"- **Work ID:** `{t['work'] or 'unassigned'}`",
        f"- **Files to touch:** {', '.join(f'`{f}`' for f in t['files_to_touch']) or '(none listed)'}",
    ]
    if t["key_links"]:
        lines.append(f"- **Key wiring links:** {', '.join(f'`{k}`' for k in t['key_links'])}")
    if t.get("phase"):
        lines.append(f"- **Phase:** `{t['phase']}`")
    if t.get("qa_required"):
        lines.append("- **QA gate required:** `true`")
    if t.get("blocked_by_decisions"):
        lines.append(f"- **Blocked by decisions:** {', '.join(f'`{d}`' for d in t['blocked_by_decisions'])}")
    if t["updates"]:
        lines.append(f"- **Delta targets to sync (`x-sdlc-updates`):** {', '.join(f'`{u}`' for u in t['updates'])}")

    lines.extend(["", "## Read first"])
    if packet.get("read_first"):
        lines.extend(f"- `{p}`" for p in packet["read_first"])
    else:
        lines.append("- (no linked upstream docs or path-scoped guides)")

    lines.extend(["", "## Verify"])
    if packet.get("verify"):
        lines.extend(f"- {v}" for v in packet["verify"])
    else:
        lines.append("- Run the repository test/lint/typecheck commands in `AGENTS.md`.")

    lines.extend(["", "## Landmines"])
    if packet.get("landmines"):
        lines.extend(f"- {lm}" for lm in packet["landmines"])
    else:
        lines.append("- (none recorded)")

    lines.extend(["", "## Task specification", "", t["body"]])

    if packet["ui_guidance"]:
        lines.extend(["", "## Approved interface references", json.dumps(packet["ui_guidance"], ensure_ascii=False)])
    if packet["proof_targets"]:
        lines.append("Verification targets: " + ", ".join(packet["proof_targets"]))
    if packet["upstream_specs"]:
        lines.extend(["", "## Upstream requirements & specs"])
        for u in packet["upstream_specs"]:
            lines.append(f"- `{u['path']}` ({u['status']}): {u['title']}")
            if u["more_matches"]:
                lines.append(f"  - {u['more_matches']} more matches in the source.")
            for ml in u["matched_lines"]:
                lines.append(f"  - {ml}")

    if packet.get("matching_wiki"):
        lines.extend(["", "## Tier 1 — Curated wiki & business rules (`docs/wiki/`)"])
        for w in packet["matching_wiki"]:
            ans = f" — *{w['answers']}*" if w.get("answers") else ""
            lines.extend([f"### {w['title']} (`{w['path']}`, {w['status']}){ans}", "", w["excerpt"], ""])

    if packet["path_scoped_docs"]:
        lines.extend(["", "## Path-scoped guidelines & docs"])
        for d in packet["path_scoped_docs"]:
            lines.append(f"- `{d['path']}` [{d['type']}]: {d['title']} ({', '.join(d['reasons'])})")

    if packet["matching_solutions"] or packet.get("confirmed_lessons"):
        lines.extend(["", "## Tier 2 — Confirmed solutions & repo lessons"])
        for s in packet["matching_solutions"]:
            lines.extend([f"### {s['title']} (`{s['path']}`)", "", s["excerpt"], ""])
        for les in packet.get("confirmed_lessons") or []:
            lines.append(f"- **Lesson `{les['topic']}`** (confirmed: {les['confirmations']} works): {les['summary']}")

    if packet["repo_map"]:
        lines.extend(["", "## Focused codebase map", "", "```text", packet["repo_map"], "```"])

    if packet["memory"]:
        mem = packet["memory"]
        lines.extend(["", "## Tier 3 — Active project memory"])
        for key in ("active_decisions", "open_issues", "checkpoint", "task_records", "stale_evidence", "project_counts"):
            if mem.get(key):
                lines.append(f"- {key}: {json.dumps(mem[key], ensure_ascii=False)}")
    lines.extend(["", "Context usage " + json.dumps(packet["context_usage"])])
    return "\n".join(lines) + "\n"


def compute_status(root: Path, bundle: dict) -> dict:
    """Unified 'Where Am I & What's Next?' cockpit view across Git, OKF docs, claims, and tasks."""
    claims = load_claims(root)
    nxt = compute_next(bundle, claims=claims)
    dirty = sorted(git_dirty_paths(root))

    branch = ""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "--no-optional-locks", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
        if proc.returncode == 0:
            branch = proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        branch = ""

    severe_bug_count = len({rid for ids in bundle["severe_bugs"].values() for rid in ids})
    blocker_count = len({rid for ids in bundle["blocked_by"].values() for rid in ids})
    in_flight_count = sum(len(v) for v in nxt["in_flight"].values())
    done_count = sum(1 for t in bundle["tasks"].values() if t["status"] == "done")
    withdrawn_count = sum(1 for t in bundle["tasks"].values() if t["status"] == "withdrawn")
    active_task_count = len(bundle["tasks"]) - withdrawn_count
    cov = compute_coverage(bundle, root)

    action = compute_dispatch(root, bundle)
    recommendation = action["summary"]

    inactive = task_context.excluded(bundle)
    pinned_context = [p for p in load_pinned_session_context(root) if p not in inactive]
    in_flight_tasks = [
        {
            "id": tid,
            "status": t["status"],
            "track": t["track"],
            "files": list(t["files_to_touch"][:3]),
        }
        for tid, t in sorted(
            bundle["tasks"].items(),
            key=lambda kv: (PRIORITY_RANK.get(kv[1]["priority"], 1), kv[0]),
        )
        if t["status"] in IN_FLIGHT
    ][:5]
    open_decision_ids = sorted((bundle.get("open_decisions") or {}).keys())[:8]
    latest_checkpoint = None
    mem_recs = bundle["memory_records"]
    checkpoints = [
        r for r in mem_recs
        if (r.get("data") or {}).get("kind") == "checkpoint"
    ]
    if checkpoints:
        latest_cp = max(checkpoints, key=lambda r: r.get("at", ""))
        cp_data = latest_cp.get("data") or {}
        latest_checkpoint = {
            "at": latest_cp.get("at", ""),
            "status": str(cp_data.get("status") or ""),
            "next_step": str(cp_data.get("next_step") or cp_data.get("summary") or ""),
        }
    return {
        "branch": branch or "(non-git)",
        "memory_errors": bundle["memory_errors"],
        "decision_conflicts": bundle["decision_conflicts"],
        "dirty_files_count": len(dirty),
        "docs_count": len(bundle["docs"]),
        "tasks_total": len(bundle["tasks"]),
        "tasks_done": done_count,
        "tasks_withdrawn": withdrawn_count,
        "tasks_in_flight": in_flight_count,
        "tasks_ready": len(nxt["ready"]),
        "requirements_total": cov["total_items"],
        "requirements_covered": cov["covered"],
        "requirements_tested": cov["tested"],
        "must_untested": len(cov["must_untested"]),
        "validation_errors": len(bundle["errors"]),
        "validation_warnings": len(bundle["warnings"]),
        "stale_docs": len(bundle["stale_docs"]),
        "stale_sources": len(bundle["stale_sources"]),
        "open_severe_bugs": severe_bug_count,
        "open_blockers": blocker_count,
        "pinned_session_context": pinned_context,
        "in_flight_tasks": in_flight_tasks,
        "open_decisions": open_decision_ids,
        "latest_checkpoint": latest_checkpoint,
        "active_claims": list(claims.values()),
        "top_ready": nxt["recommended"][:3],
        "recommended_next_action": recommendation,
        "artifact_plan": bundle["artifact_plan"],
        **(
            {
                "by_phase": {
                    ph: {
                        "total": sum(1 for t in bundle["tasks"].values() if (t.get("phase") or "(unassigned)") == ph and t["status"] != "withdrawn"),
                        "done": sum(1 for t in bundle["tasks"].values() if (t.get("phase") or "(unassigned)") == ph and t["status"] == "done"),
                        "in_flight": sum(1 for t in bundle["tasks"].values() if (t.get("phase") or "(unassigned)") == ph and t["status"] in IN_FLIGHT),
                        "ready": sum(1 for t in bundle["tasks"].values() if (t.get("phase") or "(unassigned)") == ph and t["status"] == "ready"),
                    }
                    for ph in sorted({t.get("phase") or "(unassigned)" for t in bundle["tasks"].values() if t["status"] != "withdrawn"})
                }
            }
            if any(t.get("phase") for t in bundle["tasks"].values())
            else {}
        ),
    }


def render_status_text(st: dict) -> str:
    lines = [
        f"Branch: {st['branch']} | Dirty files: {st['dirty_files_count']}",
        f"Docs: {st['docs_count']} | Tasks: {st['tasks_done']}/{st['tasks_total']} done, {st['tasks_in_flight']} in-flight, {st['tasks_ready']} ready",
        f"Coverage: {st['requirements_covered']}/{st['requirements_total']} traced to tasks, {st['requirements_tested']}/{st['requirements_total']} named in tests, {st['must_untested']} Must untested",
        f"Health: {st['validation_errors']} error(s), {st['validation_warnings']} warning(s), {st['stale_docs']} stale doc(s), {st['stale_sources']} stale source(s), {st['open_severe_bugs']} S1/S2 bug(s), {st['open_blockers']} blocker(s)",
    ]
    if st.get("by_phase"):
        parts = [f"{ph}: {v['done']}/{v['total']} done" for ph, v in st["by_phase"].items()]
        lines.append("Phases: " + " | ".join(parts))
    if st.get("pinned_session_context"):
        lines.append("Pinned context: " + ", ".join(st["pinned_session_context"]))
    if st["active_claims"]:
        claim_str = ", ".join(f"{c['task_id']} ({c['owner']})" for c in st["active_claims"][:5])
        lines.append(f"Active claims: {claim_str}")
    if st["top_ready"]:
        lines.append("Top ready tasks:")
        for t in st["top_ready"]:
            flag = " [split?]" if t["split_recommended"] else ""
            lines.append(f"  - {t['id']} [{t['priority']}] ({t['track']}, unblocks {t['unblocks_count']}): {t['title']}{flag}")
    lines.append(f"Next: {st['recommended_next_action']}")
    return "\n".join(lines) + "\n"


def render_status_brief(st: dict, max_chars: int = 1450) -> str:
    """Compact priority-tiered plain-text session-boot / post-compaction brief for hooks (< 400 tokens)."""
    header = [
        f"[ai-sdlc session brief] branch={st['branch']} dirty={st['dirty_files_count']} "
        f"tasks={st['tasks_done']}/{st['tasks_total']} done ({st['tasks_in_flight']} in-flight, {st['tasks_ready']} ready)",
        f"gates: errors={st['validation_errors']} warnings={st['validation_warnings']} "
        f"stale={st['stale_docs']}+{st['stale_sources']} S1/S2={st['open_severe_bugs']} blockers={st['open_blockers']}",
    ]
    optional: list[str] = []
    if st.get("pinned_session_context"):
        optional.append("read_first: " + ", ".join(st["pinned_session_context"][:5]))
    if st.get("in_flight_tasks"):
        parts = []
        for item in st["in_flight_tasks"][:3]:
            files_part = f"({','.join(item['files'][:2])})" if item.get("files") else ""
            parts.append(f"{item['id']}[{item['status']}]{files_part}")
        optional.append("in_flight: " + ", ".join(parts))
    if st.get("open_decisions"):
        optional.append("open_decisions: " + ", ".join(st["open_decisions"][:5]))
    cp = st.get("latest_checkpoint")
    if isinstance(cp, dict) and cp.get("next_step"):
        cp_status = f"[{cp['status']}] " if cp.get("status") else ""
        cp_next = " ".join(str(cp["next_step"]).split())[:140]
        optional.append(f"checkpoint: {cp_status}{cp_next}")
    if st.get("active_claims"):
        claims = ", ".join(f"{c['task_id']}({c['owner']})" for c in st["active_claims"][:3])
        optional.append(f"active_claims: {claims}")
    if st.get("top_ready"):
        top = st["top_ready"][0]
        optional.append(f"top_ready: {top['id']} [{top['priority']}] {top['title'][:80]}")

    next_line = f"next: {str(st['recommended_next_action'])[:180]}"
    lines = list(header)
    reserved = len(next_line) + 2
    used = sum(len(ln) + 1 for ln in lines)
    for ln in optional:
        if used + len(ln) + 1 + reserved <= max_chars:
            lines.append(ln)
            used += len(ln) + 1
    lines.append(next_line)
    out = "\n".join(lines) + "\n"
    if len(out) > max_chars:
        out = out[: max_chars - 1].rstrip() + "\n"
    return out


CORE_CONTEXT_FILES = (
    "glossary.md",
    "systems-of-record.md",
    "definition-of-done.md",
    "decision-rights.md",
    "environments.md",
)
CONTEXT_PLACEHOLDER_RE = re.compile(r"(?:\(none yet\)|\(unknown\)|\bYYYY-MM-DD\b)")


def _dispatch_profile_for_task(task: dict) -> tuple[str, str]:
    kind = str(task.get("kind") or "dev").lower()
    if kind in {"qa", "gate", "verify"}:
        return ("verifier", "ready-to-merge")
    if kind in {"design", "spec", "plan"}:
        return ("planner", "write-design")
    if kind in {"release", "ops"}:
        return ("releaser", "plan-rollback")
    return ("implementer", "implement-change")


def _dispatch_context_state(root: Path) -> tuple[list[str], list[str]]:
    missing: list[str] = []
    placeholders: list[str] = []
    ctx_dir = root / "context"
    for name in CORE_CONTEXT_FILES:
        fp = ctx_dir / name
        if not fp.is_file() or fp.is_symlink():
            missing.append(f"context/{name}")
            continue
        text = fp.read_text(encoding="utf-8", errors="ignore")
        if CONTEXT_PLACEHOLDER_RE.search(text):
            placeholders.append(f"context/{name}")
    return missing, placeholders


def _dispatch_code_state(root: Path) -> str:
    """Use the scanner next to this installation, never infer emptiness from a failed probe."""
    catalog = Path(__file__).resolve().parents[2]
    rel = "onboard-codebase/scripts/scan_repo.py"
    try:
        raw = _run_sibling_helper(catalog, rel, ["probe", "--root", str(root)])
        result = json.loads(raw or "{}")
    except (OSError, RuntimeError, ValueError):
        return "uncertain"
    if isinstance(result, dict) and result.get("state") in ("existing", "empty"):
        return result["state"]
    return "uncertain"


def _review_rounds_by_task(records: list[dict]) -> dict[str, int]:
    """Count consecutive changes_requested review rounds per task since last approved/ready review."""
    rounds: dict[str, int] = {}
    for rec in sorted(records, key=lambda r: r.get("at", "")):
        rdata = rec.get("data") or {}
        if rdata.get("kind") != "review":
            continue
        rtask = rdata.get("task")
        rverdict = rdata.get("verdict")
        if not rtask or not rverdict:
            continue
        if rverdict in {"approved", "ready"}:
            rounds[rtask] = 0
        elif rverdict == "changes_requested":
            rounds[rtask] = rounds.get(rtask, 0) + 1
    return rounds


def _select_parallel_batch(recommended: list[dict], tasks_map: dict[str, dict], max_parallel: int) -> list[dict]:
    """Select up to max_parallel mutually compatible ready tasks (distinct tracks, disjoint non-empty files)."""
    if not recommended or max_parallel < 1:
        return []
    batch: list[dict] = []
    used_tracks: set[str] = set()
    used_files: set[str] = set()
    for cand in recommended:
        tid = cand["id"]
        files = set(tasks_map.get(tid, {}).get("files_to_touch") or [])
        if not batch:
            batch.append(cand)
            used_tracks.add(cand["track"])
            used_files.update(files)
            # Tasks with unspecified files_to_touch are never batched concurrently with other tasks.
            if not files or max_parallel == 1:
                break
            continue
        if not files:
            continue
        if cand["track"] in used_tracks:
            continue
        if used_files & files:
            continue
        batch.append(cand)
        used_tracks.add(cand["track"])
        used_files.update(files)
        if len(batch) >= max_parallel:
            break
    return batch


def _task_dispatch_entry(task: dict, profile: str, skill: str, owner: str | None = None,
                         review_rounds: int = 0, fresh_session: bool = True) -> dict:
    tid = task["id"]
    claim_owner = owner or f"worker-{tid.lower()}"
    return {
        "id": tid,
        "title": task["title"],
        "status": task["status"],
        "kind": task["kind"],
        "track": task["track"],
        "priority": task["priority"],
        "phase": task.get("phase") or None,
        "path": task["path"],
        "agent_profile": profile,
        "recommended_skill": skill,
        "fresh_session_required": fresh_session,
        "review_rounds": review_rounds,
        "packet_command": f"python3 .agents/skills/project-memory/scripts/work_graph.py packet {tid} --compact --owner {shlex.quote(claim_owner)}",
        "preflight_command": f"python3 .agents/skills/project-memory/scripts/work_graph.py preflight {shlex.quote(tid)} --compact",
        "claim_command": f"python3 .agents/skills/project-memory/scripts/work_graph.py next --claim --task {tid} --owner {shlex.quote(claim_owner)} --compact",
    }


def unavailable_profiles(root: Path, profiles: set[str]) -> list[str]:
    """Check every intended worker against the installed (possibly accepted local) baseline."""
    manifest = root / ".agents/ai-sdlc-install.json"
    try:
        if manifest.is_symlink() or manifest.parent.is_symlink():
            return sorted(profiles)
        inventory = json.loads(manifest.read_text(encoding="utf-8"))
        if inventory["format"] not in (1, 2) or (inventory["format"] == 2 and inventory["navigation"] is not True):
            return sorted(profiles)
        entries = inventory["files"]
        if not isinstance(entries, list):
            return sorted(profiles)
        digests = {item["installed"]: item["sha256"] for item in entries}
        if len(digests) != len(entries):
            return sorted(profiles)
    except (OSError, KeyError, TypeError, ValueError):
        return sorted(profiles)

    missing = []
    for profile in sorted(profiles):
        rel = f"agents/{profile}.md"
        path = root / rel
        try:
            if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
                missing.append(profile)
                continue
            raw = path.read_bytes()
            content = raw.decode("utf-8")
            fields = ("Mode:", "May edit product code:", "May run commands:", "May use tool kinds:",
                      "Must not:", "Session rules")
            if hashlib.sha256(raw).hexdigest() != digests.get(rel) or not all(k in content for k in fields):
                missing.append(profile)
        except (OSError, UnicodeError):
            missing.append(profile)
    return missing


def compute_dispatch(
    root: Path,
    bundle: dict,
    phase: str | None = None,
    track: str | None = None,
    max_parallel: int = 1,
    owner: str | None = None,
    delegate: bool = False,
) -> dict:
    """Deterministic delivery-driver resolver: next profile, skill, task batch, or human gate."""
    max_parallel = max(1, int(max_parallel))
    tier = bundle.get("tier")
    mem_recs = bundle["memory_records"]
    claims = load_claims(root)
    nxt = compute_next(bundle, track=track, claims=claims, owner=owner)
    review_rounds = _review_rounds_by_task(mem_recs)

    def _in_scope(t: dict) -> bool:
        if phase and (t.get("phase") or "") != phase:
            return False
        if track and t["track"] != track:
            return False
        return True

    scoped_tasks = {tid: t for tid, t in bundle["tasks"].items() if _in_scope(t)}
    active_tasks = {tid: t for tid, t in scoped_tasks.items() if t["status"] != "withdrawn"}

    def _result(
        action: str,
        stage: str,
        summary: str,
        *,
        human_gate: bool = False,
        gate_reason: str = "",
        recommended_skill: str | None = None,
        agent_profile: str | None = None,
        fresh_session_required: bool = False,
        tasks_out: list[dict] | None = None,
        parallel_batch: list[dict] | None = None,
        artifacts: list[str] | None = None,
        blockers: dict | None = None,
        next_commands: list[str] | None = None,
    ) -> dict:
        if delegate and not human_gate:
            required = {agent_profile} if agent_profile else set()
            required.update(t["agent_profile"] for t in (tasks_out or []) + (parallel_batch or []))
            missing = unavailable_profiles(root, required) if required else []
            if missing:
                return _result("human_gate", "govern", "Delegation paused. Missing or unverified profiles: "
                               + ", ".join(missing), human_gate=True, blockers={"profiles": missing},
                               gate_reason="Review --plan-update --navigation and any local profile edits. "
                                           "Verify installed rules and host permissions before delegation.")
        out: dict = {
            "action": action,
            "stage": stage,
            "delivery_tier": tier,
            "phase_filter": phase,
            "track_filter": track,
            "human_gate": human_gate,
            "gate_reason": gate_reason or None,
            "recommended_skill": recommended_skill,
            "agent_profile": agent_profile,
            "fresh_session_required": fresh_session_required,
            "summary": summary,
            "tasks": tasks_out or [],
            "parallel_safe_batch": parallel_batch or [],
            "artifacts": artifacts or [],
            "next_commands": next_commands or [],
            "stop_conditions": [
                "Stop at every human_gate=true step; never invent approvals, stack choices, or D-* decisions.",
                "Never edit a diff from reviewer or weaken/skip failing tests from verifier.",
                "Cap loops at 2 changes_requested review rounds or 3 failed fix retries -> mark blocked and escalate.",
            ],
        }
        if blockers:
            out["blockers"] = blockers
        return out

    # Only the linked, actionable QA task can repair a pending QA validation finding.
    if bundle["errors"] and not any(tid in bundle["qa_repairs"] and t["status"] in IN_FLIGHT | {"ready"}
                                    for tid, t in active_tasks.items()):
        return _result(
            "fix_validation",
            "govern",
            f"Fix {len(bundle['errors'])} OKF/work-graph validation error(s) before dispatching work.",
            recommended_skill="pack-doctor",
            agent_profile="explore",
            artifacts=bundle["errors"][:5],
            next_commands=["python3 .agents/skills/project-memory/scripts/work_graph.py validate --compact"],
        )

    if bundle["decision_conflicts"]:
        return _result("human_gate", "govern", "Reconcile conflicting decisions: " + ", ".join(bundle["decision_conflicts"]),
                       human_gate=True, gate_reason="Record the owner decision with explicit supersedes links.",
                       blockers={"decision_conflicts": bundle["decision_conflicts"]})
    def uncertain_repository() -> dict:
        return _result("human_gate", "bootstrap", "Repository probe incomplete. Inspect the target read-only before setup.",
                       human_gate=True, gate_reason="Confirm the project scope and inspect any missing scanner or scan limit.",
                       blockers={"repository": "uncertain"})

    # 2. Bootstrap check when no tasks exist yet and context/ is blank or uncertified.
    missing_ctx, placeholder_ctx = _dispatch_context_state(root)
    prds = [d for rel, d in sorted(bundle["docs"].items()) if d["meta"].get("type") == "prd"]
    specs = [
        d for rel, d in sorted(bundle["docs"].items())
        if d["meta"].get("type") in delivery.UPSTREAM - {"prd"}
    ]
    if not bundle["tasks"] and (not bundle["docs"] or ((missing_ctx or placeholder_ctx) and not prds and not specs)):
        state = _dispatch_code_state(root)
        if state == "uncertain":
            return uncertain_repository()
        if state == "existing":
            return _result(
                "run_skill",
                "bootstrap",
                "Existing codebase detected with blank or uncertified context — run `onboard-codebase` (read-only), then `setup-context`.",
                recommended_skill="onboard-codebase",
                agent_profile="explore",
                artifacts=missing_ctx or placeholder_ctx,
            )
        has_brief = any("discovery" in artifacts.roles_for(doc)
                        and doc["meta"].get("status") not in {"withdrawn", "archived", "deprecated"}
                        for doc in bundle["docs"].values())
        if not has_brief and not tier:
            return _result(
                "run_skill",
                "bootstrap",
                "Greenfield repo with blank context — run `shape-idea` (one question at a time), then `setup-context`.",
                recommended_skill="shape-idea",
                agent_profile="shaper",
                artifacts=missing_ctx or placeholder_ctx,
            )
        return _result(
            "run_skill",
            "bootstrap",
            "Context templates still contain placeholders — run `setup-context` to certify real project facts.",
            recommended_skill="setup-context",
            agent_profile="planner",
            artifacts=placeholder_ctx or missing_ctx,
        )

    # 3. Hard stop: review loop limit (>=2 consecutive changes_requested reviews) on any active scoped task.
    loop_capped = [
        t for tid, t in sorted(active_tasks.items())
        if t["status"] not in {"done", "withdrawn"} and review_rounds.get(tid, 0) >= 2
    ]
    if loop_capped:
        entries = [
            _task_dispatch_entry(t, "coordinator", "handoff", owner=owner, review_rounds=review_rounds.get(t["id"], 0), fresh_session=False)
            for t in loop_capped
        ]
        ids_str = ", ".join(f"{t['id']} ({review_rounds[t['id']]} rounds)" for t in loop_capped)
        return _result(
            "escalate",
            "deliver",
            f"Review loop limit reached for {ids_str} — mark blocked and escalate to the human owner.",
            human_gate=True,
            gate_reason="2+ consecutive changes_requested review rounds require root-cause options and explicit human reopen.",
            recommended_skill="handoff",
            agent_profile="coordinator",
            tasks_out=entries,
            next_commands=[
                f"python3 .agents/skills/project-memory/scripts/work_graph.py mark {loop_capped[0]['id']} --status blocked --compact",
            ],
        )

    # 4. Open S1/S2 severe bugs must be fixed and verified before shipping or advancing new slices.
    severe_ids = bundle["severe_ids"]
    if severe_ids:
        return _result(
            "fix_blocker",
            "deliver",
            f"Resolve and verify {len(severe_ids)} open S1/S2 bug(s) before advancing delivery: {', '.join(severe_ids[:5])}.",
            recommended_skill="debug",
            agent_profile="implementer",
            fresh_session_required=True,
            blockers={"open_severe_bugs": severe_ids},
            next_commands=["python3 .agents/skills/project-memory/scripts/memory.py log --kind bugs --open-only --compact"],
        )

    if (phase or track) and not active_tasks:
        return _result("scope_empty", "plan", "No active tasks match this scope. Check the phase or track.")
    report = bundle["artifact_plan"]
    release_scope = bool(active_tasks) and not (phase or track) and all(
        t["status"] == "done" for t in active_tasks.values())
    pending = artifacts.blockers(report, release_scope, active_tasks if active_tasks else None)
    if pending and (not any(t["id"] in active_tasks for t in nxt["recommended"]) or
                    any(t["status"] in IN_FLIGHT and tid in bundle["artifact_blocks"]
                        for tid, t in active_tasks.items())):
        row = pending[0]
        missing = report["missing_skills"]
        review = row["state"] in {"review", "stale"} or bool(missing)
        producer = ("verifier" if row["skill"] == "verify-mockup" else
                    "reviewer" if row["skill"] == "review-mockup" else
                    "shaper" if row["role"] in {"discovery", "prd", "requirements"} else
                    "releaser" if row["phase"] == "release" else "planner")
        message = ("Install required capabilities: " + ", ".join(missing) if missing else
                   f"{row['work']} {row['role']} ({row['state']}). {row['reason']}")
        return _result("human_gate" if review else "run_skill", "govern" if missing else row["phase"],
                       message, human_gate=review, gate_reason=message if review else "",
                       recommended_skill=None if missing else row["skill"],
                       agent_profile="coordinator" if review else producer,
                       artifacts=row["paths"], blockers={"artifact_roles": [r["role"] for r in pending]},
                       next_commands=["python3 .agents/skills/project-memory/scripts/work_graph.py artifacts --compact"])
    # 5. Pre-task lifecycle gates (no active tasks yet in scope).
    if not active_tasks:
        unapproved_prds = [d for d in prds if d["meta"].get("status") not in {"archived", "withdrawn", "deprecated"} and not delivery.approved(d)]
        unapproved_specs = [d for d in specs if not report["managed"] and d["meta"].get("status") not in {"archived", "withdrawn", "deprecated"} and not delivery.approved(d)]
        if not prds and not specs and not report["managed"]:
            return _result(
                "run_skill",
                "shape",
                "No PRD or task specs found — run `write-prd` (or `shape-work` for a single-behavior tool).",
                recommended_skill="write-prd",
                agent_profile="shaper",
            )
        if unapproved_prds:
            return _result(
                "human_gate",
                "shape",
                f"PRD awaiting human approval before shaping requirements/design/tasks: {', '.join(d['path'] for d in unapproved_prds)}.",
                human_gate=True,
                gate_reason="Owner/PM must approve PRD problem, non-goals, and success checks (flip to status: stable with verified entry and approval-home row).",
                recommended_skill="write-prd",
                agent_profile="shaper",
                artifacts=[d["path"] for d in unapproved_prds],
            )
        if unapproved_specs:
            return _result(
                "human_gate",
                "design",
                f"Design/spec artifact(s) awaiting human approval before task breakdown: {', '.join(d['path'] for d in unapproved_specs[:5])}.",
                human_gate=True,
                gate_reason="Owner/architect must approve design/requirements/data direction (flip to status: stable with verified entry and approval-home row).",
                recommended_skill="write-design",
                agent_profile="planner",
                artifacts=[d["path"] for d in unapproved_specs],
            )
        if tier in {"M", "L"} and not specs and not report["managed"]:
            return _result(
                "run_skill",
                "design",
                f"PRD is approved (Tier {tier}) with no design/requirements artifacts yet — run `write-design` (plus `write-requirements`/`write-data-model` as needed).",
                recommended_skill="write-design",
                agent_profile="planner",
            )
        if report["managed"] and "new" in report["profile"]:
            state = _dispatch_code_state(root)
            if state == "uncertain":
                return uncertain_repository()
            if state == "empty":
                return _result("run_skill", "plan", "Confirm the stack, then scaffold the approved project.",
                               recommended_skill="start-project", agent_profile="implementer")
        plan_skill = "shape-work" if tier == "S" else "write-dev-tasks"
        return _result(
            "run_skill",
            "plan",
            f"Upstream specs are approved with no active tasks — run `{plan_skill}` to create ready tasks.",
            recommended_skill=plan_skill,
            agent_profile="planner",
        )

    gaps = {tid: paths for tid, paths in bundle["approval_gaps"].items()
            if tid in active_tasks and active_tasks[tid]["status"] not in {"outline", "draft", "blocked"}}
    if (gaps and not any(c["id"] in active_tasks for c in nxt["recommended"])) or any(
            active_tasks[tid]["status"] in IN_FLIGHT for tid in gaps):
        paths = sorted({path for items in gaps.values() for path in items})
        return _result("human_gate", "design", "Approval missing or stale for " + ", ".join(paths[:5]),
                       human_gate=True, gate_reason="Confirm the linked artifacts and exact approval digests.",
                       artifacts=paths, blockers={"approvals": gaps})
    for tid, task in active_tasks.items():
        if task["status"] not in IN_FLIGHT:
            continue
        if delivery.unresolved(task, bundle):
            return _result("human_gate", "deliver", f"Resolve outstanding prerequisites for {tid}.",
                           human_gate=True, gate_reason="Confirm prerequisites before resuming work.")
        try:
            delivery.check_reservation(task, claims, owner)
        except ValueError as exc:
            return _result("wait_on_claims", "deliver", f"Wait for {tid}: {exc}",
                           recommended_skill="handoff", agent_profile="coordinator")
    # Helper to sort tasks by priority then id
    def _task_sort_key(t: dict) -> tuple:
        return (PRIORITY_RANK.get(t["priority"], 1), t["id"])

    # 6a. In-review tasks -> dispatch fresh read-only reviewer immediately.
    in_review = sorted((t for t in active_tasks.values() if t["status"] == "in_review"), key=_task_sort_key)
    if in_review:
        entries = [
            _task_dispatch_entry(t, "reviewer", "review-change", owner=owner, review_rounds=review_rounds.get(t["id"], 0), fresh_session=True)
            for t in in_review
        ]
        top = entries[0]
        return _result(
            "review_task",
            "verify",
            f"Review {top['id']} ({top['title']}) in a fresh read-only `reviewer` session (`review-change`).",
            recommended_skill="review-change",
            agent_profile="reviewer",
            fresh_session_required=True,
            tasks_out=entries,
            next_commands=[top["packet_command"]],
        )

    # 6b. Changes-requested tasks -> dispatch implementer to fix findings.
    changes_req = sorted((t for t in active_tasks.values() if t["status"] == "changes_requested"), key=_task_sort_key)
    if changes_req:
        entries = [
            _task_dispatch_entry(t, "implementer", "implement-change", owner=owner, review_rounds=review_rounds.get(t["id"], 0), fresh_session=False)
            for t in changes_req
        ]
        top = entries[0]
        return _result(
            "rework_task",
            "deliver",
            f"Address review findings on {top['id']} ({top['title']}) via `implementer` (round {top['review_rounds'] + 1}/2).",
            recommended_skill="implement-change",
            agent_profile="implementer",
            fresh_session_required=False,
            tasks_out=entries,
            next_commands=[top["packet_command"]],
        )

    # Filter recommended ready tasks by phase if specified
    recommended = [c for c in nxt["recommended"] if c["id"] in active_tasks]
    ready_scoped = [c for c in nxt["ready"] if c["id"] in active_tasks]

    # 6c. In-progress tasks -> continue active task (and surface any non-overlapping parallel-safe ready batch).
    in_progress = sorted((t for t in active_tasks.values() if t["status"] == "in_progress"), key=_task_sort_key)
    if in_progress:
        top_t = in_progress[0]
        prof, skill = _dispatch_profile_for_task(top_t)
        entries = [
            _task_dispatch_entry(t, *_dispatch_profile_for_task(t), owner=owner, review_rounds=review_rounds.get(t["id"], 0), fresh_session=False)
            for t in in_progress
        ]
        extra_slots = max(0, max_parallel - len(in_progress))
        extra_batch = _select_parallel_batch(recommended, bundle["tasks"], extra_slots) if extra_slots > 0 else []
        extra_entries = [
            _task_dispatch_entry(bundle["tasks"][c["id"]], *_dispatch_profile_for_task(bundle["tasks"][c["id"]]), owner=owner, fresh_session=True)
            for c in extra_batch
        ]
        return _result(
            "continue_task",
            "verify" if prof == "verifier" else "deliver",
            f"Continue in-progress task {top_t['id']} ({top_t['title']}) via `{prof}` (`{skill}`).",
            recommended_skill=skill,
            agent_profile=prof,
            fresh_session_required=False,
            tasks_out=entries,
            parallel_batch=extra_entries,
            next_commands=[entries[0]["packet_command"]],
        )

    for tid, paths in bundle.get("pending_handoffs", {}).items():
        if tid in active_tasks and tid not in claims and not delivery.unresolved(active_tasks[tid], bundle):
            return _result("reconcile_task", "deliver", f"Existing edits for {tid}. Check ownership before assigning work.",
                           human_gate=True, gate_reason="Confirm the existing diff and outstanding evidence with its owner.",
                           agent_profile="coordinator", recommended_skill="handoff", artifacts=paths[:20],
                           next_commands=[f"python3 .agents/skills/project-memory/scripts/work_graph.py reconcile {shlex.quote(tid)} --compact"])

    # 7. Ready tasks -> dispatch single task or parallel-safe batch.
    batch_cands = _select_parallel_batch(recommended, bundle["tasks"], max_parallel)
    if batch_cands:
        batch_entries = [
            _task_dispatch_entry(
                bundle["tasks"][c["id"]],
                *_dispatch_profile_for_task(bundle["tasks"][c["id"]]),
                owner=owner,
                review_rounds=review_rounds.get(c["id"], 0),
                fresh_session=True,
            )
            for c in batch_cands
        ]
        lead = batch_entries[0]
        if len(batch_entries) > 1:
            ids_str = ", ".join(e["id"] for e in batch_entries)
            return _result(
                "dispatch_batch",
                "verify" if lead["agent_profile"] == "verifier" else "deliver",
                f"Dispatch {len(batch_entries)} parallel-safe ready tasks (distinct tracks, disjoint files): {ids_str}.",
                recommended_skill=lead["recommended_skill"],
                agent_profile=lead["agent_profile"],
                fresh_session_required=True,
                tasks_out=batch_entries,
                parallel_batch=batch_entries,
                next_commands=[e["preflight_command"] for e in batch_entries] + [e["claim_command"] for e in batch_entries] + [e["packet_command"] for e in batch_entries],
            )
        return _result(
            "dispatch_task",
            "verify" if lead["agent_profile"] == "verifier" else "deliver",
            f"Dispatch next ready task {lead['id']} ({lead['title']}) via `{lead['agent_profile']}` (`{lead['recommended_skill']}`).",
            recommended_skill=lead["recommended_skill"],
            agent_profile=lead["agent_profile"],
            fresh_session_required=True,
            tasks_out=batch_entries,
            parallel_batch=batch_entries,
            next_commands=[lead["preflight_command"], lead["packet_command"]],
        )

    # 8. Blocked by unresolved D-* open decisions.
    dec_blocked = [
        b for b in (nxt.get("blocked_by_open_decisions") or [])
        if b["task"] in active_tasks
    ]
    if dec_blocked:
        all_dids = sorted({d for b in dec_blocked for d in b["decisions"]})
        return _result(
            "human_gate",
            "deliver",
            f"Ready task(s) blocked on unresolved decision(s): {', '.join(all_dids)}.",
            human_gate=True,
            gate_reason="Ask the human owner to decide each open D-* item and record the accepted decision in project memory.",
            recommended_skill="record-decision",
            agent_profile="planner",
            blockers={"blocked_by_open_decisions": dec_blocked},
            next_commands=["python3 .agents/skills/project-memory/scripts/memory.py log --kind decisions --open-only --compact"],
        )

    # 9. Remaining incomplete tasks: blocked, outline/draft, or claimed/waiting.
    incomplete = [t for t in active_tasks.values() if t["status"] != "done"]
    if incomplete:
        blocked_tasks = sorted((t for t in incomplete if t["status"] == "blocked" or bundle["blocked_by"].get(t["id"])), key=_task_sort_key)
        if blocked_tasks:
            entries = [
                _task_dispatch_entry(t, "coordinator", "triage-blockers", owner=owner, fresh_session=False)
                for t in blocked_tasks
            ]
            return _result(
                "escalate",
                "deliver",
                f"{len(blocked_tasks)} task(s) are blocked and require human resolution: {', '.join(t['id'] for t in blocked_tasks[:5])}.",
                human_gate=True,
                gate_reason="Blocked tasks or memory blockers must be resolved or explicitly reopened by the human owner.",
                recommended_skill="triage-blockers",
                agent_profile="coordinator",
                tasks_out=entries,
                blockers={"blocked_by": {t["id"]: bundle["blocked_by"].get(t["id"], []) for t in blocked_tasks if bundle["blocked_by"].get(t["id"])}},
            )
        if ready_scoped:
            return _result(
                "wait_on_claims",
                "deliver",
                f"{len(ready_scoped)} ready task(s) are currently claimed or overlap with in-flight files; wait or release stale claims.",
                recommended_skill="handoff",
                agent_profile="coordinator",
                next_commands=["python3 .agents/skills/project-memory/scripts/work_graph.py status --compact"],
            )
        outline_draft = sorted((t for t in incomplete if t["status"] in {"outline", "draft"}), key=_task_sort_key)
        if outline_draft:
            entries = [
                _task_dispatch_entry(t, "planner", "write-dev-tasks", owner=owner, fresh_session=False)
                for t in outline_draft[:5]
            ]
            return _result(
                "run_skill",
                "plan",
                f"Promote {len(outline_draft)} outline/draft task(s) to `ready` after checking Definition of Ready (`write-dev-tasks`).",
                recommended_skill="write-dev-tasks",
                agent_profile="planner",
                tasks_out=entries,
            )
        return _result(
            "escalate",
            "deliver",
            f"{len(incomplete)} incomplete task(s) cannot run because upstream dependencies are not done.",
            human_gate=True,
            gate_reason="Inspect dependency graph to resolve unmet prerequisites.",
            recommended_skill="triage-blockers",
            agent_profile="coordinator",
            next_commands=["python3 .agents/skills/project-memory/scripts/work_graph.py analyze --compact"],
        )

    pending = {tid: delivery.pending_decisions(t, bundle) for tid, t in active_tasks.items()}
    pending = {tid: ids for tid, ids in pending.items() if ids}
    if pending:
        return _result("human_gate", "govern", "Resolve reopened decisions before release.",
                       human_gate=True, gate_reason="Confirm the current scoped decisions.",
                       blockers={"blocked_by_open_decisions": pending})

    # 10. All active scoped tasks are done -> check coverage, verification, then go-live human gate.
    if phase or track:
        kind = "phase" if phase else "track"
        return _result(kind + "_complete", "deliver", "Scoped tasks complete. Stop here and verify the release separately.")
    cov = compute_coverage(bundle, root)
    missing_must = sorted(set(cov["must_uncovered"]) | set(cov["must_untested"]) | set(cov.get("must_static_only") or []))
    if missing_must:
        return _result(
            "write_tests",
            "verify",
            f"All tracked tasks are `done`, but {len(missing_must)} Must requirement(s) lack behavioral test coverage: {', '.join(missing_must[:8])}.",
            recommended_skill="write-tests",
            agent_profile="implementer",
            fresh_session_required=True,
            artifacts=missing_must,
            next_commands=["python3 .agents/skills/project-memory/scripts/work_graph.py coverage --strict --compact"],
        )

    verification = delivery.verification(root, bundle)
    if not verification["verified"] or verification.get("dirty"):
        return _result(
            "verify_release",
            "verify",
            ("Commit candidate changes and rerun checks." if verification.get("dirty") else verification["reason"]),
            recommended_skill="ready-to-merge",
            agent_profile="verifier",
            fresh_session_required=True,
            next_commands=[
                "python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --compact",
                "python3 .agents/skills/project-memory/scripts/work_graph.py coverage --strict --compact",
            ],
        )

    if tier in {"M", "L"} and any("release:regression" not in verification.get("mapped", {}).get(tid, [])
                                 for tid in active_tasks):
        return _result("verify_release", "verify", "Execute the candidate regression plan and record release:regression evidence.",
                       recommended_skill="build-regression-pack", agent_profile="verifier", fresh_session_required=True)
    if bundle["blocked_by"] or not delivery.release_closeout(root, verification["head"]):
        return _result("fix_validation", "govern", "Release context or strict closeout is incomplete. Check readiness and closeout.",
                       recommended_skill="pack-doctor", agent_profile="verifier",
                       next_commands=["python3 .agents/skills/pack-doctor/scripts/doctor.py readiness --scope release --compact",
                                      "python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --strict --compact"])
    return _result(
        "human_gate",
        "release",
        "All tracked tasks are done and verified — human go-live sign-off required before `cut-release`.",
        human_gate=True,
        gate_reason="Named go-live owner must approve the exact release revision, Ready evidence, and spoken rollback plan per context/decision-rights.md.",
        recommended_skill="cut-release",
        agent_profile="releaser",
        next_commands=["python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --compact"],
    )


def evidence_manifest(root: Path, bundle: dict) -> dict:
    """Summarize an owner-gated candidate. Never transfer records or grant approval."""
    state = memory.snapshot(root)
    records = memory.read_records(root)
    decision = compute_dispatch(root, bundle)
    if (decision["action"], decision["stage"]) != ("human_gate", "release"):
        raise ValueError("Unfiltered dispatch has not reached the release owner: " + decision["summary"])
    if not state["head"] or not state["fingerprint"] or state["dirty"]:
        raise ValueError("A clean, committed candidate is required")
    ids = sorted(r["id"] for r in records)
    if state != memory.snapshot(root) or ids != sorted(r["id"] for r in memory.read_records(root)):
        raise ValueError("Candidate or evidence changed during verification. Retry on a stable checkout.")
    current = [r for r in records if r["snapshot"]["head"] == state["head"]
               and r["basis"].get("snapshot") == state["fingerprint"]]
    return {
        "format": 1, "head": state["head"], "fingerprint": state["fingerprint"],
        "tasks": sorted(tid for tid, task in bundle["tasks"].items() if task["status"] == "done"),
        "environments": sorted({r["data"]["environment"] for r in current if r["data"]["kind"] == "test-run"}),
        "records": sorted(r["id"] for r in current),
        "store_digest": memory.digest(ids),
    }


def render_dispatch_text(d: dict) -> str:
    gate = "YES (STOP FOR HUMAN)" if d["human_gate"] else "no"
    lines = [
        f"Action: {d['action']} | Stage: {d['stage']} | Human gate: {gate}",
        f"Profile: {d['agent_profile'] or 'n/a'} | Skill: {d['recommended_skill'] or 'n/a'} | Fresh session: {'yes' if d['fresh_session_required'] else 'no'}",
        f"Summary: {d['summary']}",
    ]
    if d.get("gate_reason"):
        lines.append(f"Gate reason: {d['gate_reason']}")
    if d.get("parallel_safe_batch"):
        lines.append("Parallel-safe batch:")
        for t in d["parallel_safe_batch"]:
            lines.append(f"  - {t['id']} [{t['priority']}] ({t['track']}, {t['agent_profile']}/{t['recommended_skill']}): {t['title']}")
    elif d.get("tasks"):
        lines.append("Tasks:")
        for t in d["tasks"][:5]:
            lines.append(f"  - {t['id']} [{t['status']}] ({t['agent_profile']}/{t['recommended_skill']}): {t['title']}")
    if d.get("next_commands"):
        lines.append("Next commands:")
        for cmd in d["next_commands"][:4]:
            lines.append(f"  $ {cmd}")
    return "\n".join(lines) + "\n"


def _stem_token(tok: str) -> str:
    """Conservative stdlib suffix normalizer for pure alphabetic words (never mutates IDs)."""
    if not tok.isalpha() or len(tok) < 4:
        return tok
    if len(tok) >= 5 and (tok.endswith("ies") or tok.endswith("ied")):
        return tok[:-3] + "y"
    if len(tok) >= 8 and tok.endswith("ating"):
        return tok[:-5]
    if len(tok) >= 7 and tok.endswith("ation"):
        return tok[:-5]
    if len(tok) >= 7 and tok.endswith("ated"):
        return tok[:-4]
    if len(tok) >= 7 and tok.endswith("ate"):
        return tok[:-3]
    if len(tok) >= 6 and tok.endswith("ing"):
        base = tok[:-3]
        return base[:-1] if len(base) >= 3 and base[-1] == base[-2] else base
    if len(tok) >= 5 and (tok.endswith("ches") or tok.endswith("shes") or tok.endswith("xes") or tok.endswith("zes") or tok.endswith("ses")):
        return tok[:-2]
    if len(tok) >= 5 and tok.endswith("ed"):
        base = tok[:-2]
        return base[:-1] if len(base) >= 3 and base[-1] == base[-2] else base
    if len(tok) >= 4 and tok.endswith("s") and not tok.endswith(("ss", "us", "is")):
        return tok[:-1]
    return tok


def _tokenize_doc_text(value: str) -> list[str]:
    tokens: list[str] = []
    for raw in SEARCH_TOKEN_RE.findall(value or ""):
        low = raw.lower().strip("._-")
        if len(low) >= 2 and low not in SEARCH_STOP_WORDS:
            tokens.append(low)
            stemmed = _stem_token(low)
            if stemmed != low and len(stemmed) >= 3 and stemmed not in SEARCH_STOP_WORDS:
                tokens.append(stemmed)
        split_camel = CAMEL_SPLIT_RE.sub(" ", raw)
        parts = [p.lower() for p in re.split(r"[^A-Za-z0-9]+", split_camel) if p]
        if len(parts) > 1:
            for part in parts:
                if len(part) >= 2 and part not in SEARCH_STOP_WORDS and part != low:
                    tokens.append(part)
                    stemmed = _stem_token(part)
                    if stemmed != part and len(stemmed) >= 3 and stemmed not in SEARCH_STOP_WORDS:
                        tokens.append(stemmed)
    return tokens


def _trigrams(term: str) -> set[str]:
    clean = re.sub(r"[^a-z0-9]", "", term.lower())
    if len(clean) < 3:
        return {clean} if clean else set()
    return {clean[i:i + 3] for i in range(len(clean) - 2)}


def _chunk_markdown_sections(body: str) -> list[tuple[str, str]]:
    """Split Markdown by headings while keeping fenced code blocks intact inside their section."""
    sections: list[tuple[str, list[str]]] = []
    current_heading = ""
    current_lines: list[str] = []
    in_fence = False
    fence_char = ""
    for line in (body or "").splitlines():
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if not in_fence:
                in_fence = True
                fence_char = marker
            elif stripped.startswith(fence_char):
                in_fence = False
                fence_char = ""
            current_lines.append(line)
            continue
        if not in_fence and re.match(r"^ {0,3}#{1,4}\s+\S", line):
            if current_lines or current_heading:
                sections.append((current_heading, current_lines))
            current_heading = stripped
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines or current_heading:
        sections.append((current_heading, current_lines))
    out: list[tuple[str, str]] = []
    for heading, lines in sections:
        text_lines = [ln.rstrip() for ln in lines if ln.strip()]
        joined = "\n".join(text_lines).strip()
        if heading or joined:
            out.append((heading, joined))
    return out


def _extract_section_snippets(body: str, q_set: set[str], q_trigrams: set[str], fuzzy: bool = False) -> tuple[list[str], list[str]]:
    """Return up to 3 heading-aware snippets (preserving code/table context) and matched SDLC IDs."""
    sections = _chunk_markdown_sections(body)
    scored_sections: list[tuple[float, str, str]] = []
    matched_ids: list[str] = []
    for heading, content in sections:
        block = f"{heading}\n{content}".strip() if heading else content
        if not block:
            continue
        if fuzzy:
            btri = set()
            for tok in set(_tokenize_doc_text(block)):
                btri.update(_trigrams(tok))
            overlap = len(q_trigrams & btri) / max(1, len(q_trigrams)) if q_trigrams else 0.0
            hit = overlap >= 0.35
        else:
            ltoks = set(_tokenize_doc_text(block))
            overlap = float(len(ltoks & q_set))
            hit = overlap > 0.0
        if not hit:
            continue
        for id_match in re.findall(r"\b(?:BR|R|SC|D|AC|TASK)-[A-Za-z0-9_-]+\b", block):
            if id_match not in matched_ids:
                matched_ids.append(id_match)
        # Pick the tightest matching lines inside the section while keeping heading context
        content_lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        best_lines = [ln for ln in content_lines if not fuzzy and (set(_tokenize_doc_text(ln)) & q_set)]
        excerpt_body = " | ".join(best_lines[:2]) if best_lines else " ".join(content_lines[:3])
        if heading and excerpt_body:
            snippet = f"[{heading}] {excerpt_body}"
        else:
            snippet = heading or excerpt_body
        scored_sections.append((overlap, snippet[:260], heading))
    scored_sections.sort(key=lambda item: (-item[0], item[1]))
    snippets: list[str] = []
    for _, snip, _ in scored_sections:
        if snip and snip not in snippets:
            snippets.append(snip)
        if len(snippets) >= 3:
            break
    return snippets, matched_ids[:8]


def _search_single_query(
    bundle: dict,
    query: str,
    types: set[str] | None,
    statuses: set[str] | None,
) -> tuple[list[dict], str]:
    q_tokens = _tokenize_doc_text(query.strip())
    if not q_tokens:
        return [], "bm25"

    stale_doc_set = {
        (item.get("path") if isinstance(item, dict) else item)
        for item in (bundle.get("stale_docs") or [])
    }
    stale_src_docs = {item.get("doc") for item in (bundle.get("stale_sources") or []) if isinstance(item, dict) and item.get("doc")}
    corpus: dict[str, list[str]] = {}
    meta_by_path: dict[str, dict] = {}
    for rel, doc in sorted(bundle["docs"].items()):
        meta = doc["meta"]
        dtype = str(meta.get("type") or "")
        dstatus = str(meta.get("status") or "draft")
        if types and dtype not in types:
            continue
        if not statuses and (dstatus in task_context.INACTIVE or rel in stale_doc_set or rel in stale_src_docs):
            continue
        if statuses and dstatus not in statuses:
            continue
        title = str(meta.get("title") or rel)
        desc = str(meta.get("description") or "")
        answers = str(meta.get("x-sdlc-answers") or "")
        tags = " ".join(str(t) for t in (meta.get("tags") or []) if isinstance(t, str))
        body = strip_code_and_comments(doc["body"])
        heading_and_id_lines = [
            ln.strip() for ln in body.splitlines()
            if ln.lstrip().startswith("#")
            or BR_ID_RE.match(ln)
            or REQ_ID_RE.match(ln)
            or DECISION_ID_TABLE_RE.match(ln)
            or AC_ROW_RE.match(ln)
        ]
        weighted = (
            _tokenize_doc_text(title) * 3
            + _tokenize_doc_text(answers) * 3
            + _tokenize_doc_text(f"{desc} {tags} {rel}") * 2
            + _tokenize_doc_text(" ".join(heading_and_id_lines)) * 2
            + _tokenize_doc_text(body)
        )
        corpus[rel] = weighted
        meta_by_path[rel] = doc

    q_terms = list(dict.fromkeys(q_tokens))
    n_docs = len(corpus)
    if not n_docs:
        return [], "bm25"
    avgdl = sum(len(toks) for toks in corpus.values()) / max(1, n_docs)
    df: Counter[str] = Counter()
    tf_map: dict[str, Counter[str]] = {}
    for rel, toks in corpus.items():
        counts = Counter(toks)
        tf_map[rel] = counts
        for term in counts:
            df[term] += 1
    k1, b = 1.5, 0.75
    scored: list[tuple[str, float]] = []
    for rel, toks in corpus.items():
        dl = len(toks)
        counts = tf_map[rel]
        score = 0.0
        for term in q_terms:
            freq = counts.get(term, 0)
            if not freq:
                continue
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            score += idf * (freq * (k1 + 1.0) / denom)
        if score > 0.0:
            dtype = str(meta_by_path[rel]["meta"].get("type") or "")
            if dtype in {"wiki", "solution", "decision"}:
                score *= 1.08
            scored.append((rel, score))

    match_mode = "bm25"
    q_trigrams: set[str] = set()
    for term in q_terms:
        if len(term) >= 3:
            q_trigrams.update(_trigrams(term))

    # Trigram fuzzy fallback runs ONLY when exact+stem BM25 finds 0 matches (preserves exact precision).
    if not scored and q_trigrams:
        match_mode = "fuzzy"
        for rel, counts in tf_map.items():
            doc_trigrams: set[str] = set()
            for tok in counts:
                if len(tok) >= 3:
                    doc_trigrams.update(_trigrams(tok))
            if not doc_trigrams:
                continue
            recall = len(q_trigrams & doc_trigrams) / len(q_trigrams)
            if recall >= 0.45:
                dtype = str(meta_by_path[rel]["meta"].get("type") or "")
                boost = 1.08 if dtype in {"wiki", "solution", "decision"} else 1.0
                scored.append((rel, recall * boost))

    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    q_set = set(q_terms)
    entries: list[dict] = []
    for rel, score in scored:
        doc = meta_by_path[rel]
        meta = doc["meta"]
        snippets, matched_ids = _extract_section_snippets(doc["body"], q_set, q_trigrams, fuzzy=(match_mode == "fuzzy"))
        entries.append({
            "path": rel,
            "type": str(meta.get("type") or ""),
            "title": str(meta.get("title") or rel),
            "status": str(meta.get("status") or "draft"),
            "answers": str(meta.get("x-sdlc-answers") or ""),
            "stale": (rel in stale_doc_set) or (rel in stale_src_docs),
            "score": round(score, 4),
            "matched_ids": matched_ids,
            "snippets": snippets,
        })
    return entries, match_mode


def compute_search(
    bundle: dict,
    query: str | list[str],
    types: set[str] | None = None,
    statuses: set[str] | None = None,
    budget_tokens: int = 1500,
) -> dict:
    """Document-level stdlib BM25 search across OKF docs with heading chunks, 0-hit fuzzy fallback, and multi-query dedup."""
    if budget_tokens < 256:
        raise ValueError("--budget must be at least 256 tokens")
    if isinstance(query, (list, tuple)):
        queries = [str(q).strip() for q in query if str(q).strip()]
    else:
        q_one = str(query or "").strip()
        queries = [q_one] if q_one else []
    q_clean = " | ".join(queries)
    if not queries:
        return {
            "query": "",
            "types": sorted(types) if types else [],
            "budget_tokens": budget_tokens,
            "used_tokens_approx": 0,
            "total_matched": 0,
            "returned": 0,
            "results": [],
        }

    merged: dict[str, dict] = {}
    modes: set[str] = set()
    for q in queries:
        hits, mode = _search_single_query(bundle, q, types, statuses)
        if hits:
            modes.add(mode)
        for hit in hits:
            rel = hit["path"]
            existing = merged.get(rel)
            if existing is None:
                entry = dict(hit)
                if len(queries) > 1:
                    entry["matched_queries"] = [q]
                merged[rel] = entry
            else:
                existing["score"] = max(existing["score"], hit["score"])
                for mid in hit["matched_ids"]:
                    if mid not in existing["matched_ids"] and len(existing["matched_ids"]) < 8:
                        existing["matched_ids"].append(mid)
                for snip in hit["snippets"]:
                    if snip not in existing["snippets"] and len(existing["snippets"]) < 4:
                        existing["snippets"].append(snip)
                if len(queries) > 1 and q not in existing.get("matched_queries", []):
                    existing.setdefault("matched_queries", []).append(q)

    ranked = sorted(merged.values(), key=lambda item: (-item["score"], item["path"]))
    used_tokens = 0
    results: list[dict] = []
    for entry in ranked:
        est = max(25, len(json.dumps(entry, separators=(",", ":"))) // 4)
        if results and used_tokens + est > budget_tokens:
            break
        results.append(entry)
        used_tokens += est

    out = {
        "query": q_clean,
        "types": sorted(types) if types else [],
        "match_mode": ("fuzzy" if modes == {"fuzzy"} else ("mixed" if len(modes) > 1 else "bm25")),
        "budget_tokens": budget_tokens,
        "used_tokens_approx": used_tokens,
        "total_matched": len(ranked),
        "returned": len(results),
        "results": results,
    }
    if len(queries) > 1:
        out["queries"] = queries
    return out


def render_search_markdown(data: dict) -> str:
    lines = [f"# OKF Document Search: `{data['query']}`", ""]
    lines.append(
        f"_Returned {data['returned']} of {data['total_matched']} matching doc(s) "
        f"(~{data['used_tokens_approx']}/{data['budget_tokens']} tokens)_"
    )
    lines.append("")
    if not data["results"]:
        lines.append("_(No matching documents.)_")
        return "\n".join(lines) + "\n"
    for r in data["results"]:
        stale_flag = " [STALE]" if r["stale"] else ""
        ids_note = f" | IDs: {', '.join(r['matched_ids'])}" if r["matched_ids"] else ""
        lines.append(f"- **`{r['path']}`** [{r['type']} | {r['status']}{stale_flag}] — {r['title']}{ids_note}")
        if r["answers"]:
            lines.append(f"  - *Answers:* {r['answers']}")
        for snip in r["snippets"]:
            lines.append(f"  - {snip}")
    return "\n".join(lines) + "\n"


def sync_sources(root: Path, bundle: dict, types: set[str] | None = None, apply: bool = False) -> dict:
    """Refresh stale pinned `sources[].revision` SHAs in matching docs (dry-run unless apply=True)."""
    allowed = types or {"wiki", "qa"}
    git_sha_cache: dict[str, str | None] = {}
    updates: list[dict[str, str]] = []
    by_doc: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in bundle.get("stale_sources") or []:
        rel = item.get("doc")
        src = item.get("source")
        old_rev = item.get("recorded_revision")
        if not rel or not src or not old_rev or not GIT_SHA_RE.fullmatch(old_rev):
            continue
        doc = bundle["docs"].get(rel)
        if not doc or str(doc["meta"].get("type") or "") not in allowed:
            continue
        latest = git_file_head(root, src, git_sha_cache)
        if not latest or latest.startswith(old_rev) or old_rev.startswith(latest):
            continue
        by_doc[rel].append({"doc": rel, "source": src, "from": old_rev, "to": latest[:12]})

    files_updated: list[str] = []
    for rel, changes in sorted(by_doc.items()):
        path = root / rel
        if path.is_symlink() or not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        newline = "\r\n" if "\r\n" in original else "\n"
        lines = original.splitlines()
        if not lines or lines[0].strip() != "---":
            continue
        try:
            end_fm = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
        except StopIteration:
            continue
        target_map = {c["source"]: c for c in changes}
        current_src: str | None = None
        changed = False
        for i in range(1, end_fm):
            m_path = re.match(r'^(\s*-\s*path:\s*)(["\']?)([^"\']+)\2\s*$', lines[i])
            if m_path:
                current_src = m_path.group(3).strip()
                continue
            m_rev = re.match(r'^(\s*revision:\s*)(["\']?)([0-9a-fA-F]{7,40})\2(\s*)$', lines[i])
            if m_rev and current_src and current_src in target_map:
                c = target_map[current_src]
                quote = m_rev.group(2)
                lines[i] = f"{m_rev.group(1)}{quote}{c['to']}{quote}{m_rev.group(4)}"
                updates.append(c)
                changed = True
                current_src = None
            elif lines[i].lstrip().startswith("- "):
                current_src = None
        if changed and apply:
            _atomic_write(path, newline.join(lines) + (newline if original.endswith(("\n", "\r\n")) else ""))
            files_updated.append(rel)

    return {
        "apply": apply,
        "types": sorted(allowed),
        "updates": updates,
        "files_updated": files_updated,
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
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("preflight", "reconcile", "trace", "evidence", "artifacts", "validate", "analyze", "next", "release", "mark", "context-for", "packet", "status", "dispatch", "search", "coverage", "index", "impact", "view", "sync-sources"):
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd())
        if name in {"preflight", "reconcile", "trace"}:
            p.add_argument("id", nargs="?" if name == "preflight" else None)
            p.add_argument("--compact", action="store_true")
            if name == "trace":
                p.add_argument("--plan", action="store_true")
        elif name == "artifacts":
            p.add_argument("--compact", action="store_true")
            p.add_argument("--release", action="store_true")
            p.add_argument("--strict", action="store_true")
            p.add_argument("--ratings", help="independent review scores as JSON, 0 to 4 per dimension")
        elif name == "validate":
            p.add_argument("--strict", action="store_true", help="promote strict traceability and ID hygiene warnings to errors")
            p.add_argument("--strict-okf", action="store_true", help="fail if any doc under docs/ or context/ lacks OKF frontmatter")
            p.add_argument("--today", help="override today's ISO date (YYYY-MM-DD) for testing stale_after")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "analyze":
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "next":
            p.add_argument("--track")
            p.add_argument("--claim", action="store_true", help="atomically claim the top parallel-safe ready task in local cache")
            p.add_argument("--owner", help="agent or worktree identifier for --claim")
            p.add_argument("--task", help="specific task ID to claim when using --claim")
            p.add_argument("--ttl", type=int, default=120, help="claim TTL in minutes (default: 120)")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "release":
            p.add_argument("id", help="task ID to release from local claims")
            p.add_argument("--owner", required=True, help="owner of this reservation")
            p.add_argument("--compact", action="store_true")
        elif name == "mark":
            p.add_argument("--owner", help="owner of the active claim")
            p.add_argument("id", help="task ID to update")
            p.add_argument("--status", required=True, choices=sorted(VALID_TASK_STATUS))
            p.add_argument("--evidence", action="append", default=[], help="one-line evidence (commit SHA + check output); repeatable")
            p.add_argument("--strict", action="store_true", help="fail if a cited commit SHA in --evidence does not exist in Git")
            p.add_argument("--compact", action="store_true")
        elif name == "context-for":
            p.add_argument("paths", nargs="+", help="repo-relative file paths to match against x-sdlc-applies-to and links")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "packet":
            p.add_argument("--owner", help="owner of the active claim")
            p.add_argument("id", help="task ID or repo-relative path")
            p.add_argument("--budget", type=int, default=2048, help="approximate token budget (default: 2048, min: 256)")
            p.add_argument("--format", choices=("markdown", "json"), default="markdown")
            p.add_argument("--compact", action="store_true")
        elif name == "status":
            p.add_argument("--format", choices=("text", "json"), default="text")
            p.add_argument("--brief", action="store_true", help="compact ~300-token plain-text session-boot / post-compaction brief")
            p.add_argument("--compact", action="store_true")
        elif name == "evidence":
            p.add_argument("--expect", help="compare with a digest from the authorized evidence home")
            p.add_argument("--compact", action="store_true")
        elif name == "dispatch":
            p.add_argument("--delegate", action="store_true", help="require verified installed profiles before delegation")
            p.add_argument("--phase", help="limit dispatch resolution to a single x-sdlc-phase")
            p.add_argument("--track", help="limit dispatch resolution to a single x-sdlc-track")
            p.add_argument("--max-parallel", type=int, default=1, help="maximum parallel-safe tasks to recommend in a batch (default: 1)")
            p.add_argument("--owner", help="optional worker/session owner identifier for claim visibility")
            p.add_argument("--format", choices=("text", "json"), default="text")
            p.add_argument("--compact", action="store_true")
        elif name == "search":
            p.add_argument("query", nargs="+", help="one or more free-text search queries across OKF docs (deduplicated within --budget)")
            p.add_argument("--types", help="comma-separated OKF doc types to search (e.g. wiki,solution,decision)")
            p.add_argument("--status", help="comma-separated OKF statuses to include (e.g. stable,review)")
            p.add_argument("--budget", type=int, default=1500, help="approximate token budget (default: 1500, min: 256)")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "coverage":
            p.add_argument("--strict", action="store_true", help="exit non-zero if Must requirements are uncovered/untested or JUnit tests failed")
            p.add_argument("--junit", action="append", type=Path, default=[], help="ingest JUnit XML report(s) for pass/fail/skip status")
            p.add_argument("--doc", type=Path, help="update generated traceability back-links between markers in this Markdown file")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "index":
            p.add_argument("--doc", type=Path, help="update the generated PRD/feature index between markers in this Markdown file")
            p.add_argument("--compact", action="store_true")
        elif name == "impact":
            p.add_argument("--hops", type=int, default=3)
            p.add_argument("id")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "view":
            p.add_argument("--format", choices=("mermaid", "json"), default="mermaid")
            p.add_argument("--compact", action="store_true")
        elif name == "sync-sources":
            p.add_argument("--types", default="wiki,qa", help="comma-separated OKF doc types to refresh (default: wiki,qa)")
            p.add_argument("--apply", action="store_true", help="write refreshed revision SHAs to files (dry-run by default)")
            p.add_argument("--compact", action="store_true")

    args = parser.parse_args()
    root = args.root.resolve()
    today = datetime.date.fromisoformat(args.today) if getattr(args, "today", None) else None
    compact = getattr(args, "compact", False)
    dump = (lambda obj: json.dumps(obj, separators=(",", ":"))) if compact else (lambda obj: json.dumps(obj, indent=2))
    bundle = load_bundle(root, strict_okf=getattr(args, "strict_okf", False), today=today, strict=getattr(args, "strict", False))

    if args.cmd == "evidence":
        try:
            manifest = evidence_manifest(root, bundle)
            digest = memory.digest(manifest)
            if args.expect is not None and args.expect != digest:
                raise ValueError("Evidence mismatch. Reconcile the revision and record set with the verifier.")
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print(dump({"matched": False, "human_gate": True, "reason": str(exc)}))
            return 1
        print(dump({**manifest, "digest": digest, "matched": True if args.expect is not None else None, "human_gate": True}))
        return 0

    if args.cmd in {"preflight", "reconcile", "trace"}:
        task = bundle["tasks"].get(args.id)
        if args.id and task is None:
            parser.error("Unknown task")
        if args.cmd == "preflight":
            out = preflight(root, claims_path(root), task)
            print(dump(out))
            return int(not out["writable"])
        if args.cmd == "trace":
            out = task_trace(root, bundle, task, args.plan)
            print(dump(out))
            return int(bool(out["gaps"]))
        print(dump({"task": args.id, "status": task["status"], "claim": load_claims(root).get(args.id),
                    "changed": changed_targets(root, {args.id: task}).get(args.id, []),
                    "blockers": delivery.unresolved(task, bundle), "trace": task_trace(root, bundle, task),
                    "next": "Confirm ownership and inspect the diff. Preserve unrelated work. Resume with mark --status in_progress "
                            "or check trace, mark --status in_review when justified, then rerun memory.py test. Respect --owner. Confirm dispatch."}))
        return 0

    if args.cmd == "artifacts":
        report = bundle["artifact_plan"]
        report["blockers"] = artifacts.blockers(report, args.release)
        report["proof_targets"] = bundle["proof_targets"]
        report["verification"] = delivery.verification(root, bundle)
        report["errors"] = bundle["errors"]
        if args.ratings:
            try:
                report["review"] = artifacts.score(json.loads(args.ratings))
            except ValueError as exc:
                parser.error(str(exc))
        print(dump(report))
        return int(args.strict and bool(report["blockers"] or report["errors"]))

    if args.cmd == "validate":
        summary = {
            "docs_checked": len(bundle["docs"]),
            "approval_digests": {p: delivery.approval_digest(d) for p, d in bundle["docs"].items()
                                 if d["meta"].get("type") in delivery.UPSTREAM or artifacts.roles_for(d).intersection(artifacts.RULES)},
            "tasks_checked": len(bundle["tasks"]),
            "stale_docs": bundle["stale_docs"],
            "stale_sources": bundle["stale_sources"],
            "docs_without_frontmatter": bundle["docs_without_frontmatter"],
            "context_health": task_context.health(bundle, load_pinned_session_context(root)),
            "decision_drift": bundle["decision_drift"],
            "decision_memory_drift": bundle["decision_memory_drift"],
            "unlabelled_severe_closures": bundle["unlabelled_severe_closures"],
            "warnings": bundle["warnings"],
            "errors": bundle["errors"],
        }
        if args.json or compact:
            print(dump(summary))
        else:
            for w in bundle["warnings"]:
                print(f"warning: {w}")
            for e in bundle["errors"]:
                print(f"error: {e}")
            print(
                f"work-graph: {'FAILED' if bundle['errors'] else 'ok'} "
                f"({len(bundle['docs'])} docs, {len(bundle['tasks'])} tasks, "
                f"{len(bundle['warnings'])} warning(s), {len(bundle['errors'])} error(s))"
            )
        return 1 if bundle["errors"] else 0

    if args.cmd == "analyze":
        out = compute_analyze(root, bundle)
        print(dump(out))
        return 1 if out["summary"]["errors"] else 0

    if args.cmd == "next":
        try:
            if args.claim:
                if not args.owner:
                    raise ValueError("--claim requires --owner <agent-or-worktree-id>")
                with delivery.claims_lock(claims_path(root)):
                    out = claim_task(root, bundle, owner=args.owner, ttl_minutes=args.ttl, track=args.track, task_id=args.task)
            else:
                out = compute_next(bundle, track=args.track, claims=load_claims(root), owner=args.owner)
                if bundle["artifact_plan"]["managed"] or not out["recommended"]:
                    decision = compute_dispatch(root, bundle, track=args.track, owner=args.owner)
                    out["next_action"] = {k: decision[k] for k in ("action", "summary", "recommended_skill", "human_gate")}
        except (ValueError, OSError) as exc:
            print(f"work-graph: {exc}. Check preflight and reconcile existing edits before retrying.", file=sys.stderr)
            return 1
        print(dump(out))
        return 0

    if args.cmd == "release":
        try:
            with delivery.claims_lock(claims_path(root)):
                out = release_claim(root, args.id, owner=args.owner)
        except (ValueError, OSError) as exc:
            print(f"work-graph: {exc}. Check preflight and reconcile existing edits before retrying.", file=sys.stderr)
            return 1
        print(dump(out))
        return 0

    if args.cmd == "mark":
        try:
            with delivery.claims_lock(claims_path(root)):
                if args.id in bundle["tasks"]:
                    delivery.check_reservation(bundle["tasks"][args.id], load_claims(root), args.owner)
                out = mark_task(root, bundle, args.id, args.status, args.evidence, strict=args.strict)
        except (ValueError, OSError) as exc:
            print(f"work-graph: {exc}. Check preflight and reconcile existing edits before retrying.", file=sys.stderr)
            return 1
        for w in out.get("warnings") or []:
            print(f"work-graph warning: {w}", file=sys.stderr)
        print(dump(out))
        return 0

    if args.cmd == "context-for":
        print(dump(compute_context_for(bundle, args.paths)))
        return 0

    if args.cmd == "packet":
        try:
            pkt = build_task_packet(root, bundle, args.id, budget_tokens=args.budget, owner=args.owner)
            render = dump if args.format == "json" or compact else render_packet_markdown
            output = task_context.render_bounded(pkt, render)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            print(f"work-graph: {exc}", file=sys.stderr)
            return 1
        print(output, end="")
        return 0

    if args.cmd == "status":
        st = compute_status(root, bundle)
        if args.brief:
            print(render_status_brief(st), end="")
        elif args.format == "json" or compact:
            print(dump(st))
        else:
            print(render_status_text(st), end="")
        return 0

    if args.cmd == "dispatch":
        try:
            out = compute_dispatch(root, bundle, phase=args.phase, track=args.track,
                                   max_parallel=args.max_parallel, owner=args.owner, delegate=args.delegate)
        except (OSError, ValueError) as exc:
            print(f"work-graph: {exc}", file=sys.stderr)
            return 1
        if args.format == "json" or compact:
            print(dump(out))
        else:
            print(render_dispatch_text(out), end="")
        return 0

    if args.cmd == "search":
        types = {t.strip() for t in str(args.types or "").split(",") if t.strip()} or None
        statuses = {s.strip() for s in str(args.status or "").split(",") if s.strip()} or None
        try:
            res = compute_search(bundle, args.query, types=types, statuses=statuses, budget_tokens=args.budget)
        except ValueError as exc:
            print(f"work-graph: {exc}", file=sys.stderr)
            return 1
        try:
            print(memory.bounded_search(res, dump if args.json or compact else render_search_markdown), end="")
        except ValueError as exc:
            print(f"work-graph: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.cmd == "coverage":
        try:
            junit_paths = [p if p.is_absolute() else (root / p) for p in args.junit]
            cov = compute_coverage(bundle, root, junit_paths=junit_paths or None)
            if args.doc:
                cov["doc_updated"] = write_coverage_doc(root, args.doc, cov)
        except ValueError as exc:
            print(f"work-graph: {exc}", file=sys.stderr)
            return 1
        print(dump(cov))
        if args.strict and (cov["must_uncovered"] or cov["must_untested"] or cov.get("must_static_only") or cov.get("junit_failed")):
            return 1
        return 0

    if args.cmd == "index":
        table = render_index_markdown(bundle)
        if args.doc:
            try:
                updated = write_marked_block(root, args.doc, INDEX_DOC_START, INDEX_DOC_END, table,
                                             "Generated PRD and feature index (do not edit manually)")
            except ValueError as exc:
                print(f"work-graph: {exc}", file=sys.stderr)
                return 1
            print(dump({"doc_updated": updated}))
        else:
            print(table)
        return 0

    if args.cmd == "impact":
        if args.hops < 1:
            parser.error("--hops must be positive")
        print(dump(compute_impact(root, bundle, args.id, args.hops)))
        return 0

    if args.cmd == "view":
        if args.format == "mermaid":
            print(render_mermaid(bundle), end="")
        else:
            print(dump({"tasks": bundle["tasks"], "verification": delivery.verification(root, bundle),
                        "approval_gaps": bundle["approval_gaps"], "artifact_plan": bundle["artifact_plan"]}))
        return 0

    if args.cmd == "sync-sources":
        types = {t.strip() for t in str(args.types or "").split(",") if t.strip()} or {"wiki", "qa"}
        print(dump(sync_sources(root, bundle, types=types, apply=args.apply)))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
