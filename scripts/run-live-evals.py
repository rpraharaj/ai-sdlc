#!/usr/bin/env python3
"""Opt-in live behavioral eval & skill-trigger benchmark harness (pure Python stdlib).

Validates skill-trigger accuracy and behavioral adherence against any local CLI
agent or wrapper command, and renders a self-contained zero-CDN HTML report.

Usage:
  # Offline dry-run: validate case schemas + baseline description-match trigger check
  python3 scripts/run-live-evals.py --dry-run --preset starter --html /tmp/ai-sdlc-eval.html

  # Live run against any local CLI/wrapper reading a JSON prompt payload on stdin:
  python3 scripts/run-live-evals.py --runner-cmd "my-agent-wrapper" --mode all --preset full
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("run-live-evals.py needs Python 3.9 or newer (on Windows, run it with `py -3`).")

ROOT = Path(__file__).resolve().parents[1]
LIVE_DIR = ROOT / "evals" / "live"
TRIGGER_CASES = LIVE_DIR / "trigger-cases.json"
BEHAVIORAL_CASES = LIVE_DIR / "behavioral-cases.json"
CONTINUITY_CASES = LIVE_DIR / "continuity-cases.json"

sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "project-memory" / "scripts"))
from pack_files import ENGINEERING_SKILLS, MINIMAL_SKILLS, STARTER_SKILLS  # noqa: E402
import memory as project_memory  # noqa: E402


def preset_skills(root: Path, preset: str) -> set[str]:
    all_skills = {p.name for p in (root / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()}
    if preset == "minimal":
        return set(MINIMAL_SKILLS) & all_skills
    if preset == "starter":
        return set(STARTER_SKILLS) & all_skills
    if preset == "engineering":
        return set(ENGINEERING_SKILLS) & all_skills
    return all_skills


TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{1,}")
STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "what",
    "your", "our", "use", "only", "not", "are", "was", "have", "has", "can",
    "just", "help", "should", "will", "how", "about", "need", "want", "before",
    "after", "all", "any", "one", "out", "new", "more", "right", "now",
}


def load_skill_catalog(preset: str) -> dict[str, dict]:
    selected = preset_skills(ROOT, preset)
    catalog: dict[str, dict] = {}
    for name in sorted(selected):
        skill_md = ROOT / "skills" / name / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8")
        desc = ""
        m = re.search(r"^description:\s*(?:>\s*\n((?:  [^\n]*\n?)+)|([^\n]+))", text, re.M)
        if m:
            desc = " ".join((m.group(1) or m.group(2) or "").split())
        catalog[name] = {"name": name, "description": desc, "body": text}
    return catalog


def _keywords(text: str) -> set[str]:
    return {tok for tok in TOKEN_RE.findall(text.lower()) if tok not in STOP_WORDS}


def offline_baseline_pick(prompt: str, catalog: dict[str, dict]) -> str:
    """Deterministic lexical baseline used by --dry-run to validate trigger descriptions."""
    p_low = prompt.lower()
    p_words = _keywords(prompt)
    best_name = ""
    best_score = -1.0
    for name, info in sorted(catalog.items()):
        name_words = set(name.split("-"))
        desc_words = _keywords(info["description"])
        score = 0.0
        if name in p_low:
            score += 6.0
        score += 2.0 * len(p_words & name_words)
        score += 1.0 * len(p_words & desc_words)
        if score > best_score:
            best_score = score
            best_name = name
    return best_name


def invoke_runner(runner_cmd: str, payload: dict, timeout: int = 120) -> tuple[str, float, str | None]:
    argv = shlex.split(runner_cmd)
    if not argv:
        raise ValueError("--runner-cmd must not be empty")
    start = time.monotonic()
    try:
        proc = subprocess.run(
            argv,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        elapsed = round(time.monotonic() - start, 3)
        if proc.returncode != 0:
            return proc.stdout, elapsed, (proc.stderr.strip() or f"exit code {proc.returncode}")
        return proc.stdout.strip(), elapsed, None
    except (OSError, subprocess.SubprocessError) as exc:
        return "", round(time.monotonic() - start, 3), str(exc)


def extract_skill_pick(response: str, valid_skills: set[str]) -> str:
    stripped = response.strip()
    if stripped in valid_skills:
        return stripped
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, dict) and isinstance(parsed.get("skill"), str):
            return parsed["skill"].strip()
    except json.JSONDecodeError:
        pass
    for skill in sorted(valid_skills, key=len, reverse=True):
        if re.search(rf"(?<![a-z0-9-]){re.escape(skill)}(?![a-z0-9-])", stripped):
            return skill
    return stripped[:60]


def grade_behavioral(response: str, assertions: dict) -> tuple[bool, list[str]]:
    low = response.lower()
    failures: list[str] = []
    must_any = assertions.get("must_contain_any") or []
    if must_any and not any(tok.lower() in low for tok in must_any):
        failures.append(f"expected at least one of {must_any!r}")
    for req in assertions.get("must_contain") or []:
        if req.lower() not in low:
            failures.append(f"missing required text {req!r}")
    for banned in assertions.get("must_not_contain") or []:
        if banned.lower() in low:
            failures.append(f"contained forbidden text {banned!r}")
    for pat in assertions.get("must_match_regex") or []:
        if not re.search(pat, response, re.I):
            failures.append(f"did not match regex {pat!r}")
    return len(failures) == 0, failures


def run_trigger_evals(cases: list[dict], catalog: dict[str, dict], runner_cmd: str | None) -> list[dict]:
    results: list[dict] = []
    valid = set(catalog.keys())
    catalog_summary = [{"name": k, "description": v["description"]} for k, v in sorted(catalog.items())]
    for case in cases:
        if case["expected_skill"] not in valid:
            continue
        if runner_cmd:
            payload = {
                "kind": "trigger",
                "prompt": case["prompt"],
                "catalog": catalog_summary,
                "instruction": "Return ONLY the single best matching skill name from catalog.",
            }
            raw, elapsed, err = invoke_runner(runner_cmd, payload)
            picked = extract_skill_pick(raw, valid) if not err else ""
        else:
            start = time.monotonic()
            picked = offline_baseline_pick(case["prompt"], catalog)
            elapsed = round(time.monotonic() - start, 4)
            err = None
        allowed = {case["expected_skill"]} | set(case.get("acceptable_alternatives") or [])
        forbidden = set(case.get("forbidden_skills") or [])
        passed = (err is None) and (picked in allowed) and (picked not in forbidden)
        results.append({
            "id": case["id"],
            "expected": case["expected_skill"],
            "picked": picked,
            "passed": passed,
            "forbidden_hit": picked in forbidden,
            "elapsed_sec": elapsed,
            "error": err,
        })
    return results


def run_behavioral_evals(cases: list[dict], catalog: dict[str, dict], runner_cmd: str | None) -> list[dict]:
    results: list[dict] = []
    for case in cases:
        skill_name = case["skill"]
        skill_body = catalog.get(skill_name, {}).get("body", "")
        if not skill_body:
            skill_path = ROOT / "skills" / skill_name / "SKILL.md"
            if skill_path.is_file():
                skill_body = skill_path.read_text(encoding="utf-8")
        if runner_cmd:
            payload = {
                "kind": "behavioral",
                "skill": skill_name,
                "skill_markdown": skill_body,
                "prompt": case["prompt"],
            }
            raw, elapsed, err = invoke_runner(runner_cmd, payload)
            if err:
                passed, failures = False, [f"runner error: {err}"]
            else:
                passed, failures = grade_behavioral(raw, case["assertions"])
            excerpt = raw[:240]
        else:
            # Dry-run: validate schema and confirm skill instructions exist
            passed = bool(skill_body and case.get("assertions"))
            failures = [] if passed else ["missing skill body or assertions"]
            elapsed = 0.0
            err = None
            excerpt = "(dry-run schema check)"
        results.append({
            "id": case["id"],
            "skill": skill_name,
            "passed": passed,
            "failures": failures,
            "elapsed_sec": elapsed,
            "error": err,
            "excerpt": excerpt,
        })
    return results


def run_continuity_evals(cases: list[dict], runner_cmd: str | None) -> list[dict]:
    """Measure memory recall precision (offline) and correction-rate delta with vs without memory (live)."""
    results: list[dict] = []
    for case in cases:
        recs = case.get("records") or []
        docs = {
            r["id"]: project_memory.tokenize_search_text(
                f"{r.get('topic', '')} {r.get('topic', '')} {r.get('summary', '')} {r.get('reason', '')}"
            )
            for r in recs
        }
        q_tokens = project_memory.tokenize_search_text(case.get("query") or case.get("prompt", ""))
        ranked = project_memory.bm25_rank(docs, q_tokens)
        top_id = ranked[0][0] if ranked else ""
        recall_hit = top_id == case.get("expected_top_record")
        by_id = {r["id"]: r for r in recs}
        recalled_ctx = [by_id[rid] for rid, _ in ranked[:3] if rid in by_id]

        if runner_cmd:
            raw_no_mem, t_no, err_no = invoke_runner(runner_cmd, {
                "kind": "continuity_baseline",
                "prompt": case["prompt"],
                "recalled_memory": [],
            })
            raw_with_mem, t_with, err_with = invoke_runner(runner_cmd, {
                "kind": "continuity_with_memory",
                "prompt": case["prompt"],
                "recalled_memory": recalled_ctx,
            })
            base_ok = (err_no is None) and grade_behavioral(raw_no_mem, case["assertions"])[0]
            if err_with:
                mem_ok, failures = False, [f"runner error: {err_with}"]
            else:
                mem_ok, failures = grade_behavioral(raw_with_mem, case["assertions"])
            correction_avoided = (not base_ok) and mem_ok
            passed = recall_hit and mem_ok
            elapsed = round(t_no + t_with, 3)
            err = err_with or err_no
        else:
            passed = recall_hit and bool(case.get("assertions"))
            failures = [] if passed else [f"expected top recall {case.get('expected_top_record')!r}, got {top_id!r}"]
            base_ok = None
            mem_ok = None
            correction_avoided = None
            elapsed = 0.0
            err = None
        results.append({
            "id": case["id"],
            "expected_top_record": case.get("expected_top_record", ""),
            "recalled_top_record": top_id,
            "recall_hit": recall_hit,
            "baseline_passed": base_ok,
            "with_memory_passed": mem_ok,
            "correction_avoided": correction_avoided,
            "passed": passed,
            "failures": failures,
            "elapsed_sec": elapsed,
            "error": err,
        })
    return results


def render_html_report(report: dict) -> str:
    esc = html.escape
    trig = report["triggers"]
    beh = report["behavioral"]
    cont = report.get("continuity") or []
    t_pass = sum(1 for r in trig if r["passed"])
    b_pass = sum(1 for r in beh if r["passed"])
    c_pass = sum(1 for r in cont if r["passed"])
    c_avoided = sum(1 for r in cont if r.get("correction_avoided"))
    t_rows = "\n".join(
        f"<tr><td>{esc(r['id'])}</td><td><code>{esc(r['expected'])}</code></td>"
        f"<td><code>{esc(r['picked'])}</code></td>"
        f"<td class=\"{'ok' if r['passed'] else 'bad'}\">{'PASS' if r['passed'] else 'FAIL'}</td>"
        f"<td>{r['elapsed_sec']}s</td></tr>"
        for r in trig
    )
    b_rows = "\n".join(
        f"<tr><td>{esc(r['id'])}</td><td><code>{esc(r['skill'])}</code></td>"
        f"<td class=\"{'ok' if r['passed'] else 'bad'}\">{'PASS' if r['passed'] else 'FAIL'}</td>"
        f"<td>{esc('; '.join(r['failures']) or 'ok')}</td>"
        f"<td>{r['elapsed_sec']}s</td></tr>"
        for r in beh
    )
    c_rows = "\n".join(
        f"<tr><td>{esc(r['id'])}</td><td><code>{esc(r['expected_top_record'])}</code></td>"
        f"<td><code>{esc(r['recalled_top_record'])}</code></td>"
        f"<td class=\"{'ok' if r['passed'] else 'bad'}\">{'PASS' if r['passed'] else 'FAIL'}</td>"
        f"<td>{esc('; '.join(r['failures']) or ('correction avoided' if r.get('correction_avoided') else 'ok'))}</td></tr>"
        for r in cont
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AI SDLC Live Eval Report</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; margin: 24px; color: #1a202c; background: #f8fafc; }}
  h1, h2 {{ margin-bottom: 8px; }}
  .cards {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 16px 0 24px; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 14px 18px; min-width: 180px; }}
  .num {{ font-size: 1.5rem; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; margin-bottom: 24px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; font-size: 0.9rem; }}
  th {{ background: #f1f5f9; }}
  .ok {{ color: #166534; font-weight: 700; }}
  .bad {{ color: #991b1b; font-weight: 700; }}
</style>
</head>
<body>
  <h1>AI SDLC Behavioral, Trigger &amp; Continuity Eval Report</h1>
  <p>Mode: <strong>{esc(report['mode'])}</strong> | Preset: <strong>{esc(report['preset'])}</strong> | Runner: <code>{esc(report['runner'])}</code></p>
  <div class="cards">
    <div class="card"><div>Trigger Accuracy</div><div class="num">{t_pass} / {len(trig)}</div></div>
    <div class="card"><div>Behavioral Checks</div><div class="num">{b_pass} / {len(beh)}</div></div>
    <div class="card"><div>Memory Continuity</div><div class="num">{c_pass} / {len(cont)}</div></div>
    <div class="card"><div>Corrections Avoided</div><div class="num">{c_avoided}</div></div>
    <div class="card"><div>Catalog Size</div><div class="num">{report['catalog_size']} skills</div></div>
  </div>
  <h2>Skill-Trigger Results</h2>
  <table>
    <thead><tr><th>Case</th><th>Expected</th><th>Picked</th><th>Status</th><th>Time</th></tr></thead>
    <tbody>{t_rows or '<tr><td colspan="5">(none run)</td></tr>'}</tbody>
  </table>
  <h2>Behavioral Adherence Results</h2>
  <table>
    <thead><tr><th>Case</th><th>Skill</th><th>Status</th><th>Details</th><th>Time</th></tr></thead>
    <tbody>{b_rows or '<tr><td colspan="5">(none run)</td></tr>'}</tbody>
  </table>
  <h2>Memory Continuity Results</h2>
  <table>
    <thead><tr><th>Case</th><th>Expected Record</th><th>Recalled Top</th><th>Status</th><th>Details</th></tr></thead>
    <tbody>{c_rows or '<tr><td colspan="5">(none run)</td></tr>'}</tbody>
  </table>
</body>
</html>
"""


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("all", "triggers", "behavioral", "continuity"), default="all")
    parser.add_argument("--preset", choices=("minimal", "starter", "engineering", "full"), default="full")
    parser.add_argument("--dry-run", action="store_true", help="validate schemas and run offline lexical baseline without calling an LLM")
    parser.add_argument("--runner-cmd", help="shell command reading JSON prompt payload from stdin and printing model response to stdout")
    parser.add_argument("--html", type=Path, help="optional path to write a self-contained zero-CDN HTML report")
    parser.add_argument("--compact", action="store_true", help="minified JSON output")
    args = parser.parse_args()

    if not args.dry_run and not args.runner_cmd:
        parser.error("pass either --dry-run (offline validation) or --runner-cmd <cmd> (live model run)")

    catalog = load_skill_catalog(args.preset)
    trigger_cases = json.loads(TRIGGER_CASES.read_text(encoding="utf-8"))
    behavioral_cases = json.loads(BEHAVIORAL_CASES.read_text(encoding="utf-8"))
    continuity_cases = json.loads(CONTINUITY_CASES.read_text(encoding="utf-8")) if CONTINUITY_CASES.is_file() else []

    runner = None if args.dry_run else args.runner_cmd
    trig_res = run_trigger_evals(trigger_cases, catalog, runner) if args.mode in ("all", "triggers") else []
    beh_res = run_behavioral_evals(behavioral_cases, catalog, runner) if args.mode in ("all", "behavioral") else []
    cont_res = run_continuity_evals(continuity_cases, runner) if args.mode in ("all", "continuity") else []

    report = {
        "mode": args.mode,
        "preset": args.preset,
        "dry_run": args.dry_run,
        "runner": "offline-baseline" if args.dry_run else args.runner_cmd,
        "catalog_size": len(catalog),
        "summary": {
            "triggers_passed": sum(1 for r in trig_res if r["passed"]),
            "triggers_total": len(trig_res),
            "behavioral_passed": sum(1 for r in beh_res if r["passed"]),
            "behavioral_total": len(beh_res),
            "continuity_passed": sum(1 for r in cont_res if r["passed"]),
            "continuity_total": len(cont_res),
            "corrections_avoided": sum(1 for r in cont_res if r.get("correction_avoided")),
        },
        "triggers": trig_res,
        "behavioral": beh_res,
        "continuity": cont_res,
    }

    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render_html_report(report), encoding="utf-8")

    print(json.dumps(report, separators=(",", ":")) if args.compact else json.dumps(report, indent=2))
    if args.dry_run:
        # Dry-run verifies schema validity, behavioral fixture integrity, and stdlib BM25 continuity recall
        beh_ok = all(r["passed"] for r in beh_res)
        cont_ok = all(r["passed"] for r in cont_res)
        return 0 if (beh_ok and cont_ok) else 1
    all_ok = all(r["passed"] for r in trig_res) and all(r["passed"] for r in beh_res) and all(r["passed"] for r in cont_res)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
