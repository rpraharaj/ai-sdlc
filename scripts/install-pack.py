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
from pathlib import Path

from pack_files import (
    AGENTS_TEMPLATE_COPY, ENGINEERING_SKILLS, MINIMAL_SKILLS, NAVIGATION, PRESET_NAMES, STARTER_SKILLS,
    is_secret_filename, payload_paths, program_owned, tracked_paths,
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

# Claude Code discovers skills only under .claude/skills/. Plain-text stub skills work on every OS and survive
# Git checkouts on Windows, where committed symlinks turn into small text files.
STUB_SKILL_DIRS = {"claude": ".claude/skills"}
STUB_MARKER = "<!-- ai-sdlc-stub:"

CACHE_IGNORE_LINES = {".agents/cache", ".agents/cache/", "/.agents/cache", "/.agents/cache/"}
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
            notes.append(f"adapter ({client}): preserve existing {dst_rel}; add the line `@AGENTS.md` (or a pointer to AGENTS.md) manually")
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
        raise ValueError("installation requires a clean, pinned Git source checkout") from exc
    return {"commit": revision, "dirty": False}, tracked


def target_git_note(target: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"], cwd=target, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        proc = None
    if proc is None or proc.returncode != 0:
        return ("note: the product folder is not a Git repository yet; run `git init` there first so you can "
                "review and undo the install (project memory also needs Git)")
    changes = [line for line in proc.stdout.splitlines() if line.strip()]
    if changes:
        return (f"note: the product repo has {len(changes)} uncommitted change(s); commit or stash them first so "
                "the pack lands in its own reviewable commit")
    return None


def ensure_cache_ignored(target: Path, apply: bool) -> str | None:
    gitignore = target / ".gitignore"
    if gitignore.is_symlink() or (gitignore.exists() and not gitignore.is_file()):
        return "note: .gitignore is not a regular file; add `.agents/cache/` to it manually"
    # Decode bytes directly: read_text() would translate CRLF and hide the file's line-ending style.
    content = gitignore.read_bytes().decode("utf-8", errors="replace") if gitignore.is_file() else ""
    if any(line.strip() in CACHE_IGNORE_LINES for line in content.splitlines()):
        return None
    if not apply:
        return "would add `.agents/cache/` to .gitignore (local caches and the dashboard stay out of commits)"
    newline = "\r\n" if "\r\n" in content else "\n"
    prefix = "" if not content or content.endswith(("\n", "\r")) else newline
    with gitignore.open("a", encoding="utf-8", newline="") as stream:
        stream.write(f"{prefix}.agents/cache/{newline}")
    return "added `.agents/cache/` to .gitignore"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def plan(target: Path, navigation: bool, tracked: set[str],
         preset: str = "full") -> tuple[list[tuple[Path, Path]], list[str], list[str]]:
    copies: list[tuple[Path, Path]] = []
    preserved: list[str] = []
    manifest = target / MANIFEST
    payload = payload_paths(tracked, navigation, preset)
    # A skill is one unit: never mix pack files into a team's same-named skill folder.
    candidates = {Path(*Path(rel).parts[:3]) for rel in payload if rel.startswith(".agents/skills/")}
    for rel in sorted(candidates):
        dest = target / rel
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"collision: {dest.relative_to(target).as_posix()}; inspect and merge separately, do not overwrite")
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
    for dest in [dest for _, dest in copies] + [manifest]:
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"collision: {dest.relative_to(target).as_posix()}; inspect and merge separately, do not overwrite")
        check_destination_parents(target, dest)
    return copies, preserved, merged_dirs


def read_inventory(target: Path) -> dict:
    manifest = target / MANIFEST
    if not manifest.is_file():
        raise ValueError(f"missing {MANIFEST}; run an initial install instead of --plan-update")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") not in (1, 2) or not isinstance(data.get("files"), list):
        raise ValueError("invalid install inventory format")
    return data


