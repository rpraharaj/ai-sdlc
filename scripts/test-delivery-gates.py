"""Exercise installed commands in isolation, including failures outside the happy path."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
       "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0"}
WG = ".agents/skills/project-memory/scripts/work_graph.py"
MEM = ".agents/skills/project-memory/scripts/memory.py"
DOC = ".agents/skills/pack-doctor/scripts/doctor.py"


class DeliveryGates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for skill in ("project-memory", "pack-doctor"):
            shutil.copytree(ROOT / "skills" / skill / "scripts", self.root / ".agents/skills" / skill / "scripts",
                            ignore=shutil.ignore_patterns("__pycache__"))
        self.call("git", "init", "-q")
        self.call("git", "config", "user.name", "Fixture")
        self.call("git", "config", "user.email", "fixture@example.invalid")
        self.write("AGENTS.md", "".join(f"- **{name}:** fixture command\n" for name in ("Test", "Build", "Lint", "Typecheck")))
        for name in ("definition-of-done", "decision-rights", "glossary", "environments", "systems-of-record"):
            self.write(f"context/{name}.md", f"---\ntype: context\ntitle: {name}\nstatus: stable\nverified:\n"
                       "  - by: Fixture\n    at: 2026-12-01\n    evidence: review:fixture\n---\nFixture.\n")
        self.task()
        self.commit()

    def call(self, *args, data=None, code=0):
        p = subprocess.run(args, cwd=self.root, env=ENV, input=json.dumps(data) if data else None,
                           text=True, capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout

    def commit(self):
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "fixture")

    def write(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def task(self, num=1, status="done", path="src/main.py"):
        self.write(f"docs/tasks/{num}.md", f"""---
