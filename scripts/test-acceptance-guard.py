#!/usr/bin/env python3
"""Unit tests for skills/ready-to-merge/scripts/acceptance_guard.py."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "skills/ready-to-merge/scripts/acceptance_guard.py"


def git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=True, env=env,
    )
    return res.stdout


def run_guard(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GUARD), "--repo", str(repo), *args],
        capture_output=True, text=True, timeout=20,
    )


class AcceptanceGuardTests(unittest.TestCase):
    def init_repo(self, base: Path) -> Path:
        git(base, "init", "-b", "main")
        git(base, "config", "user.name", "Test")
        git(base, "config", "user.email", "test@example.invalid")
        (base / "tests/acceptance").mkdir(parents=True)
        (base / "tests/acceptance/test_checkout.py").write_text(
            "import pytest\n\n@pytest.mark.xfail\ndef test_total():\n    assert 2 + 2 == 4\n",
            encoding="utf-8",
        )
        (base / "e2e/qa").mkdir(parents=True)
        (base / "e2e/qa/login.spec.ts").write_text(
            "test('login', { tag: '@pending' }, async () => {\n  test.fail();\n  expect(true).toBe(true);\n});\n",
            encoding="utf-8",
        )
        git(base, "add", ".")
        git(base, "commit", "-m", "base acceptance tests")
        return base

    def test_removing_pending_and_adding_new_test_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            git(repo, "checkout", "-b", "feat")
            # Remove @pytest.mark.xfail and Playwright @pending + test.fail()
            (repo / "tests/acceptance/test_checkout.py").write_text(
                "import pytest\n\ndef test_total():\n    assert 2 + 2 == 4\n",
                encoding="utf-8",
            )
            (repo / "e2e/qa/login.spec.ts").write_text(
                "test('login', async () => {\n  expect(true).toBe(true);\n});\n",
                encoding="utf-8",
            )
            # Adding a new acceptance test file is allowed
            (repo / "tests/acceptance/test_new.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "implement features and unpend tests")
            res = run_guard(repo, "check", "--base", "main")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_weakening_or_deleting_acceptance_test_fails_unless_waived(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            git(repo, "checkout", "-b", "cheat")
            (repo / "tests/acceptance/test_checkout.py").write_text(
                "import pytest\n\ndef test_total():\n    assert True\n",
                encoding="utf-8",
            )
            (repo / "e2e/qa/login.spec.ts").unlink()
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "weaken and delete acceptance tests")

            res = run_guard(repo, "check", "--base", "main")
            self.assertEqual(res.returncode, 1)
            self.assertIn("modified beyond removing a pending/skip marker", res.stderr)
            self.assertIn("deleted without human approval", res.stderr)

            # Waived with explicit human approval reference passes
            waived = run_guard(repo, "check", "--base", "main", "--waived-by", "owner:ADR-0002")
            self.assertEqual(waived.returncode, 0, waived.stdout + waived.stderr)

    def test_missing_base_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            res = run_guard(repo, "check", "--base", "does-not-exist")
            self.assertEqual(res.returncode, 1)
            self.assertIn("fail closed", res.stderr)


if __name__ == "__main__":
    unittest.main()
