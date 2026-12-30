#!/usr/bin/env python3
"""Compare captured UI against an approved suite, without decoding untrusted PNGs or editing baselines."""
import argparse
import base64
import html
import json
import subprocess
import sys
from pathlib import Path

MEMORY = Path(__file__).resolve().parents[2] / "project-memory/scripts"
sys.path.insert(0, str(MEMORY))
from mockups import inventory, require, valid_capture


def figure(title, raw):
    encoded = base64.b64encode(raw).decode("ascii")
    return f'<figure><figcaption>{title}</figcaption><img alt="{title}" src="data:image/png;base64,{encoded}"></figure>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    suite = args.suite.resolve()
    require(not args.report.resolve().is_relative_to(suite) and not args.actual.resolve().is_relative_to(suite),
            "Keep actual screenshots and reports outside the baseline")
    result = subprocess.run([sys.executable, str(MEMORY / "work_graph.py"), "artifacts", "--compact"],
                            capture_output=True, text=True, encoding="utf-8", check=True, timeout=60)
    rows = json.loads(result.stdout)["rows"]
    matches = [r for r in rows if r["role"] == "prototype" and r.get("mockup", {}).get("path") ==
               suite.relative_to(Path.cwd().resolve()).as_posix()]
    require(matches and all(r["state"] == "current" for r in matches), "Obtain approval for this exact suite first")
    _, matrix = inventory(suite)
    report = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
              'content="width=device-width,initial-scale=1"><title>UI comparison</title>'
              '<style>body{font:16px system-ui;margin:3%;color:#182938}section{display:flex;gap:1%;flex-wrap:wrap}'
              'figure{margin:0;flex:1 1 360px;min-width:0}img{width:100%}figcaption{padding:1rem 0}</style>'
              '<h1>UI comparison</h1><p>Review visual differences and exercise real interactions separately.</p>']
    changed = []
    for target in matrix:
        name = "-".join(map(str, target)) + ".png"
        before = (suite / "reviews/screenshots" / name).read_bytes()
        path = args.actual / name
        after = path.read_bytes() if path.is_file() and not path.is_symlink() else b""
        valid = valid_capture(after, target[1])
        state = "Missing or wrong dimensions" if not valid else "Changed" if before != after else "Identical bytes"
        if not valid or before != after:
            changed.append(name)
        report.append(f'<h2>{html.escape(name)} · {state}</h2><section>' + figure("Approved", before)
                      + (figure("Application", after) if valid else '') + '</section>')
    with args.report.open("x", encoding="utf-8") as stream:
        stream.write("".join(report) + "</html>")
    print(json.dumps({"cases": len(matrix), "review": changed}))
    return int(bool(changed))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit("Unverified: " + str(exc))
