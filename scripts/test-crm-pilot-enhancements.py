#!/usr/bin/env python3
"""Regression tests for CRM pilot enhancements (Phases A-D):
- Corrupt memory record detection across memory.py, doctor.py check/closeout, and dashboard.py
- Same-commit & ancestry wiki freshness + work_graph.py sync-sources
- Reverse decision drift (DECISION_MEMORY_DRIFT)
- .env.local recognition and mark --evidence deduplication
- Granular per-feature requirements, per-task files with outline rolling-wave status, and task/feature memory filters
- Static-only readFileSync test detection and conditional skip surfacing
- Living-doc/context coherence checks (WIKI_HOME_DRIFT, CONTEXT_SCAFFOLD_DRIFT, BATCH_STATUS_DRIFT)
- Import-aware scan_repo.py untested_areas, utility-layer filtering, and modern framework detection
"""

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
DASHBOARD = ".agents/skills/command-center/scripts/dashboard.py"
ACCEPTANCE = ".agents/skills/ready-to-merge/scripts/acceptance_guard.py"
SCAN_REPO = ".agents/skills/onboard-codebase/scripts/scan_repo.py"

ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
}


def run_cmd(cmd: list[str], cwd: Path, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=ENV,
        timeout=30,
    )


class CrmPilotEnhancementsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ai-sdlc-crm-enh-"))
        self.repo = self.tmp / "product"
        self.repo.mkdir()
        run_cmd(["git", "init", "-b", "main"], self.repo)
        run_cmd(["git", "config", "user.name", "Tester"], self.repo)
        run_cmd(["git", "config", "user.email", "tester@example.com"], self.repo)
        # Copy only the needed helper scripts + template into .agents/skills/
        for rel in (
            "skills/project-memory/scripts/memory.py",
            "skills/project-memory/scripts/work_graph.py",
            "skills/project-memory/scripts/delivery.py",
            "skills/project-memory/scripts/task_context.py",
            "skills/project-memory/scripts/artifacts.py",
            "skills/project-memory/scripts/mockups.py",
            "skills/pack-doctor/scripts/doctor.py",
            "skills/command-center/scripts/dashboard.py",
            "skills/command-center/assets/template.html",
            "skills/ready-to-merge/scripts/acceptance_guard.py",
            "skills/onboard-codebase/scripts/scan_repo.py",
        ):
            dest = self.repo / ".agents" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dest)
        self.write(
            "AGENTS.md",
            "# AGENTS.md\n\n## This repo\n\n"
            "- **Install:** `npm install`\n"
            "- **Run:** `npm run dev`\n"
            "- **Test:** `npm test`\n"
            "- **Lint:** `npm run lint`\n"
            "- **Typecheck:** `npm run typecheck`\n"
            "- **Build:** `npm run build`\n"
            "- **Guarded acceptance tests:** `tests/**`\n",
        )
        self.write(
            "context/definition-of-done.md",
            "---\ntype: context\ntitle: DoD\ndescription: DoD\nstatus: stable\n"
            "verified:\n  - by: Owner\n    at: '2026-12-08'\n    evidence: chat\n---\n\n"
            "## Delivery profile\n\n- **Delivery tier:** S\n",
        )
        self.commit("Bootstrap test repo")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel: str, content: str) -> Path:
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def commit(self, msg: str) -> str:
        run_cmd(["git", "add", "-A"], self.repo)
        res = run_cmd(["git", "commit", "-m", msg], self.repo)
        self.assertEqual(res.returncode, 0, res.stderr)
        return run_cmd(["git", "rev-parse", "HEAD"], self.repo).stdout.strip()

    def capture(self, payload: dict) -> dict:
        res = run_cmd([sys.executable, MEMORY, "capture", "-"], self.repo, stdin=json.dumps(payload))
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_corrupt_memory_record_caught_by_memory_doctor_and_dashboard(self) -> None:
        rec = self.capture({
            "work": "work:crm",
            "kind": "decision",
            "topic": "D-CRM-01",
            "status": "accepted",
            "source": "doc:decision-rights",
            "summary": "Use shared PostgreSQL workspace.",
        })
        self.commit("Add valid decision")

        # Tamper with the committed record on disk (simulating manual edit)
        rfile = self.repo / ".agents/knowledge/records" / f"{rec['id'].split(':', 1)[1]}.json"
        obj = json.loads(rfile.read_text(encoding="utf-8"))
        obj["paths"]["extra.sql"] = "f:pending-working-tree"
        rfile.write_text(json.dumps(obj, indent=2), encoding="utf-8")

        mchk = run_cmd([sys.executable, MEMORY, "check", "--compact"], self.repo)
        self.assertEqual(mchk.returncode, 1)
        self.assertIn("record ID does not match its content", mchk.stderr)
        mdata = json.loads(mchk.stdout)
        self.assertEqual(len(mdata["corrupt_records"]), 1)
        self.assertEqual(mdata["corrupt_records"][0]["file"], rfile.name)

        dchk = run_cmd([sys.executable, DOCTOR, "check", "--compact"], self.repo)
        ddata = json.loads(dchk.stdout)
        finding_ids = {f["id"] for f in ddata["findings"]}
        self.assertIn("MEMORY_CORRUPT_STORE", finding_ids)

        dclose = run_cmd([sys.executable, DOCTOR, "closeout", "--compact"], self.repo)
        cdata = json.loads(dclose.stdout)
        self.assertEqual(cdata["status"], "needs_closeout")
        self.assertIn("MEMORY_CORRUPT_STORE", {i["id"] for i in cdata["items"]})

        out_html = self.tmp / "cc.html"
        dash = run_cmd([sys.executable, DASHBOARD, "build", "--output", str(out_html)], self.repo)
        self.assertEqual(dash.returncode, 0, dash.stderr)
        summary = json.loads(dash.stdout)
        self.assertGreaterEqual(summary["counts"]["helper_errors"], 1)

    def test_wiki_same_commit_freshness_unpinned_ancestry_and_sync_sources(self) -> None:
        self.write("src/invoices.ts", "export const v = 1\n")
        c1 = self.commit("Add invoices v1")

        # Wiki pinned to c1, then BOTH src/invoices.ts and wiki updated in c2 while wiki still pins c1
        self.write("src/invoices.ts", "export const v = 2\n")
        self.write(
            "docs/wiki/capabilities/invoices.md",
            f"---\ntype: wiki\ntitle: Invoices\ndescription: Invoices guide\nstatus: draft\n"
            f"sources:\n  - path: src/invoices.ts\n    revision: \"{c1[:7]}\"\n---\n\n# Invoices\n",
        )
        self.commit("Update invoices and wiki in same commit")

        val1 = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(val1["stale_sources"], [], "same-commit wiki update should not be flagged stale")

        # Now change src/invoices.ts WITHOUT updating wiki -> must flag stale_sources
        self.write("src/invoices.ts", "export const v = 3\n")
        self.commit("Update invoices without wiki")

        val2 = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(len(val2["stale_sources"]), 1)

        # sync-sources --apply updates the pinned revision cleanly
        sync_res = json.loads(run_cmd([sys.executable, WORK_GRAPH, "sync-sources", "--apply", "--compact"], self.repo).stdout)
        self.assertEqual(sync_res["files_updated"], ["docs/wiki/capabilities/invoices.md"])
        val3 = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(val3["stale_sources"], [])

        # Unpinned wiki source: fresh when committed together, stale when source changes later
        self.write("src/quotes.ts", "export const q = 1\n")
        self.write(
            "docs/wiki/capabilities/quotes.md",
            "---\ntype: wiki\ntitle: Quotes\ndescription: Quotes guide\nstatus: draft\n"
            "sources:\n  - path: src/quotes.ts\n---\n\n# Quotes\n",
        )
        self.commit("Add quotes + unpinned wiki")
        val4 = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(val4["stale_sources"], [])

        self.write("src/quotes.ts", "export const q = 2\n")
        self.commit("Change quotes without updating wiki")
        val5 = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(len(val5["stale_sources"]), 1)
        self.assertEqual(val5["stale_sources"][0]["doc"], "docs/wiki/capabilities/quotes.md")

    def test_reverse_decision_drift_env_local_and_mark_evidence_dedup(self) -> None:
        self.write(".env.example", "DATABASE_URL=postgres://localhost/app\n")
        self.write(".env.local", "DATABASE_URL=postgres://localhost/app\n")
        self.capture({
            "work": "work:crm",
            "kind": "decision",
            "topic": "D-CRM-PDF-1",
            "status": "proposed",
            "summary": "Choose PDF generator library.",
        })
        self.write(
            "docs/tasks/crm-batch.md",
            "---\ntype: task-batch\ntitle: CRM\ndescription: Batch\nstatus: draft\nx-sdlc-id: BATCH-1\nx-sdlc-work: work:crm\n---\n\n"
            "## Open decisions\n\n| Id | Question | Status | Owner | Resolution |\n| --- | --- | --- | --- | --- |\n"
            "| D-CRM-PDF-1 | PDF lib? | resolved | Owner | Use pdfkit |\n\n"
            "## Task 1 — PDF\n\n- **Id:** `TASK-1`\n- **Priority:** high\n- **Status:** ready\n- **Traces to:** R-PDF-001\n- **Evidence:** none\n",
        )
        self.commit("Add resolved spec decision with proposed memory record")

        dchk = json.loads(run_cmd([sys.executable, DOCTOR, "check", "--compact"], self.repo).stdout)
        self.assertNotIn("ENV_EXAMPLE_HINT", {n["id"] for n in dchk.get("notes", [])})

        val = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(len(val["decision_memory_drift"]), 1)
        self.assertEqual(val["decision_memory_drift"][0]["id"], "D-CRM-PDF-1")

        close_strict = json.loads(run_cmd([sys.executable, DOCTOR, "closeout", "--strict", "--compact"], self.repo).stdout)
        self.assertIn("DECISION_MEMORY_DRIFT", {i["id"] for i in close_strict["items"]})

        # Deduplicate repeated mark --evidence
        run_cmd([sys.executable, WORK_GRAPH, "mark", "TASK-1", "--status", "done", "--evidence", "npm test 5/5 passed"], self.repo)
        res2 = json.loads(
            run_cmd([sys.executable, WORK_GRAPH, "mark", "TASK-1", "--status", "done", "--evidence", "npm test 5/5 passed"], self.repo).stdout
        )
        self.assertEqual(len(res2["evidence"]), 1)

    def test_granular_tasks_outline_status_and_task_feature_memory_filters(self) -> None:
        self.write(
            "docs/requirements/quotes.md",
            "---\ntype: requirements\ntitle: Quotes\ndescription: Quotes reqs\nstatus: stable\n"
            "verified:\n  - by: Owner\n    at: '2026-12-08'\n    evidence: chat\n"
            "x-sdlc-id: REQ-QUOTES\nx-sdlc-work: work:crm\n---\n\n"
            "| Id | Statement | Priority | Traces to | Acceptance | Accountable |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| R-QUOTE-001 | Create quote | Must | G-1 | Saved | Owner |\n",
        )
        self.write(
            "docs/tasks/quotes/TASK-QUOTE-01.md",
            "---\ntype: task\ntitle: Build quotes\ndescription: Build quotes\nstatus: draft\n"
            "x-sdlc-id: TASK-QUOTE-01\nx-sdlc-work: work:crm\nx-sdlc-kind: dev\nx-sdlc-track: backend\n"
            "x-sdlc-priority: high\nx-sdlc-task-status: ready\nx-sdlc-covers: [R-QUOTE-001]\n"
            "x-sdlc-files-to-touch: [src/quotes.ts]\nx-sdlc-evidence: []\n---\n\n# TASK-QUOTE-01\n",
        )
        self.write(
            "docs/tasks/quotes/TASK-QUOTE-02.md",
            "---\ntype: task\ntitle: Future quote PDF\ndescription: Rolling wave outline\nstatus: outline\n"
            "x-sdlc-id: TASK-QUOTE-02\nx-sdlc-work: work:crm\nx-sdlc-kind: dev\nx-sdlc-track: backend\n"
            "x-sdlc-priority: medium\nx-sdlc-task-status: outline\nx-sdlc-covers: []\n"
            "x-sdlc-files-to-touch: []\nx-sdlc-evidence: []\n---\n\n# TASK-QUOTE-02\n",
        )
        self.capture({
            "work": "work:crm",
            "task": "TASK-QUOTE-01",
            "feature": "REQ-QUOTES",
            "kind": "implementation",
            "summary": "Implemented quote creation.",
        })
        self.capture({
            "work": "work:crm",
            "task": "TASK-OTHER-99",
            "feature": "REQ-OTHER",
            "kind": "implementation",
            "summary": "Unrelated task work.",
        })
        path = "docs/requirements/quotes.md"
        validation = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--compact"], self.repo).stdout)
        digest = validation["approval_digests"][path]
        self.write(path, (self.repo / path).read_text().replace("    evidence:", f"    revision: {digest}\n    evidence:"))
        self.commit("Add granular tasks and task-scoped memory")

        val = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertEqual(val["errors"], [])

        nxt = json.loads(run_cmd([sys.executable, WORK_GRAPH, "next", "--json"], self.repo).stdout)
        ready_ids = [t["id"] for t in nxt["ready"]]
        self.assertEqual(ready_ids, ["TASK-QUOTE-01"])

        tlog = json.loads(run_cmd([sys.executable, MEMORY, "log", "--task", "TASK-QUOTE-01", "--compact"], self.repo).stdout)
        self.assertEqual(tlog["count"], 1)
        self.assertEqual(tlog["entries"][0]["task"], "TASK-QUOTE-01")
        self.assertEqual(tlog["entries"][0]["feature"], "REQ-QUOTES")

        flog = json.loads(run_cmd([sys.executable, MEMORY, "log", "--feature", "REQ-QUOTES", "--compact"], self.repo).stdout)
        self.assertEqual(flog["count"], 1)

        pkt = json.loads(run_cmd([sys.executable, WORK_GRAPH, "packet", "TASK-QUOTE-01", "--format", "json"], self.repo).stdout)
        self.assertTrue(pkt["memory"] and pkt["memory"].get("task_records"))
        self.assertEqual(len(pkt["memory"]["task_records"]), 1)

        # S1 bug tagged via `task:` blocks marking that task done
        self.capture({
            "work": "work:crm",
            "task": "TASK-QUOTE-01",
            "kind": "issue",
            "severity": "S1",
            "category": "bug",
            "summary": "Duplicate conversion race.",
        })
        self.commit("Record S1 bug on task field")
        stopped = run_cmd([sys.executable, WORK_GRAPH, "mark", "TASK-QUOTE-01", "--status", "done", "--evidence", "tests passed"], self.repo)
        self.assertEqual(stopped.returncode, 1)
        self.assertIn("S1/S2", stopped.stderr)
        val_bug = json.loads(run_cmd([sys.executable, WORK_GRAPH, "validate", "--json"], self.repo).stdout)
        self.assertFalse(any("cannot be 'done'" in e for e in val_bug["errors"]))

    def test_static_only_tests_conditional_skips_coherence_and_scan_repo(self) -> None:
        self.write(
            "package.json",
            json.dumps({
                "name": "crm",
                "dependencies": {
                    "@tanstack/react-start": "1.170.0",
                    "drizzle-orm": "0.45.4",
                    "better-auth": "1.7.29",
                    "tailwindcss": "4.3.5",
                },
                "devDependencies": {"vitest": "5.1.2"},
            }),
        )
        self.write("src/lib/utils.ts", "export const cn = (s: string) => s\n")
        self.write("src/server/a.ts", "import { cn } from '../lib/utils'\nexport const a = () => cn('a')\n")
        self.write("src/server/b.ts", "import { a } from './a'\nexport const b = () => a()\n")
        self.write("docs/mockups/a.js", "console.log('a')\n")
        self.write("docs/mockups/b.js", "console.log('b')\n")
        self.write(
            "docs/requirements/auth.md",
            "---\ntype: requirements\ntitle: Auth\ndescription: Auth reqs\nstatus: stable\n"
            "verified:\n  - by: Owner\n    at: '2026-12-08'\n    evidence: chat\n"
            "x-sdlc-id: REQ-AUTH\nx-sdlc-work: work:crm\n---\n\n"
            "| Id | Statement | Priority | Traces to | Acceptance | Accountable |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| R-AUTH-001 | Deny signed out | Must | G-1 | Redirects | Owner |\n"
            "| R-AUTH-002 | Allow member | Must | G-1 | Opens shell | Owner |\n",
        )
        self.write(
            "docs/tasks/auth-batch.md",
            "---\ntype: task-batch\ntitle: Auth\ndescription: Auth tasks\nstatus: draft\nx-sdlc-id: BATCH-AUTH\nx-sdlc-work: work:crm\n---\n\n"
            "## Task 1 — Auth\n\n- **Id:** `TASK-AUTH-01`\n- **Priority:** high\n- **Status:** done\n"
            "- **Traces to:** R-AUTH-001 R-AUTH-002\n- **Evidence:** npm test passed\n",
        )
        # Static-only grep test (no app imports) for R-AUTH-001
        self.write(
            "tests/access-control.test.ts",
            "import { readFileSync } from 'node:fs'\n"
            "import { describe, expect, it } from 'vitest'\n"
            "describe('auth', () => {\n"
            "  it('[R-AUTH-001] checks string', () => {\n"
            "    const src = readFileSync('src/server/a.ts', 'utf8')\n"
            "    expect(src).toContain('cn')\n"
            "  })\n"
            "})\n",
        )
        # Real behavioral test (imports ../src/server/b) with conditional skip for R-AUTH-002
        self.write(
            "tests/server.test.ts",
            "import { describe, expect, it } from 'vitest'\n"
            "import { b } from '../src/server/b'\n"
            "const integrationDescribe = process.env.DATABASE_URL ? describe : describe.skip\n"
            "integrationDescribe('server', () => {\n"
            "  it('[R-AUTH-002] executes b', () => { expect(b()).toBe('a') })\n"
            "})\n",
        )
        # Living-doc / context drift fixtures
        self.write(
            "context/environments.md",
            "---\ntype: context\ntitle: Env\ndescription: Env\nstatus: draft\n---\n\n"
            "| dev | Local | Owner | n/a — no runnable app scaffold yet | local |\n",
        )
        self.write(
            "docs/wiki/capabilities/_index.md",
            "---\ntype: wiki\ntitle: Matrix\ndescription: Matrix\nstatus: draft\n---\n\n"
            "| Cap | Status |\n| --- | --- |\n| Auth | `Live` |\n",
        )
        self.write(
            "docs/wiki/index.md",
            "---\ntype: wiki\ntitle: Home\ndescription: Home\nstatus: draft\n---\n\n"
            "- **Current lifecycle stage:** Greenfield Seed\n",
        )
        self.commit("Add tests, wiki, and context fixtures")

        cov_proc = run_cmd([sys.executable, WORK_GRAPH, "coverage", "--strict", "--compact"], self.repo)
        self.assertEqual(cov_proc.returncode, 1)
        cov = json.loads(cov_proc.stdout)
        self.assertEqual(cov["must_static_only"], ["R-AUTH-001"])
        self.assertEqual([e["file"] for e in cov["static_only_tests"]], ["tests/access-control.test.ts"])

        pend = json.loads(run_cmd([sys.executable, ACCEPTANCE, "pending-summary", "--all-tests", "--compact"], self.repo).stdout)
        self.assertEqual(len(pend["conditional_skips"]), 1)
        self.assertEqual(pend["conditional_skips"][0]["file"], "tests/server.test.ts")
        self.assertIn("R-AUTH-002", pend["conditional_skips"][0]["requirements"])

        close_strict = json.loads(run_cmd([sys.executable, DOCTOR, "closeout", "--strict", "--compact"], self.repo).stdout)
        item_ids = {i["id"] for i in close_strict["items"]}
        note_ids = {n["id"] for n in close_strict["notes"]}
        self.assertIn("STATIC_ONLY_TESTS", item_ids)
        self.assertIn("CONTEXT_SCAFFOLD_DRIFT", item_ids)
        self.assertIn("WIKI_HOME_DRIFT", item_ids)
        self.assertIn("BATCH_STATUS_DRIFT", note_ids)

        scan = json.loads(run_cmd([sys.executable, SCAN_REPO, "scan", "--compact"], self.repo).stdout)
        self.assertNotIn("src/server", scan["untested_areas"])
        self.assertNotIn("docs", scan["untested_areas"])
        self.assertFalse(any(e["to_area"] == "src/lib" for e in scan["surprising_connections"]))
        comps = {sv["component"] for sv in scan["resource_clues"]["stack_versions"]}
        self.assertTrue({"@tanstack/react-start", "drizzle-orm", "better-auth", "tailwindcss", "vitest"} <= comps, comps)


if __name__ == "__main__":
    unittest.main()
