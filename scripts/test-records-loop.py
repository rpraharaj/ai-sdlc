#!/usr/bin/env python3
"""Records-to-task gate regression: blockers, severe bugs, decisions, and severe closures reach work_graph and closeout."""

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
MEMORY = ".agents/skills/project-memory/scripts/memory.py"
WORK_GRAPH = ".agents/skills/project-memory/scripts/work_graph.py"
DOCTOR = ".agents/skills/pack-doctor/scripts/doctor.py"

ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
}

BATCH = """---
type: task-batch
title: "Registers R1"
description: "Fixture batch for records-to-task gates."
status: draft
x-sdlc-id: "BATCH-ATT-R1"
x-sdlc-work: "work:attendance"
---

# Dev tasks: Registers R1

## Open decisions

{decisions}

## Task 1 — Save register

- **Id:** `TASK-ATT-01`
- **Kind:** dev
- **Track:** backend
- **Priority:** high
- **Status:** {status_a}
- **Depends on:** none
- **Traces to:** R-ATT-001
- **Evidence:** {evidence_a}

## Task 2 — Corrections

- **Id:** `TASK-ATT-02`
- **Kind:** dev
- **Track:** backend
- **Priority:** medium
- **Status:** ready
- **Depends on:** none
- **Blocked by:** D-ATT-1
- **Traces to:** R-ATT-001
- **Evidence:**

## Task 3 — Export

- **Id:** `TASK-ATT-03`
- **Kind:** dev
- **Track:** web
- **Priority:** low
- **Status:** ready
- **Depends on:** none
- **Traces to:** R-ATT-001
- **Evidence:**

## Task 4 — Audit trail

- **Id:** `TASK-ATT-04`
- **Kind:** dev
- **Track:** backend
- **Priority:** low
- **Status:** done
- **Depends on:** none
- **Traces to:** R-ATT-001
- **Evidence:** {sha}: audit tests 3/3 pass
"""

OPEN_TABLE = "| ID | Decision | Blocks | Status |\n| --- | --- | --- | --- |\n| D-ATT-1 | Correction window | TASK-ATT-02 | open |"
NO_TABLE = "n/a — tracked in project memory"


class RecordsLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "product"
        self.root.mkdir()
        for skill in ("project-memory", "pack-doctor"):
            shutil.copytree(ROOT / "skills" / skill / "scripts", self.root / ".agents/skills" / skill / "scripts",
                            ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Records Test")
        self.git("config", "user.email", "records@example.invalid")
        (self.root / "README.md").write_text("# Product\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "init")
        self.sha = self.git("rev-parse", "--short", "HEAD")
        self.write_batch()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_cmd(self, *args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run([*args], cwd=self.root, input=input_text, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, env=ENV)

    def git(self, *args: str) -> str:
        res = self.run_cmd("git", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def write_batch(self, decisions: str = OPEN_TABLE, status_a: str = "ready", evidence_a: str = "") -> None:
        path = self.root / "docs/tasks/registers.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(BATCH.format(decisions=decisions, status_a=status_a, evidence_a=evidence_a, sha=self.sha),
                        encoding="utf-8")

    def capture(self, ok: bool = True, **data: object) -> dict:
        res = self.run_cmd(sys.executable, MEMORY, "capture", "-", input_text=json.dumps(data))
        if not ok:
            self.assertNotEqual(res.returncode, 0, f"capture unexpectedly succeeded: {data}")
            return {"stderr": res.stderr}
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def helper_json(self, script: str, *args: str, expect: int | None = 0) -> dict:
        res = self.run_cmd(sys.executable, script, *args)
        if expect is not None:
            self.assertEqual(res.returncode, expect, res.stdout + res.stderr)
        return json.loads(res.stdout)

    def validate(self, *extra: str) -> dict:
        return self.helper_json(WORK_GRAPH, "validate", "--json", *extra, expect=None)

    def ready_ids(self) -> list[str]:
        return [t["id"] for t in self.helper_json(WORK_GRAPH, "next", "--compact")["ready"]]

    # 8a-1: task reference matching
    def test_blocker_on_task_reference_holds_that_task_in_next(self) -> None:
        self.assertIn("TASK-ATT-03", self.ready_ids())
        blocker = self.capture(work="work:attendance", kind="issue", category="blocker",
                               summary="Export format waits on finance.", blocks=["task:TASK-ATT-03"])
        self.assertNotIn("TASK-ATT-03", self.ready_ids())
        self.assertIn("TASK-ATT-01", self.ready_ids())
        self.capture(work="work:attendance", kind="review", summary="Finance confirmed CSV.",
                     resolves=[blocker["id"]])
        self.assertIn("TASK-ATT-03", self.ready_ids())

    def test_severe_bug_on_one_task_blocks_only_that_task_from_done(self) -> None:
        self.write_batch(status_a="done", evidence_a=f"{self.sha}: register tests 4/4 pass")
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S1",
                           summary="Register saved for the wrong class when two classes share a room.")
        errors = self.validate()["errors"]
        self.assertTrue(any("TASK-ATT-01" in e and "S1/S2" in e for e in errors), errors)
        self.assertFalse(any("TASK-ATT-04" in e for e in errors), errors)
        packet = self.run_cmd(sys.executable, WORK_GRAPH, "packet", "TASK-ATT-01", "--compact")
        self.assertEqual(packet.returncode, 1)
        self.assertIn("S1/S2", packet.stderr)
        self.capture(work="task:TASK-ATT-01", kind="fix", status="verified", summary="Scope register by class id.",
                     fix_commit=self.sha, regression_test="test:registers#shared-room", resolves=[bug["id"]])
        self.assertEqual(self.validate()["errors"], [])

    def test_work_wide_severe_bug_keeps_blocking_every_task_in_the_batch(self) -> None:
        self.capture(work="work:attendance", kind="issue", category="bug", severity="S2",
                     summary="Absent marks double-count on refresh.")
        errors = self.validate()["errors"]
        self.assertTrue(any("TASK-ATT-04" in e for e in errors), errors)

    # 8a-2: decisions
    def test_accepted_or_rejected_decision_closes_earlier_proposals(self) -> None:
        proposal = self.capture(work="work:attendance", kind="decision", topic="csv-lib", status="proposed",
                                summary="Use the stdlib csv module.")
        rival = self.capture(work="work:attendance", kind="decision", topic="export-format", status="proposed",
                             summary="Export as XLSX.")
        accepted = self.capture(work="work:attendance", kind="decision", topic="csv-lib", status="accepted",
                                source="doc:review#csv", summary="Use the stdlib csv module.")
        rejected = self.capture(work="work:attendance", kind="decision", topic="export-format", status="rejected",
                                summary="XLSX rejected; CSV only.")
        log = self.helper_json(MEMORY, "log", "--kind", "decisions", "--open-only", "--compact")
        self.assertEqual([e["id"] for e in log["entries"]], [accepted["id"]])
        self.assertNotIn(rejected["id"], [e["id"] for e in log["entries"]])
        again = self.capture(work="work:attendance", kind="decision", topic="csv-lib", status="accepted",
                             source="doc:review#csv-recheck", summary="Use the stdlib csv module.")
        brief = self.helper_json(MEMORY, "resume", "--compact")
        self.assertEqual(brief["open_decisions"], [])
        self.assertEqual([d["id"] for d in brief["active_decisions"]], [again["id"]])
        states = {e["id"]: e["state"] for e in self.helper_json(MEMORY, "log", "--kind", "decisions", "--compact")["entries"]}
        self.assertEqual(states[proposal["id"]], "closed")
        self.assertEqual(states[rival["id"]], "closed")
        self.assertEqual(states[rejected["id"]], "rejected")
        compact = self.helper_json(MEMORY, "compact", "--before", "2999-01-01", "--compact")
        self.assertIn(proposal["id"], compact["candidate_ids"])
        self.assertNotIn(accepted["id"], compact["candidate_ids"])

    def test_newer_proposal_reopens_an_accepted_decision(self) -> None:
        self.write_batch(decisions=NO_TABLE)
        self.capture(work="work:attendance", kind="decision", topic="D-ATT-1", status="accepted",
                     source="doc:review#window", summary="Correction window is 24 hours.")
        self.assertIn("TASK-ATT-02", self.ready_ids())
        reopen = self.capture(work="work:attendance", kind="decision", topic="D-ATT-1", status="proposed",
                              summary="Reopen: schools ask for end of day instead.")
        brief = self.helper_json(MEMORY, "resume", "--compact")
        self.assertEqual([d["id"] for d in brief["open_decisions"]], [reopen["id"]])
        blocked = self.helper_json(WORK_GRAPH, "next", "--compact").get("blocked_by_open_decisions") or []
        self.assertEqual(blocked, [{"task": "TASK-ATT-02", "decisions": ["D-ATT-1"]}])

    def test_accepted_decision_topic_resolves_spec_decision_and_flags_table_drift(self) -> None:
        self.assertNotIn("TASK-ATT-02", self.ready_ids())
        self.capture(work="work:attendance", kind="decision", topic="D-ATT-1", status="accepted",
                     source="doc:review#window", summary="Correction window is 24 hours.")
        self.assertIn("TASK-ATT-02", self.ready_ids())
        val = self.validate()
        self.assertTrue(any("D-ATT-1" in w and "still open" in w for w in val["warnings"]), val["warnings"])
        self.assertEqual(val["errors"], [])
        strict = self.validate("--strict")
        self.assertTrue(any("D-ATT-1" in e for e in strict["errors"]), strict["errors"])
        closeout = self.helper_json(DOCTOR, "closeout", "--compact", expect=None)
        self.assertIn("DECISION_SPEC_DRIFT", [n["id"] for n in closeout.get("notes", [])])

    # 8a-3: severe closures need a labelled reason
    def test_unlabelled_review_closing_a_severe_bug_warns_and_fails_strict(self) -> None:
        self.write_batch(status_a="done", evidence_a=f"{self.sha}: register tests 4/4 pass")
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S1",
                           summary="Marks lost when the network drops mid-save.")
        self.capture(work="task:TASK-ATT-01", kind="review", summary="Looks fine now.", resolves=[bug["id"]])
        val = self.validate()
        self.assertEqual(val["errors"], [])
        self.assertTrue(any("without a resolution" in w for w in val["warnings"]), val["warnings"])
        strict = self.validate("--strict")
        self.assertTrue(any("TASK-ATT-01" in e and "S1/S2" in e for e in strict["errors"]), strict["errors"])
        closeout = self.helper_json(DOCTOR, "closeout", "--compact", expect=None)
        self.assertIn("SEVERE_CLOSURE_UNLABELLED", [n["id"] for n in closeout.get("notes", [])])
        rejected = self.capture(ok=False, work="task:TASK-ATT-01", kind="review", summary="Will not fix.",
                                resolves=[bug["id"]], resolution="wont_fix")
        self.assertIn("source", rejected["stderr"])
        self.capture(ok=False, work="task:TASK-ATT-01", kind="review", summary="Bad label.",
                     resolves=[bug["id"]], resolution="fixed", source="doc:triage#1")
        self.capture(work="task:TASK-ATT-01", kind="review", summary="Owner accepts the risk for R1.",
                     resolves=[bug["id"]], resolution="accepted_risk", source="doc:decision-rights#r1-waiver")
        self.assertEqual(self.validate("--strict")["errors"], [])


class RecordDetailTests(RecordsLoopTests):
    """8b: richer records — detail fields, verify inheritance, reopen, readable handles, risk/doc_gap categories."""

    # Run only the tests defined on this class, not the inherited gate tests a second time.
    test_blocker_on_task_reference_holds_that_task_in_next = None
    test_severe_bug_on_one_task_blocks_only_that_task_from_done = None
    test_work_wide_severe_bug_keeps_blocking_every_task_in_the_batch = None
    test_accepted_or_rejected_decision_closes_earlier_proposals = None
    test_newer_proposal_reopens_an_accepted_decision = None
    test_accepted_decision_topic_resolves_spec_decision_and_flags_table_drift = None
    test_unlabelled_review_closing_a_severe_bug_warns_and_fails_strict = None

    def entries(self, kind: str = "all") -> dict[str, dict]:
        log = self.helper_json(MEMORY, "log", "--kind", kind, "--limit", "200", "--compact")
        return {e["id"]: e for e in log["entries"]}

    def test_bug_detail_fields_round_trip_and_are_guarded(self) -> None:
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S2",
                           summary="Register save returns 500 for a class with no students.",
                           repro="POST /registers for class 7C (empty roster)", expected="201 with an empty register",
                           actual="500 NullPointerException", environment="local, seed school Oakridge",
                           root_cause="roster lookup assumes at least one student")
        entry = self.entries("bugs")[bug["id"]]
        for field in ("repro", "expected", "actual", "environment", "root_cause"):
            self.assertTrue(entry.get(field), field)
        md = self.run_cmd(sys.executable, MEMORY, "log", "--kind", "bugs", "--format", "markdown").stdout
        self.assertIn("500 NullPointerException", md)
        self.assertIn(entry["handle"], md)
        pii = self.capture(ok=False, work="task:TASK-ATT-01", kind="issue", category="bug", summary="x",
                           repro="Ask alice@example.com for the roster")
        self.assertIn("repro", pii["stderr"])
        self.capture(ok=False, work="task:TASK-ATT-01", kind="issue", category="bug", summary="x", actual="y" * 1001)

    def test_decision_detail_fields_round_trip(self) -> None:
        dec = self.capture(work="work:attendance", kind="decision", topic="D-ATT-1", status="accepted",
                           source="doc:review#window", summary="Correction window is 24 hours.",
                           question="How long may a teacher correct a mark?", options=["24 hours", "end of day"],
                           reason="Matches the attendance policy of the pilot schools.", decided_by="product owner")
        entry = self.entries("decisions")[dec["id"]]
        self.assertEqual(entry["options"], ["24 hours", "end of day"])
        self.assertEqual(entry["decided_by"], "product owner")
        self.assertTrue(entry["handle"].startswith("DEC-"))
        self.capture(ok=False, work="work:attendance", kind="decision", topic="t", status="proposed",
                     summary="x", options=["only one"])

    def test_verified_fix_inherits_commit_and_test_from_the_earlier_fixed_record(self) -> None:
        self.write_batch(status_a="done", evidence_a=f"{self.sha}: register tests 4/4 pass")
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S1",
                           summary="Marks lost on retry.")
        orphan = self.capture(ok=False, work="task:TASK-ATT-01", kind="fix", status="verified",
                              summary="QA verified.", resolves=[bug["id"]])
        self.assertIn("fixed", orphan["stderr"])
        self.capture(work="task:TASK-ATT-01", kind="fix", status="fixed", summary="Make save idempotent.",
                     fix_commit=self.sha, regression_test="test:registers#retry", resolves=[bug["id"]])
        self.assertTrue(any("S1/S2" in e for e in self.validate()["errors"]))
        verified = self.capture(work="task:TASK-ATT-01", kind="fix", status="verified",
                                summary="QA verified on a fresh run.", resolves=[bug["id"]])
        self.assertEqual(verified["data"]["fix_commit"], self.sha)
        self.assertEqual(verified["data"]["regression_test"], "test:registers#retry")
        self.assertEqual(self.validate()["errors"], [])

    def test_reopen_inherits_severity_and_marks_the_old_issue_reopened(self) -> None:
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S2",
                           summary="Late marks counted as absent.")
        handle = self.entries("bugs")[bug["id"]]["handle"]
        self.capture(ok=False, work="task:TASK-ATT-01", kind="issue", summary="Reopen too early.", reopens=[handle])
        self.capture(work="task:TASK-ATT-01", kind="fix", status="verified", summary="Respect the late cutoff.",
                     fix_commit=self.sha, regression_test="test:registers#late", resolves=[handle])
        again = self.capture(work="task:TASK-ATT-01", kind="issue", summary="Late marks wrong again after DST.",
                             reopens=[handle])
        self.assertEqual(again["data"]["severity"], "S2")
        self.assertEqual(again["data"]["category"], "bug")
        self.assertEqual(again["data"]["reopens"], [bug["id"]])
        states = {i: e["state"] for i, e in self.entries("issues").items()}
        self.assertEqual(states[bug["id"]], "reopened")
        self.assertEqual(states[again["id"]], "open")
        decision = self.capture(work="work:attendance", kind="decision", topic="x", status="proposed", summary="d")
        self.capture(ok=False, work="work:attendance", kind="issue", summary="bad", reopens=[decision["id"]])

    def test_handles_and_hash_prefixes_resolve_everywhere_ids_are_accepted(self) -> None:
        bug = self.capture(work="task:TASK-ATT-01", kind="issue", category="bug", severity="S3", summary="Typo.")
        handle = self.entries("bugs")[bug["id"]]["handle"]
        self.assertRegex(handle, r"^BUG-[0-9a-f]{8,}$")
        prefix = "event:" + bug["id"][6:16]
        review = self.capture(work="task:TASK-ATT-01", kind="review", summary="Duplicate of the copy bug.",
                              resolves=[prefix], resolution="duplicate", source="doc:triage#copy")
        self.assertEqual(review["data"]["resolves"], [bug["id"]])
        unknown = self.capture(ok=False, work="task:TASK-ATT-01", kind="review", summary="x",
                               resolves=["BUG-00000000"])
        self.assertIn("BUG-00000000", unknown["stderr"])
        ctx = self.helper_json(MEMORY, "context", handle, "--compact")
        self.assertIn(bug["id"], [n["id"] for n in ctx["nodes"]])

    def test_risk_and_doc_gap_are_not_bugs_but_explicit_blocks_still_hold_tasks(self) -> None:
        self.write_batch(status_a="done", evidence_a=f"{self.sha}: register tests 4/4 pass")
        risk = self.capture(work="task:TASK-ATT-01", kind="issue", category="risk", severity="S1",
                            summary="Pilot school may switch MIS vendor mid-term.")
        gap = self.capture(work="work:attendance", kind="issue", category="doc_gap",
                           summary="Export columns not specified.", blocks=["task:TASK-ATT-03"])
        brief = self.helper_json(MEMORY, "resume", "--compact")
        self.assertNotIn(risk["id"], [b["id"] for b in brief["open_bugs"]])
        self.assertIn(risk["id"], [i["id"] for i in brief["open_issues"]])
        self.assertEqual(self.validate()["errors"], [])
        self.assertNotIn("TASK-ATT-03", self.ready_ids())
        self.assertTrue(self.entries("issues")[gap["id"]]["handle"].startswith("ISS-"))

if __name__ == "__main__":
    unittest.main()
