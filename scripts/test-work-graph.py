#!/usr/bin/env python3
"""Unit tests for skills/project-memory/scripts/work_graph.py (OKF validator + task DAG)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WG = ROOT / "skills/project-memory/scripts/work_graph.py"


def run_wg(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(WG), *args, "--root", str(repo)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def capture(repo, summary, **data):
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    out = subprocess.run([sys.executable, str(WG.with_name("memory.py")), "capture", "-"],
                         input=json.dumps({"work": "work:fixture", "summary": summary, **data}),
                         cwd=repo, text=True, capture_output=True, check=True, timeout=15)
    return repo / ".agents/knowledge/records" / (json.loads(out.stdout)["id"][6:] + ".json")


def sign(repo, rel):
    path = repo / rel
    digest = json.loads(run_wg(repo, "validate", "--compact").stdout)["approval_digests"][rel]
    content = path.read_text(encoding="utf-8").replace("status: draft", "status: stable")
    if "verified:" not in content:
        content = content.replace("status: stable", 'status: stable\nverified:\n  - by: "owner"\n    at: "2026-12-01"')
    if "    evidence:" not in content:
        content = content.replace("    at:", "    evidence: review:fixture\n    at:")
    write(path, content.replace("    at:", f"    revision: {digest}\n    at:"))


class WorkGraphTests(unittest.TestCase):
    def build_valid_bundle(self, repo: Path) -> None:
        write(repo / "docs/requirements/checkout.md", """---
type: requirements
title: "Checkout requirements"
description: "Testable checkout behavior."
status: stable
stale_after: "2027-06-01"
verified:
  - by: "owner"
    at: "2026-11-01"
    evidence: "PR #12"
x-sdlc-id: "REQ-CHK-01"
x-sdlc-work: "work:chk-1"
---

# Checkout requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | Compute cart total | Must | G-1 | returns sum | owner |
| R-2 | Reject negative qty | Must | G-1 | returns 400 | owner |

```gherkin
@SC-01 @R-1 @POS
Scenario: Compute total
  Given two items
  When totaled
  Then exact sum is returned
```
""")
        write(repo / "docs/tasks/TASK-CHK-01.md", """---
type: task
title: "Cart total API"
description: "Implement cart total calculation."
status: stable
verified:
  - by: "owner"
    at: "2026-11-02"
x-sdlc-id: "TASK-CHK-01"
x-sdlc-work: "work:chk-1"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-task-status: "done"
x-sdlc-depends-on: []
x-sdlc-covers: [R-1, SC-01]
x-sdlc-files-to-touch: [src/cart.py]
x-sdlc-evidence: ["commit:abcdef1", "pytest: pass"]
---

# TASK-CHK-01 — Cart total API
""")
        write(repo / "docs/tasks/TASK-CHK-02.md", """---
type: task
title: "Reject negative quantities"
description: "Validate cart quantities."
status: draft
x-sdlc-id: "TASK-CHK-02"
x-sdlc-work: "work:chk-1"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-task-status: "in_progress"
x-sdlc-depends-on: [TASK-CHK-01]
x-sdlc-covers: [R-2]
x-sdlc-files-to-touch: [src/cart.py]
x-sdlc-evidence: []
---

# TASK-CHK-02 — Reject negative quantities
""")
        write(repo / "docs/tasks/TASK-CHK-03.md", """---
type: task
title: "Web cart summary"
description: "Display cart summary in UI."
status: draft
x-sdlc-id: "TASK-CHK-03"
x-sdlc-work: "work:chk-1"
x-sdlc-kind: "dev"
x-sdlc-track: "web"
x-sdlc-task-status: "ready"
x-sdlc-depends-on: [TASK-CHK-01]
x-sdlc-covers: [SC-01]
x-sdlc-files-to-touch: [web/cart.tsx]
x-sdlc-evidence: []
---

# TASK-CHK-03 — Web cart summary
""")
        write(repo / "docs/tasks/TASK-CHK-04.md", """---
type: task
title: "Conflicting cart helper"
description: "Touches same file as in-progress backend task."
status: draft
x-sdlc-id: "TASK-CHK-04"
x-sdlc-work: "work:chk-1"
x-sdlc-kind: "dev"
x-sdlc-track: "data"
x-sdlc-task-status: "ready"
x-sdlc-depends-on: [TASK-CHK-01]
x-sdlc-covers: []
x-sdlc-files-to-touch: [src/cart.py]
x-sdlc-evidence: []
---

# TASK-CHK-04 — Conflicting cart helper
""")

    def test_validate_next_coverage_impact_and_view(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.build_valid_bundle(repo)
            sign(repo, "docs/requirements/checkout.md")

            val = run_wg(repo, "validate", "--today", "2026-12-01", "--json")
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            vdata = json.loads(val.stdout)
            self.assertEqual(vdata["errors"], [])
            self.assertEqual(vdata["tasks_checked"], 4)

            # Expired stale_after warns
            stale = run_wg(repo, "validate", "--today", "2028-01-01", "--json")
            self.assertEqual(stale.returncode, 0)
            self.assertEqual(len(json.loads(stale.stdout)["stale_docs"]), 1)

            # next: TASK-CHK-03 is parallel_safe (web, disjoint file), TASK-CHK-04 overlaps src/cart.py
            nxt = run_wg(repo, "next", "--json")
            self.assertEqual(nxt.returncode, 0, nxt.stderr)
            ndata = json.loads(nxt.stdout)
            rec_ids = [item["id"] for item in ndata["recommended"]]
            self.assertEqual(rec_ids, ["TASK-CHK-03"])
            by_id = {item["id"]: item for item in ndata["ready"]}
            self.assertFalse(by_id["TASK-CHK-04"]["parallel_safe"])
            self.assertIn("TASK-CHK-02", by_id["TASK-CHK-04"]["file_overlaps_with_in_flight"])

            # coverage
            cov = json.loads(run_wg(repo, "coverage", "--json").stdout)
            self.assertEqual(cov["total_items"], 3)  # R-1, R-2, SC-01
            self.assertEqual(cov["covered"], 3)
            self.assertEqual(cov["verified"], 0)
            self.assertEqual(cov["completed"], 2)  # R-1 and SC-01 on done TASK-CHK-01

            # impact
            imp = json.loads(run_wg(repo, "impact", "TASK-CHK-01", "--json").stdout)
            ds = {t["id"] for t in imp["downstream_tasks"]}
            self.assertEqual(ds, {"TASK-CHK-01", "TASK-CHK-02", "TASK-CHK-03", "TASK-CHK-04"})

            # view mermaid
            view = run_wg(repo, "view", "--format", "mermaid")
            self.assertEqual(view.returncode, 0)
            self.assertIn("flowchart LR", view.stdout)
            self.assertIn("TASK_CHK_01 --> TASK_CHK_03", view.stdout)

    def test_anti_shortcut_rejects_unverified_stable_placeholders_cycles_and_evidence_less_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            # 1. stable doc with no verified + TBD placeholder
            write(repo / "docs/prd/bad.md", """---
type: prd
title: "Bad PRD"
status: stable
verified: []
---

# Bad PRD

Owner: TBD
""")
            # 2. done task without evidence + cyclic tasks
            write(repo / "docs/tasks/T1.md", """---
type: task
title: "T1"
status: draft
x-sdlc-id: "T1"
x-sdlc-task-status: "done"
x-sdlc-depends-on: [T2]
x-sdlc-evidence: []
---
# T1
""")
            write(repo / "docs/tasks/T2.md", """---
type: task
title: "T2"
status: draft
x-sdlc-id: "T2"
x-sdlc-task-status: "ready"
x-sdlc-depends-on: [T1]
x-sdlc-evidence: []
---
# T2
""")
            res = run_wg(repo, "validate", "--json")
            self.assertEqual(res.returncode, 1)
            errs = "\n".join(json.loads(res.stdout)["errors"])
            self.assertIn("requires at least one human 'verified'", errs)
            self.assertIn("unfilled placeholder", errs)
            self.assertIn("without x-sdlc-evidence", errs)
            self.assertIn("cycle detected", errs)

    def test_strict_okf_skips_readme_and_checks_sources_and_transitive_impact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": subprocess.os.environ.get("PATH", "")}
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.invalid"], capture_output=True, check=True, env=env)

            # context/README.md has no OKF frontmatter and must not fail --strict-okf
            write(repo / "context/README.md", "# Program context\n")
            write(repo / "docs/prd/billing.md", """---
type: prd
title: "Billing PRD"
description: "Billing scope."
status: draft
x-sdlc-id: "PRD-BILL-01"
---
# Billing PRD
""")
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "v1 prd"], capture_output=True, check=True, env=env)
            v1_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env).stdout.strip()

            write(repo / "docs/requirements/billing.md", f"""---
