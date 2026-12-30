#!/usr/bin/env python3
"""Opt-in paired synthetic visual benchmark. Never send product files or execute model HTML."""
import argparse
import hashlib
import json
import random
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / 'evals/live/visual-cases.json').read_text(encoding='utf-8'))
BASE = """Use realistic content, shared semantic CSS variables, consistent inline SVG icons, clear typography,
a primary action, intentional surfaces, high contrast, responsive peer layouts, accessible controls and honest states."""
TASK = """Synthetic design benchmark. Use only this prompt. Do not use tools, files or network.
Return only one complete offline HTML document, no markdown. Use inline CSS and vanilla JS.
Design one polished responsive product experience with the primary journey working, mobile and desktop.
Keep the code under 8000 characters. No external resources or links. Include a viewport meta tag.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runner', action='append', default=[], help='LABEL=command reading prompt on stdin or via {prompt} argument')
    parser.add_argument('--cases', nargs='+', choices=list(CASES), default=list(CASES)[:3])
    parser.add_argument('--out', type=Path, required=True, help='new private directory outside the pack')
    parser.add_argument('--live', action='store_true', help='consume client quota')
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ROOT) or args.out.exists():
        parser.error('choose a new private folder outside the pack')
    runners = dict(r.partition('=')[::2] for r in args.runner)
    if args.live and (not runners or not all(runners.values())):
        parser.error('supply labeled --runner commands')
    guidance = (ROOT / 'skills/design-interface/references/patterns.md').read_text(encoding='utf-8')
    args.out.mkdir(parents=True, mode=0o700)
    rows = []
    for case in args.cases:
        for name, command in (runners or {'dry-run': ''}).items():
            arms = [('baseline', BASE), ('enhanced', BASE + '\n' + guidance)]
            random.SystemRandom().shuffle(arms)
            for slot, (arm, rules) in zip('AB', arms):
                prompt = TASK + CASES[case] + '\n' + rules
                blind = f'{case}-{len(rows)//2+1}-{slot}'
                row = dict(id=blind, client=name, arm=arm, case=case,
                           prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), status='dry-run')
                if args.live:
                    start = time.monotonic()
                    try:
                        with tempfile.TemporaryDirectory() as temp:
                            argv = shlex.split(command)
                            stdin = '' if '{prompt}' in argv else prompt
                            p = subprocess.run([prompt if a == '{prompt}' else a for a in argv],
                                               input=stdin, text=True, encoding='utf-8',
                                               cwd=temp, capture_output=True, timeout=180)
                        answer = p.stdout.strip().removeprefix('```html').removesuffix('```').strip()
                        row['status'] = 'invalid'
                        if not p.returncode and answer.lower().startswith(('<!doctype html', '<html')) and answer.lower().endswith('</html>'):
                            (args.out / (blind + '.txt')).write_text(answer, encoding='utf-8')
                            row.update(status='received', characters=len(answer))
                        elif p.returncode:
                            row['status'] = f'client exit {p.returncode}'
                    except (OSError, subprocess.TimeoutExpired) as exc:
                        row['status'] = type(exc).__name__
                    row['seconds'] = round(time.monotonic()-start, 1)
                rows.append(row)
                print(blind, row['status'], flush=True)
                (args.out / 'key.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    return int(any(r['status'] not in ('received','dry-run') for r in rows))


if __name__ == '__main__':
    raise SystemExit(main())
