#!/usr/bin/env python3
"""Record project decisions and resolve their links against the current checkout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from collections import defaultdict
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit


STORE = ".agents/knowledge/records"
KINDS = {"answer", "decision", "question", "document", "task", "implementation", "issue", "fix",
         "review", "release", "checkpoint", "lesson"}
RELATIONS = {"informs", "constrains", "implements", "verifies", "fixes", "depends_on",
             "relates_to", "supersedes", "contains", "produced", "affects", "runs", "checks", "based_on"}
EVENT_ID = re.compile(r"event:[0-9a-f]{64}")
COMMIT_SHA = re.compile(r"[0-9a-f]{7,64}")
SEVERITIES = {"S1", "S2", "S3", "S4"}
PII_RE = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\+\d[\d ()-]{8,}\d|\b\d{3}[ -]\d{3}[ -]\d{4}\b")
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


def text(value: object, field: str, limit: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be a nonempty string of up to {limit} characters")
    if any(ord(char) < 32 for char in value):
        raise ValueError(f"{field} must fit on one line")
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
            "omitted_paths": omitted, "working_changes": changes, "baseline_changes": baseline_paths}


def list_field(value: dict, name: str) -> list:
    items = value.get(name, [])
    if not isinstance(items, list) or len(items) > 250:
        raise ValueError(f"{name} must be a list with at most 250 entries")
    return items


def capture_payload(raw: object) -> dict:
    fields = {
        "work", "kind", "summary", "source", "paths", "artifacts", "links",
        "topic", "status", "supersedes", "severity", "blocks", "resolves",
        "fix_commit", "regression_test", "contradicts",
    }
    if not isinstance(raw, dict) or set(raw) - fields:
        raise ValueError("expected an object with documented capture fields")
    kind = raw.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("unknown record kind")
    summary = text(raw.get("summary"), "summary")
    if PII_RE.search(summary):
        raise ValueError("summary looks like personal data (email or phone); omit PII from project memory")
    data = {"kind": kind, "work": work_ref(raw.get("work")), "summary": summary}
    if "source" in raw:
        data["source"] = source_ref(raw["source"])
    if kind == "decision":
        data["topic"] = text(raw.get("topic"), "decision topic")
        status = raw.get("status")
        if status not in ("proposed", "accepted"):
            raise ValueError("decision status must be proposed or accepted")
        if status == "accepted" and "source" not in data:
            raise ValueError("an accepted decision needs a source reference")
        data["status"] = status
        for item in list_field(raw, "supersedes"):
            if status != "accepted" or not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                raise ValueError("only accepted decisions may supersede decision event IDs")
        data["supersedes"] = sorted(set(raw.get("supersedes", [])))
        if set(raw) & {"severity", "blocks", "resolves", "fix_commit", "regression_test"}:
            raise ValueError("issue/fix fields are not valid on decision records")
    elif kind == "issue":
        if set(raw) & {"topic", "status", "supersedes", "fix_commit", "regression_test", "resolves"}:
            raise ValueError("unsupported fields for issue record")
        if "severity" in raw:
            sev = raw["severity"]
            if sev not in SEVERITIES:
                raise ValueError("severity must be S1, S2, S3, or S4")
            data["severity"] = sev
        if "blocks" in raw:
            data["blocks"] = sorted({reference(item) for item in list_field(raw, "blocks")})
    elif kind == "fix":
        if set(raw) & {"topic", "supersedes", "severity", "blocks"}:
            raise ValueError("unsupported fields for fix record")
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
        if set(raw) & {"topic", "status", "supersedes", "severity", "blocks", "fix_commit", "regression_test", "contradicts"}:
            raise ValueError("unsupported fields for review record")
        if "resolves" in raw:
            for item in list_field(raw, "resolves"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("resolves must contain event:<sha256> IDs")
            data["resolves"] = sorted(set(raw["resolves"]))
    elif kind == "lesson":
        if set(raw) & {"status", "supersedes", "severity", "blocks", "resolves", "fix_commit", "regression_test"}:
            raise ValueError("unsupported fields for lesson record")
        data["topic"] = text(raw.get("topic"), "lesson topic")
        if "contradicts" in raw:
            for item in list_field(raw, "contradicts"):
                if not isinstance(item, str) or not EVENT_ID.fullmatch(item):
                    raise ValueError("contradicts must contain lesson event:<sha256> IDs")
            data["contradicts"] = sorted(set(raw["contradicts"]))
    elif set(raw) & {"topic", "status", "supersedes", "severity", "blocks", "resolves", "fix_commit", "regression_test", "contradicts"}:
        raise ValueError("topic, status, supersedes, severity, blocks, resolves, fix_commit, regression_test, and contradicts are restricted fields")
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


def read_records(root: Path) -> list[dict]:
    records = []
    for path in sorted(store_path(root).glob("*.json")):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"invalid record path {path.name}")
        if path.stat().st_size > 1024 * 1024:
            raise ValueError(f"record is too large: {path.name}")
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict) or record.get("schema") != 1 or not isinstance(record.get("data"), dict):
                raise ValueError("unsupported record schema")
            if any(not isinstance(record.get(field), dict) for field in ("paths", "snapshot", "basis")):
                raise ValueError("missing record paths, snapshot, or basis")
            if record.get("id") != f"event:{path.stem}" or record["id"] != record_id(record):
                raise ValueError("record ID does not match its content")
            basis = record["basis"]
            if "snapshot" in basis and record["snapshot"]["fingerprint"] != basis["snapshot"]:
                raise ValueError("record evidence differs from its content key")
            for filename in record["paths"]:
                relpath(filename)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        records.append(record)
    return records


def save(root: Path, data: dict, state: dict, basis: dict) -> dict:
    files = {path: file_state(root, path) for path in data.get("paths", [])}
    source = data.get("source", "")
    record = {"schema": 1, "at": datetime.now(timezone.utc).isoformat(), "basis": basis,
              "data": data, "paths": files, "source_state": file_state(root, source[5:]) if source.startswith("file:") else None,
              "snapshot": {field: state[field] for field in ("head", "branch", "fingerprint", "dirty")}}
    record["id"] = record_id(record)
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


def capture(root: Path, raw: object) -> dict:
    data = capture_payload(raw)
    state = snapshot(root)
    key = {}
    if data["paths"] or data["artifacts"] or data["kind"] in {"review", "checkpoint", "release"}:
        key["snapshot"] = state["fingerprint"]
    return save(root, data, state, key)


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


def project_view(root: Path, state: dict, records: list[dict], checks: list[dict]) -> dict:
    nodes: dict[str, dict] = {}
    edges = []
    accepted = defaultdict(list)
    superseded = set()
    covered = defaultdict(set)
    locators = defaultdict(dict)
    diagnostics = []
    by_id = {record["id"]: record for record in records}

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
        details = {key: item[key] for key in ("source", "topic", "status", "exit_code", "environment", "result") if key in item}
        node(ref, kind=item["kind"], label=item["summary"], state=evidence(record, state),
             snapshot=record["snapshot"], **details)
        edge(item["work"], "contains", ref, ref)
        source = item.get("source")
        if source:
            source_id = f"source:{source}" if source.startswith(("https://", "http://")) else source
            edge(ref, "based_on", source_id, ref)
            if source.startswith("file:"):
                original = record.get("source_state")
                current = file_state(root, source[5:])
                status = "missing" if current is None else "current" if current == original else "changed"
                node(ref, source_status=status)
        head = record["snapshot"].get("head")
        if head and (record["paths"] or item["kind"] in {"test-run", "review", "release"}):
            relation = "checks" if item["kind"] == "test-run" and not record["snapshot"]["dirty"] else "based_on"
            edge(ref, relation, f"commit:{head}", ref)
        if item["kind"] == "test-run":
            edge(ref, "runs", item["case"], ref)
        if item["kind"] == "decision" and item["status"] == "accepted":
            accepted[item["topic"]].append(record)
            for old in item["supersedes"]:
                prior = by_id.get(old, {}).get("data", {})
                if (prior.get("kind"), prior.get("status"), prior.get("topic")) != ("decision", "accepted", item["topic"]):
                    diagnostics.append(f"{ref} supersedes an absent or unrelated accepted decision: {old}")
                else:
                    superseded.add(old)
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
    for old in superseded:
        node(old, state="superseded")
    conflicts = {}
    for topic, decisions in sorted(accepted.items()):
        active = [record for record in decisions if record["id"] not in superseded]
        if len({record["data"]["summary"] for record in active}) > 1:
            conflicts[topic] = [record["id"] for record in active]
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
    for record in records:
        rdata = record["data"]
        if rdata.get("kind") == "review" or (rdata.get("kind") == "fix" and rdata.get("status") == "verified"):
            for target in rdata.get("resolves", []):
                resolved_issues.add(target)
    open_blockers: dict[str, list[str]] = defaultdict(list)
    open_severe_bugs: list[str] = []
    for record in records:
        ref = record["id"]
        item = record["data"]
        if item.get("kind") != "issue" or ref in resolved_issues:
            continue
        for blocked in item.get("blocks", []):
            open_blockers[blocked].append(ref)
        if item.get("severity") in {"S1", "S2"}:
            open_severe_bugs.append(ref)
    stale_evidence = sorted(
        ref for ref, item in nodes.items()
        if item.get("state") == "stale" or item.get("source_status") in {"changed", "missing"}
    )
    return {"nodes": list(nodes.values()), "edges": edges, "unlinked_changes": unlinked,
            "decision_conflicts": conflicts, "artifact_conflicts": artifact_conflicts,
            "open_blockers": {k: sorted(v) for k, v in sorted(open_blockers.items())},
            "open_severe_bugs": sorted(open_severe_bugs),
            "stale_evidence": stale_evidence,
            "missing_references": sorted(ref for ref, item in nodes.items() if item.get("state") == "missing"),
            "unverified_requirements": sorted(ref for ref, item in nodes.items()
                                              if ref.startswith("req:") and item.get("state") == "unverified"),
            "diagnostics": sorted(set(diagnostics))}


def focus(view: dict, query: str, limit: int, hops: int = 3, active_only: bool = False) -> dict:
    index = {
        node["id"]: node for node in view["nodes"]
        if not (active_only and node.get("state") == "superseded")
    }
    edges = [edge for edge in view["edges"] if edge["from"] in index and edge["to"] in index]
    token = query.casefold()
    if query:
        exact = [ref for ref in index if ref.casefold() in {token, f"file:{token}"}]
        matched = exact or [ref for ref, node in index.items()
                            if token in ref.casefold() or token in node.get("label", "").casefold()]
    else:
        matched = [ref for ref in reversed(index) if not ref.startswith(("component:", "file:"))] or list(index)
    selected = set(matched[:limit])
    for _ in range(hops):
        neighbors = {ref for edge in edges if (edge["source"] != "git:inventory" or token.startswith("component:"))
                     and (edge["from"] in selected or edge["to"] in selected)
                     for ref in (edge["from"], edge["to"])}
        selected.update(sorted(neighbors - selected)[:max(0, limit - len(selected))])
    return {**view, "nodes": [index[ref] for ref in sorted(selected)],
            "edges": [edge for edge in edges if {edge["from"], edge["to"]} <= selected]}


def github_checks(repository: str, state: dict) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("GitHub repository must be OWNER/REPO")
    if not state["head"]:
        return []
    endpoint = f"repos/{repository}/commits/{state['head']}/check-runs?filter=all&per_page=100"
    result = subprocess.run(["gh", "api", endpoint, "--paginate", "--jq", ".check_runs[]"],
                            text=True, capture_output=True, timeout=30)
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


def run_test(root: Path, args: argparse.Namespace) -> int:
    work = work_ref(args.work)
    case = reference(args.case)
    coverage = sorted({reference(value) for value in args.covers})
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
    try:
        result = subprocess.run(command, cwd=directory)
        code = result.returncode
    except OSError as exc:
        print(f"project-memory: test command could not start: {exc}", file=sys.stderr)
        code = None
    after = snapshot(root)
    observed = code is not None and before["fingerprint"] and before["fingerprint"] == after["fingerprint"]
    data = {"kind": "test-run", "work": work, "summary": label,
            "environment": environment, "exit_code": code, "case": case,
            "result": ("pass" if code == 0 else "fail") if observed else "unverified",
            "links": [{"from": case, "relation": "verifies", "to": target} for target in coverage]}
    if not observed:
        before["fingerprint"] = None
    data["source"] = output_ref or f"test-run:{attempt}"
    record = save(root, data, before, {"attempt": attempt, "snapshot": before["fingerprint"]})
    print(json.dumps({"id": record["id"], "result": data["result"], "exit_code": code}),
          file=sys.stderr)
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


def summarize_lessons(records: list[dict], min_confirmations: int = 3, promotable_only: bool = False) -> dict:
    """Aggregate repo micro-skills (lessons): promote at >= min_confirmations distinct work IDs, retire on contradiction."""
    retired: set[str] = set()
    for rec in records:
        if rec["data"].get("kind") == "lesson":
            retired.update(rec["data"].get("contradicts", []))
    by_topic: dict[str, dict] = {}
    for rec in records:
        item = rec["data"]
        if item.get("kind") != "lesson" or rec["id"] in retired:
            continue
        topic = item["topic"]
        bucket = by_topic.setdefault(topic, {"topic": topic, "summary": item["summary"], "works": set(), "events": []})
        bucket["summary"] = item["summary"]
        bucket["works"].add(item["work"])
        bucket["events"].append(rec["id"])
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
            "promotable": promotable,
            "works": sorted(b["works"]),
            "events": b["events"],
        })
    return {"min_confirmations": min_confirmations, "retired_count": len(retired), "lessons": entries}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new_id = commands.add_parser("id", help="allocate a local work or artifact ID")
    new_id.add_argument("kind")
    entry = commands.add_parser("capture", help="capture a durable event from a JSON file or stdin (-)")
    entry.add_argument("input")
    ls = commands.add_parser("lessons", help="list confirmed repo micro-skills (lessons) ready for promotion")
    ls.add_argument("--promotable", action="store_true", help="only return lessons meeting confirmation threshold")
    ls.add_argument("--min-confirmations", type=int, default=3)
    ls.add_argument("--compact", action="store_true")
    for name in ("context", "graph", "check"):
        view = commands.add_parser(name)
        view.add_argument("--base", help="optional Git base for changes already committed on this branch")
        view.add_argument("--github", metavar="OWNER/REPO", help="read check runs from the existing GitHub CLI login")
        view.add_argument("--compact", action="store_true", help="token-lean minified JSON output")
        if name != "check":
            view.add_argument("query", nargs="?", default="")
            view.add_argument("--limit", type=int, default=30)
            view.add_argument("--hops", type=int, default=3, help="neighborhood hop depth around matched seeds")
            view.add_argument("--active-only", action="store_true", help="prune superseded decisions from the returned view")
        if name == "graph":
            view.add_argument("--format", choices=("json", "mermaid"), default="json")
    test = commands.add_parser("test", help="run an existing check and record its exact checkout evidence")
    test.add_argument("--work", required=True)
    test.add_argument("--case", required=True)
    test.add_argument("--covers", action="append", default=[])
    test.add_argument("--label", required=True)
    test.add_argument("--environment", required=True)
    test.add_argument("--directory", help="optional working directory relative to the repo root")
    test.add_argument("--evidence", help="optional reference to the command output in an existing evidence home")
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
            raw = json.load(sys.stdin) if args.input == "-" else json.loads(Path(args.input).read_text(encoding="utf-8"))
            print(json.dumps(capture(root, raw), indent=2))
            return 0
        if args.action == "lessons":
            if args.min_confirmations < 1:
                raise ValueError("--min-confirmations must be positive")
            records = read_records(root)
            print(dump_json(summarize_lessons(records, args.min_confirmations, args.promotable), args.compact))
            return 0
        if args.action == "test":
            return run_test(root, args)
        state = snapshot(root, args.base)
        records = read_records(root)
        checks = []
        unavailable = None
        if args.github:
            try:
                checks = github_checks(args.github, state)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                unavailable = str(exc)
        view = project_view(root, state, records, checks)
        report = {"snapshot": state, **view}
        if args.github:
            report["ci_checks"] = checks
        if unavailable:
            report["ci_unavailable"] = unavailable
        if args.action == "check":
            report.pop("nodes")
            report.pop("edges")
            print(dump_json(report, args.compact))
            return 1 if view["diagnostics"] or view["decision_conflicts"] or view["artifact_conflicts"] or unavailable else 0
        if args.limit < 1 or args.hops < 1:
            raise ValueError("--limit and --hops must be positive")
        if args.action == "graph" and not args.query and not args.active_only:
            selected = view
        else:
            selected = focus(view, args.query, args.limit, hops=args.hops, active_only=args.active_only)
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