type: requirements
title: "Billing Reqs"
description: "Reqs from PRD."
status: draft
sources:
  - path: "docs/prd/billing.md"
    revision: "{v1_sha[:10]}"
x-sdlc-id: "REQ-BILL-01"
---
# Billing Reqs
| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-10 | Charge invoice | Must | G-1 | returns 200 | owner |
""")
            write(repo / "docs/design/billing.md", """---
type: design
title: "Billing Design"
description: "Design from Reqs."
status: draft
sources:
  - path: "docs/requirements/billing.md"
    revision: "unknown"
x-sdlc-id: "DES-BILL-01"
---
# Billing Design
""")
            write(repo / "docs/tasks/TASK-BILL-01.md", """---
type: task
title: "Charge endpoint"
description: "Implement charge."
status: draft
sources:
  - path: "docs/design/billing.md"
    revision: "unknown"
x-sdlc-id: "TASK-BILL-01"
x-sdlc-task-status: "ready"
x-sdlc-covers: [R-10]
---
# TASK-BILL-01
""")
            # Clean --strict-okf pass (skipping context/README.md)
            val = run_wg(repo, "validate", "--strict-okf", "--json")
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            self.assertEqual(json.loads(val.stdout)["stale_sources"], [])

            # Multi-hop transitive impact from PRD-BILL-01 reaches requirements, design, and task!
            imp = json.loads(run_wg(repo, "impact", "PRD-BILL-01", "--json").stdout)
            self.assertEqual(
                set(imp["matched_docs"]),
                {"docs/prd/billing.md", "docs/requirements/billing.md", "docs/design/billing.md", "docs/tasks/TASK-BILL-01.md"},
            )
            self.assertEqual([t["id"] for t in imp["downstream_tasks"]], ["TASK-BILL-01"])

            # Mutating upstream PRD flags stale_sources warning
            write(repo / "docs/prd/billing.md", """---
type: prd
title: "Billing PRD v2"
description: "Updated scope."
status: draft
x-sdlc-id: "PRD-BILL-01"
---
# Billing PRD v2
""")
            subprocess.run(["git", "-C", str(repo), "add", "docs/prd/billing.md"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "v2 prd"], capture_output=True, check=True, env=env)
            val2 = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(len(val2["stale_sources"]), 1)
            self.assertEqual(val2["stale_sources"][0]["source"], "docs/prd/billing.md")

            # Missing source path fails validation
            write(repo / "docs/design/broken.md", """---
type: design
title: "Broken Design"
status: draft
sources:
  - path: "docs/prd/does-not-exist.md"
    revision: "unknown"
---
# Broken
""")
            val3 = run_wg(repo, "validate", "--json")
            self.assertEqual(val3.returncode, 1)
            self.assertIn("missing source path docs/prd/does-not-exist.md", "\n".join(json.loads(val3.stdout)["errors"]))

    def test_wiki_type_and_uncommitted_source_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": subprocess.os.environ.get("PATH", "")}
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.invalid"], capture_output=True, check=True, env=env)

            write(repo / "src/refunds.py", "REFUND_DAYS = 30\n")
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "initial refunds"], capture_output=True, check=True, env=env)
            rev = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env).stdout.strip()

            write(repo / "docs/wiki/capabilities/billing.md", f"""---
type: wiki
title: "Capability: Billing"
status: draft
sources:
  - path: "src/refunds.py"
    revision: "{rev[:10]}"
---
# Billing
""")
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "add billing wiki"], capture_output=True, check=True, env=env)

            # Clean before code edit
            clean = json.loads(run_wg(repo, "validate", "--strict-okf", "--json").stdout)
            self.assertEqual(clean["errors"], [])
            self.assertEqual(clean["stale_sources"], [])

            # Editing src/refunds.py in working tree immediately flags billing wiki as stale!
            write(repo / "src/refunds.py", "REFUND_DAYS = 14\n")
            dirty = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(len(dirty["stale_sources"]), 1)
            self.assertEqual(dirty["stale_sources"][0]["doc"], "docs/wiki/capabilities/billing.md")
            self.assertEqual(dirty["stale_sources"][0]["current_revision"], "working-tree")

            # Updating billing.md in the same uncommitted working tree clears the working-tree warning
            write(repo / "docs/wiki/capabilities/billing.md", f"""---
type: wiki
title: "Capability: Billing"
status: draft
sources:
  - path: "src/refunds.py"
    revision: "{rev[:10]}"
---
# Billing (14-day refund window)
""")
            synced = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(synced["stale_sources"], [])

    def test_many_docs_without_frontmatter_collapse_into_one_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for index in range(3):
                write(repo / f"docs/legacy/doc-{index:02}.md", "# Legacy document\n")
            few = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(len(few["warnings"]), 3)
            self.assertIn("docs/legacy/doc-00.md: missing OKF YAML frontmatter", few["warnings"][0])

            for index in range(3, 40):
                write(repo / f"docs/legacy/doc-{index:02}.md", "# Legacy document\n")
            res = run_wg(repo, "validate", "--compact")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            many = json.loads(res.stdout)
            self.assertEqual(many["docs_without_frontmatter"], 40)
            self.assertEqual(len(many["warnings"]), 1)
            self.assertIn("40 docs have no OKF YAML frontmatter", many["warnings"][0])
            self.assertIn("docs/legacy/doc-04.md, and 35 more", many["warnings"][0])
            self.assertNotIn("doc-05.md", many["warnings"][0])

            strict = run_wg(repo, "validate", "--strict-okf", "--json")
            self.assertEqual(strict.returncode, 1)
            self.assertEqual(len(json.loads(strict.stdout)["errors"]), 40)

    def test_external_design_md_is_tolerated_without_blocking_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "DESIGN.md", """---
version: alpha
name: External-Design-System
colors:
  primary: "#0f766e"
  canvas: "#faf9f5"
typography:
  body:
    fontFamily: Inter
    fontSize: 16px
spacing:
  md: 16px
---

# External Design System

Clean visual language.
""")
            res = run_wg(repo, "validate", "--json")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            self.assertEqual(report["errors"], [])
            self.assertTrue(any("external DESIGN.md" in w for w in report["warnings"]))

            strict = run_wg(repo, "validate", "--strict-okf", "--json")
            self.assertEqual(strict.returncode, 1)
            self.assertTrue(any("external DESIGN.md" in e for e in json.loads(strict.stdout)["errors"]))

    def test_next_ranks_by_priority_and_unblocks_and_flags_oversized_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/tasks/A.md", """---
type: task
title: "Low leaf"
status: draft
x-sdlc-id: "TASK-A"
x-sdlc-priority: "low"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/a.py]
---
# A
""")
            write(repo / "docs/tasks/B.md", """---
type: task
title: "Medium leaf"
status: draft
x-sdlc-id: "TASK-B"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/b.py]
---
# B
""")
            write(repo / "docs/tasks/C.md", """---
type: task
title: "Medium bottleneck"
status: draft
x-sdlc-id: "TASK-C"
x-sdlc-priority: "medium"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/c1.py, src/c2.py, src/c3.py, src/c4.py, src/c5.py, src/c6.py]
---
# C
""")
            write(repo / "docs/tasks/D.md", """---
type: task
title: "High priority"
status: draft
x-sdlc-id: "TASK-D"
x-sdlc-priority: "high"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/d.py]
---
# D
""")
            write(repo / "docs/tasks/E.md", """---
type: task
title: "Downstream 1"
status: draft
x-sdlc-id: "TASK-E"
x-sdlc-task-status: "ready"
x-sdlc-depends-on: [TASK-C]
---
# E
""")
            write(repo / "docs/tasks/F.md", """---
type: task
title: "Downstream 2"
status: draft
x-sdlc-id: "TASK-F"
x-sdlc-task-status: "ready"
x-sdlc-depends-on: [TASK-C]
---
# F
""")
            res = run_wg(repo, "next", "--compact")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            ready = json.loads(res.stdout)["ready"]
            self.assertEqual([item["id"] for item in ready], ["TASK-D", "TASK-C", "TASK-B", "TASK-A"])
            by_id = {item["id"]: item for item in ready}
            self.assertEqual(by_id["TASK-C"]["unblocks_count"], 2)
            self.assertTrue(by_id["TASK-C"]["split_recommended"])
            self.assertFalse(by_id["TASK-D"]["split_recommended"])

            # Invalid priority must fail validation.
            write(repo / "docs/tasks/BAD.md", """---
