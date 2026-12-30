#!/usr/bin/env python3
"""Stack-agnostic guard protecting acceptance and QA tests from silent weakening.

Standard-library only. Inspired by mechanical acceptance-test guards:
a change may add acceptance tests or remove an explicit pending/skip marker
(pytest xfail/skip, unittest.skip, Playwright/Vitest/Jest @pending/test.fail/test.skip,
Kotest Pending, Go t.Skip, Rust #[ignore]). Any other edit, rename, or deletion
fails closed unless an authorized human approval/waiver is provided.

Usage (from repository root):
  python3 .agents/skills/ready-to-merge/scripts/acceptance_guard.py check --base main
  python3 .agents/skills/ready-to-merge/scripts/acceptance_guard.py check --base origin/main --paths "tests/acceptance/**,e2e/qa/**"
"""

from __future__ import annotations

import argparse
import dataclasses
import difflib
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath

if sys.version_info < (3, 9):
    sys.exit("acceptance_guard.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")


DEFAULT_GUARDED = [
    ":(glob)**/acceptance/**",
    ":(glob)**/qa/**",
]

_Q = r"""["']"""
PENDING_PARTS = [
    re.compile(p)
    for p in (
        # Playwright / Vitest / Jest
        rf"\{{\s*tag:\s*(?:\[\s*)?{_Q}@pending{_Q}(?:\s*\])?\s*\}},\s*",
        rf",\s*{_Q}@pending{_Q}",
        rf"{_Q}@pending{_Q}\s*,\s*",
        r"\s@pending\b",
        r"\btest\.fail\(\);?",
        r"\b(?:test|it|describe)\.skip(?:If)?\b",
        # Python pytest / unittest
        r"@pytest\.mark\.(?:xfail|skip|skipif)(?:\([^)\n]*\))?",
        r"@unittest\.skip(?:If|Unless)?(?:\([^)\n]*\))?",
        r"\bpytest\.(?:xfail|skip)\([^)\n]*\)",
        # Kotlin / Kotest
        r",\s*(?:Pending|NamedTag\(\"pending\"\))",
        r"(?:\bPending|NamedTag\(\"pending\"\))\s*,\s*",
        r"\bPending\b",
        # Go / Rust
        r"\bt\.Skip(?:f)?\([^)\n]*\)",
        r"#\[ignore(?:\s*=\s*\"[^\"\n]*\")?\]",
        # Swift (XCTest / Swift Testing)
        r"\b(?:try\s+)?XCTSkip(?:If|Unless)?\([^)\n]*\);?",
        r",\s*\.disabled(?:\([^)\n]*\))?",
        r"\.disabled(?:\([^)\n]*\))?\s*,\s*",
        # Dart / Flutter
        rf",\s*skip:\s*(?:true|{_Q}[^'\"\n]*{_Q})",
        rf"\bskip:\s*(?:true|{_Q}[^'\"\n]*{_Q})\s*,\s*",
        # Elixir ExUnit
        r"@tag\s+:skip\b",
        r'@tag\s+skip:\s*"[^"\n]*"',
        # C++ GoogleTest / ScalaTest
        r"\bGTEST_SKIP\(\)\s*(?:<<[^;\n]*)?;?",
        r"\bignore\s*(?=\(|in\b|should\b)",
    )
]

PENDING_TOKEN = re.compile(
    r"""@pytest\.mark\.(?:xfail|skip|skipif)|@unittest\.skip(?:If|Unless)?|\bpytest\.(?:xfail|skip)\(|\bPending\b|NamedTag\("pending"\)|@pending\b|\btest\.fail\(\)|\b(?:test|it|describe)\.skip(?:If)?\b|\bt\.Skip(?:f)?\(|#\[ignore\b|\bXCTSkip(?:If|Unless)?\(|\.disabled\b|\bskip:\s*(?:true|["'])|@tag\s+(?::skip\b|skip:)|\bGTEST_SKIP\(\)|\bignore\s*(?:\(|in\b|should\b)"""
)
CONDITIONAL_SKIP_RE = re.compile(
    r"""(?:\?\s*(?:describe|test|it)\s*:\s*(?:describe|test|it)\.skip\b|\b(?:describe|test|it)\.skipIf\s*\(|@pytest\.mark\.skipif\s*\(|@unittest\.skip(?:If|Unless)\s*\()"""
)


