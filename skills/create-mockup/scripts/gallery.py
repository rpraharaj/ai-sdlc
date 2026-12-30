#!/usr/bin/env python3
"""Generate only the managed preview shell. Preserve hand-edited files."""
import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "project-memory/scripts"))
from mockups import fingerprint, inventory

ASSETS = HERE.parents[1] / "assets"


def build(folder):
    fingerprint(folder)
    suite, _ = inventory(folder, generating=True)
    groups = {}
    for s in suite["screens"]:
        key, title, file = html.escape(s["id"]), html.escape(s["title"]), s["file"]
        groups.setdefault(s["journey"], []).append(
            f'<section><div><a href="{file}">{title}</a><br>{key} · {html.escape(s["requirement"])}</div>'
            f'<a href="{file}?chrome=0">Clean preview</a>{len(s["states"])} states</section>')
    rows = "".join(f'<h2>{html.escape(name)}</h2>' + "".join(items) for name, items in groups.items())
    links = " · ".join(f'<a href="{file}">{label}</a>' for file, label in
                       (("directions/comparison.html", "Compare directions"), ("components/index.html", "Components"))
                       if (folder / file).is_file())
    page = (ASSETS / 'gallery.html').read_text(encoding='utf-8')
    page = page.replace('__COUNT__', str(len(suite["screens"]))).replace('__LINKS__', links)
    page = page.replace('__TITLE__', html.escape(str(suite.get("title", "Screen gallery")))).replace('__ROWS__', rows)
    js = (ASSETS / 'preview-chrome.js').read_text(encoding='utf-8').replace('__SUITE__', json.dumps(suite))
    outputs = {"index.html": page, "preview-chrome.js": js}
    for name in outputs:
        target = folder / name
        if target.exists():
            body, _, marker = target.read_bytes().rpartition(b'\n')
            if marker != signature(body, name):
                raise ValueError(f"Preserved customized {name}. Merge manually using a scratch copy.")
    for name, value in outputs.items():
        raw = value.encode()
        (folder / name).write_bytes(raw + b'\n' + signature(raw, name))


def signature(raw, name):
    digest = hashlib.sha256(raw).hexdigest()
    return (f'<!-- managed {digest} -->' if name.endswith('.html') else f'// managed {digest}').encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        build(parser.parse_args().directory)
    except (ValueError, OSError, TypeError) as exc:
        sys.exit(str(exc))
