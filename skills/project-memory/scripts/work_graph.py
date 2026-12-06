#!/usr/bin/env python3
"""Validate OKF-aligned project documents and execute task-DAG queries (stdlib only).

Usage (from product repository root):
  python3 .agents/skills/project-memory/scripts/work_graph.py validate [--strict-okf] [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py next [--track TRACK] [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py coverage [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py impact <ID> [--json]
  python3 .agents/skills/project-memory/scripts/work_graph.py view [--format mermaid|json]
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

if sys.version_info < (3, 9):
    sys.exit("work_graph.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


VALID_TYPES = {
    "vision", "prd", "requirements", "feature-spec", "architecture", "design",
    "design-system", "data-model", "threat-model", "guidelines", "decision",
    "contract", "nfr", "task", "task-batch", "runbook", "rollback", "evaluation",
    "context", "index", "discover", "qa", "govern", "handoff", "concept", "metric",
    "wiki",
}
VALID_STATUS = {"draft", "review", "stable", "deprecated"}
VALID_TASK_STATUS = {
    "draft", "ready", "in_progress", "in_review", "changes_requested", "blocked", "done",
}
VALID_PRIORITIES = {"high", "medium", "low"}
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
SPLIT_FILES_THRESHOLD = 6
IN_FLIGHT = {"in_progress", "in_review", "changes_requested"}
STATUS_STYLE = {
    "draft": "#f0f3f4",
    "ready": "#e5eef7",
    "in_progress": "#fbf0dc",
    "in_review": "#fbf0dc",
    "changes_requested": "#fbe7e5",
    "blocked": "#fbe7e5",
    "done": "#e4f3e9",
}
PLACEHOLDER_RE = re.compile(
    r"(?:<(?:title|YYYY-MM-DD|git-sha[^>\n]*|work-or-issue-id|one-sentence[^>\n]*|Task title|TASK-ID|what|short title|failure mode|initiative|system or area)>|\bTBD\b|\(none yet\))"
)
REQ_ID_RE = re.compile(r"^ {0,3}\|\s*(R-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)\s*\|", re.M)
SC_ID_RE = re.compile(r"@(SC-\d+)\b")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
LEGACY_DOC_WARNING_LIMIT = 5
GIT_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$", re.I)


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


def strip_code_and_comments(text: str) -> str:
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


def load_memory_blockers(root: Path) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Read open blockers and open S1/S2 severe bugs from .agents/knowledge/records/ if present."""
    store = root / ".agents/knowledge/records"
    blocked_by: dict[str, list[str]] = defaultdict(list)
    severe_bugs: dict[str, list[str]] = defaultdict(list)
    if not store.is_dir():
        return blocked_by, severe_bugs
    records = []
    for path in sorted(store.glob("*.json")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(rec, dict) and isinstance(rec.get("data"), dict):
                records.append(rec)
        except (OSError, json.JSONDecodeError):
            continue
    resolved_ids = set()
    for rec in records:
        data = rec["data"]
        if data.get("kind") == "review" or (data.get("kind") == "fix" and data.get("status") == "verified"):
            for target in data.get("resolves", []) or []:
                resolved_ids.add(target)
        if data.get("kind") == "decision" and data.get("status") == "accepted":
            for sup in data.get("supersedes", []) or []:
                resolved_ids.add(sup)
    for rec in records:
        rid = rec.get("id", "")
        if rid in resolved_ids:
            continue
        data = rec["data"]
        if data.get("kind") != "issue":
            continue
        for target in data.get("blocks", []) or []:
            blocked_by[target].append(rid)
        sev = data.get("severity")
        if sev in {"S1", "S2"}:
            targets = {data.get("work", "")} | set(data.get("blocks", []) or [])
            for link in data.get("links", []) or []:
                if isinstance(link, dict):
                    targets.add(link.get("to", ""))
            for t in targets:
                if t:
                    severe_bugs[t].append(rid)
    return blocked_by, severe_bugs


def load_bundle(root: Path, strict_okf: bool = False, today: datetime.date | None = None) -> dict:
    today = today or datetime.date.today()
    errors: list[str] = []
    warnings: list[str] = []
    stale_docs: list[dict] = []
    stale_sources: list[dict] = []
    git_sha_cache: dict[str, str | None] = {}
    dirty_paths = git_dirty_paths(root)
    docs: dict[str, dict] = {}
    tasks: dict[str, dict] = {}
    by_sdlc_id: dict[str, str] = {}
    legacy_docs: list[str] = []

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
            legacy_docs.append(rel)
            docs[rel] = {"path": rel, "meta": {}, "body": body}
            continue

        doc_type = meta.get("type")
        if rel == "DESIGN.md" and doc_type is None and any(k in meta for k in ("colors", "typography", "components", "spacing")):
            # External DESIGN.md token spec (for example, Stitch or awesome-design-md format) without OKF type:.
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
            if src_path in dirty_paths and rel not in dirty_paths:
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
                if latest_sha and not (latest_sha.startswith(src_rev) or src_rev.startswith(latest_sha)):
                    stale_sources.append({
                        "doc": rel,
                        "source": src_path,
                        "recorded_revision": src_rev,
                        "current_revision": latest_sha[:12],
                    })
                    warnings.append(
                        f"{rel}: source {src_path} changed since recorded revision {src_rev} (now {latest_sha[:12]})"
                    )

        sdlc_id = meta.get("x-sdlc-id")
        if isinstance(sdlc_id, str) and sdlc_id and not sdlc_id.startswith("<"):
            if sdlc_id in by_sdlc_id:
                errors.append(f"{rel}: duplicate x-sdlc-id {sdlc_id} (already in {by_sdlc_id[sdlc_id]})")
            by_sdlc_id[sdlc_id] = rel

        entry = {"path": rel, "meta": meta, "body": body}
        docs[rel] = entry

        if doc_type == "task":
            tid = str(meta.get("x-sdlc-id") or path.stem)
            tstatus = meta.get("x-sdlc-task-status", "draft")
            if tstatus not in VALID_TASK_STATUS:
                errors.append(f"{rel}: invalid x-sdlc-task-status {tstatus!r}")
            tpriority = str(meta.get("x-sdlc-priority") or "medium").lower()
            if tpriority not in VALID_PRIORITIES:
                errors.append(f"{rel}: invalid x-sdlc-priority {tpriority!r}; expected one of {sorted(VALID_PRIORITIES)}")
            evidence = meta.get("x-sdlc-evidence") or []
            if tstatus == "done" and (not isinstance(evidence, list) or not evidence):
                errors.append(f"{rel}: task {tid} marked 'done' without x-sdlc-evidence")
            tasks[tid] = {
                "id": tid,
                "path": rel,
                "title": meta.get("title", tid),
                "kind": meta.get("x-sdlc-kind", "dev"),
                "track": meta.get("x-sdlc-track", "fullstack"),
                "priority": tpriority,
                "status": tstatus,
                "depends_on": list(meta.get("x-sdlc-depends-on") or []),
                "covers": list(meta.get("x-sdlc-covers") or []),
                "files_to_touch": list(meta.get("x-sdlc-files-to-touch") or []),
                "evidence": list(evidence) if isinstance(evidence, list) else [],
                "work": meta.get("x-sdlc-work", ""),
            }

    # Validate task DAG edges, cycles, and project-memory blockers
    blocked_by, severe_bugs = load_memory_blockers(root)
    for tid, t in sorted(tasks.items()):
        for dep in t["depends_on"]:
            if dep not in tasks:
                errors.append(f"{t['path']}: task {tid} depends_on unknown task {dep}")
        if t["status"] == "done":
            if blocked_by.get(tid):
                errors.append(f"{t['path']}: task {tid} cannot be 'done' while open blockers exist: {blocked_by[tid]}")
            if severe_bugs.get(tid) or (t["work"] and severe_bugs.get(t["work"])):
                bugs = sorted(set(severe_bugs.get(tid, [])) | set(severe_bugs.get(t["work"], [])))
                errors.append(f"{t['path']}: task {tid} cannot be 'done' while open S1/S2 bugs exist: {bugs}")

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

    return {
        "docs": docs,
        "tasks": tasks,
        "by_sdlc_id": by_sdlc_id,
        "blocked_by": dict(blocked_by),
        "severe_bugs": dict(severe_bugs),
        "stale_docs": stale_docs,
        "stale_sources": stale_sources,
        "docs_without_frontmatter": len(legacy_docs),
        "errors": sorted(errors),
        "warnings": sorted(warnings),
    }


def compute_next(bundle: dict, track: str | None = None) -> dict:
    tasks = bundle["tasks"]
    blocked_by = bundle["blocked_by"]
    in_flight_by_track: dict[str, list[str]] = defaultdict(list)
    in_flight_files: dict[str, set[str]] = {}
    unblocks_count: dict[str, int] = defaultdict(int)
    for tid, t in sorted(tasks.items()):
        if t["status"] in IN_FLIGHT:
            in_flight_by_track[t["track"]].append(tid)
            in_flight_files[tid] = set(t["files_to_touch"])
        if t["status"] != "done":
            for dep in t["depends_on"]:
                unblocks_count[dep] += 1

    candidates = []
    for tid, t in sorted(tasks.items()):
        if t["status"] != "ready":
            continue
        if track and t["track"] != track:
            continue
        if blocked_by.get(tid):
            continue
        if any(tasks.get(dep, {}).get("status") != "done" for dep in t["depends_on"]):
            continue
        t_files = set(t["files_to_touch"])
        overlaps = sorted(
            other for other, files in in_flight_files.items() if t_files and (t_files & files)
        )
        track_busy = bool(in_flight_by_track.get(t["track"]))
        files_count = len(t_files)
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
            "parallel_safe": not track_busy and not overlaps,
            "busy_track_tasks": in_flight_by_track.get(t["track"], []),
            "file_overlaps_with_in_flight": overlaps,
        })

    candidates.sort(
        key=lambda c: (not c["parallel_safe"], PRIORITY_RANK.get(c["priority"], 1), -c["unblocks_count"], c["id"])
    )

    return {
        "in_flight": dict(in_flight_by_track),
        "ready": candidates,
        "recommended": [c for c in candidates if c["parallel_safe"]],
    }


