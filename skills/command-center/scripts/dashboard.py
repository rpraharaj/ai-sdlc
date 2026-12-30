#!/usr/bin/env python3
"""Generate an offline-ready Software Factory Command Center HTML dashboard (stdlib only).

Usage (from product repository root):
  python3 .agents/skills/command-center/scripts/dashboard.py build [--root PATH] [--since 14d] [--output PATH] [--no-docs] [--open]
  python3 .agents/skills/command-center/scripts/dashboard.py serve [--root PATH] [--since 14d] [--port 0] [--no-docs] [--open]
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath

if sys.version_info < (3, 9):
    sys.exit("dashboard.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


DEFAULT_OUTPUT = ".agents/cache/command-center.html"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
CONTENT_SECURITY_POLICY = (
    "default-src 'self' 'unsafe-inline' data: blob:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)
MAX_DOCS = 120
MAX_DOC_BYTES = 64 * 1024
MAX_SHORTCUT_FILES = 600
MAX_SHORTCUTS = 60
SHORTCUT_RE = re.compile(r"\bshortcut\s*:\s*(.+)", re.I)
CODE_SCAN_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs",
    ".java", ".kt", ".cs", ".rb", ".php", ".swift", ".c", ".cpp", ".h", ".sql",
}

EMBEDDED_SECRET_RE = re.compile(
    r"(?:"
    r"(?:https?|postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqp|amqps)://[^/\s:@]+:[^/\s@]+@"
    r"|_authToken\s*=\s*\S+"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\bASIA[0-9A-Z]{16}\b"
    r"|\bdop_v1_[0-9a-f]{64}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{36}\b"
    r"|\bgithub_pat_[A-Za-z0-9_]{20,}\b"
    r"|\bglpat-[A-Za-z0-9_-]{20,}\b"
    r"|\bnpm_[A-Za-z0-9]{30,}\b"
    r"|\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{20,}\b"
    r"|\bsk-ant-[A-Za-z0-9_-]{20,}\b"
    r"|\bsk-(?:proj|admin)-[A-Za-z0-9_-]{20,}\b"
    r"|\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b"
    r"|\brk_(?:live|test)_[A-Za-z0-9]{16,}\b"
    r"|\bsk-[A-Za-z0-9]{20,}\b"
    r"|\bAIza[0-9A-Za-z_-]{35}\b"
    r"|\bya29\.[0-9A-Za-z_-]{20,}\b"
    r"|\bxai-[A-Za-z0-9]{20,}\b"
    r"|\bgsk_[A-Za-z0-9]{20,}\b"
    r"|\bhf_[A-Za-z0-9]{20,}\b"
    r"|\br8_[A-Za-z0-9]{20,}\b"
    r"|\bpplx-[A-Za-z0-9]{20,}\b"
    r"|\bdapi[0-9a-f]{32}\b"
    r"|\bsq0(?:atp|csp)-[A-Za-z0-9_-]{20,}\b"
    r"|\bshpat_[0-9a-f]{32}\b"
    r"|\bxox[baprs]-[A-Za-z0-9-]{10,}\b"
    r"|https://hooks\.slack\.com/services/T[A-Za-z0-9_]+/B[A-Za-z0-9_]+/[A-Za-z0-9_]+"
    r"|\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\b"
    r"|\bkey-[0-9a-f]{32}\b"
    r"|\b(?:SK|AC)[0-9a-f]{32}\b"
    r"|\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"
    r"|-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"
    r"|\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"
    r")"
)
RESOURCE_SECTIONS = (
    "mcps",
    "clis",
    "package_registries",
    "stack_boundaries",
    "datastores",
    "apis_and_contracts",
    "design_and_ui",
    "observability_and_flags",
    "related_repos",
    "artifacts",
    "session_context",
)


def is_secret_filename(path: Path) -> bool:
    name = path.name.lower()
    return (
        ((name == ".env" or name.startswith(".env.")) and name != ".env.example")
        or path.suffix.lower() in {".pem", ".p12", ".pfx", ".key", ".keystore"}
        or name in {
            "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa",
            "credentials", "credentials.json", "secrets.json", "keystore",
        }
    )


def redact_secrets(text: str) -> str:
    return EMBEDDED_SECRET_RE.sub("<REDACTED>", text)


def skills_root() -> Path:
    return Path(__file__).resolve().parents[2]


def run_json_helper_checked(
    script: Path, args: list[str], cwd: Path, timeout: int = 25
) -> tuple[dict | None, str | None]:
    if not script.is_file():
        return None, "helper missing"
    try:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            cwd=cwd,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"{script.name} {args[0] if args else ''}: {exc}".strip()
    raw = (proc.stdout or "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed, None
        except json.JSONDecodeError:
            pass
    if proc.returncode != 0:
        err_line = ((proc.stderr or "").strip().splitlines() or [f"exited {proc.returncode}"])[0]
        return None, redact_secrets(err_line)
    return None, "invalid helper output"


def run_json_helper(script: Path, args: list[str], cwd: Path, timeout: int = 25) -> dict | None:
    parsed, _ = run_json_helper_checked(script, args, cwd, timeout=timeout)
    return parsed


def parse_frontmatter(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, text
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
            continue
        key, rest = m.group(1), (m.group(2) or "").strip()
        if rest:
            meta[key] = _parse_scalar(rest)
        else:
            items: list = []
            while i < end and (lines[i].startswith("  ") or not lines[i].strip()):
                sub = lines[i].strip()
                i += 1
                if not sub or sub.startswith("#"):
                    continue
                if sub.startswith("- "):
                    entry_str = sub[2:].strip()
                    kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", entry_str)
                    if kv:
                        obj = {kv.group(1): _parse_scalar(kv.group(2))}
                        while i < end and lines[i].startswith("    "):
                            sub2 = lines[i].strip()
                            i += 1
                            kv2 = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", sub2)
                            if kv2:
                                obj[kv2.group(1)] = _parse_scalar(kv2.group(2))
                        items.append(obj)
                    else:
                        items.append(_parse_scalar(entry_str))
            meta[key] = items
    body = "\n".join(lines[end + 1:]).lstrip("\n")
    return meta, body


def _parse_scalar(raw: str):
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    if val == "[]":
        return []
    if val == "{}":
        return {}
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        return [_parse_scalar(p) for p in inner.split(",")] if inner else []
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False
    return val


def parse_resources_yaml(path: Path) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {sec: [] for sec in RESOURCE_SECTIONS}
    if not path.is_file() or path.is_symlink():
        return result
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return result
    section: str | None = None
    current: dict | None = None
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        top = re.match(r"^([a-z_]+):\s*(\[\])?\s*$", raw_line)
        if top:
            sec_name = top.group(1)
            section = sec_name if sec_name in result else None
            current = None
            continue
        if not section:
            continue
        if raw_line.startswith("  - "):
            item_text = raw_line[4:].strip()
            current = {}
            kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", item_text)
            if kv:
                current[kv.group(1)] = redact_secrets(str(_parse_scalar(kv.group(2))))
            result[section].append(current)
        elif raw_line.startswith("    ") and current is not None:
            kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", stripped)
            if kv:
                current[kv.group(1)] = redact_secrets(str(_parse_scalar(kv.group(2))))
    return result


def collect_documents(root: Path, stale_set: set[str], include_bodies: bool = True) -> list[dict]:
    candidates: list[Path] = []
    for name in ("AGENTS.md", "DESIGN.md"):
        p = root / name
        if p.is_file() and not p.is_symlink():
            candidates.append(p)
    for folder in ("context", "docs"):
        base = root / folder
        if base.is_dir() and not base.is_symlink():
            for p in sorted(base.rglob("*.md")):
                if p.is_symlink() or not p.is_file() or is_secret_filename(p):
                    continue
                try:
                    if not p.resolve().is_relative_to(root):
                        continue
                except OSError:
                    continue
                candidates.append(p)

    docs: list[dict] = []
    seen: set[str] = set()
    for path in candidates:
        if len(docs) >= MAX_DOCS:
            break
        rel = PurePosixPath(path.relative_to(root).as_posix()).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        try:
            raw_bytes = path.read_bytes()
        except OSError:
            continue
        truncated = len(raw_bytes) > MAX_DOC_BYTES
        text = raw_bytes[:MAX_DOC_BYTES].decode("utf-8", errors="replace")
        meta, body = parse_frontmatter(text)
        title = str(meta.get("title") or "").strip()
        if not title:
            hm = re.search(r"^#\s+(.+)$", body, re.M)
            title = hm.group(1).strip() if hm else rel
        entry: dict = {
            "path": rel,
            "title": redact_secrets(title),
            "type": str(meta.get("type") or ("context" if rel.startswith("context/") else "markdown")),
            "status": str(meta.get("status") or ""),
            "sdlc_id": str(meta.get("x-sdlc-id") or ""),
            "sources": meta.get("sources") if isinstance(meta.get("sources"), list) else [],
            "stale": rel in stale_set,
        }
        if include_bodies:
            safe_body = redact_secrets(body)
            if truncated:
                safe_body += "\n\n> _(Preview truncated at 64 KB — open the file directly for full content.)_"
            entry["body"] = safe_body
        docs.append(entry)
    return docs


def parse_pack_meta(root: Path) -> tuple[dict, str]:
    pack: dict = {}
    install_json = root / ".agents/ai-sdlc-install.json"
    if install_json.is_file() and not install_json.is_symlink():
        try:
            raw = json.loads(install_json.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                pack = {
                    "preset": raw.get("preset", "full"),
                    "navigation": bool(raw.get("navigation", False)),
                    "source_commit": str(raw.get("source_commit", ""))[:12],
                    "installed_at": raw.get("installed_at", ""),
                }
        except (OSError, json.JSONDecodeError):
            pack = {}
    gov_mode = "unconfigured"
    dr = root / "context/decision-rights.md"
    if dr.is_file() and not dr.is_symlink():
        try:
            txt = dr.read_text(encoding="utf-8", errors="replace")
            if "enterprise-multi-role" in txt and "solo-small-team" not in txt:
                gov_mode = "enterprise-multi-role"
            elif "solo-small-team" in txt and "enterprise-multi-role" not in txt:
                gov_mode = "solo-small-team"
            elif "(none yet)" not in txt:
                gov_mode = "configured"
        except OSError:
            pass
    return pack, gov_mode


def run_git_lines(root: Path, *args: str, timeout: int = 10) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=root,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
        )
        if proc.returncode != 0:
            return []
        return [line for line in proc.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        return []


def parse_agents_commands(root: Path) -> list[dict]:
    agents_md = root / "AGENTS.md"
    keys = ("Install", "Run", "Test", "Lint", "Typecheck", "Build", "Guarded acceptance tests")
    if not agents_md.is_file() or agents_md.is_symlink():
        return []
    try:
        text = agents_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    found: dict[str, dict] = {}
    pat = re.compile(
        r"^\s*-\s*\*\*(Install|Run|Test|Lint|Typecheck|Build|Guarded acceptance tests):\*\*\s*(.+?)\s*$",
        re.M,
    )
    for m in pat.finditer(text):
        name, val = m.group(1), redact_secrets(m.group(2).strip())
        low = val.lstrip("`").lower()
        if low.startswith("(unknown)") or low.split()[0].strip("`") == "unknown":
            status = "unknown"
        elif low.startswith("(none)") or low.startswith("n/a") or low.split()[0].strip("`") == "none":
            status = "none"
        else:
            status = "configured"
        found[name] = {"name": name, "value": val, "status": status}
    return [found[k] for k in keys if k in found]


def parse_markdown_tables(text: str) -> list[dict]:
    """Extract Markdown tables grouped under their nearest preceding ## heading."""
    tables: list[dict] = []
    lines = text.splitlines()
    heading = ""
    i = 0
    while i < len(lines):
        hm = re.match(r"^##\s+(.+)$", lines[i])
        if hm:
            heading = hm.group(1).strip()
            i += 1
            continue
        if "|" in lines[i] and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            parse_row = lambda r: [redact_secrets(c.strip()) for c in r.strip().strip("|").split("|")]
            headers = parse_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                cells = parse_row(lines[i])
                if any(c and c not in {"-", "(none yet)"} for c in cells):
                    rows.append({headers[idx]: (cells[idx] if idx < len(cells) else "") for idx in range(len(headers))})
                i += 1
            tables.append({"heading": heading, "headers": headers, "rows": rows})
            continue
        i += 1
    return tables


