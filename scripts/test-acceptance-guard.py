#!/usr/bin/env python3
"""Unit tests for skills/ready-to-merge/scripts/acceptance_guard.py."""

from __future__ import annotations

import json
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
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env,
    )
    return res.stdout


def run_guard(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GUARD), "--repo", str(repo), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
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

    def test_inserting_skip_into_existing_guarded_test_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            path = repo / "tests/acceptance/test_active.py"
            original = "import unittest\ndef test_active():\n    assert True\n"
            path.write_text(original, encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "active test")
            for inserted in ("@unittest.skip('pending')", "@pytest.mark.skip", "@pytest.mark.skipif(flag)"):
                path.write_text(original.replace("def test_active", inserted + "\ndef test_active"), encoding="utf-8")
                self.assertEqual(run_guard(repo, "check", "--base", "HEAD").returncode, 1, inserted)
            path.write_text(original + "def test_new():\n    assert True\n", encoding="utf-8")
            self.assertEqual(run_guard(repo, "check", "--base", "HEAD").returncode, 0)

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
            for args in (("--labels", "qa-approved"), ("--waived-by", "owner:ADR-0002"),
                         ("--waived-by", "owner:ADR-0002", "--waiver-revision", git(repo, "rev-parse", "main").strip())):
                self.assertEqual(run_guard(repo, "check", "--base", "main", *args).returncode, 1)
            waived = run_guard(repo, "check", "--base", "main", "--waived-by", "owner:ADR-0002",
                               "--waiver-revision", git(repo, "rev-parse", "HEAD").strip())
            self.assertEqual(waived.returncode, 0, waived.stdout + waived.stderr)

    def test_missing_base_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            res = run_guard(repo, "check", "--base", "does-not-exist")
            self.assertEqual(res.returncode, 1)
            self.assertIn("fail closed", res.stderr)

    def test_agents_md_bold_markdown_and_uncommitted_edits_are_guarded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            # Use the exact bold Markdown format from templates/consuming-AGENTS.md
            (repo / "custom_specs").mkdir()
            (repo / "custom_specs/checkout.spec.py").write_text("def test_pay():\n    assert 1 == 1\n", encoding="utf-8")
            (repo / "AGENTS.md").write_text(
                "- **Guarded acceptance tests:** `custom_specs/**, e2e/qa/**` — comma-separated globs\n",
                encoding="utf-8",
            )
            git(repo, "add", ".")
            git(repo, "commit", "-m", "add custom guarded path in AGENTS.md")
            git(repo, "checkout", "-b", "uncommitted-cheat")

            # Uncommitted weakening (not yet committed to HEAD) must still be caught!
            (repo / "custom_specs/checkout.spec.py").write_text("def test_pay():\n    assert True\n", encoding="utf-8")
            res = run_guard(repo, "check", "--base", "main")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("custom_specs/checkout.spec.py", res.stderr)

            # Default `(none)` line from template falls back to DEFAULT_GUARDED cleanly
            (repo / "AGENTS.md").write_text(
                "- **Guarded acceptance tests:** `(none)` — comma-separated globs checked by `acceptance_guard.py` (e.g. `tests/acceptance/**, e2e/qa/**`)\n",
                encoding="utf-8",
            )
            (repo / "tests/acceptance/test_checkout.py").unlink()
            res2 = run_guard(repo, "check", "--base", "main")
            self.assertEqual(res2.returncode, 1, res2.stdout + res2.stderr)
            self.assertIn("tests/acceptance/test_checkout.py: acceptance test deleted", res2.stderr)


    def test_pending_summary_groups_by_task_and_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            (repo / "tests/acceptance/test_pending.py").write_text(
                "import pytest\n\n"
                "@pytest.mark.xfail(strict=True, reason='TASK-PAY-01 R-PAY-001')\n"
                "def test_charge_pending():\n"
                "    assert False\n\n"
                "@pytest.mark.skip(reason='TASK-PAY-02 SC-PAY-01')\n"
                "def test_refund_pending():\n"
                "    assert True\n",
                encoding="utf-8",
            )
            res = run_guard(repo, "pending-summary", "--compact")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            # 3 markers from init_repo (test_checkout.py + login.spec.ts) + 2 from test_pending.py
            self.assertEqual(data["total_pending"], 5)
            self.assertIn("TASK-PAY-01", data["by_task"])
            self.assertIn("TASK-PAY-02", data["by_task"])
            self.assertIn("R-PAY-001", data["by_requirement"])
            self.assertIn("SC-PAY-01", data["by_requirement"])

    def test_extended_ecosystem_pending_markers_swift_dart_elixir_cpp_scala(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(Path(tmp))
            (repo / "tests/acceptance/CheckoutTests.swift").write_text(
                'func testPay() throws {\n  try XCTSkip("TASK-MOB-01 R-MOB-001")\n  XCTAssertEqual(2, 2)\n}\n',
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.dart").write_text(
                "test('R-MOB-002 pays', () {\n  expect(2, 2);\n}, skip: 'TASK-MOB-02');\n",
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.exs").write_text(
                '@tag skip: "TASK-EX-01 R-EX-001"\ntest "pays" do\n  assert 2 == 2\nend\n',
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.cpp").write_text(
                'TEST(Checkout, Pays) {\n  GTEST_SKIP() << "TASK-CPP-01";\n  EXPECT_EQ(2, 2);\n}\n',
                encoding="utf-8",
            )
            git(repo, "add", ".")
            git(repo, "commit", "-m", "add multi-ecosystem pending acceptance tests")

            # Pending summary detects all 4 new markers
            ps = run_guard(repo, "pending-summary", "--compact")
            self.assertEqual(ps.returncode, 0, ps.stderr)
            pdata = json.loads(ps.stdout)
            self.assertIn("TASK-MOB-01", pdata["by_task"])
            self.assertIn("TASK-MOB-02", pdata["by_task"])
            self.assertIn("TASK-EX-01", pdata["by_task"])
            self.assertIn("TASK-CPP-01", pdata["by_task"])

            # Removing only the pending markers passes
            git(repo, "checkout", "-b", "unpend-multi")
            (repo / "tests/acceptance/CheckoutTests.swift").write_text(
                "func testPay() throws {\n  XCTAssertEqual(2, 2)\n}\n",
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.dart").write_text(
                "test('R-MOB-002 pays', () {\n  expect(2, 2);\n});\n",
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.exs").write_text(
                'test "pays" do\n  assert 2 == 2\nend\n',
                encoding="utf-8",
            )
            (repo / "tests/acceptance/checkout_test.cpp").write_text(
                "TEST(Checkout, Pays) {\n  EXPECT_EQ(2, 2);\n}\n",
                encoding="utf-8",
            )
            ok = run_guard(repo, "check", "--base", "main")
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            # Weakening an assertion still fails
            (repo / "tests/acceptance/checkout_test.dart").write_text(
                "test('R-MOB-002 pays', () {\n  expect(true, true);\n});\n",
                encoding="utf-8",
            )
            bad = run_guard(repo, "check", "--base", "main")
            self.assertEqual(bad.returncode, 1)
            self.assertIn("checkout_test.dart", bad.stderr)


if __name__ == "__main__":
    unittest.main()
