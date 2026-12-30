"""Public prototype commands exercised against disposable products."""
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import unittest
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
support = runpy.run_path(str(ROOT / "scripts/test-artifact-flow.py"))
gallery = ".agents/skills/create-mockup/scripts/gallery.py"
verify = ".agents/skills/verify-mockup/scripts/verify.py"
suite = "docs/mockups"
record = "docs/preview.md"
PREVIEW = """---
type: design
title: Synthetic preview
description: Scoped design review.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: [prototype]
x-sdlc-views: [V-1]
verified: []
---

## Prototype
Inspect the clickable export workflow in the gallery.
"""
SCREEN = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="../tokens.css"><title>Fixture</title></head>
<body><div class="app-frame"><main>
<h1>Ledger</h1><p data-scene="empty">No entries for March</p>
<p data-scene="happy">Posted entries for March</p>
<button onclick="document.querySelector('#result').hidden=false">Export</button>
<p id="result" hidden>Ready to download</p></main></div>
<script src="../preview-chrome.js"></script></body></html>"""


def capture(width, value):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    header = struct.pack(">IIBBBBB", width, 100, 8, 0, 0, 0, 0)
    pixels = (b'\x00' + bytes([value]) * width) * 100
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
            chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b''))


class MockupFlow(unittest.TestCase):
    def setUp(self):
        c = self.c = support["Artifacts"]()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.reference()
        for name in ("create-mockup", "verify-mockup", "review-mockup", "verify-ui"):
            shutil.copytree(ROOT / "skills" / name, c.root / ".agents/skills" / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        c.profile.write_text(c.profile.read_text().replace("type: context", "type: context\nx-sdlc-needs: [prototype]"))
        self.folder = c.root / suite
        self.call = c.repo.call
        self.write = c.repo.write
        self.write(record, PREVIEW)

    def build(self):
        data = dict(scope="full", work="work:app", screens=[dict(id="V-1", file="screens/export.html",
                    requirement="R-EXP-1", title="Export", journey="Reporting", states=["happy", "empty"],
                    widths=[375, 768, 1440], actions=[dict(click="button", expect="#result")])])
        self.write(suite + "/manifest.json", json.dumps(data))
        self.write(suite + "/screens/export.html", SCREEN)
        self.write(suite + "/tokens.css", """:root{--bg-canvas:white;--text-primary:#112233;
--accent-primary:#234;--on-accent:white}html[data-vp="desktop"] main{padding:26px}
html[data-vp="mobile"] main{padding:14px}""")
        self.call(sys.executable, gallery, suite)

    def row(self):
        return next(v for v in self.c.graph("artifacts")["rows"] if v["role"] == "prototype")

    def approve(self):
        digest = self.c.graph("validate")["approval_digests"][record]
        self.write(record, PREVIEW.replace('status: draft','status: stable').replace("verified: []",
                   "verified:\n  - by: Fixture\n    at: 2026-12-01\n    evidence: review:synthetic\n"
                   f"    revision: {digest}"))

    def test_description_alone_is_insufficient(self):
        self.approve()
        self.assertEqual(self.row()["state"], "incomplete")

    def test_missing_view_and_custom_shell(self):
        self.build()
        self.write(record, PREVIEW.replace("[V-1]", "[V-1, V-2]"))
        self.assertIn("Missing V-2", self.row()["reason"])
        self.write(suite + "/index.html", "curated")
        self.call(sys.executable, gallery, suite, code=1)
        self.assertEqual((self.folder / "index.html").read_text(), "curated")

    def test_verification_review_and_drift(self):
        self.build()
        self.assertEqual(self.row()["skill"], "verify-mockup")
        witness = json.loads(self.call(sys.executable, verify, suite, "--plan"))
        self.assertEqual(len(witness["targets"]), 6)
        witness.update(by="Fixture", passed=True, observations="Synthetic manual workflow evidence")
        self.write("witness.json", json.dumps(witness))
        for i, target in enumerate(witness["targets"]):
            path = self.folder / "reviews/screenshots" / ("-".join(map(str, target)) + ".png")
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(capture(target[1], i))
        self.call(sys.executable, verify, suite, "--manual", "witness.json", code=1)
        witness.update(browser="Synthetic browser", interactions_checked=True)
        self.write("witness.json", json.dumps(witness))
        result = json.loads(self.call(sys.executable, verify, suite, "--manual", "witness.json"))
        self.assertEqual(self.row()["skill"], "review-mockup")
        ratings = dict(task=15, hierarchy=15, typography=10, spacing=10, identity=10, consistency=10,
                       responsive=10, interaction=10, accessibility=5, content=5)
        review = dict(verification=result["verification"], ratings=ratings, reviewer="Fixture", blockers=[],
                      checked_views=["V-1"], observations="Synthetic export reviewed across six cases")
        self.write(suite + "/reviews/review.json",json.dumps(review))
        self.assertEqual(self.row()["state"], "review")
        self.approve()
        self.assertEqual(self.row()["state"], "current")
        self.assertEqual(self.c.graph("artifacts", "--strict")["blockers"], [])
        packet = self.c.graph("packet", "TASK-APP-1")
        self.assertEqual(packet["ui_guidance"][suite]["manifest"], suite + "/manifest.json")
        self.assertEqual(packet["ui_guidance"][suite]["views"], ["V-1"])
        impact = self.c.graph("impact", suite + "/tokens.css")
        self.assertIn("prototype", impact["artifact_roles"])
        self.assertEqual(impact["downstream_tasks"][0]["id"], "TASK-APP-1")
        actual = self.c.root / "actual"
        shutil.copytree(self.folder / "reviews/screenshots", actual)
        compare = [sys.executable, ".agents/skills/verify-ui/scripts/compare_ui.py", suite, "actual", "--report"]
        self.assertEqual(json.loads(self.call(*compare, "same.html"))["review"], [])
        (actual / path.name).unlink()
        self.assertEqual(json.loads(self.call(*compare, "missing.html", code=1))["review"], [path.name])
        saved = path.read_bytes()
        path.write_bytes(b'corrupt')
        self.assertEqual(self.row()["skill"], "verify-mockup")
        path.write_bytes(saved)
        review["blockers"] = ["Broken navigation"]
        self.write(suite + "/reviews/review.json", json.dumps(review))
        self.assertEqual(self.row()["state"], "incomplete")
        review["blockers"] = []
        review['observations'] += " changed"
        self.write(suite + "/reviews/review.json", json.dumps(review))
        self.assertEqual(self.row()["state"], "stale")
        self.call(sys.executable, support["WG"], "packet", "TASK-APP-1", code=1)
        self.write(suite + "/assets/icon.svg", "<svg/>")
        self.assertEqual(self.row()["skill"], "verify-mockup")

    def test_wrong_scope_and_missing_assets(self):
        self.build()
        manifest = self.folder / "manifest.json"
        data = json.loads(manifest.read_text())
        data["work"] = "work:other"
        manifest.write_text(json.dumps(data))
        self.assertIn("work ID", self.row()["reason"])
        (self.folder / "screens/export.html").unlink()
        self.assertIn("Missing screen V-1", self.row()["reason"])

    def test_width_override_validation(self):
        self.build()
        path = self.folder / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["screens"][0]["actions"][0]["click_by_width"] = {"320": "#small"}
        path.write_text(json.dumps(manifest))
        self.assertIn("responsive action", self.row()["reason"])

    def test_empty_design_templates(self):
        for role in ("ui-spec", "design-system"):
            source = ROOT / f"skills/write-{role}/references/{role}-template.md"
            self.write(f"docs/{role}.md", source.read_text().replace("<work-or-issue-id>", "work:app")
                       .replace("<requirements-or-prd-path>", "docs/requirements/export.md")
                       .replace("<prd-or-vision-path>", "docs/requirements/export.md"))
            rows = self.c.graph("artifacts")["rows"]
            self.assertIn("incomplete", [r["state"] for r in rows if r["role"] == role])

    @unittest.skipUnless(os.getenv("MOCKUP_BROWSER"), "Opt-in installed browser")
    def test_render_and_regressions(self):
        self.build()
        cmd = [sys.executable, verify, suite, "--channel", os.environ["MOCKUP_BROWSER"]]
        path = self.folder / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["screens"][0]["actions"][0].update(click="#wide", click_by_width={"375": "#small"})
        path.write_text(json.dumps(manifest))
        responsive = SCREEN.replace("<button ", """<span style="position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)">Hidden dash</span>
<button id="small" onclick="document.querySelector('#result').hidden=false">Export</button>
<button id="wide" """)
        self.write(suite + "/screens/export.html", responsive)
        with (self.folder / "tokens.css").open("a") as f:
            f.write("#small{display:none}@media(max-width:500px){#wide{display:none}#small{display:block}}")
        result = json.loads(self.call(*cmd))
        self.assertEqual(result["cases"], 6)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.environ["MOCKUP_BROWSER"])
            page = browser.new_page()
            page.goto((self.folder / "index.html").as_uri())
            page.get_by_role("link", name="Export").click()
            page.get_by_label("Viewport").select_option("Split")
            page.locator("iframe").first.wait_for()
            self.assertEqual(page.locator("iframe").count(), 2)
            page.get_by_label("State").select_option("empty")
            page.frame_locator("iframe").first.get_by_text("No entries for March").wait_for()
            browser.close()
        with (self.folder / "tokens.css").open("a") as f:
            f.write("h1{width:8px;overflow:hidden;white-space:nowrap}.app-frame{min-width:960px}p{color:#eee;background:#fff}")
        faults = self.call(*cmd, code=1)
        self.assertIn("Horizontal overflow", faults)
        self.assertIn("Contrast", faults)
        self.assertIn("Clipped text in h1", faults)
        self.write(suite + "/screens/export.html", responsive.replace("hidden=false", "hidden=true"))
        self.assertIn("Timeout", self.call(*cmd, code=1))


if __name__ == "__main__":
    unittest.main()
