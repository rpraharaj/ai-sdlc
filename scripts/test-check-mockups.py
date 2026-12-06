#!/usr/bin/env python3
"""Unit tests for skills/create-mockup/scripts/check_mockups.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "skills/create-mockup/scripts/check_mockups.py"


def run_checker(target: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), str(target), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )


def write_clean_suite(base: Path) -> Path:
    mockups = base / "docs/mockups"
    (mockups / "screens").mkdir(parents=True)
    (mockups / "tokens.css").write_text(
        """
:root {
  --bg-canvas: #F2EEE6;
  --bg-surface: #FFFFFF;
  --text-primary: #1C1410;
  --accent-primary: #BC4A1F;
}
.app-frame { transform: translateZ(0); min-height: 100vh; }
html[data-vp="desktop"] .sidebar { display: flex; }
html[data-vp="mobile"] .collapse-mobile { display: none; }
.tabbar { position: fixed; bottom: 0; left: 0; right: 0; }
.bar { width: var(--w); background: var(--accent-primary); }
""".strip()
        + "\n",
        encoding="utf-8",
    )
    (mockups / "preview-chrome.js").write_text(
        """
(function () {
  var frame = document.querySelector(".app-frame");
  function sync() {
    if (frame) document.documentElement.dataset.vp = frame.clientWidth >= 1024 ? "desktop" : "mobile";
  }
  var splitBtn = "Split";
  var iframeTag = "iframe";
  sync();
})();
""".strip()
        + "\n",
        encoding="utf-8",
    )
    (mockups / "index.html").write_text(
        """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gallery</title>
<link rel="stylesheet" href="tokens.css">
<style>body { background: var(--bg-canvas); color: var(--text-primary); }</style>
</head>
<body>
<main>
  <a href="screens/dashboard.html">
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M3 12h18"/></svg>
    Dashboard
  </a>
</main>
<script src="preview-chrome.js"></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    (mockups / "screens/dashboard.html").write_text(
        """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard</title>
<link rel="stylesheet" href="../tokens.css">
</head>
<body>
<div class="app-frame">
  <nav class="sidebar"><a href="dashboard.html">Home</a></nav>
  <main data-state="happy">
    <div class="bar" style="--w:64%">Groceries $214.50</div>
  </main>
  <button aria-label="Menu">☰</button>
</div>
<script src="../preview-chrome.js"></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    return mockups


class CheckMockupsTests(unittest.TestCase):
    def test_clean_dual_viewport_suite_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["errors"], [])
            self.assertEqual(payload["warnings"], [])

    def test_undefined_css_token_in_index_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            idx = mockups / "index.html"
            idx.write_text(
                idx.read_text(encoding="utf-8").replace(
                    "var(--bg-canvas)", "var(--bg-elevated)"
                ),
                encoding="utf-8",
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any("--bg-elevated" in err for err in payload["errors"]))

    def test_raw_media_without_frame_emulation_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            (mockups / "tokens.css").write_text(
                """
:root { --bg-canvas: #fff; --text-primary: #111; --accent-primary: #06c; }
@media (min-width: 1024px) { .sidebar { display: flex; } }
.bar { width: var(--w); }
""".strip()
                + "\n",
                encoding="utf-8",
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any("@media" in err for err in payload["errors"]))

            # Single-platform opt-out skips dual-viewport check
            res_single = run_checker(mockups, "--single-platform", "--json")
            self.assertEqual(res_single.returncode, 0, res_single.stdout)

    def test_unconfined_fixed_tabbar_warns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            css = (mockups / "tokens.css").read_text(encoding="utf-8")
            (mockups / "tokens.css").write_text(
                css.replace("transform: translateZ(0);", ""), encoding="utf-8"
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 0)
            payload = json.loads(res.stdout)
            self.assertTrue(any("mobile frame confinement" in w for w in payload["warnings"]))

    def test_external_cdn_fails_but_svg_namespace_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            dash = mockups / "screens/dashboard.html"
            dash.write_text(
                dash.read_text(encoding="utf-8").replace(
                    "</head>",
                    '<link rel="stylesheet" href="https://cdn.example.invalid/app.css"></head>',
                ),
                encoding="utf-8",
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any("external HTTP(S)" in err for err in payload["errors"]))

    def test_emoji_in_ui_chrome_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            idx = mockups / "index.html"
            idx.write_text(
                idx.read_text(encoding="utf-8").replace(
                    "Dashboard", '<span class="glyph">🏠</span> Dashboard'
                ),
                encoding="utf-8",
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any("raw emoji" in err for err in payload["errors"]))

    def test_placeholder_slop_and_broken_link_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mockups = write_clean_suite(Path(tmp))
            dash = mockups / "screens/dashboard.html"
            dash.write_text(
                dash.read_text(encoding="utf-8").replace(
                    "Groceries $214.50", 'Lorem ipsum <a href="missing.html">broken</a>'
                ),
                encoding="utf-8",
            )
            res = run_checker(mockups, "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any("placeholder slop" in err for err in payload["errors"]))
            self.assertTrue(any("broken relative reference" in err for err in payload["errors"]))

    def test_missing_directory_fails_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_checker(Path(tmp) / "nope", "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["status"], "error")


if __name__ == "__main__":
    unittest.main()