type: task
title: "Bad priority"
status: draft
x-sdlc-id: "TASK-BAD"
x-sdlc-priority: "urgent"
x-sdlc-task-status: "ready"
---
# BAD
""")
            val = run_wg(repo, "validate", "--json")
            self.assertEqual(val.returncode, 1)
            self.assertTrue(any("invalid x-sdlc-priority" in e for e in json.loads(val.stdout)["errors"]))

    def test_analyze_catches_orphans_duplicates_ambiguity_and_goal_backward_gaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "src/router.py", "def mount():\n    return []\n")
            write(repo / "src/billing.py", "def charge():\n    raise NotImplementedError('wip')\n")
            write(repo / "src/ok_shortcut.py", "def fast_path():\n    raise NotImplementedError('shortcut: 100 rps, revisit Q3')\n")
            write(repo / "docs/requirements/req-a.md", """---
type: requirements
title: "Req A"
status: draft
---
## Functional requirements
| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | THE SYSTEM SHALL respond gracefully and fast | Must | G-1 | works | pm |
""")
            write(repo / "docs/requirements/req-b.md", """---
type: requirements
title: "Req B"
status: draft
---
## Functional requirements
| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | Duplicate ID | Must | G-1 | yes | pm |
""")
            write(repo / "docs/tasks/orphan.md", """---
type: task
title: "Orphan task"
status: draft
x-sdlc-id: "TASK-ORPHAN"
x-sdlc-kind: "dev"
x-sdlc-task-status: "ready"
---
# Orphan
""")
            write(repo / "docs/tasks/done_unwired.md", """---
type: task
title: "Done but unwired"
status: draft
sources:
  - path: "docs/requirements/req-a.md"
    revision: "unknown"
x-sdlc-id: "TASK-UNWIRED"
x-sdlc-task-status: "done"
x-sdlc-covers: [R-1]
x-sdlc-files-to-touch: [src/billing.py, src/ok_shortcut.py, src/missing_file.py]
x-sdlc-key-links: ["src/router.py -> src/billing.py"]
x-sdlc-evidence: ["abc1234"]
---
# Unwired
""")
            res = run_wg(repo, "analyze", "--compact")
            self.assertEqual(res.returncode, 1)
            data = json.loads(res.stdout)
            self.assertFalse(data["summary"]["healthy"])
            self.assertEqual([d["id"] for d in data["duplicate_ids"]], ["R-1"])
            self.assertEqual([o["id"] for o in data["orphan_tasks"]], ["TASK-ORPHAN"])
            self.assertTrue(any(w["term"].lower() in {"gracefully", "fast"} for w in data["ambiguity_warnings"]))
            self.assertTrue(any(a["path"] == "src/missing_file.py" for a in data["goal_backward"]["missing_artifacts"]))
            self.assertTrue(any("does not import or reference" in b["reason"] for b in data["goal_backward"]["broken_key_links"]))
            stub_paths = {s["path"] for s in data["goal_backward"]["stub_markers"]}
            self.assertIn("src/billing.py", stub_paths)
            self.assertNotIn("src/ok_shortcut.py", stub_paths)

    def test_context_for_globs_solutions_and_fresh_context_packet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "src/payments/charge.py", "def charge(cents: int):\n    return cents\n")
            write(repo / "docs/engineering/payments-guide.md", """---
type: guidelines
title: "Payments Guide"
status: draft
x-sdlc-applies-to: ["src/payments/**"]
---
# Payments Guide
Always use integer minor units.
""")
            write(repo / "docs/solutions/retry-idempotency.md", """---
type: solution
title: "Solution: Duplicate payment on retry"
status: draft
x-sdlc-applies-to: ["src/payments/**"]
---
## Prevention rule
Always pass an Idempotency-Key header.
""")
            write(repo / "docs/requirements/pay.md", """---
type: requirements
title: "Payments Req"
status: draft
---
## Functional requirements
| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-PAY-1 | WHEN charging a card, THE SYSTEM SHALL send Idempotency-Key | Must | G-1 | header present | pm |
""")
            write(repo / "docs/tasks/t1.md", """---
type: task
title: "Implement charge"
status: draft
sources:
  - path: "docs/requirements/pay.md"
    revision: "unknown"
x-sdlc-id: "TASK-PAY-1"
x-sdlc-task-status: "ready"
x-sdlc-covers: [R-PAY-1]
x-sdlc-files-to-touch: [src/payments/charge.py]
---
# TASK-PAY-1
Charge cards safely.
""")
            ctx = json.loads(run_wg(repo, "context-for", "src/payments/charge.py", "--compact").stdout)
            self.assertEqual([d["path"] for d in ctx["docs"]], ["docs/engineering/payments-guide.md", "docs/tasks/t1.md"])
            self.assertEqual([s["path"] for s in ctx["solutions"]], ["docs/solutions/retry-idempotency.md"])

            self.assertNotEqual(run_wg(repo, "packet", "TASK-PAY-1").returncode, 0)
            sign(repo, "docs/requirements/pay.md")
            pkt_md = run_wg(repo, "packet", "TASK-PAY-1", "--budget", "1024")
            self.assertEqual(pkt_md.returncode, 0, pkt_md.stderr)
            self.assertIn("# Fresh-Context Task Packet: TASK-PAY-1", pkt_md.stdout)
            self.assertIn("R-PAY-1", pkt_md.stdout)
            self.assertIn("Payments Guide", pkt_md.stdout)
            self.assertIn("Idempotency-Key header", pkt_md.stdout)

            pkt_json = json.loads(run_wg(repo, "packet", "TASK-PAY-1", "--format", "json", "--compact").stdout)
            self.assertEqual(pkt_json["task"]["id"], "TASK-PAY-1")
            self.assertEqual(len(pkt_json["matching_solutions"]), 1)

    def test_delta_updates_claims_release_and_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/wiki/capabilities/auth.md", """---
type: wiki
title: "Auth capability"
status: draft
---
# Auth
""")
            write(repo / "docs/tasks/t1.md", """---
type: task
title: "Add 2FA delta"
status: archived
x-sdlc-id: "TASK-AUTH-1"
x-sdlc-files-to-touch: [src/auth.py]
x-sdlc-priority: "high"
x-sdlc-task-status: "ready"
x-sdlc-updates: ["docs/wiki/capabilities/auth.md"]
---
# 2FA
""")
            write(repo / "docs/tasks/t2.md", """---
type: task
title: "Second task"
status: draft
x-sdlc-id: "TASK-AUTH-2"
x-sdlc-files-to-touch: [src/web.py]
x-sdlc-track: "web"
x-sdlc-priority: "medium"
x-sdlc-task-status: "ready"
---
# Second
""")
            # Archived status + existing x-sdlc-updates target validates cleanly
            val = run_wg(repo, "validate", "--json")
            self.assertEqual(val.returncode, 0, val.stdout)

            # Claim top ready task as agent-1; agent-2 sees TASK-AUTH-1 claimed and gets TASK-AUTH-2 recommended
            c1 = json.loads(run_wg(repo, "next", "--claim", "--owner", "agent-1", "--compact").stdout)
            self.assertEqual(c1["claimed"]["task_id"], "TASK-AUTH-1")
            n2 = json.loads(run_wg(repo, "next", "--owner", "agent-2", "--compact").stdout)
            self.assertEqual([t["id"] for t in n2["recommended"]], ["TASK-AUTH-2"])

            # Unified status view surfaces active claims & next action
            st = json.loads(run_wg(repo, "status", "--format", "json", "--compact").stdout)
            self.assertEqual(len(st["active_claims"]), 1)
            self.assertEqual(st["tasks_ready"], 2)
            st_text = run_wg(repo, "status")
            self.assertEqual(st_text.returncode, 0)
            self.assertIn("Active claims: TASK-AUTH-1 (agent-1)", st_text.stdout)
            self.assertIn("Next:", st_text.stdout)

            # Release claim restores TASK-AUTH-1 to recommended for everyone
            rel = json.loads(run_wg(repo, "release", "TASK-AUTH-1", "--owner", "agent-1", "--compact").stdout)
            self.assertTrue(rel["released"])
            n3 = json.loads(run_wg(repo, "next", "--owner", "agent-2", "--compact").stdout)
            self.assertEqual(n3["recommended"][0]["id"], "TASK-AUTH-1")

            # Verify claims are shared across separate Git worktrees via --git-common-dir
            env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": subprocess.os.environ.get("PATH", "")}
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.invalid"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init tasks"], capture_output=True, check=True, env=env)
            with tempfile.TemporaryDirectory() as wt_parent:
                wt = Path(wt_parent) / "wt2"
                subprocess.run(["git", "-C", str(repo), "worktree", "add", "-b", "track-web", str(wt)], capture_output=True, check=True, env=env)
                try:
                    w1 = json.loads(run_wg(repo, "next", "--claim", "--owner", "wt-main", "--compact").stdout)
                    self.assertEqual(w1["claimed"]["task_id"], "TASK-AUTH-1")
                    w2 = json.loads(run_wg(wt, "next", "--owner", "wt-web", "--compact").stdout)
                    self.assertEqual([t["id"] for t in w2["recommended"]], ["TASK-AUTH-2"])
                    self.assertIn("TASK-AUTH-1", w2["active_claims"])
                finally:
                    subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(wt)], capture_output=True, env=env)

    BATCH = """---
