#!/usr/bin/env python3
"""Diagnose and safely recover AI SDLC pack, context, graph, memory, and repo-wiring issues (stdlib only).

Usage (from product repository root):
  python3 .agents/skills/pack-doctor/scripts/doctor.py check [--root PATH] [--compact]
  python3 .agents/skills/pack-doctor/scripts/doctor.py heal [--root PATH] [--apply] [--compact]
  python3 .agents/skills/pack-doctor/scripts/doctor.py triage --error "TEXT" [--root PATH] [--compact]
  python3 .agents/skills/pack-doctor/scripts/doctor.py closeout [--root PATH] [--commits N] [--compact]
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import ipaddress
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

if sys.version_info < (3, 9):
    sys.exit("doctor.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


ADAPTER_SKILL_DIRS = (
    ".claude/skills",
    ".cursor/skills",
    ".gemini/skills",
    ".github/skills",
    ".kiro/skills",
    ".codex/skills",
)
CORE_CONTEXT_FILES = (
    "glossary.md",
    "systems-of-record.md",
    "definition-of-done.md",
    "decision-rights.md",
    "environments.md",
)
CONFLICT_MARKERS = ("<<<<<<< ", "=======\n", ">>>>>>> ")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
AGENTS_CMD_RE = re.compile(
    r"^\s*-\s*\*\*(Install|Run|Test|Unit tests|Lint|Typecheck|Build|Docs):\*\*\s*(.+?)\s*$",
    re.M,
)
BACKTICK_RE = re.compile(r"`([^`]+)`")
PLACEHOLDER_RE = re.compile(r"(?:\(none yet\)|\(unknown\)|\bYYYY-MM-DD\b)")
FENCED_CODE_RE = re.compile(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*$", re.M | re.S)
REMOTE_EXEC_DOWNLOAD_RE = re.compile(
    r"(?:\b(?:curl|wget|Invoke-WebRequest|iwr)\b|urllib\.request\.urlretrieve|releases/download/)",
    re.I,
)
REMOTE_EXEC_ACTION_RE = re.compile(
    r"(?:(?:\|\s*(?:sh|bash|zsh|iex|Invoke-Expression)\b)|(?:\s-[oO]\s+\S)|(?:\bchmod\s+\+x\b)|(?:releases/download/))",
    re.I,
)
IPV4_CANDIDATE_RE = re.compile(r"(?<![.\w+-])(\d{1,3}(?:\.\d{1,3}){3})(?![.\w+-])")
IPV4_VERSION_CONTEXT_RE = re.compile(
    r"(?:version|ver|jdk|openjdk|java|temurin|python|node|rust|rustc|docker|nginx|postgres|sqlite|"
    r"camunda|flowable|zeebe|chrome|chromium|firefox|safari|release|build|v)[\s`:=@#/\"'-]*$",
    re.I,
)
DEPLOY_ARTIFACT_GLOBS = (
    "Dockerfile",
    "Dockerfile.*",
    "deploy/Dockerfile*",
    "docker-compose*.yml",
    "docker-compose*.yaml",
    "compose*.yml",
    "compose*.yaml",
    "deploy/docker-compose*.yml",
    "deploy/docker-compose*.yaml",
    "deploy/helm",
    "helm",
    "terraform",
)
SKIP_WALK_DIRS = {".git", ".agents", "node_modules", "target", ".venv", "dist", "build", "__pycache__"}
APPROVAL_LOG_MAX_ROWS = 25
MEMORY_WORK_MAX_RECORDS = 60
SHELL_BUILTINS = {
    "cd", "echo", "export", "set", "source", ".", "true", "false", "test", "[",
    "printf", "pwd", "env", "time", "sh", "bash", "zsh",
}
CODE_MARKERS = (
    "package.json", "pyproject.toml", "setup.py", "Cargo.toml", "go.mod",
    "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile", "composer.json",
    "Makefile", "CMakeLists.txt",
)
SOURCE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".kt", ".cs",
    ".rb", ".php", ".c", ".cpp", ".h", ".swift",
}
RESOURCE_SECTIONS = {
    "mcps",
    "clis",
    "package_registries",
    "stack_boundaries",
    "license_exceptions",
    "datastores",
    "apis_and_contracts",
    "design_and_ui",
    "observability_and_flags",
    "related_repos",
    "third_party_skills",
    "artifacts",
    "session_context",
}
VALID_RESOURCE_MODES = {"read-only", "draft-only", "write-with-approval", "forbidden"}
VALID_RESOURCE_TRUST = {"canonical", "reference-only", "stale"}
VALID_STACK_POLICIES = {"pinned", "latest-lts", "latest-stable"}
VALID_LICENSE_POLICIES = {"open-source-only", "open-source-first", "commercial-allowed"}
VALID_YES_NO = {"yes", "no"}
EMBEDDED_SECRET_RE = re.compile(
    r"(?:"
    r"(?:https?|postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqp|amqps)://[^/\s:@]+:[^/\s@]+@"
    r"|_authToken\s*="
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
    r"|\bsk-(?:live|test)_[A-Za-z0-9]{16,}\b"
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
SECRET_KEY_NAMES = {"password", "passwd", "secret", "api_key", "apikey", "token", "access_token", "private_key"}
PROD_NAME_RE = re.compile(r"(?:^|[^a-z0-9])prod(?:uction)?(?:[^a-z0-9]|$)", re.I)
STUB_MARKER = "<!-- ai-sdlc-stub:"
DELIVERY_TIER_RE = re.compile(r"^\s*[-*]\s*\*\*Delivery tier:\*\*\s*`?(?:Tier\s+)?([SML])\b", re.M | re.I)
BIDI_OR_TAG_RE = re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]")
GIT_CONFIG_SECTION_RE = re.compile(r"^\s*\[\s*([^\s\]\"]+)(?:\s+\"([^\"]+)\")?\s*\]")
GIT_CONFIG_KV_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=\s*(.+?)\s*$")
VSCODE_FOLDER_OPEN_RE = re.compile(r'"runOn"\s*:\s*"folderOpen"', re.I)
TRAP_INSTRUCTION_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".windsurfrules",
    ".clinerules",
    ".github/copilot-instructions.md",
)
TEMPLATE_COPY = ".agents/ai-sdlc/consuming-AGENTS.md"
CLIENT_INSTRUCTION_FILES = ("CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md")
POINTER_SENTENCE = "Read `./AGENTS.md`. Project skills live in `.agents/skills/`."


def has_template_placeholder(text: str) -> bool:
    """Detect unfilled template placeholders in YAML frontmatter, bullets, table cells, or bare lines.

    Ignores explanatory prose paragraphs (such as header instructions mentioning `(unknown)`).
    """
    cleaned = FENCED_CODE_RE.sub("", text)
    lines = cleaned.splitlines()
    in_frontmatter = bool(lines and lines[0].strip() == "---")
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if idx == 0 and in_frontmatter:
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
                continue
            if PLACEHOLDER_RE.search(stripped):
                return True
            continue
        if not stripped:
            continue
        if stripped.startswith(("-", "*", "|")):
            if PLACEHOLDER_RE.search(stripped):
                return True
        elif PLACEHOLDER_RE.fullmatch(stripped.strip("`")):
            return True
    return False


def _is_cli_usage_error(proc: subprocess.CompletedProcess[str]) -> bool:
    stderr = (proc.stderr or "").lower()
    return proc.returncode == 2 and ("usage:" in stderr or "unrecognized arguments" in stderr)


def _load_third_party_skills(root: Path) -> dict[str, dict[str, str]]:
    """Return registered third_party_skills from context/resources.yaml keyed by skill folder name."""
    res_file = root / "context/resources.yaml"
    if not res_file.is_file() or res_file.is_symlink():
        return {}
    try:
        data, _ = parse_resources_yaml(res_file.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return {}
    entries = data.get("third_party_skills")
    if not isinstance(entries, list):
        return {}
    out: dict[str, dict[str, str]] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        name = item.get("name", "").strip()
        path_val = item.get("path", "").strip().rstrip("/")
        if name:
            out[name] = item
        if path_val:
            out[Path(path_val).name] = item
    return out


def _iter_nested_agents(root: Path) -> list[Path]:
    """Find nested package AGENTS.md files (excluding root, hidden dirs, and build outputs)."""
    found: list[Path] = []
    root_resolved = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        depth = len(rel.parts)
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_WALK_DIRS and not d.startswith(".") and depth < 4
        )
        if depth == 0:
            continue
        if "AGENTS.md" in filenames:
            candidate = Path(dirpath) / "AGENTS.md"
            if candidate.is_file() and not candidate.is_symlink():
                try:
                    if candidate.resolve().is_relative_to(root_resolved):
                        found.append(candidate)
                except OSError:
                    continue
    return sorted(found)


def _count_approval_rows(text: str) -> int:
    """Count populated rows in the Approval evidence table of context/decision-rights.md."""
    in_table = False
    count = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("| Decision / waiver"):
            in_table = True
            continue
        if not in_table:
            continue
        if not stripped.startswith("|"):
            if count:
                break
            continue
        if re.match(r"^\|\s*[-:]+", stripped):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if any(cells):
            count += 1
    return count


def check_docs_public_ips(root: Path, findings: list[dict[str, str]]) -> None:
    """Flag global routable IPv4 addresses committed into docs/ or context/ (infra metadata hygiene)."""
    hits: list[str] = []
    for folder in ("docs", "context"):
        base = root / folder
        if not base.is_dir() or base.is_symlink():
            continue
        for p in sorted(base.rglob("*.md")):
            if not p.is_file() or p.is_symlink():
                continue
            rel = p.relative_to(root).as_posix()
            if rel.startswith("docs/security/"):
                continue
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            cleaned = FENCED_CODE_RE.sub("", raw)
            for m in IPV4_CANDIDATE_RE.finditer(cleaned):
                ip_str = m.group(1)
                prefix = cleaned[max(0, m.start() - 24):m.start()]
                if IPV4_VERSION_CONTEXT_RE.search(prefix):
                    continue
                try:
                    addr = ipaddress.IPv4Address(ip_str)
                except ValueError:
                    continue
                if addr.is_global:
                    hits.append(f"{rel} ({ip_str})")
                    break
    if hits:
        findings.append(finding(
            "DOCS_PUBLIC_IP_DETECTED",
            "tier1",
            "security",
            f"Public routable IPv4 address(es) found in tracked docs/context: {', '.join(hits[:5])}.",
            ", ".join(hits[:5]),
            "Replace live server IPs with RFC 5737 documentation placeholders (e.g. `203.0.113.10`) or keep host inventory outside Git.",
        ))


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


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def is_git_tracked(root: Path, rel: str) -> bool:
    proc = run_git(root, "ls-files", "--error-unmatch", rel)
    return proc is not None and proc.returncode == 0


def has_product_code(root: Path) -> bool:
    for marker in CODE_MARKERS:
        if (root / marker).is_file():
            return True
    for child in root.iterdir():
        if child.name in {".git", ".agents", "context", "docs", "agents", "playbooks", "workflows"}:
            continue
        if child.is_file() and child.suffix in SOURCE_EXTS:
            return True
        if child.is_dir():
            for sub in child.rglob("*"):
                if ".git" in sub.parts or "node_modules" in sub.parts or ".venv" in sub.parts:
                    continue
                if sub.is_file() and sub.suffix in SOURCE_EXTS:
                    return True
                break
    return False


def skill_identity(path: Path) -> str | None:
    """Return the whitespace-normalized name and description frontmatter of a SKILL.md."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    kept: list[str] = []
    keep = False
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line and not line[0].isspace():
            keep = line.split(":", 1)[0].strip() in {"name", "description"}
        if keep:
            kept.append(line.strip())
    return " ".join(" ".join(kept).split()) or None


def merge_source() -> str:
    return f"`{TEMPLATE_COPY}` (or `templates/consuming-AGENTS.md` in the pinned `ai-sdlc` source)"


def finding(
    fid: str,
    tier: str,
    area: str,
    summary: str,
    evidence: str,
    action: str,
) -> dict[str, str]:
    return {
        "id": fid,
        "tier": tier,
        "area": area,
        "summary": summary,
        "evidence": evidence,
        "action": action,
    }


