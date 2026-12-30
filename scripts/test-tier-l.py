#!/usr/bin/env python3
"""Tier L delivery profile: PRD acceptance coverage, coverage categories, strict closeout, and generated indexes."""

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

DOD = """---
type: context
title: "Definition of done"
description: "Fixture."
status: draft
---

# Definition of done

## Delivery profile

- **Delivery tier:** {tier}
"""

PRD = """---
type: prd
title: "PRD-ATT: Attendance"
description: "Fixture PRD."
status: draft
x-sdlc-id: "PRD-ATT"
---

# PRD: Attendance

## Test scenarios and acceptance criteria

| TS | Goal | Category | Scenario | Priority |
| --- | --- | --- | --- | --- |
| TS-01 | G-1 | POS | Teacher marks a register | Must |

| AC | Yes/no criterion | Proven by |
| --- | --- | --- |
| AC-01 | A register is saved | TS-01 |
| AC-02 | Unassigned teachers get 403 | TS-01 |
| AC-03 | Corrections are audited | TS-01 |
"""

FEATURE = """---
type: requirements
title: "FEAT-ATT-01: Registers"
description: "Fixture feature."
status: draft
sources:
  - path: docs/prd/attendance.md
---

# Requirements: Registers

## Functional requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-ATT-001 | WHEN a teacher submits marks, THE SYSTEM SHALL save them | Must | AC-01 | 201 | unassigned |
| R-ATT-002 | IF the teacher is unassigned, THE SYSTEM SHALL return 403 | Must | {ac2} | 403 | unassigned |

## Tiered risk coverage checklist

| Tier | Category | Scenarios (`SC-`) | N/A reason (required if empty) |
| --- | --- | --- | --- |
| Core | `POS` (happy path) | SC-ATT-01 | |
| Core | `NEG/ERR` (invalid input, errors, failures) | SC-ATT-02 | |
| Core | `EDGE` (boundaries, empty, limits) | {edge} | |
| Core | `PERM/ABUSE` (authz, tenant isolation, abuse) | SC-ATT-02 | |
| Core | `DATA/STATE` (transitions, persistence, idempotency) | | n/a — single-step save, no state machine |
| Core | `COMPAT` (backward/forward compatibility, migrations) | | n/a — new table, nothing to migrate |
| Extended | `CONC` (races, locking, retries) | | n/a |
| Extended | `PRIV` (PII, masking, consent, retention) | | n/a |

## Testable scenarios (Given / When / Then)

```gherkin
@SC-ATT-01 @R-ATT-001 @POS
Scenario: Teacher marks a register
  Given a teacher assigned to a class
  When they submit marks
  Then the register is saved

@SC-ATT-02 @R-ATT-002 @PERM
Scenario: Unassigned teacher is refused
  Given a teacher not assigned
  When they submit marks
  Then they get 403
```
"""

BATCH = """---
type: task-batch
title: "Registers"
description: "Fixture batch."
status: draft
x-sdlc-work: "work:attendance"
---

# Dev tasks: Registers

## Task 1 — Save register

- **Id:** `TASK-ATT-01`
- **Kind:** dev
- **Track:** backend
- **Priority:** high
- **Status:** {status}
- **Depends on:** none
- **Traces to:** R-ATT-001, R-ATT-002, SC-ATT-01, SC-ATT-02
- **Evidence:** {evidence}

## Task 2 — Feature QA

- **Id:** `TASK-ATT-QA`
- **Kind:** qa
- **Track:** qa
- **Priority:** high
- **Status:** {status}
- **Depends on:** `TASK-ATT-01`
- **Traces to:** R-ATT-001, R-ATT-002
- **Evidence:** {evidence}
"""

TESTS = "def test_r_att_001_saves():\n    \"\"\"[R-ATT-001] [SC-ATT-01]\"\"\"\n\n\ndef test_r_att_002_refuses():\n    \"\"\"[R-ATT-002] [SC-ATT-02]\"\"\"\n"


class TierLTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "product"
        self.root.mkdir()
        for skill in ("project-memory", "pack-doctor"):
            shutil.copytree(ROOT / "skills" / skill / "scripts", self.root / ".agents/skills" / skill / "scripts",
                            ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Tier Test")
        self.git("config", "user.email", "tier@example.invalid")
        (self.root / "README.md").write_text("# Product\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "init")
        self.sha = self.git("rev-parse", "--short", "HEAD")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_cmd(self, *args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run([*args], cwd=self.root, input=input_text, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, env=ENV)

    def git(self, *args: str) -> str:
        res = self.run_cmd("git", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def helper_json(self, script: str, *args: str) -> dict:
        res = self.run_cmd(sys.executable, script, *args)
        try:
            return json.loads(res.stdout)
        except json.JSONDecodeError:
            self.fail(f"{script} {args} did not return JSON: {res.stdout}{res.stderr}")

    def build(self, tier: str | None, *, status: str = "done", ac2: str = "AC-02", edge: str = "") -> None:
        if tier is not None:
            self.write("context/definition-of-done.md", DOD.format(tier=tier))
        self.write("docs/prd/attendance.md", PRD)
        self.write("docs/requirements/registers.md", FEATURE.format(ac2=ac2, edge=edge))
        evidence = f"{self.sha}: register tests 2/2 pass" if status == "done" else ""
        self.write("docs/tasks/registers.md", BATCH.format(status=status, evidence=evidence))
        self.write("tests/test_registers.py", TESTS)
        self.git("add", ".")
        self.git("commit", "-qm", "slice")
        self.verify()

    def verify(self):
        # The label-only test stubs intentionally provide no mapped behavioral evidence.
        result = self.run_cmd(sys.executable, MEMORY, "test", "--work", "work:attendance", "--case", "test:repo",
                              "--label", "Verification", "--environment", "local", "--", sys.executable, "-c",
                              "import runpy; [f() for k,f in runpy.run_path('tests/test_registers.py').items() if k.startswith('test_')]")
        self.assertEqual(result.returncode, 0, result.stderr)
        res = self.run_cmd(sys.executable, MEMORY, "capture", "-", input_text=json.dumps(
            {"kind": "review", "work": "work:attendance", "summary": "Ready", "verdict": "ready",
             "source": "review:fixture", "tasks": ["TASK-ATT-01", "TASK-ATT-QA"]}))
        self.assertEqual(res.returncode, 0, res.stderr)

    def closeout(self) -> dict:
        return self.helper_json(DOCTOR, "closeout", "--compact")

    def test_tier_l_closeout_requires_approval_and_traceability(self) -> None:
        self.build("L")
        report = self.closeout()
        self.assertEqual({i["id"] for i in report["items"]},
                         {"PRD_AC_NOT_COVERED", "COVERAGE_CATEGORY_GAPS", "SPEC_STATUS_DRIFT", "APPROVAL_REQUIRED", "ARTIFACT_GAPS", "NO_READY_EVIDENCE"}, report)
        cov = self.helper_json(WORK_GRAPH, "coverage", "--compact")
        self.assertEqual(cov["prd_acceptance"]["uncovered"], ["PRD-ATT.AC-03"])
        self.assertEqual([g["category"] for g in cov["category_gaps"]], ["EDGE"])

    def test_tier_m_reports_the_same_gaps_as_notes_only(self) -> None:
        self.build("M")
        report = self.closeout()
        self.assertEqual([i["id"] for i in report["items"]], ["ARTIFACT_GAPS", "APPROVAL_REQUIRED", "NO_READY_EVIDENCE"], report)
        self.assertTrue({"PRD_AC_NOT_COVERED", "COVERAGE_CATEGORY_GAPS", "SPEC_STATUS_DRIFT"}
                        <= {n["id"] for n in report["notes"]}, report)

    def test_unset_tier_behaves_like_today_and_doctor_suggests_a_tier(self) -> None:
        self.build(None)
        self.assertEqual([i["id"] for i in self.closeout()["items"]], ["APPROVAL_REQUIRED"])
        self.write("docs/prd/fees.md", PRD.replace("PRD-ATT", "PRD-FEE").replace("Attendance", "Fees"))
        self.write("src/app.py", "print('app')\n")
        check = self.helper_json(DOCTOR, "check", "--compact")
        self.assertIn("TIER_NOT_SET", [n["id"] for n in check.get("notes", [])], check)

    def test_gaps_only_warn_before_the_enforcement_point(self) -> None:
        self.build("L", status="draft")
        report = self.closeout()
        ids = {i["id"] for i in report["items"]}
        self.assertNotIn("PRD_AC_NOT_COVERED", ids, report)
        self.assertNotIn("COVERAGE_CATEGORY_GAPS", ids, report)
        self.assertTrue({"PRD_AC_NOT_COVERED", "COVERAGE_CATEGORY_GAPS"} <= {n["id"] for n in report["notes"]}, report)
        val = self.helper_json(WORK_GRAPH, "validate", "--json")
        self.assertTrue(any("AC-03" in w for w in val["warnings"]), val["warnings"])

    def test_closing_trace_gaps_still_requires_the_full_tier_l_artifact_set(self) -> None:
        self.build("L", edge="SC-ATT-02")
        text = (self.root / "docs/requirements/registers.md").read_text(encoding="utf-8")
        self.write("docs/requirements/registers.md", text.replace("| AC-02 |", "| AC-02, PRD-ATT.AC-03 |"))
        for rel in ("docs/prd/attendance.md", "docs/requirements/registers.md"):
            body = (self.root / rel).read_text(encoding="utf-8").replace(
                "status: draft", 'status: stable\nverified:\n  - by: "owner"\n    at: "2026-12-06"\n    evidence: "review"', 1)
            digest = self.helper_json(WORK_GRAPH, "validate", "--compact")["approval_digests"][rel]
            self.write(rel, body.replace("    evidence:", f"    revision: {digest}\n    evidence:"))
        self.git("add", ".")
        self.git("commit", "-qm", "close gaps")
        self.verify()
        report = self.closeout()
        self.assertEqual([i["id"] for i in report["items"]], ["ARTIFACT_GAPS", "NO_READY_EVIDENCE"], report)
        self.assertEqual(self.helper_json(WORK_GRAPH, "coverage", "--compact")["prd_acceptance"]["uncovered"], [])

    def test_unscoped_acceptance_references_are_not_counted_in_a_multi_prd_repo(self) -> None:
        self.build("M")
        self.write("docs/prd/fees.md", PRD.replace("PRD-ATT", "PRD-FEE").replace("Attendance", "Fees"))
        text = (self.root / "docs/requirements/registers.md").read_text(encoding="utf-8")
        self.write("docs/requirements/registers.md", text.replace("sources:\n  - path: docs/prd/attendance.md\n", ""))
        cov = self.helper_json(WORK_GRAPH, "coverage", "--compact")["prd_acceptance"]
        self.assertIn("PRD-ATT.AC-01", cov["uncovered"])
        self.assertIn("AC-01", cov["unscoped"])

    def test_tier_l_warns_when_a_feature_has_no_qa_task(self) -> None:
        self.build("L")
        text = (self.root / "docs/tasks/registers.md").read_text(encoding="utf-8")
        self.write("docs/tasks/registers.md", text.split("## Task 2")[0])
        val = self.helper_json(WORK_GRAPH, "validate", "--json")
        self.assertTrue(any("no QA or gate task" in w for w in val["warnings"]), val["warnings"])
        self.write("context/definition-of-done.md", DOD.format(tier="M"))
        val = self.helper_json(WORK_GRAPH, "validate", "--json")
        self.assertFalse(any("no QA or gate task" in w for w in val["warnings"]), val["warnings"])

    def test_prd_acceptance_covered_line_and_header_row_count_as_traces(self) -> None:
        self.build("M")
        text = (self.root / "docs/requirements/registers.md").read_text(encoding="utf-8")
        self.write("docs/requirements/registers.md", text.replace(
            "# Requirements: Registers\n", "# Requirements: Registers\n\n- **PRD acceptance covered:** AC-03\n"))
        self.assertEqual(self.helper_json(WORK_GRAPH, "coverage", "--compact")["prd_acceptance"]["uncovered"], [])
        self.write("docs/requirements/registers.md", text.replace(
            "# Requirements: Registers\n", "# Requirements: Registers\n\n| | |\n|---|---|\n| **PRD ACs covered** | AC-03 |\n"))
        self.assertEqual(self.helper_json(WORK_GRAPH, "coverage", "--compact")["prd_acceptance"]["uncovered"], [])

    def test_index_doc_is_generated_between_markers_and_idempotent(self) -> None:
        self.build("M")
        self.write("docs/index.md", "---\ntype: index\ntitle: \"Index\"\ndescription: \"Fixture.\"\nstatus: draft\n---\n\n# Index\n")
        first = self.run_cmd(sys.executable, WORK_GRAPH, "index", "--doc", "docs/index.md")
        self.assertEqual(first.returncode, 0, first.stderr)
        text = (self.root / "docs/index.md").read_text(encoding="utf-8")
        self.assertIn("<!-- ai-sdlc:index:start -->", text)
        self.assertIn("docs/prd/attendance.md", text)
        self.assertIn("2/3", text)
        self.run_cmd(sys.executable, WORK_GRAPH, "index", "--doc", "docs/index.md")
        self.assertEqual(text, (self.root / "docs/index.md").read_text(encoding="utf-8"))
        self.assertEqual(self.helper_json(WORK_GRAPH, "validate", "--json")["errors"], [])


if __name__ == "__main__":
    unittest.main()