type: task-batch
title: "Slice 1 — foundation"
description: "Ordered foundation tasks."
status: review
sources:
  - path: "docs/requirements/hub.md"
    revision: "unknown"
x-sdlc-id: "BATCH-HUB-01"
x-sdlc-work: "work:hub"
---

# Dev tasks: Slice 1

- **Status:** review

## Goal

Foundation.

## Task 1 — Database schema

- **Id:** `TASK-HUB-01`
- **Kind:** skeleton
- **Track:** data
- **Priority:** high
- **Status:** done
- **Depends on:** none
- **Traces to:** R-1, R-3 partially
- **Likely files (`files_to_touch`):** `src/db/schema.ts` — domain tables; `tests/db/schema.test.ts` — new
- **Evidence:** commit abc1234; vitest tests/db 4/4 pass

## Task 2 — Setup wizard

- **Id:** `TASK-HUB-02`
- **Kind:** dev
- **Track:** fullstack
- **Priority:** high
- **Status:** done
- **Depends on:** `TASK-HUB-01` (parallel-safe with TASK-HUB-09)
- **Traces to:** R-2/R-10; SC-01 prerequisite
- **Evidence:** n/a yet

## Task 3 — <title>

- **Id:** `TASK-<AREA>-03`
- **Status:** draft | ready | done

## Task 4 — Shell

- **Id:** `TASK-HUB-04`
- **Priority:** medium
- **Status:** ready
- **Depends on:** `TASK-HUB-01`
- **Traces to:** R-2
- **Evidence:**
"""
    REQS = """---
type: requirements
title: "Hub requirements"
description: "Testable hub behavior."
status: draft
---

# Hub requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | Persist expenses | Must | G-1 | row stored | owner |
| R-2 | Members share a household | Must | G-1 | same household | owner |
| R-3 | Currency is configurable | Must | G-1 | ISO code | owner |
| R-10 | Search notes | Should | G-2 | narrows list | owner |

```gherkin
@SC-01 @R-1
Scenario: Persist
  Given a household
```
"""

    def test_task_batch_sections_are_tracked_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/hub.md", self.REQS)
            sign(repo, "docs/requirements/hub.md")
            write(repo / "docs/tasks/slice1.md", self.BATCH)
            val = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(val["tasks_checked"], 3)
            self.assertEqual(
                val["errors"],
                ["docs/tasks/slice1.md: task TASK-HUB-02 marked 'done' without an **Evidence:** entry (commit SHA + check output)"],
            )
            tasks = json.loads(run_wg(repo, "view", "--format", "json").stdout)["tasks"]
            self.assertEqual(sorted(tasks), ["TASK-HUB-01", "TASK-HUB-02", "TASK-HUB-04"])
            one = tasks["TASK-HUB-01"]
            self.assertEqual((one["title"], one["kind"], one["track"], one["status"]), ("Database schema", "skeleton", "data", "done"))
            self.assertEqual(one["covers"], ["R-1", "R-3"])
            self.assertEqual(one["files_to_touch"], ["src/db/schema.ts", "tests/db/schema.test.ts"])
            self.assertEqual(one["evidence"], ["commit abc1234; vitest tests/db 4/4 pass"])
            # Backticked IDs win over prose mentions, so "parallel-safe with TASK-HUB-09" is not a dependency.
            self.assertEqual(tasks["TASK-HUB-02"]["depends_on"], ["TASK-HUB-01"])
            self.assertEqual(tasks["TASK-HUB-02"]["covers"], ["R-2", "R-10", "SC-01"])
            self.assertEqual(tasks["TASK-HUB-02"]["evidence"], [])
            self.assertEqual(tasks["TASK-HUB-04"]["kind"], "dev")

            nxt = json.loads(run_wg(repo, "next", "--compact").stdout)
            self.assertEqual(nxt["recommended"], [])
            self.assertNotEqual(run_wg(repo, "packet", "TASK-HUB-04").returncode, 0)
            repair = run_wg(repo, "mark", "TASK-HUB-02", "--status", "done", "--evidence", "tests passed")
            self.assertEqual(repair.returncode, 0, repair.stderr)
            nxt = json.loads(run_wg(repo, "next", "--compact").stdout)
            self.assertEqual([t["id"] for t in nxt["recommended"]], ["TASK-HUB-04"])
            pkt = run_wg(repo, "packet", "TASK-HUB-04", "--budget", "512")
            self.assertEqual(pkt.returncode, 0, pkt.stderr)
            self.assertIn("## Task 4 — Shell", pkt.stdout)
            self.assertNotIn("Database schema", pkt.stdout)

    def test_task_file_without_frontmatter_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/tasks/slice4.md", "# Slice 4\n\n## TASK-X-1 — thing\n- **Id:** `TASK-X-1`\n- **Status:** done\n")
            write(repo / "docs/notes/legacy.md", "# Old note\n")
            proc = run_wg(repo, "validate", "--json")
            self.assertEqual(proc.returncode, 1)
            errors = json.loads(proc.stdout)["errors"]
            self.assertEqual(len(errors), 1)
            self.assertIn("docs/tasks/slice4.md: task file has no OKF frontmatter", errors[0])

    def test_coverage_counts_ids_named_in_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/hub.md", self.REQS)
            sign(repo, "docs/requirements/hub.md")
            write(repo / "docs/tasks/slice1.md", self.BATCH)
            write(repo / "tests/db/schema.test.ts", 'it("TC-01 [R-1] persists rows", () => {});\n// R-10 is not R-1\n')
            write(repo / "src/app.spec.ts", 'describe("R-3 currency", () => {});\n')
            write(repo / "src/app.ts", "// R-2 mentioned in product code does not count\n")
            write(repo / "node_modules/pkg/tests/x.test.js", "// R-2\n")
            cov = json.loads(run_wg(repo, "coverage", "--compact").stdout)
            rows = {r["id"]: r for r in cov["items"]}
            self.assertEqual(rows["R-1"]["tested_in"], ["tests/db/schema.test.ts"])
            self.assertEqual(rows["R-3"]["tested_in"], ["src/app.spec.ts"])
            self.assertEqual(rows["R-10"]["tested_in"], [])  # comment-only reference
            self.assertEqual(rows["R-2"]["tested_in"], [])
            self.assertTrue(rows["R-1"]["must"])
            self.assertFalse(rows["R-10"]["must"])
            self.assertEqual(cov["must_untested"], ["R-2"])
            self.assertEqual(cov["covered"], 5)
            self.assertEqual(rows["R-1"]["verified_by"], [])
            self.assertEqual(rows["R-1"]["completed_by"], ["TASK-HUB-01"])
            st = json.loads(run_wg(repo, "status", "--format", "json").stdout)
            self.assertEqual((st["requirements_tested"], st["must_untested"]), (2, 1))

    def test_mark_updates_batch_and_task_files_and_verifies_the_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/hub.md", self.REQS)
            sign(repo, "docs/requirements/hub.md")
            write(repo / "docs/tasks/slice1.md", self.BATCH)
            write(repo / "docs/tasks/TASK-ONE.md", """---