class GuardError(Exception):
    pass


@dataclasses.dataclass
class GuardResult:
    checked: list[str]
    violations: list[str]
    waived_by: str | None = None


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(repo), *args],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    ).stdout


def discover_guarded_paths(repo: Path, cli_paths: str | None) -> list[str]:
    if cli_paths:
        items = [p.strip() for p in cli_paths.split(",") if p.strip()]
        return [p if p.startswith(":(") else f":(glob){p}" for p in items]
    agents_md = repo / "AGENTS.md"
    if agents_md.is_file() and not agents_md.is_symlink():
        text = agents_md.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"Guarded acceptance tests:\**\s*([^\n]+)", text, re.I)
        if m:
            line = m.group(1).strip()
            # Drop trailing explanatory note (e.g. "— comma-separated globs ...")
            line = re.split(r"\s+(?:—|--)\s+", line, maxsplit=1)[0].strip()
            bt = re.match(r"^`([^`]+)`$", line)
            if bt:
                line = bt.group(1).strip()
            raw = [tok.strip().strip("`'\" ") for tok in line.split(",") if tok.strip()]
            raw = [tok for tok in raw if tok and tok.lower() not in {"none", "(none)", "n/a", "(n/a)", "unknown", "(unknown)"}]
            if raw:
                return [p if p.startswith(":(") else f":(glob){p}" for p in raw]
    return list(DEFAULT_GUARDED)


def strip_pending(line: str) -> str:
    for part in PENDING_PARTS:
        line = part.sub("", line)
    # Normalize `.skip(` -> `(` when a pending skip was removed (e.g. test.skip( -> test()
    return re.sub(r"\s+", "", line)


def only_removes_pending(old: str, new: str) -> bool:
    if len(PENDING_TOKEN.findall(new)) >= len(PENDING_TOKEN.findall(old)):
        return False
    # Handle `test.skip("x"` -> `test("x"` cleanly
    old_norm = re.sub(r"\b(test|it|describe)\.skip\b", r"\1", old)
    if re.sub(r"\s+", "", old_norm) == re.sub(r"\s+", "", new):
        return True
    return strip_pending(old) == strip_pending(new)


def line_violations(path: str, old_text: str, new_text: str) -> list[str]:
    old, new = old_text.splitlines(), new_text.splitlines()
    found: list[str] = []
    reason = "acceptance test modified beyond removing a pending/skip marker without human approval"
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "insert":
            # A decorator or suite-level directive can disable an unchanged test.
            for offset, line in enumerate(new[j1:j2], j1 + 1):
                if PENDING_TOKEN.search(line) or CONDITIONAL_SKIP_RE.search(line) or re.search(
                    r"\b(?:xtest|xit|xdescribe|fdescribe|fit)\s*\(|\b(?:test|it|describe)\.only\b|"
                    r"\b(?:SkipTest|DISABLED_\w+|__unittest_skip__|pytestmark\s*=.*skip)\b", line
                ):
                    found.append(f"{path}:{offset}: inserted skip or test selection requires human approval")
            continue
        kept = [line for line in old[i1:i2] if strip_pending(line) or not PENDING_TOKEN.search(line)]
        if len(kept) == j2 - j1:
            for k, line in enumerate(kept):
                if not only_removes_pending(line, new[j1 + k]):
                    found.append(f"{path}:{j1 + k + 1}: {reason}")
        else:
            found.append(f"{path}:{j1 + 1}: {reason}")
    return found