def parse_governance_and_raid(root: Path) -> dict:
    envs: list[dict] = []
    env_file = root / "context/environments.md"
    if env_file.is_file() and not env_file.is_symlink():
        for tbl in parse_markdown_tables(env_file.read_text(encoding="utf-8", errors="replace")):
            for row in tbl["rows"]:
                vals = [v for v in row.values() if v]
                if vals and not all(v.startswith("<") or v == "(none yet)" for v in vals):
                    envs.append(row)

    rights: list[dict] = []
    dr_file = root / "context/decision-rights.md"
    if dr_file.is_file() and not dr_file.is_symlink():
        for tbl in parse_markdown_tables(dr_file.read_text(encoding="utf-8", errors="replace")):
            for row in tbl["rows"]:
                vals = [v for v in row.values() if v]
                if vals and not all(v.startswith("<") or v == "(none yet)" for v in vals):
                    rights.append(row)

    raid: dict[str, list[dict]] = {"risks": [], "assumptions": [], "issues": [], "dependencies": []}
    raid_file = root / "docs/govern/raid.md"
    if raid_file.is_file() and not raid_file.is_symlink():
        for tbl in parse_markdown_tables(raid_file.read_text(encoding="utf-8", errors="replace")):
            key = tbl["heading"].strip().lower()
            if key in raid:
                for row in tbl["rows"]:
                    stmt = row.get("Statement") or row.get("We need") or ""
                    if stmt and not stmt.startswith("<"):
                        raid[key].append(row)

    return {
        "environments": envs[:15],
        "decision_rights": rights[:15],
        "raid": raid,
        "raid_open_counts": {
            k: sum(1 for r in rows if str(r.get("Status", "open")).lower() != "closed")
            for k, rows in raid.items()
        },
    }


