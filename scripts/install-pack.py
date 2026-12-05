#!/usr/bin/env python3
"""Plan or perform an initial, non-overwriting install (or plan an update) into a product repo."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from pack_files import (
    NAVIGATION, PRESET_NAMES, is_secret_filename, payload_paths, program_owned, tracked_paths,
)

ROOT = Path(__file__).resolve().parents[1]

ADAPTER_CLIENTS = ("antigravity", "claude", "codex", "copilot", "cursor", "gemini", "kiro")

ADAPTER_POINTERS = {
    "cursor": ("adapters/cursor/aisdlc.mdc", ".cursor/rules/aisdlc.mdc"),
    "copilot": ("adapters/copilot/copilot-instructions.md", ".github/copilot-instructions.md"),
    "kiro": ("adapters/kiro/aisdlc.md", ".kiro/steering/aisdlc.md"),
    "claude": ("adapters/claude/CLAUDE.md", "CLAUDE.md"),
}


def setup_adapter(target: Path, client: str, apply: bool) -> list[str]:
    """Plan or apply a non-overwriting thin pointer adapter for a supported AI client."""
    notes: list[str] = []
    if client in {"antigravity", "codex"}:
        notes.append(f"adapter ({client}): native AGENTS.md + .agents/skills/ discovery; no extra files needed")
        return notes
    if client == "gemini":
        dest = target / ".gemini/settings.json"
        if dest.exists() or dest.is_symlink():
            notes.append("adapter (gemini): preserve existing .gemini/settings.json; merge {\"context\": {\"fileName\": \"AGENTS.md\"}} manually")
        elif apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("x", encoding="utf-8") as stream:
                json.dump({"context": {"fileName": "AGENTS.md"}}, stream, indent=2)
                stream.write("\n")
            notes.append("adapter (gemini): created .gemini/settings.json pointer")
        else:
            notes.append("adapter (gemini): would create .gemini/settings.json pointer")
        return notes
    if client in ADAPTER_POINTERS:
        src_rel, dst_rel = ADAPTER_POINTERS[client]
        src = ROOT / src_rel
        dest = target / dst_rel
        if dest.exists() or dest.is_symlink():
            notes.append(f"adapter ({client}): preserve existing {dst_rel}; merge pointer to AGENTS.md manually")
        elif apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                with src.open("rb") as incoming:
                    shutil.copyfileobj(incoming, stream)
            notes.append(f"adapter ({client}): created {dst_rel} pointer")
        else:
            notes.append(f"adapter ({client}): would create {dst_rel} pointer")
    if client == "claude":
        skills_dir = target / ".agents/skills"
        claude_skills = target / ".claude/skills"
        if not apply:
            notes.append("adapter (claude): would symlink .claude/skills/<name> -> ../../.agents/skills/<name>")
        elif skills_dir.is_dir():
            claude_skills.mkdir(parents=True, exist_ok=True)
            linked = 0
            for skill in sorted(skills_dir.iterdir()):
                if not (skill / "SKILL.md").is_file():
                    continue
                link = claude_skills / skill.name
                if link.exists() or link.is_symlink():
                    continue
                try:
                    link.symlink_to(Path("../..") / ".agents/skills" / skill.name)
                    linked += 1
                except OSError:
                    notes.append("adapter (claude): symlinks unavailable on this OS; reference .agents/skills/<name>/SKILL.md directly")
                    break
            else:
                notes.append(f"adapter (claude): created {linked} relative skill symlink(s) under .claude/skills/")
    return notes


def reviewed_source() -> tuple[dict, set[str]]:
    """Only a clean Git checkout can supply the reviewed initial payload."""
    try:
        def git(*args: str) -> str:
            return subprocess.run(
                ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10, check=True,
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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan(target: Path, navigation: bool, tracked: set[str],
         preset: str = "full") -> tuple[list[tuple[Path, Path]], list[str]]:
    copies: list[tuple[Path, Path]] = []
    preserved: list[str] = []
    manifest = target / ".agents/ai-sdlc-install.json"
    payload = payload_paths(tracked, navigation, preset)
    candidates = {Path(*Path(rel).parts[:3]) for rel in payload if rel.startswith(".agents/skills/")}
    if navigation:
        candidates.update(Path(folder) for folder in NAVIGATION)
    for rel in sorted(candidates):
        dest = target / rel
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"collision: {dest.relative_to(target)}; inspect and merge separately, do not overwrite")
    for rel, source in payload.items():
        dest = target / rel
        if program_owned(rel) and (dest.exists() or dest.is_symlink()):
            if not dest.is_file() or dest.is_symlink():
                raise ValueError(f"collision: {rel} is not a regular file")
            preserved.append(rel)
        else:
            copies.append((ROOT / source, dest))
    for source, _ in copies:
        if source.relative_to(ROOT).as_posix() not in tracked:
            raise ValueError(f"source file is not in the reviewed revision: {source.relative_to(ROOT)}")
        if is_secret_filename(source):
            raise ValueError(f"secret filename refused in payload: {source.relative_to(ROOT)}")
        if any(parent.is_symlink() for parent in (source, *source.parents) if parent.is_relative_to(ROOT)):
            raise ValueError(f"symlink source refused: {source.relative_to(ROOT)}")
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"source is missing, not a regular file, or escapes the pack: {source.relative_to(ROOT)}")
    destinations = [dest for _, dest in copies] + [manifest]
    for dest in destinations:
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"collision: {dest.relative_to(target)}")
        for parent in (dest, *dest.parents):
            if parent == target:
                break
            if parent.is_symlink():
                raise ValueError(f"symlink destination refused: {parent.relative_to(target)}")
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"destination parent is not a directory: {parent.relative_to(target)}")
    return copies, preserved


def plan_update(target: Path, tracked: set[str], provenance: dict,
                navigation_override: bool | None = None, preset_override: str | None = None) -> dict:
    """Compare an installed product repo against a clean new source revision without writing files."""
    manifest = target / ".agents/ai-sdlc-install.json"
    if not manifest.is_file():
        raise ValueError("missing .agents/ai-sdlc-install.json; run an initial install instead of --plan-update")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") not in (1, 2) or not isinstance(data.get("files"), list):
        raise ValueError("invalid install inventory format")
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
            if dest.exists():
                report["locally_modified_needs_merge"].append(rel)
            else:
                report["new_files"].append(rel)
            continue
        if not dest.is_file():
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path, help="existing product repository directory")
    parser.add_argument("--apply", action="store_true", help="copy after collision checks; default is a dry run")
    parser.add_argument("--navigation", action="store_true", help="also copy agent profiles, playbooks, and workflows")
    parser.add_argument(
        "--preset", choices=PRESET_NAMES, default=None,
        help="skill preset to install: minimal (18 core skills), starter (27 skills), engineering (44), or full (default: full)",
    )
    parser.add_argument(
        "--adapter", choices=ADAPTER_CLIENTS, action="append", default=[],
        help="also install a non-overwriting thin pointer adapter for a client (repeatable)",
    )
    parser.add_argument(
        "--plan-update", action="store_true",
        help="inspect an existing install against this clean source revision and report safe updates vs merges (read-only)",
    )
    parser.add_argument("--json", action="store_true", help="print --plan-update output as JSON")
    args = parser.parse_args()
    if args.plan_update and args.apply:
        parser.error("--plan-update is read-only and cannot be combined with --apply")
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
            if args.json:
                print(json.dumps(summary, indent=2))
            else:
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
                    ("removed (locally modified — review first)", "removed_locally_modified"),
                ):
                    items = summary[key]
                    print(f"  {label}: {len(items)}")
                    if key in {"locally_modified_needs_merge", "removed_locally_modified"}:
                        for item in items:
                            print(f"    - {item}")
                print("No files written. Follow INSTALL.md section 5 for reviewed updates.")
            return 0
        preset = args.preset or "full"
        copies, preserved = plan(target, args.navigation, tracked, preset)
        print(
            f"install-pack: {'apply' if args.apply else 'dry run'} (preset={preset}); "
            f"{len(copies)} files; preserve {len(preserved)} existing files"
        )
        for item in preserved:
            print(f"  preserve: {item}; merge missing program-context and gate rules manually before the pilot")
        for client in args.adapter:
            for note in setup_adapter(target, client, apply=False):
                print(f"  {note}")
        if not args.apply:
            print("No files written. Inspect the plan, then repeat with --apply.")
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
        manifest = target / ".agents/ai-sdlc-install.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with manifest.open("x", encoding="utf-8") as stream:
            created.append(manifest)
            json.dump({
                "format": 2,
                "source": provenance,
                "preset": preset,
                "navigation": args.navigation,
                "files": entries,
                "preserved": preserved,
            }, stream, indent=2)
            stream.write("\n")
        for client in args.adapter:
            for note in setup_adapter(target, client, apply=True):
                print(f"  {note}")
    except (OSError, ValueError) as exc:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        print(f"install-pack: {exc}", file=sys.stderr)
        return 1
    print("Installed without overwrites. Fill context (or run setup-context / onboard-codebase), resolve preserved-file merges, map host permissions, and run the pilot checklist in the source pack's docs/reference/pilot.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
