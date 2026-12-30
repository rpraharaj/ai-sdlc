#!/usr/bin/env python3
"""Unit and integration tests for Hindsight-inspired memory, search, provenance, hooks, and eval enhancements."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEMORY = ROOT / "skills/project-memory/scripts/memory.py"
WORK_GRAPH = ROOT / "skills/project-memory/scripts/work_graph.py"
DOCTOR = ROOT / "skills/pack-doctor/scripts/doctor.py"
DASHBOARD = ROOT / "skills/command-center/scripts/dashboard.py"
INSTALL_PACK = ROOT / "scripts/install-pack.py"
LIVE_EVALS = ROOT / "scripts/run-live-evals.py"


def run_cmd(cmd: list[str], cwd: Path, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def init_git_repo(repo: Path) -> None:
    run_cmd(["git", "init", "-b", "main"], repo)
    run_cmd(["git", "config", "user.name", "Test User"], repo)
    run_cmd(["git", "config", "user.email", "test@example.com"], repo)
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    run_cmd(["git", "add", "."], repo)
    run_cmd(["git", "commit", "-m", "initial commit"], repo)


class HindsightEnhancementsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ai-sdlc-hindsight-"))
        init_git_repo(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def mem(self, *args: str, data: dict | None = None, expect: int = 0) -> subprocess.CompletedProcess[str]:
        stdin_text = json.dumps(data) if data is not None else None
        proc = run_cmd([sys.executable, str(MEMORY), *args], self.tmp, stdin_text=stdin_text)
        self.assertEqual(proc.returncode, expect, f"memory.py {args} failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}")
        return proc

    def wg(self, *args: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
        proc = run_cmd([sys.executable, str(WORK_GRAPH), *args, "--root", str(self.tmp)], self.tmp)
        self.assertEqual(proc.returncode, expect, f"work_graph.py {args} failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}")
        return proc

    def test_phase1_memory_defense_blocks_redacts_and_guards_exclusions(self) -> None:
        # Synthesize fake secrets dynamically so static scanners never see real tokens in test source.
        gh_tok = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        ant_key = "sk-ant-" + "api03_" + "x" * 24
        pg_url = "postgresql://" + "admin:superSecret99@db.internal:5432/prod"
        jwt_tok = "eyJhbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0." + "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        ssn = "123-" + "45-" + "6789"
        valid_luhn_cc = "4532-0151-1283-0366"
        invalid_luhn_id = "4532-0151-1283-0367"

        # Each secret/PII pattern is rejected by default without echoing the raw secret
        for label, sample in (
            ("github_token", f"Used {gh_tok} in CI"),
            ("anthropic_key", f"Found {ant_key} in env"),
            ("db_url_postgres", f"Connected to {pg_url} during debug"),
            ("jwt", f"Token {jwt_tok} expired"),
            ("ssn_us", f"Customer SSN {ssn} leaked"),
            ("credit_card", f"Card {valid_luhn_cc} failed"),
        ):
            with self.subTest(pattern=label):
                proc = self.mem("capture", "-", data={
                    "work": "work:sec-1", "kind": "issue", "summary": sample,
                }, expect=1)
                self.assertIn(label, proc.stderr)
                self.assertNotIn(gh_tok, proc.stderr)
                self.assertNotIn(ant_key, proc.stderr)
                self.assertNotIn(pg_url, proc.stderr)

        # Non-Luhn 16-digit ID must NOT false-positive as credit card
        ok = json.loads(self.mem("capture", "-", data={
            "work": "work:sec-1", "kind": "checkpoint", "summary": f"Order batch {invalid_luhn_id} processed.",
        }).stdout)
        self.assertIn(invalid_luhn_id, ok["data"]["summary"])

        # --redact emits typed [REDACTED:<type>] for secrets/SSN/cards and preserves [redacted] for email
        redacted = json.loads(self.mem("capture", "--redact", "-", data={
            "work": "work:sec-2",
            "kind": "checkpoint",
            "summary": f"Rotations: {gh_tok}, {pg_url}, {jwt_tok}, email dev@example.com, card {valid_luhn_cc}.",
        }).stdout)
        summary = redacted["data"]["summary"]
        self.assertIn("[REDACTED:github_token]", summary)
        self.assertIn("[REDACTED:db_url_postgres]", summary)
        self.assertIn("[REDACTED:jwt]", summary)
        self.assertIn("[REDACTED:credit_card]", summary)
        self.assertIn("[redacted]", summary)
        self.assertNotIn(gh_tok, summary)
        self.assertNotIn(pg_url, summary)

        # --exclude-pattern allows PII exclusion (ssn_us), but refuses credential exclusion (github_token)
        allowed_ssn = json.loads(self.mem("capture", "--exclude-pattern", "ssn_us", "-", data={
            "work": "work:sec-3", "kind": "checkpoint", "summary": f"Synthetic fixture code {ssn}.",
        }).stdout)
        self.assertIn(ssn, allowed_ssn["data"]["summary"])

        refused = self.mem("capture", "--exclude-pattern", "github_token", "-", data={
            "work": "work:sec-4", "kind": "checkpoint", "summary": "Should refuse excluding credential pattern.",
        }, expect=1)
        self.assertIn("cannot exclude credential/secret pattern", refused.stderr)

        # doctor.py & dashboard.py detect newly synced secret patterns (e.g. Anthropic key)
        (self.tmp / "context").mkdir(exist_ok=True)
        (self.tmp / "context/resources.yaml").write_text(
            f"version: 1\nmcps:\n  - name: bad\n    note: {ant_key}\n",
            encoding="utf-8",
        )
        doc_out = json.loads(run_cmd([sys.executable, str(DOCTOR), "check", "--root", str(self.tmp), "--compact"], self.tmp).stdout)
        codes = {f["id"] for f in doc_out["findings"]}
        self.assertIn("RESOURCES_SECRET_DETECTED", codes)

        (self.tmp / "docs").mkdir(exist_ok=True)
        (self.tmp / "docs/notes.md").write_text(f"# Notes\n\nLeaked: {ant_key} and {jwt_tok}\n", encoding="utf-8")
        dash_html = self.tmp / ".agents/cache/command-center.html"
        dash_proc = run_cmd([sys.executable, str(DASHBOARD), "build", "--root", str(self.tmp), "--output", str(dash_html)], self.tmp)
        self.assertEqual(dash_proc.returncode, 0, dash_proc.stderr)
        rendered = dash_html.read_text(encoding="utf-8")
        self.assertNotIn(ant_key, rendered)
        self.assertNotIn(jwt_tok, rendered)
        self.assertTrue("<REDACTED>" in rendered or "\\u003cREDACTED\\u003e" in rendered)

    def test_phase2_hybrid_search_rrf_and_work_graph_search(self) -> None:
        (self.tmp / "context").mkdir(exist_ok=True)
        (self.tmp / "context/decision-rights.md").write_text("# Decision rights\n\n| Decision | Owner |\n| --- | --- |\n| Architecture | Lead |\n", encoding="utf-8")
        (self.tmp / "src").mkdir(exist_ok=True)
        (self.tmp / "src/billing.py").write_text("def round_cents(x): return x\n", encoding="utf-8")
        run_cmd(["git", "add", "."], self.tmp)
        run_cmd(["git", "commit", "-m", "add billing"], self.tmp)

        dec = json.loads(self.mem("capture", "-", data={
            "work": "work:billing-1",
            "kind": "decision",
            "topic": "invoice-rounding",
            "status": "accepted",
            "source": "file:context/decision-rights.md",
            "summary": "Use banker half-to-even rounding in minor integer cents for every invoice line.",
            "reason": "Ledger reconciliation requires exact penny parity.",
            "paths": ["src/billing.py"],
        }).stdout)
        self.mem("capture", "-", data={
            "work": "work:billing-1",
            "kind": "issue",
            "severity": "S3",
            "category": "bug",
            "summary": "Tax discount subtotal differed by one cent on multi-currency invoices.",
            "paths": ["src/billing.py"],
        })
        self.mem("capture", "-", data={
            "work": "work:ui-1",
            "kind": "checkpoint",
            "summary": "Adjusted sidebar hover contrast tokens.",
        })

        # Hybrid search ranks billing decision at top with BM25 + graph + temporal signals
        srch = json.loads(self.mem("search", "banker rounding invoice cents", "--active-only", "--budget", "1500", "--compact").stdout)
        self.assertGreaterEqual(srch["returned"], 1)
        self.assertEqual(srch["results"][0]["id"], dec["id"])
        self.assertIn("bm25", srch["results"][0]["signals"])

        # Markdown rendering works cleanly
        md = self.mem("search", "banker rounding", "--format", "markdown").stdout
        self.assertIn("# Project Memory Search", md)
        self.assertIn("invoice-rounding", md)

        # memory.py context falls back to BM25 for multi-word natural queries
        ctx = json.loads(self.mem("context", "banker rounding cents", "--compact").stdout)
        node_ids = {n["id"] for n in ctx["nodes"]}
        self.assertIn(dec["id"], node_ids)

        # work_graph.py search across OKF docs (wiki + solution + ADR)
        (self.tmp / "docs/wiki/capabilities").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/solutions").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/wiki/capabilities/billing.md").write_text(
            "---\n"
            "type: wiki\n"
            'title: "Capability: Billing & Retries"\n'
            'description: "Invoice rounding and webhook retry rules."\n'
            "status: draft\n"
            "tags: [wiki, capability, billing]\n"
            "sources:\n"
            '  - path: "src/billing.py"\n'
            "generated:\n"
            '  by: "test"\n'
            '  at: "2026-12-11"\n'
            "verified: []\n"
            'x-sdlc-id: "WIKI-CAP-BILLING"\n'
            'x-sdlc-answers: "How does billing retry failed webhooks and round invoices?"\n'
            "---\n\n"
            "# Billing\n\n"
            "| Rule ID | Business Rule | Verification | Source |\n"
            "| --- | --- | --- | --- |\n"
            "| `BR-BILL-01` | Retry only 408, 429, and 5xx webhooks with exponential backoff. | `EXTRACTED` | `src/billing.py` |\n",
            encoding="utf-8",
        )
        (self.tmp / "docs/solutions/ui-toast.md").write_text(
            "---\n"
            "type: solution\n"
            'title: "Toast portal z-index"\n'
            'description: "Keep toast notifications above modals."\n'
            "status: draft\n"
            "tags: [ui]\n"
            "sources: []\n"
            "generated:\n"
            '  by: "test"\n'
            '  at: "2026-12-11"\n'
            "verified: []\n"
            "---\n\nUse z-index 60 for toast portals.\n",
            encoding="utf-8",
        )
        wg_srch = json.loads(self.wg("search", "retry webhook backoff", "--types", "wiki,solution", "--compact").stdout)
        self.assertEqual(wg_srch["returned"], 1)
        self.assertEqual(wg_srch["results"][0]["path"], "docs/wiki/capabilities/billing.md")
        self.assertIn("BR-BILL-01", wg_srch["results"][0]["matched_ids"])
        self.assertIn("How does billing retry", wg_srch["results"][0]["answers"])

    def test_phase3_lesson_evolution_branch_provenance_and_export_tree(self) -> None:
        # Lesson evolution with refines + proof counts + similar_topics hint
        l1 = json.loads(self.mem("capture", "-", data={
            "work": "work:w1",
            "kind": "lesson",
            "topic": "vitest-db-isolation",
            "summary": "Avoid sharing one SQLite file across Vitest workers.",
        }).stdout)
        l2 = json.loads(self.mem("capture", "-", data={
            "work": "work:w2",
            "kind": "lesson",
            "topic": "vitest-db-isolation",
            "summary": "Give each Vitest worker a per-worker temp SQLite DB and clean up in afterAll.",
            "refines": [l1["id"]],
        }).stdout)
        self.assertEqual(l2["data"]["refines"], [l1["id"]])

        # Near-duplicate topic capture returns non-persisted similar_topics hint while keeping SHA-256 intact
        l_near = json.loads(self.mem("capture", "-", data={
            "work": "work:w3",
            "kind": "lesson",
            "topic": "db-isolation-vitest",
            "summary": "Use isolated test databases per worker.",
        }).stdout)
        self.assertTrue(l_near.get("similar_topics"))
        self.assertEqual(l_near["similar_topics"][0]["topic"], "vitest-db-isolation")
        # Record integrity check still passes (hint was NOT persisted into the SHA-256 record file)
        self.mem("check", "--compact")

        lessons = json.loads(self.mem("lessons", "--min-confirmations", "2", "--compact").stdout)
        iso = next(les for les in lessons["lessons"] if les["topic"] == "vitest-db-isolation")
        self.assertEqual(iso["confirmations"], 2)
        self.assertEqual(iso["evolution_count"], 2)
        self.assertEqual(len(iso["history"]), 2)
        self.assertTrue(lessons["similar_topics"])

        resume_md = self.mem("resume", "--format", "markdown").stdout
        self.assertIn("(confirmed: 2 works)", resume_md)

        # Branch provenance: create a commit + record on an unmerged branch, then return to main
        run_cmd(["git", "add", "."], self.tmp)
        run_cmd(["git", "commit", "-m", "main lessons"], self.tmp)
        run_cmd(["git", "checkout", "-b", "feature/experiment"], self.tmp)
        (self.tmp / "exp.txt").write_text("experiment\n", encoding="utf-8")
        run_cmd(["git", "add", "exp.txt"], self.tmp)
        run_cmd(["git", "commit", "-m", "exp commit"], self.tmp)
        exp_rec = json.loads(self.mem("capture", "-", data={
            "work": "work:exp-1",
            "kind": "decision",
            "topic": "experimental-cache",
            "status": "proposed",
            "summary": "Try in-memory LRU cache before Redis.",
        }).stdout)
        # Keep the record file on disk (simulating shared store / cherry-picked record) and switch back to main
        run_cmd(["git", "checkout", "main"], self.tmp)

        log_all = json.loads(self.mem("log", "--kind", "decisions", "--compact").stdout)
        exp_entry = next(e for e in log_all["entries"] if e["id"] == exp_rec["id"])
        self.assertEqual(exp_entry["branch_status"], "other_branch")

        log_merged = json.loads(self.mem("log", "--kind", "decisions", "--branch-scope", "merged", "--compact").stdout)
        self.assertNotIn(exp_rec["id"], [e["id"] for e in log_merged["entries"]])

        # Deterministic OKF export-tree
        tree = json.loads(self.mem("export-tree", "--out", ".agents/cache/memory-tree", "--compact").stdout)
        self.assertGreaterEqual(tree["file_count"], 3)
        self.assertTrue((self.tmp / ".agents/cache/memory-tree/index.md").is_file())
        self.assertTrue((self.tmp / ".agents/cache/memory-tree/lessons/vitest-db-isolation.md").is_file())
        self.assertIn("Evolution history", (self.tmp / ".agents/cache/memory-tree/lessons/vitest-db-isolation.md").read_text(encoding="utf-8"))

        # Path escape refused
        self.mem("export-tree", "--out", "../escape-dir", expect=1)

    def test_phase4_compaction_hooks_pinned_context_packet_hierarchy_and_wiki_check(self) -> None:
        # Install starter + claude/codex/cursor hooks into a clean repo
        install_target = Path(tempfile.mkdtemp(prefix="ai-sdlc-hooks-"))
        try:
            init_git_repo(install_target)
            # Copy source skills manually or run install-pack only when source is clean; test hook template files directly
            for rel in (
                "adapters/claude/hooks-example.json",
                "adapters/codex/hooks-example.json",
                "adapters/cursor/hooks-example.json",
            ):
                parsed = json.loads((ROOT / rel).read_text(encoding="utf-8"))
                raw = json.dumps(parsed)
                self.assertIn("work_graph.py status --brief", raw)
        finally:
            shutil.rmtree(install_target, ignore_errors=True)

        # Setup pinned session_context, wiki page, solution, task, and circular wiki page
        (self.tmp / "context").mkdir(exist_ok=True)
        (self.tmp / "src").mkdir(exist_ok=True)
        (self.tmp / "src/orders.py").write_text("def place_order(): return True\n", encoding="utf-8")
        (self.tmp / "docs/wiki/capabilities").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/wiki/personas").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/solutions").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/tasks").mkdir(parents=True, exist_ok=True)

        (self.tmp / "docs/wiki/index.md").write_text(
            "---\ntype: wiki\ntitle: \"Wiki Home\"\ndescription: \"Overview.\"\nstatus: draft\ntags: [wiki, overview]\nsources: []\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\n---\n\n# Wiki Home\n",
            encoding="utf-8",
        )
        (self.tmp / "docs/wiki/personas/engineering.md").write_text(
            "---\ntype: wiki\ntitle: \"Eng Guide\"\ndescription: \"Guide.\"\nstatus: draft\ntags: [wiki, persona]\nsources:\n  - path: \"docs/wiki/index.md\"\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\n---\n\n# Eng Guide\n",
            encoding="utf-8",
        )
        (self.tmp / "docs/wiki/capabilities/orders.md").write_text(
            "---\ntype: wiki\ntitle: \"Orders\"\ndescription: \"Order rules.\"\nstatus: draft\ntags: [wiki, capability]\nsources:\n  - path: \"src/orders.py\"\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\nx-sdlc-applies-to: [\"src/orders.py\"]\nx-sdlc-answers: \"How are orders validated?\"\n---\n\n# Orders\n\nOrders require positive quantity.\n",
            encoding="utf-8",
        )
        # Circular capability wiki page citing only another wiki page -> must warn
        (self.tmp / "docs/wiki/capabilities/circular.md").write_text(
            "---\ntype: wiki\ntitle: \"Circular\"\ndescription: \"Bad circular wiki.\"\nstatus: draft\ntags: [wiki, capability]\nsources:\n  - path: \"docs/wiki/capabilities/orders.md\"\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\n---\n\n# Circular\n",
            encoding="utf-8",
        )
        (self.tmp / "docs/solutions/orders-lock.md").write_text(
            "---\ntype: solution\ntitle: \"Order idempotency lock\"\ndescription: \"Use unique key.\"\nstatus: draft\ntags: [orders]\nsources: []\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\nx-sdlc-applies-to: [\"src/orders.py\"]\n---\n\nAlways enforce unique order_key.\n",
            encoding="utf-8",
        )
        (self.tmp / "context/definition-of-done.md").write_text(
            "---\ntype: context\ntitle: Orders\nstatus: stable\nverified:\n  - by: Fixture\n"
            "    at: 2026-12-11\n    evidence: review:fixture\n---\n- **Delivery tier:** S\n",
            encoding="utf-8",
        )
        (self.tmp / "docs/tasks/TASK-ORD-01.md").write_text(
            "---\ntype: task\ntitle: \"Add order validation\"\ndescription: \"Validate order lines.\"\nstatus: draft\ntags: [orders]\nsources: []\ngenerated:\n  by: \"test\"\n  at: \"2026-12-11\"\nverified: []\nx-sdlc-id: \"TASK-ORD-01\"\nx-sdlc-work: \"work:orders\"\nx-sdlc-task-status: ready\nx-sdlc-priority: high\nx-sdlc-files-to-touch: [\"src/orders.py\"]\n---\n\nImplement positive quantity check.\n",
            encoding="utf-8",
        )
        (self.tmp / "context/resources.yaml").write_text(
            "version: 1\nsession_context:\n  - path: docs/wiki/index.md\n",
            encoding="utf-8",
        )
        run_cmd(["git", "add", "."], self.tmp)
        run_cmd(["git", "commit", "-m", "add wiki, task, pinned context"], self.tmp)

        # doctor.py accepts valid session_context cleanly
        doc_ok = json.loads(run_cmd([sys.executable, str(DOCTOR), "check", "--root", str(self.tmp), "--compact"], self.tmp).stdout)
        self.assertNotIn("RESOURCES_YAML_INVALID", {f["id"] for f in doc_ok["findings"]})
        self.assertNotIn("RESOURCES_PATH_MISSING", {f["id"] for f in doc_ok["findings"]})

        # work_graph.py validate warns on circular capability wiki page, NOT on persona guide
        val = json.loads(self.wg("validate", "--compact").stdout)
        self.assertTrue(any("circular.md" in w and "only other wiki pages" in w for w in val["warnings"]))
        self.assertFalse(any("personas/engineering.md" in w and "only other wiki pages" in w for w in val["warnings"]))

        # status --brief includes pinned read_first and stays compact (< 400 tokens ~ 1600 chars)
        brief = self.wg("status", "--brief").stdout
        self.assertIn("[ai-sdlc session brief]", brief)
        self.assertIn("read_first: docs/wiki/index.md", brief)
        self.assertLess(len(brief), 1600)

        # packet includes pinned context in read_first + Tier 1 wiki + Tier 2 solutions
        pkt = json.loads(self.wg("packet", "TASK-ORD-01", "--format", "json").stdout)
        self.assertIn("docs/wiki/index.md", pkt["pinned_session_context"])
        self.assertEqual(pkt["read_first"][0], "docs/wiki/index.md")
        self.assertEqual(pkt["matching_wiki"][0]["path"], "docs/wiki/capabilities/orders.md")
        self.assertEqual(pkt["matching_solutions"][0]["path"], "docs/solutions/orders-lock.md")

        pkt_md = self.wg("packet", "TASK-ORD-01", "--format", "markdown").stdout
        self.assertIn("## Tier 1 — Curated wiki & business rules", pkt_md)
        self.assertIn("## Tier 2 — Confirmed solutions & repo lessons", pkt_md)

        # Verify compaction-aware hook templates install cleanly via setup_hooks for claude, codex, cursor
        import importlib.util
        spec = importlib.util.spec_from_file_location("install_pack_mod", str(ROOT / "scripts/install-pack.py"))
        assert spec is not None and spec.loader is not None
        inst_mod = importlib.util.module_from_spec(spec)
        if str(ROOT / "scripts") not in sys.path:
            sys.path.insert(0, str(ROOT / "scripts"))
        spec.loader.exec_module(inst_mod)
        hook_target = self.tmp / "hook-target"
        hook_target.mkdir()
        created: list[Path] = []
        notes, owned = inst_mod.setup_hooks(hook_target, ["claude", "codex", "cursor"], apply=True, created=created)
        self.assertTrue(notes)
        for rel in (
            ".claude/ai-sdlc-hooks.example.json",
            ".codex/ai-sdlc-hooks.example.json",
            ".cursor/ai-sdlc-hooks.example.json",
            ".githooks/pre-commit",
        ):
            self.assertIn(rel, owned)
            self.assertTrue((hook_target / rel).is_file(), f"missing {rel}")
        claude_hooks = json.loads((hook_target / ".claude/ai-sdlc-hooks.example.json").read_text(encoding="utf-8"))
        self.assertEqual(claude_hooks["hooks"]["SessionStart"][0]["matcher"], "startup|resume|compact")
        codex_hooks = json.loads((hook_target / ".codex/ai-sdlc-hooks.example.json").read_text(encoding="utf-8"))
        self.assertIn("SessionStart", codex_hooks["hooks"])
        cursor_hooks = json.loads((hook_target / ".cursor/ai-sdlc-hooks.example.json").read_text(encoding="utf-8"))
        self.assertIn("sessionStart", cursor_hooks["hooks"])

    def test_phase5_memory_stats_and_continuity_evals(self) -> None:
        self.mem("capture", "-", data={
            "work": "work:st-1",
            "kind": "lesson",
            "topic": "retry-jitter",
            "summary": "Add 10% jitter to retry timers.",
        })
        stats = json.loads(self.mem("stats", "--compact").stdout)
        self.assertEqual(stats["total_records"], 1)
        self.assertEqual(stats["by_kind"].get("lesson"), 1)
        self.assertEqual(stats["active_lessons"], 1)
        self.assertIn("capture_coverage_pct", stats)

        # Offline continuity eval dry-run + zero-CDN HTML report
        html_out = self.tmp / "eval-report.html"
        proc = run_cmd(
            [sys.executable, str(LIVE_EVALS), "--mode", "continuity", "--dry-run", "--html", str(html_out), "--compact"],
            ROOT,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["continuity_total"], 6)
        self.assertEqual(report["summary"]["continuity_passed"], 6)
        html_txt = html_out.read_text(encoding="utf-8")
        self.assertIn("Memory Continuity", html_txt)
        self.assertNotIn("https://", html_txt)


if __name__ == "__main__":
    unittest.main()
