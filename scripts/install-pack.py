#!/usr/bin/env python3
"""Plan or perform an initial, non-overwriting install, or plan and apply a reviewed update, into a product repo."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from pack_files import (
    AGENTS_TEMPLATE_COPY, CONTEXT_TEMPLATE_COPIES, ENGINEERING_SKILLS, MINIMAL_SKILLS, NAVIGATION, PRESET_NAMES,
    SKILLS_DIR, STARTER_SKILLS, is_secret_filename, payload_paths, program_owned, skill_names, template_copy_for,
    tracked_paths, without_skills,
)

if sys.version_info < (3, 9):
    sys.exit("install-pack.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")

ROOT = Path(__file__).resolve().parents[1]

ADAPTER_CLIENTS = ("antigravity", "claude", "codex", "copilot", "cursor", "gemini", "kiro")

ADAPTER_POINTERS = {
    "cursor": ("adapters/cursor/aisdlc.mdc", ".cursor/rules/aisdlc.mdc"),
    "copilot": ("adapters/copilot/copilot-instructions.md", ".github/copilot-instructions.md"),
    "kiro": ("adapters/kiro/aisdlc.md", ".kiro/steering/aisdlc.md"),
    "claude": ("adapters/claude/CLAUDE.md", "CLAUDE.md"),
}

HOOK_TEMPLATES = {
    "git": ("adapters/generic/githooks/pre-commit", ".githooks/pre-commit"),
    "claude": ("adapters/claude/hooks-example.json", ".claude/ai-sdlc-hooks.example.json"),
    "codex": ("adapters/codex/hooks-example.json", ".codex/ai-sdlc-hooks.example.json"),
    "cursor": ("adapters/cursor/hooks-example.json", ".cursor/ai-sdlc-hooks.example.json"),
    "kiro": ("adapters/kiro/hooks/verify-on-stop.json", ".kiro/hooks/ai-sdlc-verify-on-stop.json"),
}

# Claude Code discovers skills only under .claude/skills/. Plain-text stub skills work on every OS and survive
# Git checkouts on Windows, where committed symlinks turn into small text files.
STUB_SKILL_DIRS = {"claude": ".claude/skills"}
STUB_MARKER = "<!-- ai-sdlc-stub:"

CACHE_IGNORE_LINES = {".agents/cache", ".agents/cache/", "/.agents/cache", "/.agents/cache/"}
IGNORE_LINES = (
    (".agents/cache/", CACHE_IGNORE_LINES),
    (".DS_Store", {".DS_Store", "/.DS_Store", "**/.DS_Store"}),
    ("Thumbs.db", {"Thumbs.db", "/Thumbs.db", "**/Thumbs.db"}),
    (".env*.local", {".env*.local", "/.env*.local", "*.local", ".env*"}),
)
MANIFEST = ".agents/ai-sdlc-install.json"


def skill_frontmatter_fields(text: str) -> str | None:
    """Return the raw `name` and `description` frontmatter blocks of a SKILL.md, verbatim."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None
    kept: list[str] = []
    keep = False
    for line in lines[1:end]:
        if line and not line[0].isspace():
            keep = line.split(":", 1)[0].strip() in {"name", "description"}
        if keep:
            kept.append(line)
    return "\n".join(kept) if kept else None


def stub_skill_text(name: str, source_text: str) -> str | None:
    fields = skill_frontmatter_fields(source_text)
    if fields is None:
        return None
    return (
        f"---\n{fields}\n---\n\n"
        f"{STUB_MARKER} generated pointer; edit .agents/skills/{name}/SKILL.md instead, then refresh with "
        f"install-pack.py --plan-update --adapter claude --apply -->\n\n"
        f"# {name}\n\n"
        f"This skill lives in `.agents/skills/{name}/SKILL.md`. Read that file from the repository root and follow it. "
        f"Resolve its relative links from `.agents/skills/{name}/`.\n"
    )


def is_pack_stub(path: Path) -> bool:
    try:
        return STUB_MARKER in path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def write_new_file(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)