def collect_releases_branches_velocity(root: Path, log_entries: list[dict]) -> dict:
    # Recent Git tags
    tags: list[dict] = []
    for line in run_git_lines(root, "tag", "--sort=-creatordate", "--format=%(refname:short)%09%(creatordate:iso-strict)")[:10]:
        parts = line.split("\t", 1)
        if len(parts) == 2:
            tags.append({"tag": parts[0], "at": parts[1]})
    commits_since_tag = None
    if tags:
        cnt_lines = run_git_lines(root, "rev-list", "--count", f"{tags[0]['tag']}..HEAD")
        if cnt_lines and cnt_lines[0].isdigit():
            commits_since_tag = int(cnt_lines[0])

    # Active branches (PII-free: ref name, committer date, track short)
    branches: list[dict] = []
    seen_br: set[str] = set()
    for line in run_git_lines(
        root,
        "for-each-ref",
        "--sort=-committerdate",
        "--format=%(refname:short)%09%(committerdate:iso-strict)%09%(upstream:trackshort)",
        "refs/heads",
        "refs/remotes/origin",
    ):
        parts = line.split("\t", 2)
        if len(parts) < 2:
            continue
        name = parts[0]
        at = parts[1]
        track = parts[2] if len(parts) > 2 else ""
        if name.endswith("/HEAD") or name in seen_br:
            continue
        seen_br.add(name)
        branches.append({"name": name, "at": at, "track": track or ""})
        if len(branches) >= 15:
            break

    # 14-day daily velocity (Git commits + project memory events)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    days = [(today - datetime.timedelta(days=offset)).isoformat() for offset in range(13, -1, -1)]
    commit_counts = {d: 0 for d in days}
    event_counts = {d: 0 for d in days}
    for line in run_git_lines(root, "log", "--since=14 days ago", "--format=%cI"):
        day = line[:10]
        if day in commit_counts:
            commit_counts[day] += 1
    for ev in log_entries:
        day = str(ev.get("at") or "")[:10]
        if day in event_counts:
            event_counts[day] += 1
    velocity = [{"date": d, "commits": commit_counts[d], "events": event_counts[d]} for d in days]
    return {
        "tags": tags,
        "commits_since_last_tag": commits_since_tag,
        "branches": branches,
        "velocity_14d": velocity,
    }