def plan_update(target: Path, tracked: set[str], provenance: dict,
                navigation_override: bool | None = None, preset_override: str | None = None) -> dict:
    """Compare an installed product repo against a clean new source revision without writing files."""
    data = read_inventory(target)
    installed_entries = {entry["installed"]: entry for entry in data["files"]}
    preserved_set = set(data.get("preserved", []))
    old_nav = data.get("navigation") if data["format"] == 2 else any(
        rel.partition("/")[0] in NAVIGATION for rel in installed_entries
    )
    navigation = old_nav if navigation_override is None else navigation_override
    preset = preset_override or data.get("preset") or "full"
    new_payload = payload_paths(tracked, bool(navigation), preset)

    report: dict[str, list[str]] = {
        "unchanged_safe_to_update": [],
        "already_current": [],
        "locally_modified_needs_merge": [],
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
        if disk_sha == new_sha:
            report["already_current"].append(rel)
        elif disk_sha == entry["sha256"]:
            report["unchanged_safe_to_update"].append(rel)
        else:
            report["locally_modified_needs_merge"].append(rel)

    for rel, entry in sorted(installed_entries.items()):
        if rel in new_payload or program_owned(rel):
            continue
        dest = target / rel
        if dest.is_file() and sha256_file(dest) != entry["sha256"]:
            report["removed_locally_modified"].append(rel)
        else:
            report["removed_safe"].append(rel)

    return {
        "from_commit": data.get("source", {}).get("commit", "unknown"),
        "to_commit": provenance["commit"],
        "preset": preset,
        "navigation": bool(navigation),
        **report,
    }


def apply_update(target: Path, summary: dict, tracked: set[str], provenance: dict) -> tuple[dict, list[str]]:
    """Copy only new files and files still identical to their recorded digest; keep every local edit."""
    data = read_inventory(target)
    old_entries = {entry["installed"]: entry for entry in data["files"]}
    payload = payload_paths(tracked, summary["navigation"], summary["preset"])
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
        elif rel in old_entries:
            # A locally modified file keeps its old digest, so every later check still reports it for review.
            entries.append({"source": source, "installed": rel, "sha256": old_entries[rel]["sha256"]})
    inventory = {
        "format": 2,
        "source": provenance,
        "preset": summary["preset"],
        "navigation": summary["navigation"],
        "files": entries,
        "preserved": preserved,
        "adapter_files": list(data.get("adapter_files", [])),
    }
    notes = [f"copied {len(summary['new_files'])} new and updated {len(summary['unchanged_safe_to_update'])} unchanged file(s)"]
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


def print_update_summary(summary: dict) -> None:
    print(
        f"install-pack: update plan {summary['from_commit'][:12]} -> {summary['to_commit'][:12]} "
        f"(preset={summary['preset']}, navigation={summary['navigation']})"
    )
    for label, key in (
        ("already current", "already_current"),
        ("safe to update", "unchanged_safe_to_update"),
        ("new files", "new_files"),
        ("preserved program-owned", "preserved_program_owned"),
        ("locally modified (needs 3-way merge)", "locally_modified_needs_merge"),
        ("removed (safe)", "removed_safe"),
        ("removed (locally modified - review first)", "removed_locally_modified"),
    ):
        items = summary[key]
        print(f"  {label}: {len(items)}")
        if key in {"locally_modified_needs_merge", "removed_locally_modified"}:
            for item in items:
                print(f"    - {item}")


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
        "--plan-update", action="store_true",
        help="compare an existing install with this clean source revision; add --apply to copy only safe updates and new files",
    )
    parser.add_argument("--json", action="store_true", help="print --plan-update output as JSON")
    args = parser.parse_args()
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
            )
            if args.json and not args.apply:
                print(json.dumps(summary, indent=2))
                return 0
            print_update_summary(summary)
            for client in args.adapter:
                for note in setup_adapter(target, client, apply=False, created=[], refresh=True)[0]:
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
        copies, preserved, merged_dirs = plan(target, args.navigation, tracked, preset)
        print(
            f"install-pack: {'apply' if args.apply else 'dry run'} (preset={preset}); "
            f"{len(copies)} files; preserve {len(preserved)} existing files"
        )
        if args.preset is None:
            print("  note: no --preset given, so the full catalog is selected; pass --preset starter for the recommended set")
        git_note = target_git_note(target)
        if git_note:
            print(f"  {git_note}")
        for item in preserved:
            print(f"  preserve: {item}; merge missing program-context and gate rules manually before the pilot")
        if "AGENTS.md" in preserved:
            print(f"  merge source: {AGENTS_TEMPLATE_COPY} (installed copy of the full AI SDLC AGENTS.md template)")
        for folder in merged_dirs:
            print(f"  merge: {folder}/ already exists; pack files are added beside your files and none are overwritten")
        if not args.apply:
            for client in args.adapter:
                for note in setup_adapter(target, client, apply=False, created=[])[0]:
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
        write_inventory(target, {
            "format": 2,
            "source": provenance,
            "preset": preset,
            "navigation": args.navigation,
            "files": entries,
            "preserved": preserved,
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
    print("Installed without overwrites. Commit the installed files on their own before starting work, then fill "
          "context (or run setup-context / onboard-codebase), resolve preserved-file merges, map host permissions, "
          "and run the pilot checklist in the source pack's docs/reference/pilot.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
