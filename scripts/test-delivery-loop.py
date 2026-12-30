#!/usr/bin/env python3
"""End-to-end delivery-loop regression: shape -> tasks -> implement -> mark -> coverage -> closeout."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "scripts/install-pack.py"

ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
}


def run(cmd: list[str], cwd: Path, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd, cwd=cwd, input=input_text, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=45, env=ENV,
    )


def git(repo: Path, *args: str) -> str:
    res = run(["git", "-C", str(repo), *args], repo)
    if res.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {res.stderr}")
    return res.stdout.strip()


class DeliveryLoopTests(unittest.TestCase):
    def test_end_to_end_delivery_loop_reaches_strict_clean_closeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "product"
            repo.mkdir()
            git(repo, "init", "-b", "main")
            git(repo, "config", "user.name", "Delivery Test")
            git(repo, "config", "user.email", "delivery@example.invalid")
            (repo / "README.md").write_text("# Sample Product\n", encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "Initial empty repo")

            # Copy installable source pack files into a clean temp Git repo (works even on dirty trees)
            pack_copy = Path(tmp) / "pack"
            shutil.copytree(ROOT, pack_copy, ignore=shutil.ignore_patterns(
                ".git", ".agents", ".codex", "__pycache__", ".DS_Store"))
            git(pack_copy, "init", "-b", "main")
            git(pack_copy, "config", "user.name", "Pack Copy")
            git(pack_copy, "config", "user.email", "pack@example.invalid")
            git(pack_copy, "add", ".")
            git(pack_copy, "commit", "-m", "Snapshot source pack")

            install = [sys.executable, str(pack_copy / "scripts/install-pack.py"), str(repo),
                       "--preset", "starter", "--navigation", "--adapter", "codex", "--adapter", "antigravity"]
            for options in ([], ["--apply"]):
                inst = run(install + options, pack_copy)
                self.assertEqual(inst.returncode, 0, inst.stdout + inst.stderr)
            installed = run([sys.executable, str(pack_copy / "scripts/check-pack.py"), "--installed", str(repo),
                             "--expect-navigation"], pack_copy)
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)

            # Certify AGENTS.md and core context files so no placeholders remain
            (repo / "AGENTS.md").write_text(
                "# AGENTS.md\n\n## This repo\n\n"
                "- **Install:** `n/a — pure stdlib`\n"
                "- **Run:** `python3 src/app.py`\n"
                "- **Test:** `python3 -m unittest discover -s tests`\n"
                "- **Lint:** `n/a — stdlib only`\n"
                "- **Typecheck:** `n/a — stdlib only`\n"
                "- **Build:** `n/a — stdlib only`\n"
                "- **Guarded acceptance tests:** `tests/acceptance/**`\n",
                encoding="utf-8",
            )
            for name in ("glossary.md", "systems-of-record.md", "definition-of-done.md", "decision-rights.md", "environments.md"):
                (repo / "context" / name).write_text(
                    f"---\ntype: context\ntitle: \"{name}\"\nstatus: draft\n---\n\n# {name}\n\nConfigured for sample product.\n",
                    encoding="utf-8",
                )
            (repo / "context/definition-of-done.md").write_text(
                "---\ntype: context\ntitle: Done\nstatus: stable\nverified:\n  - by: Fixture\n"
                "    at: 2026-12-01\n    evidence: review:fixture\n---\n- **Delivery tier:** S\n", encoding="utf-8")
            (repo / "context/resources.yaml").write_text(
                "version: 1\nmcps: not configured\nclis: not configured\npackage_registries: []\n"
                "stack_boundaries: []\nlicense_exceptions: []\ndatastores: []\n"
                "apis_and_contracts: []\ndesign_and_ui: []\nobservability_and_flags: []\n"
                "related_repos: []\nartifacts: []\n",
                encoding="utf-8",
            )

            wg = str(repo / ".agents/skills/project-memory/scripts/work_graph.py")
            mem = str(repo / ".agents/skills/project-memory/scripts/memory.py")
            guard = str(repo / ".agents/skills/ready-to-merge/scripts/acceptance_guard.py")
            doc = str(repo / ".agents/skills/pack-doctor/scripts/doctor.py")
            dash = str(repo / ".agents/skills/command-center/scripts/dashboard.py")

            # 1. Shape: threat model + requirements (qualified IDs, BR, outline, deferred, withdrawn, open decision)
            (repo / "docs/security").mkdir(parents=True)
            (repo / "docs/requirements").mkdir(parents=True)
            (repo / "docs/tasks").mkdir(parents=True)
            (repo / "docs/wiki/capabilities").mkdir(parents=True)
            (repo / "src").mkdir(parents=True)
            (repo / "tests/acceptance").mkdir(parents=True)

            (repo / "docs/security/threat-model.md").write_text(
                "---\ntype: threat-model\ntitle: \"Threat model\"\nstatus: draft\n---\n"
                "| ID | Category | Target |\n| --- | --- | --- |\n| TM-01 | E | Auth |\n",
                encoding="utf-8",
            )
            req_path = repo / "docs/requirements/auth.md"
            req_path.write_text(
                "---\ntype: requirements\ntitle: \"Auth requirements\"\nstatus: draft\n"
                "verified:\n  - by: \"lead\"\n    at: \"2026-12-01\"\n    revision: \"initial\"\n---\n\n"
                "# Auth\n\n## Functional requirements\n\n"
                "| Id | Statement | Priority | Status |\n| --- | --- | --- | --- |\n"
                "| R-AUTH-001 | WHEN login succeeds, THE SYSTEM SHALL return 200 | Must | active |\n"
                "| R-AUTH-002 | Hardware passkey @deferred | Must | deferred |\n\n"
                "## Business rules\n\n| Id | Rule | Owner |\n| --- | --- | --- |\n"
                "| BR-AUTH-01 | Lock after 5 failures | Security |\n\n"
                "## Withdrawn requirements\n\n| Id | Reason |\n| --- | --- |\n| R-AUTH-003 | Retired |\n\n"
                "## Open decisions\n\n| Id | Question | Status |\n| --- | --- | --- |\n"
                "| D-AUTH-1 | Token format? | open |\n",
                encoding="utf-8",
            )

            # 2. Tasks: implementation task blocked by D-AUTH-1 + QA gate task
            (repo / "docs/tasks/TASK-AUTH-01.md").write_text(
                "---\ntype: task\ntitle: \"Implement login\"\nstatus: draft\n"
                "x-sdlc-id: \"TASK-AUTH-01\"\nx-sdlc-kind: \"dev\"\nx-sdlc-phase: \"phase-1\"\n"
                "x-sdlc-qa-required: true\nx-sdlc-task-status: \"ready\"\n"
                "x-sdlc-blocked-by: [D-AUTH-1]\nx-sdlc-covers: [R-AUTH-001]\n"
                "x-sdlc-threats: [TM-01]\nx-sdlc-files-to-touch: [src/app.py]\n---\n\n"
                "# TASK-AUTH-01\n\n- **Read first:** `docs/requirements/auth.md`\n"
                "- **Verify:** `python3 -m unittest discover -s tests`\n"
                "- **Landmines:** Enforce TM-01 auth boundary\n",
                encoding="utf-8",
            )
            (repo / "docs/tasks/TASK-AUTH-GATE.md").write_text(
                "---\ntype: task\ntitle: \"Auth QA gate\"\nstatus: draft\n"
                "x-sdlc-id: \"TASK-AUTH-GATE\"\nx-sdlc-kind: \"gate\"\nx-sdlc-track: \"qa\"\n"
                "x-sdlc-phase: \"phase-1\"\nx-sdlc-task-status: \"ready\"\n"
                "x-sdlc-depends-on: [TASK-AUTH-01]\n---\n# TASK-AUTH-GATE\n",
                encoding="utf-8",
            )
            (repo / "docs/wiki/capabilities/auth.md").write_text(
                "---\ntype: wiki\ntitle: \"Auth\"\nstatus: draft\n---\n# Auth\nStatus: Live\n",
                encoding="utf-8",
            )
            (repo / "tests/acceptance/test_auth.py").write_text(
                "import sys, unittest\nsys.path.insert(0, '.')\nfrom src.app import login\n\nclass AuthTests(unittest.TestCase):\n"
                "    @unittest.skip('TASK-AUTH-01 R-AUTH-001')\n"
                "    def test_r_auth_001(self):\n"
                "        'R-AUTH-001'\n"
                "        self.assertEqual(login(), 200)\n\nif __name__ == '__main__':\n    unittest.main()\n",
                encoding="utf-8",
            )
            git(repo, "add", ".")
            git(repo, "commit", "-m", "Shape auth slice and pending acceptance skeleton")

            # Verify D-AUTH-1 blocks TASK-AUTH-01 in `next` and pending-summary finds the skeleton test
            nxt1 = json.loads(run([sys.executable, wg, "next", "--compact"], repo).stdout)
            self.assertEqual(nxt1["ready"], [])
            self.assertEqual(nxt1["blocked_by_open_decisions"][0]["task"], "TASK-AUTH-01")

            ps1 = json.loads(run([sys.executable, guard, "pending-summary", "--compact"], repo).stdout)
            self.assertEqual(ps1["total_pending"], 1)
            self.assertIn("TASK-AUTH-01", ps1["by_task"])

            # 3. Resolve D-AUTH-1, implement code, unpend acceptance test, promote spec to stable
            req_path.write_text(
                req_path.read_text(encoding="utf-8")
                .replace("status: draft", "status: stable")
                .replace("| D-AUTH-1 | Token format? | open |", "| D-AUTH-1 | Token format? | resolved |"),
                encoding="utf-8",
            )
            def approve_requirements():
                val = json.loads(run([sys.executable, wg, "validate", "--compact"], repo).stdout)
                revision = val["approval_digests"]["docs/requirements/auth.md"]
                text = req_path.read_text(encoding="utf-8")
                if "    evidence:" not in text:
                    text = text.replace("    revision:", "    evidence: review:fixture\n    revision:")
                line = next(line for line in text.splitlines() if line.startswith("    revision:"))
                req_path.write_text(text.replace(line, f"    revision: {revision}", 1), encoding="utf-8")
            approve_requirements()
            nxt2 = json.loads(run([sys.executable, wg, "next", "--compact"], repo).stdout)
            self.assertEqual([t["id"] for t in nxt2["ready"]], ["TASK-AUTH-01"])

            pkt = json.loads(run([sys.executable, wg, "packet", "TASK-AUTH-01", "--compact"], repo).stdout)
            self.assertIn("docs/requirements/auth.md", pkt["read_first"])
            self.assertEqual(pkt["task"]["threats"], ["TM-01"])

            (repo / "src/app.py").write_text("def login() -> int:\n    return 200\n", encoding="utf-8")
            (repo / "tests/acceptance/test_auth.py").write_text(
                "import sys, unittest\nsys.path.insert(0, '.')\nfrom src.app import login\n\nclass AuthTests(unittest.TestCase):\n"
                "    def test_r_auth_001(self):\n"
                "        'R-AUTH-001'\n"
                "        self.assertEqual(login(), 200)\n\nif __name__ == '__main__':\n    unittest.main()\n",
                encoding="utf-8",
            )
            ut = run([sys.executable, "tests/acceptance/test_auth.py"], repo)
            self.assertEqual(ut.returncode, 0, ut.stdout + ut.stderr)

            git(repo, "add", ".")
            git(repo, "commit", "-m", "Implement R-AUTH-001 and unpend acceptance test")
            impl_sha = git(repo, "rev-parse", "--short", "HEAD")

            # Acceptance guard passes (only removed @unittest.skip, assertions intact) and pending-summary is 0
            ag = run([sys.executable, guard, "check", "--base", "HEAD~1"], repo)
            self.assertEqual(ag.returncode, 0, ag.stdout + ag.stderr)
            ps2 = json.loads(run([sys.executable, guard, "pending-summary", "--compact"], repo).stdout)
            self.assertEqual(ps2["total_pending"], 0)

            # 4. Mark tasks done with verified real Git commit SHA under --strict
            m1 = run([sys.executable, wg, "mark", "TASK-AUTH-01", "--status", "done", "--strict", "--evidence", f"commit {impl_sha}: unittest 1/1 pass"], repo)
            self.assertEqual(m1.returncode, 0, m1.stdout + m1.stderr)
            m2 = run([sys.executable, wg, "mark", "TASK-AUTH-GATE", "--status", "done", "--strict", "--evidence", f"commit {impl_sha}: QA gate Ready"], repo)
            self.assertEqual(m2.returncode, 0, m2.stdout + m2.stderr)

            # 5. Coverage --strict + JUnit ingest + generated back-links in --doc
            (repo / "reports").mkdir()
            (repo / "reports/junit.xml").write_text(
                '<?xml version="1.0"?><testsuite tests="1"><testcase classname="AuthTests" name="test_r_auth_001 [R-AUTH-001]"/></testsuite>',
                encoding="utf-8",
            )
            cov = run([sys.executable, wg, "coverage", "--strict", "--junit", "reports/junit.xml", "--doc", "docs/requirements/auth.md", "--compact"], repo)
            self.assertEqual(cov.returncode, 0, cov.stdout + cov.stderr)
            cov_data = json.loads(cov.stdout)
            self.assertEqual(cov_data["must_uncovered"], [])
            self.assertEqual(cov_data["must_untested"], [])
            self.assertEqual(cov_data["deferred"], ["R-AUTH-002"])
            self.assertEqual(cov_data["withdrawn"], ["R-AUTH-003"])
            self.assertIn("<!-- ai-sdlc:coverage:start -->", req_path.read_text(encoding="utf-8"))

            # 6. Capture project-memory checkpoint & approved review, build dashboard, commit, verify strict closeout == clean!
            for rec in (
                {"kind": "checkpoint", "work": "work:auth", "status": "ready_for_review", "summary": "Auth slice complete", "next_step": "Ship", "evidence": [f"{impl_sha}: unittest 1/1 pass"]},
                {"kind": "review", "work": "work:auth", "task": "TASK-AUTH-01", "verdict": "approved", "summary": "ready-to-merge: Ready"},
            ):
                cap = run([sys.executable, mem, "capture", "-"], repo, input_text=json.dumps(rec))
                self.assertEqual(cap.returncode, 0, cap.stderr)

            # A different client starts with the shared Git-backed state and recomputes eligibility.
            resume = run([sys.executable, mem, "resume", "--work", "work:auth", "--branch-scope", "current",
                          "--compact"], repo)
            self.assertEqual(resume.returncode, 0, resume.stderr)
            handoff = json.loads(resume.stdout)
            self.assertEqual(handoff["latest_checkpoints"][0]["summary"], "Auth slice complete")
            self.assertNotEqual(handoff["delivery"]["stage"], "release")

            db = run([sys.executable, dash, "build", "--compact"], repo)
            self.assertEqual(db.returncode, 0, db.stdout + db.stderr)
            self.assertTrue((repo / ".agents/cache/command-center.html").is_file())

            approve_requirements()
            git(repo, "add", "docs", ".agents/knowledge", "reports")
            git(repo, "commit", "-m", "Record task completion, coverage back-links, and memory")

            test = run([sys.executable, mem, "test", "--work", "work:auth", "--case", "test:repo",
                        "--environment", "local", "--label", "Auth tests", "--", sys.executable, "tests/acceptance/test_auth.py"], repo)
            self.assertEqual(test.returncode, 0, test.stderr)
            ready = run([sys.executable, mem, "capture", "-"], repo, input_text=json.dumps({
                "kind": "review", "work": "work:auth", "verdict": "ready", "source": "review:auth",
                "tasks": ["TASK-AUTH-01", "TASK-AUTH-GATE"], "summary": "Ready for release"}))
            self.assertEqual(ready.returncode, 0, ready.stderr)
            cl = run([sys.executable, doc, "closeout", "--strict", "--compact"], repo)
            self.assertEqual(cl.returncode, 0, cl.stdout + cl.stderr)
            cl_data = json.loads(cl.stdout)
            self.assertEqual(cl_data["status"], "clean", cl_data)
            self.assertEqual(cl_data["items"], [], cl_data)


if __name__ == "__main__":
    unittest.main()