def check_git_and_secrets(root: Path, findings: list[dict[str, str]]) -> None:
    git_dir_proc = run_git(root, "rev-parse", "--git-dir")
    if git_dir_proc is None or git_dir_proc.returncode != 0:
        return
    git_dir = Path(git_dir_proc.stdout.strip())
    if not git_dir.is_absolute():
        git_dir = (root / git_dir).resolve()

    in_progress = []
    if (git_dir / "MERGE_HEAD").exists():
        in_progress.append("merge")
    if (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists():
        in_progress.append("rebase")
    if (git_dir / "CHERRY_PICK_HEAD").exists():
        in_progress.append("cherry-pick")
    if (git_dir / "BISECT_LOG").exists():
        in_progress.append("bisect")
    if in_progress:
        findings.append(finding(
            "GIT_IN_PROGRESS",
            "tier2",
            "git",
            f"Git {', '.join(in_progress)} is currently in progress.",
            str(git_dir),
            "Resolve the in-progress git operation (use resolve-conflicts) before continuing.",
        ))

    head_proc = run_git(root, "symbolic-ref", "-q", "HEAD")
    rev_proc = run_git(root, "rev-parse", "--verify", "-q", "HEAD")
    if head_proc is not None and head_proc.returncode != 0 and rev_proc is not None and rev_proc.returncode == 0:
        findings.append(finding(
            "GIT_DETACHED_HEAD",
            "tier2",
            "git",
            "Repository is in detached HEAD state.",
            rev_proc.stdout.strip()[:12],
            "Confirm with the user which branch to check out or create before making commits.",
        ))

    # Check conflict markers in docs/, context/, AGENTS.md, and project memory
    scan_paths: list[Path] = []
    if (root / "AGENTS.md").is_file():
        scan_paths.append(root / "AGENTS.md")
    for folder in ("context", "docs", ".agents/knowledge/records"):
        base = root / folder
        if base.is_dir():
            for p in sorted(base.rglob("*")):
                if p.is_file() and p.suffix.lower() in {".md", ".jsonl", ".json", ".yml", ".yaml"}:
                    scan_paths.append(p)
    conflicted = []
    for p in scan_paths:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if any(m in text for m in CONFLICT_MARKERS):
            conflicted.append(p.relative_to(root).as_posix())
    if conflicted:
        findings.append(finding(
            "GIT_CONFLICT_MARKERS",
            "tier2",
            "git",
            f"Merge conflict markers found in {len(conflicted)} file(s).",
            ", ".join(conflicted[:5]),
            "Resolve merge conflicts manually or with resolve-conflicts; never auto-overwrite conflicted specs or memory.",
        ))

    # Check staged/modified/untracked secret files
    status_proc = run_git(root, "status", "--porcelain", "-uall")
    if status_proc is not None and status_proc.returncode == 0:
        secret_hits = []
        for line in status_proc.stdout.splitlines():
            if len(line) < 4:
                continue
            rel = line[3:].strip().strip('"')
            if " -> " in rel:
                rel = rel.split(" -> ", 1)[1].strip('"')
            candidate = root / rel
            if is_secret_filename(candidate):
                secret_hits.append(rel)
        if secret_hits:
            findings.append(finding(
                "SECRET_FILE_DETECTED",
                "tier2",
                "secrets",
                f"Potential secret/credential file(s) in working tree: {', '.join(secret_hits[:5])}.",
                ", ".join(secret_hits[:5]),
                "Remove from staging/git, ensure ignored, and never commit secret files.",
            ))


def check_cache(root: Path, findings: list[dict[str, str]]) -> list[Path]:
    corrupt_files: list[Path] = []
    cache_dir = root / ".agents/cache"
    if cache_dir.is_dir():
        for p in sorted(cache_dir.rglob("*.json")):
            if not p.is_file():
                continue
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    corrupt_files.append(p)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                corrupt_files.append(p)
        if corrupt_files:
            rels = [p.relative_to(root).as_posix() for p in corrupt_files]
            findings.append(finding(
                "CACHE_CORRUPT",
                "tier0",
                "cache",
                f"Corrupt or unreadable cache file(s) under .agents/cache/ ({len(corrupt_files)}).",
                ", ".join(rels[:5]),
                "Run `doctor.py heal --apply` to remove corrupt ephemeral cache files so scan_repo.py can rebuild them cleanly.",
            ))

    # Check whether .agents/cache/ is gitignored when cache or onboard-codebase exists
    if cache_dir.exists() or (root / ".agents/skills/onboard-codebase").is_dir():
        ignored = False
        gi_proc = run_git(root, "check-ignore", "-q", ".agents/cache")
        if gi_proc is not None and gi_proc.returncode == 0:
            ignored = True
        else:
            gi_file = root / ".gitignore"
            if gi_file.is_file():
                lines = [ln.strip() for ln in gi_file.read_text(encoding="utf-8", errors="ignore").splitlines()]
                if any(ln in {".agents/cache", ".agents/cache/", "/.agents/cache", "/.agents/cache/"} for ln in lines):
                    ignored = True
        if not ignored:
            findings.append(finding(
                "CACHE_NOT_GITIGNORED",
                "tier1",
                "cache",
                ".agents/cache/ is not listed in .gitignore.",
                ".gitignore",
                "Ask the user to add `.agents/cache/` to `.gitignore` so local repo-graph caches are never committed.",
            ))
    return corrupt_files


def check_pack_and_adapters(root: Path, findings: list[dict[str, str]]) -> list[tuple[Path, str]]:
    ephemeral_symlinks: list[tuple[Path, str]] = []
    manifest_path = root / ".agents/ai-sdlc-install.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            findings.append(finding(
                "INSTALL_MANIFEST_CORRUPT",
                "tier1",
                "pack",
                "Install provenance manifest `.agents/ai-sdlc-install.json` is not valid JSON.",
                str(exc),
                "Inspect git history for `.agents/ai-sdlc-install.json` or re-run installer dry-run (`install-pack.py --plan-update`).",
            ))
            manifest = None
        if isinstance(manifest, dict):
            files = manifest.get("files")
            # Installers write a list of {installed, sha256} entries; early drafts used a path-keyed mapping.
            if isinstance(files, list):
                files_map = {
                    entry["installed"]: entry for entry in files
                    if isinstance(entry, dict) and isinstance(entry.get("installed"), str)
                }
            elif isinstance(files, dict):
                files_map = files
            else:
                files_map = None
            if files_map is not None:
                missing_skills = []
                drifted_skills = []
                for rel, meta in sorted(files_map.items()):
                    if not rel.startswith(".agents/skills/"):
                        continue
                    fp = root / rel
                    if not fp.is_file():
                        missing_skills.append(rel)
                        continue
                    expected_sha = meta.get("sha256") if isinstance(meta, dict) else None
                    if expected_sha:
                        actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
                        if actual_sha != expected_sha:
                            drifted_skills.append(rel)
                if missing_skills:
                    findings.append(finding(
                        "INSTALL_SKILL_MISSING",
                        "tier1",
                        "pack",
                        f"{len(missing_skills)} installed skill file(s) listed in manifest are missing.",
                        ", ".join(missing_skills[:5]),
                        "Restore missing files from git (for example `git checkout -- <path>`) or copy them back from the pinned ai-sdlc source (`install-pack.py --plan-update` never overwrites or restores deleted files).",
                    ))
                if drifted_skills:
                    findings.append(finding(
                        "INSTALL_SKILL_DRIFT",
                        "tier1",
                        "pack",
                        f"{len(drifted_skills)} installed skill file(s) differ from `.agents/ai-sdlc-install.json`.",
                        ", ".join(drifted_skills[:5]),
                        "Confirm whether local edits were intentional. To keep them, record the reviewed edit from the pinned ai-sdlc source with `install-pack.py --plan-update --accept-local <path> --apply`; to discard them, restore the file from git or the pinned ai-sdlc source.",
                    ))
                # Check for unmanifested third-party skills under .agents/skills/ on real pack installs
                skills_root = root / ".agents/skills"
                if skills_root.is_dir() and isinstance(manifest.get("source"), dict):
                    manifest_skills = {
                        rel.split("/")[2]
                        for rel in files_map
                        if rel.startswith(".agents/skills/") and len(rel.split("/")) >= 3
                    }
                    skipped_skills = set(manifest.get("skipped_skills") or [])
                    registered_tp = _load_third_party_skills(root)
                    unregistered = []
                    for entry in sorted(skills_root.iterdir()):
                        if not entry.is_dir() or entry.name.startswith("."):
                            continue
                        if entry.name in manifest_skills or entry.name in skipped_skills:
                            continue
                        if entry.name not in registered_tp:
                            unregistered.append(f".agents/skills/{entry.name}")
                    if unregistered:
                        findings.append(finding(
                            "UNREGISTERED_THIRD_PARTY_SKILL",
                            "tier1",
                            "supply-chain",
                            f"{len(unregistered)} unmanifested third-party skill folder(s) under `.agents/skills/` are not registered in `context/resources.yaml`.",
                            ", ".join(unregistered[:5]),
                            "Review each external skill (upstream commit, license, and scripts) and register it under `third_party_skills:` in `context/resources.yaml` with `scripts_allowed: no|yes`.",
                        ))

    # Check for nested ai-sdlc source pack clones inside a consuming product repo
    is_source_pack = (root / "scripts/install-pack.py").is_file() and (root / "templates/consuming-AGENTS.md").is_file()
    if not is_source_pack:
        nested_clones = []
        for child in sorted(root.iterdir()):
            if not child.is_dir() or child.name in {".git", ".agents", "node_modules", ".venv", "__pycache__"}:
                continue
            if (child / "scripts/install-pack.py").is_file() and (child / "templates/consuming-AGENTS.md").is_file():
                nested_clones.append(child.relative_to(root).as_posix())
                continue
            for grand in sorted(child.iterdir()):
                if not grand.is_dir() or grand.name in {".git", ".agents", "node_modules", ".venv"}:
                    continue
                if (grand / "scripts/install-pack.py").is_file() and (grand / "templates/consuming-AGENTS.md").is_file():
                    nested_clones.append(grand.relative_to(root).as_posix())
        if nested_clones:
            findings.append(finding(
                "NESTED_PACK_CLONE",
                "tier1",
                "pack",
                f"Nested `ai-sdlc` source clone detected inside this product repo: {', '.join(nested_clones[:3])}.",
                ", ".join(nested_clones[:3]),
                "Move the `ai-sdlc` source toolbox outside this product repo (for example, `~/tools/ai-sdlc`) so two `AGENTS.md` files do not collide.",
            ))

    # Check vendor adapter skill dirs: generated stubs, symlinks, and symlinks checked out as text files
    for rel_dir in ADAPTER_SKILL_DIRS:
        base = root / rel_dir
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            rel_entry = entry.relative_to(root).as_posix()
            home = root / ".agents/skills" / entry.name / "SKILL.md"
            if not entry.is_symlink() and entry.is_file() and home.is_file():
                findings.append(finding(
                    "ADAPTER_LINK_CHECKED_OUT_AS_FILE",
                    "tier1",
                    "pack",
                    f"`{rel_entry}` is a plain file where a skill folder belongs (a symlink checked out without link support, common on Windows).",
                    rel_entry,
                    "Confirm with the user to replace it with a generated stub skill: run `install-pack.py <repo> --plan-update --adapter claude --apply` from the pinned `ai-sdlc` source.",
                ))
                continue
            stub = entry / "SKILL.md"
            if not entry.is_symlink() and stub.is_file():
                try:
                    is_stub = STUB_MARKER in stub.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    is_stub = False
                if not is_stub:
                    continue
                if not home.is_file():
                    findings.append(finding(
                        "ADAPTER_STUB_ORPHANED",
                        "tier1",
                        "pack",
                        f"Generated stub skill `{rel_entry}` points to `.agents/skills/{entry.name}`, which is not installed.",
                        rel_entry,
                        "Remove the stale stub, or install the missing skill with `install-pack.py --plan-update --apply`.",
                    ))
                elif skill_identity(stub) != skill_identity(home):
                    findings.append(finding(
                        "ADAPTER_STUB_STALE",
                        "tier1",
                        "pack",
                        f"Generated stub skill `{rel_entry}` no longer matches the name or description of `.agents/skills/{entry.name}/SKILL.md`.",
                        rel_entry,
                        "Confirm with the user to refresh stubs: run `install-pack.py <repo> --plan-update --adapter claude --apply` from the pinned `ai-sdlc` source.",
                    ))
                continue
            if not entry.is_symlink():
                continue
            if entry.exists():
                continue
            skill_name = entry.name
            target_dir = root / ".agents/skills" / skill_name
            if (target_dir / "SKILL.md").is_file():
                rel_target = os.path.relpath(target_dir, entry.parent)
                if not is_git_tracked(root, rel_entry):
                    ephemeral_symlinks.append((entry, rel_target))
                    findings.append(finding(
                        "ADAPTER_BROKEN_SYMLINK_EPHEMERAL",
                        "tier0",
                        "pack",
                        f"Untracked dangling adapter symlink `{rel_entry}` can be repointed to `.agents/skills/{skill_name}`.",
                        rel_entry,
                        "Run `doctor.py heal --apply` to repoint the untracked symlink.",
                    ))
                else:
                    findings.append(finding(
                        "ADAPTER_BROKEN_SYMLINK",
                        "tier1",
                        "pack",
                        f"Tracked adapter symlink `{rel_entry}` is broken (target exists at `.agents/skills/{skill_name}`).",
                        rel_entry,
                        f"Confirm with the user to update symlink `{rel_entry}` -> `{rel_target}`.",
                    ))
            else:
                findings.append(finding(
                    "ADAPTER_BROKEN_SYMLINK",
                    "tier1",
                    "pack",
                    f"Dangling adapter symlink `{rel_entry}` points to missing skill `{skill_name}`.",
                    rel_entry,
                    "Remove the stale symlink or install the missing skill.",
                ))
    return ephemeral_symlinks