def replace_file(dest: Path, data: bytes) -> None:
    """Write through a temporary sibling so an interrupted update never leaves a half-written file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{dest.name}.", dir=dest.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, dest)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def setup_stub_skills(target: Path, client: str, apply: bool, refresh: bool,
                      created: list[Path]) -> tuple[list[str], list[str]]:
    """Create (or, with refresh, update) generated stub skills; never touch a team's own skills."""
    notes: list[str] = []
    owned: list[str] = []
    skills_dir = target / ".agents/skills"
    stub_dir = target / STUB_SKILL_DIRS[client]
    names = sorted(p.name for p in skills_dir.iterdir() if (p / "SKILL.md").is_file()) if skills_dir.is_dir() else []
    if not apply and not names:
        notes.append(f"adapter ({client}): would create a stub skill under {STUB_SKILL_DIRS[client]}/ for each installed skill")
        return notes, owned
    counts = {"create": 0, "update": 0, "current": 0, "relink": 0}
    review: list[str] = []
    for name in names:
        source_text = (skills_dir / name / "SKILL.md").read_text(encoding="utf-8")
        stub = stub_skill_text(name, source_text)
        if stub is None:
            review.append(name)
            continue
        folder = stub_dir / name
        dest = folder / "SKILL.md"
        rel = dest.relative_to(target).as_posix()
        data = stub.encode("utf-8")
        if folder.is_symlink():
            points_home = folder.resolve() == (skills_dir / name).resolve()
            if not (refresh and points_home):
                review.append(name)
                continue
            counts["relink"] += 1
            if apply:
                folder.unlink()
                write_new_file(dest, data)
            owned.append(rel)
        elif folder.exists():
            if not dest.is_file() or not is_pack_stub(dest):
                review.append(name)
                continue
            owned.append(rel)
            if dest.read_bytes() == data:
                counts["current"] += 1
            elif refresh:
                counts["update"] += 1
                if apply:
                    replace_file(dest, data)
            else:
                counts["current"] += 1
        else:
            counts["create"] += 1
            owned.append(rel)
            if apply:
                write_new_file(dest, data)
                created.append(dest)
    verb = "" if apply else "would "
    summary = [f"{verb}create {counts['create']}"]
    if counts["update"]:
        summary.append(f"{verb}refresh {counts['update']}")
    if counts["relink"]:
        summary.append(f"{verb}replace {counts['relink']} pack symlink(s) with stubs")
    if counts["current"]:
        summary.append(f"{counts['current']} already current")
    notes.append(f"adapter ({client}): {', '.join(summary)} stub skill(s) under {STUB_SKILL_DIRS[client]}/")
    if review:
        notes.append(f"adapter ({client}): left existing non-pack skill(s) untouched for review: {', '.join(review)}")
    return notes, owned


def setup_adapter(target: Path, client: str, apply: bool, created: list[Path],
                  refresh: bool = False) -> tuple[list[str], list[str]]:
    """Plan or apply a non-overwriting thin pointer adapter; return notes and pack-owned adapter paths."""
    notes: list[str] = []
    owned: list[str] = []
    if client in {"antigravity", "codex"}:
        notes.append(f"adapter ({client}): native AGENTS.md + .agents/skills/ discovery; no extra files needed")
        return notes, owned
    if client == "gemini":
        rel = ".gemini/settings.json"
        dest = target / rel
        if dest.exists() or dest.is_symlink():
            notes.append("adapter (gemini): preserve existing .gemini/settings.json; merge {\"context\": {\"fileName\": \"AGENTS.md\"}} manually")
        elif apply:
            write_new_file(dest, (json.dumps({"context": {"fileName": "AGENTS.md"}}, indent=2) + "\n").encode("utf-8"))
            created.append(dest)
            owned.append(rel)
            notes.append("adapter (gemini): created .gemini/settings.json pointer")
        else:
            notes.append("adapter (gemini): would create .gemini/settings.json pointer")
        return notes, owned
    src_rel, dst_rel = ADAPTER_POINTERS[client]
    dest = target / dst_rel
    if dest.exists() or dest.is_symlink():
        mentions = dest.is_file() and "AGENTS.md" in dest.read_text(encoding="utf-8", errors="replace")
        if mentions:
            notes.append(f"adapter ({client}): existing {dst_rel} already points to AGENTS.md")
        else:
            pointer = "the line `@AGENTS.md`" if client == "claude" else "one line that points to `./AGENTS.md`"
            notes.append(f"adapter ({client}): preserve existing {dst_rel}; add {pointer} to it so this client loads the AI SDLC rules")
    elif apply:
        write_new_file(dest, (ROOT / src_rel).read_bytes())
        created.append(dest)
        owned.append(dst_rel)
        notes.append(f"adapter ({client}): created {dst_rel} pointer")
    else:
        notes.append(f"adapter ({client}): would create {dst_rel} pointer")
    if client in STUB_SKILL_DIRS:
        stub_notes, stub_owned = setup_stub_skills(target, client, apply, refresh, created)
        notes.extend(stub_notes)
        owned.extend(stub_owned)
    return notes, owned