type: task
title: "One"
status: draft
x-sdlc-id: "TASK-ONE"
x-sdlc-task-status: "ready"
x-sdlc-evidence: []
---
# One
""")
            refused = run_wg(repo, "mark", "TASK-HUB-04", "--status", "done")
            self.assertEqual(refused.returncode, 1)
            self.assertIn("without evidence", refused.stderr)

            fixed = run_wg(repo, "mark", "TASK-HUB-02", "--status", "done", "--evidence", "commit 1111111: pytest pass")
            self.assertEqual(fixed.returncode, 0, fixed.stderr)
            done = run_wg(repo, "mark", "TASK-HUB-04", "--status", "done", "--evidence", "commit def5678; npm test 12/12")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(json.loads(done.stdout)["verified_write"])
            text = (repo / "docs/tasks/slice1.md").read_text(encoding="utf-8")
            self.assertIn("- **Status:** done\n- **Depends on:** `TASK-HUB-01`\n- **Traces to:** R-2\n- **Evidence:** commit def5678; npm test 12/12", text)
            self.assertIn("- **Evidence:** commit 1111111: pytest pass", text)
            self.assertIn("- **Status:** draft | ready | done", text)

            one = run_wg(repo, "mark", "TASK-ONE", "--status", "done", "--evidence", "commit 2222222: lint, test pass")
            self.assertEqual(one.returncode, 0, one.stderr)
            tasks = json.loads(run_wg(repo, "view", "--format", "json").stdout)["tasks"]
            self.assertEqual(tasks["TASK-ONE"]["status"], "done")
            self.assertEqual(tasks["TASK-ONE"]["evidence"], ["commit 2222222: lint, test pass"])
            self.assertEqual(tasks["TASK-HUB-04"]["status"], "done")
            self.assertEqual(run_wg(repo, "validate").returncode, 0)

            missing = run_wg(repo, "mark", "TASK-NOPE", "--status", "done", "--evidence", "x")
            self.assertEqual(missing.returncode, 1)
            self.assertIn("task not found", missing.stderr)

    def test_eval_fixtures_tracked_vs_untracked_batches(self) -> None:
        fixtures = ROOT / "evals/fixtures"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/hub.md", (fixtures / "task-batch-requirements.md").read_text(encoding="utf-8"))
            write(repo / "docs/tasks/slice2.md", (fixtures / "task-batch-good.md").read_text(encoding="utf-8"))
            write(repo / "tests/server/expenses.test.ts", 'it("TC-03 [R-1] stores an expense", () => {});\n')
            good = run_wg(repo, "validate", "--json")
            self.assertEqual(good.returncode, 0, good.stdout)
            self.assertEqual(json.loads(good.stdout)["tasks_checked"], 2)
            cov = json.loads(run_wg(repo, "coverage", "--compact").stdout)
            self.assertEqual((cov["must_uncovered"], cov["must_untested"]), ([], ["R-2"]))

            write(repo / "docs/tasks/slice3.md", (fixtures / "task-batch-untracked.md").read_text(encoding="utf-8"))
            bad = run_wg(repo, "validate", "--json")
            self.assertEqual(bad.returncode, 1)
            errors = json.loads(bad.stdout)["errors"]
            self.assertTrue(any("slice3.md: invalid OKF 'status' ('active')" in e for e in errors), errors)
            self.assertTrue(any("slice3.md: invalid or missing OKF 'type'" in e for e in errors), errors)


    def test_qualified_ids_and_outline_withdrawn_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/auth.md", """---
type: requirements
title: "Auth requirements"
description: "Qualified IDs with outline and withdrawn entries."
status: draft
---

# Auth requirements

## Functional requirements

| Id | Statement | Priority | Status | Traces to | Acceptance |
| --- | --- | --- | --- | --- | --- |
| R-AUTH-001 | WHEN login succeeds, THE SYSTEM SHALL issue a session token | Must | active | G-1 | 200 + token |
| R-AUTH-002 | WHEN password fails 5 times, THE SYSTEM SHALL lock for 15 min | Must | outline | G-1 | 429 |
| R-AUTH-003 | Legacy basic auth | Must | withdrawn | G-1 | n/a |
| R-1 | Legacy short requirement still supported | Must | active | G-1 | passes |

## Withdrawn requirements

| Id | Reason |
| --- | --- |
| R-AUTH-004 | Superseded by SSO |

## Testable scenarios

```gherkin
@SC-AUTH-01 @R-AUTH-001 @POS
Scenario: Successful login
  Given a registered user
  When they submit valid credentials
  Then a token is returned

@SC-01 @R-1 @POS
Scenario: Legacy scenario
  Given a legacy client
  When it connects
  Then it succeeds

@SC-AUTH-02 @withdrawn
Scenario: Removed flow
  Given removed
```
""")
            write(repo / "docs/qa/auth-cases.md", """---
type: qa
title: "Auth test cases"
status: draft
---
| Id | Description |
| --- | --- |
| TC-TASK-AUTH-01-01 | Valid login returns JWT |
""")
            write(repo / "docs/tasks/TASK-AUTH-01.md", """---
type: task
title: "Login endpoint"
status: draft
x-sdlc-id: "TASK-AUTH-01"
x-sdlc-task-status: "done"
x-sdlc-covers: [R-AUTH-001, SC-AUTH-01, TC-TASK-AUTH-01-01, R-1, SC-01]
x-sdlc-evidence: ["commit abc1234: pytest pass"]
---
# TASK-AUTH-01
""")
            write(repo / "docs/tasks/TASK-AUTH-02.md", """---
type: task
title: "Retired task"
status: draft
x-sdlc-id: "TASK-AUTH-02"
x-sdlc-task-status: "ready"
---
# TASK-AUTH-02
""")
            write(repo / "tests/test_auth.py", """
def test_login():
    "R-AUTH-001 SC-AUTH-01 TC-TASK-AUTH-01-01 R-1"
    assert True
""")
            val = run_wg(repo, "validate", "--json")
            self.assertEqual(val.returncode, 0, val.stdout)
            cov = json.loads(run_wg(repo, "coverage", "--compact").stdout)
            ids = {r["id"]: r for r in cov["items"]}
            self.assertIn("R-AUTH-001", ids)
            self.assertIn("R-AUTH-002", ids)
            self.assertEqual(ids["R-AUTH-002"].get("status"), "outline")
            self.assertIn("SC-AUTH-01", ids)
            self.assertIn("TC-TASK-AUTH-01-01", ids)
            self.assertIn("R-1", ids)
            self.assertIn("SC-01", ids)
            # Withdrawn IDs are excluded from active items and coverage gaps
            self.assertNotIn("R-AUTH-003", ids)
            self.assertNotIn("R-AUTH-004", ids)
            self.assertNotIn("SC-AUTH-02", ids)
            self.assertEqual(cov["withdrawn"], ["R-AUTH-003", "R-AUTH-004", "SC-AUTH-02"])
            self.assertEqual(cov["outline"], ["R-AUTH-002"])
            self.assertEqual(cov["must_uncovered"], ["R-AUTH-002"])
            self.assertEqual(ids["TC-TASK-AUTH-01-01"]["tested_in"], ["tests/test_auth.py"])

            # Withdrawing a task via mark works without requiring evidence
            wd = run_wg(repo, "mark", "TASK-AUTH-02", "--status", "withdrawn")
            self.assertEqual(wd.returncode, 0, wd.stderr)
            st = json.loads(run_wg(repo, "status", "--format", "json").stdout)
            self.assertEqual(st["tasks_withdrawn"], 1)
            self.assertEqual(st["tasks_done"], 1)

    def test_duplicate_and_reused_withdrawn_id_warn_by_default_and_fail_in_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/a.md", """---
type: requirements
title: "A"
status: outline
---
| Id | Statement | Priority |
| --- | --- | --- |
| R-MOD-001 | First | Must |

## Withdrawn requirements
| Id | Reason |
| --- | --- |
| R-MOD-002 | Retired |
""")
            write(repo / "docs/requirements/b.md", """---
type: requirements
title: "B"
status: draft
---
| Id | Statement | Priority |
| --- | --- | --- |
| R-MOD-001 | Duplicate across docs | Must |
| R-MOD-002 | Reused withdrawn ID | Must |
""")
            # Default: warnings only, exit 0
            default_res = run_wg(repo, "validate", "--json")
            self.assertEqual(default_res.returncode, 0, default_res.stdout)
            ddata = json.loads(default_res.stdout)
            self.assertEqual(ddata["errors"], [])
            self.assertTrue(any("duplicate ID R-MOD-001" in w for w in ddata["warnings"]), ddata["warnings"])
            self.assertTrue(any("withdrawn ID R-MOD-002 is reused" in w for w in ddata["warnings"]), ddata["warnings"])

            # CLI --strict: errors, exit 1
            strict_res = run_wg(repo, "validate", "--strict", "--json")
            self.assertEqual(strict_res.returncode, 1)
            sdata = json.loads(strict_res.stdout)
            self.assertTrue(any("duplicate ID R-MOD-001" in e for e in sdata["errors"]), sdata["errors"])
            self.assertTrue(any("withdrawn ID R-MOD-002 is reused" in e for e in sdata["errors"]), sdata["errors"])

            # Frontmatter x-sdlc-strict: true promotes to error even without --strict CLI flag
            write(repo / "docs/requirements/b.md", """---
