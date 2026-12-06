#!/usr/bin/env python3
"""Gate self-test: prove every mechanical gate script fails on known-bad fixtures."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK_GRAPH = ROOT / "skills/project-memory/scripts/work_graph.py"
MEMORY = ROOT / "skills/project-memory/scripts/memory.py"
GUARD = ROOT / "skills/ready-to-merge/scripts/acceptance_guard.py"
DOCTOR = ROOT / "skills/pack-doctor/scripts/doctor.py"
MOCKUPS = ROOT / "skills/create-mockup/scripts/check_mockups.py"

ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}


def run(cmd: list[str], cwd: Path, input_text: str | None = None, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = {**ENV, **(extra_env or {})}
    return subprocess.run(cmd, cwd=cwd, input=input_text, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=env)


def init_git(repo: Path) -> None:
    run(["git", "init", "-b", "main"], repo)
    run(["git", "config", "user.name", "SelfTest"], repo)
    run(["git", "config", "user.email", "selftest@example.invalid"], repo)


class GateSelfTests(unittest.TestCase):
    def test_work_graph_validate_and_coverage_strict_fail_on_bad_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "docs/requirements").mkdir(parents=True)
            (repo / "docs/tasks").mkdir(parents=True)
            (repo / "docs/requirements/req.md").write_text(
                "---\ntype: requirements\ntitle: \"Bad\"\nstatus: draft\n---\n"
                "| Id | Statement | Priority |\n| --- | --- | --- |\n"
                "| R-BAD-001 | First | Must |\n| R-BAD-001 | Duplicate | Must |\n",
                encoding="utf-8",
            )
            (repo / "docs/tasks/TASK-BAD-01.md").write_text(
                "---\ntype: task\ntitle: \"Bad task\"\nstatus: draft\n"
                "x-sdlc-id: \"TASK-BAD-01\"\nx-sdlc-task-status: \"done\"\n"
                "x-sdlc-threats: [TM-99]\n---\n# TASK-BAD-01\n",
                encoding="utf-8",
            )
            v = run([sys.executable, str(WORK_GRAPH), "validate", "--root", str(repo), "--strict", "--json"], repo)
            self.assertNotEqual(v.returncode, 0, "work_graph validate --strict must fail on duplicate ID / evidence-less done / unknown threat")
            errs = "\n".join(json.loads(v.stdout)["errors"])
            self.assertIn("duplicate requirement/scenario ID R-BAD-001", errs)
            self.assertIn("without x-sdlc-evidence", errs)
            self.assertIn("unknown threat TM-99", errs)

            c = run([sys.executable, str(WORK_GRAPH), "coverage", "--root", str(repo), "--strict", "--compact"], repo)
            self.assertNotEqual(c.returncode, 0, "work_graph coverage --strict must fail on uncovered Must requirement")

    def test_acceptance_guard_fails_on_deleted_or_weakened_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            (repo / "tests/acceptance").mkdir(parents=True)
            tfile = repo / "tests/acceptance/test_gate.py"
            tfile.write_text("def test_real():\n    assert 2 + 2 == 4\n", encoding="utf-8")
            run(["git", "add", "."], repo)
            run(["git", "commit", "-m", "base"], repo)
            tfile.write_text("def test_real():\n    assert True\n", encoding="utf-8")
            res = run([sys.executable, str(GUARD), "--repo", str(repo), "check", "--base", "main"], repo)
            self.assertNotEqual(res.returncode, 0, "acceptance_guard must fail on weakened assertion")

    def test_doctor_fails_on_expired_license_exception_and_secret(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            (repo / "context").mkdir(parents=True)
            (repo / "context/resources.yaml").write_text(
                "version: 1\n"
                "license_exceptions:\n"
                "  - package: gpl-widget\n"
                "    license: GPL-3.0\n"
                "    approved_by: legal\n"
                "    review_by: 2020-01-01\n",
                encoding="utf-8",
            )
            res = run([sys.executable, str(DOCTOR), "check", "--root", str(repo), "--compact"], repo, extra_env={"AI_SDLC_TODAY": "2026-06-01"})
            self.assertNotEqual(res.returncode, 0, "doctor check must fail on expired license exception")
            ids = {f["id"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("LICENSE_EXCEPTION_EXPIRED", ids)

    def test_memory_check_fails_on_pii_capture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            (repo / "README.md").write_text("# App\n", encoding="utf-8")
            run(["git", "add", "."], repo)
            run(["git", "commit", "-m", "init"], repo)
            payload = json.dumps({"work": "work:x", "kind": "lesson", "topic": "sec", "summary": "Contact alice@example.com for creds"})
            res = run([sys.executable, str(MEMORY), "capture", "-"], repo, input_text=payload)
            self.assertNotEqual(res.returncode, 0, "memory.py capture must reject accidental PII")

    def test_check_mockups_fails_on_bad_html_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            bad = repo / "bad.html"
            bad.write_text("<html><body><script src='https://cdn.example.invalid/x.js'></script><p>Lorem ipsum</p></body></html>", encoding="utf-8")
            res = run([sys.executable, str(MOCKUPS), str(bad)], repo)
            self.assertNotEqual(res.returncode, 0, "check_mockups must fail on external CDN + placeholder copy")


if __name__ == "__main__":
    unittest.main()