def scan_shortcuts(root: Path) -> list[dict]:
    """Scan tracked non-secret source files for `shortcut: <ceiling>, <trigger>` debt markers."""
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "ls-files", "-z"],
            cwd=root, capture_output=True, timeout=10,
        )
        rels = [os.fsdecode(item) for item in proc.stdout.split(b"\0") if item] if proc.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        rels = []
    hits: list[dict] = []
    scanned = 0
    for rel in rels:
        if scanned >= MAX_SHORTCUT_FILES or len(hits) >= MAX_SHORTCUTS:
            break
        if rel.startswith((".agents/", "docs/", "context/")):
            continue
        p = root / rel
        if p.suffix.lower() not in CODE_SCAN_EXTS or p.is_symlink() or not p.is_file() or is_secret_filename(p):
            continue
        try:
            if not p.resolve().is_relative_to(root) or p.stat().st_size > 256 * 1024:
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        scanned += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            m = SHORTCUT_RE.search(line)
            if not m:
                continue
            note = redact_secrets(m.group(1).strip().rstrip("*/").strip())
            if not note:
                continue
            has_trigger = ("," in note) or bool(re.search(r"\b(when|until|revisit|trigger|after)\b", note, re.I))
            hits.append({
                "path": rel,
                "line": lineno,
                "note": note[:220],
                "has_trigger": has_trigger,
            })
            if len(hits) >= MAX_SHORTCUTS:
                break
    return hits