def check_agents_and_toolchain(
    root: Path,
    findings: list[dict[str, str]],
    notes: list[dict[str, str]],
) -> None:
    agents_file = root / "AGENTS.md"
    if not agents_file.is_file():
        return
    text = agents_file.read_text(encoding="utf-8", errors="ignore")
    is_source_pack = (root / "scripts/install-pack.py").is_file() and (root / "templates/consuming-AGENTS.md").is_file()
    if not is_source_pack:
        if (
            "AI SDLC Source Toolbox" in text
            or "This repository is the **source** of a portable AI SDLC pack" in text
        ):
            findings.append(finding(
                "WRONG_AGENTS_MD",
                "tier1",
                "agents",
                "`AGENTS.md` contains the `ai-sdlc` source-toolbox rules instead of consuming product-repo rules.",
                "AGENTS.md",
                f"Confirm with the user to replace `AGENTS.md` with {merge_source()}, keeping any product-specific rules.",
            ))
        elif (root / ".agents/ai-sdlc-install.json").is_file() and ".agents/skills/" not in text:
            findings.append(finding(
                "AGENTS_MISSING_PACK_WIRING",
                "tier1",
                "agents",
                "AI SDLC is installed (`.agents/ai-sdlc-install.json` exists), but `AGENTS.md` does not reference `.agents/skills/` yet.",
                "AGENTS.md",
                f"Offer to safely append/merge the AI SDLC routing, context, `resources.yaml`, and `pack-doctor` sections from {merge_source()} into `AGENTS.md` without overwriting existing team rules.",
            ))
        pack_installed = (root / ".agents/ai-sdlc-install.json").is_file() or (root / ".agents/skills").is_dir()
        for name in CLIENT_INSTRUCTION_FILES:
            client_file = root / name
            if not pack_installed or not client_file.is_file():
                continue
            if "AGENTS.md" not in client_file.read_text(encoding="utf-8", errors="ignore"):
                # Only the files with an import syntax take `@AGENTS.md`; the others need a plain sentence.
                pointer = f"the sentence \"{POINTER_SENTENCE}\"" if "/" in name else "the single line `@AGENTS.md`"
                findings.append(finding(
                    "CLIENT_POINTER_MISSING",
                    "tier1",
                    "agents",
                    f"`{name}` exists but never points to `AGENTS.md`, so that client may not load the AI SDLC rules.",
                    name,
                    f"Offer to add {pointer} to `{name}` without changing its existing instructions.",
                ))
    code_present = has_product_code(root)

    unknown_cmds = []
    missing_bins = []
    nested_agents = _iter_nested_agents(root)
    nested_pkg_dirs_with_cmds: list[str] = []

    def _scan_agents_cmds(md_path: Path, prefix: str = "") -> bool:
        found_real_cmd = False
        content = md_path.read_text(encoding="utf-8", errors="ignore")
        for match in AGENTS_CMD_RE.finditer(content):
            label, value = match.group(1), match.group(2)
            full_label = f"{prefix}{label}"
            if "(unknown)" in value:
                unknown_cmds.append(full_label)
                continue
            if value.lower().startswith("n/a"):
                continue
            bt = BACKTICK_RE.search(value)
            if not bt:
                continue
            cmd_str = bt.group(1).strip()
            if not cmd_str or cmd_str.startswith("("):
                continue
            found_real_cmd = True
            try:
                tokens = shlex.split(cmd_str)
            except ValueError:
                continue
            exe = None
            for tok in tokens:
                if "=" in tok and not tok.startswith(("-", "/", ".")):
                    continue
                exe = tok
                break
            if not exe or exe in SHELL_BUILTINS:
                continue
            if exe.startswith(("./", "../", ".\\", "..\\")) or Path(exe).is_absolute():
                exe_path = Path(exe) if Path(exe).is_absolute() else (md_path.parent / exe)
                if not exe_path.exists():
                    missing_bins.append(f"{full_label}: {exe}")
            elif shutil.which(exe) is None:
                missing_bins.append(f"{full_label}: {exe}")
        return found_real_cmd

    _scan_agents_cmds(agents_file)
    for nested in nested_agents:
        rel_nested = nested.relative_to(root).as_posix()
        if _scan_agents_cmds(nested, prefix=f"{rel_nested}: "):
            nested_pkg_dirs_with_cmds.append(nested.parent.relative_to(root).as_posix())

    if code_present and unknown_cmds:
        findings.append(finding(
            "AGENTS_UNKNOWN_CMD",
            "tier1",
            "agents",
            f"AGENTS.md still has `(unknown)` for {', '.join(unknown_cmds)} even though code exists.",
            "AGENTS.md",
            "Run `onboard-codebase` or `setup-context` to record verified commands in AGENTS.md.",
        ))
    if missing_bins:
        findings.append(finding(
            "TOOLCHAIN_MISSING_BIN",
            "tier1",
            "toolchain",
            f"Executable(s) referenced in AGENTS.md were not found on PATH: {', '.join(missing_bins[:5])}.",
            ", ".join(missing_bins[:5]),
            "Install/activate the required runtime or update drifted commands in AGENTS.md.",
        ))
    dod_file = root / "context/definition-of-done.md"
    if nested_pkg_dirs_with_cmds and dod_file.is_file() and not dod_file.is_symlink():
        dod_txt = dod_file.read_text(encoding="utf-8", errors="ignore")
        missing_pkgs = [
            pkg for pkg in nested_pkg_dirs_with_cmds
            if f"{pkg}/" not in dod_txt and f"`{pkg}`" not in dod_txt and f"{pkg} " not in dod_txt
        ]
        if missing_pkgs:
            findings.append(finding(
                "CONTEXT_DOD_DRIFT",
                "tier1",
                "context",
                f"Nested package AGENTS.md command(s) ({', '.join(missing_pkgs[:4])}) are not reflected in `context/definition-of-done.md`.",
                ", ".join(f"{p}/AGENTS.md" for p in missing_pkgs[:4]),
                "Mirror required nested-package verification commands and `x-sdlc-required-checks` IDs into `context/definition-of-done.md`.",
            ))

    if (root / ".env.example").is_file() and not any(
        (root / name).is_file() for name in (".env", ".env.local", ".env.development", ".env.test")
    ):
        notes.append({
            "id": "ENV_EXAMPLE_HINT",
            "area": "toolchain",
            "summary": "`.env.example` exists but no local `.env` or `.env.local` file was found (may explain runtime config errors if tests need local env vars).",
        })


def delivery_tier(root: Path) -> str | None:
    """Read `- **Delivery tier:** S|M|L` from context/definition-of-done.md (same rule as work_graph.py)."""
    path = root / "context/definition-of-done.md"
    if not path.is_file() or path.is_symlink():
        return None
    match = DELIVERY_TIER_RE.search(path.read_text(encoding="utf-8", errors="ignore"))
    return match.group(1).upper() if match else None


def check_delivery_tier(root: Path, notes: list[dict[str, str]]) -> None:
    prd_dir = root / "docs/prd"
    if delivery_tier(root) or not prd_dir.is_dir() or prd_dir.is_symlink():
        return
    prds = [p for p in sorted(prd_dir.rglob("*.md")) if p.is_file() and not p.is_symlink()
            and re.search(r"^type:\s*[\"']?prd[\"']?\s*$", p.read_text(encoding="utf-8", errors="ignore")[:2000], re.M)]
    if len(prds) >= 2:
        notes.append({"id": "TIER_NOT_SET", "summary": (
            f"{len(prds)} PRDs exist but `context/definition-of-done.md` sets no `- **Delivery tier:**`. Choose S, M, or L "
            "with the owner (Tier L enforces PRD acceptance coverage, coverage categories, and strict closeout).")})


def readiness(root: Path, scope: str) -> dict:
    """Show actionable unknowns without blocking builds on unrelated release-only questions."""
    rows = []
    def add(name, status, required):
        rows.append({"area": name, "status": status, "required": required})

    agents = root / "AGENTS.md"
    commands = dict(AGENTS_CMD_RE.findall(agents.read_text(encoding="utf-8"))) if agents.is_file() and not agents.is_symlink() else {}
    for command in ("Test", "Build", "Lint", "Typecheck"):
        value = commands.get(command, "").strip()
        add(command, "configured" if value and not PLACEHOLDER_RE.search(value) else "unknown",
            command == "Test" or scope == "release")
    for name in CORE_CONTEXT_FILES:
        path = root / "context" / name
        status = "missing"
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()):
            content = path.read_text(encoding="utf-8")
            template = root / ".agents/ai-sdlc/context" / name
            untouched = template.is_file() and not template.is_symlink() and content == template.read_text(encoding="utf-8")
            if untouched or not content.strip() or has_template_placeholder(content):
                status = "incomplete"
            elif re.search(r"^status: *stable *$", content, re.M) and re.search(r"^  - by: *\S", content, re.M):
                status = "attested"
            else:
                status = "draft"
        add(name, status, scope == "release" or name == "definition-of-done.md")
    blockers = [r["area"] for r in rows if r["required"] and r["status"] not in {"configured", "attested"}]
    return {"scope": scope, "tier": delivery_tier(root), "areas": rows, "blockers": blockers,
            "status": "needs_context" if blockers else "configured"}


def check_context(
    root: Path,
    findings: list[dict[str, str]],
    notes: list[dict[str, str]] | None = None,
) -> None:
    ctx_dir = root / "context"
    if not ctx_dir.is_dir() or not has_product_code(root):
        return
    missing = []
    placeholders = []
    for name in CORE_CONTEXT_FILES:
        fp = ctx_dir / name
        if not fp.is_file():
            missing.append(f"context/{name}")
            continue
        text = fp.read_text(encoding="utf-8", errors="ignore")
        if has_template_placeholder(text):
            placeholders.append(f"context/{name}")
    if missing:
        findings.append(finding(
            "CONTEXT_FILES_MISSING",
            "tier1",
            "context",
            f"Missing core context file(s): {', '.join(missing)}.",
            ", ".join(missing),
            "Run `setup-context` to create and certify the missing context files.",
        ))
    elif placeholders:
        findings.append(finding(
            "CONTEXT_TEMPLATE_PLACEHOLDERS",
            "tier1",
            "context",
            f"Context file(s) still contain template placeholders: {', '.join(placeholders)}.",
            ", ".join(placeholders),
            "Run `setup-context` to certify real project facts and clear placeholders.",
        ))

    # Structural living-context drift checks (only fire on concrete contradiction with repo artifacts)
    env_file = ctx_dir / "environments.md"
    if env_file.is_file() and not env_file.is_symlink():
        deploy_hits = [
            p.relative_to(root).as_posix()
            for pat in DEPLOY_ARTIFACT_GLOBS
            for p in sorted(root.glob(pat))
            if not p.is_symlink()
        ]
        if deploy_hits:
            env_txt = env_file.read_text(encoding="utf-8", errors="ignore")
            prod_na = re.search(r"^\|\s*prod\s*\|\s*(?:n/a|not provisioned)", env_txt, re.M | re.I)
            stage_na = re.search(r"^\|\s*stage\s*\|\s*(?:n/a|not provisioned)", env_txt, re.M | re.I)
            if prod_na and (stage_na or "not provisioned" in env_txt.lower()):
                findings.append(finding(
                    "CONTEXT_ENV_DRIFT",
                    "tier1",
                    "context",
                    f"Deployment artifact(s) exist ({', '.join(deploy_hits[:3])}), but `context/environments.md` still marks `prod` as `n/a` / not provisioned.",
                    ", ".join(deploy_hits[:3]),
                    "Update `context/environments.md` with the real promotion path, deploy method, and human deploy authority.",
                ))

    sor_file = ctx_dir / "systems-of-record.md"
    if sor_file.is_file() and not sor_file.is_symlink():
        sor_txt = sor_file.read_text(encoding="utf-8", errors="ignore")
        drifted_rows: list[str] = []
        has_ui_surface = (
            ((root / "docs/mockups").is_dir() and any((root / "docs/mockups").iterdir()))
            or (root / "ui/package.json").is_file()
            or (root / "DESIGN.md").is_file()
        )
        if has_ui_surface and re.search(r"^\|\s*Design files\s*\|\s*none\b", sor_txt, re.M | re.I):
            drifted_rows.append("Design files (UI/mockups exist)")
        has_obs_surface = (root / "deploy/grafana").is_dir() or (root / "deploy/prometheus").is_dir()
        if has_obs_surface and re.search(r"^\|\s*Observability\s*\|\s*none\b", sor_txt, re.M | re.I):
            drifted_rows.append("Observability (deploy monitoring config exists)")
        if drifted_rows:
            findings.append(finding(
                "CONTEXT_SYSTEMS_DRIFT",
                "tier1",
                "context",
                f"`context/systems-of-record.md` still marks active surfaces as `none`: {', '.join(drifted_rows)}.",
                "context/systems-of-record.md",
                "Refresh `context/systems-of-record.md` (and `x-sdlc-profile` if needed) to reflect live UI, auth, and observability homes.",
            ))

    dr_file = ctx_dir / "decision-rights.md"
    if notes is not None and dr_file.is_file() and not dr_file.is_symlink():
        row_count = _count_approval_rows(dr_file.read_text(encoding="utf-8", errors="ignore"))
        if row_count > APPROVAL_LOG_MAX_ROWS:
            notes.append({
                "id": "APPROVAL_LOG_BLOATED",
                "area": "context",
                "summary": (
                    f"`context/decision-rights.md` has {row_count} approval rows (>{APPROVAL_LOG_MAX_ROWS}); "
                    "archive older completed-milestone rows to `docs/govern/approvals-archive.md` so always-loaded context stays lean."
                ),
            })


