"""Shared filename and preset policy for portable pack payloads, using the standard library."""

from __future__ import annotations

import subprocess
from collections.abc import Collection
from pathlib import Path, PurePosixPath


NAVIGATION = ("agents", "playbooks", "workflows")

# Reference copy of the consuming AGENTS.md template, kept even when the product's own AGENTS.md is preserved,
# so later merges never depend on the source toolbox still being on disk.
AGENTS_TEMPLATE = "templates/consuming-AGENTS.md"
AGENTS_TEMPLATE_COPY = ".agents/ai-sdlc/consuming-AGENTS.md"

# Reference copies of the context templates. The program owns context/ and its files are never updated, so these
# pack-owned copies are where an update shows what changed upstream.
CONTEXT_TEMPLATE_COPIES = ".agents/ai-sdlc/context/"

SKILLS_DIR = ".agents/skills/"

PRESET_NAMES = ("full", "starter", "engineering", "minimal")

MINIMAL_SKILLS = frozenset({
    "shape-idea",
    "setup-context",
    "onboard-codebase",
    "explore-codebase",
    "start-project",
    "write-prd",
    "shape-work",
    "implement-change",
    "write-tests",
    "debug",
    "resolve-conflicts",
    "review-change",
    "engineering-bar",
    "ready-to-merge",
    "setup-ci-cd",
    "plan-rollback",
    "cut-release",
    "project-memory",
    "project-wiki",
    "pack-doctor",
    "command-center",
    "commit",
})

STARTER_SKILLS = MINIMAL_SKILLS | frozenset({
    "explain-code",
    "write-requirements",
    "write-ui-spec",
    "write-integration-contract",
    "write-nfr",
    "write-test-plan",
    "write-test-strategy",
    "write-architecture",
    "spec-observability",
    "write-runbook",
    "build-regression-pack",
    "write-design-system",
    "design-interface",
    "create-mockup",
    "verify-mockup",
    "review-mockup",
    "write-data-model",
    "write-design",
    "record-decision",
    "write-dev-tasks",
    "verify-ui",
    "a11y-pass",
    "refactor-safely",
    "upgrade-deps",
    "fix-ci",
    "revert-change",
    "triage-defect",
    "data-change",
    "security-pass",
    "performance",
    "production-pass",
    "write-docs",
    "open-pr",
    "ship-notes",
    "handoff",
    "drive-delivery",
})

ENGINEERING_SKILLS = STARTER_SKILLS | frozenset({
    "lean-review",
    "incident-triage",
    "write-postmortem",
    "sunset-feature",
    "review-pipeline",
})

PRESET_WORKFLOWS: dict[str, frozenset[str] | None] = {
    "full": None,
    "minimal": frozenset({"idea-to-production", "onboard-repo", "deliver-slice"}),
    "starter": frozenset({"idea-to-production", "onboard-repo", "deliver-slice"}),
    "engineering": frozenset({
        "idea-to-production",
        "onboard-repo",
        "deliver-slice",
        "release-train",
        "incident",
    }),
}


def tracked_paths(root: Path, revision: str) -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "-z", revision], cwd=root,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, check=True,
    )
    return set(result.stdout.split("\0")) - {""}


def skill_names(tracked: set[str], preset: str = "full") -> set[str]:
    if preset not in PRESET_NAMES:
        raise ValueError(f"unknown preset {preset!r}; choose from {', '.join(PRESET_NAMES)}")
    all_skills = {
        path.parts[1] for path in map(PurePosixPath, tracked)
        if len(path.parts) == 3 and path.parts[0] == "skills" and path.name == "SKILL.md"
    }
    if preset == "minimal":
        return all_skills & MINIMAL_SKILLS
    if preset == "starter":
        return all_skills & STARTER_SKILLS
    if preset == "engineering":
        return all_skills & ENGINEERING_SKILLS
    return all_skills


def workflow_names(tracked: set[str], preset: str = "full") -> set[str]:
    if preset not in PRESET_NAMES:
        raise ValueError(f"unknown preset {preset!r}; choose from {', '.join(PRESET_NAMES)}")
    all_workflows = {
        path.stem for path in map(PurePosixPath, tracked)
        if len(path.parts) == 2 and path.parts[0] == "workflows" and path.suffix == ".md" and path.name != "README.md"
    }
    allowed = PRESET_WORKFLOWS[preset]
    return all_workflows if allowed is None else (all_workflows & allowed)


def payload_paths(tracked: set[str], navigation: bool, preset: str = "full") -> dict[str, str]:
    """Map install paths to their canonical paths in the source revision."""
    if preset not in PRESET_NAMES:
        raise ValueError(f"unknown preset {preset!r}; choose from {', '.join(PRESET_NAMES)}")
    starter = AGENTS_TEMPLATE
    if starter not in tracked:
        raise ValueError(f"source revision is missing {starter}")
    skills = skill_names(tracked, preset)
    workflows = workflow_names(tracked, preset)
    payload = {}
    for source in sorted(tracked):
        path = PurePosixPath(source)
        folder = path.parts[0]
        if folder == "skills" and len(path.parts) > 2 and path.parts[1] in skills:
            payload[f".agents/{source}"] = source
        elif navigation and folder in NAVIGATION and len(path.parts) > 1:
            if folder == "workflows":
                if path.name == "README.md" and preset != "full":
                    continue
                if path.name != "README.md" and path.stem not in workflows:
                    continue
            payload[source] = source
        elif path.parent == PurePosixPath("context") and path.suffix in {".md", ".yaml"}:
            payload[source] = source
            if path.name != "README.md":
                payload[CONTEXT_TEMPLATE_COPIES + path.name] = source
    payload["AGENTS.md"] = starter
    payload[AGENTS_TEMPLATE_COPY] = starter
    return payload


def without_skills(payload: dict[str, str], names: Collection[str]) -> dict[str, str]:
    """Drop every payload path of the named skills, which the product keeps as its own."""
    prefixes = tuple(f"{SKILLS_DIR}{name}/" for name in names)
    return {rel: source for rel, source in payload.items() if not rel.startswith(prefixes)} if prefixes else payload


def program_owned(path: str) -> bool:
    return path == "AGENTS.md" or path.startswith("context/")


def optional_payload(path: str) -> bool:
    """Paths older inventories may lack; verification accepts their absence until the next update adds them."""
    return path == AGENTS_TEMPLATE_COPY or path.startswith(CONTEXT_TEMPLATE_COPIES)


def template_copy_for(path: str) -> str | None:
    """Return the pack-owned reference copy to compare a program-owned file against."""
    if path == "AGENTS.md":
        return AGENTS_TEMPLATE_COPY
    name = path[len("context/"):]
    return CONTEXT_TEMPLATE_COPIES + name if path.startswith("context/") and name != "README.md" else None


def is_secret_filename(path: Path) -> bool:
    name = path.name.lower()
    return (
        (name == ".env" or name.startswith(".env.")) and name != ".env.example"
        or path.suffix.lower() in {".pem", ".p12", ".pfx", ".key", ".keystore"}
        or name in {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials",
                    "credentials.json", "secrets.json", "keystore"}
    )
