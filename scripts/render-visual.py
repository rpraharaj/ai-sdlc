#!/usr/bin/env python3
"""Render synthetic benchmark replies with scripts off by default. Produce a blind, local comparison."""
import argparse
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://benchmark.invalid/'
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'"
STYLE = """body{margin:auto;max-width:1600px;padding:2vw;background:#f2f4f6;color:#142333;font:16px/1.5 system-ui}
h1{line-height:1.1}section{display:flex;gap:1.5vw;flex-wrap:wrap}article{background:white;padding:1vw;flex:1 1 320px;min-width:0}
img{max-width:100%;height:auto}summary{cursor:pointer}a{color:#124784}"""


def render(browser, folder, key, raw, scripts):
    inspection = (ROOT / 'skills/verify-mockup/scripts/inspect.js').read_text(encoding='utf-8')
    results = []
    for width in (375, 1440):
        context = browser.new_context(viewport=dict(width=width, height=900), java_script_enabled=scripts, accept_downloads=False,
                                      offline=True, service_workers="block")
        try:
            page = context.new_page()
            page.set_default_timeout(8000)
            page.route("**/*", lambda route: route.fulfill(body=raw, content_type="text/html; charset=utf-8",
                       headers={"Content-Security-Policy": CSP + ("; script-src 'unsafe-inline'" if scripts else "")}) if route.request.url == ORIGIN else route.abort())
            errors = []
            page.on('pageerror', lambda err: errors.append("Script error"))
            page.goto(ORIGIN)
            page.evaluate('document.fonts.ready')
            image = f"{key}-{width}.png"
            page.screenshot(path=folder / image, animations="disabled")
            results.append(dict(width=width, image=image, issues=errors + page.evaluate(inspection),
                                scroll_width=page.evaluate("document.documentElement.scrollWidth")))
        finally:
            context.close()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--channel')
    parser.add_argument('--reviewed-scripts', action='store_true', help='allow inline logic only for reviewed synthetic files')
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright
    args.out.mkdir(parents=True, exist_ok=False, mode=0o700)
    rows, body = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel)
        for batch, run in enumerate(args.runs, 1):
            records = json.loads((run / 'key.json').read_text(encoding="utf-8"))
            for i, item in enumerate(records):
                if item['status'] != 'received':
                    continue
                name = item['id']
                if not name.replace('-', '').isalnum():
                    parser.error("Invalid benchmark id")
                raw = (run / (name + '.txt')).read_bytes()
                key = f'{batch}-{name}'
                views = render(browser, args.out, key, raw, args.reviewed_scripts)
                rows.append(dict(**item, key=key, sha256=hashlib.sha256(raw).hexdigest(), views=views))
                if i % 2 == 0:
                    body.append(f'<h2>{html.escape(item["case"].title())} · pair {batch}.{i//2+1}</h2><section>')
                body.append(f'<article><h3>Option {name[-1]}</h3>')
                for view in reversed(views):
                    image = view["image"]
                    body.append(f'<p><a href="{image}">{view["width"]} px · view full size</a></p>'
                                f'<img loading="lazy" alt="{key}, {view["width"]} px" src="{image}">')
                body.append('</article>')
                if i % 2:
                    body.append('</section>')
        browser.close()
    if not rows:
        parser.error('no received candidates')
    (args.out / 'results.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>Blind prototype comparison</title>'
            f'<style>{STYLE}</style><h1>Which screen makes the task easier?</h1>'
            '<p>Compare the reading order, next action and narrow layout before opening results.json. '
            'These are first viewport captures with scripts and network disabled. Dynamic content may be absent.</p>')
    if args.reviewed_scripts:
        page = page.replace('scripts and network disabled. Dynamic content may be absent.', 'local scripts enabled and network disabled. Review interactions separately.')
    (args.out / 'index.html').write_text(page + ''.join(body) + '</html>', encoding='utf-8')
    print(f'{len(rows)} candidates, {sum(len(r["views"]) for r in rows)} captures')


if __name__ == "__main__":
    main()