def compute_coverage(bundle: dict) -> dict:
    reqs: dict[str, str] = {}
    scenarios: dict[str, str] = {}
    for rel, doc in sorted(bundle["docs"].items()):
        dtype = doc["meta"].get("type")
        if dtype in {"requirements", "feature-spec", "prd"}:
            for rid in REQ_ID_RE.findall(doc["body"]):
                reqs[rid] = rel
            for sc in SC_ID_RE.findall(doc["body"]):
                scenarios[sc] = rel
    covered_by: dict[str, list[str]] = defaultdict(list)
    verified_by: dict[str, list[str]] = defaultdict(list)
    for tid, t in sorted(bundle["tasks"].items()):
        for item in t["covers"]:
            short = item.rsplit(".", 1)[-1].rsplit("#", 1)[-1]
            for key in {item, short}:
                covered_by[key].append(tid)
                if t["status"] == "done" and t["evidence"]:
                    verified_by[key].append(tid)

    all_ids = sorted(set(reqs) | set(scenarios))
    rows = []
    for item in all_ids:
        rows.append({
            "id": item,
            "source": reqs.get(item) or scenarios.get(item),
            "covered_by": sorted(set(covered_by.get(item, []))),
            "verified_by": sorted(set(verified_by.get(item, []))),
        })
    return {
        "total_items": len(rows),
        "covered": sum(1 for r in rows if r["covered_by"]),
        "verified": sum(1 for r in rows if r["verified_by"]),
        "uncovered": [r["id"] for r in rows if not r["covered_by"]],
        "items": rows,
    }


