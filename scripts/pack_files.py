"""Shared filename policy for portable pack payloads, using the standard library."""

import subprocess
from pathlib import Path, PurePosixPath


NAVIGATION = ("agents", "playbooks", "workflows")


def tracked_paths(root: Path, revision: str) -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "-z", revision], cwd=root,
        capture_output=True, text=True, timeout=10, check=True,
    )
    return set(result.stdout.split("\0")) - {""}


def skill_names(tracked: set[str]) -> set[str]:
    return {
        path.parts[1] for path in map(PurePosixPath, tracked)
        if len(path.parts) == 3 and path.parts[0] == "skills" and path.name == "SKILL.md"
    }


def payload_paths(tracked: set[str], navigation: bool) -> dict[str, str]:
    """Map install paths to their canonical paths in the source revision."""
    starter = "templates/consuming-AGENTS.md"
    if starter not in tracked:
        raise ValueError(f"source revision is missing {starter}")
    skills = skill_names(tracked)
    payload = {}
    for source in sorted(tracked):
        path = PurePosixPath(source)
        folder = path.parts[0]
        if folder == "skills" and len(path.parts) > 2 and path.parts[1] in skills:
            payload[f".agents/{source}"] = source
        elif navigation and folder in NAVIGATION and len(path.parts) > 1:
            payload[source] = source
        elif path.parent == PurePosixPath("context") and path.suffix == ".md":
            payload[source] = source
    payload["AGENTS.md"] = starter
    return payload


def program_owned(path: str) -> bool:
    return path == "AGENTS.md" or path.startswith("context/")


def is_secret_filename(path: Path) -> bool:
    name = path.name.lower()
    return (
        (name == ".env" or name.startswith(".env.")) and name != ".env.example"
        or path.suffix.lower() in {".pem", ".p12", ".pfx", ".key", ".keystore"}
        or name in {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials",
                    "credentials.json", "secrets.json", "keystore"}
    )
