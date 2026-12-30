#!/usr/bin/env python3
"""Exercise command-center dashboard generation, secret redaction, and live serve mode."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "skills/command-center/scripts/dashboard.py"
MEMORY = ROOT / "skills/project-memory/scripts/memory.py"
ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}


def extract_embedded_json(html: str) -> dict:
    m = re.search(r'<script id="cc-data" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        raise AssertionError("embedded cc-data script tag not found")
    return json.loads(m.group(1).replace("<\\/", "</"))


class CommandCenterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ai-sdlc-cc-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-b", "main", "-q")
        self.write("src/util.py", "def fmt(x): return str(x)\n")
        self.write("src/app.py", "from src.util import fmt\nprint(fmt(1))\n")
        self.write("AGENTS.md", "# AGENTS\n")
        self.write(
            "docs/discover/vision.md",
            "---\ntype: vision\ntitle: \"Acme Vision\"\nstatus: stable\nverified:\n  - by: \"owner\"\n    at: \"2026-01-01\"\n---\n\n# Acme Vision\n\nBuild fast.\n",
        )
        self.write(
            "docs/shape/requirements.md",
            "---\ntype: requirements\ntitle: \"Core Requirements\"\nstatus: stable\nverified:\n  - by: \"owner\"\n    at: \"2026-01-01\"\n---\n\n| Id | Statement |\n| --- | --- |\n| R-1 | Authenticate user |\n| R-2 | Export CSV |\n",
        )
        self.write(
            "docs/tasks/T-01.md",
            "---\ntype: task\ntitle: \"Auth login\"\nstatus: stable\nx-sdlc-id: T-01\nx-sdlc-task-status: done\nx-sdlc-track: backend\nx-sdlc-covers: [R-1]\nx-sdlc-evidence: [\"pytest passed\"]\nverified:\n  - by: \"owner\"\n    at: \"2026-01-01\"\n---\n\n# T-01\n",
        )
        self.write(
            "docs/tasks/T-02.md",
            "---\ntype: task\ntitle: \"CSV export\"\nstatus: draft\nx-sdlc-id: T-02\nx-sdlc-task-status: ready\nx-sdlc-track: backend\nx-sdlc-depends-on: [T-01]\nx-sdlc-covers: [R-2]\n---\n\n# T-02\n",
        )
        self.write(
            "DESIGN.md",
            "---\ntype: design-system\ntitle: \"Acme Design System\"\nstatus: draft\n---\n\n# Design System\n\nTokens.\n",
        )
        self.write(
            "context/resources.yaml",
            "version: 1\npackage_registries:\n  - ecosystem: npm\n    name: corp-npm\n    url: https://npm.corp.example\n    public_allowed: no\nstack_boundaries:\n  - component: python\n    version: \"3.12\"\n    policy: pinned\n    license_policy: open-source-first\n",
        )
        self.git("add", ".")
        self.git("commit", "-qm", "Initial repo setup")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.root, text=True, encoding="utf-8", errors="replace", stderr=subprocess.STDOUT, timeout=15, env=ENV,
        )

    def write(self, rel: str, text: str):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def capture(self, payload: dict):
        proc = subprocess.run(
            [sys.executable, str(MEMORY), "capture", "-"],
            cwd=self.root, input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def test_builds_offline_command_center_with_pipeline_tasks_memory_and_resources(self):
        self.capture({
            "work": "work:auth", "kind": "checkpoint", "summary": "Completed login.",
            "status": "in_progress", "next_step": "Implement CSV streaming export.",
        })
        self.capture({
            "work": "work:auth", "kind": "issue", "summary": "CSV header quotes misaligned.",
            "severity": "S3", "category": "bug",
        })
        self.capture({
            "work": "work:auth", "kind": "decision", "topic": "csv-lib",
            "summary": "Use Python stdlib csv module.", "status": "accepted", "source": "answer:arch",
        })
        self.capture({"work": "work:auth", "kind": "question", "summary": "Should CSV include BOM?"})

        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root), "--compact"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        summary = json.loads(proc.stdout)
        out = Path(summary["output"])
        self.assertTrue(out.is_file())
        self.assertTrue(out.as_posix().endswith(".agents/cache/command-center.html"))

        html = out.read_text(encoding="utf-8")
        # Offline / zero external CDN invariant
        for forbidden in ("fonts.googleapis.com", "unpkg.com", "cdn.jsdelivr.net", "cdnjs.cloudflare.com"):
            self.assertNotIn(forbidden, html)

        data = extract_embedded_json(html)
        self.assertEqual(data["meta"]["mode"], "snapshot")
        self.assertEqual(len(data["work_graph"]["tasks"]), 2)
        self.assertEqual(data["work_graph"]["coverage"]["completed"], 1)
        self.assertEqual(data["work_graph"]["coverage"]["verified"], 0)
        self.assertFalse(data["delivery"]["verification"]["verified"])
        self.assertIn("Delivery status", html)
        self.assertIn("Context health", html)
        self.assertEqual(data["quality"]["context_health"]["memory_errors"], [])
        self.assertEqual(data["quality"]["context_health"]["orphaned_requirements"], [])
        self.assertEqual(data["work_graph"]["coverage"]["covered"], 2)
        self.assertEqual(data["resume"]["latest_checkpoints"][0]["next_step"], "Implement CSV streaming export.")
        self.assertEqual(len(data["resume"]["open_bugs"]), 1)
        self.assertEqual(len(data["resume"]["open_questions"]), 1)
        self.assertEqual(len(data["resume"]["active_decisions"]), 1)
        self.assertEqual(data["resources"]["stack_boundaries"][0]["component"], "python")
        self.assertEqual(len(data["pipeline"]), 7)
        design_doc = next(d for d in data["documents"] if d["path"] == "DESIGN.md")
        self.assertIn("Tokens.", design_doc["body"])
        self.assertIn("@media print", html)

    def test_collects_commands_shortcuts_tags_branches_velocity_and_raid(self):
        self.write(
            "AGENTS.md",
            "# AGENTS\n\n- **Install:** `pip install -e .`\n- **Test:** `pytest`\n- **Lint:** `(unknown)`\n- **Guarded acceptance tests:** `tests/acceptance/**`\n",
        )
        self.write(
            "src/app.py",
            "# shortcut: single-process cache up to 10k req/min, revisit when adding 2nd replica\n# shortcut: hardcoded timeout\nprint('ok')\n",
        )
        self.write(
            "context/environments.md",
            "## Environments\n\n| Name | Deploy | Approval |\n| --- | --- | --- |\n| staging | CI auto | none |\n| prod | manual | release-owner |\n",
        )
        self.write(
            "docs/govern/raid.md",
            "## Risks\n\n| Id | Statement | Severity | Owner | Next action | Source | Status |\n| --- | --- | --- | --- | --- | --- | --- |\n| RSK-1 | Vendor rate limit | high | owner | add backoff | docs/shape/requirements.md | open |\n",
        )
        self.git("add", ".")
        self.git("commit", "-qm", "Add commands, shortcuts, env, raid")
        self.git("tag", "v0.1.0")
        self.write("src/util.py", "def fmt(x): return str(x).strip()\n")
        self.git("add", "src/util.py")
        self.git("commit", "-qm", "Post-release polish")

        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root), "--compact"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        html = (self.root / ".agents/cache/command-center.html").read_text(encoding="utf-8")
        data = extract_embedded_json(html)

        cmds = {c["name"]: c["status"] for c in data["quality"]["commands"]}
        self.assertEqual(cmds["Test"], "configured")
        self.assertEqual(cmds["Lint"], "unknown")
        self.assertEqual(cmds["Guarded acceptance tests"], "configured")

        shortcuts = data["quality"]["shortcuts"]
        self.assertEqual(len(shortcuts), 2)
        self.assertTrue(any(s["has_trigger"] for s in shortcuts))
        self.assertTrue(any(not s["has_trigger"] for s in shortcuts))

        self.assertEqual(data["git_pulse"]["tags"][0]["tag"], "v0.1.0")
        self.assertEqual(data["git_pulse"]["commits_since_last_tag"], 1)
        self.assertEqual(len(data["git_pulse"]["velocity_14d"]), 14)
        self.assertTrue(any(b["name"] == "main" for b in data["git_pulse"]["branches"]))
        self.assertEqual(len(data["governance"]["environments"]), 2)
        self.assertEqual(data["governance"]["raid_open_counts"]["risks"], 1)

    def test_collects_project_wiki_personas_capabilities_business_rules_and_stale_drift(self):
        rev = self.git("rev-parse", "HEAD").strip()
        self.write(
            "docs/wiki/index.md",
            "---\ntype: wiki\ntitle: \"Acme Wiki\"\nstatus: draft\n---\n\n# Acme Wiki\n\n```mermaid\nflowchart LR\n  User[\"User\"] --> App[\"Acme\"]\n```\n",
        )
        self.write(
            "docs/wiki/personas/engineering.md",
            "---\ntype: wiki\ntitle: \"Persona Guide: Engineering\"\nstatus: draft\n---\n\n# Engineering Guide\n",
        )
        self.write(
            "docs/wiki/capabilities/_index.md",
            "---\ntype: wiki\ntitle: \"Capability Matrix\"\nstatus: draft\n---\n\n| Capability | Status | Owner | Summary | Guide |\n| --- | --- | --- | --- | --- |\n| Billing | `Live` | `payments` | Charges and refunds | [`billing.md`](billing.md) |\n| Analytics | `Planned` | `data` | Executive dashboards | [`analytics.md`](analytics.md) |\n",
        )
        self.write(
            "docs/wiki/capabilities/billing.md",
            f"---\ntype: wiki\ntitle: \"Capability: Billing\"\nstatus: draft\nsources:\n  - path: \"src/app.py\"\n    revision: \"{rev[:10]}\"\n---\n\n# Capability: Billing\n\n- **Lifecycle status:** `Live`\n- **Owner:** `payments`\n\n## Business rules catalog\n\n| Rule ID | Business Rule | Verification | Enforced in (Code / Test) |\n| --- | --- | --- | --- |\n| `BR-BILL-01` | Refunds after 30 days require manager approval. | `CERTIFIED` | `src/app.py` |\n",
        )
        self.git("add", ".")
        self.git("commit", "-qm", "Add project wiki")

        # Edit src/app.py without updating billing.md so wiki drift triggers immediately!
        self.write("src/app.py", "from src.util import fmt\nprint(fmt(2))\n")

        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root), "--compact"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        html = (self.root / ".agents/cache/command-center.html").read_text(encoding="utf-8")
        data = extract_embedded_json(html)
        wiki = data["wiki"]

        self.assertEqual(wiki["home"]["path"], "docs/wiki/index.md")
        self.assertEqual(len(wiki["personas"]), 1)
        cap_by_slug = {c["slug"]: c for c in wiki["capabilities"]}
        self.assertEqual(cap_by_slug["billing"]["lifecycle"], "Live")
        self.assertEqual(cap_by_slug["billing"]["rules_count"], 1)
        self.assertEqual(cap_by_slug["analytics"]["lifecycle"], "Planned")
        self.assertEqual(len(wiki["business_rules"]), 1)
        self.assertEqual(wiki["business_rules"][0]["id"], "BR-BILL-01")
        self.assertEqual(wiki["business_rules"][0]["verification"], "CERTIFIED")
        self.assertEqual(len(wiki["stale_pages"]), 1)
        self.assertEqual(wiki["stale_pages"][0]["path"], "docs/wiki/capabilities/billing.md")

    def test_redacts_secrets_skips_env_and_escapes_script_breakout(self):
        fake_tok = "ghp_" + "A" * 36
        self.write(".env", "SECRET_KEY=never-leak-this-value\n")
        self.write(
            "docs/notes.md",
            f"---\ntype: concept\ntitle: \"Security Test\"\nstatus: draft\n---\n\nLeaked token: {fake_tok}\n\n</script><script>alert(1)</script>\nSep: \u2028\u2029\n",
        )
        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        html = (self.root / ".agents/cache/command-center.html").read_text(encoding="utf-8")
        self.assertNotIn("never-leak-this-value", html)
        self.assertNotIn(fake_tok, html)
        self.assertNotIn("</script><script>alert(1)</script>", html)
        self.assertNotIn("\u2028", html)
        self.assertNotIn("\u2029", html)
        data = extract_embedded_json(html)
        paths = [d["path"] for d in data["documents"]]
        self.assertNotIn(".env", paths)
        notes = next(d for d in data["documents"] if d["path"] == "docs/notes.md")
        self.assertIn("<REDACTED>", notes["body"])

    def test_no_docs_flag_omits_document_bodies(self):
        custom = self.root / "out/summary.html"
        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root), "--no-docs", "--output", str(custom)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = extract_embedded_json(custom.read_text(encoding="utf-8"))
        self.assertTrue(data["documents"])
        for doc in data["documents"]:
            self.assertNotIn("body", doc)

    def test_live_serve_returns_html_and_fresh_json_on_loopback(self):
        proc = subprocess.Popen(
            [sys.executable, str(DASHBOARD), "serve", "--root", str(self.root), "--port", "0"],
            cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=ENV,
        )
        try:
            line = proc.stdout.readline().strip()
            info = json.loads(line)
            url = info["url"]
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            with urlopen(url, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                self.assertIn("frame-ancestors 'none'", resp.headers.get("Content-Security-Policy", ""))
                self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
                page = resp.read().decode("utf-8")
                self.assertIn("Software Factory Command Center", page)
            with urlopen(url + "api/data", timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["meta"]["mode"], "live")
                self.assertEqual(payload["meta"]["repo_name"], self.root.name)
            with self.assertRaises(HTTPError) as ctx:
                urlopen(Request(url + "api/data", headers={"Host": "evil.example"}), timeout=10)
            self.assertEqual(ctx.exception.code, 403)
            with self.assertRaises(HTTPError) as ctx:
                urlopen(Request(url + "api/data", data=b"{}", method="POST"), timeout=10)
            self.assertEqual(ctx.exception.code, 405)
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()


    def test_renders_outline_and_withdrawn_statuses(self):
        self.write(
            "docs/shape/outline-reqs.md",
            "---\ntype: requirements\ntitle: \"Outline Reqs\"\nstatus: outline\n---\n\n| Id | Statement | Priority | Status |\n| --- | --- | --- | --- |\n| R-OUT-001 | Early requirement | Must | outline |\n| R-OUT-002 | Retired requirement | Must | withdrawn |\n",
        )
        self.write(
            "docs/tasks/T-03.md",
            "---\ntype: task\ntitle: \"Withdrawn task\"\nstatus: withdrawn\nx-sdlc-id: T-03\nx-sdlc-task-status: withdrawn\nx-sdlc-track: backend\n---\n\n# T-03\n",
        )
        proc = subprocess.run(
            [sys.executable, str(DASHBOARD), "build", "--root", str(self.root)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        html = (self.root / ".agents/cache/command-center.html").read_text(encoding="utf-8")
        data = extract_embedded_json(html)
        cov = data["work_graph"]["coverage"]
        self.assertIn("R-OUT-002", cov["withdrawn"])
        self.assertIn("R-OUT-001", cov["outline"])
        self.assertIn("outline", html)
        self.assertIn("withdrawn", html)


if __name__ == "__main__":
    unittest.main()