def build_pipeline(root: Path, docs: list[dict], tasks: list[dict], resources: dict[str, list[dict]]) -> list[dict]:
    def find_match(types: set[str], path_hints: tuple[str, ...] = ()) -> dict | None:
        for d in docs:
            if d["type"] in types:
                return d
        for d in docs:
            low = d["path"].lower()
            if any(h in low for h in path_hints):
                return d
        return None

    def slot(label: str, types: set[str], hints: tuple[str, ...], create_prompt: str) -> dict:
        hit = find_match(types, hints)
        if not hit:
            return {"label": label, "state": "missing", "path": None, "stale": False, "create_prompt": create_prompt}
        st = hit.get("status") or "draft"
        return {"label": label, "state": st, "path": hit["path"], "stale": bool(hit.get("stale")), "create_prompt": create_prompt}

    has_resources = any(len(v) > 0 for v in resources.values())
    active_tasks = [t for t in tasks if t.get("status") != "withdrawn"]
    task_done = sum(1 for t in active_tasks if t.get("status") == "done")
    task_slot = {
        "label": f"Dev Tasks ({task_done}/{len(active_tasks)})" if active_tasks else "Dev Tasks",
        "state": ("done" if active_tasks and task_done == len(active_tasks) else ("in_progress" if active_tasks else "missing")),
        "path": tasks[0]["path"] if tasks else None,
        "stale": False,
        "create_prompt": "Break the current design into ordered dev tasks using write-dev-tasks.",
    }
    res_slot = {
        "label": "Resources YAML",
        "state": "stable" if has_resources else ("draft" if (root / "context/resources.yaml").is_file() else "missing"),
        "path": None,
        "stale": False,
        "create_prompt": "Help me populate context/resources.yaml with my stack boundaries, registries, and connected tools.",
    }

    stages = [
        {
            "code": "10",
            "label": "Discover",
            "artifacts": [
                slot("Vision", {"vision"}, ("vision.md",), "Create a concise product Vision document (docs/discover/vision.md)."),
                slot("Discovery", {"discover"}, ("opportunity", "discovery"), "Synthesize discovery or opportunity brief for this product."),
            ],
        },
        {
            "code": "20",
            "label": "Shape",
            "artifacts": [
                slot("PRD", {"prd"}, ("prd",), "Draft the PRD for this product using write-prd."),
                slot("Requirements", {"requirements", "feature-spec"}, ("requirement", "feature"), "Write testable requirements (R-IDs & scenarios) using write-requirements."),
                task_slot,
            ],
        },
        {
            "code": "30",
            "label": "Design",
            "artifacts": [
                slot("Architecture", {"architecture", "design"}, ("architecture", "design/"), "Write the system architecture using write-architecture."),
                slot("Design System", {"design-system"}, ("design.md",), "Create DESIGN.md visual design system using write-design-system."),
                slot("Data Model", {"data-model"}, ("logical-model", "data/"), "Create the logical data model using write-data-model."),
                slot("Threat Model", {"threat-model"}, ("threat-model",), "Create a living threat model using security-pass."),
                slot("Contracts / NFR", {"contract", "nfr"}, ("contract", "nfr"), "Define API contracts and NFR budgets using write-integration-contract and write-nfr."),
            ],
        },
        {
            "code": "40",
            "label": "Build",
            "artifacts": [
                slot("Dev Guidelines", {"guidelines"}, ("dev-guidelines",), "Create docs/engineering/dev-guidelines.md for frontend/backend standards."),
                slot("Codebase Eval", {"evaluation"}, ("baseline-evaluation",), "Run onboard-codebase to map the repository and God Nodes."),
            ],
        },
        {
            "code": "50",
            "label": "Verify",
            "artifacts": [
                slot("QA / Test Plan", {"qa"}, ("test-plan", "test-strategy", "qa/"), "Write a test strategy or test plan using write-test-strategy."),
            ],
        },
        {
            "code": "60",
            "label": "Release",
            "artifacts": [
                slot("Runbook", {"runbook"}, ("runbook",), "Write an operational runbook using write-runbook."),
                slot("Rollback Plan", {"rollback"}, ("rollback",), "Create a rollback plan using plan-rollback."),
            ],
        },
        {
            "code": "70",
            "label": "Govern",
            "artifacts": [
                slot("Context", {"context"}, ("context/glossary.md", "context/"), "Set up project context using setup-context."),
                res_slot,
                slot("Project Wiki", {"wiki"}, ("docs/wiki/index.md", "docs/wiki/"), "Create or sync our living Project Wiki under docs/wiki/ using project-wiki."),
                slot("RAID / Status", {"govern"}, ("raid.md", "status-"), "Update the RAID log or status report using update-raid."),
            ],
        },
    ]
    for st in stages:
        st["present_count"] = sum(1 for a in st["artifacts"] if a["state"] != "missing")
    return stages