type: requirements
title: "B"
status: draft
x-sdlc-strict: true
---
| Id | Statement | Priority |
| --- | --- | --- |
| R-MOD-001 | Duplicate across docs | Must |
| R-MOD-002 | Reused withdrawn ID | Must |
""")
            fm_strict = run_wg(repo, "validate", "--json")
            self.assertEqual(fm_strict.returncode, 1)
            fmdata = json.loads(fm_strict.stdout)
            self.assertTrue(any("withdrawn ID R-MOD-002 is reused" in e for e in fmdata["errors"]), fmdata["errors"])


    def test_deferred_strict_coverage_junit_and_generated_doc_backlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/pay.md", """---
type: requirements
title: "Payments"
status: draft
---
# Payments

## Functional requirements
| Id | Statement | Priority | Status |
| --- | --- | --- | --- |
| R-PAY-001 | Charge card | Must | active |
| R-PAY-002 | Refund card | Must | active |
| R-PAY-003 | Split payment @deferred | Must | deferred |

## Business rules
| Id | Rule | Source / Owner | Enforced by |
| --- | --- | --- | --- |
| BR-PAY-01 | Amounts use integer minor units | Finance | billing |
""")
            write(repo / "docs/tasks/TASK-PAY-01.md", """---
type: task
title: "Charge"
status: draft
x-sdlc-id: "TASK-PAY-01"
x-sdlc-task-status: "done"
x-sdlc-covers: [R-PAY-001, R-PAY-999]
x-sdlc-evidence: ["commit abc1234: pytest pass"]
---
# TASK-PAY-01
""")
            write(repo / "tests/test_pay.py", """
def test_charge():
    "R-PAY-001"
    assert True

def test_refund_direct():
    "R-PAY-002"
    assert True

def test_split():
    # @deferred R-PAY-003
    pass
""")
            # Default coverage exits 0; deferred is excluded from must gaps; two-way mismatches are reported
            cov_proc = run_wg(repo, "coverage", "--compact")
            self.assertEqual(cov_proc.returncode, 0, cov_proc.stderr)
            cov = json.loads(cov_proc.stdout)
            self.assertEqual(cov["deferred"], ["R-PAY-003"])
            self.assertEqual(cov["must_uncovered"], ["R-PAY-002"])
            self.assertEqual(cov["must_untested"], [])
            tm = cov["trace_mismatches"]
            self.assertEqual(tm["unknown_task_covers"], [{"task": "TASK-PAY-01", "id": "R-PAY-999"}])
            self.assertEqual(tm["tested_but_uncovered"], [{"id": "R-PAY-002", "tests": ["tests/test_pay.py"]}])

            # --strict exits non-zero because R-PAY-002 is Must and uncovered
            strict_proc = run_wg(repo, "coverage", "--strict", "--compact")
            self.assertEqual(strict_proc.returncode, 1)

            # JUnit XML ingest: valid report + DOCTYPE rejection
            junit_ok = repo / "reports/junit.xml"
            write(junit_ok, """<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
  <testsuite name="pay" tests="3">
    <testcase classname="test_pay" name="test_charge [R-PAY-001]"/>
    <testcase classname="test_pay" name="test_refund [R-PAY-002]"><failure message="boom"/></testcase>
    <testcase classname="test_pay" name="test_split [R-PAY-003]"><skipped/></testcase>
  </testsuite>
</testsuites>
""")
            jproc = run_wg(repo, "coverage", "--junit", "reports/junit.xml", "--compact")
            self.assertEqual(jproc.returncode, 0, jproc.stderr)
            jcov = json.loads(jproc.stdout)
            self.assertEqual(jcov["junit_passed"], ["R-PAY-001"])
            self.assertEqual(jcov["junit_failed"], ["R-PAY-002"])
            self.assertEqual(jcov["junit_skipped"], ["R-PAY-003"])

            junit_xxe = repo / "reports/xxe.xml"
            write(junit_xxe, '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "bad">]><testsuite/>')
            xxe_proc = run_wg(repo, "coverage", "--junit", "reports/xxe.xml")
            self.assertEqual(xxe_proc.returncode, 1)
            self.assertIn("DOCTYPE/ENTITY", xxe_proc.stderr)

            # coverage --doc writes generated back-links between markers cleanly and idempotently
            doc_proc = run_wg(repo, "coverage", "--junit", "reports/junit.xml", "--doc", "docs/requirements/pay.md", "--compact")
            self.assertEqual(doc_proc.returncode, 0, doc_proc.stderr)
            doc_text = (repo / "docs/requirements/pay.md").read_text(encoding="utf-8")
            self.assertIn("<!-- ai-sdlc:coverage:start -->", doc_text)
            self.assertIn("<!-- ai-sdlc:coverage:end -->", doc_text)
            self.assertIn("| R-PAY-001 |", doc_text)
            self.assertIn("| passed |", doc_text)
            # Re-running updates in place without duplicating the section
            doc_proc2 = run_wg(repo, "coverage", "--junit", "reports/junit.xml", "--doc", "docs/requirements/pay.md", "--compact")
            self.assertEqual(doc_proc2.returncode, 0)
            doc_text2 = (repo / "docs/requirements/pay.md").read_text(encoding="utf-8")
            self.assertEqual(doc_text2.count("<!-- ai-sdlc:coverage:start -->"), 1)


    def test_open_decisions_qa_required_phases_and_packet_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/auth.md", """---
type: requirements
title: "Auth"
status: draft
---
# Auth

## Open decisions
| Id | Question | Status |
| --- | --- | --- |
| D-AUTH-1 | OAuth vs OIDC? | open |
| D-AUTH-2 | Token TTL? | resolved |
""")
            write(repo / "docs/solutions/auth-gotcha.md", """---
type: solution
title: "Auth gotcha"
status: draft
x-sdlc-applies-to: ["src/auth.py"]
---
# Auth gotcha
Always rotate refresh tokens.
""")
            write(repo / "docs/tasks/TASK-AUTH-01.md", """---
type: task
title: "Auth API"
status: draft
x-sdlc-id: "TASK-AUTH-01"
x-sdlc-kind: "dev"
x-sdlc-phase: "phase-1"
x-sdlc-qa-required: true
x-sdlc-task-status: "done"
x-sdlc-blocked-by: [D-AUTH-2]
x-sdlc-files-to-touch: [src/auth.py]
x-sdlc-evidence: ["commit abc1234: pytest pass"]
---
# TASK-AUTH-01

- **Read first:** `docs/requirements/auth.md`
- **Verify:** `pytest tests/test_auth.py`
- **Landmines:** Watch clock skew on JWT exp
""")
            write(repo / "docs/tasks/TASK-AUTH-02.md", """---
type: task
title: "SSO login"
status: draft
x-sdlc-id: "TASK-AUTH-02"
x-sdlc-kind: "dev"
x-sdlc-phase: "phase-2"
x-sdlc-task-status: "ready"
x-sdlc-blocked-by: [D-AUTH-1]
---
# TASK-AUTH-02
""")
            # Open decision D-AUTH-1 blocks TASK-AUTH-02 in `next`
            nxt = json.loads(run_wg(repo, "next", "--compact").stdout)
            self.assertEqual(nxt["ready"], [])
            self.assertEqual(len(nxt["blocked_by_open_decisions"]), 1)
            self.assertEqual(nxt["blocked_by_open_decisions"][0]["task"], "TASK-AUTH-02")
            self.assertEqual(nxt["blocked_by_open_decisions"][0]["decisions"], ["D-AUTH-1"])

            # x-sdlc-qa-required warns by default, errors under --strict
            val = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(val["errors"], [])
            self.assertTrue(any("x-sdlc-qa-required" in w for w in val["warnings"]), val["warnings"])
            val_s = run_wg(repo, "validate", "--strict", "--json")
            self.assertEqual(val_s.returncode, 1)
            self.assertTrue(any("x-sdlc-qa-required" in e for e in json.loads(val_s.stdout)["errors"]))

            # Adding a completed gate task clears the x-sdlc-qa-required warning
            write(repo / "docs/tasks/TASK-AUTH-GATE.md", """---