def compute_impact(bundle: dict, query: str) -> dict:
    tasks = bundle["tasks"]
    docs = bundle["docs"]

    # Build transitive doc dependency adjacency via OKF `sources`
    doc_downstream: dict[str, set[str]] = defaultdict(set)
    for rel, d in docs.items():
        for s in (d["meta"].get("sources") or []):
            spath = s.get("path") if isinstance(s, dict) else (s if isinstance(s, str) else "")
            if spath:
                doc_downstream[spath].add(rel)

    seed_docs = {
        rel for rel, d in docs.items()
        if query in {rel, d["meta"].get("x-sdlc-id"), d["meta"].get("x-sdlc-work")}
        or any(
            (s.get("path") if isinstance(s, dict) else s) == query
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
    return {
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
    for name in ("validate", "next", "coverage", "impact", "view"):
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd())
        if name == "validate":
            p.add_argument("--strict-okf", action="store_true", help="fail if any doc under docs/ or context/ lacks OKF frontmatter")
            p.add_argument("--today", help="override today's ISO date (YYYY-MM-DD) for testing stale_after")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "next":
            p.add_argument("--track")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "coverage":
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "impact":
            p.add_argument("id")
            p.add_argument("--json", action="store_true")
            p.add_argument("--compact", action="store_true")
        elif name == "view":
            p.add_argument("--format", choices=("mermaid", "json"), default="mermaid")
            p.add_argument("--compact", action="store_true")

    args = parser.parse_args()
    root = args.root.resolve()
    today = datetime.date.fromisoformat(args.today) if getattr(args, "today", None) else None
    compact = getattr(args, "compact", False)
    dump = (lambda obj: json.dumps(obj, separators=(",", ":"))) if compact else (lambda obj: json.dumps(obj, indent=2))
    bundle = load_bundle(root, strict_okf=getattr(args, "strict_okf", False), today=today)

    if args.cmd == "validate":
        summary = {
            "docs_checked": len(bundle["docs"]),
            "tasks_checked": len(bundle["tasks"]),
            "stale_docs": bundle["stale_docs"],
            "stale_sources": bundle["stale_sources"],
            "docs_without_frontmatter": bundle["docs_without_frontmatter"],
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

    if args.cmd == "next":
        out = compute_next(bundle, track=args.track)
        print(dump(out))
        return 0

    if args.cmd == "coverage":
        print(dump(compute_coverage(bundle)))
        return 0

    if args.cmd == "impact":
        print(dump(compute_impact(bundle, args.id)))
        return 0

    if args.cmd == "view":
        if args.format == "mermaid":
            print(render_mermaid(bundle), end="")
        else:
            print(dump({"tasks": bundle["tasks"]}))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