def setup_hooks(target: Path, adapters: list[str], apply: bool, created: list[Path]) -> tuple[list[str], list[str]]:
    """Plan or apply opt-in non-overwriting thin hook templates (never mutates .git/config)."""
    notes: list[str] = []
    owned: list[str] = []
    selected = ["git"] + [c for c in adapters if c in HOOK_TEMPLATES and c != "git"]
    for key in selected:
        src_rel, dst_rel = HOOK_TEMPLATES[key]
        src = ROOT / src_rel
        dest = target / dst_rel
        if dest.exists() or dest.is_symlink():
            notes.append(f"hooks ({key}): preserve existing {dst_rel}")
        elif apply:
            write_new_file(dest, src.read_bytes())
            shutil.copymode(src, dest)
            created.append(dest)
            owned.append(dst_rel)
            extra = " (enable explicitly with: git config core.hooksPath .githooks)" if key == "git" else ""
            notes.append(f"hooks ({key}): created {dst_rel}{extra}")
        else:
            extra = " (enable later with: git config core.hooksPath .githooks)" if key == "git" else ""
            notes.append(f"hooks ({key}): would create {dst_rel}{extra}")
    return notes, owned


def reviewed_source() -> tuple[dict, set[str]]:
    """Only a clean Git checkout can supply the reviewed initial payload."""
    try:
        def git(*args: str) -> str:
            return subprocess.run(
                ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=10, check=True,
            ).stdout
        if Path(git("rev-parse", "--show-toplevel").strip()).resolve() != ROOT:
            raise ValueError("the pack source must be its own Git checkout")
        revision = git("rev-parse", "HEAD").strip()
        if git("status", "--porcelain", "--untracked-files=all").strip():
            raise ValueError("source must be clean and pinned; review and commit source changes before installation")
        tracked = tracked_paths(ROOT, revision)
    except (OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        hint = "" if (ROOT / ".git").exists() else (
            "; this copy has no Git history (for example a ZIP download), so clone the pack with Git and run the "
            "installer from that clone")
        raise ValueError("installation requires a clean, pinned Git source checkout" + hint) from exc
    return {"commit": revision, "dirty": False}, tracked


def target_git_notes(target: Path) -> list[str]:
    def git(*args: str) -> subprocess.CompletedProcess[str] | None:
        try:
            return subprocess.run(
                ["git", *args], cwd=target, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return None

    status = git("status", "--porcelain")
    if status is None or status.returncode != 0:
        return ["note: the product folder is not a Git repository yet; run `git init` there first so you can "
                "review and undo the install (project memory also needs Git)"]
    notes: list[str] = []
    top = git("rev-parse", "--show-toplevel")
    top_path = top.stdout.strip() if top is not None and top.returncode == 0 else ""
    try:
        nested = bool(top_path) and not os.path.samefile(top_path, target)
    except OSError:
        nested = False
    if nested:
        notes.append(f"note: the product folder is a sub-folder of the Git repository at {top_path}; project memory "
                     "and the Git-based checks work from that repository root, so install there instead (a monorepo "
                     "keeps one install at the root and package-level AGENTS.md files)")
    changes = [line for line in status.stdout.splitlines() if line.strip()]
    if changes:
        notes.append(f"note: the product repo has {len(changes)} uncommitted change(s); commit or stash them first "
                     "so the pack lands in its own reviewable commit")
    return notes


def ensure_cache_ignored(target: Path, apply: bool) -> str | None:
    gitignore = target / ".gitignore"
    if gitignore.is_symlink() or (gitignore.exists() and not gitignore.is_file()):
        return "note: .gitignore is not a regular file; add `.agents/cache/` to it manually"
    # Decode bytes directly: read_text() would translate CRLF and hide the file's line-ending style.
    content = gitignore.read_bytes().decode("utf-8", errors="replace") if gitignore.is_file() else ""
    present = {line.strip() for line in content.splitlines()}
    missing = [line for line, variants in IGNORE_LINES if not present & variants]
    if not missing:
        return None
    listed = ", ".join(f"`{line}`" for line in missing)
    if not apply:
        return f"would add {listed} to .gitignore (local caches, the dashboard, OS junk, and local env files stay out of commits)"
    newline = "\r\n" if "\r\n" in content else "\n"
    prefix = "" if not content or content.endswith(("\n", "\r")) else newline
    with gitignore.open("a", encoding="utf-8", newline="") as stream:
        stream.write(prefix + "".join(f"{line}{newline}" for line in missing))
    return f"added {listed} to .gitignore"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def product_rel(target: Path, value: str) -> str:
    """Normalize a user-supplied path to the forward-slash, product-relative form the inventory uses."""
    path = Path(value)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(target)
        except ValueError as exc:
            raise ValueError(f"--accept-local {value}: not inside the product folder") from exc
    return PurePosixPath(path.as_posix()).as_posix()


def check_source(source: Path, tracked: set[str]) -> None:
    rel = source.relative_to(ROOT)
    if rel.as_posix() not in tracked:
        raise ValueError(f"source file is not in the reviewed revision: {rel.as_posix()}")
    if is_secret_filename(source):
        raise ValueError(f"secret filename refused in payload: {rel.as_posix()}")
    if any(parent.is_symlink() for parent in (source, *source.parents) if parent.is_relative_to(ROOT)):
        raise ValueError(f"symlink source refused: {rel.as_posix()}")
    if not source.is_file() or not source.resolve().is_relative_to(ROOT):
        raise ValueError(f"source is missing, not a regular file, or escapes the pack: {rel.as_posix()}")


def check_destination_parents(target: Path, dest: Path) -> None:
    if dest.is_symlink():
        raise ValueError(f"symlink destination refused: {dest.relative_to(target).as_posix()}")
    for parent in dest.parents:
        if parent == target:
            break
        if parent.is_symlink():
            raise ValueError(f"symlink destination refused: {parent.relative_to(target).as_posix()}")
        if parent.exists() and not parent.is_dir():
            raise ValueError(f"destination parent is not a directory: {parent.relative_to(target).as_posix()}")


def present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def plan(target: Path, navigation: bool, tracked: set[str], preset: str = "full",
         skip_existing_skills: bool = False) -> tuple[list[tuple[Path, Path]], list[str], list[str], list[str]]:
    copies: list[tuple[Path, Path]] = []
    preserved: list[str] = []
    manifest = target / MANIFEST
    if present(manifest):
        raise ValueError(f"AI SDLC is already installed here ({MANIFEST} exists); nothing was changed. Use "
                         "--plan-update to update it, move to a larger --preset, or add --navigation")
    payload = payload_paths(tracked, navigation, preset)
    # A skill is one unit: never mix pack files into a team's same-named skill folder.
    skipped = sorted(name for name in skill_names(tracked, preset) if present(target / SKILLS_DIR / name))
    if skipped and not skip_existing_skills:
        raise ValueError(
            f"collision: {len(skipped)} skill folder(s) already exist under {SKILLS_DIR}: {', '.join(skipped)}; "
            "nothing was overwritten. Rename or move them, or repeat with --skip-existing-skills to keep yours "
            "and install the rest")
    payload = without_skills(payload, skipped)
    merged_dirs = [folder for folder in NAVIGATION if navigation and (target / folder).is_dir()]
    for rel, source in payload.items():
        dest = target / rel
        if program_owned(rel) and (dest.exists() or dest.is_symlink()):
            if not dest.is_file() or dest.is_symlink():
                raise ValueError(f"collision: {rel} is not a regular file")
            preserved.append(rel)
        else:
            copies.append((ROOT / source, dest))
    for source, _ in copies:
        check_source(source, tracked)
    collisions = sorted(dest.relative_to(target).as_posix() for _, dest in copies if present(dest))
    if collisions:
        hint = ("These files come from --navigation: rename or move yours, or repeat without --navigation to install "
                "skills and context only" if all(rel.partition("/")[0] in NAVIGATION for rel in collisions)
                else "Inspect and merge separately, do not overwrite")
        raise ValueError(f"collision: {len(collisions)} file(s) already exist: {', '.join(collisions)}; nothing was "
                         f"overwritten. {hint}")
    for dest in [dest for _, dest in copies] + [manifest]:
        check_destination_parents(target, dest)
    return copies, preserved, merged_dirs, skipped


def read_inventory(target: Path) -> dict:
    manifest = target / MANIFEST
    if not manifest.is_file():
        raise ValueError(f"missing {MANIFEST}; run an initial install instead of --plan-update")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") not in (1, 2) or not isinstance(data.get("files"), list):
        raise ValueError("invalid install inventory format")
    return data


def plan_update(target: Path, tracked: set[str], provenance: dict, navigation_override: bool | None = None,
                preset_override: str | None = None, accept_local: list[str] | None = None) -> dict:
    """Compare an installed product repo against a clean new source revision without writing files."""
    data = read_inventory(target)
    installed_entries = {entry["installed"]: entry for entry in data["files"]}
    preserved_set = set(data.get("preserved", []))
    old_nav = data.get("navigation") if data["format"] == 2 else any(
        rel.partition("/")[0] in NAVIGATION for rel in installed_entries
    )
    navigation = old_nav if navigation_override is None else navigation_override
    preset = preset_override or data.get("preset") or "full"
    # A skill folder the pack never installed belongs to the team: keep it whole and never add pack files to it.
    installed_skills = {rel.split("/")[2] for rel in installed_entries if rel.startswith(SKILLS_DIR)}
    team_skills = sorted(name for name in skill_names(tracked, preset)
                         if name not in installed_skills and present(target / SKILLS_DIR / name))
    new_payload = without_skills(payload_paths(tracked, bool(navigation), preset), team_skills)

    report: dict[str, list[str]] = {
        "unchanged_safe_to_update": [],
        "already_current": [],
        "locally_modified_needs_merge": [],
        "accepted_local_edits": [],
        "preserved_program_owned": [],
        "new_files": [],
        "removed_safe": [],
        "removed_locally_modified": [],
    }

    for rel, source_rel in sorted(new_payload.items()):
        dest = target / rel
        new_sha = sha256_file(ROOT / source_rel)
        if program_owned(rel):
            if dest.exists() or rel in preserved_set:
                report["preserved_program_owned"].append(rel)
            else:
                report["new_files"].append(rel)
            continue
        entry = installed_entries.get(rel)
        if entry is None:
            if dest.exists() or dest.is_symlink():
                report["locally_modified_needs_merge"].append(rel)
            else:
                report["new_files"].append(rel)
            continue
        if not dest.is_file() or dest.is_symlink():
            report["locally_modified_needs_merge"].append(rel)
            continue
        disk_sha = sha256_file(dest)
        accepted_upstream = entry.get("upstream_sha256")
        if disk_sha == new_sha:
            report["already_current"].append(rel)
        elif disk_sha != entry["sha256"]:
            report["locally_modified_needs_merge"].append(rel)
        elif accepted_upstream is None:
            report["unchanged_safe_to_update"].append(rel)
        elif accepted_upstream == new_sha:
            report["accepted_local_edits"].append(rel)
        else:
            # The pack changed this file after the team's edit was accepted, so it needs a fresh look.
            report["locally_modified_needs_merge"].append(rel)

    for rel, entry in sorted(installed_entries.items()):
        if rel in new_payload or program_owned(rel):
            continue
        dest = target / rel
        if dest.is_file() and sha256_file(dest) != entry["sha256"]:
            report["removed_locally_modified"].append(rel)
        else:
            report["removed_safe"].append(rel)

    newly_accepted = sorted(set(accept_local or []))
    for rel in newly_accepted:
        if rel not in report["locally_modified_needs_merge"]:
            raise ValueError(f"--accept-local {rel}: not a locally modified pack file; run --plan-update to list them")
        if (target / rel).is_symlink() or not (target / rel).is_file():
            raise ValueError(f"--accept-local {rel}: must be an existing regular file")
        report["locally_modified_needs_merge"].remove(rel)
    report["accepted_local_edits"] = sorted(report["accepted_local_edits"] + newly_accepted)

    return {
        "from_commit": data.get("source", {}).get("commit", "unknown"),
        "to_commit": provenance["commit"],
        "preset": preset,
        "navigation": bool(navigation),
        **report,
        "newly_accepted_local_edits": newly_accepted,
        "skipped_team_skills": team_skills,
    }


def apply_update(target: Path, summary: dict, tracked: set[str], provenance: dict) -> tuple[dict, list[str]]:
    """Copy only new files and files still identical to their recorded digest; keep every local edit."""
    data = read_inventory(target)
    old_entries = {entry["installed"]: entry for entry in data["files"]}
    payload = without_skills(payload_paths(tracked, summary["navigation"], summary["preset"]),
                             summary["skipped_team_skills"])
    newly_accepted = set(summary["newly_accepted_local_edits"])
    writes = summary["unchanged_safe_to_update"] + summary["new_files"]
    for rel in writes:
        check_source(ROOT / payload[rel], tracked)
        check_destination_parents(target, target / rel)
    copied: set[str] = set()
    for rel in writes:
        dest = target / rel
        data_bytes = (ROOT / payload[rel]).read_bytes()
        if rel in summary["new_files"]:
            write_new_file(dest, data_bytes)
        else:
            replace_file(dest, data_bytes)
        shutil.copymode(ROOT / payload[rel], dest)
        copied.add(rel)
    entries = []
    preserved = []
    for rel, source in sorted(payload.items()):
        if program_owned(rel):
            if rel not in copied:
                preserved.append(rel)
                continue
        if rel in copied or rel in summary["already_current"]:
            entries.append({"source": source, "installed": rel, "sha256": sha256_file(target / rel)})
        elif rel in newly_accepted:
            # The reviewed local digest becomes the baseline; the upstream digest shows when the pack moves on.
            entries.append({"source": source, "installed": rel, "sha256": sha256_file(target / rel),
                            "upstream_sha256": sha256_file(ROOT / source)})
        elif rel in old_entries:
            # A locally modified file keeps its old digest, so every later check still reports it for review.
            entries.append({**old_entries[rel], "source": source})
    inventory = {
        "format": 2,
        "source": provenance,
        "preset": summary["preset"],
        "navigation": summary["navigation"],
        "files": entries,
        "preserved": preserved,
        "skipped_skills": summary["skipped_team_skills"],
        "adapter_files": list(data.get("adapter_files", [])),
    }
    notes = [f"copied {len(summary['new_files'])} new and updated {len(summary['unchanged_safe_to_update'])} unchanged file(s)"]
    for rel in summary["newly_accepted_local_edits"]:
        notes.append(f"accepted local edit as reviewed: {rel}")
    for name in summary["skipped_team_skills"]:
        notes.append(f"kept your own skill (pack version not installed): {SKILLS_DIR}{name}/")
    for rel in summary["locally_modified_needs_merge"]:
        notes.append(f"kept local edit (3-way merge needed): {rel}")
    for rel in summary["removed_safe"] + summary["removed_locally_modified"]:
        notes.append(f"no longer in the pack, left in place (remove after checking references): {rel}")
    return inventory, notes


def write_inventory(target: Path, inventory: dict, exclusive: bool) -> None:
    data = (json.dumps(inventory, indent=2) + "\n").encode("utf-8")
    if exclusive:
        write_new_file(target / MANIFEST, data)
    else:
        replace_file(target / MANIFEST, data)


def configure_stdio() -> None:
    """Write UTF-8 even when a Windows console or pipe defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def print_update_summary(summary: dict, target: Path) -> None:
    print(
        f"install-pack: update plan {summary['from_commit'][:12]} -> {summary['to_commit'][:12]} "
        f"(preset={summary['preset']}, navigation={summary['navigation']})"
    )
    for label, key in (
        ("already current", "already_current"),
        ("safe to update", "unchanged_safe_to_update"),
        ("new files", "new_files"),
        ("preserved program-owned", "preserved_program_owned"),
        ("accepted local edits (kept)", "accepted_local_edits"),
        ("your own skills (pack version skipped)", "skipped_team_skills"),
        ("locally modified (needs 3-way merge)", "locally_modified_needs_merge"),
        ("removed (safe)", "removed_safe"),
        ("removed (locally modified - review first)", "removed_locally_modified"),
    ):
        items = summary[key]
        print(f"  {label}: {len(items)}")
        if key in {"locally_modified_needs_merge", "removed_locally_modified", "skipped_team_skills"}:
            for item in items:
                print(f"    - {item}")
    if summary["locally_modified_needs_merge"]:
        missing = [rel for rel in summary["locally_modified_needs_merge"] if not (target / rel).is_file()]
        if len(missing) < len(summary["locally_modified_needs_merge"]):
            print("  After merging a file by hand, record it with --accept-local <path> so later checks pass.")
        if missing:
            print("  Deleted pack files are not restored automatically; restore them from git or the pinned source checkout.")
    # Program-owned files are never updated; their pack-owned reference copies show what changed upstream.
    for rel in summary["unchanged_safe_to_update"]:
        owner = "AGENTS.md" if rel == AGENTS_TEMPLATE_COPY else (
            "context/" + rel[len(CONTEXT_TEMPLATE_COPIES):] if rel.startswith(CONTEXT_TEMPLATE_COPIES) else None)
        if owner and (target / owner).is_file():
            print(f"  template changed upstream: after --apply, review the diff of {rel} and merge what applies into {owner}")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path, help="existing product repository directory")
    parser.add_argument("--apply", action="store_true", help="write the previewed plan; default is a dry run")
    parser.add_argument("--navigation", action="store_true", help="also copy agent profiles, playbooks, and workflows")
    parser.add_argument(
        "--preset", choices=PRESET_NAMES, default=None,
        help=(f"skill preset: minimal ({len(MINIMAL_SKILLS)} skills), starter ({len(STARTER_SKILLS)}), "
              f"engineering ({len(ENGINEERING_SKILLS)}), or full (every skill; used when omitted). "
              "With --plan-update, defaults to the installed preset"),
    )
    parser.add_argument(
        "--adapter", choices=ADAPTER_CLIENTS, action="append", default=[],
        help="also install a non-overwriting thin pointer adapter for a client (repeatable)",
    )
    parser.add_argument(
        "--with-hooks", action="store_true",
        help="opt-in: install non-overwriting thin Git (.githooks/pre-commit) and client hook templates",
    )
    parser.add_argument(
        "--plan-update", action="store_true",
        help="compare an existing install with this clean source revision; add --apply to copy only safe updates and new files",
    )
    parser.add_argument("--json", action="store_true", help="print --plan-update output as JSON")
    parser.add_argument(
        "--skip-existing-skills", action="store_true",
        help="on an initial install, keep skill folders that already exist under .agents/skills/ and install the rest",
    )
    parser.add_argument(
        "--accept-local", action="append", default=[], metavar="PATH",
        help="with --plan-update: record a reviewed local edit of an installed pack file as accepted (repeatable)",
    )
    args = parser.parse_args()
    if args.accept_local and not args.plan_update:
        parser.error("--accept-local requires --plan-update")
    target = args.product.resolve()
    if not target.is_dir() or target == ROOT or ROOT.is_relative_to(target) or target.is_relative_to(ROOT):
        print("install-pack: choose an existing product directory outside the pack source", file=sys.stderr)
        return 1
    created: list[Path] = []
    try:
        provenance, tracked = reviewed_source()
        if args.plan_update:
            summary = plan_update(
                target, tracked, provenance,
                navigation_override=True if args.navigation else None,
                preset_override=args.preset,
                accept_local=[product_rel(target, value) for value in args.accept_local],
            )
            if args.json and not args.apply:
                print(json.dumps(summary, indent=2))
                return 0
            print_update_summary(summary, target)
            for client in args.adapter:
                for note in setup_adapter(target, client, apply=False, created=[], refresh=True)[0]:
                    print(f"  {note}")
            if args.with_hooks:
                for note in setup_hooks(target, args.adapter, apply=False, created=[])[0]:
                    print(f"  {note}")
            if not args.apply:
                print("No files written. Repeat with --apply to copy new and unchanged files; local edits are never overwritten.")
                return 0
            inventory, notes = apply_update(target, summary, tracked, provenance)
            owned = set(inventory["adapter_files"])
            for client in args.adapter:
                adapter_notes, adapter_owned = setup_adapter(target, client, apply=True, created=created, refresh=True)
                notes.extend(adapter_notes)
                owned.update(adapter_owned)
            if args.with_hooks:
                hook_notes, hook_owned = setup_hooks(target, args.adapter, apply=True, created=created)
                notes.extend(hook_notes)
                owned.update(hook_owned)
            inventory["adapter_files"] = sorted(owned)
            cache_note = ensure_cache_ignored(target, apply=True)
            if cache_note:
                notes.append(cache_note)
            write_inventory(target, inventory, exclusive=False)
            for note in notes:
                print(f"  {note}")
            print("Update applied. Review `git diff`, finish any 3-way merges listed above, then commit the update with its inventory.")
            return 0

        preset = args.preset or "full"
        copies, preserved, merged_dirs, skipped = plan(target, args.navigation, tracked, preset, args.skip_existing_skills)
        print(
            f"install-pack: {'apply' if args.apply else 'dry run'} (preset={preset}); "
            f"{len(copies)} files; preserve {len(preserved)} existing files"
        )
        if args.preset is None:
            print("  note: no --preset given, so the full catalog is selected; pass --preset starter for the recommended set")
        for git_note in target_git_notes(target):
            print(f"  {git_note}")
        for name in skipped:
            has_scripts = any(path.startswith(f"skills/{name}/scripts/") for path in tracked)
            extra = " (note: this pack skill bundles helper scripts that AGENTS.md may invoke)" if has_scripts else ""
            print(f"  skip: {SKILLS_DIR}{name}/ already exists; keeping yours, the pack's `{name}` skill is not installed{extra}")
        for item in preserved:
            print(f"  preserve: {item}; merge missing program-context and gate rules manually before the pilot")
        if "AGENTS.md" in preserved:
            print(f"  merge source: {AGENTS_TEMPLATE_COPY} (installed copy of the full AI SDLC AGENTS.md template)")
        if any(template_copy_for(item) for item in preserved if item != "AGENTS.md"):
            print(f"  merge source: {CONTEXT_TEMPLATE_COPIES} (installed copies of the context templates)")
        for folder in merged_dirs:
            print(f"  merge: {folder}/ already exists; pack files are added beside your files and none are overwritten")
        if not args.apply:
            for client in args.adapter:
                for note in setup_adapter(target, client, apply=False, created=[])[0]:
                    print(f"  {note}")
            if args.with_hooks:
                for note in setup_hooks(target, args.adapter, apply=False, created=[])[0]:
                    print(f"  {note}")
            cache_note = ensure_cache_ignored(target, apply=False)
            if cache_note:
                print(f"  {cache_note}")
            print("No files written. Inspect the plan, then repeat the same command with --apply.")
            return 0
        entries = []
        for source, dest in copies:
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation refuses a collision even if a file appeared after planning.
            with dest.open("xb") as stream:
                created.append(dest)
                with source.open("rb") as incoming:
                    shutil.copyfileobj(incoming, stream)
            shutil.copymode(source, dest)
            entries.append({"source": source.relative_to(ROOT).as_posix(), "installed": dest.relative_to(target).as_posix(),
                            "sha256": sha256_file(dest)})
        notes: list[str] = []
        owned: list[str] = []
        for client in args.adapter:
            adapter_notes, adapter_owned = setup_adapter(target, client, apply=True, created=created)
            notes.extend(adapter_notes)
            owned.extend(adapter_owned)
        if args.with_hooks:
            hook_notes, hook_owned = setup_hooks(target, args.adapter, apply=True, created=created)
            notes.extend(hook_notes)
            owned.extend(hook_owned)
        write_inventory(target, {
            "format": 2,
            "source": provenance,
            "preset": preset,
            "navigation": args.navigation,
            "files": entries,
            "preserved": preserved,
            "skipped_skills": skipped,
            "adapter_files": sorted(set(owned)),
        }, exclusive=True)
        created.append(target / MANIFEST)
        cache_note = ensure_cache_ignored(target, apply=True)
        if cache_note:
            notes.append(cache_note)
        for note in notes:
            print(f"  {note}")
    except (OSError, ValueError) as exc:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        print(f"install-pack: {exc}", file=sys.stderr)
        return 1
    available = skill_names(tracked, preset) - set(skipped)
    other = skill_names(tracked) - available
    print(f"Installed without overwrites. {preset} includes {len(available)} pack skills. "
          f"Navigation is {'enabled' if args.navigation else 'off'}.")
    print("Available: " + ", ".join(sorted(available)))
    if other:
        print("Outside this install: " + ", ".join(sorted(other)))
    print("Review preserved files and host permissions. Commit the install separately. "
          "Certify project facts and real checks with setup-context.")
    print('First conversation: “Map existing code read-only, or help me shape the first use case if the repo is empty.”')
    print(f'Validate from the toolbox: python3 scripts/check-pack.py --installed "{target}"'
          + (" --expect-navigation" if args.navigation else ""))
    print("Inspect missing facts in the product: python3 .agents/skills/pack-doctor/scripts/doctor.py readiness --compact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