type: task
title: "Auth QA Gate"
status: draft
x-sdlc-id: "TASK-AUTH-GATE"
x-sdlc-kind: "gate"
x-sdlc-phase: "phase-1"
x-sdlc-task-status: "done"
x-sdlc-depends-on: [TASK-AUTH-01]
x-sdlc-evidence: ["ready-to-merge: Ready"]
---
# TASK-AUTH-GATE
""")
            val_ok = run_wg(repo, "validate", "--strict", "--json")
            self.assertEqual(val_ok.returncode, 0, val_ok.stdout)

            # Status reports phase progress
            st = json.loads(run_wg(repo, "status", "--format", "json", "--compact").stdout)
            self.assertIn("phase-1", st["by_phase"])
            self.assertEqual(st["by_phase"]["phase-1"]["done"], 2)
            self.assertEqual(st["by_phase"]["phase-2"]["ready"], 1)

            sign(repo, "docs/requirements/auth.md")
            # Packet includes Read first, Verify, Landmines
            pkt = json.loads(run_wg(repo, "packet", "TASK-AUTH-01", "--compact").stdout)
            self.assertIn("docs/requirements/auth.md", pkt["read_first"])
            self.assertIn("pytest tests/test_auth.py", pkt["verify"])
            self.assertTrue(any("clock skew" in x for x in pkt["landmines"]), pkt["landmines"])
            self.assertTrue(any("auth-gotcha.md" in x for x in pkt["landmines"]), pkt["landmines"])
            pkt_md = run_wg(repo, "packet", "TASK-AUTH-01", "--format", "markdown").stdout
            self.assertIn("## Read first", pkt_md)
            self.assertIn("## Verify", pkt_md)
            self.assertIn("## Landmines", pkt_md)


    def test_mark_verifies_cited_git_commit_sha_warn_default_error_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": subprocess.os.environ.get("PATH", "")}
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.invalid"], capture_output=True, check=True, env=env)
            write(repo / "docs/tasks/TASK-SHA-01.md", """---
type: task
title: "SHA verify task"
status: draft
x-sdlc-id: "TASK-SHA-01"
x-sdlc-task-status: "in_progress"
---
# TASK-SHA-01
""")
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "initial"], capture_output=True, check=True, env=env)
            real_sha = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                capture_output=True, text=True, check=True, env=env,
            ).stdout.strip()

            # Bogus SHA fails under --strict without modifying the file
            bad_strict = run_wg(repo, "mark", "TASK-SHA-01", "--status", "done", "--strict", "--evidence", "commit deadbeef: pytest pass")
            self.assertEqual(bad_strict.returncode, 1)
            self.assertIn("deadbeef", bad_strict.stderr)

            # Bogus SHA warns in default mode (exit 0, warning returned)
            bad_default = run_wg(repo, "mark", "TASK-SHA-01", "--status", "done", "--evidence", "commit deadbeef: pytest pass")
            self.assertEqual(bad_default.returncode, 0, bad_default.stderr)
            self.assertIn("deadbeef", bad_default.stderr)
            self.assertTrue(json.loads(bad_default.stdout).get("warnings"))

            # Real commit SHA passes cleanly under --strict with no warnings
            good = run_wg(repo, "mark", "TASK-SHA-01", "--status", "done", "--strict", "--evidence", f"commit {real_sha}: pytest 5/5 pass")
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertNotIn("warnings", json.loads(good.stdout))


    def test_x_sdlc_threats_validates_against_threat_model(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/security/threat-model.md", """---
type: threat-model
title: "System threat model"
status: draft
---
# Threat model

| ID | Category | Target |
| --- | --- | --- |
| TM-01 | S | Login |
""")
            write(repo / "docs/tasks/TASK-SEC-01.md", """---
type: task
title: "Harden login"
status: draft
x-sdlc-id: "TASK-SEC-01"
x-sdlc-task-status: "ready"
x-sdlc-threats: [TM-01, TM-99]
---
# TASK-SEC-01
""")
            # Default: warns on unknown TM-99, accepts known TM-01
            val = json.loads(run_wg(repo, "validate", "--json").stdout)
            self.assertEqual(val["errors"], [])
            self.assertTrue(any("unknown threat TM-99" in w for w in val["warnings"]), val["warnings"])
            self.assertFalse(any("TM-01" in w for w in val["warnings"]), val["warnings"])
            # Strict: fails on unknown TM-99
            val_s = run_wg(repo, "validate", "--strict", "--json")
            self.assertEqual(val_s.returncode, 1)
            self.assertTrue(any("unknown threat TM-99" in e for e in json.loads(val_s.stdout)["errors"]))
            # Packet includes threats list
            pkt = json.loads(run_wg(repo, "packet", "TASK-SEC-01", "--compact").stdout)
            self.assertEqual(pkt["task"]["threats"], ["TM-01", "TM-99"])

    def test_dispatch_bootstrap_and_upstream_human_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            # 1. Greenfield empty repo -> shape-idea
            d0 = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d0["action"], "run_skill")
            self.assertEqual(d0["stage"], "bootstrap")
            self.assertEqual(d0["recommended_skill"], "shape-idea")
            self.assertEqual(d0["agent_profile"], "shaper")
            self.assertFalse(d0["human_gate"])

            # 2. Existing code with blank context -> onboard-codebase
            write(repo / "src/app.py", "print('hello')\n")
            d1 = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d1["action"], "run_skill")
            self.assertEqual(d1["recommended_skill"], "onboard-codebase")
            self.assertEqual(d1["agent_profile"], "explore")

            # 3. Certified context + draft PRD -> human_gate at shape
            for name in ("glossary.md", "systems-of-record.md", "definition-of-done.md", "decision-rights.md", "environments.md"):
                write(repo / "context" / name, f"---\ntype: context\ntitle: \"{name}\"\nstatus: draft\n---\n\nConfigured.\n")
            write(repo / "docs/prd/app.md", """---
type: prd
title: "App PRD"
status: draft
---
# App PRD
""")
            d2 = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d2["action"], "human_gate")
            self.assertEqual(d2["stage"], "shape")
            self.assertTrue(d2["human_gate"])
            self.assertIn("docs/prd/app.md", d2["artifacts"])

            # 4. Approved PRD + draft design -> human_gate at design
            write(repo / "docs/prd/app.md", """---
type: prd
title: "App PRD"
status: stable
verified:
  - by: "owner"
    at: "2026-12-01"
---
# App PRD
""")
            write(repo / "docs/design/app.md", """---
type: design
title: "App design"
status: draft
---
# App design
""")
            sign(repo, "docs/prd/app.md")
            d3 = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d3["action"], "human_gate")
            self.assertEqual(d3["stage"], "design")
            self.assertTrue(d3["human_gate"])

            # 5. Approved design -> write-dev-tasks (planner)
            write(repo / "docs/design/app.md", """---
type: design
title: "App design"
status: stable
verified:
  - by: "architect"
    at: "2026-12-02"
---
# App design
""")
            sign(repo, "docs/design/app.md")
            d4 = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d4["action"], "run_skill")
            self.assertEqual(d4["stage"], "plan")
            self.assertEqual(d4["recommended_skill"], "write-dev-tasks")
            self.assertEqual(d4["agent_profile"], "planner")
            self.assertFalse(d4["human_gate"])

    def test_dispatch_parallel_batch_enforces_disjoint_tracks_and_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/tasks/TASK-A.md", """---
type: task
title: "API endpoint"
status: draft
x-sdlc-id: "TASK-A"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-priority: "high"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/api.py]
---
# TASK-A
""")
            write(repo / "docs/tasks/TASK-B.md", """---
type: task
title: "UI form"
status: draft
x-sdlc-id: "TASK-B"
x-sdlc-kind: "dev"
x-sdlc-track: "frontend"
x-sdlc-priority: "high"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/ui.tsx]
---
# TASK-B
""")
            write(repo / "docs/tasks/TASK-C.md", """---
type: task
title: "Overlapping API validation"
status: draft
x-sdlc-id: "TASK-C"
x-sdlc-kind: "dev"
x-sdlc-track: "data"
x-sdlc-priority: "medium"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [src/api.py]
---
# TASK-C
""")
            write(repo / "docs/tasks/TASK-D.md", """---
type: task
title: "Unspecified files task"
status: draft
x-sdlc-id: "TASK-D"
x-sdlc-kind: "dev"
x-sdlc-track: "ops"
x-sdlc-priority: "low"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: []
---
# TASK-D
""")
            d_batch = json.loads(run_wg(repo, "dispatch", "--max-parallel", "4", "--compact").stdout)
            self.assertEqual(d_batch["action"], "dispatch_batch")
            self.assertFalse(d_batch["human_gate"])
            batch_ids = [t["id"] for t in d_batch["parallel_safe_batch"]]
            self.assertEqual(batch_ids, ["TASK-A", "TASK-B"])

            # max-parallel 1 dispatches single task
            d_one = json.loads(run_wg(repo, "dispatch", "--max-parallel", "1", "--compact").stdout)
            self.assertEqual(d_one["action"], "dispatch_task")
            self.assertEqual([t["id"] for t in d_one["tasks"]], ["TASK-A"])

            # Default text format renders cleanly
            txt = run_wg(repo, "dispatch", "--max-parallel", "3")
            self.assertEqual(txt.returncode, 0, txt.stderr)
            self.assertIn("Action: dispatch_batch", txt.stdout)
            self.assertIn("TASK-A", txt.stdout)

    def test_dispatch_review_rework_loop_cap_and_release_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            task_path = repo / "docs/tasks/TASK-REV-01.md"
            write(task_path, """---