def collect_wiki_data(root: Path, documents: list[dict], stale_sources: list) -> dict:
    """Aggregate docs/wiki/ home, persona guides, capability pages, stale alerts, and BR-* business rules."""
    stale_by_doc: dict[str, list[str]] = {}
    for item in stale_sources or []:
        if isinstance(item, dict) and item.get("doc"):
            stale_by_doc.setdefault(str(item["doc"]), []).append(
                f"{item.get('source', '')} ({item.get('current_revision', 'changed')})"
            )
        elif isinstance(item, str) and ":" in item:
            doc_p, rest = item.split(":", 1)
            stale_by_doc.setdefault(doc_p.strip(), []).append(rest.strip())

    home = None
    personas: list[dict] = []
    capabilities: list[dict] = []
    business_rules: list[dict] = []
    br_re = re.compile(r"^BR-[A-Za-z0-9_-]+$")

    for doc in documents:
        rel = doc["path"]
        if not rel.startswith("docs/wiki/"):
            continue
        raw_path = root / rel
        raw_text = ""
        if raw_path.is_file() and not raw_path.is_symlink():
            try:
                raw_text = redact_secrets(raw_path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                raw_text = ""
        _, body = parse_frontmatter(raw_text) if raw_text else ({}, doc.get("body") or "")
        stale_reasons = stale_by_doc.get(rel, [])

        if rel == "docs/wiki/index.md":
            home = {"path": rel, "title": doc["title"], "status": doc["status"] or "draft", "stale_reasons": stale_reasons}
        elif rel.startswith("docs/wiki/personas/"):
            personas.append({
                "path": rel,
                "slug": Path(rel).stem,
                "title": doc["title"],
                "status": doc["status"] or "draft",
                "stale_reasons": stale_reasons,
            })
        elif rel.startswith("docs/wiki/capabilities/") and not rel.endswith("/_index.md"):
            m_life = re.search(r"^\s*-\s*\*\*Lifecycle status:\*\*\s*(.+)$", body, re.M)
            m_owner = re.search(r"^\s*-\s*\*\*Owner:\*\*\s*(.+)$", body, re.M)
            lifecycle = m_life.group(1).strip().strip("`") if m_life else (doc["status"] or "draft")
            if "|" in lifecycle:
                lifecycle = doc["status"] or "draft"
            owner = m_owner.group(1).strip().strip("`") if m_owner else "unassigned"
            cap_rules = 0
            for tbl in parse_markdown_tables(body):
                for row in tbl["rows"]:
                    rid = (row.get("Rule ID") or row.get("Id") or "").strip().strip("`")
                    if br_re.fullmatch(rid):
                        cap_rules += 1
                        business_rules.append({
                            "id": rid,
                            "rule": row.get("Business Rule") or row.get("Statement") or row.get("Rule") or "",
                            "verification": (row.get("Verification") or "UNVERIFIED").strip().strip("`"),
                            "enforced_in": row.get("Enforced in (Code / Test)") or row.get("Source") or "",
                            "capability": doc["title"].replace("Capability:", "").strip(),
                            "path": rel,
                        })
            capabilities.append({
                "path": rel,
                "slug": Path(rel).stem,
                "title": doc["title"].replace("Capability:", "").strip(),
                "lifecycle": lifecycle,
                "owner": owner,
                "status": doc["status"] or "draft",
                "rules_count": cap_rules,
                "stale_reasons": stale_reasons,
            })

    # Also collect any Planned/Undocumented capabilities listed in capabilities/_index.md that don't have a page yet
    cap_index = root / "docs/wiki/capabilities/_index.md"
    existing_slugs = {c["slug"] for c in capabilities}
    if cap_index.is_file() and not cap_index.is_symlink():
        try:
            idx_text = redact_secrets(cap_index.read_text(encoding="utf-8", errors="replace"))
            for tbl in parse_markdown_tables(idx_text):
                for row in tbl["rows"]:
                    name = (row.get("Capability") or "").strip().strip("`")
                    if not name or name.startswith("<"):
                        continue
                    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                    if slug and slug not in existing_slugs:
                        capabilities.append({
                            "path": None,
                            "slug": slug,
                            "title": name,
                            "lifecycle": (row.get("Status") or "Planned").strip().strip("`"),
                            "owner": (row.get("Owner") or "unassigned").strip().strip("`"),
                            "status": "planned",
                            "rules_count": 0,
                            "stale_reasons": [],
                            "summary": (row.get("Summary") or "").strip(),
                        })
        except OSError:
            pass

    stale_wiki_pages = [
        {"path": p, "reasons": reasons}
        for p, reasons in sorted(stale_by_doc.items())
        if p.startswith("docs/wiki/")
    ]
    return {
        "home": home,
        "personas": personas,
        "capabilities": capabilities,
        "business_rules": business_rules,
        "stale_pages": stale_wiki_pages,
    }


def collect_payload(root: Path, since: str = "14d", include_docs: bool = True, mode: str = "snapshot") -> dict:
    sroot = skills_root()
    mem_script = sroot / "project-memory/scripts/memory.py"
    wg_script = sroot / "project-memory/scripts/work_graph.py"
    scan_script = sroot / "onboard-codebase/scripts/scan_repo.py"
    doc_script = sroot / "pack-doctor/scripts/doctor.py"

    helper_errors: list[dict[str, str]] = []

    def _run_checked(label: str, script: Path, args: list[str], timeout: int = 25) -> dict:
        data, err = run_json_helper_checked(script, args, root, timeout=timeout)
        if err:
            helper_errors.append({"helper": label, "error": err})
        return data or {}

    resume = _run_checked("memory.py resume", mem_script, ["resume", "--since", since, "--limit", "40", "--compact"])
    log_all = _run_checked("memory.py log", mem_script, ["log", "--kind", "all", "--since", since, "--limit", "100", "--include-commits", "--compact"])
    lessons = run_json_helper(mem_script, ["lessons", "--compact"], root) or {"min_confirmations": 3, "lessons": []}
    memory_stats = run_json_helper(mem_script, ["stats", "--since", since, "--compact"], root) or {}
    log_all["lessons"] = lessons
    log_all["stats"] = memory_stats

    wg_validate = _run_checked("work_graph.py validate", wg_script, ["validate", "--root", str(root), "--compact"])
    wg_next = _run_checked("work_graph.py next", wg_script, ["next", "--compact"])
    dispatch = _run_checked("work_graph.py dispatch", wg_script, ["dispatch", "--compact"], timeout=100)
    closeout = _run_checked("doctor.py closeout", doc_script, ["closeout", "--compact"], timeout=100)
    context = _run_checked("doctor.py readiness", doc_script, ["readiness", "--scope", "release", "--compact"])
    wg_cov_raw = _run_checked("work_graph.py coverage", wg_script, ["coverage", "--compact"])
    wg_view = _run_checked("work_graph.py view", wg_script, ["view", "--format", "json", "--compact"])
    verification = wg_view.get("verification", {})
    current = set(verification.get("verified_tasks", []))

    tasks_dict = wg_view.get("tasks") if isinstance(wg_view.get("tasks"), dict) else {}
    tasks = list(tasks_dict.values())
    cov_items = wg_cov_raw.get("items") if isinstance(wg_cov_raw.get("items"), list) else []
    coverage = {
        "total_items": wg_cov_raw.get("total_items", len(cov_items)),
        "covered": wg_cov_raw.get("covered", 0),
        "completed": wg_cov_raw.get("completed", 0),
        "verified": sum(bool(current.intersection(item.get("verified_by", []))) for item in cov_items),
        "outline": wg_cov_raw.get("outline", []),
        "deferred": wg_cov_raw.get("deferred", []),
        "withdrawn": wg_cov_raw.get("withdrawn", []),
        "requirements": [
            {
                "id": item.get("id"),
                "source": item.get("source"),
                "status": "deferred" if item.get("deferred") else item.get("status", "active"),
                "covered": bool(item.get("covered_by")),
                "verified": bool(current.intersection(item.get("verified_by", []))),
                "covered_by": item.get("covered_by", []),
                "verified_by": sorted(current.intersection(item.get("verified_by", []))),
            }
            for item in cov_items
        ],
    }

    scan_raw = run_json_helper(scan_script, ["scan", "--root", str(root), "--compact"], root, timeout=30) or {}
    # Inspect only the next eligible packet. Never embed task bodies or memory excerpts here.
    health = wg_validate.get("context_health", {})
    if health:
        health["orphaned_requirements"] = [r["id"] for r in cov_items if r["id"].startswith("R-") and not r.get("covered_by")
                                            and not r.get("deferred") and r.get("status") != "outline"]
        health["unknown_links"] = scan_raw.get("summary", {}).get("unknown_links")
        health["scan_truncated"] = scan_raw.get("truncated")
        candidates = wg_next.get("recommended") or []
        if candidates:
            tid = candidates[0]["id"]
            packet, failure = run_json_helper_checked(wg_script, ["packet", tid, "--compact"], root)
            health["packet"] = {"task": tid, "error": failure, "budget": (packet or {}).get("budget_tokens"),
                                **(packet or {}).get("context_usage", {})}
    codebase = {
        "summary": scan_raw.get("summary", {}),
        "god_nodes": (scan_raw.get("god_nodes") or [])[:15],
        "clusters": (scan_raw.get("clusters") or [])[:12],
        "area_edges": (scan_raw.get("area_edges") or [])[:30],
        "hotspots": (scan_raw.get("hotspots") or [])[:12],
        "untested_areas": (scan_raw.get("untested_areas") or [])[:20],
        "ci_workflows": (scan_raw.get("ci_workflows") or [])[:20],
        "ci_drift": (scan_raw.get("ci_drift") or [])[:15],
        "resource_clues": scan_raw.get("resource_clues", {}),
    }

    doctor = run_json_helper(doc_script, ["check", "--root", str(root), "--compact"], root) or {"status": "unavailable", "findings": [], "counts": {}}
    resources = parse_resources_yaml(root / "context/resources.yaml")
    stale_sources_list = wg_validate.get("stale_sources") or []
    stale_set = set(
        item.get("path") if isinstance(item, dict) else str(item)
        for item in (wg_validate.get("stale_docs") or [])
    ) | {
        item.get("doc") if isinstance(item, dict) else item.split(":", 1)[0].strip()
        for item in stale_sources_list
        if isinstance(item, (dict, str))
    }
    documents = collect_documents(root, stale_set, include_bodies=include_docs)
    wiki = collect_wiki_data(root, documents, stale_sources_list)
    pipeline = build_pipeline(root, documents, tasks, resources)
    pack_meta, gov_mode = parse_pack_meta(root)
    commands = parse_agents_commands(root)
    governance = parse_governance_and_raid(root)
    log_entries = log_all.get("entries") if isinstance(log_all.get("entries"), list) else []
    git_pulse = collect_releases_branches_velocity(root, log_entries)
    shortcuts = scan_shortcuts(root)
    test_runs = [e for e in log_entries if e.get("kind") == "test-run"][:30]

    return {
        "meta": {
            "repo_name": root.name,
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "mode": mode,
            "since": since,
            "pack": pack_meta,
            "governance_mode": gov_mode,
        },
        "resume": resume,
        "logs": log_all,
        "delivery": {
            "dispatch": {k: dispatch.get(k) for k in ("stage", "action", "summary", "human_gate", "gate_reason")},
            "artifact_plan": wg_view.get("artifact_plan", {}),
            "verification": verification,
            "context": context,
            "closeout": closeout.get("status", "unavailable"),
            "blockers": [item["summary"] for item in closeout.get("items", [])],
        },
        "work_graph": {
            "validate": wg_validate,
            "next": wg_next,
            "coverage": coverage,
            "tasks": tasks,
        },
        "wiki": wiki,
        "quality": {
            "context_health": health,
            "commands": commands,
            "test_runs": test_runs,
            "shortcuts": shortcuts,
            "ci_workflows": codebase["ci_workflows"],
            "ci_drift": codebase["ci_drift"],
        },
        "governance": governance,
        "git_pulse": git_pulse,
        "codebase": codebase,
        "doctor": doctor,
        "helper_errors": helper_errors,
        "resources": resources,
        "pipeline": pipeline,
        "documents": documents,
    }


def is_allowed_loopback_host(host_header: str) -> bool:
    """Return True only when an HTTP Host header names a loopback host (blocking DNS rebinding)."""
    raw = str(host_header or "").strip()
    if not raw or any(ch.isspace() for ch in raw) or "@" in raw or "/" in raw:
        return False
    port_str: str | None = None
    if raw.startswith("["):
        end = raw.find("]")
        if end == -1:
            return False
        hostname = raw[1:end]
        if hostname != "::1":
            return False
        rest = raw[end + 1:]
        if rest:
            if not rest.startswith(":") or not rest[1:]:
                return False
            port_str = rest[1:]
    elif raw.lower() == "::1":
        hostname = "::1"
    else:
        if raw.count(":") > 1:
            return False
        if ":" in raw:
            hostname, port_str = raw.split(":", 1)
            if not port_str:
                return False
        else:
            hostname = raw
    if port_str is not None:
        if not port_str.isdigit() or not (1 <= int(port_str) <= 65535):
            return False
    return hostname.lower() in LOOPBACK_HOSTS


def _atomic_write_text(dest: Path, text: str) -> None:
    """Write via a same-directory temp file + fsync + os.replace so interrupted builds never truncate HTML."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=dest.parent)
    tmp_path = Path(tmp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            try:
                os.fsync(stream.fileno())
            except OSError:
                pass
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def render_html(payload: dict) -> str:
    template_path = Path(__file__).resolve().parents[1] / "assets/template.html"
    template = template_path.read_text(encoding="utf-8")
    # Escape HTML-sensitive characters and JS line separators so no untrusted string can break out of <script>
    safe_json = (
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    return template.replace("__CC_DATA_JSON__", safe_json, 1)


def write_dashboard(root: Path, output_path: Path, since: str, include_docs: bool) -> dict:
    payload = collect_payload(root, since=since, include_docs=include_docs, mode="snapshot")
    html = render_html(payload)
    _atomic_write_text(output_path, html)
    return {
        "output": str(output_path),
        "repo": payload["meta"]["repo_name"],
        "generated_at": payload["meta"]["generated_at"],
        "counts": {
            "tasks": len(payload["work_graph"]["tasks"]),
            "open_issues": len(payload["resume"].get("open_issues") or []),
            "open_bugs": len(payload["resume"].get("open_bugs") or []),
            "active_decisions": len(payload["resume"].get("active_decisions") or []),
            "documents": len(payload["documents"]),
            "doctor_status": payload["doctor"].get("status", "unknown"),
            "helper_errors": len(payload.get("helper_errors") or []),
        },
    }


def serve_dashboard(root: Path, since: str, port: int, include_docs: bool, open_browser: bool) -> int:
    class Handler(BaseHTTPRequestHandler):
        def _send_security_headers(self) -> None:
            self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")

        def _reject_mutating(self) -> None:
            self.send_error(HTTPStatus.METHOD_NOT_ALLOWED, "Command Center server is read-only")

        do_POST = _reject_mutating
        do_PUT = _reject_mutating
        do_DELETE = _reject_mutating
        do_PATCH = _reject_mutating

        def do_GET(self):
            if not is_allowed_loopback_host(self.headers.get("Host", "")):
                self.send_error(HTTPStatus.FORBIDDEN, "Loopback Host header required")
                return
            if self.path in {"/", "/index.html"}:
                payload = collect_payload(root, since=since, include_docs=include_docs, mode="live")
                body = render_html(payload).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/data":
                payload = collect_payload(root, since=since, include_docs=include_docs, mode="live")
                body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(HTTPStatus.NOT_FOUND)

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(json.dumps({"mode": "live", "url": url, "root": str(root)}), flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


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

    p_build = sub.add_parser("build", help="generate a single-file offline Command Center HTML snapshot")
    p_build.add_argument("--root", type=Path, default=Path.cwd())
    p_build.add_argument("--since", default="14d", help="build log & commit time window (e.g. 24h, 7d, 14d, 30d, all)")
    p_build.add_argument("--output", type=Path, help=f"output HTML path (default: {DEFAULT_OUTPUT} inside --root)")
    p_build.add_argument("--no-docs", action="store_true", help="omit full Markdown document bodies for lightweight/executive exports")
    p_build.add_argument("--open", action="store_true", help="open the generated HTML file in the default browser")
    p_build.add_argument("--compact", action="store_true")

    p_serve = sub.add_parser("serve", help="run a loopback-only live-refresh Command Center server on 127.0.0.1")
    p_serve.add_argument("--root", type=Path, default=Path.cwd())
    p_serve.add_argument("--since", default="14d")
    p_serve.add_argument("--port", type=int, default=0, help="loopback port (0 picks an available port)")
    p_serve.add_argument("--no-docs", action="store_true")
    p_serve.add_argument("--open", action="store_true")

    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"command-center: root directory does not exist: {root}", file=sys.stderr)
        return 2

    if args.cmd == "build":
        out = args.output.resolve() if args.output else (root / DEFAULT_OUTPUT)
        summary = write_dashboard(root, out, since=args.since, include_docs=not args.no_docs)
        print(json.dumps(summary, separators=(",", ":") if args.compact else None, indent=None if args.compact else 2))
        if args.open:
            webbrowser.open(out.as_uri())
        return 0

    return serve_dashboard(root, since=args.since, port=args.port, include_docs=not args.no_docs, open_browser=args.open)


if __name__ == "__main__":
    sys.exit(main())