def check_repo(repo: Path, base: str, head: str | None, guarded: list[str],
               waived_by: str | None = None) -> GuardResult:
    target_ref = head or "HEAD"
    try:
        shallow = git(repo, "rev-parse", "--is-shallow-repository").strip() == "true"
        merge_base = None if shallow else git(repo, "merge-base", base, target_ref).strip()
    except (OSError, subprocess.SubprocessError):
        merge_base = None
    if not merge_base:
        raise GuardError(f"cannot diff against base {base!r}; fetch full Git history (fail closed)")

    diff_args = ["diff", "--name-status", "-z", "-M", merge_base]
    if head is not None:
        diff_args.append(head)
    diff_args.extend(["--", *guarded])
    fields = git(repo, *diff_args).split("\0")
    checked: list[str] = []
    violations: list[str] = []
    i = 0
    while i < len(fields) - 1:
        status = fields[i]
        if status.startswith(("R", "C")):
            source, path = fields[i + 1], fields[i + 2]
            i += 3
            violations.append(f"{source}: acceptance test renamed to {path} without human approval")
        else:
            path = fields[i + 1]
            i += 2
            if status == "D":
                violations.append(f"{path}: acceptance test deleted without human approval")
            elif status != "A":
                old_text = git(repo, "show", f"{merge_base}:{path}")
                if head is None:
                    new_text = (repo / path).read_text(encoding="utf-8", errors="replace")
                else:
                    new_text = git(repo, "show", f"{head}:{path}")
                violations.extend(line_violations(path, old_text, new_text))
        checked.append(path)
    return GuardResult(checked=checked, violations=[] if waived_by else violations, waived_by=waived_by)


