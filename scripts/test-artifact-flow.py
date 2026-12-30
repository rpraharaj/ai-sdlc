"""Artifact policy through the installed public commands in isolated Git repositories."""
import json
from pathlib import Path
import runpy
import sys
import unittest

support = runpy.run_path(str(Path(__file__).with_name("test-delivery-gates.py")))
WG, DOC, MEM = (support[key] for key in ("WG", "DOC", "MEM"))
FIX = Path(__file__).resolve().parents[1] / "evals/fixtures/reference"


class Artifacts(unittest.TestCase):
    def setUp(self):
        self.repo = support["DeliveryGates"]()
        self.repo.setUp()
        self.addCleanup(self.repo.doCleanups)
        self.root = self.repo.root
        self.repo.task(status="ready")
        path = self.root / "context/definition-of-done.md"
        path.write_text(path.read_text().replace("type: context", "type: context\n"
                        "x-sdlc-profile: [new, cli, stateless, public, single, standalone, ordinary, local, solo]") +
                        "\n- **Delivery tier:** M\n")
        self.profile = path

    def graph(self, *args, code=0):
        return json.loads(self.repo.call(sys.executable, WG, *args, "--compact", code=code))

    def test_reference_exports_and_candidate_proof(self):
        self.reference()
        # Run an executable reference slice only inside the disposable product checkout.
        self.repo.write("export.py", """import csv

def export(rows, stream, allowed, book, first, last):
    if not allowed:
        raise PermissionError("journal-read required")
    writer = csv.writer(stream)
    writer.writerow(["book", "day"])
    for name, day, posted in rows:
        if posted and name == book and first <= day <= last:
            writer.writerow([name, day])
""")
        self.repo.write("tests/test_export.py", r'''import unittest
from io import BytesIO, StringIO, TextIOWrapper
from export import export

class Ledger(unittest.TestCase):
    def test_active(self):
        "R-EXP-1 SC-EXP-1 TC-EXP-1 includes both boundary days and filters by book and posted status."
        out = StringIO()
        export(iter([("A", 1, True), ("A", 2, True), ("A", 3, True), ("B", 2, True), ("A", 3, False), ("A", 4, True),
                     ("A", 5, True)]), out, True, "A", 2, 4)
        self.assertEqual(out.getvalue(), "book,day\r\nA,2\r\nA,3\r\nA,4\r\n")

    def test_portable_bytes(self):
        raw = BytesIO()
        out = TextIOWrapper(raw, encoding="utf-8", newline="")
        export([("Å", 3, True)], out, True, "Å", 2, 4)
        out.flush()
        self.assertEqual(raw.getvalue(), b"book,day\r\n\xc3\x85,3\r\n")

    def test_empty(self):
        "R-EXP-2 SC-EXP-2 TC-EXP-2 retains the heading."
        out = StringIO()
        export([], out, True, "A", 2, 4)
        self.assertEqual(out.getvalue(), "book,day\r\n")

    def test_denied(self):
        "R-EXP-3 SC-EXP-3 TC-EXP-3 denies access before writing."
        out = StringIO()
        with self.assertRaises(PermissionError):
            export([], out, False, "A", 2, 4)
        self.assertEqual(out.getvalue(), "")
''')
        self.repo.call(sys.executable, "-m", "unittest", "discover", "-s", "tests")
        file = self.root / "export.py"
        original = file.read_text()
        file.write_text(original.replace("first <= day <= last", "day in (first, last)"))
        self.repo.call(sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", code=1)
        file.write_text(original)
        self.repo.call(sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests")
        self.assertEqual(self.graph("trace", "TASK-APP-1")["gaps"], [])
        marked = self.graph("mark", "TASK-APP-1", "--status", "in_review")
        self.assertEqual(marked["handoff"]["task"], "TASK-APP-1")
        self.assertEqual(len(marked["handoff"]["proof_targets"]), 10)
        self.repo.review(verdict="approved")
        self.graph("mark", "TASK-APP-1", "--status", "done", "--evidence", "Fixture export suite 4/4")
        self.repo.commit()
        self.repo.verify()
        self.repo.review()
        self.assertIn("missing_proof", self.graph("artifacts")["verification"])
        self.assertNotEqual(self.repo.dispatch()["stage"], "release")
        targets = self.graph("artifacts")["proof_targets"]["TASK-APP-1"]
        self.assertEqual(len(targets), 10)
        args = [v for ref in targets + ["release:regression"] for v in ("--covers", ref)]
        self.repo.call(sys.executable, MEM, "test", "--work", "work:app", "--case", "test:repo",
                       "--label", "Export regression", "--environment", "fixture", *args,
                       "--evidence", "review:fixture-walkthrough", "--", sys.executable, "-m", "unittest",
                       "discover", "-s", "tests")
        self.repo.review(summary="Reviewed all three export outcomes")
        view = self.graph("coverage")
        self.assertEqual(view["verified"], 9)
        self.assertEqual(self.repo.closeout(0)["items"], [])
        self.assertEqual(self.repo.dispatch()["stage"], "release")

    def test_fresh_junit_mapping(self):
        self.repo.write(".gitignore", ".agents/cache/\n")
        self.repo.commit()
        folder = self.root / ".agents/cache"
        folder.mkdir(exist_ok=True)
        def attempt(name, entry, code):
            filename = ".agents/cache/" + name + ".xml"
            script = f"from pathlib import Path; Path({filename!r}).write_text({entry!r})"
            self.repo.call(sys.executable, MEM, "test", "--work", "work:app", "--case", "test:repo",
                           "--label", "Report", "--environment", "fixture", "--junit", filename,
                           "--covers", "req:docs/example.md#R-1", "--", sys.executable, "-c", script, code=code)
        attempt("ok", '<testsuite><testcase name="R-1"/></testsuite>', 0)
        attempt("unrelated", '<testsuite><testcase name="R-10"/></testsuite>', 2)
        attempt("skipped", '<testsuite><testcase name="R-1"><skipped/></testcase></testsuite>', 2)

    def reference(self):
        (self.root / "docs/tasks/1.md").unlink()
        self.profile.write_text(self.profile.read_text().replace("public", "roles"))
        for path in FIX.rglob("*.md"):
            self.repo.write(path.relative_to(FIX), path.read_text())
        self.repo.write(".gitignore", ".agents/cache/\n__pycache__/\n")
        digests = self.graph("validate", "--strict-okf")["approval_digests"]
        for path, digest in digests.items():
            dst = self.root / path
            dst.write_text(dst.read_text().replace("status: draft", "status: stable").replace("verified: []",
                           "verified:\n  - by: Fixture\n    at: 2026-12-01\n    evidence: review:synthetic\n"
                           f"    revision: {digest}"))
        self.repo.commit()

    def test_reference_and_resumption(self):
        self.reference()
        before = self.graph("artifacts", "--release", "--strict")
        self.assertEqual(before["blockers"], [])
        self.assertEqual(self.repo.dispatch()["action"], "dispatch_task")
        self.assertEqual(self.graph("next")["recommended"][0]["id"], "TASK-APP-1")
        for path in FIX.rglob("*.md"):
            if "tasks" in path.parts:
                continue
            dst = self.root / path.relative_to(FIX)
            saved = dst.read_text()
            dst.unlink()
            self.assertTrue(self.graph("artifacts", "--release", "--strict", code=1)["blockers"])
            self.repo.write(dst, saved)
        self.assertEqual(self.graph("artifacts", "--release")["rows"], before["rows"])
        self.graph("coverage", "--doc", "docs/requirements/export.md")
        self.assertEqual(self.graph("artifacts", "--strict")["blockers"], [])
        prd = self.root / "docs/prd/export.md"
        prd.write_text(prd.read_text().replace("other formats", "PDF files"))
        self.assertFalse(self.graph("next")["recommended"])
        rows = self.graph("artifacts")["rows"]
        self.assertTrue(any(r["role"] == "requirements" and r["state"] == "stale" for r in rows))

    def test_tier_summary_matches_resolved_build_and_release_needs(self):
        workflow = (FIX.parents[2] / "workflows/idea-to-production.md").read_text(encoding="utf-8")
        summary = next(line.lower() for line in workflow.splitlines() if line.startswith("| **Tier M"))
        for label in ("architecture", "nonfunctional requirements", "test strategy", "test plan"):
            self.assertIn(label, summary)
        def missing(*flags):
            return {r["role"] for r in self.graph("artifacts", *flags)["blockers"]}
        base = {"discovery", "prd", "requirements", "architecture", "design", "nfr", "test-strategy", "test-plan"}
        self.assertTrue(base <= missing())
        self.assertTrue({"release-notes", "rollback"} <= missing("--release") - missing())
        original = self.profile.read_text()
        self.profile.write_text(original.replace("tier:** M", "tier:** L"))
        self.assertTrue(base | {"monitoring", "runbook"} <= missing("--release"))
        self.profile.write_text(original.replace("tier:** M", "tier:** S"))
        self.assertFalse(base & missing())

    def test_scope_change_and_capability_audit(self):
        self.reference()
        (self.root / ".agents/ai-sdlc").mkdir()
        self.profile.write_text(self.profile.read_text().replace("cli,", "web,").replace("stateless", "database"))
        report = self.graph("artifacts")
        self.assertTrue({"design-system", "ui-spec", "data-model"} <= {x["role"] for x in report["blockers"]})
        self.assertIn("write-ui-spec", report["missing_skills"])
        self.assertTrue(self.repo.dispatch()["human_gate"])

    def test_scores_cannot_override_incomplete_content(self):
        self.reference()
        path = self.root / "docs/prd/export.md"
        path.write_text(path.read_text().split("---\n\n", 1)[0] + "---\n\n# Empty\n")
        ratings = {k: 4 for k in self.graph("artifacts")["weights"]}
        report = self.graph("artifacts", "--ratings", json.dumps(ratings), "--strict", code=1)
        self.assertEqual(report["review"]["score"], 100)
        self.assertIn("incomplete", {row["state"] for row in report["blockers"]})

    def test_task_does_not_replace_prerequisites(self):
        for tier in ("M", "L"):
            self.profile.write_text(self.profile.read_text().replace("tier:** M", "tier:** " + tier))
            d = self.repo.dispatch()
            self.assertNotEqual(d["action"], "dispatch_task")
            self.assertEqual(self.graph("next")["recommended"], [])
            self.assertEqual(self.graph("status")["recommended_next_action"], d["summary"])
            resume = json.loads(self.repo.call(sys.executable, MEM, "resume", "--compact"))
            self.assertEqual(resume["delivery"]["summary"], d["summary"])
            for args in [("mark", "TASK-APP-1", "--status", "in_progress"),
                         ("packet", "TASK-APP-1"), ("next", "--claim", "--task", "TASK-APP-1", "--owner", "one")]:
                self.repo.call(sys.executable, WG, *args, "--compact", code=1)

    def test_tier_l_adds_governance_and_followup(self):
        self.reference()
        self.profile.write_text(self.profile.read_text().replace("tier:** M", "tier:** L"))
        report = self.graph("artifacts", "--release")
        self.assertTrue({"qa", "monitoring", "runbook"} <= {r["role"] for r in report["blockers"]})
        self.assertTrue(any(r["role"] == "post-release" and r["state"] == "pending" for r in report["rows"]))

    def test_incomplete_trace_and_late_database_change(self):
        self.reference()
        path = self.root / "docs/tasks/export.md"
        path.write_text(path.read_text().replace("R-EXP-2, ", "").replace("TC-EXP-1", "TC-999")
                        .replace("export.py,", "migrations/new.sql,"))
        roles = {r["role"] for r in self.graph("artifacts")["blockers"]}
        self.assertTrue({"data-model", "migration", "planning", "TASK-APP-1"} <= roles, roles)

    def test_optional_deferral_cannot_override_applicability(self):
        self.reference()
        self.profile.write_text(self.profile.read_text().replace("type: context", "type: context\n"
            "x-sdlc-exceptions:\n  - role: data-model\n    state: deferred\n    reason: local input\n"
            "    by: Fixture\n    evidence: review:fixture\n    revisit: storage changes"))
        self.assertIn("deferred", {r["state"] for r in self.graph("artifacts")["rows"]})
        self.profile.write_text(self.profile.read_text().replace("stateless", "database"))
        self.assertIn("data-model", {r["role"] for r in self.graph("artifacts")["blockers"]})

    def test_missing_context_after_setup(self):
        self.profile.unlink()
        self.assertEqual(self.repo.dispatch()["recommended_skill"], "setup-context")

    def test_ready_verdict_cannot_substitute_for_artifacts(self):
        self.repo.task()
        self.repo.commit()
        self.repo.verify()
        self.repo.review()
        self.assertNotEqual(self.repo.dispatch()["stage"], "release")
        self.assertIn("ARTIFACT_GAPS", {x["id"] for x in self.repo.closeout(1)["items"]})

    def test_no_comment_only_coverage(self):
        self.repo.write("docs/requirements/r.md", "---\ntype: requirements\ntitle: Exports\nstatus: draft\n---\n"
                        "| R-1 | allow export | Must | AC-01 | file downloaded | owner |\n")
        self.repo.write("tests/test_empty.py", "# R-1\n")
        self.assertIn("R-1", self.graph("coverage", "--strict", code=1)["must_untested"])

    def test_case_identifiers(self):
        path = self.root / "docs/tasks/1.md"
        body = path.read_text() + "\n### Tiered coverage checklist\n| Core | POS | TC-01 | |\n\n" \
               "### Test cases\n| TC-01 | POS | unit | cart | add | item | R-1 |\n"
        path.write_text(body)
        self.assertNotIn("POS", {x["category"] for x in self.graph("coverage")["category_gaps"]})
        path.write_text(body.replace("TC-01 | |", "SC-999 | |"))
        self.assertIn("POS", {x["category"] for x in self.graph("coverage")["category_gaps"]})

    def test_generated_coverage_preserves_approval(self):
        path = "docs/requirements/r.md"
        self.repo.write(path, "---\ntype: requirements\ntitle: Example\nstatus: draft\n---\n# Export\n")
        def digest():
            return self.graph("validate")["approval_digests"][path]
        before = digest()
        self.graph("coverage", "--doc", path)
        self.assertEqual(before, digest())
        self.repo.write(path, (self.root / path).read_text().replace("# Export", "# Archive"))
        self.assertNotEqual(before, digest())


if __name__ == "__main__":
    unittest.main()
