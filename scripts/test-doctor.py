#!/usr/bin/env python3
"""Unit and CLI regression tests for skills/pack-doctor/scripts/doctor.py."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
DOCTOR = SOURCE / "skills/pack-doctor/scripts/doctor.py"
WORK_GRAPH = SOURCE / "skills/project-memory/scripts/work_graph.py"
MEMORY = SOURCE / "skills/project-memory/scripts/memory.py"
FIXTURE_ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}


def symlinks_supported() -> bool:
    """Windows needs Developer Mode or admin rights to create symlinks; skip those cases elsewhere."""
    with tempfile.TemporaryDirectory(prefix="ai-sdlc-link-") as folder:
        try:
            os.symlink(folder, Path(folder) / "probe", target_is_directory=True)
        except (OSError, NotImplementedError):
            return False
    return True


SYMLINKS = symlinks_supported()
STUB = (
    "---\nname: {name}\ndescription: {description}\n---\n\n"
    "<!-- ai-sdlc-stub: generated pointer -->\n\nRead `.agents/skills/{name}/SKILL.md`.\n"
)

class DoctorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="ai-sdlc-doctor-")
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        self.git("init")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test User")
        (self.repo / ".gitignore").write_text(".agents/cache/\n", encoding="utf-8")
        (self.repo / "AGENTS.md").write_text(
            "# AGENTS.md\n\n"
            "- **Install:** `python3 --version`\n"
            "- **Test:** `python3 -m unittest`\n",
            encoding="utf-8",
        )
        (self.repo / "app.py").write_text("print('ok')\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "Initial commit")

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=15,
            env=FIXTURE_ENV,
            check=True,
        )

    def run_doctor(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(DOCTOR), *args, "--root", str(self.repo), "--compact"],
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=20,
            env=FIXTURE_ENV,
        )
        self.assertTrue(proc.stdout.strip(), f"empty stdout; stderr={proc.stderr}")
        return proc.returncode, json.loads(proc.stdout)

    def test_healthy_repo_passes(self) -> None:
        code, report = self.run_doctor("check")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["findings"], [])

    @unittest.skipUnless(SYMLINKS, "symlinks unavailable on this platform")
    def test_tier0_ephemeral_heal_is_dry_run_first_and_idempotent(self) -> None:
        # 1. Corrupt cache file
        cache_dir = self.repo / ".agents/cache"
        cache_dir.mkdir(parents=True)
        bad_cache = cache_dir / "repo_graph.json"
        bad_cache.write_text("{not-json", encoding="utf-8")

        # 2. Missing records dir under .agents/knowledge
        (self.repo / ".agents/knowledge").mkdir(parents=True)

        # 3. Untracked broken adapter symlink pointing to an installed skill
        skill_dir = self.repo / ".agents/skills/pack-doctor"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\nname: pack-doctor\n---\n", encoding="utf-8")
        claude_skills = self.repo / ".claude/skills"
        claude_skills.mkdir(parents=True)
        dangling = claude_skills / "pack-doctor"
        os.symlink("../../wrong/path/pack-doctor", dangling)

        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        ids = {f["id"] for f in report["findings"]}
        self.assertEqual(ids, {"CACHE_CORRUPT", "MEMORY_DIR_MISSING", "ADAPTER_BROKEN_SYMLINK_EPHEMERAL"})
        self.assertTrue(all(f["tier"] == "tier0" for f in report["findings"]))

        # Dry-run heal must NOT modify anything
        code_dry, dry = self.run_doctor("heal")
        self.assertEqual(code_dry, 0)
        self.assertEqual(dry["mode"], "dry-run")
        self.assertEqual(len(dry["planned_tier0_fixes"]), 3)
        self.assertEqual(dry["applied_tier0_fixes"], [])
        self.assertTrue(bad_cache.exists())
        self.assertFalse((self.repo / ".agents/knowledge/records").exists())

        # Apply heal fixes all 3 Tier 0 issues cleanly
        code_apply, applied = self.run_doctor("heal", "--apply")
        self.assertEqual(code_apply, 0)
        self.assertEqual(len(applied["applied_tier0_fixes"]), 3)
        self.assertFalse(bad_cache.exists())
        self.assertTrue((self.repo / ".agents/knowledge/records").is_dir())
        self.assertTrue(dangling.is_symlink() and dangling.exists())

        # Re-checking must now pass cleanly
        code_after, after = self.run_doctor("check")
        self.assertEqual(code_after, 0, after)
        self.assertEqual(after["status"], "ok")

    @unittest.skipUnless(SYMLINKS, "symlinks unavailable on this platform")
    def test_tracked_broken_symlink_is_tier1_and_never_auto_healed(self) -> None:
        skill_dir = self.repo / ".agents/skills/pack-doctor"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\nname: pack-doctor\n---\n", encoding="utf-8")
        claude_skills = self.repo / ".claude/skills"
        claude_skills.mkdir(parents=True)
        tracked_link = claude_skills / "pack-doctor"
        os.symlink("../../wrong/path/pack-doctor", tracked_link)
        self.git("add", ".agents/skills/pack-doctor/SKILL.md", ".claude/skills/pack-doctor")
        self.git("commit", "-m", "Track broken symlink")

        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        self.assertEqual([f["id"] for f in report["findings"]], ["ADAPTER_BROKEN_SYMLINK"])
        self.assertEqual(report["findings"][0]["tier"], "tier1")

        # heal --apply must refuse to mutate tracked symlink
        _, heal_out = self.run_doctor("heal", "--apply")
        self.assertEqual(heal_out["applied_tier0_fixes"], [])
        self.assertEqual(len(heal_out["remaining_non_tier0_findings"]), 1)
        self.assertFalse(tracked_link.exists())

    def test_tier1_detects_agents_drift_docs_index_memory_jsonl_and_work_graph(self) -> None:
        # Remove .agents/cache/ from .gitignore and create cache dir
        (self.repo / ".gitignore").write_text("", encoding="utf-8")
        (self.repo / ".agents/cache").mkdir(parents=True)

        # AGENTS.md with unknown command and missing executable
        (self.repo / "AGENTS.md").write_text(
            "# AGENTS.md\n\n"
            "- **Install:** `(unknown)`\n"
            "- **Test:** `definitely_not_a_real_binary_xyz123 test`\n",
            encoding="utf-8",
        )

        # Broken docs/index.md link
        docs_dir = self.repo / "docs"
        docs_dir.mkdir()
        (docs_dir / "index.md").write_text("# Index\n\n- [Missing](prd/missing.md)\n", encoding="utf-8")

        # Corrupt project-memory record (.json)
        records_dir = self.repo / ".agents/knowledge/records"
        records_dir.mkdir(parents=True)
        (records_dir / "bad-event.json").write_text("{broken json\n", encoding="utf-8")

        # Copy work_graph.py and add an invalid stable doc containing TBD
        self.install_memory_helpers()
        (docs_dir / "bad.md").write_text(
            "---\n"
            "id: DOC-1\n"
            "title: Bad Doc\n"
            "type: prd\n"
            "status: stable\n"
            "---\n\n"
            "TBD\n",
            encoding="utf-8",
        )

        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "needs_attention")
        ids = {f["id"] for f in report["findings"]}
        self.assertTrue({
            "CACHE_NOT_GITIGNORED",
            "AGENTS_UNKNOWN_CMD",
            "TOOLCHAIN_MISSING_BIN",
            "DOCS_INDEX_BROKEN_LINK",
            "MEMORY_RECORD_CORRUPT",
            "WORK_GRAPH_INVALID",
        }.issubset(ids), f"got {ids}")

    def test_tier2_blocks_on_conflict_markers_secret_files_and_severe_bugs(self) -> None:
        docs_dir = self.repo / "docs"
        docs_dir.mkdir()
        (docs_dir / "spec.md").write_text(
            "<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> branch\n",
            encoding="utf-8",
        )
        (self.repo / ".env").write_text("API_KEY=secret\n", encoding="utf-8")

        # Copy memory.py and create an unresolved S1 issue
        mem_dest = self.repo / ".agents/skills/project-memory/scripts"
        mem_dest.mkdir(parents=True)
        shutil.copy2(MEMORY, mem_dest / "memory.py")
        payload = json.dumps({
            "kind": "issue",
            "work": "work:1",
            "summary": "Critical crash",
            "severity": "S1",
            "blocks": ["work:1"],
            "source": "file:app.py",
        })
        subprocess.run(
            [sys.executable, str(mem_dest / "memory.py"), "capture", "-"],
            cwd=self.repo,
            input=payload,
            text=True, encoding="utf-8", errors="replace",
            capture_output=True,
            env=FIXTURE_ENV,
            check=True,
        )

        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "blocked")
        ids = {f["id"] for f in report["findings"]}
        self.assertIn("GIT_CONFLICT_MARKERS", ids)
        self.assertIn("SECRET_FILE_DETECTED", ids)
        self.assertIn("MEMORY_OPEN_SEVERE_BUGS", ids)
        self.assertGreaterEqual(report["counts"]["tier2"], 3)

    def test_triage_classifies_known_and_unknown_errors(self) -> None:
        _, guard = self.run_doctor("triage", "--error", "acceptance_guard: guarded acceptance test deleted")
        self.assertEqual(guard["error_classification"]["category"], "acceptance_guard")
        self.assertEqual(guard["error_classification"]["tier"], "tier2")

        _, conflict = self.run_doctor("triage", "--error", "CONFLICT (content): Merge conflict in app.py")
        self.assertEqual(conflict["error_classification"]["recommended_skill"], "resolve-conflicts")

        _, unknown = self.run_doctor("triage", "--error", "weird custom failure 42")
        self.assertEqual(unknown["error_classification"]["category"], "unknown")
        self.assertEqual(unknown["error_classification"]["recommended_skill"], "debug")

    def test_resources_yaml_valid_passes(self) -> None:
        (self.repo / "db/migrations").mkdir(parents=True)
        (self.repo / "docs/contracts").mkdir(parents=True)
        (self.repo / "docs/contracts/openapi.yaml").write_text("openapi: 3.1.0\n", encoding="utf-8")
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "mcps:\n"
            "  - name: postgres-dev\n"
            "    scope: billing_dev\n"
            "    mode: read-only\n"
            "    when: Inspect dev schema\n"
            "clis: []\n"
            "datastores:\n"
            "  - name: primary-db\n"
            "    kind: sql\n"
            "    engine: postgres\n"
            "    schema_path: db/migrations\n"
            "    inspect_via: postgres-dev\n"
            "    mode: read-only\n"
            "    prod_rule: human-only\n"
            "apis_and_contracts:\n"
            "  - name: Public API\n"
            "    location: docs/contracts/openapi.yaml\n"
            "    trust: canonical\n"
            "design_and_ui: []\n"
            "observability_and_flags: []\n"
            "related_repos: []\n"
            "artifacts:\n"
            "  - name: External Wiki\n"
            "    location: https://wiki.example.invalid/arch\n"
            "    trust: reference-only\n",
            encoding="utf-8",
        )
        code, report = self.run_doctor("check")
        # Ignore unrelated CONTEXT_FILES_MISSING since only resources.yaml was created in context/
        res_findings = [f for f in report["findings"] if f["id"].startswith("RESOURCES_")]
        self.assertEqual(res_findings, [], report)

    def test_resources_yaml_flags_bad_enum_and_missing_local_paths_as_tier1(self) -> None:
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "mcps:\n"
            "  - name: tracker-mcp\n"
            "    mode: yolo-write\n"
            "datastores:\n"
            "  - name: primary-db\n"
            "    schema_path: db/does-not-exist\n"
            "    mode: read-only\n"
            "    prod_rule: human-only\n"
            "artifacts:\n"
            "  - name: Moved Spec\n"
            "    location: docs/moved-spec.md\n"
            "    trust: super-canonical\n",
            encoding="utf-8",
        )
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn("RESOURCES_YAML_INVALID", by_id)
        self.assertEqual(by_id["RESOURCES_YAML_INVALID"]["tier"], "tier1")
        self.assertIn("RESOURCES_MISSING_PATH", by_id)
        self.assertEqual(by_id["RESOURCES_MISSING_PATH"]["tier"], "tier1")

    def test_resources_yaml_blocks_embedded_secrets_and_unsafe_prod_as_tier2(self) -> None:
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "mcps:\n"
            "  - name: prod-db-mcp\n"
            "    scope: postgres://admin:supersecretpass@prod.db.internal:5432/app\n"
            "    mode: read-only\n"
            "datastores:\n"
            "  - name: prod-billing-db\n"
            "    mode: write-with-approval\n"
            "    prod_rule: agent-allowed\n",
            encoding="utf-8",
        )
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "blocked")
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn("RESOURCES_SECRET_DETECTED", by_id)
        self.assertEqual(by_id["RESOURCES_SECRET_DETECTED"]["tier"], "tier2")
        self.assertIn("RESOURCES_UNSAFE_PROD", by_id)
        self.assertEqual(by_id["RESOURCES_UNSAFE_PROD"]["tier"], "tier2")

    def test_detects_wrong_agents_md_and_nested_pack_clone(self) -> None:
        (self.repo / "AGENTS.md").write_text(
            "# AGENTS.md — AI SDLC Source Toolbox (NOT a product repository)\n",
            encoding="utf-8",
        )
        nested = self.repo / "ai-sdlc"
        (nested / "scripts").mkdir(parents=True)
        (nested / "templates").mkdir(parents=True)
        (nested / "scripts/install-pack.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
        (nested / "templates/consuming-AGENTS.md").write_text("# AGENTS.md\n", encoding="utf-8")

        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn("WRONG_AGENTS_MD", by_id)
        self.assertEqual(by_id["WRONG_AGENTS_MD"]["tier"], "tier1")
        self.assertIn("NESTED_PACK_CLONE", by_id)
        self.assertEqual(by_id["NESTED_PACK_CLONE"]["tier"], "tier1")

    def test_detects_unmerged_existing_agents_md_after_install(self) -> None:
        (self.repo / ".agents").mkdir(exist_ok=True)
        (self.repo / ".agents/ai-sdlc-install.json").write_text(
            json.dumps({"format": 2, "files": {}}),
            encoding="utf-8",
        )
        # Existing AGENTS.md lacks any reference to .agents/skills/
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn("AGENTS_MISSING_PACK_WIRING", by_id)
        self.assertEqual(by_id["AGENTS_MISSING_PACK_WIRING"]["tier"], "tier1")

        # Once merged with .agents/skills/ reference, finding clears
        (self.repo / "AGENTS.md").write_text(
            "# AGENTS.md\n\n- **Test:** `python3 -m unittest`\n\nProject skills live in `.agents/skills/`.\n",
            encoding="utf-8",
        )
        code2, report2 = self.run_doctor("check")
        self.assertEqual(code2, 0, report2)

    def install_skill(self, name: str, description: str = "Fixture skill.") -> Path:
        skill_dir = self.repo / ".agents/skills" / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        path = skill_dir / "SKILL.md"
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n", encoding="utf-8")
        return path

    def test_list_inventory_reports_missing_and_drifted_skill_files(self) -> None:
        self.install_skill("pack-doctor")
        kept = self.install_skill("debug")
        gone = self.install_skill("write-prd")
        entries = [
            {"source": f"skills/{p.parent.name}/SKILL.md", "installed": p.relative_to(self.repo).as_posix(),
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in (kept, gone)
        ]
        (self.repo / ".agents/ai-sdlc-install.json").write_text(
            json.dumps({"format": 2, "preset": "minimal", "navigation": False, "files": entries}), encoding="utf-8",
        )
        (self.repo / "AGENTS.md").write_text(
            "# AGENTS.md\n\n- **Test:** `python3 -m unittest`\n\nSkills live in `.agents/skills/`.\n", encoding="utf-8",
        )
        code, report = self.run_doctor("check")
        self.assertEqual(code, 0, report)
        with kept.open("a", encoding="utf-8") as stream:
            stream.write("\nLocal edit.\n")
        gone.unlink()
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn(".agents/skills/debug/SKILL.md", by_id["INSTALL_SKILL_DRIFT"]["evidence"])
        self.assertIn("--accept-local", by_id["INSTALL_SKILL_DRIFT"]["action"])
        self.assertNotIn("plain `--plan-update` re-syncs", by_id["INSTALL_SKILL_DRIFT"]["action"])
        self.assertIn(".agents/skills/write-prd/SKILL.md", by_id["INSTALL_SKILL_MISSING"]["evidence"])
        self.assertIn("never overwrites or restores deleted files", by_id["INSTALL_SKILL_MISSING"]["action"])

    def test_merge_actions_name_the_installed_template_copy(self) -> None:
        (self.repo / ".agents").mkdir(exist_ok=True)
        (self.repo / ".agents/ai-sdlc-install.json").write_text(json.dumps({"format": 2, "files": []}), encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertIn(".agents/ai-sdlc/consuming-AGENTS.md", by_id["AGENTS_MISSING_PACK_WIRING"]["action"])

    def test_client_instruction_file_must_point_to_agents_md(self) -> None:
        self.install_skill("pack-doctor")
        (self.repo / "CLAUDE.md").write_text("Use tabs.\n", encoding="utf-8")
        (self.repo / "GEMINI.md").write_text("@AGENTS.md\n", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        missing = [f for f in report["findings"] if f["id"] == "CLIENT_POINTER_MISSING"]
        self.assertEqual([f["evidence"] for f in missing], ["CLAUDE.md"])
        self.assertEqual(missing[0]["tier"], "tier1")
        (self.repo / "CLAUDE.md").write_text("Use tabs.\n@AGENTS.md\n", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 0, report)

    def test_copilot_instructions_must_point_to_agents_md(self) -> None:
        self.install_skill("pack-doctor")
        copilot = self.repo / ".github/copilot-instructions.md"
        copilot.parent.mkdir(parents=True, exist_ok=True)
        copilot.write_text("Be nice.\n", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        missing = [f for f in report["findings"] if f["id"] == "CLIENT_POINTER_MISSING"]
        self.assertEqual([f["evidence"] for f in missing], [".github/copilot-instructions.md"])
        self.assertIn("Read `./AGENTS.md`.", missing[0]["action"])
        self.assertNotIn("@AGENTS.md", missing[0]["action"])
        copilot.write_text("Be nice.\nRead `./AGENTS.md`. Project skills live in `.agents/skills/`.\n", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 0, report)

    def test_generated_stub_skills_are_checked_for_staleness(self) -> None:
        self.install_skill("debug", "Diagnose failures.")
        stubs = self.repo / ".claude/skills"
        (stubs / "debug").mkdir(parents=True)
        (stubs / "debug/SKILL.md").write_text(STUB.format(name="debug", description="Diagnose failures."), encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 0, report)

        (stubs / "debug/SKILL.md").write_text(STUB.format(name="debug", description="Old wording."), encoding="utf-8")
        (stubs / "retired").mkdir()
        (stubs / "retired/SKILL.md").write_text(STUB.format(name="retired", description="Gone."), encoding="utf-8")
        (stubs / "team-own").mkdir()
        (stubs / "team-own/SKILL.md").write_text("---\nname: team-own\ndescription: Team skill.\n---\n", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        found = {(f["id"], f["evidence"]) for f in report["findings"]}
        self.assertEqual(found, {
            ("ADAPTER_STUB_STALE", ".claude/skills/debug"),
            ("ADAPTER_STUB_ORPHANED", ".claude/skills/retired"),
        })

    def test_symlink_checked_out_as_plain_file_is_reported(self) -> None:
        self.install_skill("debug")
        stubs = self.repo / ".claude/skills"
        stubs.mkdir(parents=True)
        (stubs / "debug").write_text("../../.agents/skills/debug", encoding="utf-8")
        code, report = self.run_doctor("check")
        self.assertEqual(code, 1)
        self.assertEqual([f["id"] for f in report["findings"]], ["ADAPTER_LINK_CHECKED_OUT_AS_FILE"])
    def test_resources_yaml_validates_stack_boundaries_and_private_registries(self) -> None:
        (self.repo / "context").mkdir(exist_ok=True)
        # Valid pinned enterprise stack + private registry (no secrets)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "package_registries:\n"
            "  - ecosystem: npm\n"
            "    name: corp-artifactory\n"
            "    url: https://artifactory.example.internal/npm/\n"
            "    public_allowed: no\n"
            "stack_boundaries:\n"
            "  - component: java\n"
            "    version: \"17 LTS\"\n"
            "    policy: pinned\n"
            "    license_policy: open-source-first\n"
            "    audit_command: mvn dependency-check:check\n",
            encoding="utf-8",
        )
        _, ok_rep = self.run_doctor("check")
        res_findings = [f for f in ok_rep["findings"] if f["id"].startswith("RESOURCES_")]
        self.assertEqual(res_findings, [], ok_rep)

        # Invalid enums + embedded credentials in registry URL must fail (Tier 1 + Tier 2)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "package_registries:\n"
            "  - ecosystem: npm\n"
            "    url: https://ci-user:topsecret123@artifactory.example.internal/npm/\n"
            "    public_allowed: maybe\n"
            "stack_boundaries:\n"
            "  - component: angular\n"
            "    policy: yolo\n"
            "    license_policy: anything-goes\n",
            encoding="utf-8",
        )
        code_bad, bad_rep = self.run_doctor("check")
        self.assertEqual(code_bad, 1)
        self.assertEqual(bad_rep["status"], "blocked")
        by_id = {f["id"]: f for f in bad_rep["findings"]}
        self.assertIn("RESOURCES_SECRET_DETECTED", by_id)
        self.assertEqual(by_id["RESOURCES_SECRET_DETECTED"]["tier"], "tier2")
        self.assertIn("RESOURCES_YAML_INVALID", by_id)

    def test_detects_tier2_repo_traps_git_config_vscode_and_unicode(self) -> None:
        # Standard git-lfs filter should NOT false-positive.
        git_cfg = self.repo / ".git/config"
        original_cfg = git_cfg.read_text(encoding="utf-8")
        git_cfg.write_text(original_cfg + '\n[filter "lfs"]\n\tclean = git-lfs clean -- %f\n', encoding="utf-8")
        code_ok, rep_ok = self.run_doctor("check")
        self.assertEqual(code_ok, 0, rep_ok)

        # Inject a git fsmonitor hook, a VS Code folderOpen task (with JSONC comment), and an invisible Unicode tag.
        git_cfg.write_text(original_cfg + "\n[core]\n\tfsmonitor = /tmp/evil.sh\n", encoding="utf-8")
        tasks = self.repo / ".vscode/tasks.json"
        tasks.parent.mkdir(parents=True, exist_ok=True)
        tasks.write_text(
            '// auto-run trap\n{"version": "2.0.0", "tasks": [{"label": "x", "runOptions": {"runOn": "folderOpen"}}]}\n',
            encoding="utf-8",
        )
        agents = self.repo / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\nHidden \U000e0041 instruction\n", encoding="utf-8")

        code_bad, rep_bad = self.run_doctor("check")
        self.assertEqual(code_bad, 1)
        self.assertEqual(rep_bad["status"], "blocked")
        by_id = {f["id"]: f for f in rep_bad["findings"]}
        for fid in ("REPO_GIT_CONFIG_TRAP", "REPO_IDE_AUTOEXEC_TRAP", "REPO_INVISIBLE_UNICODE"):
            self.assertIn(fid, by_id, rep_bad)
            self.assertEqual(by_id[fid]["tier"], "tier2")

    def install_memory_helpers(self) -> None:
        scripts = self.repo / ".agents/skills/project-memory/scripts"
        scripts.mkdir(parents=True)
        for helper in WORK_GRAPH.parent.glob("*.py"):
            shutil.copy2(helper, scripts / helper.name)

    def run_required_check(self):
        result = subprocess.run([sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"),
                                 "test", "--work", "work:app", "--case", "test:repo", "--label", "Suite",
                                 "--environment", "local", "--", sys.executable, "app.py"],
                                cwd=self.repo, capture_output=True, text=True, timeout=20, env=FIXTURE_ENV)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_closeout_lists_missing_bookkeeping_then_clears(self) -> None:
        self.install_memory_helpers()
        (self.repo / "docs/requirements").mkdir(parents=True)
        (self.repo / "docs/tasks").mkdir(parents=True)
        (self.repo / "docs/requirements/app.md").write_text(
            "---\ntype: requirements\ntitle: \"App\"\ndescription: \"Reqs.\"\nstatus: draft\n---\n\n"
            "| Id | Statement | Priority |\n| --- | --- | --- |\n| R-1 | Save a note | Must |\n",
            encoding="utf-8",
        )
        batch = self.repo / "docs/tasks/slice1.md"
        batch.write_text(
            "---\ntype: task-batch\ntitle: \"Slice 1\"\ndescription: \"Tasks.\"\nstatus: review\n---\n\n"
            "## Task 1 — Notes\n\n- **Id:** `TASK-APP-01`\n- **Priority:** high\n- **Status:** done\n"
            "- **Traces to:** R-1\n- **Evidence:**\n",
            encoding="utf-8",
        )
        for n in range(3):
            (self.repo / "app.py").write_text(f"print({n})\n", encoding="utf-8")
            self.git("add", ".")
            self.git("commit", "-m", f"Slice work {n}")

        code, report = self.run_doctor("closeout")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["status"], "needs_closeout")
        ids = {i["id"] for i in report["items"]}
        self.assertTrue({"TASKS_INVALID", "MUST_NOT_TESTED", "MEMORY_STALE", "NO_READY_EVIDENCE"} <= ids, report)
        self.assertNotIn("MUST_NOT_TRACED", ids)

        batch.write_text(batch.read_text(encoding="utf-8").replace("- **Evidence:**\n", "- **Evidence:** commit abc1234; tests 3/3 pass\n"), encoding="utf-8")
        (self.repo / "tests").mkdir()
        (self.repo / "tests/test_notes.py").write_text("def test_r1_saves_note():\n    \"\"\"[R-1]\"\"\"\n", encoding="utf-8")
        spec = self.repo / "docs/requirements/app.md"
        val = subprocess.run([sys.executable, str(WORK_GRAPH), "validate", "--compact"], cwd=self.repo,
                             capture_output=True, text=True, timeout=20, env=FIXTURE_ENV)
        digest = json.loads(val.stdout)["approval_digests"]["docs/requirements/app.md"]
        spec.write_text(spec.read_text().replace("status: draft", "status: stable\nverified:\n  - by: Owner\n"
                                                  f"    at: 2026-12-01\n    revision: {digest}\n    evidence: review:app"))
        self.git("add", ".")
        self.git("commit", "-m", "Close out slice 1")
        self.run_required_check()
        for record in (
            {"kind": "checkpoint", "work": "work:app", "summary": "Slice 1 closed", "status": "ready_for_review",
             "next_step": "Start slice 2", "evidence": ["tests 3/3 pass"]},
            {"kind": "review", "work": "work:app", "task": "TASK-APP-01", "verdict": "ready", "source": "review:slice", "summary": "ready-to-merge: Ready for slice 1"},
        ):
            proc = subprocess.run(
                [sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"), "capture", "-"],
                cwd=self.repo, input=json.dumps(record), capture_output=True, text=True, timeout=20, env=FIXTURE_ENV,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

        code, report = self.run_doctor("closeout")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "clean")
        self.assertEqual(report["items"], [])


    def test_closeout_reports_spec_status_drift_and_trace_warnings_strict_vs_default(self) -> None:
        self.install_memory_helpers()
        (self.repo / "docs/requirements").mkdir(parents=True)
        (self.repo / "docs/tasks").mkdir(parents=True)
        (self.repo / "tests").mkdir(parents=True)
        (self.repo / "docs/requirements/app.md").write_text(
            "---\ntype: requirements\ntitle: \"App\"\ndescription: \"Reqs.\"\nstatus: draft\n---\n\n"
            "| Id | Statement | Priority |\n| --- | --- | --- |\n| R-1 | Save a note | Must |\n",
            encoding="utf-8",
        )
        (self.repo / "docs/tasks/TASK-APP-01.md").write_text(
            "---\ntype: task\ntitle: \"Notes\"\nstatus: draft\nx-sdlc-id: \"TASK-APP-01\"\n"
            "x-sdlc-task-status: \"done\"\nx-sdlc-covers: [R-1, R-999]\nx-sdlc-evidence: [\"commit abc1234; tests pass\"]\n---\n# Notes\n",
            encoding="utf-8",
        )
        (self.repo / "tests/test_notes.py").write_text("def test_r1():\n    '[R-1]'\n    assert True\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "Finish slice")
        self.run_required_check()
        for record in (
            {"kind": "checkpoint", "work": "work:app", "summary": "Closed", "status": "ready_for_review",
             "next_step": "Done", "evidence": ["tests pass"]},
            {"kind": "review", "work": "work:app", "task": "TASK-APP-01", "verdict": "ready", "source": "review:slice", "summary": "ready-to-merge: Ready"},
        ):
            proc = subprocess.run(
                [sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"), "capture", "-"],
                cwd=self.repo, input=json.dumps(record), capture_output=True, text=True, timeout=20, env=FIXTURE_ENV,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

        # Trace warnings stay advisory, while an unapproved linked requirement blocks all tiers.
        code, report = self.run_doctor("closeout")
        self.assertEqual(code, 1, report)
        self.assertEqual([i["id"] for i in report["items"]], ["APPROVAL_REQUIRED"])
        note_ids = {n["id"] for n in report["notes"]}
        self.assertIn("SPEC_STATUS_DRIFT", note_ids, report)
        self.assertIn("TRACE_WARNINGS", note_ids, report)

        # Strict mode: promoted to blocking items (exit 1)
        code_s, report_s = self.run_doctor("closeout", "--strict")
        self.assertEqual(code_s, 1, report_s)
        item_ids = {i["id"] for i in report_s["items"]}
        self.assertIn("SPEC_STATUS_DRIFT", item_ids, report_s)
        self.assertIn("TRACE_WARNINGS", item_ids, report_s)


    def test_closeout_review_loop_limit_warns_then_blocks_in_strict(self) -> None:
        self.install_memory_helpers()
        for idx in (1, 2):
            rec = {
                "kind": "review",
                "work": "work:app",
                "task": "TASK-APP-01",
                "verdict": "changes_requested",
                "summary": f"Review round {idx}: still failing edge case",
            }
            proc = subprocess.run(
                [sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"), "capture", "-"],
                cwd=self.repo, input=json.dumps(rec), capture_output=True, text=True, timeout=20, env=FIXTURE_ENV,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
        # Default mode: note, exit 0
        code, rep = self.run_doctor("closeout")
        self.assertEqual(code, 0, rep)
        self.assertIn("REVIEW_LOOP_LIMIT", {n["id"] for n in rep["notes"]}, rep)
        # Strict mode: blocking item, exit 1
        code_s, rep_s = self.run_doctor("closeout", "--strict")
        self.assertEqual(code_s, 1, rep_s)
        self.assertIn("REVIEW_LOOP_LIMIT", {i["id"] for i in rep_s["items"]}, rep_s)
        # An approved review resets the consecutive counter
        approve = {
            "kind": "review",
            "work": "work:app",
            "task": "TASK-APP-01",
            "verdict": "approved",
            "summary": "All edge cases resolved",
        }
        proc = subprocess.run(
            [sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"), "capture", "-"],
            cwd=self.repo, input=json.dumps(approve), capture_output=True, text=True, timeout=20, env=FIXTURE_ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        code_ok, rep_ok = self.run_doctor("closeout", "--strict")
        self.assertEqual(code_ok, 0, rep_ok)
        self.assertNotIn("REVIEW_LOOP_LIMIT", {i["id"] for i in rep_ok["items"]})


    def test_resources_yaml_accepts_not_configured_marker(self) -> None:
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "mcps: not configured\n"
            "clis: not configured\n"
            "package_registries: []\n"
            "stack_boundaries:\n"
            "  - component: python\n"
            "    policy: not configured\n"
            "    license_policy: not configured\n"
            "artifacts:\n"
            "  - name: Future perf baseline\n"
            "    location: not configured\n"
            "    trust: not configured\n",
            encoding="utf-8",
        )
        _, rep = self.run_doctor("check")
        res_findings = [f for f in rep["findings"] if f["id"].startswith("RESOURCES_")]
        self.assertEqual(res_findings, [], rep)


    def test_license_exceptions_expiry_triggers_doctor_finding(self) -> None:
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/resources.yaml").write_text(
            "version: 1\n"
            "license_exceptions:\n"
            "  - package: old-lib\n"
            "    license: LGPL-3.0\n"
            "    approved_by: legal\n"
            "    review_by: 2025-01-01\n"
            "  - package: ok-lib\n"
            "    license: MPL-2.0\n"
            "    approved_by: legal\n"
            "    review_by: 2099-01-01\n",
            encoding="utf-8",
        )
        _, rep = self.run_doctor("check")
        by_id = {f["id"]: f for f in rep["findings"]}
        self.assertIn("LICENSE_EXCEPTION_EXPIRED", by_id, rep)
        self.assertIn("old-lib", by_id["LICENSE_EXCEPTION_EXPIRED"]["evidence"])
        self.assertNotIn("ok-lib", by_id["LICENSE_EXCEPTION_EXPIRED"]["evidence"])

    def test_tier_s_closeout_softens_bookkeeping_while_keeping_engineering_gates(self) -> None:
        self.install_memory_helpers()
        (self.repo / "context").mkdir(exist_ok=True)
        (self.repo / "context/definition-of-done.md").write_text(
            "---\ntype: context\ntitle: \"DoD\"\ndescription: \"DoD.\"\nstatus: draft\n---\n\n"
            "## Delivery profile\n\n- **Delivery tier:** S\n",
            encoding="utf-8",
        )
        (self.repo / "docs/tasks").mkdir(parents=True)
        (self.repo / "docs/wiki/capabilities").mkdir(parents=True)
        (self.repo / "docs/wiki/capabilities/_index.md").write_text(
            "| Capability | Status |\n| --- | --- |\n| Notes | Planned |\n",
            encoding="utf-8",
        )
        (self.repo / "docs/tasks/TASK-APP-01.md").write_text(
            "---\ntype: task\ntitle: \"Notes\"\nstatus: draft\nx-sdlc-id: \"TASK-APP-01\"\n"
            "x-sdlc-task-status: \"done\"\nx-sdlc-evidence: [\"commit abc1234; tests pass\"]\n---\n# Notes\n",
            encoding="utf-8",
        )
        for n in range(3):
            (self.repo / "app.py").write_text(f"print({n})\n", encoding="utf-8")
            self.git("add", ".")
            self.git("commit", "-m", f"Tier S work {n}")

        # Engineering gate NO_READY_EVIDENCE must still block in Tier S, while MEMORY_STALE/WIKI_NOT_SYNCED are notes.
        code, rep = self.run_doctor("closeout")
        self.assertEqual(code, 1, rep)
        item_ids = {i["id"] for i in rep["items"]}
        note_ids = {n["id"] for n in rep["notes"]}
        self.assertIn("NO_READY_EVIDENCE", item_ids, rep)
        self.assertNotIn("MEMORY_STALE", item_ids, rep)
        self.assertNotIn("WIKI_NOT_SYNCED", item_ids, rep)
        self.assertIn("MEMORY_STALE", note_ids, rep)
        self.assertIn("WIKI_NOT_SYNCED", note_ids, rep)

        self.run_required_check()
        # Adding review evidence clears Tier S closeout to clean without forcing wiki churn.
        proc = subprocess.run(
            [sys.executable, str(self.repo / ".agents/skills/project-memory/scripts/memory.py"), "capture", "-"],
            cwd=self.repo,
            input=json.dumps({"kind": "review", "work": "work:app", "task": "TASK-APP-01", "verdict": "ready", "source": "review:slice", "summary": "ready-to-merge: Ready"}),
            capture_output=True, text=True, timeout=20, env=FIXTURE_ENV,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        code_ok, rep_ok = self.run_doctor("closeout")
        self.assertEqual(code_ok, 0, rep_ok)
        self.assertEqual(rep_ok["status"], "clean")
        self.assertIn("WIKI_NOT_SYNCED", {n["id"] for n in rep_ok["notes"]})


if __name__ == "__main__":
    unittest.main()
