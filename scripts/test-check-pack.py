#!/usr/bin/env python3
"""Exercise the validator and installer CLIs against disposable pack copies."""

from __future__ import annotations

import json
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
FIXTURE_ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
STUB_MARKER = "<!-- ai-sdlc-stub:"


def symlinks_supported() -> bool:
    """Windows needs Developer Mode or admin rights to create symlinks; skip those cases elsewhere."""
    with tempfile.TemporaryDirectory(prefix="ai-sdlc-link-") as folder:
        try:
            os.symlink(folder, Path(folder) / "probe", target_is_directory=True)
        except (OSError, NotImplementedError):
            return False
    return True


SYMLINKS = symlinks_supported()


class PackChecks(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="ai-sdlc-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "pack"
        shutil.copytree(
            SOURCE, self.root,
            ignore=shutil.ignore_patterns(".git", ".agents", ".codex", "__pycache__"),
        )

    def command(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=FIXTURE_ENV,
        )

    def validate(self) -> subprocess.CompletedProcess[str]:
        return self.command(str(self.root / "scripts/check-pack.py"), "--structure-only")

    def change(self, rel: str, old: str, new: str) -> None:
        path = self.root / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def rejects(self, diagnostic: str) -> None:
        result = self.validate()
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(diagnostic, result.stdout + result.stderr)

    def test_current_pack_passes(self) -> None:
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_vendor_frontmatter_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "license: MIT", "model: example\neffort: high\nlicense: MIT")
        self.rejects("frontmatter field")

    def test_duplicate_yaml_key_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "license: MIT", "name: write-prd\nlicense: MIT")
        self.rejects("duplicate")

    def test_malformed_yaml_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "license: MIT", "license: [unfinished")
        self.rejects("scalar")

    def test_invalid_version_rejected(self) -> None:
        path = self.root / "skills/write-prd/SKILL.md"
        path.write_text(re.sub(r'  version: .*', '  version: "0.1"', path.read_text(encoding="utf-8")), encoding="utf-8")
        self.rejects("semver")

    def test_missing_metadata_stage_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", '  stage: "20-shape"', '  stage: "99-missing"')
        self.rejects("stage")

    def test_unknown_workflow_skill_rejected(self) -> None:
        self.change("workflows/deliver-slice.md", "Skill: `implement-change`", "Skill: `does-not-exist`")
        self.rejects("unknown skill")

    def test_unknown_workflow_profile_rejected(self) -> None:
        self.change("workflows/deliver-slice.md", "Agent profile: `implementer`", "Agent profile: `does-not-exist`")
        self.rejects("unknown profile")

    def test_test_authoring_cannot_use_verifier(self) -> None:
        path = self.root / "workflows/deliver-slice.md"
        text, count = re.subn(r"(Skill: `write-tests`[ \t]*\n[ \t]+Agent profile: )`implementer`", r"\1`verifier`", path.read_text(encoding="utf-8"))
        self.assertEqual(count, 1)
        path.write_text(text, encoding="utf-8")
        self.rejects("write-tests requires implementer")

    def test_accessibility_review_uses_reviewer(self) -> None:
        self.change("workflows/deliver-slice.md", "`a11y-pass` if the slice adds or changes interactive UI\n   Agent profile: `reviewer`",
                    "`a11y-pass` if the slice adds or changes interactive UI\n   Agent profile: `implementer`")
        self.rejects("a11y-pass requires reviewer")

    def test_missing_template_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "references/prd-template.md", "references/missing-template.md")
        self.rejects("missing reference")

    def test_output_must_declare_template(self) -> None:
        self.change("skills/write-prd/SKILL.md", "- Template: `references/prd-template.md`", "- Template: none")
        self.rejects("Output needs a template reference")

    def test_unquoted_workflow_skill_rejected(self) -> None:
        self.change("workflows/deliver-slice.md", "Skill: `implement-change`", "Skill: implement-change")
        self.rejects("malformed Skill reference")

    def test_broken_markdown_link_rejected(self) -> None:
        with (self.root / "docs/README.md").open("a", encoding="utf-8") as stream:
            stream.write("\n[missing](missing-document.md)\n")
        self.rejects("missing link")

    def test_quality_heading_without_checks_rejected(self) -> None:
        path = self.root / "skills/write-prd/SKILL.md"
        before, rest = path.read_text(encoding="utf-8").split("## Quality bar\n", 1)
        _, after = rest.split("## Done", 1)
        path.write_text(before + "## Quality bar\nNo checks.\n\n## Done" + after, encoding="utf-8")
        self.rejects("Quality bar needs")

    def test_heading_in_comment_does_not_count(self) -> None:
        self.change("skills/write-prd/SKILL.md", "## Required inputs", "<!-- ## Required inputs -->")
        self.rejects("missing heading")

    def test_unregistered_skill_directory_rejected(self) -> None:
        (self.root / "skills/unfinished").mkdir()
        self.rejects("unexpected skill")

    def test_non_string_metadata_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "  pack: ai-sdlc", "  pack: true")
        self.rejects("scalar")

    def test_duplicate_metadata_rejected(self) -> None:
        self.change("skills/write-prd/SKILL.md", "  pack: ai-sdlc", "  pack: ai-sdlc\n  pack: ai-sdlc")
        self.rejects("duplicate metadata")

    def test_duplicate_heading_rejected(self) -> None:
        with (self.root / "skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\n## Required inputs\nDuplicate.\n")
        self.rejects("duplicate section")

    def test_body_length_limit(self) -> None:
        with (self.root / "skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nextra line" * 500)
        self.rejects("under 500 lines")

    def test_invalid_eval_json_has_diagnostic(self) -> None:
        (self.root / "evals/cases.json").write_text("[", encoding="utf-8")
        result = self.command(str(self.root / "scripts/check-evals.py"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("evals/cases.json:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_duplicate_eval_id_rejected(self) -> None:
        path = self.root / "evals/cases.json"
        cases = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(cases + [cases[0]]), encoding="utf-8")
        result = self.command(str(self.root / "scripts/check-evals.py"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unique", result.stdout)

    def test_eval_fixture_cannot_escape_root(self) -> None:
        path = self.root / "evals/cases.json"
        path.write_text(json.dumps([{"id": "escape", "fixture": "README.md", "assert": "file_contains", "needles": ["AI"]}]), encoding="utf-8")
        result = self.command(str(self.root / "scripts/check-evals.py"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("under evals/fixtures", result.stdout)

    def install(self, product: Path, *options: str) -> subprocess.CompletedProcess[str]:
        self.prepare_source()
        return self.command(str(self.root / "scripts/install-pack.py"), str(product), *options)

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "gc.auto=0", "-c", "maintenance.auto=false",
             "-c", f"core.hooksPath={self.temp.name}/empty-hooks", *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30, env=FIXTURE_ENV,
        )

    def prepare_source(self) -> None:
        if not (self.root / ".git").exists():
            self.git("init", "-q")
            self.git("add", "--all")
            self.git("commit", "-qm", "Fixture source snapshot")

    def refresh_inventory(self, product: Path, rel: str) -> None:
        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = [entry for entry in data["files"] if entry["installed"] == rel]
        self.assertEqual(len(entries), 1)
        entries[0]["sha256"] = hashlib.sha256((product / rel).read_bytes()).hexdigest()
        path.write_text(json.dumps(data), encoding="utf-8")

    def check_product(self, product: Path, *options: str) -> subprocess.CompletedProcess[str]:
        return self.command(str(self.root / "scripts/check-pack.py"), "--structure-only", "--installed", str(product), *options)

    def test_installed_navigation_cannot_disappear_from_inventory(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIs(data["navigation"], True)
        data["files"] = [entry for entry in data["files"] if not entry["installed"].startswith("workflows/")]
        path.write_text(json.dumps(data), encoding="utf-8")
        shutil.rmtree(product / "workflows")
        for inventory_format in (2, 1):
            with self.subTest(inventory_format=inventory_format):
                data["format"] = inventory_format
                if inventory_format == 1:
                    del data["navigation"]
                path.write_text(json.dumps(data), encoding="utf-8")
                result = self.check_product(product)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("missing inventory entry for workflows/deliver-slice.md", result.stdout)

    def test_navigation_can_be_required_for_legacy_inventory(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIs(data.pop("navigation"), False)
        data["format"] = 1
        path.write_text(json.dumps(data), encoding="utf-8")
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.check_product(product, "--expect-navigation")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing inventory entry for workflows/deliver-slice.md", result.stdout)

    def test_upgrade_inventory_is_checked_against_its_source_pin(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        asset = "skills/write-prd/references/new-asset.txt"
        (self.root / asset).write_text("New asset in a later pack revision.\n", encoding="utf-8")
        self.git("add", asset)
        self.git("commit", "-qm", "Fixture upgrade with new payload")
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["source"]["commit"] = self.git("rev-parse", "HEAD").stdout.strip()
        path.write_text(json.dumps(data), encoding="utf-8")
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"missing inventory entry for .agents/{asset}", result.stdout)

        installed = product / ".agents" / asset
        shutil.copyfile(self.root / asset, installed)
        data["files"].append({"source": asset, "installed": f".agents/{asset}",
                              "sha256": hashlib.sha256(installed.read_bytes()).hexdigest()})
        path.write_text(json.dumps(data), encoding="utf-8")
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_new_skill_is_only_required_after_advancing_the_pin(self) -> None:
        shutil.rmtree(self.root / "skills/write-spike")
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((product / ".agents/skills/write-spike").exists())

        shutil.copytree(SOURCE / "skills/write-spike", self.root / "skills/write-spike")
        self.git("add", "skills/write-spike")
        self.git("commit", "-qm", "Add write-spike to the fixture pack")
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["source"]["commit"] = self.git("rev-parse", "HEAD").stdout.strip()
        path.write_text(json.dumps(data), encoding="utf-8")
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing skill write-spike", result.stdout)

    def test_ignored_local_env_never_enters_payload(self) -> None:
        self.prepare_source()
        with (self.root / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("\n.env\nlocal-note.txt\n")
        (self.root / "skills/write-prd/.env").write_text("FIXTURE_ONLY=not-a-real-secret\n", encoding="utf-8")
        (self.root / "skills/write-prd/local-note.txt").write_text("Unreviewed local data\n", encoding="utf-8")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((product / ".agents/skills/write-prd/.env").exists())
        self.assertFalse((product / ".agents/skills/write-prd/local-note.txt").exists())
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertFalse(inventory["source"]["dirty"])
        self.assertFalse(any(entry["installed"].endswith(("/.env", "/local-note.txt")) for entry in inventory["files"]))

    def test_committed_secret_filename_aborts_before_writes(self) -> None:
        self.prepare_source()
        (self.root / "skills/write-prd/.env").write_text("FIXTURE_ONLY=not-a-real-secret\n", encoding="utf-8")
        self.git("add", "-f", "skills/write-prd/.env")
        self.git("commit", "-qm", "Fixture prohibited payload")
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("secret filename", result.stderr)
        self.assertEqual(list(product.iterdir()), [])

    def test_refreshed_digest_does_not_approve_vendor_frontmatter(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rel = ".agents/skills/write-prd/SKILL.md"
        path = product / rel
        path.write_text(path.read_text(encoding="utf-8").replace("license: MIT", "model: fixture-only\nlicense: MIT", 1), encoding="utf-8")
        self.refresh_inventory(product, rel)
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("frontmatter field", result.stdout)

    def test_refreshed_digest_does_not_approve_broken_workflow(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rel = "workflows/deliver-slice.md"
        path = product / rel
        path.write_text(path.read_text(encoding="utf-8").replace("Skill: `implement-change`", "Skill: `does-not-exist`", 1), encoding="utf-8")
        self.refresh_inventory(product, rel)
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown skill", result.stdout)

    def test_dirty_source_aborts_before_writes(self) -> None:
        self.prepare_source()
        with (self.root / "README.md").open("a", encoding="utf-8") as stream:
            stream.write("\nUnreviewed source change.\n")
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean and pinned", result.stderr)
        self.assertEqual(list(product.iterdir()), [])

    def test_unversioned_source_aborts_before_writes(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.command(str(self.root / "scripts/install-pack.py"), str(product), "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Git source checkout", result.stderr)
        self.assertIn("clone the pack with Git", result.stderr)
        self.assertEqual(list(product.iterdir()), [])

    def test_tracked_regular_assets_and_executable_modes_survive(self) -> None:
        scripts = self.root / "skills/write-prd/scripts"
        scripts.mkdir()
        probe = scripts / "probe.sh"
        probe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        probe.chmod(0o755)
        (self.root / "skills/write-prd/.env.example").write_text("EXAMPLE_ONLY=placeholder\n", encoding="utf-8")
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        installed = product / ".agents/skills/write-prd/scripts/probe.sh"
        self.assertEqual(installed.read_text(encoding="utf-8"), "#!/bin/sh\nexit 0\n")
        if os.name != "nt":  # Windows has no POSIX executable bit to preserve
            self.assertTrue(installed.stat().st_mode & stat.S_IXUSR)
        self.assertTrue((product / ".agents/skills/write-prd/.env.example").is_file())

    @unittest.skipUnless(SYMLINKS, "symlinks unavailable on this platform")
    def test_tracked_source_symlink_is_not_followed(self) -> None:
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("Fixture data outside the reviewed source\n", encoding="utf-8")
        (self.root / "skills/write-prd/outside.txt").symlink_to(outside)
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink source", result.stderr)
        self.assertEqual(list(product.iterdir()), [])

    def test_refreshed_digest_does_not_approve_empty_quality_bar(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rel = ".agents/skills/write-prd/SKILL.md"
        path = product / rel
        before, rest = path.read_text(encoding="utf-8").split("## Quality bar\n", 1)
        _, after = rest.split("## Done", 1)
        path.write_text(before + "## Quality bar\nNo checks.\n\n## Done" + after, encoding="utf-8")
        self.refresh_inventory(product, rel)
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Quality bar needs", result.stdout)

    def test_refreshed_digest_does_not_approve_incompatible_profile(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rel = "workflows/deliver-slice.md"
        path = product / rel
        text, count = re.subn(r"(Skill: `write-tests`[ \t]*\n[ \t]+Agent profile: )`implementer`", r"\1`verifier`", path.read_text(encoding="utf-8"))
        self.assertEqual(count, 1)
        path.write_text(text, encoding="utf-8")
        self.refresh_inventory(product, rel)
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("write-tests requires implementer", result.stdout)

    def test_undeclared_local_secret_in_installed_skill_is_rejected(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (product / ".agents/skills/write-prd/.env").write_text("FIXTURE_ONLY=not-a-real-secret\n", encoding="utf-8")
        result = self.check_product(product)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("secret filename", result.stdout)

    def test_unrelated_product_navigation_is_not_pack_owned(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "workflows").mkdir(parents=True)
        (product / "workflows/team.md").write_text("[Team-owned link](not-a-pack-file.md)\n", encoding="utf-8")
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_new_team_document_does_not_expand_pack_inventory(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (product / "workflows/team.md").write_text("[Team-owned link](not-a-pack-file.md)\n", encoding="utf-8")
        result = self.check_product(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_install_dry_run_has_no_side_effects(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(list(product.iterdir()), [])

    def test_install_preserves_existing_program_facts(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "context").mkdir(parents=True)
        (product / "AGENTS.md").write_text("Existing rules\n", encoding="utf-8")
        (product / "context/glossary.md").write_text("Real program glossary\n", encoding="utf-8")
        result = self.install(product, "--apply", "--navigation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((product / "AGENTS.md").read_text(encoding="utf-8"), "Existing rules\n")
        self.assertEqual((product / "context/glossary.md").read_text(encoding="utf-8"), "Real program glossary\n")
        self.assertIn("merge", result.stdout.lower())
        result = self.command(str(self.root / "scripts/check-pack.py"), "--structure-only", "--installed", str(product))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_skill_collision_aborts_before_writes(self) -> None:
        product = Path(self.temp.name) / "product"
        collision = product / ".agents/skills/write-prd"
        collision.mkdir(parents=True)
        (collision / "custom.txt").write_text("Keep me", encoding="utf-8")
        result = self.install(product, "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("collision", result.stdout + result.stderr)
        self.assertFalse((product / "context").exists())
        self.assertEqual((collision / "custom.txt").read_text(encoding="utf-8"), "Keep me")

    @unittest.skipUnless(SYMLINKS, "symlinks unavailable on this platform")
    def test_symlink_destination_rejected(self) -> None:
        product = Path(self.temp.name) / "product"
        outside = Path(self.temp.name) / "outside"
        product.mkdir(); outside.mkdir()
        (product / ".agents").symlink_to(outside, target_is_directory=True)
        result = self.install(product, "--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])

    def test_reinstall_does_not_overwrite(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        before = {path: path.read_bytes() for path in product.rglob("*") if path.is_file()}
        second = self.install(product, "--apply")
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("already installed", second.stderr)
        self.assertIn("--plan-update", second.stderr)
        self.assertEqual({path: path.read_bytes() for path in product.rglob("*") if path.is_file()}, before)

    def test_missing_installed_skill_detected(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (product / ".agents/skills/write-prd/SKILL.md").unlink()
        result = self.command(str(self.root / "scripts/check-pack.py"), "--structure-only", "--installed", str(product))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing skill write-prd", result.stdout)

    def test_installed_skill_drift_detected(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with (product / ".agents/skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nLocal procedure change.\n")
        result = self.command(str(self.root / "scripts/check-pack.py"), "--structure-only", "--installed", str(product))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("local drift", result.stdout)

    def test_filling_program_context_is_expected(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (product / "context/glossary.md").write_text("Program-owned domain facts\n", encoding="utf-8")
        (product / "AGENTS.md").write_text("Program-owned commands and context pointers\n", encoding="utf-8")
        result = self.command(str(self.root / "scripts/check-pack.py"), "--structure-only", "--installed", str(product))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_navigation_file_collision_aborts_before_writes(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "workflows").mkdir(parents=True)
        (product / "workflows/deliver-slice.md").write_text("Team-owned workflow\n", encoding="utf-8")
        result = self.install(product, "--apply", "--navigation")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("collision", result.stderr)
        self.assertFalse((product / ".agents").exists())
        self.assertEqual((product / "workflows/deliver-slice.md").read_text(encoding="utf-8"), "Team-owned workflow\n")

    def test_navigation_merges_into_existing_team_folders(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "agents").mkdir(parents=True)
        (product / "workflows").mkdir()
        (product / "agents/team-bot.md").write_text("Team profile\n", encoding="utf-8")
        (product / "workflows/team.md").write_text("Team workflow\n", encoding="utf-8")
        result = self.install(product, "--preset", "starter", "--navigation", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("merge: agents/", result.stdout)
        self.assertEqual((product / "agents/team-bot.md").read_text(encoding="utf-8"), "Team profile\n")
        self.assertEqual((product / "workflows/team.md").read_text(encoding="utf-8"), "Team workflow\n")
        self.assertTrue((product / "agents/implementer.md").is_file())
        self.assertTrue((product / "workflows/idea-to-production.md").is_file())
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertNotIn("agents/team-bot.md", {entry["installed"] for entry in inventory["files"]})
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_starter_preset_install_and_validation(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        result = self.install(product, "--preset", "starter", "--navigation", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["preset"], "starter")
        self.assertTrue((product / ".agents/skills/shape-idea/SKILL.md").is_file())
        self.assertTrue((product / ".agents/skills/onboard-codebase/SKILL.md").is_file())
        self.assertTrue((product / ".agents/skills/setup-ci-cd/SKILL.md").is_file())
        self.assertFalse((product / ".agents/skills/draft-steerco/SKILL.md").exists())
        self.assertTrue((product / "workflows/idea-to-production.md").is_file())
        self.assertTrue((product / "workflows/onboard-repo.md").is_file())
        self.assertTrue((product / "workflows/deliver-slice.md").is_file())
        self.assertFalse((product / "workflows/weekly-program.md").exists())
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        skills = len(list((product / ".agents/skills").iterdir()))
        self.assertIn(f"installed pack ok (preset starter, {skills} pack skills, 3 workflows", check.stdout)

    def test_plan_update_reports_current_and_locally_modified(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        with (product / ".agents/skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nLocal edit.\n")
        plan = self.install(product, "--plan-update", "--json")
        self.assertEqual(plan.returncode, 0, plan.stdout + plan.stderr)
        data = json.loads(plan.stdout)
        self.assertEqual(data["preset"], "starter")
        self.assertIn(".agents/skills/write-prd/SKILL.md", data["locally_modified_needs_merge"])
        self.assertTrue(data["already_current"])

    def test_minimal_preset_and_non_overwriting_adapters(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        res = self.install(product, "--preset", "minimal", "--navigation", "--adapter", "kiro", "--adapter", "claude", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        manifest = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["preset"], "minimal")
        self.assertTrue((product / ".agents/skills/ready-to-merge/SKILL.md").is_file())
        self.assertFalse((product / ".agents/skills/write-design/SKILL.md").exists())
        self.assertTrue((product / "workflows/idea-to-production.md").is_file())
        self.assertTrue((product / "workflows/onboard-repo.md").is_file())
        self.assertTrue((product / ".kiro/steering/aisdlc.md").is_file())
        self.assertTrue((product / "CLAUDE.md").is_file())
        stub = product / ".claude/skills/ready-to-merge/SKILL.md"
        self.assertFalse((product / ".claude/skills/ready-to-merge").is_symlink())
        stub_text = stub.read_text(encoding="utf-8")
        self.assertIn(STUB_MARKER, stub_text)
        self.assertIn("name: ready-to-merge", stub_text)
        self.assertIn("description:", stub_text)
        self.assertIn(".agents/skills/ready-to-merge/SKILL.md", stub_text)
        self.assertEqual(
            sorted(p.name for p in (product / ".claude/skills").iterdir()),
            sorted(p.name for p in (product / ".agents/skills").iterdir() if (p / "SKILL.md").is_file()),
        )
        self.assertIn(".claude/skills/ready-to-merge/SKILL.md", manifest["adapter_files"])
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_existing_claude_skill_is_left_for_review(self) -> None:
        product = Path(self.temp.name) / "product"
        own = product / ".claude/skills/ready-to-merge"
        own.mkdir(parents=True)
        (own / "SKILL.md").write_text("---\nname: ready-to-merge\ndescription: Team version.\n---\n", encoding="utf-8")
        res = self.install(product, "--preset", "minimal", "--adapter", "claude", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("left existing non-pack skill(s) untouched for review: ready-to-merge", res.stdout)
        self.assertEqual((own / "SKILL.md").read_text(encoding="utf-8"), "---\nname: ready-to-merge\ndescription: Team version.\n---\n")

    def test_template_copy_and_merge_source_for_existing_agents_md(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        (product / "AGENTS.md").write_text("Existing team rules\n", encoding="utf-8")
        res = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("merge source: .agents/ai-sdlc/consuming-AGENTS.md", res.stdout)
        copy = product / ".agents/ai-sdlc/consuming-AGENTS.md"
        self.assertEqual(copy.read_bytes(), (self.root / "templates/consuming-AGENTS.md").read_bytes())
        self.assertEqual((product / "AGENTS.md").read_text(encoding="utf-8"), "Existing team rules\n")

    def test_gitignore_gets_cache_line_once_and_keeps_line_endings(self) -> None:
        extra = ".DS_Store{nl}Thumbs.db{nl}.env*.local{nl}"
        cases = {
            "crlf": (b"node_modules/\r\n", ("node_modules/\r\n.agents/cache/\r\n" + extra.format(nl="\r\n")).encode()),
            "no-final-newline": (b"dist", ("dist\n.agents/cache/\n" + extra.format(nl="\n")).encode()),
            "already-ignored": (b"/.agents/cache\n.DS_Store\nThumbs.db\n.env*\n", b"/.agents/cache\n.DS_Store\nThumbs.db\n.env*\n"),
            "partly-ignored": (b"/.agents/cache\n", ("/.agents/cache\n" + extra.format(nl="\n")).encode()),
            "absent": (None, (".agents/cache/\n" + extra.format(nl="\n")).encode()),
        }
        for name, (before, after) in cases.items():
            with self.subTest(name):
                product = Path(self.temp.name) / f"product-{name}"
                product.mkdir()
                if before is not None:
                    (product / ".gitignore").write_bytes(before)
                dry = self.install(product, "--preset", "minimal")
                self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
                self.assertEqual((product / ".gitignore").read_bytes() if before is not None else None, before)
                res = self.install(product, "--preset", "minimal", "--apply")
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertEqual((product / ".gitignore").read_bytes(), after)

    def test_install_notes_missing_preset_and_non_git_target(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        res = self.install(product)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("no --preset given", res.stdout)
        self.assertIn("not a Git repository", res.stdout)
        subprocess.run(["git", "init", "-q"], cwd=product, check=True, timeout=30, env=FIXTURE_ENV)
        (product / "app.py").write_text("print('wip')\n", encoding="utf-8")
        res = self.install(product, "--preset", "minimal")
        self.assertNotIn("no --preset given", res.stdout)
        self.assertIn("1 uncommitted change", res.stdout)

    def test_help_shows_live_preset_counts(self) -> None:
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        import pack_files
        res = self.command(str(self.root / "scripts/install-pack.py"), "--help")
        self.assertEqual(res.returncode, 0, res.stderr)
        help_text = " ".join(res.stdout.split())
        self.assertIn(f"minimal ({len(pack_files.MINIMAL_SKILLS)} skills)", help_text)
        self.assertIn(f"starter ({len(pack_files.STARTER_SKILLS)})", help_text)

    def test_plan_update_apply_copies_safe_files_and_keeps_local_edits(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        local = product / ".agents/skills/write-prd/SKILL.md"
        with local.open("a", encoding="utf-8") as stream:
            stream.write("\nLocal edit.\n")
        local_text = local.read_text(encoding="utf-8")
        (self.root / "skills/debug/references/new-asset.txt").write_text("New asset.\n", encoding="utf-8")
        with (self.root / "skills/shape-work/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nUpstream change.\n")
        with (self.root / "skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nConflicting upstream change.\n")
        self.git("add", "--all")
        self.git("commit", "-qm", "Fixture upgrade")
        new_commit = self.git("rev-parse", "HEAD").stdout.strip()

        dry = self.install(product, "--plan-update")
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        self.assertFalse((product / ".agents/skills/debug/references/new-asset.txt").exists())

        res = self.install(product, "--plan-update", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("kept local edit (3-way merge needed): .agents/skills/write-prd/SKILL.md", res.stdout)
        self.assertEqual((product / ".agents/skills/debug/references/new-asset.txt").read_text(encoding="utf-8"), "New asset.\n")
        self.assertTrue((product / ".agents/skills/shape-work/SKILL.md").read_text(encoding="utf-8").endswith("Upstream change.\n"))
        self.assertEqual(local.read_text(encoding="utf-8"), local_text)
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["source"]["commit"], new_commit)
        self.assertEqual(inventory["preset"], "starter")
        check = self.check_product(product)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("local drift", check.stdout)
        self.assertIn("write-prd", check.stdout)
        self.assertNotIn("shape-work", check.stdout)

        local.write_bytes((self.root / "skills/write-prd/SKILL.md").read_bytes())
        again = self.install(product, "--plan-update", "--json")
        self.assertIn(".agents/skills/write-prd/SKILL.md", json.loads(again.stdout)["already_current"])

    def test_plan_update_apply_upgrades_preset(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "minimal", "--navigation", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertFalse((product / ".agents/skills/write-dev-tasks").exists())
        res = self.install(product, "--plan-update", "--preset", "starter", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((product / ".agents/skills/write-dev-tasks/SKILL.md").is_file())
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["preset"], "starter")
        self.assertIs(inventory["navigation"], True)
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_plan_update_refreshes_stale_claude_stubs(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "minimal", "--adapter", "claude", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        stub = product / ".claude/skills/debug/SKILL.md"
        original = stub.read_text(encoding="utf-8")
        stub.write_text(original.replace("description:", "description: Outdated.\nold-description:", 1), encoding="utf-8")
        res = self.install(product, "--plan-update", "--adapter", "claude", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("refresh 1", res.stdout)
        self.assertEqual(stub.read_text(encoding="utf-8"), original)

    @unittest.skipUnless(SYMLINKS, "symlinks unavailable on this platform")
    def test_plan_update_replaces_pack_symlinks_with_stubs(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "minimal", "--adapter", "claude", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        folder = product / ".claude/skills/debug"
        shutil.rmtree(folder)
        os.symlink(Path("../../.agents/skills/debug"), folder, target_is_directory=True)
        res = self.install(product, "--plan-update", "--adapter", "claude", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse(folder.is_symlink())
        self.assertIn(STUB_MARKER, (folder / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("name: debug", (product / ".agents/skills/debug/SKILL.md").read_text(encoding="utf-8"))

    def test_installed_check_skips_source_unit_tests(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        res = self.install(product, "--preset", "minimal", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        check = self.command(str(self.root / "scripts/check-pack.py"), "--installed", str(product))
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertNotIn("Ran ", check.stdout + check.stderr)

    def test_autocrlf_clone_installs_identical_lf_files(self) -> None:
        self.prepare_source()
        clone = Path(self.temp.name) / "crlf-clone"
        subprocess.run(["git", "-c", "core.autocrlf=true", "clone", "-q", str(self.root), str(clone)],
                       check=True, timeout=60, env=FIXTURE_ENV)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=clone, capture_output=True, text=True,
                                encoding="utf-8", timeout=30, env=FIXTURE_ENV, check=True)
        self.assertEqual(status.stdout, "")
        self.assertNotIn(b"\r\n", (clone / "skills/write-prd/SKILL.md").read_bytes())
        product = Path(self.temp.name) / "product"
        product.mkdir()
        res = self.command(str(clone / "scripts/install-pack.py"), str(product), "--preset", "starter", "--navigation", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((product / ".agents/skills/write-prd/SKILL.md").read_bytes(),
                         (self.root / "skills/write-prd/SKILL.md").read_bytes())
        check = self.command(str(clone / "scripts/check-pack.py"), "--structure-only", "--installed", str(product), "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def installed_dispatch(self, product, *options):
        command = ".agents/skills/project-memory/scripts/work_graph.py"
        result = subprocess.run([sys.executable, "-B", command, "dispatch", "--compact", *options],
                                cwd=product, env=FIXTURE_ENV, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_installed_bootstrap_observes_code_and_discovery(self):
        product = Path(self.temp.name) / "product"
        product.mkdir()
        self.git("-C", str(product), "init", "-q")
        result = self.install(product, "--preset", "starter", "--navigation", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in (".gitignore", ".agentsignore"):
            with (product / name).open("a", encoding="utf-8") as out:
                out.write("\n" + name[1:] + ".py\n")
            (product / (name[1:] + ".py")).touch()
        def route(skill):
            def snapshot():
                return {p: p.read_bytes() for p in product.rglob("*")
                        if p.is_file() and ".git" not in p.relative_to(product).parts}
            before = snapshot()
            self.assertEqual(self.installed_dispatch(product)["recommended_skill"], skill)
            self.assertEqual(snapshot(), before)

        route("shape-idea")
        brief = product / "docs/discover/brief.md"
        brief.parent.mkdir(parents=True)
        brief.write_text("---\ntype: discover\ntitle: Idea\nstatus: draft\n---\n# Idea\n", encoding="utf-8")
        route("setup-context")
        brief.unlink()
        (product / "main.dart").touch()
        route("onboard-codebase")
        (product / "main.dart").unlink()
        (product / "pubspec.yaml").touch()
        route("onboard-codebase")
        (product / "pubspec.yaml").unlink()
        for folder in ("a", "z"):
            (product / folder).mkdir()
        for i in range(401):
            (product / "a" / f"{i}.txt").touch()
        (product / "z/app.py").touch()
        route("onboard-codebase")
        scanner = product / ".agents/skills/onboard-codebase/scripts/scan_repo.py"
        scanner.rename(scanner.with_suffix(".old"))
        self.assertTrue(self.installed_dispatch(product)["human_gate"])

    def test_delegation_needs_installed_profiles(self):
        product = Path(self.temp.name) / "product"
        product.mkdir()
        self.git("-C", str(product), "init", "-q")
        result = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed_dispatch(product)["action"], "run_skill")
        def blocked():
            d = self.installed_dispatch(product, "--delegate")
            self.assertTrue(d["human_gate"])
            self.assertIn("shaper", d["blockers"]["profiles"])
            self.assertFalse(d["next_commands"] or d["tasks"] or d["recommended_skill"])
        blocked()
        result = self.install(product, "--plan-update", "--navigation", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed_dispatch(product, "--delegate")["agent_profile"], "shaper")
        profile = product / "agents/shaper.md"
        original = profile.read_bytes()
        profile.write_bytes(original + b"\nTeam addition.\n")
        blocked()
        result = self.install(product, "--plan-update", "--accept-local", "agents/shaper.md", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed_dispatch(product, "--delegate")["action"], "run_skill")
        profile.unlink()
        blocked()

    def test_installed_helpers_run_cleanly_in_a_fresh_product_repo(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        git = ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["init", "-q"], cwd=product, check=True, timeout=30, env=FIXTURE_ENV)
        (product / "app.py").write_text("print('ok')\n", encoding="utf-8")
        subprocess.run(git + ["add", "."], cwd=product, check=True, timeout=30, env=FIXTURE_ENV)
        subprocess.run(git + ["commit", "-qm", "App"], cwd=product, check=True, timeout=30, env=FIXTURE_ENV)
        res = self.install(product, "--preset", "starter", "--navigation", "--adapter", "claude", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        doctor = subprocess.run(
            [sys.executable, str(product / ".agents/skills/pack-doctor/scripts/doctor.py"), "check", "--compact"],
            cwd=product, capture_output=True, text=True, encoding="utf-8", timeout=60, env=FIXTURE_ENV,
        )
        ids = {f["id"] for f in json.loads(doctor.stdout)["findings"]}
        self.assertFalse({i for i in ids if i.startswith(("ADAPTER_", "CLIENT_", "INSTALL_", "CACHE_", "AGENTS_MISSING"))}, ids)
        resume = subprocess.run(
            [sys.executable, str(product / ".agents/skills/project-memory/scripts/memory.py"), "resume", "--compact"],
            cwd=product, capture_output=True, text=True, encoding="utf-8", timeout=60, env=FIXTURE_ENV,
        )
        self.assertEqual(resume.returncode, 0, resume.stderr)
        workspace = json.loads(resume.stdout)["workspace"]
        self.assertGreater(workspace["pack_install_dirty_count"], 100)
        self.assertFalse([p for p in workspace["dirty_files"] if p.startswith((".agents/skills/", ".claude/", "workflows/"))])

    def write_team_skill(self, product: Path, name: str) -> Path:
        skill = product / ".agents/skills" / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(f"---\nname: {name}\ndescription: Team version.\n---\n\nTeam procedure.\n", encoding="utf-8")
        return skill

    def test_all_skill_collisions_are_listed_and_can_be_kept(self) -> None:
        product = Path(self.temp.name) / "product"
        team = {name: self.write_team_skill(product, name) for name in ("commit", "debug")}
        refused = self.install(product, "--preset", "starter", "--apply")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("commit, debug", refused.stderr)
        self.assertIn("--skip-existing-skills", refused.stderr)
        self.assertFalse((product / "context").exists())

        res = self.install(product, "--preset", "starter", "--navigation", "--adapter", "claude",
                           "--skip-existing-skills", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("skip: .agents/skills/commit/", res.stdout)
        self.assertNotIn("bundles helper scripts", res.stdout)

        helper_product = Path(self.temp.name) / "helper-product"
        self.write_team_skill(helper_product, "project-memory")
        helper_dry = self.install(helper_product, "--preset", "minimal", "--skip-existing-skills")
        self.assertEqual(helper_dry.returncode, 0, helper_dry.stdout + helper_dry.stderr)
        self.assertIn("bundles helper scripts", helper_dry.stdout)
        for skill in team.values():
            self.assertIn("Team procedure.", skill.read_text(encoding="utf-8"))
            self.assertEqual([path.name for path in skill.parent.iterdir()], ["SKILL.md"])
        self.assertTrue((product / ".agents/skills/write-prd/SKILL.md").is_file())
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["skipped_skills"], ["commit", "debug"])
        self.assertFalse([entry["installed"] for entry in inventory["files"]
                          if entry["installed"].startswith((".agents/skills/commit/", ".agents/skills/debug/"))])
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn("2 kept as the product's own", check.stdout)

        plan = json.loads(self.install(product, "--plan-update", "--json").stdout)
        self.assertEqual(plan["skipped_team_skills"], ["commit", "debug"])
        self.assertEqual(plan["new_files"] + plan["locally_modified_needs_merge"], [])
        update = self.install(product, "--plan-update", "--apply")
        self.assertEqual(update.returncode, 0, update.stdout + update.stderr)
        self.assertEqual([path.name for path in team["commit"].parent.iterdir()], ["SKILL.md"])
        check = self.check_product(product, "--expect-navigation")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_all_navigation_collisions_are_listed_with_a_way_forward(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "agents").mkdir(parents=True)
        (product / "playbooks").mkdir()
        (product / "agents/README.md").write_text("Team agents\n", encoding="utf-8")
        (product / "playbooks/qa.md").write_text("Team QA\n", encoding="utf-8")
        refused = self.install(product, "--preset", "starter", "--navigation", "--apply")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("agents/README.md, playbooks/qa.md", refused.stderr)
        self.assertIn("without --navigation", refused.stderr)
        self.assertFalse((product / ".agents").exists())
        res = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((product / "agents/README.md").read_text(encoding="utf-8"), "Team agents\n")

    def test_growing_a_preset_never_mixes_pack_files_into_a_team_skill(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "minimal", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        own = self.write_team_skill(product, "write-design")
        res = self.install(product, "--plan-update", "--preset", "starter", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("kept your own skill (pack version not installed): .agents/skills/write-design/", res.stdout)
        self.assertEqual([path.name for path in own.parent.iterdir()], ["SKILL.md"])
        self.assertTrue((product / ".agents/skills/write-dev-tasks/SKILL.md").is_file())
        inventory = json.loads((product / ".agents/ai-sdlc-install.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["skipped_skills"], ["write-design"])
        check = self.check_product(product)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_accepted_local_edit_passes_checks_until_the_pack_changes_that_file(self) -> None:
        product = Path(self.temp.name) / "product"
        product.mkdir()
        first = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        rel = ".agents/skills/write-prd/SKILL.md"
        local = product / rel
        with local.open("a", encoding="utf-8") as stream:
            stream.write("\nTeam rule.\n")
        check = self.check_product(product)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn(f"--accept-local {rel}", check.stdout)

        wrong = self.install(product, "--plan-update", "--accept-local", ".agents/skills/debug/SKILL.md", "--apply")
        self.assertNotEqual(wrong.returncode, 0)
        self.assertIn("not a locally modified pack file", wrong.stderr)
        dry = self.install(product, "--plan-update", "--accept-local", f"./{rel}")
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        self.assertNotEqual(self.check_product(product).returncode, 0)

        res = self.install(product, "--plan-update", "--accept-local", rel, "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn(f"accepted local edit as reviewed: {rel}", res.stdout)
        check = self.check_product(product)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

        # An unrelated pack change updates its own file and leaves the accepted edit accepted.
        with (self.root / "skills/debug/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nUpstream change elsewhere.\n")
        self.git("commit", "-qam", "Fixture change to another skill")
        res = self.install(product, "--plan-update", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        plan = json.loads(self.install(product, "--plan-update", "--json").stdout)
        self.assertEqual(plan["accepted_local_edits"], [rel])
        self.assertEqual(plan["locally_modified_needs_merge"] + plan["unchanged_safe_to_update"], [])
        self.assertTrue(local.read_text(encoding="utf-8").endswith("Team rule.\n"))
        self.assertEqual(self.check_product(product).returncode, 0)

        # A pack change to the accepted file is never copied over it; the file is listed for review again.
        with (self.root / "skills/write-prd/SKILL.md").open("a", encoding="utf-8") as stream:
            stream.write("\nUpstream change to the same file.\n")
        self.git("commit", "-qam", "Fixture change to the accepted file")
        res = self.install(product, "--plan-update", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn(f"kept local edit (3-way merge needed): {rel}", res.stdout)
        self.assertTrue(local.read_text(encoding="utf-8").endswith("Team rule.\n"))
        plan = json.loads(self.install(product, "--plan-update", "--json").stdout)
        self.assertEqual(plan["locally_modified_needs_merge"], [rel])

        # A deleted pack file is reported clearly as not restored automatically rather than suggesting --accept-local.
        (product / ".agents/skills/debug/SKILL.md").unlink()
        deleted_plan = self.install(product, "--plan-update")
        self.assertEqual(deleted_plan.returncode, 0, deleted_plan.stdout + deleted_plan.stderr)
        self.assertIn("Deleted pack files are not restored automatically", deleted_plan.stdout)

    def test_context_template_copies_show_upstream_changes_without_touching_program_context(self) -> None:
        product = Path(self.temp.name) / "product"
        (product / "context").mkdir(parents=True)
        (product / "context/glossary.md").write_text("Real program glossary\n", encoding="utf-8")
        res = self.install(product, "--preset", "starter", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("merge source: .agents/ai-sdlc/context/", res.stdout)
        copies = product / ".agents/ai-sdlc/context"
        self.assertEqual((copies / "glossary.md").read_bytes(), (self.root / "context/glossary.md").read_bytes())
        self.assertTrue((copies / "resources.yaml").is_file())
        self.assertFalse((copies / "README.md").exists())

        with (self.root / "context/glossary.md").open("a", encoding="utf-8") as stream:
            stream.write("\n## New upstream heading\n")
        self.git("commit", "-qam", "Fixture context template change")
        res = self.install(product, "--plan-update", "--apply")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("template changed upstream: after --apply, review the diff of .agents/ai-sdlc/context/glossary.md "
                      "and merge what applies into context/glossary.md", res.stdout)
        self.assertEqual((product / "context/glossary.md").read_text(encoding="utf-8"), "Real program glossary\n")
        self.assertTrue((copies / "glossary.md").read_text(encoding="utf-8").endswith("## New upstream heading\n"))
        check = self.check_product(product)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

        # Installs made before the copies existed stay valid, and the next update adds them.
        path = product / ".agents/ai-sdlc-install.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["files"] = [entry for entry in data["files"] if not entry["installed"].startswith(".agents/ai-sdlc/context/")]
        path.write_text(json.dumps(data), encoding="utf-8")
        shutil.rmtree(copies)
        check = self.check_product(product)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        plan = json.loads(self.install(product, "--plan-update", "--json").stdout)
        self.assertIn(".agents/ai-sdlc/context/glossary.md", plan["new_files"])

    def test_install_notes_a_target_inside_a_larger_git_repository(self) -> None:
        repo = Path(self.temp.name) / "mono"
        package = repo / "packages/api"
        package.mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True, timeout=30, env=FIXTURE_ENV)
        res = self.install(package, "--preset", "minimal")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("sub-folder of the Git repository", res.stdout)
        res = self.install(repo, "--preset", "minimal")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("sub-folder of the Git repository", res.stdout)

    def test_preset_workflows_only_leave_out_conditional_step_skills(self) -> None:
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        import pack_files
        tracked = {path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file()}
        # Every name below is an optional or conditional step; an unconditional step must ship with its preset.
        expected = {
            "minimal": {
                "idea-to-production": {"write-requirements", "design-interface", "create-mockup", "write-data-model",
                                       "write-design", "write-dev-tasks"},
                "deliver-slice": {"create-mockup", "verify-ui", "a11y-pass"},
            },
            "starter": {},
            "engineering": {},
            "full": {},
        }
        for preset in pack_files.PRESET_NAMES:
            with self.subTest(preset):
                skills = pack_files.skill_names(tracked, preset)
                left_out = {}
                for workflow in pack_files.workflow_names(tracked, preset):
                    text = (self.root / f"workflows/{workflow}.md").read_text(encoding="utf-8")
                    missing = set(re.findall(r"Skill: `([^`]+)`", text)) - skills
                    if missing:
                        left_out[workflow] = missing
                self.assertEqual(left_out, expected[preset])
        # The consuming router may only send agents to workflows that every preset ships, or say "when installed".
        template = (self.root / "templates/consuming-AGENTS.md").read_text(encoding="utf-8")
        smallest = pack_files.workflow_names(tracked, "minimal")
        routed = set(re.findall(r"`workflows/([a-z-]+)\.md`", template))
        self.assertIn("deliver-slice", routed)
        for workflow in routed - smallest:
            self.assertIn(f"`workflows/{workflow}.md` when it is installed", template)

    def test_helpers_print_utf8_through_legacy_code_page_pipes(self) -> None:
        repo = Path(self.temp.name) / "unicode-repo"
        repo.mkdir()
        (repo / "app.py").write_text("print('caf\u00e9 \u2192 ok')\n", encoding="utf-8")
        git = ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["init", "-q"], cwd=repo, check=True, timeout=30, env=FIXTURE_ENV)
        subprocess.run(git + ["add", "."], cwd=repo, check=True, timeout=30, env=FIXTURE_ENV)
        subprocess.run(git + ["commit", "-qm", "Caf\u00e9 \u2192 \U0001F680 launch"], cwd=repo, check=True, timeout=30, env=FIXTURE_ENV)
        env = {**FIXTURE_ENV, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
        memory = self.root / "skills/project-memory/scripts/memory.py"
        scan = self.root / "skills/onboard-codebase/scripts/scan_repo.py"
        for args in (
            [str(memory), "resume", "--format", "markdown"],
            [str(memory), "log", "--kind", "build", "--format", "markdown"],
            [str(scan), "report", "--root", str(repo)],
        ):
            with self.subTest(args[1]):
                proc = subprocess.run([sys.executable, *args], cwd=repo, capture_output=True, timeout=60, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
                self.assertNotIn(b"UnicodeEncodeError", proc.stderr)
                proc.stdout.decode("utf-8")

    def test_ast_and_hygiene_ratchets_reject_mutations(self) -> None:
        mutations = (
            ("non-stdlib import", "skills/pack-doctor/scripts/doctor.py", "\nimport requests\n", "non-stdlib import 'requests'"),
            ("dangerous shell=True", "skills/pack-doctor/scripts/doctor.py",
             "\ndef _bad():\n    subprocess.run(['echo'], shell=True)\n", "forbidden subprocess shell=True"),
            ("invisible unicode tag", "skills/debug/SKILL.md", "\nHidden " + "\U000e0041" + " payload\n", "invisible Unicode"),
            ("external CDN asset", "skills/command-center/assets/template.html",
             '\n<script src="https://cdn.example/bad.js"></script>\n', "external CDN"),
            ("leaked token", "docs/README.md", "\nToken: " + "ghp_" + "A" * 24 + "\n", "GitHub token"),
        )
        for label, rel, addition, expected in mutations:
            with self.subTest(label):
                target = self.root / rel
                original = target.read_bytes()
                try:
                    with target.open("a", encoding="utf-8") as stream:
                        stream.write(addition)
                    self.rejects(expected)
                finally:
                    target.write_bytes(original)

    def test_with_hooks_installs_non_overwriting_thin_hooks(self) -> None:
        product = Path(self.temp.name) / "hook-product"
        product.mkdir()
        dry = self.install(product, "--preset", "minimal", "--adapter", "claude", "--adapter", "kiro", "--with-hooks")
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        self.assertIn("would create .githooks/pre-commit", dry.stdout)
        self.assertIn("would create .claude/ai-sdlc-hooks.example.json", dry.stdout)
        self.assertIn("would create .kiro/hooks/ai-sdlc-verify-on-stop.json", dry.stdout)
        self.assertFalse((product / ".githooks/pre-commit").exists())

        applied = self.install(
            product, "--preset", "minimal", "--adapter", "claude", "--adapter", "kiro", "--with-hooks", "--apply"
        )
        self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
        self.assertTrue((product / ".githooks/pre-commit").is_file())
        self.assertTrue((product / ".claude/ai-sdlc-hooks.example.json").is_file())
        self.assertTrue((product / ".kiro/hooks/ai-sdlc-verify-on-stop.json").is_file())
        self.assertIn("git config core.hooksPath .githooks", applied.stdout)

    def test_all_skills_have_direct_evaluation_cases(self):
        def cases(file):
            return json.loads((self.root / "evals" / file).read_text(encoding="utf-8"))
        references = {c["skill"] for name in ("cases.json", "live/behavioral-cases.json")
                      for c in cases(name) if "skill" in c}
        references.update(c["expected_skill"] for c in cases("live/trigger-cases.json"))
        self.assertEqual(references, {p.parent.name for p in self.root.glob("skills/*/SKILL.md")})

    def test_role_card_index_shows_first_preset(self):
        index = (self.root / "playbooks/README.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| `(\w+)` \| (.+) \|$", index, re.M))
        for skill, preset in (("shape-idea", "minimal"), ("write-requirements", "starter"),
                              ("incident-triage", "engineering"), ("map-process", "full")):
            self.assertEqual([k for k, row in rows.items() if f"`{skill}`" in row], [preset])
        for path in (self.root / "playbooks").glob("*.md"):
            if path.name != "README.md":
                self.assertIn("README.md#find-the-smallest-preset", path.read_text(encoding="utf-8"))

    def test_starter_scores_installed_cases_only(self) -> None:
        out = subprocess.check_output([sys.executable, str(self.root / "scripts/run-live-evals.py"),
                                       "--dry-run", "--preset", "starter", "--compact"], cwd=self.root, timeout=30)
        report = json.loads(out)
        self.assertIn("incident-triage", {c["skill"] for c in report["skipped_uninstalled"]})
        self.assertNotIn("write-nfr", {c["skill"] for c in report["skipped_uninstalled"]})
        self.assertEqual(report["summary"]["triggers_total"], report["summary"]["triggers_passed"])
        self.assertIn("trigger-cut-release", {c["id"] for c in report["triggers"]})

    def test_live_eval_harness_dry_run_and_html_report(self) -> None:
        html_out = Path(self.temp.name) / "live-eval-report.html"
        proc = subprocess.run(
            [sys.executable, str(self.root / "scripts/run-live-evals.py"), "--dry-run", "--preset", "full",
             "--html", str(html_out), "--compact"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["catalog_size"], 85)
        self.assertEqual(data["summary"]["behavioral_passed"], data["summary"]["behavioral_total"])
        self.assertGreaterEqual(data["summary"]["triggers_total"], 15)
        html_text = html_out.read_text(encoding="utf-8")
        self.assertIn("AI SDLC Behavioral", html_text)
        self.assertNotIn("https://", html_text)


if __name__ == "__main__":
    unittest.main()