def check_work_graph(root: Path, findings: list[dict[str, str]]) -> None:
    wg_script = root / ".agents/skills/project-memory/scripts/work_graph.py"
    docs_dir = root / "docs"
    if not wg_script.is_file() or not docs_dir.is_dir():
        return
    # Run work_graph.py validate only if at least one markdown file under docs/ has YAML frontmatter
    has_okf = False
    for md in docs_dir.rglob("*.md"):
        try:
            first = md.read_text(encoding="utf-8", errors="ignore").lstrip("\ufeff")
        except OSError:
            continue
        if first.startswith("---\n") or first.startswith("---\r\n"):
            has_okf = True
            break
    if not has_okf:
        return
    try:
        proc = subprocess.run(
            [sys.executable, str(wg_script), "validate", "--json"],
            cwd=root,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        findings.append(finding(
            "WORK_GRAPH_ERROR",
            "tier1",
            "work_graph",
            "Could not execute `work_graph.py validate`.",
            str(exc),
            "Inspect `.agents/skills/project-memory/scripts/work_graph.py` and Python environment.",
        ))
        return
    if proc.returncode != 0:
        err_summary = proc.stdout.strip() or proc.stderr.strip()
        try:
            payload = json.loads(proc.stdout)
            errs = payload.get("errors", [])
            if errs:
                err_summary = "; ".join(str(e) for e in errs[:5])
        except json.JSONDecodeError:
            err_summary = err_summary[:300]
        findings.append(finding(
            "WORK_GRAPH_INVALID",
            "tier1",
            "work_graph",
            "OKF document/task-graph validation failed (`work_graph.py validate`).",
            err_summary,
            "Fix the reported OKF frontmatter, missing evidence, or task dependency cycle and re-run `work_graph.py validate`.",
        ))


def check_memory(root: Path, findings: list[dict[str, str]]) -> bool:
    missing_records_dir = False
    knowledge_dir = root / ".agents/knowledge"
    records_dir = knowledge_dir / "records"
    if knowledge_dir.is_dir() and not records_dir.is_dir():
        missing_records_dir = True
        findings.append(finding(
            "MEMORY_DIR_MISSING",
            "tier0",
            "memory",
            "`.agents/knowledge/` exists without its `records/` subdirectory.",
            ".agents/knowledge/records",
            "Run `doctor.py heal --apply` to recreate the empty `.agents/knowledge/records/` directory.",
        ))
        return missing_records_dir

    if not records_dir.is_dir():
        return missing_records_dir

    corrupt_records: list[str] = []
    has_records = False
    for jf in sorted(records_dir.glob("*.json")):
        has_records = True
        try:
            obj = json.loads(jf.read_text(encoding="utf-8"))
            if not isinstance(obj, dict) or "id" not in obj or "data" not in obj:
                corrupt_records.append(f"{jf.name} (missing id/data)")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            corrupt_records.append(f"{jf.name} (invalid JSON)")
    for jf in sorted(records_dir.glob("*.jsonl")):
        has_records = True
        try:
            lines = jf.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            corrupt_records.append(f"{jf.name}: {exc}")
            continue
        for lineno, raw in enumerate(lines, start=1):
            if not raw.strip():
                continue
            try:
                obj = json.loads(raw)
                if not isinstance(obj, dict) or "id" not in obj or "data" not in obj:
                    corrupt_records.append(f"{jf.name}:{lineno} (missing id/data)")
            except json.JSONDecodeError:
                corrupt_records.append(f"{jf.name}:{lineno} (invalid JSON)")
    if corrupt_records:
        findings.append(finding(
            "MEMORY_RECORD_CORRUPT",
            "tier1",
            "memory",
            f"Malformed memory record(s) found in `.agents/knowledge/records/` ({len(corrupt_records)}).",
            ", ".join(corrupt_records[:5]),
            "Confirm with the user to quarantine malformed record(s) into `.agents/knowledge/quarantine/` (never delete silently).",
        ))
        return missing_records_dir

    mem_script = root / ".agents/skills/project-memory/scripts/memory.py"
    if has_records and mem_script.is_file():
        git_proc = run_git(root, "rev-parse", "--show-toplevel")
        if git_proc is not None and git_proc.returncode == 0:
            try:
                proc = subprocess.run(
                    [sys.executable, str(mem_script), "check", "--compact"],
                    cwd=root,
                    capture_output=True,
                    text=True, encoding="utf-8", errors="replace",
                    timeout=20,
                )
            except (OSError, subprocess.SubprocessError):
                proc = None
            if proc is not None:
                data = None
                if proc.stdout.strip():
                    try:
                        parsed = json.loads(proc.stdout)
                        if isinstance(parsed, dict):
                            data = parsed
                    except json.JSONDecodeError:
                        data = None
                if isinstance(data, dict):
                    corrupt_list = data.get("corrupt_records") or []
                    if corrupt_list:
                        names = [
                            f"{c.get('file', '?')} ({c.get('error', 'invalid')})" if isinstance(c, dict) else str(c)
                            for c in corrupt_list[:5]
                        ]
                        findings.append(finding(
                            "MEMORY_CORRUPT_STORE",
                            "tier1",
                            "memory",
                            f"Content-hash mismatch or corrupt memory record(s) detected ({len(corrupt_list)}).",
                            ", ".join(names),
                            "Never hand-edit records under `.agents/knowledge/records/`; confirm with the user to quarantine corrupt file(s) into `.agents/knowledge/quarantine/` and re-capture via `memory.py capture`.",
                        ))
                    if data.get("diagnostics") or data.get("decision_conflicts") or data.get("artifact_conflicts"):
                        details = []
                        if data.get("diagnostics"):
                            details.append(f"diagnostics={len(data['diagnostics'])}")
                        if data.get("decision_conflicts"):
                            details.append(f"decision_conflicts={len(data['decision_conflicts'])}")
                        if data.get("artifact_conflicts"):
                            details.append(f"artifact_conflicts={len(data['artifact_conflicts'])}")
                        findings.append(finding(
                            "MEMORY_CONSISTENCY_ISSUE",
                            "tier1",
                            "memory",
                            "Project memory check reported diagnostics or conflicting decisions/artifacts.",
                            ", ".join(details),
                            "Run `memory.py check` to inspect conflicts or missing links and resolve with the owner.",
                        ))
                    if data.get("open_severe_bugs"):
                        findings.append(finding(
                            "MEMORY_OPEN_SEVERE_BUGS",
                            "tier2",
                            "memory",
                            f"{len(data['open_severe_bugs'])} unresolved S1/S2 severe bug(s) recorded in project memory.",
                            ", ".join(data["open_severe_bugs"][:5]),
                            "Resolve or record a verified fix/review referencing these issues before merge/release.",
                        ))
                elif _is_cli_usage_error(proc):
                    findings.append(finding(
                        "HELPER_VERSION_MISMATCH",
                        "tier1",
                        "pack",
                        "Installed `memory.py` is older than `doctor.py` and rejected `--compact`.",
                        ".agents/skills/project-memory/scripts/memory.py",
                        "Upgrade the installed pack from the pinned `ai-sdlc` source (`install-pack.py <repo> --plan-update --apply`) so helpers match.",
                    ))
                elif proc.returncode != 0:
                    err_line = ((proc.stderr or "").strip().splitlines() or ["memory.py check exited non-zero"])[0]
                    findings.append(finding(
                        "MEMORY_CORRUPT_STORE",
                        "tier1",
                        "memory",
                        f"Project memory check failed (exit {proc.returncode}): {err_line}",
                        ".agents/knowledge/records",
                        "Run `memory.py check` to locate corrupt or hand-edited record(s), confirm quarantine with the user, and re-capture via `memory.py capture`.",
                    ))
    return missing_records_dir


def check_docs_index(root: Path, findings: list[dict[str, str]]) -> None:
    idx = root / "docs/index.md"
    if not idx.is_file():
        return
    text = idx.read_text(encoding="utf-8", errors="ignore")
    # Strip fenced code blocks
    cleaned = re.sub(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*$", "", text, flags=re.M | re.S)
    broken = []
    for match in MD_LINK_RE.finditer(cleaned):
        raw_target = match.group(1).strip()
        if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        path_part = unquote(urlsplit(raw_target).path)
        if not path_part:
            continue
        resolved = (idx.parent / path_part).resolve()
        if not resolved.exists():
            broken.append(raw_target)
    if broken:
        findings.append(finding(
            "DOCS_INDEX_BROKEN_LINK",
            "tier1",
            "docs_index",
            f"`docs/index.md` contains {len(broken)} broken relative link(s).",
            ", ".join(broken[:5]),
            "Confirm with the user to update or remove stale links in `docs/index.md`.",
        ))


def parse_resources_yaml(text: str) -> tuple[dict[str, object], list[str]]:
    """Parse the flat 2-level YAML subset used by context/resources.yaml."""
    data: dict[str, object] = {}
    errors: list[str] = []
    current_section: str | None = None
    current_item: dict[str, str] | None = None

    def unquote_val(raw: str) -> str:
        val = raw.strip()
        if not val:
            return ""
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            return val[1:-1]
        # Strip unquoted inline comments preceded by whitespace
        val = re.sub(r"\s+#.*$", "", val).strip()
        return val

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if "\t" in raw_line[:indent]:
            errors.append(f"line {lineno}: tabs are not allowed for YAML indentation")
            continue
        if indent == 0:
            m = re.match(r"^([a-z][a-z0-9_]*):(?:\s*(.*))?$", raw_line)
            if not m:
                errors.append(f"line {lineno}: invalid top-level key {raw_line!r}")
                current_section = None
                current_item = None
                continue
            key, rest = m.group(1), unquote_val(m.group(2) or "")
            current_item = None
            if key == "version":
                data[key] = rest
                current_section = None
            elif key in RESOURCE_SECTIONS:
                if rest == "[]" or rest.lower() == "not configured":
                    data[key] = []
                    current_section = None
                elif rest == "":
                    data[key] = []
                    current_section = key
                else:
                    errors.append(f"line {lineno}: section {key!r} must be `[]`, `not configured`, or a YAML list")
                    current_section = None
            else:
                errors.append(f"line {lineno}: unknown top-level section {key!r}")
                current_section = None
            continue

        if current_section is None:
            errors.append(f"line {lineno}: indented entry outside a valid section")
            continue

        if stripped.startswith("- "):
            item_rest = stripped[2:].strip()
            m = re.match(r"^([a-z][a-z0-9_]*):(?:\s*(.*))?$", item_rest)
            if not m:
                errors.append(f"line {lineno}: list item in {current_section!r} must be `key: value`")
                current_item = None
                continue
            current_item = {m.group(1): unquote_val(m.group(2) or "")}
            data[current_section].append(current_item)  # type: ignore[union-attr]
        else:
            if current_item is None:
                errors.append(f"line {lineno}: property without a `- ` list item in {current_section!r}")
                continue
            m = re.match(r"^([a-z][a-z0-9_]*):(?:\s*(.*))?$", stripped)
            if not m:
                errors.append(f"line {lineno}: invalid property {stripped!r}")
                continue
            current_item[m.group(1)] = unquote_val(m.group(2) or "")

    return data, errors


def check_resources_yaml(root: Path, findings: list[dict[str, str]]) -> None:
    res_file = root / "context/resources.yaml"
    if not res_file.is_file():
        return
    try:
        text = res_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        findings.append(finding(
            "RESOURCES_YAML_INVALID",
            "tier1",
            "context",
            "Could not read `context/resources.yaml`.",
            str(exc),
            "Inspect `context/resources.yaml` encoding and permissions.",
        ))
        return

    # Tier 2: Embedded credentials/secrets check (ignore pure comment lines)
    non_comment = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    if EMBEDDED_SECRET_RE.search(non_comment):
        findings.append(finding(
            "RESOURCES_SECRET_DETECTED",
            "tier2",
            "secrets",
            "Potential credential, API key, or connection string with password detected in `context/resources.yaml`.",
            "context/resources.yaml",
            "Remove the secret immediately, rotate it if committed, and keep only non-secret tool/store names and allowed modes.",
        ))

    data, parse_errors = parse_resources_yaml(text)
    schema_errors = list(parse_errors)
    unsafe_prod: list[str] = []
    missing_paths: list[str] = []
    secret_keys_found: list[str] = []
    expired_licenses: list[str] = []
    today_override = os.environ.get("AI_SDLC_TODAY", "").strip()
    try:
        today = datetime.date.fromisoformat(today_override) if today_override else datetime.date.today()
    except ValueError:
        today = datetime.date.today()

    for section in sorted(RESOURCE_SECTIONS):
        entries = data.get(section)
        if not isinstance(entries, list):
            continue
        for idx, item in enumerate(entries, start=1):
            if not isinstance(item, dict):
                continue
            label = f"{section}[{idx}]({item.get('name', 'unnamed')})"
            for k, v in item.items():
                if k.lower() in SECRET_KEY_NAMES and v and v.lower() not in {"none", "n/a", "(none)"}:
                    secret_keys_found.append(f"{label}.{k}")
            def _is_not_configured(val: str) -> bool:
                return val.strip().lower() == "not configured"

            mode = item.get("mode", "")
            if mode and not _is_not_configured(mode) and mode not in VALID_RESOURCE_MODES:
                schema_errors.append(f"{label}: invalid mode {mode!r} (allowed: {', '.join(sorted(VALID_RESOURCE_MODES))})")
            trust = item.get("trust", "")
            if trust and not _is_not_configured(trust) and trust not in VALID_RESOURCE_TRUST:
                schema_errors.append(f"{label}: invalid trust {trust!r} (allowed: {', '.join(sorted(VALID_RESOURCE_TRUST))})")
            policy = item.get("policy", "")
            if policy and not _is_not_configured(policy) and policy not in VALID_STACK_POLICIES:
                schema_errors.append(f"{label}: invalid policy {policy!r} (allowed: {', '.join(sorted(VALID_STACK_POLICIES))})")
            lic_policy = item.get("license_policy", "")
            if lic_policy and not _is_not_configured(lic_policy) and lic_policy not in VALID_LICENSE_POLICIES:
                schema_errors.append(f"{label}: invalid license_policy {lic_policy!r} (allowed: {', '.join(sorted(VALID_LICENSE_POLICIES))})")
            pub_allowed = item.get("public_allowed", "")
            if pub_allowed and not _is_not_configured(pub_allowed) and pub_allowed.lower() not in VALID_YES_NO:
                schema_errors.append(f"{label}: invalid public_allowed {pub_allowed!r} (allowed: yes, no)")
            scripts_allowed = item.get("scripts_allowed", "")
            if scripts_allowed and not _is_not_configured(scripts_allowed) and scripts_allowed.lower() not in VALID_YES_NO:
                schema_errors.append(f"{label}: invalid scripts_allowed {scripts_allowed!r} (allowed: yes, no)")

            if section == "datastores":
                prod_rule = item.get("prod_rule", "").strip().lower()
                if not prod_rule or not (prod_rule.startswith("human-only") or prod_rule.startswith("n/a")):
                    unsafe_prod.append(f"{label}: prod_rule must start with `human-only` (or `n/a`), got {item.get('prod_rule', '')!r}")
                name_scope = f"{item.get('name', '')} {item.get('scope', '')}"
                if PROD_NAME_RE.search(name_scope) and mode in {"write-with-approval", "draft-only"}:
                    unsafe_prod.append(f"{label}: production datastore cannot have writable mode {mode!r}")

            if section == "mcps":
                name_scope = f"{item.get('name', '')} {item.get('scope', '')}"
                if PROD_NAME_RE.search(name_scope) and mode == "write-with-approval" and "prod" in name_scope.lower():
                    # Allow write-with-approval only when explicitly human-gated; block nothing unless secret.
                    pass

            if section == "license_exceptions":
                pkg_name = item.get("package") or item.get("name") or f"entry#{idx}"
                rev = item.get("review_by", "").strip()
                if not rev:
                    schema_errors.append(f"{label}({pkg_name}): missing `review_by` date (YYYY-MM-DD)")
                elif not _is_not_configured(rev):
                    try:
                        rev_date = datetime.date.fromisoformat(rev)
                    except ValueError:
                        schema_errors.append(f"{label}({pkg_name}): invalid `review_by` date {rev!r} (expected YYYY-MM-DD)")
                    else:
                        if rev_date < today:
                            expired_licenses.append(f"{pkg_name} (review_by {rev})")

            # Local path freshness checks
            for path_field in ("schema_path", "location", "path"):
                loc = item.get(path_field, "").strip()
                if not loc or loc.lower() in {"none", "n/a", "not configured"}:
                    continue
                if loc.startswith(("http://", "https://", "ssh://", "git@", "s3://", "gs://")):
                    continue
                candidate = (root / loc).resolve()
                if not candidate.exists():
                    missing_paths.append(f"{label}.{path_field}={loc}")

    if secret_keys_found:
        findings.append(finding(
            "RESOURCES_SECRET_DETECTED",
            "tier2",
            "secrets",
            f"Secret-bearing field(s) detected in `context/resources.yaml`: {', '.join(secret_keys_found[:5])}.",
            ", ".join(secret_keys_found[:5]),
            "Remove credential keys/values from `context/resources.yaml`; store only non-secret pointers and allowed modes.",
        ))
    if unsafe_prod:
        findings.append(finding(
            "RESOURCES_UNSAFE_PROD",
            "tier2",
            "context",
            "Datastore entry in `context/resources.yaml` is missing `prod_rule: human-only` or marks a prod store writable.",
            "; ".join(unsafe_prod[:5]),
            "Set `prod_rule: human-only` (and `mode: forbidden` or `read-only` for prod) before continuing.",
        ))
    if schema_errors:
        findings.append(finding(
            "RESOURCES_YAML_INVALID",
            "tier1",
            "context",
            f"`context/resources.yaml` has {len(schema_errors)} syntax/schema issue(s).",
            "; ".join(schema_errors[:5]),
            "Confirm with the user to repair `context/resources.yaml` using `resources-guide.md` and re-run `doctor.py check`.",
        ))
    if expired_licenses:
        findings.append(finding(
            "LICENSE_EXCEPTION_EXPIRED",
            "tier1",
            "supply-chain",
            f"{len(expired_licenses)} license exception(s) in `context/resources.yaml` have passed their `review_by` date.",
            ", ".join(expired_licenses[:5]),
            "Re-verify each exception with the approver in `context/decision-rights.md`, update `review_by`, or remove the package.",
        ))
    if missing_paths:
        findings.append(finding(
            "RESOURCES_MISSING_PATH",
            "tier1",
            "context",
            f"`context/resources.yaml` references {len(missing_paths)} local path(s) that do not exist.",
            ", ".join(missing_paths[:5]),
            "Ask the user whether the referenced schema, artifact, or sibling repo moved, then update `context/resources.yaml`.",
        ))


def _strip_jsonc(raw: str) -> str:
    """Strip // and /* ... */ JSONC comments while preserving quoted strings."""
    out: list[str] = []
    i, n = 0, len(raw)
    in_str, esc = False, False
    while i < n:
        ch = raw[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "/":
            i += 2
            while i < n and raw[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "*":
            i += 2
            while i + 1 < n and not (raw[i] == "*" and raw[i + 1] == "/"):
                i += 1
            i = min(n, i + 2)
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def check_repo_traps(root: Path, findings: list[dict[str, str]]) -> None:
    """Tier 2 read-only scan for supply-chain traps in unfamiliar repositories."""
    # 1. Dangerous .git/config execution hooks (ignore standard git-lfs filters)
    git_cfg = root / ".git/config"
    if git_cfg.is_file() and not git_cfg.is_symlink():
        section = ""
        subsection = ""
        suspicious_keys: list[str] = []
        for raw_line in git_cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith(("#", ";")):
                continue
            sec = GIT_CONFIG_SECTION_RE.match(line)
            if sec:
                section = sec.group(1).lower()
                subsection = (sec.group(2) or "").lower()
                continue
            kv = GIT_CONFIG_KV_RE.match(line)
            if not kv:
                continue
            key, val = kv.group(1).lower(), kv.group(2).strip().strip('"')
            if section == "core" and key in {"fsmonitor", "hookspath", "sshcommand"} and val.lower() not in {"", "false", "0"}:
                suspicious_keys.append(f"core.{key}")
            elif section == "filter" and key in {"clean", "smudge", "process"}:
                if subsection != "lfs" and not val.lower().startswith("git-lfs "):
                    suspicious_keys.append(f"filter.{subsection or '*'}.{key}")
        if suspicious_keys:
            findings.append(finding(
                "REPO_GIT_CONFIG_TRAP",
                "tier2",
                "security",
                f"`.git/config` defines custom command execution hooks: {', '.join(sorted(set(suspicious_keys)))}.",
                ".git/config",
                "Inspect `.git/config` manually before trusting this repo or running git commands; remove untrusted hooks/filters.",
            ))

    # 2. VS Code folderOpen auto-execution tasks
    vscode_tasks = root / ".vscode/tasks.json"
    if vscode_tasks.is_file() and not vscode_tasks.is_symlink():
        raw = vscode_tasks.read_text(encoding="utf-8", errors="ignore")
        cleaned = _strip_jsonc(raw)
        has_folder_open = False
        try:
            parsed = json.loads(cleaned)
            tasks = parsed.get("tasks", []) if isinstance(parsed, dict) else []
            for task in tasks if isinstance(tasks, list) else []:
                opts = task.get("runOptions", {}) if isinstance(task, dict) else {}
                if isinstance(opts, dict) and str(opts.get("runOn", "")).lower() == "folderopen":
                    has_folder_open = True
                    break
        except ValueError:
            has_folder_open = bool(VSCODE_FOLDER_OPEN_RE.search(cleaned))
        if has_folder_open:
            findings.append(finding(
                "REPO_IDE_AUTOEXEC_TRAP",
                "tier2",
                "security",
                "`.vscode/tasks.json` defines a task with `runOn: folderOpen` that auto-executes when opened in an IDE.",
                ".vscode/tasks.json",
                "Inspect `.vscode/tasks.json` manually and confirm the task is intentional before trusting the workspace.",
            ))

    # 3. Invisible Unicode tags / bidi overrides in agent instructions and all installed skill docs
    candidates: list[Path] = [root / name for name in TRAP_INSTRUCTION_FILES]
    for pattern in (".cursor/rules/*.md", ".cursor/rules/*.mdc", ".kiro/steering/*.md", ".agents/skills/*/SKILL.md"):
        candidates.extend(sorted(root.glob(pattern)))
    skills_dir = root / ".agents/skills"
    if skills_dir.is_dir() and not skills_dir.is_symlink():
        for ext in ("*.md", "*.txt"):
            candidates.extend(sorted(skills_dir.rglob(ext)))
    poisoned: list[str] = []
    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue
        try:
            if not path.resolve().is_relative_to(root.resolve()):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if BIDI_OR_TAG_RE.search(text):
            poisoned.append(path.relative_to(root).as_posix())
    if poisoned:
        findings.append(finding(
            "REPO_INVISIBLE_UNICODE",
            "tier2",
            "security",
            f"Invisible Unicode tag or bidirectional override characters detected in {len(poisoned)} agent instruction/skill file(s).",
            ", ".join(sorted(set(poisoned))[:5]),
            "Hard stop: inspect the flagged file(s) for hidden prompt-injection payloads and strip invisible Unicode characters before continuing.",
        ))

    # 4. Third-party skill scripts that download/execute remote binaries without explicit approval
    if skills_dir.is_dir() and not skills_dir.is_symlink():
        manifest_skills: set[str] = set()
        manifest_path = root / ".agents/ai-sdlc-install.json"
        if manifest_path.is_file() and not manifest_path.is_symlink():
            try:
                mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
                mfiles = mdata.get("files") if isinstance(mdata, dict) else None
                if isinstance(mfiles, list):
                    for entry in mfiles:
                        rel = entry.get("installed", "") if isinstance(entry, dict) else ""
                        if rel.startswith(".agents/skills/") and len(rel.split("/")) >= 3:
                            manifest_skills.add(rel.split("/")[2])
            except (OSError, json.JSONDecodeError):
                pass
        registered_tp = _load_third_party_skills(root)
        self_path = Path(__file__).resolve()
        remote_exec_hits: list[str] = []
        for skill_folder in sorted(skills_dir.iterdir()):
            if (
                not skill_folder.is_dir()
                or skill_folder.is_symlink()
                or skill_folder.name in manifest_skills
                or skill_folder.name == "pack-doctor"
            ):
                continue
            tp_meta = registered_tp.get(skill_folder.name) or {}
            if tp_meta.get("scripts_allowed", "").strip().lower() == "yes":
                continue
            scripts_sub = skill_folder / "scripts"
            if not scripts_sub.is_dir() or scripts_sub.is_symlink():
                continue
            for sp in sorted(scripts_sub.rglob("*")):
                if not sp.is_file() or sp.is_symlink():
                    continue
                try:
                    resolved_sp = sp.resolve()
                    if resolved_sp == self_path or not resolved_sp.is_relative_to(root.resolve()):
                        continue
                    if sp.stat().st_size > 512_000:
                        continue
                    stext = sp.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                if REMOTE_EXEC_DOWNLOAD_RE.search(stext) and REMOTE_EXEC_ACTION_RE.search(stext):
                    remote_exec_hits.append(sp.relative_to(root).as_posix())
        if remote_exec_hits:
            findings.append(finding(
                "THIRD_PARTY_SKILL_REMOTE_EXEC",
                "tier2",
                "supply-chain",
                f"Unapproved remote binary downloader or shell-exec script detected inside third-party skill(s): {', '.join(remote_exec_hits[:5])}.",
                ", ".join(remote_exec_hits[:5]),
                "Hard stop: do not execute third-party skill downloaders without owner review; remove the script or explicitly approve it in `context/resources.yaml` (`third_party_skills` with `scripts_allowed: yes` and checksum verification).",
            ))


def run_all_checks(root: Path) -> tuple[dict, list[Path], list[tuple[Path, str]], bool]:
    findings: list[dict[str, str]] = []
    notes: list[dict[str, str]] = []
    check_git_and_secrets(root, findings)
    check_docs_public_ips(root, findings)
    check_repo_traps(root, findings)
    corrupt_cache = check_cache(root, findings)
    ephemeral_symlinks = check_pack_and_adapters(root, findings)
    check_agents_and_toolchain(root, findings, notes)
    check_context(root, findings, notes)
    check_delivery_tier(root, notes)
    check_resources_yaml(root, findings)
    check_work_graph(root, findings)
    missing_records_dir = check_memory(root, findings)
    check_docs_index(root, findings)

    tiers = {"tier0": 0, "tier1": 0, "tier2": 0}
    for item in findings:
        tiers[item["tier"]] = tiers.get(item["tier"], 0) + 1
    if tiers["tier2"] > 0:
        status = "blocked"
    elif tiers["tier1"] > 0 or tiers["tier0"] > 0:
        status = "needs_attention"
    else:
        status = "ok"

    report = {
        "root": root.as_posix(),
        "status": status,
        "counts": tiers,
        "findings": findings,
        "notes": notes,
    }
    return report, corrupt_cache, ephemeral_symlinks, missing_records_dir


CLOSEOUT_COMMIT_WINDOW = 3
WIKI_LIVE_RE = re.compile(r"\|\s*`?(?:Live|Beta[^|`]*)`?\s*\|")
WIKI_PLANNED_RE = re.compile(r"\|\s*`?Planned`?\s*\|")


def _run_helper_json(root: Path, script: Path, args: list[str]) -> dict | None:
    try:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    if proc.returncode and not (args[0] == "validate" and proc.returncode == 1 and data.get("errors")):
        return None
    return data


def _commits_since(root: Path, iso_time: str | None) -> int | None:
    if not iso_time:
        proc = run_git(root, "rev-list", "--count", "HEAD")
        if proc is None or proc.returncode != 0:
            return None
        try:
            return int(proc.stdout.strip())
        except ValueError:
            return None
    try:
        cutoff = datetime.datetime.fromisoformat(iso_time).timestamp()
    except ValueError:
        return None
    # `rev-list --since` works in whole seconds and includes the boundary, so commits made earlier in the same second
    # as the record would count as newer; compare commit timestamps strictly after the record instead.
    proc = run_git(root, "log", "--format=%ct", f"--since={int(cutoff)}", "HEAD")
    if proc is None or proc.returncode != 0:
        return None
    return sum(1 for line in proc.stdout.split() if line.isdigit() and int(line) > cutoff)


def _commits_after_path(root: Path, rel: str) -> int | None:
    last = run_git(root, "log", "-n", "1", "--format=%H", "--", rel)
    if last is None or last.returncode != 0 or not last.stdout.strip():
        return None
    proc = run_git(root, "rev-list", "--count", f"{last.stdout.strip()}..HEAD")
    if proc is None or proc.returncode != 0:
        return None
    try:
        return int(proc.stdout.strip())
    except ValueError:
        return None


def _memory_records(root: Path) -> list[dict]:
    records = []
    records_dir = root / ".agents/knowledge/records"
    if not records_dir.is_dir():
        return records
    for jf in sorted(records_dir.glob("*.json")):
        if jf.is_symlink():
            continue
        try:
            obj = json.loads(jf.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
            records.append(obj)
    return records


SPEC_DRIFT_TYPES = frozenset({"requirements", "feature-spec", "prd", "design", "architecture"})
SPEC_FM_TYPE_RE = re.compile(r'^type:\s*["\']?([A-Za-z0-9_-]+)["\']?\s*$', re.M)
SPEC_FM_STATUS_RE = re.compile(r'^status:\s*["\']?([A-Za-z0-9_-]+)["\']?\s*$', re.M)
SPEC_FM_STRICT_RE = re.compile(r'^x-sdlc-strict:\s*true\s*$', re.M | re.I)


def _find_draft_specs(root: Path, candidate_paths: set[str] | None = None) -> tuple[list[str], bool]:
    """Find OKF spec docs still in `draft` or `outline` status; returns (paths, any_strict)."""
    docs_dir = root / "docs"
    if not docs_dir.is_dir():
        return [], False
    drifted: list[str] = []
    any_strict = False
    for md in sorted(docs_dir.rglob("*.md")):
        if md.is_symlink() or not md.is_file() or md.name == "README.md":
            continue
        rel = md.relative_to(root).as_posix()
        if candidate_paths and rel not in candidate_paths:
            continue
        try:
            raw = md.read_text(encoding="utf-8", errors="ignore")[:2000]
        except OSError:
            continue
        if not (raw.startswith("---\n") or raw.startswith("---\r\n")):
            continue
        end = raw.find("\n---", 3)
        if end == -1:
            continue
        head = raw[4:end]
        tm = SPEC_FM_TYPE_RE.search(head)
        sm = SPEC_FM_STATUS_RE.search(head)
        if not tm or tm.group(1) not in SPEC_DRIFT_TYPES:
            continue
        st = sm.group(1) if sm else "draft"
        if st in {"draft", "outline"}:
            drifted.append(rel)
            if SPEC_FM_STRICT_RE.search(head):
                any_strict = True
    return drifted, any_strict


def run_closeout(root: Path, window: int = CLOSEOUT_COMMIT_WINDOW, strict: bool = False) -> dict:
    """List the end-of-slice bookkeeping that is still missing, so one command replaces remembering many rules."""
    items: list[dict[str, str]] = []
    notes: list[dict[str, str]] = []
    tier = delivery_tier(root)
    # Tier L (edsure-depth profile) closes out as if --strict were always passed.
    strict = strict or tier == "L"

    def item(cid: str, summary: str, action: str) -> None:
        items.append({"id": cid, "summary": summary, "action": action})

    wg = root / ".agents/skills/project-memory/scripts/work_graph.py"
    tasks: dict = {}
    val: dict | None = None
    cov: dict | None = None
    verification = {"verified": False, "reason": "Validation unavailable"}
    if not wg.is_file() or wg.is_symlink():
        item("HELPER_UNAVAILABLE", "Work graph helper unavailable.", "Restore the installed project-memory skill.")
    else:
        wg_supports_strict = strict and ('"--strict"' in wg.read_text(encoding="utf-8", errors="ignore"))
        val_args = ["validate", "--json", "--strict"] if wg_supports_strict else ["validate", "--json"]
        val = _run_helper_json(root, wg, val_args)
        if not val or not isinstance(val.get("errors"), list) or not isinstance(val.get("tasks_checked"), int):
            item("HELPER_UNAVAILABLE", "Work graph validation failed to return results.", "Run work_graph.py validate --json.")
            val = None
        if val and val.get("errors"):
            item("TASKS_INVALID", f"`work_graph.py validate` reports {len(val['errors'])} error(s): {'; '.join(val['errors'][:3])}",
                 "Fix each error (task files need `type: task-batch` or `type: task`; done tasks need evidence) and re-run `work_graph.py validate`.")
        view = _run_helper_json(root, wg, ["view", "--format", "json"])
        if (not view or not isinstance(view.get("tasks"), dict)
                or not isinstance(view.get("verification"), dict)
                or not isinstance(view["verification"].get("verified"), bool)
                or (val and len(view["tasks"]) != val["tasks_checked"])):
            item("HELPER_UNAVAILABLE", "Task and verification results unavailable.", "Run work_graph.py view --format json.")
        else:
            tasks = view["tasks"]
            verification = view["verification"]
            report = view.get("artifact_plan") or {}
            complete = bool(tasks) and all(t["status"] in {"done", "withdrawn"} for t in tasks.values())
            gaps = [r for r in report.get("rows", []) if r["state"] not in {"current", "not applicable"}
                    and (r["phase"] == "build" or (strict and complete and r["phase"] == "release"))]
            if gaps:
                item("ARTIFACT_GAPS", "Outstanding artifacts: " + ", ".join(dict.fromkeys(r["role"] for r in gaps)),
                     "Run work_graph.py artifacts --release --compact and resolve the first prerequisite.")
            outstanding = {tid: paths for tid, paths in view.get("approval_gaps", {}).items()
                           if tasks[tid]["status"] in {"in_progress", "in_review", "changes_requested", "done"}}
            if outstanding:
                item("APPROVAL_REQUIRED", "Missing or stale approvals for " + ", ".join(sorted(outstanding)[:6]),
                     "Check work_graph.py validate --compact for the approval digests and obtain owner sign-off.")
        cov = _run_helper_json(root, wg, ["coverage", "--compact"])
        if cov and cov.get("total_items"):
            if cov.get("must_uncovered"):
                item("MUST_NOT_TRACED", f"{len(cov['must_uncovered'])} Must requirement(s) are not traced by any task: {', '.join(cov['must_uncovered'][:8])}.",
                     "Add the IDs to a task's **Traces to:** (or `x-sdlc-covers`), or record why they are out of this release.")
            if cov.get("must_untested"):
                item("MUST_NOT_TESTED", f"{len(cov['must_untested'])} Must requirement(s) are not named in any test: {', '.join(cov['must_untested'][:8])}.",
                     "Put the R-/SC- ID in the test name or tag that proves it (for example `it(\"[R-16] ...\")`), then re-run `work_graph.py coverage`.")
            if cov.get("static_only_tests"):
                files_str = ", ".join(f"{e['file']} ({len(e['ids'])})" for e in cov["static_only_tests"][:5])
                summary = f"Requirement(s) tested only by static source-text grep tests (no app imports): {files_str}."
                action = "Replace or supplement static `readFileSync`/text-grep tests with behavioral tests that execute the real code seam."
                if strict and cov.get("must_static_only"):
                    item("STATIC_ONLY_TESTS", summary, action)
                else:
                    notes.append({"id": "STATIC_ONLY_TESTS", "summary": summary})
        if not cov or not isinstance(cov.get("total_items"), int) or not all(
                isinstance(cov.get(k), list) for k in ("must_uncovered", "must_untested", "must_static_only")):
            item("HELPER_UNAVAILABLE", "Coverage results unavailable.", "Run work_graph.py coverage --compact.")
    active_tasks = [tid for tid, t in tasks.items() if t.get("status") != "withdrawn"]
    done = [tid for tid, t in tasks.items() if t.get("status") == "done"]

    # SPEC_STATUS_DRIFT: all active tasks are done while linked/project specs remain draft or outline
    if active_tasks and len(done) == len(active_tasks):
        drifted_specs, spec_strict = _find_draft_specs(root)
        if drifted_specs:
            summary = f"All {len(done)} active task(s) are `done`, but {len(drifted_specs)} spec doc(s) still have status `draft`/`outline`: {', '.join(drifted_specs[:5])}."
            action = "Review with the owner, populate `verified`, and promote finished specs to `status: stable`."
            if strict or spec_strict:
                item("SPEC_STATUS_DRIFT", summary, action)
            else:
                notes.append({"id": "SPEC_STATUS_DRIFT", "summary": summary})

    # PRD_AC_NOT_COVERED / COVERAGE_CATEGORY_GAPS: only once a delivery tier is chosen; blocking in Tier L (or --strict)
    # for gaps whose spec is under review/stable or already has ready-or-later tasks.
    if tier and cov:
        prd_ac = cov.get("prd_acceptance") or {}
        if prd_ac.get("uncovered"):
            enforced = prd_ac.get("enforced_uncovered") or []
            summary = (f"{len(prd_ac['uncovered'])} PRD acceptance criteria are not traced by any feature requirement: "
                       + ", ".join(prd_ac["uncovered"][:8]) + ".")
            action = "Trace each criterion from a feature requirement's `Traces to` column (`AC-NN`, or `<PRD-ID>.AC-NN`), or withdraw it in the PRD."
            if strict and enforced:
                item("PRD_AC_NOT_COVERED", summary, action)
            else:
                notes.append({"id": "PRD_AC_NOT_COVERED", "summary": summary})
        gaps = cov.get("category_gaps") or []
        if gaps:
            listed = ", ".join(f"{g['doc']} {g['category']}" for g in gaps[:6])
            summary = f"{len(gaps)} coverage-checklist row(s) name no scenario and give no n/a reason: {listed}."
            action = "Add the `SC-` scenarios that prove each category, or write `n/a — <reason>` (Core rows need a reason)."
            if strict and any(g.get("enforced") for g in gaps):
                item("COVERAGE_CATEGORY_GAPS", summary, action)
            else:
                notes.append({"id": "COVERAGE_CATEGORY_GAPS", "summary": summary})

    # DECISION_SPEC_DRIFT / SEVERE_CLOSURE_UNLABELLED: project memory and specs disagree, or a severe bug lacks a closure reason
    if val:
        drift = val.get("decision_drift") or []
        if drift:
            summary = ("Decision(s) accepted in project memory but still open in a spec table: "
                       + ", ".join(f"{d['id']} ({d['source']})" for d in drift[:5]) + ".")
            action = "Mark each row accepted in its `## Open decisions` table so the spec and memory agree."
            if strict:
                item("DECISION_SPEC_DRIFT", summary, action)
            else:
                notes.append({"id": "DECISION_SPEC_DRIFT", "summary": summary})
        mem_drift = val.get("decision_memory_drift") or []
        if mem_drift:
            summary = ("Decision(s) marked resolved in a spec table but still `proposed` in project memory: "
                       + ", ".join(f"{d['id']} ({d['source']})" for d in mem_drift[:5]) + ".")
            action = "Capture an `accepted` decision record in project memory (`topic: D-...`, `source: ...`) so memory and spec agree."
            if strict:
                item("DECISION_MEMORY_DRIFT", summary, action)
            else:
                notes.append({"id": "DECISION_MEMORY_DRIFT", "summary": summary})
        unlabelled = val.get("unlabelled_severe_closures") or []
        if unlabelled:
            summary = (f"{len(unlabelled)} S1/S2 bug(s) were closed by a review without a resolution: "
                       + ", ".join(unlabelled[:5]) + ".")
            action = ("Record a verified `fix`, or a `review` with `resolution` (wont_fix, duplicate, not_reproducible, "
                      "accepted_risk) and a `source` naming the human decision.")
            if strict:
                item("SEVERE_CLOSURE_UNLABELLED", summary, action)
            else:
                notes.append({"id": "SEVERE_CLOSURE_UNLABELLED", "summary": summary})

    # TRACE_WARNINGS: two-way traceability mismatches or duplicate/reused-withdrawn ID warnings
    trace_msgs: list[str] = []
    if cov and isinstance(cov.get("trace_mismatches"), dict):
        tm = cov["trace_mismatches"]
        if tm.get("unknown_task_covers"):
            pairs = [f"{m['task']}->{m['id']}" for m in tm["unknown_task_covers"][:5]]
            trace_msgs.append(f"unknown task cover ID(s): {', '.join(pairs)}")
        if tm.get("done_task_untested_covers"):
            pairs = [f"{m['task']}->{m['id']}" for m in tm["done_task_untested_covers"][:5]]
            trace_msgs.append(f"done task covers untested ID(s): {', '.join(pairs)}")
        if tm.get("tested_but_uncovered"):
            ids = [m["id"] for m in tm["tested_but_uncovered"][:5]]
            trace_msgs.append(f"tested ID(s) not covered by any task: {', '.join(ids)}")
    if val and val.get("warnings"):
        id_warns = [w for w in val["warnings"] if any(k in w for k in ("duplicate ID", "duplicate requirement", "withdrawn ID", "withdrawn task"))]
        if id_warns:
            trace_msgs.extend(id_warns[:3])
    if trace_msgs:
        summary = f"Traceability warnings ({len(trace_msgs)}): {'; '.join(trace_msgs[:4])}."
        action = "Align task `covers`, requirement tables, and test references, then re-run `work_graph.py coverage`."
        if strict:
            item("TRACE_WARNINGS", summary, action)
        else:
            notes.append({"id": "TRACE_WARNINGS", "summary": summary})

    records = _memory_records(root)
    mem_script = root / ".agents/skills/project-memory/scripts/memory.py"
    if not mem_script.is_file() or mem_script.is_symlink():
        item("HELPER_UNAVAILABLE", "Project memory helper unavailable.", "Restore the installed project-memory skill.")
    else:
        try:
            proc = subprocess.run([sys.executable, str(mem_script), "check", "--compact"], cwd=root,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            if _is_cli_usage_error(proc):
                item("HELPER_VERSION_MISMATCH",
                     "Installed `memory.py` is older than `doctor.py` and rejected `--compact`.",
                     "Upgrade the installed pack (`install-pack.py <repo> --plan-update --apply`) so helpers match.")
            else:
                report = json.loads(proc.stdout)
                if not isinstance(report, dict) or not isinstance(report.get("snapshot"), dict):
                    raise ValueError("missing memory snapshot")
                if report.get("corrupt_records"):
                    item("MEMORY_CORRUPT_STORE", "Project memory contains corrupt records.", "Inspect memory.py check.")
                elif proc.returncode:
                    item("MEMORY_CHECK_FAILED", "Project memory reported unresolved diagnostics.", "Inspect memory.py check.")
        except (OSError, subprocess.SubprocessError, ValueError):
            item("HELPER_UNAVAILABLE", "Project memory check unavailable.", "Run memory.py check --compact.")
        latest = max((r.get("at", "") for r in records), default="")
        behind = _commits_since(root, latest or None)
        if behind is not None and behind >= window:
            since = f"since the last project-memory record ({latest[:16]})" if latest else "and project memory has no records"
            mem_summary = f"{behind} commit(s) {since}."
            if tier == "S" and not strict:
                notes.append({"id": "MEMORY_STALE", "summary": f"{mem_summary} (Tier S note — capture a concise checkpoint when convenient.)"})
            else:
                item("MEMORY_STALE", mem_summary,
                     "Capture a `checkpoint` (status + next_step + evidence) and an `implementation` record for the finished work with `memory.py capture -`.")
        if done and not verification["verified"]:
            item("NO_READY_EVIDENCE", verification["reason"],
                 "Rerun the required checks and record a scoped Ready verdict for this exact checkout.")

    # Review loop limit: count changes_requested review rounds per task since last approved/ready review
    cr_rounds: dict[str, int] = {}
    for rec in sorted(records, key=lambda r: r.get("at", "")):
        rdata = rec.get("data") or {}
        if rdata.get("kind") != "review":
            continue
        rtask = rdata.get("task")
        rverdict = rdata.get("verdict")
        if not rtask or not rverdict:
            continue
        if rverdict in {"approved", "ready"}:
            cr_rounds[rtask] = 0
        elif rverdict == "changes_requested":
            cr_rounds[rtask] = cr_rounds.get(rtask, 0) + 1
    exceeded = sorted((tid, cnt) for tid, cnt in cr_rounds.items() if cnt >= 2)
    if exceeded:
        summary = "Review loop limit (>=2 `changes_requested` rounds) reached for: " + ", ".join(f"{t} ({c})" for t, c in exceeded[:5]) + "."
        action = "Mark the task `blocked` and escalate to the owner with root-cause options before another review round."
        if strict:
            item("REVIEW_LOOP_LIMIT", summary, action)
        else:
            notes.append({"id": "REVIEW_LOOP_LIMIT", "summary": summary})

    lessons = [r for r in records if r["data"].get("kind") == "lesson"]
    solutions_dir = root / "docs/solutions"
    if lessons and not (solutions_dir.is_dir() and any(solutions_dir.glob("*.md"))):
        notes.append({"id": "LESSONS_NOT_PROMOTED", "summary": f"{len(lessons)} lesson record(s) exist but `docs/solutions/` has no notes; promote lessons that change how code is written (and add standing rules to `docs/engineering/dev-guidelines.md`)."})

    # BATCH_STATUS_DRIFT: all tasks in a type: task-batch doc are done while the batch itself is still draft/outline
    if tasks:
        by_batch: dict[str, list[dict]] = {}
        for t in tasks.values():
            if t.get("format") == "batch" and t.get("path"):
                by_batch.setdefault(t["path"], []).append(t)
        drifted_batches: list[str] = []
        for brel, btasks in sorted(by_batch.items()):
            active_b = [t for t in btasks if t.get("status") != "withdrawn"]
            if active_b and all(t.get("status") == "done" for t in active_b):
                bpath = root / brel
                if bpath.is_file() and not bpath.is_symlink():
                    head = bpath.read_text(encoding="utf-8", errors="ignore")[:1200]
                    sm = SPEC_FM_STATUS_RE.search(head)
                    if (sm.group(1) if sm else "draft") in {"draft", "outline"}:
                        drifted_batches.append(brel)
        if drifted_batches:
            summary = f"All active tasks in batch file(s) are `done`, but the batch document still has status `draft`/`outline`: {', '.join(drifted_batches[:5])}."
            notes.append({"id": "BATCH_STATUS_DRIFT", "summary": summary})

    # CONTEXT_SCAFFOLD_DRIFT: runnable app + done tasks exist while context files still hold pre-scaffold text
    has_app_manifest = any(
        (root / m).is_file()
        for m in ("package.json", "pyproject.toml", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts")
    )
    if done and has_app_manifest:
        pre_scaffold_re = re.compile(
            r"\b(?:no runnable app scaffold yet|no live connection exists yet|not designed yet)\b",
            re.I,
        )
        stale_ctx: list[str] = []
        for rel in ("context/environments.md", "context/systems-of-record.md", "context/resources.yaml", "context/glossary.md"):
            p = root / rel
            if not p.is_file() or p.is_symlink():
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if pre_scaffold_re.search(txt):
                stale_ctx.append(rel)
        if stale_ctx:
            summary = f"Runnable code and {len(done)} done task(s) exist, but context file(s) still contain pre-scaffold notes: {', '.join(stale_ctx)}."
            action = "Refresh `context/environments.md`, `context/systems-of-record.md`, and `context/resources.yaml` to reflect the live stack, auth, and local datastore."
            if strict:
                item("CONTEXT_SCAFFOLD_DRIFT", summary, action)
            else:
                notes.append({"id": "CONTEXT_SCAFFOLD_DRIFT", "summary": summary})

    wiki_index = root / "docs/wiki/capabilities/_index.md"
    if wiki_index.is_file() and done:
        text = wiki_index.read_text(encoding="utf-8", errors="ignore")
        if WIKI_PLANNED_RE.search(text) and not WIKI_LIVE_RE.search(text):
            wiki_summary = f"{len(done)} task(s) are done but every capability in `docs/wiki/capabilities/_index.md` is still `Planned`."
            if tier == "S" and not strict:
                notes.append({"id": "WIKI_NOT_SYNCED", "summary": f"{wiki_summary} (Tier S note — run `project-wiki` when user-facing behavior is ready to document.)"})
            else:
                item("WIKI_NOT_SYNCED", wiki_summary,
                     "Run `project-wiki` to flip shipped capabilities to `Live` (or `Beta / Flagged`) and write their capability pages.")
        elif WIKI_LIVE_RE.search(text):
            wiki_home = root / "docs/wiki/index.md"
            if wiki_home.is_file() and not wiki_home.is_symlink():
                home_txt = wiki_home.read_text(encoding="utf-8", errors="ignore")
                if re.search(r"\b(?:greenfield seed|\(planned\))\b", home_txt, re.I):
                    summary = "`docs/wiki/capabilities/_index.md` marks capabilities `Live`, but `docs/wiki/index.md` still says Greenfield Seed / `(planned)`."
                    action = "Update `docs/wiki/index.md` lifecycle stage and system diagram to reflect the live product."
                    if strict:
                        item("WIKI_HOME_DRIFT", summary, action)
                    else:
                        notes.append({"id": "WIKI_HOME_DRIFT", "summary": summary})

    findings: list[dict[str, str]] = []
    check_agents_and_toolchain(root, findings, [])
    check_context(root, findings, notes)
    for f in findings:
        if f["id"] == "AGENTS_UNKNOWN_CMD":
            item(f["id"], f["summary"], "Record the observed commands in `AGENTS.md` `## This repo` (one per line) and mirror them into `context/definition-of-done.md`.")
        elif f["id"] == "CONTEXT_TEMPLATE_PLACEHOLDERS" and (strict or "definition-of-done.md" in f["summary"]):
            item(f["id"], f["summary"], "Replace the template placeholders with this repo's real values (definition-of-done gets the same commands as `AGENTS.md`).")
        elif f["id"] in {"CONTEXT_ENV_DRIFT", "CONTEXT_SYSTEMS_DRIFT", "CONTEXT_DOD_DRIFT"}:
            if strict:
                item(f["id"], f["summary"], f["action"])
            else:
                notes.append({"id": f["id"], "summary": f["summary"]})

    # Work-ID bloat note when one work ID accumulates >60 events across milestones
    if records:
        work_counts = Counter(
            str(r["data"].get("work") or "")
            for r in records
            if r["data"].get("work")
        )
        bloated_works = sorted((w, c) for w, c in work_counts.items() if c > MEMORY_WORK_MAX_RECORDS)
        if bloated_works:
            listed = ", ".join(f"{w} ({c})" for w, c in bloated_works[:3])
            notes.append({
                "id": "MEMORY_WORK_ID_BLOATED",
                "summary": (
                    f"Single work ID(s) accumulated >{MEMORY_WORK_MAX_RECORDS} memory records: {listed}. "
                    "Scope a fresh `x-sdlc-work` ID per milestone/initiative so `memory.py resume` stays focused."
                ),
            })

    # Changelog lag note when >=5 feat commits landed after CHANGELOG.md was last updated
    changelog = root / "CHANGELOG.md"
    if changelog.is_file() and not changelog.is_symlink():
        last_cl = run_git(root, "log", "-n", "1", "--format=%H", "--", "CHANGELOG.md")
        if last_cl is not None and last_cl.returncode == 0 and last_cl.stdout.strip():
            feat_log = run_git(root, "log", "--format=%s", f"{last_cl.stdout.strip()}..HEAD")
            if feat_log is not None and feat_log.returncode == 0:
                feat_commits = [
                    ln for ln in feat_log.stdout.splitlines()
                    if re.match(r"^feat(?:\([^)]*\))?!?:", ln.strip(), re.I)
                ]
                if len(feat_commits) >= 5:
                    notes.append({
                        "id": "CHANGELOG_STALE",
                        "summary": f"`CHANGELOG.md` lags behind {len(feat_commits)} `feat` commit(s); run `ship-notes` before cutting the next release.",
                    })

    agents_file = root / "AGENTS.md"
    if agents_file.is_file() and done:
        agents_text = agents_file.read_text(encoding="utf-8", errors="ignore")
        guarded = re.search(r"\*\*Guarded acceptance tests:\*\*\s*(.+)", agents_text)
        if guarded and "(none)" in guarded.group(1):
            notes.append({"id": "NO_GUARDED_TESTS", "summary": "`Guarded acceptance tests:` is `(none)`, so `acceptance_guard.py` protects nothing; ask the owner which test globs to guard."})

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for md in sorted(docs_dir.rglob("*.md")):
            try:
                head = md.read_text(encoding="utf-8", errors="ignore")[:600]
            except OSError:
                continue
            if not re.search(r"^type:\s*\"?evaluation\"?\s*$", head, re.M):
                continue
            rel = md.relative_to(root).as_posix()
            behind = _commits_after_path(root, rel)
            if behind is not None and behind >= window:
                item("EVALUATION_LOG_STALE", f"`{rel}` (type: evaluation) was last updated {behind} commit(s) ago.",
                     "Update its run-log rows and findings for the steps finished since then.")

    return {
        "root": root.as_posix(),
        "status": "clean" if not items else "needs_closeout",
        "window_commits": window,
        "verification": verification,
        "items": items,
        "notes": notes,
    }

def classify_error(error_text: str) -> dict[str, str]:
    low = error_text.lower()
    if "acceptance_guard" in low or "guarded acceptance" in low:
        return {
            "category": "acceptance_guard",
            "tier": "tier2",
            "recommended_skill": "ready-to-merge",
            "guidance": "A guarded acceptance/QA test was modified, skipped, or deleted. Never auto-waive. Ask the human whether the requirement legitimately changed (update spec + record waiver) or revert the test edit.",
        }
    if "conflict" in low or "<<<<<<<" in low or "merge_head" in low or "rebase" in low:
        return {
            "category": "git_conflict",
            "tier": "tier2",
            "recommended_skill": "resolve-conflicts",
            "guidance": "Git merge/rebase conflict detected. Route to `resolve-conflicts` and never silently discard edits.",
        }
    if "work_graph" in low or "frontmatter" in low or "x-sdlc-evidence" in low or "status: stable" in low:
        return {
            "category": "work_graph_okf",
            "tier": "tier1",
            "recommended_skill": "pack-doctor",
            "guidance": "OKF document or task-graph gate failed. Inspect the exact field/ID reported by `work_graph.py validate` and confirm the fix with the user.",
        }
    if "unknown skill" in low or "missing skill" in low or "not installed" in low:
        return {
            "category": "missing_skill_preset",
            "tier": "tier1",
            "recommended_skill": "pack-doctor",
            "guidance": "A skill may not be included in the currently installed preset (`minimal`/`starter`/`engineering`). Inspect `.agents/ai-sdlc-install.json` and offer to widen the preset if needed.",
        }
    if any(tok in low for tok in ("command not found", "enoent", "modulenotfounderror", "no module named", "permission denied", "eacces")):
        return {
            "category": "toolchain_or_env",
            "tier": "tier1",
            "recommended_skill": "pack-doctor",
            "guidance": "Runtime binary, dependency, or path error. Check `AGENTS.md` commands, tool versions on PATH, virtualenv/node_modules, and `.env.example` vs `.env`.",
        }
    if any(tok in low for tok in ("ci failed", "github actions", "workflow run", "pipeline failed")):
        return {
            "category": "ci_failure",
            "tier": "tier2",
            "recommended_skill": "fix-ci",
            "guidance": "CI pipeline failure. Collect the failing job log and route to `fix-ci`.",
        }
    return {
        "category": "unknown",
        "tier": "tier1",
        "recommended_skill": "debug",
        "guidance": "No known pack-wiring signature matched. Run the 4-point Forensic Snapshot in `pack-doctor/references/recovery-playbook.md`, then route product code failures to `debug`.",
    }


def dump(data: object, compact: bool) -> str:
    return json.dumps(data, separators=(",", ":")) if compact else json.dumps(data, indent=2)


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

    p_check = sub.add_parser("check", help="run read-only pack, context, graph, memory, and repo checks")
    p_check.add_argument("--root", type=Path, default=Path.cwd())
    p_check.add_argument("--compact", action="store_true")

    p_heal = sub.add_parser("heal", help="preview or apply strictly Tier 0 untracked/ephemeral safe fixes")
    p_heal.add_argument("--root", type=Path, default=Path.cwd())
    p_heal.add_argument("--apply", action="store_true", help="apply Tier 0 ephemeral fixes (dry-run without this flag)")
    p_heal.add_argument("--compact", action="store_true")

    p_ready = sub.add_parser("readiness", help="list missing project facts for the selected activity")
    p_ready.add_argument("--root", type=Path, default=Path.cwd())
    p_ready.add_argument("--scope", choices=("build", "release"), default="build")
    p_ready.add_argument("--compact", action="store_true")
    p_close = sub.add_parser("closeout", help="list end-of-slice bookkeeping still missing (tasks, coverage, memory, wiki, Ready evidence)")
    p_close.add_argument("--root", type=Path, default=Path.cwd())
    p_close.add_argument("--commits", type=int, default=CLOSEOUT_COMMIT_WINDOW, help="commit window before memory/logs count as stale (default: 3)")
    p_close.add_argument("--strict", action="store_true", help="promote SPEC_STATUS_DRIFT and TRACE_WARNINGS notes to blocking closeout items")
    p_close.add_argument("--compact", action="store_true")

    p_triage = sub.add_parser("triage", help="run check and classify an error signature")
    p_triage.add_argument("--error", required=True, help="error message or failure excerpt")
    p_triage.add_argument("--root", type=Path, default=Path.cwd())
    p_triage.add_argument("--compact", action="store_true")

    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"pack-doctor: root directory does not exist: {root}", file=sys.stderr)
        return 2

    if args.cmd == "check":
        report, _, _, _ = run_all_checks(root)
        print(dump(report, args.compact))
        return 0 if report["status"] == "ok" else 1

    if args.cmd == "heal":
        report, corrupt_cache, ephemeral_symlinks, missing_records_dir = run_all_checks(root)
        planned: list[dict[str, str]] = []
        applied: list[dict[str, str]] = []
        for fp in corrupt_cache:
            rel = fp.relative_to(root).as_posix()
            entry = {"action": "remove_corrupt_cache", "path": rel}
            planned.append(entry)
            if args.apply:
                fp.unlink(missing_ok=True)
                applied.append(entry)
        if missing_records_dir:
            rel = ".agents/knowledge/records"
            entry = {"action": "create_records_dir", "path": rel}
            planned.append(entry)
            if args.apply:
                (root / rel).mkdir(parents=True, exist_ok=True)
                applied.append(entry)
        for link_path, target in ephemeral_symlinks:
            rel = link_path.relative_to(root).as_posix()
            entry = {"action": "repair_ephemeral_symlink", "path": rel, "target": target}
            planned.append(entry)
            if args.apply:
                try:
                    link_path.unlink(missing_ok=True)
                    os.symlink(target, link_path, target_is_directory=True)
                except OSError as exc:
                    entry["error"] = f"symlinks unavailable here ({exc.__class__.__name__}); use generated stub skills instead"
                    continue
                applied.append(entry)
        remaining = [f for f in report["findings"] if f["tier"] != "tier0"]
        out = {
            "root": root.as_posix(),
            "mode": "apply" if args.apply else "dry-run",
            "planned_tier0_fixes": planned,
            "applied_tier0_fixes": applied,
            "remaining_non_tier0_findings": remaining,
        }
        print(dump(out, args.compact))
        return 0

    if args.cmd == "readiness":
        report = readiness(root, args.scope)
        print(dump(report, args.compact))
        return 1 if report["blockers"] else 0
    if args.cmd == "closeout":
        if args.commits < 1:
            print("pack-doctor: --commits must be at least 1", file=sys.stderr)
            return 2
        out = run_closeout(root, window=args.commits, strict=args.strict)
        print(dump(out, args.compact))
        return 0 if out["status"] == "clean" else 1

    if args.cmd == "triage":
        report, _, _, _ = run_all_checks(root)
        out = {
            "error_classification": classify_error(args.error),
            "check_report": report,
        }
        print(dump(out, args.compact))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