type: task
title: Sample
status: draft
x-sdlc-work: work:app
x-sdlc-id: TASK-APP-{num}
x-sdlc-task-status: {status}
x-sdlc-track: track-{num}
x-sdlc-phase: phase-{num}
x-sdlc-files-to-touch: [{path}]
x-sdlc-evidence: [previous]
---
# Sample
""")

    def dispatch(self, *args):
        return json.loads(self.call(sys.executable, WG, "dispatch", "--compact", *args))

    def verify(self, code=0, case="test:repo"):
        self.call(sys.executable, MEM, "test", "--work", "work:app", "--case", case, "--label", "Suite",
                  "--environment", "local", "--", sys.executable, "-c", f"raise SystemExit({code})", code=code)

    def review(self, **extra):
        self.call(sys.executable, MEM, "capture", "-", data={
            "kind": "review", "work": "work:app", "task": "TASK-APP-1", "verdict": "ready",
            "summary": "Verifier report", "source": "review:fixture", **extra})

    def closeout(self, code):
        return json.loads(self.call(sys.executable, DOC, "closeout", "--strict", "--compact", code=code))

    def test_missing_release_context_does_not_block_build(self):
        (self.root / "context/environments.md").unlink()
        self.commit()
        for scope, code, blocked in [("build", 0, []), ("release", 1, ["environments.md"])]:
            report = json.loads(self.call(sys.executable, DOC, "readiness", "--scope", scope, "--compact", code=code))
            self.assertEqual(report["blockers"], blocked)
        self.verify()
        self.review()
        self.assertEqual(self.dispatch()["action"], "fix_validation")

    def test_required_checks_and_waivers(self):
        path = self.root / "context/definition-of-done.md"
        path.write_text(path.read_text().replace("type: context", "type: context\nx-sdlc-required-checks: [test:repo, test:lint]"))
        self.commit()
        self.verify()
        self.review()
        self.assertEqual(self.dispatch()["action"], "verify_release")
        waiver = {"case": "test:lint", "by": "Owner", "source": "review:waiver", "reason": "fixture",
                  "revision": self.call("git", "rev-parse", "HEAD").strip(), "expires": "2000-01-01"}
        self.review(waivers=[waiver])
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.review(waivers=[dict(waiver, expires="2999-01-01")])
        self.assertEqual(self.dispatch()["stage"], "release")
        self.verify(case="test:lint")
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.review()
        self.assertEqual(self.dispatch()["stage"], "release")

    def test_only_linked_qa_can_clear_pending_qa(self):
        dev = self.root / "docs/tasks/1.md"
        dev.write_text(dev.read_text().replace("type: task", "type: task\nx-sdlc-strict: true\nx-sdlc-qa-required: true"))
        self.task(2, "ready", "test_main.py")
        self.task(3, "ready", "unrelated.py")
        gate = self.root / "docs/tasks/2.md"
        gate.write_text(gate.read_text().replace("type: task", "type: task\nx-sdlc-kind: gate\nx-sdlc-depends-on: [TASK-APP-1]"))
        self.assertEqual([t["id"] for t in self.dispatch()["tasks"]], ["TASK-APP-2"])
        self.call(sys.executable, WG, "packet", "TASK-APP-3", code=1)
        self.call(sys.executable, WG, "packet", "TASK-APP-2")
        self.write("docs/tasks/bad.md", "Invalid task")
        self.assertEqual(self.dispatch()["action"], "fix_validation")
        self.call(sys.executable, WG, "packet", "TASK-APP-2", code=1)
        (self.root / "docs/tasks/bad.md").unlink()
        self.call(sys.executable, WG, "mark", "TASK-APP-2", "--status", "done", "--evidence", "Fixture checks")
        self.assertEqual(self.dispatch()["tasks"][0]["id"], "TASK-APP-3")

    def test_terminal_tasks_cannot_be_reopened_silently(self):
        self.call(sys.executable, WG, "mark", "TASK-APP-1", "--status", "ready", code=1)
        self.assertIn("x-sdlc-task-status: done", (self.root / "docs/tasks/1.md").read_text())

    def test_evidence_handoff_is_bound_to_candidate_and_complete_record_set(self):
        self.verify()
        self.review()
        def evidence(*args, code=0):
            return json.loads(self.call(sys.executable, WG, "evidence", "--compact", *args, code=code))
        source = self.root
        report = evidence()
        self.assertEqual(report["environments"], ["local"])
        self.assertEqual(len(report["records"]), 2)
        self.assertTrue(report["human_gate"])
        self.assertFalse(evidence("--expect", "0" * 64, code=1)["matched"])
        expected = ("--expect", report["digest"])
        with tempfile.TemporaryDirectory() as folder:
            self.call("git", "clone", "--quiet", "--no-local", str(source), folder)
            self.root = Path(folder)
            try:
                self.assertFalse(evidence(*expected, code=1)["matched"])
                directory = Path(".agents/knowledge/records")
                # The fixture models an owner-approved transfer. The command itself is read-only.
                shutil.copytree(source / directory, self.root / directory)
                self.assertTrue(evidence(*expected)["matched"])
                self.write("new.py", "# different contents")
                self.assertFalse(evidence(*expected, code=1)["matched"])
                (self.root / "new.py").unlink()
                self.assertTrue(evidence(*expected)["matched"])
                self.verify(1)
                self.assertFalse(evidence(*expected, code=1)["matched"])
                self.verify()
                self.review()
                self.assertFalse(evidence(*expected, code=1)["matched"])
                self.assertNotEqual(evidence()["digest"], report["digest"])
                self.call("git", "config", "user.name", "Fixture")
                self.call("git", "config", "user.email", "fixture@example.invalid")
                self.commit()
                self.assertFalse(evidence(*expected, code=1)["matched"])
            finally:
                self.root = source

    def test_exact_evidence_and_newer_failures(self):
        self.verify(1)
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.assertEqual(self.closeout(1)["status"], "needs_closeout")
        self.verify()
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.review(task="TASK-OTHER")
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.review()
        self.assertEqual(self.closeout(0)["status"], "clean")
        self.assertEqual(self.dispatch()["stage"], "release")
        self.verify(1)
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.assertEqual(self.closeout(1)["status"], "needs_closeout")

    def test_candidate_changes_and_negative_review(self):
        self.verify()
        self.review()
        self.review(verdict="not_ready")
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.review(summary="Rechecked")
        self.assertEqual(self.dispatch()["stage"], "release")
        self.write("example.txt", "changed")
        self.assertEqual(self.dispatch()["action"], "verify_release")
        self.commit()
        self.assertEqual(self.dispatch()["action"], "verify_release")

    def test_helper_failures_block(self):
        for script, content in [(WG, "raise SystemExit(2)"), (WG, "print('{}')"), (MEM, "print('invalid')")]:
            p = self.root / script
            original = p.read_bytes()
            self.write(script, content)
            self.assertIn("HELPER_UNAVAILABLE", {x["id"] for x in self.closeout(1)["items"]})
            p.write_bytes(original)

    def test_linked_approval(self):
        self.task(status="ready")
        path = "docs/design/app.md"
        self.write(path, "---\ntype: design\ntitle: App\nstatus: draft\nx-sdlc-work: work:app\n---\n# App")
        self.assertTrue(self.dispatch()["human_gate"])
        self.assertEqual(json.loads(self.call(sys.executable, WG, "next", "--compact"))["recommended"], [])
        draft = (self.root / path).read_text()
        digest = json.loads(self.call(sys.executable, WG, "validate", "--compact"))["approval_digests"][path]
        approved = draft.replace("status: draft", f"status: stable\nverified:\n  - by: Owner\n    at: 2026-12-01\n    evidence: review:fixture\n    revision: {digest}")
        self.write(path, approved)
        self.assertEqual(self.dispatch()["action"], "dispatch_task")
        self.write(path, approved + " changed")
        self.assertTrue(self.dispatch()["human_gate"])
        self.write(path, draft.replace("work:app", "work:other"))
        self.assertEqual(self.dispatch()["action"], "dispatch_task")

    def test_phase_and_track_stop(self):
        self.task(2, "ready")
        self.verify()
        self.review()
        for arg in ("phase", "track"):
            result = self.dispatch("--" + arg, arg + "-1")
            self.assertEqual(result["action"], arg + "_complete")
            self.assertNotEqual(result["stage"], "release")

    def test_active_reservations_require_the_owner(self):
        self.task(status="ready")
        self.call(sys.executable, WG, "next", "--claim", "--owner", "first", "--compact")
        self.task(status="in_progress")
        self.call(sys.executable, WG, "release", "TASK-APP-1", code=2)
        self.call(sys.executable, WG, "release", "TASK-APP-1", "--owner", "other", code=1)
        self.assertEqual(self.dispatch("--owner", "other")["action"], "wait_on_claims")
        self.assertEqual(self.dispatch("--owner", "first")["action"], "continue_task")

    def test_delegation_checks_all_workers_and_preserves_prior_gates(self):
        self.task(status="in_progress")
        self.task(2, "in_progress", "qa/report.md")
        task = self.root / "docs/tasks/2.md"
        task.write_text(task.read_text().replace("type: task", "type: task\nx-sdlc-kind: qa"))
        entries = []
        for name in ("implementer", "verifier"):
            path = f"agents/{name}.md"
            content = (ROOT / path).read_bytes()
            self.write(path, content.decode("utf-8"))
            entries.append({"installed": path, "sha256": hashlib.sha256((self.root / path).read_bytes()).hexdigest()})
        self.write(".agents/ai-sdlc-install.json", json.dumps({"format": 2, "navigation": True, "files": entries}))
        config = self.root / "context/definition-of-done.md"
        config.write_text(config.read_text() + "\n- **Delivery tier:** S\n")
        self.commit()
        plan = self.dispatch("--delegate")
        self.assertEqual({t["agent_profile"] for t in plan["tasks"]}, {"implementer", "verifier"}, plan)
        (self.root / "agents/verifier.md").unlink()
        blocked = self.dispatch("--delegate")
        self.assertEqual(blocked["blockers"]["profiles"], ["verifier"])
        self.assertTrue(blocked["human_gate"])
        self.assertEqual(blocked["tasks"], [])
        self.assertEqual(self.dispatch("--delegate", "--phase", "absent")["action"], "scope_empty")

    def test_concurrent_claims(self):
        self.task(status="ready")
        self.task(2, "ready")
        claims = [subprocess.Popen([sys.executable, WG, "next", "--claim", "--owner", f"w{n}", "--task",
                                    f"TASK-APP-{n}", "--compact"], cwd=self.root, env=ENV,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in (1, 2)]
        outputs = [proc.communicate(timeout=20) for proc in claims]
        self.assertEqual(sorted(p.returncode for p in claims), [0, 1], outputs)
        self.assertEqual(self.dispatch()["action"], "wait_on_claims")
        self.task(3, "ready", "different.py")
        self.assertEqual(self.dispatch()["tasks"][0]["id"], "TASK-APP-3")


if __name__ == "__main__":
    unittest.main()