type: task
title: "Checkout total"
status: draft
x-sdlc-id: "TASK-REV-01"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-task-status: "in_review"
x-sdlc-files-to-touch: [src/checkout.py]
---
# TASK-REV-01
""")
            # 1. in_review -> fresh read-only reviewer
            d_rev = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d_rev["action"], "review_task")
            self.assertEqual(d_rev["agent_profile"], "reviewer")
            self.assertEqual(d_rev["recommended_skill"], "review-change")
            self.assertTrue(d_rev["fresh_session_required"])

            # 2. changes_requested with 1 round -> rework_task (implementer)
            rev1 = capture(repo, "First review", kind="review", task="TASK-REV-01", verdict="changes_requested")
            task_path.write_text(task_path.read_text(encoding="utf-8").replace('"in_review"', '"changes_requested"'), encoding="utf-8")
            d_rework = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d_rework["action"], "rework_task")
            self.assertEqual(d_rework["agent_profile"], "implementer")
            self.assertFalse(d_rework["human_gate"])

            # 3. 2nd consecutive changes_requested -> hard stop escalate
            rev2 = capture(repo, "Second review", kind="review", task="TASK-REV-01", verdict="changes_requested")
            d_cap = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d_cap["action"], "escalate")
            self.assertTrue(d_cap["human_gate"])
            self.assertEqual(d_cap["agent_profile"], "coordinator")

            # 4. Approved + done without verification record -> verify_release (verifier)
            rev1.unlink()
            rev2.unlink()
            write(task_path, """---
type: task
title: "Checkout total"
status: stable
verified:
  - by: "owner"
    at: "2026-12-01"
x-sdlc-id: "TASK-REV-01"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-task-status: "done"
x-sdlc-evidence: ["pytest: 3/3 pass"]
---
# TASK-REV-01
""")
            d_ver = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d_ver["action"], "verify_release")
            self.assertEqual(d_ver["agent_profile"], "verifier")
            self.assertEqual(d_ver["recommended_skill"], "ready-to-merge")
            self.assertTrue(d_ver["fresh_session_required"])

            # 5. A generic review without a matching revision or checks cannot establish Ready.
            capture(repo, "General review", kind="review", task="TASK-REV-01", verdict="approved")
            d_rel = json.loads(run_wg(repo, "dispatch", "--compact").stdout)
            self.assertEqual(d_rel["action"], "verify_release")
            self.assertEqual(d_rel["agent_profile"], "verifier")

    def test_dispatch_open_decision_gate_and_phase_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/auth.md", """---
type: requirements
title: "Auth requirements"
status: stable
verified:
  - by: "owner"
    at: "2026-12-01"
---
# Auth requirements

| ID | Question | Status |
| --- | --- | --- |
| D-AUTH-1 | OAuth provider? | open |
""")
            write(repo / "docs/tasks/TASK-P1.md", """---
type: task
title: "Auth setup"
status: draft
x-sdlc-id: "TASK-P1"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-phase: "phase-1"
x-sdlc-task-status: "ready"
x-sdlc-blocked-by: [D-AUTH-1]
x-sdlc-files-to-touch: [src/auth.py]
---
# TASK-P1
""")
            write(repo / "docs/tasks/TASK-P2.md", """---
type: task
title: "Phase 2 QA gate"
status: draft
x-sdlc-id: "TASK-P2"
x-sdlc-kind: "qa"
x-sdlc-track: "qa"
x-sdlc-phase: "phase-2"
x-sdlc-task-status: "ready"
x-sdlc-files-to-touch: [tests/test_p2.py]
---
# TASK-P2
""")
            d_p1 = json.loads(run_wg(repo, "dispatch", "--phase", "phase-1", "--compact").stdout)
            self.assertEqual(d_p1["action"], "human_gate")
            self.assertTrue(d_p1["human_gate"])
            self.assertEqual(d_p1["blockers"]["blocked_by_open_decisions"][0]["decisions"], ["D-AUTH-1"])

            d_p2 = json.loads(run_wg(repo, "dispatch", "--phase", "phase-2", "--compact").stdout)
            self.assertEqual(d_p2["action"], "dispatch_task")
            self.assertEqual(d_p2["agent_profile"], "verifier")
            self.assertEqual(d_p2["tasks"][0]["id"], "TASK-P2")

    def test_status_brief_includes_compaction_state_within_char_cap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/requirements/auth.md", """---
type: requirements
title: "Auth requirements"
status: stable
verified:
  - by: "owner"
    at: "2026-12-01"
---
# Auth

| ID | Question | Status |
| --- | --- | --- |
| D-AUTH-1 | Token TTL? | open |
""")
            write(repo / "docs/tasks/TASK-ACT-01.md", """---
type: task
title: "Implement token refresh"
status: draft
x-sdlc-id: "TASK-ACT-01"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-task-status: "in_progress"
x-sdlc-files-to-touch: [src/auth/tokens.py, src/auth/middleware.py]
---
# TASK-ACT-01
""")
            capture(repo, "Working", kind="checkpoint", status="in_progress",
                    next_step="Add expiry unit test and dispatch reviewer")
            brief = run_wg(repo, "status", "--brief").stdout
            self.assertIn("[ai-sdlc session brief]", brief)
            self.assertIn("in_flight: TASK-ACT-01[in_progress](src/auth/tokens.py,src/auth/middleware.py)", brief)
            self.assertIn("open_decisions: D-AUTH-1", brief)
            self.assertIn("checkpoint: [in_progress] Add expiry unit test", brief)
            self.assertLess(len(brief), 1600)

    def test_search_stemming_heading_chunks_fuzzy_fallback_and_multi_query(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write(repo / "docs/wiki/capabilities/auth.md", """---
type: wiki
title: "Capability: Authentication"
description: "Session validation and webhook signatures."
status: stable
verified:
  - by: "owner"
    at: "2026-12-01"
x-sdlc-answers: "How does authentication validate session tokens and webhooks?"
---
# Authentication

## Token validation

```python
# Comment inside code fence must not split the section
def verify_token(tok: str) -> bool:
    return bool(tok)
```

| Rule ID | Business Rule |
| --- | --- |
| `BR-AUTH-01` | Validate signed JWTs before granting access. |

## Webhook signatures

Verify HMAC headers on all incoming webhooks.
""")
            write(repo / "docs/solutions/caching.md", """---
type: solution
title: "Redis connection pooling"
status: draft
---
## Pooling

Reuse Redis connection pools across workers.
""")
            # 1. Morphological stemming: "authenticate" matches "Authentication", "validating" matches "validation"
            res_stem = json.loads(run_wg(repo, "search", "authenticate validating", "--compact").stdout)
            self.assertEqual(res_stem["match_mode"], "bm25")
            self.assertEqual(res_stem["returned"], 1)
            self.assertEqual(res_stem["results"][0]["path"], "docs/wiki/capabilities/auth.md")
            self.assertIn("BR-AUTH-01", res_stem["results"][0]["matched_ids"])
            self.assertTrue(any("[## Token validation]" in s for s in res_stem["results"][0]["snippets"]))

            # 2. 0-hit trigram fuzzy fallback resolves minor typo without polluting exact queries
            res_fuzzy = json.loads(run_wg(repo, "search", "webhok signaturs", "--compact").stdout)
            self.assertEqual(res_fuzzy["match_mode"], "fuzzy")
            self.assertEqual(res_fuzzy["returned"], 1)
            self.assertEqual(res_fuzzy["results"][0]["path"], "docs/wiki/capabilities/auth.md")

            # Unrelated nonsense still returns 0 (similarity floor enforced)
            res_none = json.loads(run_wg(repo, "search", "zzzzxqwkj", "--compact").stdout)
            self.assertEqual(res_none["returned"], 0)

            # 3. Multi-query batching merges & deduplicates across queries
            res_multi = json.loads(run_wg(repo, "search", "webhook signatures", "redis pooling", "authentication", "--compact").stdout)
            self.assertEqual(res_multi["queries"], ["webhook signatures", "redis pooling", "authentication"])
            paths = [r["path"] for r in res_multi["results"]]
            self.assertEqual(len(paths), len(set(paths)))
            self.assertEqual(set(paths), {"docs/wiki/capabilities/auth.md", "docs/solutions/caching.md"})


if __name__ == "__main__":
    unittest.main()