def configure_stdio() -> None:
    """Write UTF-8 even when a Windows console or pipe defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


PENDING_SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", "__pycache__", ".venv", "venv"}
TASK_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])(TASK-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9_-])")
REQ_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])((?:R|SC|TC)-[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)(?![A-Za-z0-9_])")
TEST_FILE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".kt", ".java", ".scala",
    ".go", ".rs", ".rb", ".cs", ".swift", ".dart", ".ex", ".exs", ".c", ".cc", ".cpp", ".hpp", ".feature",
}


def _glob_matches(rel_posix: str, pattern: str) -> bool:
    pat = pattern[len(":(glob)"):] if pattern.startswith(":(glob)") else pattern
    pat = pat.lstrip("./")
    if fnmatch.fnmatch(rel_posix, pat):
        return True
    if pat.startswith("**/") and fnmatch.fnmatch(rel_posix, pat[3:]):
        return True
    return False


def collect_pending_summary(repo: Path, guarded: list[str], all_tests: bool = False) -> dict:
    """List pending or skipped acceptance/QA tests grouped by task and requirement ID."""
    entries: list[dict] = []
    conditional_skips: list[dict] = []
    by_task: dict[str, list[dict]] = defaultdict(list)
    by_req: dict[str, list[dict]] = defaultdict(list)
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in PENDING_SKIP_DIRS and not d.startswith(".") and not (Path(dirpath) / d).is_symlink()
        )
        rel_dir = Path(dirpath).relative_to(repo)
        if rel_dir.parts and rel_dir.parts[0] in {"docs", "context"}:
            continue
        for fname in sorted(filenames):
            rel_posix = PurePosixPath(*rel_dir.parts, fname).as_posix()
            fpath = Path(dirpath) / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            if fpath.suffix.lower() not in TEST_FILE_EXTS:
                continue
            if not all_tests and not any(_glob_matches(rel_posix, g) for g in guarded):
                continue
            files_scanned += 1
            try:
                raw_text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            lines = raw_text.splitlines()
            file_reqs = sorted(set(REQ_ID_RE.findall(raw_text)))
            for idx, line in enumerate(lines):
                cm = CONDITIONAL_SKIP_RE.search(line)
                if cm:
                    conditional_skips.append({
                        "file": rel_posix,
                        "line": idx + 1,
                        "pattern": cm.group(0).strip(),
                        "requirements": file_reqs,
                        "excerpt": line.strip()[:140],
                    })
                m = PENDING_TOKEN.search(line)
                if not m:
                    continue
                window = "\n".join(lines[max(0, idx - 2): min(len(lines), idx + 3)])
                tasks_found = sorted(set(TASK_ID_RE.findall(window)))
                reqs_found = sorted(set(REQ_ID_RE.findall(window)))
                entry = {
                    "file": rel_posix,
                    "line": idx + 1,
                    "marker": m.group(0),
                    "tasks": tasks_found,
                    "requirements": reqs_found,
                    "excerpt": line.strip()[:140],
                }
                entries.append(entry)
                for tid in tasks_found or ["(unassigned)"]:
                    by_task[tid].append({"file": rel_posix, "line": idx + 1, "marker": m.group(0), "requirements": reqs_found})
                for rid in reqs_found or ["(unassigned)"]:
                    by_req[rid].append({"file": rel_posix, "line": idx + 1, "marker": m.group(0), "tasks": tasks_found})

    return {
        "files_scanned": files_scanned,
        "total_pending": len(entries),
        "conditional_skips": conditional_skips,
        "by_task": dict(sorted(by_task.items())),
        "by_requirement": dict(sorted(by_req.items())),
        "entries": entries,
    }


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="cmd", required=True)
    chk = sub.add_parser("check", help="fail on deletion, rename, or weakening of guarded acceptance tests")
    chk.add_argument("--base", required=True, help="base branch or commit SHA")
    chk.add_argument("--head", default=None, help="optional target commit/ref (defaults to working tree + committed changes)")
    chk.add_argument("--paths", help="comma-separated glob patterns (overrides AGENTS.md Guarded acceptance tests)")
    chk.add_argument("--waived-by", help="explicit human approval/waiver reference from context/decision-rights.md")
    chk.add_argument("--waiver-revision", help="full approved commit SHA for --waived-by")
    chk.add_argument("--labels", help="compatibility only, labels do not establish human approval")

    ps = sub.add_parser("pending-summary", help="list pending or skipped acceptance tests grouped by task and requirement")
    ps.add_argument("--paths", help="comma-separated glob patterns (overrides AGENTS.md Guarded acceptance tests)")
    ps.add_argument("--all-tests", action="store_true", help="scan all test files instead of only guarded acceptance paths")
    ps.add_argument("--compact", action="store_true")

    args = parser.parse_args(argv)
    repo = args.repo.resolve()

    if args.cmd == "pending-summary":
        guarded = discover_guarded_paths(repo, args.paths)
        summary = collect_pending_summary(repo, guarded, all_tests=args.all_tests)
        print(json.dumps(summary, separators=(",", ":") if args.compact else None, indent=None if args.compact else 2))
        return 0

    waived = args.waived_by
    guarded = discover_guarded_paths(repo, args.paths)
    try:
        if waived or args.waiver_revision:
            if not waived or not re.fullmatch(r"[^\s:]+:\S+", waived):
                raise GuardError("waiver requires a signer:approval-reference")
            candidate = git(repo, "rev-parse", "--verify", "--end-of-options", (args.head or "HEAD") + "^{commit}").strip()
            if candidate != args.waiver_revision or (not args.head and git(repo, "status", "--porcelain", "--", *guarded)):
                raise GuardError("waiver needs the exact approved revision and unchanged guarded paths")
        res = check_repo(repo, args.base, args.head, guarded, waived_by=waived)
    except (GuardError, OSError, subprocess.SubprocessError) as exc:
        print(f"acceptance-guard: {exc}", file=sys.stderr)
        return 1
    for v in res.violations:
        print(v, file=sys.stderr)
    note = f" (waived: {res.waived_by})" if res.waived_by else ""
    print(f"acceptance-guard: checked {len(res.checked)} file(s), {len(res.violations)} violation(s){note}")
    return 1 if res.violations else 0


if __name__ == "__main__":
    sys.exit(main())
