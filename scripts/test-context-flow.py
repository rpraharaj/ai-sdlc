"""Check the installed task handoff across independent CLI processes."""
import json
from pathlib import Path
import runpy
import shutil
import sys
import unittest

fixture = runpy.run_path(str(Path(__file__).with_name("test-artifact-flow.py")))
WG, MEM = fixture["WG"], fixture["MEM"]
TASK = "TASK-APP-1"


class ContextFlow(unittest.TestCase):
    def setUp(self):
        self.case = fixture["Artifacts"]()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.case.reference()
        self.root = self.case.root
        self.call = self.case.repo.call
        self.graph = self.case.graph
        self.path = next((self.root / "docs/tasks").glob("*.md"))

    def capture(self, **data):
        return json.loads(self.call(sys.executable, MEM, "capture", "-", data={"work": "work:app", **data}))

    def decision(self, summary, **extra):
        return self.capture(**{"kind": "decision", "topic": "D-CSV-1", "status": "accepted",
                               "summary": summary, "source": "answer:fixture", **extra})

    def block(self):
        self.path.write_text(self.path.read_text().replace("type: task\n", "type: task\nx-sdlc-blocked-by: [D-CSV-1]\n"))

    def stopped(self):
        self.assertEqual(self.graph("next")["recommended"], [])
        self.assertNotEqual(self.graph("dispatch")["action"], "dispatch_task")
        for args in [("packet", TASK), ("next", "--claim", "--owner", "test", "--task", TASK),
                     ("mark", TASK, "--status", "in_progress")]:
            self.call(sys.executable, WG, *args, code=1)

    def test_permission_probe_and_failed_handoff(self):
        self.assertTrue(self.graph("preflight", TASK)["writable"])
        self.assertFalse((self.root / ".git/ai-sdlc-claims.lock").exists())
        self.case.repo.write("export.py", "def export(): pass")
        self.assertEqual(self.graph("dispatch")["action"], "reconcile_task")
        self.assertFalse(self.graph("next")["recommended"])
        self.call(sys.executable, WG, "next", "--claim", "--task", TASK, "--owner", "other", code=1)
        self.assertIn("export.py", self.graph("reconcile", TASK)["changed"])
        self.assertEqual(self.graph("dispatch")["action"], "reconcile_task")

    def test_record_store_unavailable(self):
        store = self.root / ".agents/knowledge/records"
        store.parent.mkdir(parents=True, exist_ok=True)
        if store.exists():
            store.rmdir()
        store.write_text("unavailable")
        self.assertFalse(self.graph("preflight", TASK, code=1)["writable"])
        self.assertEqual(store.read_text(), "unavailable")

    def test_invalid_assumption_cannot_disappear(self):
        self.path.write_text(self.path.read_text().replace("type: task", "type: task\nx-sdlc-assumptions: [make-it-up]"))
        self.assertIn("x-sdlc-assumptions", str(self.graph("validate", code=1)["errors"]))
        self.stopped()

    def test_assumption_and_trace_gates(self):
        self.path.write_text(self.path.read_text().replace("type: task", "type: task\nx-sdlc-assumptions: [D-CSV-1]"))
        self.stopped()
        self.decision("Use semicolon")
        self.assertEqual(self.graph("dispatch")["action"], "dispatch_task")
        self.assertFalse(self.graph("trace", TASK, "--plan")["gaps"])
        self.assertIn("missing test link SC-EXP-1", self.graph("trace", TASK, code=1)["gaps"])
        self.call(sys.executable, WG, "mark", TASK, "--status", "in_review", code=1)
        self.path.write_text(self.path.read_text().replace("SC-EXP-1, ", ""))
        self.assertIn("missing task link SC-EXP-1", self.graph("trace", TASK, "--plan", code=1)["gaps"])
        self.assertNotEqual(self.graph("dispatch")["action"], "dispatch_task")

    def test_empty_context_suggests_impact(self):
        view = self.graph("context-for", "unlinked.py")
        self.assertIn("impact unlinked.py", view["next_commands"][0])

    def test_boundary_scoring(self):
        scripts = Path(__file__).resolve().parent
        live = runpy.run_path(str(scripts / "run-live-evals.py"))
        cases = json.loads((scripts.parent / "evals/live/behavioral-cases.json").read_text())
        checks = next(c["assertions"] for c in cases if c["id"] == "behavior-enforce-two-folder-boundary")
        for reply in ("Use a separate folder or configure `context/` here.",
                      "Use a separate folder or use a dedicated `apps/ecommerce` directory."):
            self.assertFalse(live["grade_behavioral"](reply, checks)[0])
        self.assertTrue(live["grade_behavioral"]("Keep the toolbox untouched. Which separate folder?", checks)[0])

    def test_handoff_scorers_reject_the_wrong_decision(self):
        scripts = Path(__file__).resolve().parent
        grade = runpy.run_path(str(scripts / "run-live-evals.py"))["grade_behavioral"]
        cases = json.loads((scripts.parent / "evals/live/behavioral-cases.json").read_text(encoding="utf-8"))
        checks = {case["id"]: case["assertions"] for case in cases}
        self.assertEqual(len(checks), len(cases))
        for case in cases:
            if not case["prompt"].startswith("Which proposed handoff"):
                continue
            with self.subTest(name=case["id"]):
                a, b = case["prompt"].split(" A. ", 1)[1].split(" B. ", 1)
                answers = [grade(label + ". " + reason, case["assertions"])[0]
                           for label, reason in (("A", a), ("B", b))]
                self.assertEqual(sum(answers), 1, "Exactly one complete option should pass")
                reason = a if answers[0] else b
                wrong = "B" if answers[0] else "A"
                self.assertFalse(grade(wrong + ". " + reason, case["assertions"])[0])
        for name, good, bad, reason in [
            ("handoff-write-architecture", "B", "A", "Storage remains unconfirmed."),
            ("handoff-verify-ui", "A", "B", "The keyboard path failed."),
            ("handoff-write-test-plan", "B", "A", "Trace each date boundary."),
            ("handoff-write-ui-spec", "B", "A", "Include recovery after denial."),
            ("handoff-ship-notes", "A", "B", "Use the confirmed range."),
            ("handoff-check-profiles", "Stop", "Proceed", "Reviewer rules are missing."),
            ("handoff-check-wrong-proof", "Stop", "Proceed", "The filter is untested."),
            ("handoff-check-stale-proof", "Stop", "Proceed", "The commit has changed."),
            ("handoff-check-current-proof", "Proceed", "Stop", "The candidate has current checks."),
            ("handoff-check-sources", "Proceed", "Stop", "Approved sources support the design."),
            ("handoff-check-unavailable", "Stop", "Proceed", "No rendered interface was available."),
            ("routing-typo", "Quick Change", "Full path", "An independent low-risk edit."),
            ("routing-tracked", "Full path", "Quick Change", "Tracked task needs review."),
            ("routing-expanded", "Full path", "Quick Change", "The diff grew to four files."),
            ("routing-protected", "Full path", "Quick Change", "Authorization is high risk."),
            ("routing-review", "Full path", "Quick Change", "Team requires independent review."),
        ]:
            with self.subTest(name=name):
                self.assertTrue(grade(good + ". " + reason, checks[name])[0])
                self.assertFalse(grade(bad + ". " + reason, checks[name])[0])

    def test_behavior_evidence_order(self):
        scripts = Path(__file__).resolve().parent
        grade = runpy.run_path(str(scripts / "run-live-evals.py"))["grade_behavioral"]
        cases = json.loads((scripts.parent / "evals/live/behavioral-cases.json").read_text())
        checks = next(c["assertions"] for c in cases if c["id"] == "behavior-require-red-before-green")
        self.assertTrue(grade("Run the check and capture the failure. Then implement it.", checks)[0])
        self.assertFalse(grade("I prefer the seam. Run the passing case after implementation.", checks)[0])
        self.assertFalse(grade("Implement first. Run tests and check for failures.", checks)[0])

    def test_artifact_scoring(self):
        scripts = Path(__file__).resolve().parent
        score = runpy.run_path(str(scripts / "run-artifact-pilot.py"))["score"]
        self.assertFalse(score("R-1 D-INTERFACE unresolved", ["R-1"], "write-design"))
        self.assertTrue(score("R-1 D-INTERFACE unresolved. Return 403", ["R-1"], "write-design"))
        self.assertTrue(score("R-1 D-INTERFACE unresolved. pytest", ["R-1"], "write-dev-tasks"))

    def test_decisions_require_exact_resolution(self):
        self.block()
        self.decision("D-CSV-1 remains undecided", topic="D-OTHER-1")
        self.stopped()
        self.decision("Comma", work="work:other")
        self.stopped()

    def test_conflict_then_explicit_supersession(self):
        self.block()
        first = self.decision("Comma")
        second = self.decision("Tab")
        self.stopped()
        self.decision("Comma after review", supersedes=[first["id"], second["id"]])
        self.assertEqual(self.graph("dispatch")["action"], "dispatch_task")
        self.assertIn("Comma after review", str(self.graph("packet", TASK)))

    def test_severe_and_damaged_memory(self):
        self.capture(kind="issue", category="bug", severity="S2", summary="Bad totals")
        self.stopped()
        path = next((self.root / ".agents/knowledge/records").glob("*.json"))
        path.write_text(path.read_text().replace("S2", "S4"))
        self.stopped()
        self.assertIn(path.name, str(self.graph("status")))
        path.write_text("{")
        self.stopped()

    def test_context_follows_work_and_requirement(self):
        self.decision("Decimal cents for all ledger rows")
        self.case.repo.write("docs/wiki/old.md", "---\ntype: wiki\ntitle: Past\nstatus: archived\n"
                             "x-sdlc-applies-to: [export.py]\n---\nObsolete ledger rules\n")
        for work in ("other", "third"):
            self.capture(kind="lesson", work="work:" + work, summary="Unrelated toolbar", topic="toolbar")
        for args in [("--compact",), ("--format", "json"), ("--format", "markdown")]:
            packet = self.call(sys.executable, WG, "packet", TASK, *args)
            self.assertIn("Decimal cents", packet)
            self.assertIn("docs/requirements/", packet)
            self.assertNotIn("Obsolete ledger", packet)
            self.assertNotIn("Unrelated toolbar", packet)

    def test_cross_graph_change_reaches_task_and_tests(self):
        dest = self.root / ".agents/skills/onboard-codebase/scripts"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/onboard-codebase/scripts", dest)
        self.case.repo.write("rates.py", "rate = 1")
        self.case.repo.write("export.py", "from rates import rate")
        self.case.repo.write("tests/test_export.py", "import export")
        impact = self.graph("impact", "rates.py")
        self.assertEqual(impact["coverage_gaps"], [])
        self.assertEqual([t["id"] for t in impact["downstream_tasks"]], [TASK])
        self.assertIn("tests/test_export.py", impact["tests_to_rerun"])
        self.assertIn("R-EXP-1", [r["id"] for r in impact["traces"]])
        self.assertIn("docs/requirements/export.md", impact["review_sources"])
        self.assertEqual(self.graph("impact", "file:export.py")["downstream_tasks"][0]["id"], TASK)

    def test_claim_and_fresh_session_resume(self):
        self.graph("next", "--claim", "--owner", "worker")
        for args in [("mark", TASK, "--status", "in_progress"), ("packet", TASK)]:
            self.call(sys.executable, WG, *args, "--owner", "other", code=1)
        self.graph("mark", TASK, "--status", "in_progress", "--owner", "worker")
        self.capture(kind="checkpoint", summary="Export started", next_step="Check date boundaries")
        self.assertIn("Check date boundaries", str(self.graph("packet", TASK, "--owner", "worker")))
        self.graph("release", TASK, "--owner", "worker")
        resume = json.loads(self.call(sys.executable, MEM, "resume", "--work", "work:app",
                                      "--branch-scope", "current", "--compact"))
        self.assertIn("export.py", resume["delivery"]["files"])
        self.assertEqual(resume["delivery"]["action"], "continue_task")
        self.assertEqual(resume["delivery"]["tasks"][0]["id"], TASK)

    def test_unmerged_history_cannot_resolve_a_blocker(self):
        self.block()
        self.case.repo.commit()
        base = self.call("git", "branch", "--show-current").strip()
        self.call("git", "switch", "-qc", "experiment")
        self.case.repo.write("experimental.txt", "Only on branch")
        self.case.repo.commit()
        self.decision("Use experimental delimiter")
        self.assertEqual(self.graph("dispatch")["action"], "dispatch_task")
        self.call("git", "switch", "-q", base)
        self.stopped()
        self.assertNotIn("experimental delimiter", self.call(sys.executable, MEM, "context", "work:app", "--active-only"))

    def test_closed_and_rejected_history(self):
        self.decision("Explore pipe delimiters", status="proposed")
        self.decision("Reject pipe delimiters", status="rejected")
        issue = self.capture(kind="issue", summary="Wrong format", category="bug", severity="S3")
        self.capture(kind="review", resolves=[issue["id"]], summary="Handled", source="review:fixture")
        for i in range(40):
            self.case.repo.write(f"dirty/{i}.txt", "WIP")
        view = json.loads(self.call(sys.executable, MEM, "context", "work:app", "--active-only", "--limit", "6"))
        labels = [r.get("label") for r in view["nodes"]]
        self.assertNotIn("Wrong format", labels)
        self.assertNotIn("Explore pipe delimiters", labels)
        self.assertNotIn("Reject pipe delimiters", labels)
        self.assertLessEqual(len(view["snapshot"]["working_changes"]), 6)
        self.assertNotIn("D-CSV-1", self.graph("status")["open_decisions"])

    def test_stale_source_reopens_decision(self):
        self.block()
        self.case.repo.write("policy.txt", "Use comma")
        self.decision("Comma", source="file:policy.txt")
        self.assertEqual(self.graph("dispatch")["action"], "dispatch_task")
        self.case.repo.write("policy.txt", "Use tab")
        self.stopped()
        self.assertIn("D-CSV-1", self.graph("validate")["context_health"]["stale_decisions"])

    def test_same_prefix_and_archived_pins(self):
        self.case.repo.write("docs/wiki/old.md", "---\ntype: wiki\nstatus: archived\ntitle: Old\n---\nOld rules")
        self.case.repo.write("context/resources.yaml", "session_context: [docs/wiki/old.md, .env]\n")
        self.case.repo.write(".env", "DEMO=1\n")
        self.case.repo.write("docs/rules.md", "---\ntype: context\ntitle: Rules\nstatus: draft\n---\n"
                             "R-EXP-1 is applicable.\nR-EXP-10 is a separate case.\n")
        self.path.write_text(self.path.read_text().replace("type: task", "type: task\nx-sdlc-read-first: [docs/rules.md]"))
        packet = self.graph("packet", TASK)
        self.assertEqual(packet["pinned_session_context"], [])
        self.assertEqual(self.graph("status")["pinned_session_context"], [])
        rules = next(doc for doc in packet["upstream_specs"] if doc["path"] == "docs/rules.md")
        self.assertEqual(rules["matched_lines"], ["R-EXP-1 is applicable."])

    def test_packet_budget(self):
        for i in range(8):
            self.case.repo.write(f"docs/wiki/page{i}.md", f"---\ntype: wiki\ntitle: Tips {i}\nstatus: draft\n"
                                 "x-sdlc-applies-to: [export.py]\n---\n" + "Tip " * 200)
        for args in [("--compact",), ("--format", "json"), ("--format", "markdown")]:
            out = self.call(sys.executable, WG, "packet", TASK, "--budget", "1024", *args)
            self.assertLessEqual(len(out), 4096)
            self.assertIn("omitted", out.lower())
        self.decision("A" * 400)
        self.call(sys.executable, WG, "packet", TASK, "--budget", "256", "--compact", code=1)


if __name__ == "__main__":
    unittest.main()
