#!/usr/bin/env python3
"""Verify an offline suite in a fresh browser context or register witnessed manual evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2] / f"{name}/scripts") for name in ("project-memory", "create-mockup")]
from check_mockups import audit_mockups
from mockups import document, fingerprint, inventory, label, require, valid_capture

ORIGIN = "https://preview.invalid/"
INSPECT = HERE.with_name("inspect.js").read_text(encoding="utf-8")


def serve(folder, route, faults):
    url = route.request.url
    path = (folder / unquote(urlsplit(url).path).lstrip('/')).resolve()
    if (not url.startswith(ORIGIN) or not path.is_relative_to(folder) or path.is_symlink()
            or not path.is_file() or route.request.method != 'GET'):
        faults.append("Missing or external resource")
        return route.abort()
    route.fulfill(path=path, headers={"Content-Security-Policy":
                  "default-src 'self' data: 'unsafe-inline'; connect-src 'none'; object-src 'none'; "
                  "base-uri 'none'; form-action 'none'; worker-src 'none'"})


def exercise(browser, folder, screens, target, destination):
    key, width, state, theme = target
    screen = screens[key]
    url = ORIGIN + screen["file"] + f"?chrome=0&state={state}&theme={theme}"
    faults = []
    context = browser.new_context(viewport={"width": width, "height": 900},
                                  reduced_motion="reduce", service_workers="block", offline=True)
    try:
        context.route('**/*', lambda route: serve(folder, route, faults))
        page = context.new_page()
        page.set_default_timeout(3500)
        page.on('pageerror', lambda _: faults.append('Script error'))
        page.goto(url, wait_until="load")
        page.locator(f'main[data-state="{state}"]').wait_for(state="visible")
        require(page.locator("html").get_attribute("data-theme") == theme, "Theme did not switch")
        page.evaluate('document.fonts.ready')
        if page.locator("[data-scene]").count():
            page.locator(f'[data-scene="{state}"]').first.wait_for(state="visible")
        faults.extend(page.evaluate(INSPECT))
        page.screenshot(path=destination, full_page=True, animations="disabled", timeout=9000)
        for action in screen["actions"]:
            if action.get("state", "happy") != state:
                continue
            page.goto(url)
            result = page.locator(action["expect"])
            require(not result.is_visible(), "Action result already visible: " + action["expect"])
            selector = action.get("click_by_width", {}).get(str(width), action["click"])
            matches = page.locator(selector)
            matches.first.wait_for(state="attached")
            visible = [candidate for candidate in matches.all() if candidate.is_visible()]
            require(len(visible) == 1, f"Expected one visible action at {width}px for {selector}. Check click_by_width")
            control = visible[0]
            control.focus()
            require(control.evaluate("el => el === document.activeElement"), "Unfocusable action")
            control.click()
            result.wait_for(state="visible")
            if "to" in action:
                require(page.url.split('?')[0].split('#')[0] == ORIGIN + screens[action['to']]['file'],
                        "Unexpected destination")
            faults.extend(page.evaluate(INSPECT))
        return sorted(set(faults))
    finally:
        context.close()


def run(folder, args):
    revision = fingerprint(folder)
    data, matrix = inventory(folder)
    result = audit_mockups(folder, bool(data.get('single_platform_reason')))
    require(not result["errors"], "Static audit failed: " + ", ".join(result["errors"]))
    report = dict(revision=revision, method="browser", static="passed", cases=[], errors=[], warnings=result["warnings"])
    screens = {s["id"]:s for s in data["screens"]}
    output = folder / "reviews"
    shots = output / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    if args.manual:
        witness = document(args.manual)
        require(witness.get("revision") == revision and witness.get("passed") is True and
                label(witness.get("by")) and label(witness.get("observations")) and
                witness.get("targets") == list(map(list, matrix)), "Witness must cover current revision and matrix")
        require(label(witness.get("browser")) and witness.get("interactions_checked") is True,
                "Record the browser and confirm all declared interactions were exercised")
        report.update(method="manual", by=witness["by"], observations=witness["observations"],
                      browser=witness["browser"], interactions_checked=True)
    else:
        from playwright.sync_api import sync_playwright, Error
    seen = {}
    with ExitStack() as stack:
        if not args.manual:
            pw = stack.enter_context(sync_playwright())
            try:
                browser = pw.chromium.launch(channel=args.channel, headless=True)
            except Error as exc:
                raise ValueError("Browser unavailable. Use an installed channel or record manual verification.") from exc
            stack.callback(browser.close)
        for target in matrix:
            name = '-'.join(map(str, target)) + '.png'
            path = shots / name
            faults = []
            if not args.manual:
                try:
                    faults = exercise(browser, folder, screens, target, path)
                except (Error, ValueError) as exc:
                    faults = [str(exc).splitlines()[0][:240]]
            raw = path.read_bytes() if path.is_file() else b''
            digest = hashlib.sha256(raw).hexdigest()
            if not valid_capture(raw, target[1]):
                faults.append("Missing PNG or incorrect capture width")
            identity = (target[0], target[1], target[3], digest)
            if identity in seen:
                faults.append("State identical to " + seen[identity])
            seen[identity] = target[2]
            report["cases"].append(dict(target=list(target), image=name, passed=not faults, sha256=digest))
            report["errors"].extend(name + ": " + err for err in faults)
    require(fingerprint(folder) == revision, "Prototype changed during verification")
    report["status"] = "failed" if report["errors"] else "passed"
    raw = json.dumps(report, indent=2).encode()
    (output / "verification.json").write_bytes(raw)
    print(json.dumps(dict(status=report["status"], cases=len(matrix), verification=hashlib.sha256(raw).hexdigest(),
                          errors=report["errors"], warnings=result["warnings"]), indent=2))
    return int(bool(report["errors"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--channel", help="Installed browser channel")
    parser.add_argument("--manual", type=Path, help="Witness JSON and pre-captured screenshots")
    parser.add_argument("--plan", action="store_true", help="Print manual capture targets without running a browser")
    args = parser.parse_args()
    try:
        folder = args.directory.resolve()
        if args.plan:
            print(json.dumps(dict(revision=fingerprint(folder), targets=inventory(folder)[1], passed=False,
                                  by="", observations="", browser="", interactions_checked=False), indent=2))
            return 0
        return run(folder, args)
    except (OSError, TypeError, ValueError, ImportError) as exc:
        sys.exit("Unverified: " + str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
