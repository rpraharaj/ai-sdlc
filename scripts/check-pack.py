#!/usr/bin/env python3
"""Validate this pack's skills, agents, playbooks, workflows, and denylist."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import pkgutil
import re
import subprocess
import sys
import sysconfig
from collections.abc import Collection
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pack_files import (
    NAVIGATION, PRESET_NAMES, SKILLS_DIR, is_secret_filename, optional_payload, payload_paths, program_owned,
    skill_names, tracked_paths, without_skills, workflow_names,
)

if sys.version_info < (3, 9):
    sys.exit("check-pack.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")

ROOT = Path(__file__).resolve().parents[1]

WAVE1 = [
    "write-opportunity",
    "synthesize-discovery",
    "write-requirements",
    "map-process",
    "write-nfr",
    "write-integration-contract",
    "write-test-strategy",
    "plan-uat",
    "update-raid",
    "write-status",
    "assess-change",
    "write-runbook",
]

WAVE2 = [
    "prioritize-backlog",
    "design-experiment",
    "spec-analytics",
    "review-architecture",
    "write-spike",
    "classify-data",
    "write-ui-spec",
    "map-design-handoff",
    "write-api-examples",
    "plan-data-migration",
    "a11y-pass",
    "write-test-plan",
    "charter-exploratory",
    "triage-defect",
    "build-regression-pack",
    "review-pipeline",
    "diff-environments",
    "spec-observability",
    "plan-rollback",
    "plan-increment",
    "triage-blockers",
    "draft-steerco",
    "map-dependencies",
]

CORE = [
    "project-memory",
    "project-wiki",
    "pack-doctor",
    "command-center",
    "drive-delivery",
    "shape-idea",
    "setup-context",
    "onboard-codebase",
    "setup-ci-cd",
    "write-prd",
    "shape-work",
    "write-dev-tasks",
    "write-architecture",
    "write-design-system",
    "design-interface",
    "create-mockup",
    "verify-mockup",
    "review-mockup",
    "write-data-model",
    "write-design",
    "record-decision",
    "explore-codebase",
    "explain-code",
    "implement-change",
    "write-tests",
    "debug",
    "refactor-safely",
    "data-change",
    "review-change",
    "lean-review",
    "engineering-bar",
    "security-pass",
    "performance",
    "production-pass",
    "verify-ui",
    "ready-to-merge",
    "cut-release",
    "ship-notes",
    "incident-triage",
    "fix-ci",
    "handoff",
    "start-project",
    "write-docs",
    "commit",
    "open-pr",
    "revert-change",
    "resolve-conflicts",
    "upgrade-deps",
    "write-postmortem",
    "sunset-feature",
]

EXPECTED_SKILLS = WAVE1 + WAVE2 + CORE

EXPECTED_AGENTS = [
    "explore",
    "planner",
    "shaper",
    "implementer",
    "reviewer",
    "verifier",
    "releaser",
    "coordinator",
    "incident-lead",
]

EXPECTED_PLAYBOOKS = [
    "program-manager",
    "project-manager",
    "product-manager",
    "business-analyst",
    "solution-architect",
    "ui-developer",
    "backend-developer",
    "qa",
    "devops",
]

EXPECTED_WORKFLOWS = [
    "idea-to-production",
    "onboard-repo",
    "shape-initiative",
    "design-initiative",
    "deliver-slice",
    "release-train",
    "weekly-program",
    "incident",
]

EXPECTED_ADAPTERS = [
    "antigravity",
    "claude",
    "cursor",
    "copilot",
    "gemini",
    "kiro",
    "codex",
    "generic",
]

ADAPTER_PROCEDURE = (
    "Is this the right skill",
    "Quality bar",
    "## Procedure",
)

SKILL_HEADINGS = [
    "Is this the right skill",
    "Required inputs",
    "Human decisions",
    "Procedure",
    "Output",
    "Quality bar",
    "Done",
]

AGENT_SNIPPETS = [
    "May use tool kinds:",
    "Mode:",
    "May edit product code:",
    "May run commands:",
    "Must not:",
    "Session rules",
]

PLAYBOOK_SNIPPETS = ["Jobs", "Run", "Own", "Consume", "Still decide"]

WORKFLOW_SNIPPETS = [
    "When to use",
    "When not to use",
    "Inputs",
    "Outputs",
    "Steps",
    "Human gate",
    "Failure",
    "Done",
]

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

DENYLIST = [
    (re.compile(r"run_terminal_command"), "vendor tool name"),
    (re.compile(r"spawn_subagent"), "vendor tool name"),
    (re.compile(r"\brun_command\b"), "vendor tool name"),
    (re.compile(r"\bview_file\b"), "vendor tool name"),
    (re.compile(r"\bwrite_to_file\b"), "vendor tool name"),
    (re.compile(r"\bmcp__[a-z0-9_]+"), "vendor tool name"),
    (re.compile(r"^disable-model-invocation\s*:", re.M), "vendor frontmatter"),
    (re.compile(r"^when-to-use\s*:", re.M), "vendor frontmatter"),
    (re.compile(r"^user-invocable\s*:", re.M), "vendor frontmatter"),
    (re.compile(r"^alwaysApply\s*:", re.M), "vendor frontmatter"),
    (re.compile(r"You are (?:Grok|Claude|Copilot|Cursor|Antigravity|Kiro|Codex|Gemini)\b", re.I), "vendor persona"),
    (re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]"), "invisible Unicode tag or bidi override"),
]

SECRET_AND_PATH_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "API secret key"),
    (re.compile(r"\bgh[po]_[A-Za-z0-9]{20,}\b"), "GitHub token"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "Google API key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
    (re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"), "private key PEM"),
    (re.compile(r"(?:/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/)"), "local home directory path"),
]

EXTERNAL_CDN_RE = re.compile(r"<(?:script|link)\b[^>]+(?:src|href)\s*=\s*['\"]https?://", re.I)

SCAN_DIRS = ("skills", "context", "templates", "agents", "playbooks", "workflows")

FRONTMATTER_FIELDS = {"name", "description", "license", "compatibility", "metadata"}
STAGES = {"10-discover", "20-shape", "30-design", "40-build", "50-verify", "60-release", "70-govern"}
SEMVER = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\Z")
REFERENCE = re.compile(r"(?:\.\./[a-z0-9-]+/)?references/[a-zA-Z0-9_./-]+\.md")
PROFILE_REQUIREMENTS = {
    "write-tests": {"implementer"}, "implement-change": {"implementer"},
    "ready-to-merge": {"verifier"}, "cut-release": {"releaser"},
    "review-change": {"reviewer"}, "review-architecture": {"reviewer"},
    "write-status": {"coordinator"}, "explore-codebase": {"explore"},
    "onboard-codebase": {"explore"}, "setup-context": {"planner"},
    "setup-ci-cd": {"implementer", "releaser"}, "a11y-pass": {"reviewer"},
    "resolve-conflicts": {"implementer"}, "upgrade-deps": {"implementer"},
    "write-postmortem": {"incident-lead", "coordinator"},
}


def scalar(value: str) -> str:
    """Read the deliberately small YAML string subset used by this pack."""
    if value.startswith('"'):
        try:
            result = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid quoted scalar: {value!r}") from exc
        if not isinstance(result, str):
            raise ValueError("frontmatter scalar must be a string")
        return result
    if value.startswith("'"):
        if not re.fullmatch(r"'(?:[^']|'')*'", value):
            raise ValueError(f"invalid quoted scalar: {value!r}")
        return value[1:-1].replace("''", "'")
    if (not value or value[0] in "[{}]&*!|>\"%@`" or value.endswith(":")
            or ": " in value or " #" in value or "\t" in value
            or value.lower() in {"true", "false", "null", "~", "yes", "no", "on", "off"}
            or value[0] in "+-0123456789"):
        raise ValueError(f"unsupported scalar {value!r}; quote strings, do not use YAML collections or aliases")
    return value


def parse_frontmatter(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("unterminated frontmatter") from exc
    fields: dict = {}
    index = 1
    while index < end:
        line = lines[index]
        index += 1
        if not line.strip() or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-z][a-z0-9-]*):(?: (.*))?", line)
        if not match:
            raise ValueError(f"unsupported frontmatter line or indentation: {line!r}")
        key, value = match.group(1), match.group(2) or ""
        if key in fields:
            raise ValueError(f"duplicate frontmatter key: {key}")
        if key not in FRONTMATTER_FIELDS:
            raise ValueError(f"unsupported frontmatter field: {key}")
        if key == "metadata":
            if value:
                raise ValueError("metadata must be an indented mapping of string scalars")
            metadata: dict[str, str] = {}
            while index < end and lines[index].startswith("  "):
                child = re.fullmatch(r"  ([a-z][a-z0-9-]*): (.+)", lines[index])
                if not child:
                    raise ValueError(f"invalid metadata scalar: {lines[index]!r}")
                name, content = child.groups()
                if name in metadata:
                    raise ValueError(f"duplicate metadata key: {name}")
                metadata[name] = scalar(content)
                index += 1
            fields[key] = metadata
        elif value in {">", "|"}:
            block = []
            while index < end and (lines[index].startswith("  ") or not lines[index].strip()):
                block.append(lines[index][2:])
                index += 1
            fields[key] = (" " if value == ">" else "\n").join(block).strip()
        else:
            fields[key] = scalar(value)
    return fields, "\n".join(lines[end + 1:]).lstrip("\n")


def prose(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*$", "", text, flags=re.M | re.S)


def sections(text: str) -> dict[str, str]:
    parts = re.split(r"^## ([^\n]+)\n", prose(text), flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}


def check_skill(dirpath: Path, errors: list[str], root: Path, team_owned: Collection[Path] = ()) -> None:
    skill_md = dirpath / "SKILL.md"
    rel = skill_md.relative_to(root).as_posix()
    if not skill_md.is_file():
        errors.append(f"{rel}: missing SKILL.md")
        return
    text = skill_md.read_text(encoding="utf-8")
    try:
        meta, body = parse_frontmatter(text)
    except ValueError as exc:
        errors.append(f"{rel}: {exc}")
        return
    name, desc = meta.get("name", ""), meta.get("description", "")
    if not NAME_RE.fullmatch(name) or len(name) > 64 or name != dirpath.name:
        errors.append(f"{rel}: invalid name {name!r}; must match directory and be at most 64 characters")
    if not desc or len(desc) > 1024:
        errors.append(f"{rel}: description must have 1–1024 characters")
    metadata = meta.get("metadata", {})
    if metadata.get("pack") != "ai-sdlc":
        errors.append(f"{rel}: metadata.pack must be ai-sdlc")
    if not SEMVER.fullmatch(metadata.get("version", "")):
        errors.append(f"{rel}: metadata.version must use stable semver major.minor.patch")
    if metadata.get("stage") not in STAGES:
        errors.append(f"{rel}: missing or invalid metadata.stage")
    if len(body.splitlines()) >= 500:
        errors.append(f"{rel}: body must be under 500 lines")
    found = sections(body)
    titles = re.findall(r"^## ([^\n]+)", prose(body), re.M)
    if len(titles) != len(set(titles)):
        errors.append(f"{rel}: duplicate section heading")
    for heading in SKILL_HEADINGS:
        if not any(title.rstrip("?") == heading or title.startswith(heading + " (") for title in found):
            errors.append(f"{rel}: missing heading {heading!r}")
    if not re.search(r"^- \[[ xX]\] .+", found.get("Quality bar", ""), re.M):
        errors.append(f"{rel}: Quality bar needs a yes/no checklist")
    routing = found.get("Is this the right skill?", found.get("Is this the right skill", ""))
    # The question mark is part of the canonical heading.
    if not routing:
        routing = next((content for title, content in found.items() if title.startswith("Is this the right skill")), "")
    if not re.search(r"^\|.*\|.*\|", routing, re.M):
        errors.append(f"{rel}: routing needs a handoff table")
    refs = dirpath / "references"
    if not refs.is_dir() or not any(refs.glob("*.md")):
        errors.append(f"{rel}: missing references/*.md template")
    if not REFERENCE.search(found.get("Output", "")):
        errors.append(f"{rel}: Output needs a template reference")
    references = set(REFERENCE.findall(body))
    if not references:
        errors.append(f"{rel}: missing reference to an output template")
    for target in sorted(references):
        path = (dirpath / target).resolve()
        if any(path.is_relative_to(folder) for folder in team_owned):
            continue  # The product kept its own version of that skill; its files are the team's to shape.
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            errors.append(f"{rel}: missing reference {target}")


def check_named_markdown(folder: Path, expected: list[str], snippets: list[str],
                         errors: list[str], label: str, root: Path, allow_extra: bool = False) -> None:
    if not folder.is_dir():
        errors.append(f"{folder.relative_to(root).as_posix()}: missing")
        return
    found = {p.stem for p in folder.glob("*.md") if p.name != "README.md"}
    for name in sorted(set(expected) - found):
        errors.append(f"missing {label}: {name}")
    if allow_extra:
        found &= set(expected)
    else:
        for name in sorted(found - set(expected)):
            errors.append(f"unexpected {label}: {name}")
    for name in sorted(found):
        path = folder / f"{name}.md"
        text = prose(path.read_text(encoding="utf-8"))
        for snippet in snippets:
            if snippet.lower() not in text.lower():
                errors.append(f"{path.relative_to(root).as_posix()}: missing {snippet!r}")


def check_workflows(root: Path, errors: list[str], skills: Collection[str], paths: list[Path] | None = None) -> None:
    for path in sorted(paths if paths is not None else (root / "workflows").glob("*.md")):
        if not path.is_file():
            continue  # Missing named files are reported by check_named_markdown.
        steps = sections(path.read_text(encoding="utf-8")).get("Steps", "")
        for step in re.split(r"^\d+\. ", steps, flags=re.M):
            match = re.search(r"Skill: `([^`]+)`", step)
            if not match:
                if "Skill:" in step:
                    errors.append(f"{path.relative_to(root).as_posix()}: malformed Skill reference")
                continue
            skill = match.group(1)
            if skill not in skills:
                errors.append(f"{path.relative_to(root).as_posix()}: unknown skill {skill}")
            profile_line = re.search(r"Agent profile: ([^\n]+)", step)
            profiles = re.findall(r"`([^`]+)`", profile_line.group(1)) if profile_line else []
            if not profiles:
                errors.append(f"{path.relative_to(root).as_posix()}: skill {skill} needs an Agent profile")
            for profile in profiles:
                if profile not in EXPECTED_AGENTS:
                    errors.append(f"{path.relative_to(root).as_posix()}: unknown profile {profile}")
                permitted = PROFILE_REQUIREMENTS.get(skill)
                if permitted and profile not in permitted:
                    errors.append(f"{path.relative_to(root).as_posix()}: {skill} requires {' or '.join(sorted(permitted))}, not {profile}")


def check_links(root: Path, paths: list[Path], errors: list[str], team_owned: Collection[Path] = ()) -> None:
    for path in paths:
        text = prose(path.read_text(encoding="utf-8"))
        for match in re.finditer(r"\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", text):
            target = match.group(1).strip("<>")
            try:
                parsed = urlsplit(target)
            except ValueError:
                errors.append(f"{path.relative_to(root).as_posix()}: invalid link {target}")
                continue
            if parsed.scheme or target.startswith(("#", "//")):
                continue
            resolved = (path.parent / unquote(parsed.path)).resolve()
            if any(resolved.is_relative_to(folder) for folder in team_owned):
                continue
            if not resolved.is_relative_to(root.resolve()) or not resolved.exists():
                errors.append(f"{path.relative_to(root).as_posix()}: missing link {target}")


def check_denylist(root: Path, errors: list[str], folders: list[Path] | None = None) -> None:
    for folder in folders if folders is not None else [root / name for name in SCAN_DIRS]:
        for path in [folder] if folder.is_file() else folder.rglob("*"):
            if is_secret_filename(path) and (path.is_file() or path.is_symlink()):
                errors.append(f"{path.relative_to(root).as_posix()}: secret filename forbidden in pack")
                continue
            if not path.is_file() or path.suffix not in {".md", ".py", ".sh", ".yaml", ".yml"}:
                continue
            text = path.read_text(encoding="utf-8")
            for pattern, why in DENYLIST:
                if pattern.search(text):
                    errors.append(f"{path.relative_to(root).as_posix()}: denylist ({why}) matched {pattern.pattern}")


def check_adapters(root: Path, errors: list[str]) -> None:
    folder = root / "adapters"
    if not (folder / "README.md").is_file():
        errors.append("adapters: missing README.md")
    found = {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()
    if found != set(EXPECTED_ADAPTERS):
        errors.append("adapters: missing or unexpected adapter directories")
    for path in folder.rglob("*"):
        if path.name == "SKILL.md":
            errors.append(f"{path.relative_to(root).as_posix()}: adapters must not contain SKILL.md")
        if not path.is_file() or path.suffix not in {".md", ".mdc"}:
            continue
        text = path.read_text(encoding="utf-8")
        if "AGENTS.md" not in text or any(banned in text for banned in ADAPTER_PROCEDURE):
            errors.append(f"{path.relative_to(root).as_posix()}: adapters must be pointers to AGENTS.md, without procedures")


def run_check(script: Path, args: list[str], errors: list[str], timeout: int = 300) -> None:
    if not script.is_file():
        errors.append(f"missing check: {script.name}")
        return
    try:
        result = subprocess.run([sys.executable, str(script), *args], cwd=script.parent.parent,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        errors.append(f"{script.name}: timed out after {timeout} seconds")
        return
    detail = (result.stdout + result.stderr).strip()
    if result.returncode:
        errors.append(f"{script.name} failed:\n{detail}")
    elif detail:
        print(detail)


def _stdlib_modules() -> set[str]:
    names = getattr(sys, "stdlib_module_names", None)
    if names is not None:
        return set(names)
    found = set(sys.builtin_module_names) | {"__future__", "msvcrt"}
    for key in ("stdlib", "platstdlib"):
        directory = sysconfig.get_paths().get(key)
        if not directory:
            continue
        dirs = [directory]
        dyn = Path(directory) / "lib-dynload"
        if dyn.is_dir():
            dirs.append(str(dyn))
        for mod in pkgutil.iter_modules(dirs):
            found.add(mod.name)
    return found


def check_code_and_hygiene(root: Path, errors: list[str]) -> None:
    """Enforce stdlib imports except the optional browser driver, dangerous-API bans, zero-CDN HTML assets, and secret/home-path hygiene."""
    stdlib = _stdlib_modules()
    py_files = sorted(
        p for p in [*(root / "scripts").glob("*.py"), *(root / "skills").glob("*/scripts/*.py")]
        if p.is_file() and "__pycache__" not in p.parts
    )
    allowed_local = {p.stem for p in py_files}
    for py_file in py_files:
        rel = py_file.relative_to(root).as_posix()
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), str(py_file))
        except SyntaxError as exc:
            errors.append(f"{rel}: syntax error: {exc}")
            continue
        optional_browser = set()
        if rel in {"skills/verify-mockup/scripts/verify.py", "scripts/test-mockup-flow.py", "scripts/render-visual.py"}:
            # Only lazy imports are permitted. Core commands and the manual path run on stock Python.
            optional_browser = {child for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                                for child in ast.walk(fn) if isinstance(child, ast.ImportFrom)
                                and child.module == "playwright.sync_api"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in {"pickle", "marshal"}:
                        errors.append(f"{rel}:{node.lineno}: forbidden module {top!r}")
                    elif top not in stdlib and top not in allowed_local:
                        errors.append(f"{rel}:{node.lineno}: non-stdlib import {top!r}")
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top in {"pickle", "marshal"}:
                    errors.append(f"{rel}:{node.lineno}: forbidden module {top!r}")
                elif top not in stdlib and top not in allowed_local and node not in optional_browser:
                    errors.append(f"{rel}:{node.lineno}: non-stdlib import {top!r}")
            elif isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id in {"eval", "exec", "__import__"}:
                    errors.append(f"{rel}:{node.lineno}: forbidden builtin {func.id}()")
                elif isinstance(func, ast.Attribute):
                    owner = func.value.id if isinstance(func.value, ast.Name) else ""
                    if owner == "os" and func.attr == "system":
                        errors.append(f"{rel}:{node.lineno}: forbidden os.system()")
                    elif owner == "importlib" and func.attr == "import_module":
                        errors.append(f"{rel}:{node.lineno}: forbidden importlib.import_module()")
                    elif owner in {"pickle", "marshal"}:
                        errors.append(f"{rel}:{node.lineno}: forbidden {owner}.{func.attr}()")
                    elif func.attr in {"run", "Popen", "call", "check_call", "check_output"}:
                        for kw in node.keywords:
                            if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                                errors.append(f"{rel}:{node.lineno}: forbidden subprocess shell=True")

    assets_dir = root / "skills/command-center/assets"
    if assets_dir.is_dir():
        for html_file in sorted(assets_dir.glob("*.html")):
            rel = html_file.relative_to(root).as_posix()
            text = html_file.read_text(encoding="utf-8")
            if EXTERNAL_CDN_RE.search(text):
                errors.append(f"{rel}: external CDN <script> or <link> is forbidden in offline Command Center")

    scan_paths: list[Path] = []
    for folder_name in (*SCAN_DIRS, "scripts", "docs", "adapters"):
        folder = root / folder_name
        if folder.is_dir():
            scan_paths.extend(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for root_doc in ("README.md", "INSTALL.md", "AGENTS.md", "CONTRIBUTING.md", "CHANGELOG.md"):
        doc = root / root_doc
        if doc.is_file():
            scan_paths.append(doc)
    for path in sorted(set(scan_paths)):
        if path.suffix not in {".md", ".mdc", ".py", ".sh", ".yaml", ".yml", ".json", ".html"}:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern, label in SECRET_AND_PATH_PATTERNS:
            if pattern.search(text):
                errors.append(f"{rel}: hygiene check failed ({label})")


def sync_catalog(root: Path, write: bool) -> list[str]:
    """Generate the preset summary and offline explorer from the same install policy."""
    paths = {p.relative_to(root).as_posix() for pattern in ("skills/*/SKILL.md", "workflows/*.md")
             for p in root.glob(pattern)}
    presets = ("minimal", "starter", "engineering", "full")
    by_preset = {name: skill_names(paths, name) for name in presets}
    rows = ["| Preset | Skills | Workflows with navigation |", "| --- | ---: | --- |"]
    for name, names in by_preset.items():
        workflows = ", ".join(f"`{w}`" for w in sorted(workflow_names(paths, name)))
        rows.append(f"| `{name}` | {len(names)} | {workflows} |")
    entries = []
    for name in sorted(by_preset["full"]):
        fields, _ = parse_frontmatter((root / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))
        entries.append({"name": name, "stage": fields["metadata"]["stage"],
                        "preset": next(p for p in presets if name in by_preset[p]), "desc": fields["description"]})
    readme = root / "README.md"
    guide = root / "docs/guide.html"
    original = readme.read_text(encoding="utf-8")
    if original.count("<!-- presets:start -->") != 1 or original.count("<!-- presets:end -->") != 1:
        return ["missing or duplicate README preset markers"]
    updated = re.sub(r"(?s)(<!-- presets:start -->).*?(<!-- presets:end -->)",
                     lambda m: "\n".join([m[1], *rows, m[2]]), original)
    cards = root / "playbooks/README.md"
    index = cards.read_text(encoding="utf-8")
    if index.count("<!-- availability:start -->") != 1 or index.count("<!-- availability:end -->") != 1:
        return ["missing or duplicate playbook availability markers"]
    availability = ["| First preset | Skills added |", "| --- | --- |"]
    for preset in presets:
        names = ", ".join(f"`{e['name']}`" for e in entries if e["preset"] == preset)
        availability.append(f"| `{preset}` | {names} |")
    card_index = re.sub(r"(?s)(<!-- availability:start -->).*?(<!-- availability:end -->)",
                        lambda m: "\n".join([m[1], *availability, m[2]]), index)
    page = guide.read_text(encoding="utf-8")
    encoded = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = re.sub(r"(?m)^  const SKILLS = .*;$", lambda _: f"  const SKILLS = {encoded};", page)
    total = len(entries)
    page = re.sub(r"\d+(?=</strong><span>Modular Skills)", str(total), page)
    page = re.sub(r"(All 7 stages|Any preset) \(\d+\)", rf"\g<1> ({total})", page)
    for name, names in by_preset.items():
        page = re.sub(rf"{name} — \d+ skills", f"{name} — {len(names)} skills", page)
        page = re.sub(rf">{name} \(\d+\)", f">{name} ({len(names)})", page)
    page = re.sub(r"full only \(\+\d+\)", f"full only (+{total - len(by_preset['engineering'])})", page)
    for stage in {e["stage"] for e in entries}:
        count = sum(e["stage"] == stage for e in entries)
        page = re.sub(rf">{stage} \(\d+\)", f">{stage} ({count})", page)
    errors = []
    for path, result in ((readme, updated), (guide, page), (cards, card_index)):
        if path.read_text(encoding="utf-8") != result:
            if write:
                path.write_text(result, encoding="utf-8")
            else:
                errors.append(f"{path.relative_to(root).as_posix()} catalog drift. Run python3 scripts/check-pack.py --refresh-catalog --structure-only")
    return errors


def validate_pack(root: Path) -> list[str]:
    errors: list[str] = []
    skills = root / "skills"
    found = {p.name for p in skills.iterdir() if p.is_dir()} if skills.is_dir() else set()
    for name in sorted(set(EXPECTED_SKILLS) - found):
        errors.append(f"missing skill: {name}")
    for name in sorted(found - set(EXPECTED_SKILLS)):
        errors.append(f"unexpected skill: {name}")
    for name in sorted(found):
        check_skill(skills / name, errors, root)
    check_named_markdown(root / "agents", EXPECTED_AGENTS, AGENT_SNIPPETS, errors, "agent", root)
    check_named_markdown(root / "playbooks", EXPECTED_PLAYBOOKS, PLAYBOOK_SNIPPETS, errors, "playbook", root)
    check_named_markdown(root / "workflows", EXPECTED_WORKFLOWS, WORKFLOW_SNIPPETS, errors, "workflow", root)
    check_workflows(root, errors, EXPECTED_SKILLS)
    check_denylist(root, errors)
    check_code_and_hygiene(root, errors)
    check_adapters(root, errors)
    documents = [p for p in root.rglob("*.md") if not any(part.startswith(".") for part in p.relative_to(root).parts)]
    check_links(root, documents, errors)
    return errors


def check_installed(target: Path, errors: list[str], expect_navigation: bool = False) -> str:
    """Validate an installed product repo; return a one-line description of what is installed."""
    manifest = target / ".agents/ai-sdlc-install.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or type(data.get("format")) is not int or data["format"] not in (1, 2):
            raise ValueError("expected a format 1 or 2 inventory")
        if not isinstance(data.get("files"), list):
            raise ValueError("expected a format 1 or 2 inventory with a files list")
        provenance = data.get("source")
        if not isinstance(provenance, dict) or provenance.get("dirty") is not False:
            raise ValueError("expected a full source commit and dirty=false")
        revision = provenance.get("commit")
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision):
            raise ValueError("expected a full source commit ID")
        entries = {}
        for entry in data["files"]:
            if not isinstance(entry, dict) or not all(isinstance(entry.get(key), str) for key in ("installed", "source", "sha256")):
                raise ValueError("invalid inventory entry")
            rel = entry["installed"]
            if rel in entries:
                raise ValueError(f"duplicate inventory path: {rel}")
            entries[rel] = entry
        preserved = data.get("preserved")
        if not isinstance(preserved, list) or not all(isinstance(rel, str) for rel in preserved):
            raise ValueError("expected a preserved paths list")
        preserved_paths = set(preserved)
        if len(preserved) != len(preserved_paths) or preserved_paths & entries.keys():
            raise ValueError("duplicate paths in preserved and installed inventory")
        navigation = data.get("navigation")
        if data["format"] == 1:
            navigation = any(rel.partition("/")[0] in NAVIGATION for rel in entries)
        if not isinstance(navigation, bool):
            raise ValueError("expected a navigation selection in format 2 inventory")
        preset = data.get("preset", "full")
        if preset not in PRESET_NAMES:
            raise ValueError(f"unsupported preset in inventory: {preset!r}")
        if expect_navigation and not navigation and data["format"] == 2:
            errors.append("installed pack: navigation was expected but the inventory records navigation=false")
        navigation = navigation or expect_navigation
        # Skills the product kept as its own (--skip-existing-skills): not pack payload, not checked as pack skills.
        skipped = data.get("skipped_skills", [])
        if not isinstance(skipped, list) or not all(isinstance(name, str) and NAME_RE.fullmatch(name) for name in skipped):
            raise ValueError("expected a skipped_skills list of skill names")
        try:
            tracked = tracked_paths(ROOT, revision + "^{commit}")
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError(f"source commit {revision} is unavailable in the pack checkout") from exc
        expected = without_skills(payload_paths(tracked, navigation, preset), skipped)
        pinned_skills = sorted(skill_names(tracked, preset) - set(skipped))
        team_owned = [(target / SKILLS_DIR / name).resolve() for name in skipped]
        pinned_workflows = sorted(workflow_names(tracked, preset))
        # Workflow steps may name catalog skills a smaller preset leaves out; the consuming AGENTS.md has agents
        # offer a preset upgrade for those, so only names missing from the whole pinned catalog are errors.
        catalog_skills = sorted(skill_names(tracked, "full"))
        covered = entries.keys() | preserved_paths
        for rel in sorted(covered - expected.keys()):
            errors.append(f"installed pack: unexpected inventory path {rel}")
        for rel, source in expected.items():
            entry = entries.get(rel)
            if optional_payload(rel) and rel not in covered:
                continue
            if rel not in covered:
                errors.append(f"installed pack: missing inventory entry for {rel}")
            elif rel in preserved_paths and not program_owned(rel):
                errors.append(f"installed pack: only program-owned files may be preserved: {rel}")
            elif entry and (entry["source"] != source or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])):
                errors.append(f"installed pack: invalid source path or digest for {rel}")
            path = (target / rel).resolve()
            if not path.is_relative_to(target) or not path.is_file():
                errors.append(f"installed pack: missing or unsafe inventory path {rel}")
            elif entry and not program_owned(rel) and hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                errors.append(f"installed pack: local drift needs review and inventory update: {rel} (after review, "
                              f"record it with `install-pack.py <product-repo> --plan-update --accept-local {rel} --apply`)")
        for name in pinned_skills:
            folder = target / ".agents/skills" / name
            if not (folder / "SKILL.md").is_file():
                errors.append(f"installed pack: missing skill {name}")
            else:
                check_skill(folder, errors, target, team_owned)
    except (OSError, ValueError) as exc:
        errors.append(f"installed pack: cannot validate inventory: {exc}")
        return ""
    skill_folders = [target / ".agents/skills" / name for name in pinned_skills]
    documents = [path for folder in skill_folders for path in folder.rglob("*.md")]
    policy_folders = list(skill_folders)
    navigation_sections = (
        ("agents", EXPECTED_AGENTS, AGENT_SNIPPETS, "agent"),
        ("playbooks", EXPECTED_PLAYBOOKS, PLAYBOOK_SNIPPETS, "playbook"),
        ("workflows", pinned_workflows, WORKFLOW_SNIPPETS, "workflow"),
    )
    for name, names, snippets, label in navigation_sections:
        if not navigation:
            continue  # Navigation is optional; do not claim unrelated product documents.
        folder = target / name
        check_named_markdown(folder, names, snippets, errors, label, target, allow_extra=True)
        owned_files = [target / rel for rel in expected if rel.startswith(name + "/") and (target / rel).is_file()]
        policy_folders.extend(owned_files)
        documents.extend(path for path in owned_files if path.suffix == ".md")
        if name == "workflows":
            check_workflows(target, errors, catalog_skills, [folder / f"{item}.md" for item in names])
    check_denylist(target, errors, policy_folders)
    check_links(target, documents, errors, team_owned)
    kept = f" + {len(skipped)} kept as the product's own" if skipped else ""
    return (f"preset {preset}, {len(pinned_skills)} pack skills{kept}, "
            f"{f'{len(pinned_workflows)} workflows' if navigation else 'no navigation'}, source {revision[:12]}")


def configure_stdio() -> None:
    """Write UTF-8 even when a Windows console or pipe defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-catalog", action="store_true", help="regenerate README and interactive guide catalog")
    parser.add_argument("--structure-only", action="store_true", help="structural checks only (used by validator regression tests)")
    parser.add_argument("--installed", type=Path,
                        help="check an installed product repo (skips this source pack's own unit tests)")
    parser.add_argument("--expect-navigation", action="store_true", help="require installed navigation, including for legacy inventories")
    args = parser.parse_args()
    if args.expect_navigation and not args.installed:
        parser.error("--expect-navigation requires --installed")
    errors = validate_pack(ROOT)
    if not errors and (args.refresh_catalog or (not args.installed and not args.structure_only)):
        errors.extend(sync_catalog(ROOT, args.refresh_catalog))
    installed = ""
    if args.installed:
        target = args.installed.resolve()
        installed = check_installed(target, errors, args.expect_navigation)
    if not args.structure_only and not args.installed:
        run_check(ROOT / "scripts/check-evals.py", [], errors)
        run_check(ROOT / "scripts/test-project-memory.py", [], errors)
        run_check(ROOT / "scripts/test-scan-repo.py", [], errors)
        run_check(ROOT / "scripts/test-work-graph.py", [], errors)
        run_check(ROOT / "scripts/test-acceptance-guard.py", [], errors)
        run_check(ROOT / "scripts/test-doctor.py", [], errors)
        run_check(ROOT / "scripts/test-command-center.py", [], errors)
        run_check(ROOT / "scripts/test-check-mockups.py", [], errors)
        run_check(ROOT / "scripts/test-mockup-flow.py", [], errors)
        run_check(ROOT / "scripts/test-gate-selftest.py", [], errors)
        run_check(ROOT / "scripts/test-delivery-gates.py", [], errors)
        run_check(ROOT / "scripts/test-artifact-flow.py", [], errors)
        run_check(ROOT / "scripts/test-context-flow.py", [], errors)
        run_check(ROOT / "scripts/test-delivery-loop.py", [], errors)
        run_check(ROOT / "scripts/test-records-loop.py", [], errors)
        run_check(ROOT / "scripts/test-tier-l.py", [], errors)
        run_check(ROOT / "scripts/test-crm-pilot-enhancements.py", [], errors)
        run_check(ROOT / "scripts/test-hindsight-enhancements.py", [], errors)
        run_check(ROOT / "scripts/test-pack-hardening.py", [], errors)
        # Each case copies the pack and drives Git; slow file systems (Windows runners) need the headroom.
        run_check(ROOT / "scripts/test-check-pack.py", [], errors, timeout=900)
    if errors:
        print(f"check-pack: {len(errors)} failure(s)")
        for error in errors:
            print(f"  - {error}")
        return 1
    if installed:
        print(f"check-pack: installed pack ok ({installed})")
    print(f"check-pack: ok (source pack: {len(EXPECTED_SKILLS)} skills, {len(EXPECTED_AGENTS)} agents, "
          f"{len(EXPECTED_PLAYBOOKS)} playbooks, {len(EXPECTED_WORKFLOWS)} workflows, {len(EXPECTED_ADAPTERS)} adapters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
