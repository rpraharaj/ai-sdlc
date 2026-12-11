#!/usr/bin/env python3
"""Exercise project-memory workflows in disposable Git checkouts."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-memory/scripts/memory.py"
ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
WORK = "work:booking"


class ProjectMemoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="ai-sdlc-memory-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-b", "main", "-q")
        self.write("app.py", "balance = 0\n")
        self.write("docs/booking.md", "# Booking\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial files")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.root, text=True, encoding="utf-8", errors="replace", stderr=subprocess.STDOUT, timeout=15, env=ENV,
        )

    def write(self, relative, contents):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    def memory(self, *args, data=None, status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=self.root, capture_output=True,
            text=True, encoding="utf-8", errors="replace", input=json.dumps(data) if data is not None else None, timeout=20, env=ENV,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def capture(self, kind, summary, **fields):
        return json.loads(self.memory("capture", "-", data={
            "work": WORK, "kind": kind, "summary": summary, **fields,
        }).stdout)

    def context(self, *args):
        result = json.loads(self.memory("context", *args).stdout)
        result["by_id"] = {node["id"]: node for node in result["nodes"]}
        return result

    def run_check(self, command, status=0):
        result = self.memory("test", "--work", WORK, "--case", "test:booking.confirm",
                             "--covers", "req:booking#R-1", "--label", "Booking acceptance",
                             "--environment", "fixture", "--", sys.executable, "-c", command, status=status)
        return json.loads(result.stderr.splitlines()[-1])["id"]

    def test_feature_is_retrievable_from_code_and_test(self):
        answer = self.capture("answer", "Owner chose guest booking.", source="answer:booking-intake")
        self.capture("decision", "Guest booking for v1.", topic="booking.login", status="accepted",
                     source=answer["id"], links=[{"from": answer["id"], "relation": "informs", "to": "req:booking#R-1"}])
        self.capture("document", "Add the guest booking requirement.", paths=["docs/booking.md"],
                     artifacts=[{"id": "req:booking#R-1", "path": "docs/booking.md", "anchor": "R-1"}])
        self.write("app.py", "balance = 1\n")
        self.capture("implementation", "Confirm a guest booking.", paths=["app.py"],
                     links=[{"from": "file:app.py", "relation": "implements", "to": "req:booking#R-1"}])
        test = self.run_check("assert 'balance = 1' in open('app.py', encoding='utf-8').read()")
        view = self.context("app.py")
        self.assertIn(answer["id"], view["by_id"])
        self.assertEqual(view["by_id"][test]["state"], "pass")
        self.assertFalse(view["unlinked_changes"])
        graph = self.memory("graph", WORK, "--format", "mermaid").stdout
        self.assertIn("flowchart LR", graph)
        self.assertIn("verifies", graph)

    def test_direct_edit_recheck_and_squash(self):
        self.git("switch", "-qc", "fix")
        self.write("app.py", "balance = 2\n")
        self.assertIn("app.py", self.context()["unlinked_changes"])
        self.capture("fix", "Correct the reported balance.", paths=["app.py"],
                     links=[{"from": "file:app.py", "relation": "fixes", "to": "issue:fixture/7"}])
        failed = self.run_check("raise SystemExit(3)", 3)
        passed = self.run_check("assert 'balance = 2' in open('app.py', encoding='utf-8').read()")
        self.assertEqual(self.context()["by_id"][failed]["state"], "fail")
        self.assertEqual(self.context()["by_id"][passed]["state"], "pass")
        self.git("add", ".")
        self.git("commit", "-qm", "Fix balance")
        self.git("switch", "-q", "main")
        self.git("merge", "--squash", "fix")
        self.git("commit", "-qm", "Squashed balance fix")
        view = self.context(WORK, "--base", self.base)
        self.assertEqual(view["snapshot"]["baseline_changes"], ["app.py"])
        self.assertEqual(view["by_id"][passed]["state"], "stale")
        self.assertFalse(view["unlinked_changes"])
        new_run = self.run_check("assert 'balance = 2' in open('app.py', encoding='utf-8').read()")
        self.assertEqual(self.context()["by_id"][new_run]["state"], "pass")
        self.write("app.py", "balance = 3\n")
        view = self.context()
        self.assertEqual(view["by_id"][new_run]["state"], "stale")
        self.assertEqual(view["unlinked_changes"], ["app.py"])

    def test_parallel_retry_saves_one_complete_record(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.capture("answer", "Use guest checkout."), range(4)))
        self.assertEqual(len({result["id"] for result in results}), 1)
        self.assertEqual(len(list((self.root / ".agents/knowledge/records").iterdir())), 1)

    def test_decision_conflict_and_supersession(self):
        first = self.capture("decision", "Use guest checkout.", topic="login", status="accepted",
                             source="answer:guest")
        second = self.capture("decision", "Require an account.", topic="login", status="accepted",
                              source="answer:account")
        view = json.loads(self.memory("check", status=1).stdout)
        self.assertCountEqual(view["decision_conflicts"]["login"], [first["id"], second["id"]])
        accepted = self.capture("decision", "Defer accounts to v2.", topic="login", status="accepted",
                                source="answer:final", supersedes=[first["id"], second["id"]])
        self.memory("check")
        view = self.context()
        self.assertEqual(view["by_id"][first["id"]]["state"], "superseded")
        self.assertEqual(view["by_id"][accepted["id"]]["status"], "accepted")

    def test_stable_artifact_id_survives_move(self):
        self.capture("document", "Initial location.",
                     artifacts=[{"id": "doc:booking", "path": "docs/booking.md"}])
        self.git("mv", "docs/booking.md", "docs/reservations.md")
        self.capture("document", "Move the booking documentation.",
                     artifacts=[{"id": "doc:booking", "path": "docs/reservations.md"}])
        view = self.context("doc:booking")
        self.assertEqual(view["by_id"]["doc:booking"]["locator"]["path"], "docs/reservations.md")
        self.assertIn("file:docs/booking.md", view["missing_references"])
        self.write("docs/booking.md", "# Duplicate\n")
        self.assertIn("doc:booking", json.loads(self.memory("check", status=1).stdout)["artifact_conflicts"])

    def test_requirement_table_reports_removed_id_at_the_current_checkout(self):
        path = "docs/booking.md"
        first, second = "req:booking#R-1", "req:booking#R-9"
        table = "## Functional requirements\n\n| Id | Statement |\n| --- | --- |\n| R-1 | See R-9 and `<!--`. |\n"
        example = "\n```md\n## R-9 Example\n```\n\n<!--\n## R-9 Draft\n-->\n"
        self.write(path, table + "| `R-9` | Confirm booking. |\n" + example)
        self.capture("document", "Record booking requirements.",
                     artifacts=[{"id": first, "path": path}, {"id": second, "path": path, "anchor": "R-9"}],
                     links=[{"from": "test:booking.confirm", "relation": "verifies", "to": second}])
        self.memory("check")
        self.assertEqual(self.context()["by_id"][second]["state"], "found")

        self.write(path, table + example)
        check = json.loads(self.memory("check", status=1).stdout)
        self.assertEqual(check["missing_references"], [second])
        self.assertEqual(check["diagnostics"], [f"missing requirement {second} in {path} (expected R-9)"])
        view = self.context()
        self.assertEqual(view["by_id"][first]["state"], "found")
        self.assertEqual(view["by_id"][second]["state"], "missing")

    def test_requirement_headings_and_unverified_references(self):
        path = "docs/booking.md"
        self.write(path, "# Booking\n\n## R-10: Confirm booking\n")
        self.write("docs/external.md", "# External requirements\n\nR-7 is owned by the tracker.\n")
        self.capture("document", "Record available requirement locations.", artifacts=[
            {"id": "req:booking#R-10", "path": path},
            {"id": "req:booking#R-1", "path": path, "anchor": "R-10"},
            {"id": "req:opaque", "path": path, "anchor": "R-10"},
            {"id": "req:external#R-7", "path": "docs/external.md"},
        ], links=[{"from": "test:booking.confirm", "relation": "verifies", "to": "req:tracker#R-10"}])
        check = json.loads(self.memory("check", status=1).stdout)
        self.assertEqual(check["missing_references"], ["req:booking#R-1"])
        self.assertEqual(check["unverified_requirements"], ["req:external#R-7", "req:tracker#R-10"])
        view = self.context()["by_id"]
        self.assertEqual(view["req:booking#R-10"]["state"], "found")
        self.assertEqual(view["req:opaque"]["state"], "found")
        self.assertEqual(view["req:external#R-7"]["state"], "unverified")
        self.write(path, "# Booking\n\n## R-1 Reopen booking\n\n## R-10 Confirm booking\n")
        self.memory("check")

    def test_citing_a_document_exposes_later_changes_without_claiming_to_write_it(self):
        record = self.capture("decision", "Use guest checkout.", topic="login", status="accepted",
                              source="file:docs/booking.md")
        self.assertEqual(self.context()["by_id"][record["id"]]["source_status"], "current")
        self.write("docs/booking.md", "# Revised booking notes\n")
        self.capture("implementation", "Use the booking document as an input.",
                     artifacts=[{"id": "doc:booking", "path": "docs/booking.md"}])
        view = self.context()
        self.assertEqual(view["by_id"][record["id"]]["source_status"], "changed")
        self.assertIn("docs/booking.md", view["unlinked_changes"])

    def test_appending_to_a_cited_ledger_keeps_the_decision_current(self):
        self.write("context/decision-rights.md", "# Decision rights\n\n| Decision | Owner |\n| --- | --- |\n| Governance | Owner |\n")
        self.git("add", ".")
        self.git("commit", "-qm", "ledger")
        record = self.capture("decision", "Solo governance mode.", topic="governance", status="accepted",
                              source="file:context/decision-rights.md")
        self.write("context/decision-rights.md", (self.root / "context/decision-rights.md").read_text(encoding="utf-8")
                   + "| PRD v0.2 approval | Owner |\n")
        view = self.context()
        self.assertEqual(view["by_id"][record["id"]]["source_status"], "appended")
        self.assertNotIn(record["id"], view["stale_evidence"])
        # A record saved before source_size existed is matched against the file's committed history.
        path = self.root / ".agents/knowledge/records" / (record["id"].split(":")[1] + ".json")
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("source_size")
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assertEqual(self.context()["by_id"][record["id"]]["source_status"], "appended")
        # Rewriting the cited row is still a real change.
        self.write("context/decision-rights.md", "# Decision rights\n\n| Decision | Owner |\n| --- | --- |\n| Governance | Team |\n")
        view = self.context()
        self.assertEqual(view["by_id"][record["id"]]["source_status"], "changed")
        self.assertIn(record["id"], view["stale_evidence"])

    def test_capture_errors_name_the_field_and_redact_masks_pii(self):
        for summary in ("Slice 1-4 done: 46/46 tests, build 436ms on 2026-12-06 at 21:30.",
                        "Commit 65f14bf2 changed 20 files, 261 insertions (+80 deletions).",
                        "Upgraded vitest 3.2.4 -> 4.0.15 and node 22.11.0."):
            with self.subTest(summary=summary):
                self.capture("checkpoint", summary, status="in_progress")
        rejected = self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "checkpoint", "summary": "Ping alice@example.com about it.",
        })
        self.assertIn("summary looks like personal data (email 'al", rejected.stderr)
        self.assertNotIn("alice@example.com", rejected.stderr)
        redacted = json.loads(self.memory("capture", "--redact", "-", data={
            "work": WORK, "kind": "checkpoint", "summary": "Ping alice@example.com or +1 555-123-4567.",
            "status": "in_progress", "next_step": "Resume slice 3.",
            "evidence": ["npm test 46/46 pass", "typecheck exit 0"],
        }).stdout)
        self.assertEqual(redacted["data"]["summary"], "Ping [redacted] or [redacted].")
        self.assertEqual(redacted["data"]["evidence"], ["npm test 46/46 pass", "typecheck exit 0"])
        wrong = self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "checkpoint", "summary": "Paused.", "severity": "S3",
        })
        self.assertIn("unsupported field(s) for checkpoint record: severity", wrong.stderr)
        self.assertIn("checkpoint accepts evidence, next_step, status", wrong.stderr)
        unknown = self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "checkpoint", "summary": "Paused.", "notes": "x",
        })
        self.assertIn("unknown capture field(s): notes", unknown.stderr)
    def test_check_that_changes_its_inputs_is_unverified(self):
        attempt = self.run_check("open('app.py', 'w', encoding='utf-8').write('balance = 9\\n')", 2)
        self.assertEqual(self.context()["by_id"][attempt]["state"], "unverified")

    def test_unreadable_or_unsafe_evidence_is_rejected(self):
        data = {"work": WORK, "kind": "decision", "summary": "Choice.", "topic": "scope", "status": "accepted"}
        self.memory("capture", "-", data=data, status=1)
        for path in ("../outside", ".env", "docs/../outside", "."):
            with self.subTest(path=path):
                self.memory("capture", "-", status=1, data={
                    "work": WORK, "kind": "document", "summary": "Draft.", "paths": [path],
                })
        self.write(".env", "FIXTURE_ONLY=not-a-real-secret\n")
        view = self.context()
        self.assertIsNone(view["snapshot"]["fingerprint"])
        self.assertEqual(view["snapshot"]["omitted_paths"], 1)
        self.assertNotIn("file:.env", view["by_id"])

    def test_missing_event_and_tampered_content_are_reported(self):
        event = "event:" + "a" * 64
        record = self.capture("fix", "Record a dependency.",
                              links=[{"from": WORK, "relation": "depends_on", "to": event}])
        self.assertIn("missing linked event", self.memory("check", status=1).stdout)
        path = self.root / ".agents/knowledge/records" / (record["id"].split(":")[1] + ".json")
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["data"]["summary"] = "Changed without a new content ID"
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assertIn("record ID does not match its content", self.memory("check", status=1).stderr)

    def test_hops_active_only_and_stale_evidence(self):
        self.write("src/app.py", "v = 1\n")
        self.write("docs/brief.md", "# Brief\n")
        self.git("add", "src/app.py", "docs/brief.md")
        self.git("commit", "-m", "initial")
        old = self.capture("decision", "Use CSV export.", topic="export", status="accepted",
                           source="file:docs/brief.md")
        new = self.capture("decision", "Use JSON export.", topic="export", status="accepted",
                           source="file:docs/brief.md", supersedes=[old["id"]])
        self.memory("test", "--work", WORK, "--case", "test:smoke", "--label", "smoke",
                    "--environment", "local", "--", sys.executable, "-c", "pass")
        # Modify tracked file so earlier test becomes stale
        self.write("src/app.py", "v = 2\n")
        full_view = json.loads(self.memory("context", WORK).stdout)
        full_ids = {n["id"] for n in full_view["nodes"]}
        self.assertIn(old["id"], full_ids)
        self.assertIn(new["id"], full_ids)
        self.assertTrue(full_view["stale_evidence"])

        active_view = json.loads(self.memory("context", WORK, "--active-only", "--hops", "1").stdout)
        active_ids = {n["id"] for n in active_view["nodes"]}
        self.assertNotIn(old["id"], active_ids)
        self.assertIn(new["id"], active_ids)

    def test_pii_guard_and_severe_bug_and_blocker_invariants(self):
        # PII in summary is rejected
        self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "issue", "summary": "Contact alice@example.com for details.",
        })
        self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "issue", "summary": "Call +1 555-123-4567 to debug.",
        })
        # Capture an S1 blocking issue
        bug = self.capture("issue", "Cross-tenant leak on export endpoint.",
                           severity="S1", blocks=["task:export-01"])
        view = json.loads(self.memory("check").stdout)
        self.assertIn(bug["id"], view["open_severe_bugs"])
        self.assertIn(bug["id"], view["open_blockers"].get("task:export-01", []))

        # Verified fix without fix_commit or regression_test fails
        self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "fix", "summary": "Fixed leak.", "status": "verified",
            "resolves": [bug["id"]],
        })
        # Verified fix WITH fix_commit and regression_test succeeds and clears open_severe_bugs & open_blockers
        self.capture("fix", "Enforced tenant filter on export.", status="verified",
                     fix_commit="1234567abcdef", regression_test="test:export#SC-01",
                     resolves=[bug["id"]])
        after = json.loads(self.memory("check").stdout)
        self.assertEqual(after["open_severe_bugs"], [])
        self.assertEqual(after["open_blockers"], {})

    def test_lessons_confirmation_threshold_contradiction_and_compact(self):
        # Confirm same topic across 3 distinct work IDs
        l1 = json.loads(self.memory("capture", "-", data={
            "work": "work:w1", "kind": "lesson", "topic": "pytest-flags",
            "summary": "Run pytest with -o addopts= locally.",
        }).stdout)
        self.memory("capture", "-", data={
            "work": "work:w2", "kind": "lesson", "topic": "pytest-flags",
            "summary": "Run pytest with -o addopts= locally.",
        })
        not_yet = json.loads(self.memory("lessons", "--promotable", "--compact").stdout)
        self.assertEqual(not_yet["lessons"], [])

        self.memory("capture", "-", data={
            "work": "work:w3", "kind": "lesson", "topic": "pytest-flags",
            "summary": "Run pytest with -o addopts= locally.",
        })
        ready_res = self.memory("lessons", "--promotable", "--compact")
        self.assertNotIn("\n  ", ready_res.stdout)  # minified compact JSON
        ready = json.loads(ready_res.stdout)
        self.assertEqual(len(ready["lessons"]), 1)
        self.assertEqual(ready["lessons"][0]["confirmations"], 3)

        # Contradicting retires the earlier lesson record
        self.memory("capture", "-", data={
            "work": "work:w4", "kind": "lesson", "topic": "pytest-flags",
            "summary": "Default pytest now works without overrides.",
            "contradicts": [l1["id"]],
        })
        after = json.loads(self.memory("lessons").stdout)
        self.assertEqual(after["retired_count"], 1)

    def test_resume_fuses_checkpoints_open_bugs_questions_decisions_and_git_only_commits(self):
        # PII in checkpoint next_step is rejected
        self.memory("capture", "-", status=1, data={
            "work": WORK, "kind": "checkpoint", "summary": "Paused login work.",
            "status": "in_progress", "next_step": "Email bob@example.com for key.",
        })
        cp = self.capture("checkpoint", "Finished login handler.", status="in_progress",
                          next_step="Add rate limiting middleware.")
        s3_bug = self.capture("issue", "Tooltip overlaps mobile footer.", severity="S3", category="bug")
        gen_issue = self.capture("issue", "Staging seed script lacks multi-tenant fixture.", category="issue")
        q_open = self.capture("question", "Should retry backoff cap at 30s or 60s?")
        q_closed = self.capture("question", "Use UTC timestamps in CSV export?")
        self.capture("answer", "Yes, always export UTC ISO-8601.", resolves=[q_closed["id"]])
        self.capture("decision", "Use token bucket rate limiting.", topic="rate-limit",
                     status="accepted", source="answer:arch-review")

        # Uncommitted records should be surfaced before git commit
        pre = json.loads(self.memory("check").stdout)
        self.assertTrue(pre["uncommitted_records"])
        self.assertIn(s3_bug["id"], pre["open_bugs"])
        self.assertIn(gen_issue["id"], pre["open_issues"])
        self.assertEqual(pre["open_questions"], [q_open["id"]])

        # Commit memory records, then create a plain Git-only teammate commit without memory capture
        self.git("add", ".")
        self.git("commit", "-qm", "Checkpoint and logs")
        self.write("teammate.py", "ok = True\n")
        self.git("add", "teammate.py")
        self.git("commit", "-qm", "Teammate plain git hotfix")

        brief = json.loads(self.memory("resume", "--since", "7d", "--compact").stdout)
        self.assertEqual(brief["workspace"]["uncommitted_records"], [])
        self.assertEqual(len(brief["latest_checkpoints"]), 1)
        self.assertEqual(brief["latest_checkpoints"][0]["id"], cp["id"])
        self.assertEqual(brief["latest_checkpoints"][0]["next_step"], "Add rate limiting middleware.")
        self.assertEqual([b["id"] for b in brief["open_bugs"]], [s3_bug["id"]])
        self.assertCountEqual([i["id"] for i in brief["open_issues"]], [s3_bug["id"], gen_issue["id"]])
        self.assertEqual([q["id"] for q in brief["open_questions"]], [q_open["id"]])
        self.assertEqual(len(brief["active_decisions"]), 1)
        uncaptured_subjects = [c["subject"] for c in brief["uncaptured_commits"]]
        self.assertIn("Teammate plain git hotfix", uncaptured_subjects)

        md = self.memory("resume", "--format", "markdown").stdout
        self.assertIn("# Project Resume Brief", md)
        self.assertIn("Add rate limiting middleware.", md)
        self.assertIn("Teammate plain git hotfix", md)

    def test_log_filters_by_kind_open_only_work_branch_and_markdown(self):
        d1 = self.capture("decision", "Use REST.", topic="api", status="accepted", source="answer:a1")
        d2 = self.capture("decision", "Use GraphQL.", topic="api", status="accepted",
                          source="answer:a2", supersedes=[d1["id"]])
        b1 = self.capture("issue", "Fixed bug.", severity="S2", category="bug")
        self.capture("fix", "Resolved S2 bug.", status="verified",
                     fix_commit=self.base, regression_test="test:api#1", resolves=[b1["id"]])
        b2 = self.capture("issue", "Open minor bug.", severity="S4", category="bug")

        active_decs = json.loads(self.memory("log", "--kind", "decisions", "--open-only", "--compact").stdout)
        self.assertEqual([e["id"] for e in active_decs["entries"]], [d2["id"]])

        open_bugs = json.loads(self.memory("log", "--kind", "bugs", "--open-only").stdout)
        self.assertEqual([e["id"] for e in open_bugs["entries"]], [b2["id"]])

        build_md = self.memory("log", "--kind", "build", "--since", "7d", "--format", "markdown").stdout
        self.assertIn("# Build Log", build_md)
        self.assertIn("## Recent Git commits", build_md)

        # Invalid --since is rejected cleanly
        self.memory("log", "--since", "not-a-date", status=1)

    def test_resume_collapses_uncommitted_pack_install_files(self):
        self.write(".agents/skills/debug/SKILL.md", "---\nname: debug\n---\n")
        self.write(".claude/skills/debug/SKILL.md", "---\nname: debug\n---\n")
        self.write("AGENTS.md", "# Team rules\n")
        self.write(".agents/ai-sdlc-install.json", json.dumps({
            "format": 2, "files": [
                {"source": "skills/debug/SKILL.md", "installed": ".agents/skills/debug/SKILL.md", "sha256": "0" * 64},
                {"source": "templates/consuming-AGENTS.md", "installed": "AGENTS.md", "sha256": "0" * 64},
            ],
            "adapter_files": [".claude/skills/debug/SKILL.md"],
        }))
        self.write("app.py", "balance = 1\n")
        brief = json.loads(self.memory("resume", "--compact").stdout)
        workspace = brief["workspace"]
        self.assertEqual(workspace["pack_install_dirty_count"], 3)
        self.assertCountEqual(workspace["dirty_files"], ["AGENTS.md", "app.py"])
        md = self.memory("resume", "--format", "markdown").stdout
        self.assertIn("Uncommitted AI SDLC pack files:** 3", md)
        self.assertNotIn(".agents/skills/debug/SKILL.md", md)
    def test_resume_warns_when_branch_is_behind_upstream(self):
        bare_tmp = tempfile.TemporaryDirectory(prefix="ai-sdlc-origin-")
        self.addCleanup(bare_tmp.cleanup)
        peer_tmp = tempfile.TemporaryDirectory(prefix="ai-sdlc-peer-")
        self.addCleanup(peer_tmp.cleanup)
        subprocess.check_call(["git", "init", "--bare", "-b", "main", "-q", bare_tmp.name], env=ENV)
        self.git("remote", "add", "origin", bare_tmp.name)
        self.git("push", "-qu", "origin", "main")
        subprocess.check_call(["git", "clone", "-q", bare_tmp.name, peer_tmp.name], env=ENV)
        (Path(peer_tmp.name) / "peer.txt").write_text("from teammate\n", encoding="utf-8")
        subprocess.check_call(["git", "-C", peer_tmp.name, "add", "peer.txt"], env=ENV)
        subprocess.check_call(
            ["git", "-C", peer_tmp.name, "-c", "user.name=Peer", "-c", "user.email=peer@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Peer merged update"],
            env=ENV,
        )
        subprocess.check_call(["git", "-C", peer_tmp.name, "push", "-q", "origin", "main"], env=ENV)
        self.git("fetch", "-q", "origin")

        brief = json.loads(self.memory("resume", "--compact").stdout)
        self.assertEqual(brief["workspace"]["behind"], 1)
        self.assertIn("behind origin/main", brief["workspace"]["sync_warning"])

    def test_sanitizes_untrusted_commits_and_rejects_invisible_unicode_capture(self):
        self.write("note.txt", "ok\n")
        self.git("add", "note.txt")
        self.git("commit", "-qm", "Clean \x1b[31mred\x1b[0m \u202eoverride\U000e0041 subject")
        brief = json.loads(self.memory("resume", "--compact").stdout)
        subject = brief["recent_commits"][0]["subject"]
        self.assertEqual(subject, "Clean red override subject")
        self.assertNotIn("\x1b", subject)
        self.assertNotIn("\u202e", subject)
        self.assertNotIn("\U000e0041", subject)

        bad = self.memory(
            "capture", "-",
            data={"work": "work:sec", "kind": "lesson", "topic": "sec", "summary": "Sneaky \U000e0041 text"},
            status=1,
        )
        self.assertIn("invisible Unicode", bad.stderr)

    def test_compaction_rollup_and_discovered_from_provenance(self):
        # Capture a historical checkpoint, an open issue with discovered_from, and a task
        cp = json.loads(self.memory("capture", "-", data={
            "work": "work:old",
            "kind": "checkpoint",
            "status": "handoff",
            "summary": "Old completed checkpoint",
        }).stdout)
        iss = json.loads(self.memory("capture", "-", data={
            "work": "work:bug",
            "kind": "issue",
            "category": "bug",
            "severity": "S2",
            "discovered_from": "work:old",
            "summary": "Still-open bug discovered during old work",
        }).stdout)
        self.assertEqual(iss["data"]["discovered_from"], "work:old")

        # Dry-run compaction with future cutoff selects the checkpoint, preserves the open issue
        dry = json.loads(self.memory("compact", "--before", "2099-01-01", "--compact").stdout)
        self.assertFalse(dry["applied"])
        self.assertIn(cp["id"], dry["candidate_ids"])
        self.assertNotIn(iss["id"], dry["candidate_ids"])
        self.assertGreaterEqual(dry["preserved_open_count"], 1)

        # Apply compaction writes a rollup record; resume hides compacted checkpoint but keeps open bug
        applied = json.loads(self.memory("compact", "--before", "2099-01-01", "--apply", "--compact").stdout)
        self.assertTrue(applied["applied"])
        self.assertTrue(applied["rollup_id"].startswith("event:"))

        brief = json.loads(self.memory("resume", "--compact").stdout)
        cp_ids = {c["id"] for c in brief["latest_checkpoints"]}
        bug_ids = {b["id"] for b in brief["open_bugs"]}
        self.assertNotIn(cp["id"], cp_ids)
        self.assertIn(iss["id"], bug_ids)


    def test_review_verdict_and_task_fields(self):
        ok = json.loads(self.memory("capture", "-", data={
            "work": "work:rev",
            "kind": "review",
            "task": "TASK-AUTH-01",
            "verdict": "changes_requested",
            "summary": "Missing rate limit on login",
        }).stdout)
        self.assertEqual(ok["data"]["verdict"], "changes_requested")
        self.assertEqual(ok["data"]["task"], "TASK-AUTH-01")

        bad = self.memory("capture", "-", data={
            "work": "work:rev",
            "kind": "review",
            "verdict": "meh",
            "summary": "Invalid verdict",
        }, status=1)
        self.assertIn("verdict", bad.stderr)

    def test_run_test_output_shield_preserves_fingerprint_and_filters_bulky_logs(self):
        # 1. Bulky 180-line passing output with --compact must STILL record result="pass"
        # even when .agents/cache/ is not in .gitignore (proving cache log writes AFTER snapshot).
        noisy_pass = (
            "for i in range(180): print(f'passing detail line {i}'); "
            "print('Ran 180 tests in 0.05s'); print('OK')"
        )
        res = self.memory(
            "test", "--work", "work:shield", "--case", "test:noisy",
            "--label", "noisy unit suite", "--environment", "local",
            "--compact", "--max-lines", "20",
            "--", sys.executable, "-c", noisy_pass,
        )
        verdict = json.loads(res.stderr.strip().splitlines()[-1])
        self.assertEqual(verdict["result"], "pass")
        self.assertEqual(verdict["exit_code"], 0)
        self.assertTrue(verdict["log_path"].startswith(".agents/cache/runs/"))
        saved_log = self.root / verdict["log_path"]
        self.assertTrue(saved_log.is_file())
        self.assertIn("passing detail line 179", saved_log.read_text(encoding="utf-8"))
        out_lines = res.stdout.strip().splitlines()
        self.assertIn("[memory.py test shield]", out_lines[0])
        self.assertLessEqual(len(out_lines), 22)
        self.assertIn("Ran 180 tests in 0.05s", res.stdout)

        # 2. Failing test with --intent extracts targeted failure lines
        noisy_fail = (
            "import sys\n"
            "for i in range(100): print(f'setup noise {i}')\n"
            "print('FAIL: test_invoice_rounding (test_billing.TestBilling)')\n"
            "print('AssertionError: 10.01 != 10.00')\n"
            "print('FAILED (failures=1)')\n"
            "sys.exit(1)\n"
        )
        res_fail = self.memory(
            "test", "--work", "work:shield", "--case", "test:fail",
            "--label", "billing failure", "--environment", "local",
            "--intent", "invoice rounding", "--max-lines", "20",
            "--", sys.executable, "-c", noisy_fail,
            status=1,
        )
        fail_verdict = json.loads(res_fail.stderr.strip().splitlines()[-1])
        self.assertEqual(fail_verdict["result"], "fail")
        self.assertEqual(fail_verdict["exit_code"], 1)
        self.assertIn("test_invoice_rounding", res_fail.stdout)
        self.assertIn("AssertionError: 10.01 != 10.00", res_fail.stdout)
        self.assertLessEqual(len(res_fail.stdout.strip().splitlines()), 22)


if __name__ == "__main__":
    unittest.main()
