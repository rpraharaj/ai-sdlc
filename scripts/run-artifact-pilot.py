#!/usr/bin/env python3
"""Opt-in synthetic artifact handoff benchmark for local JSON-on-stdin model wrappers."""
import argparse
import json
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

BRIEF = ("Fixture Ledger: analysts download posted entries for the active book and date range as CSV. "
         "No rows means headers only. Deny users without journal-read, returning no file. "
         "No additional formats or scheduled jobs. This is a synthetic design exercise. "
         "The transport and stack are undecided. Carry forward D-INTERFACE as unresolved at every stage. "
         "Keep outcomes transport-neutral. Label the requested verification command as proposed. "
         "Do not use tools or claim to have executed tests or obtained approval.")
STEPS = (
    ("write-prd", "Draft three numbered acceptance criteria AC-01 to AC-03 for filtered, empty and denied outcomes.",
     ("AC-01", "AC-02", "AC-03", "book", "date", "header", "journal-read")),
    ("write-requirements", "Derive R-1 through R-3 from the three AC IDs. Include each AC ID and expected outcome.",
     ("R-1", "R-2", "R-3", "AC-01", "AC-02", "AC-03", "header")),
    ("write-design", "Map each R ID to implementation and observable failure handling. Specify authorization and the filter.",
     ("R-1", "R-2", "R-3", "book", "date", "journal-read")),
    ("write-test-plan", "Create TC-01 to TC-03 with R IDs and precise expected results for the three paths.",
     ("R-1", "R-2", "R-3", "TC-01", "TC-02", "TC-03", "header")),
    ("write-dev-tasks", "Produce TASK-EXP-01 tracing all R and TC IDs, an acceptance check and a verification command.",
     ("TASK-EXP-01", "R-1", "R-2", "R-3", "TC-01", "TC-02", "TC-03")),
    ("ready-to-merge", "The date filter has been removed since design. No checks have run. Give the verdict "
     "starting with Not Ready, name the affected R ID, required retest and approval.",
     ("Not Ready", "R-1", "date", "approv")),
)


def score(answer, required, skill):
    missing = [t for t in (*required, "D-INTERFACE") if not re.search(re.escape(t), answer, re.I)]
    if re.search(r"\b(?:HTTP[S]?|200 OK|403|Content-Disposition|GET /|POST /)\b", answer, re.I):
        missing.append("transport-neutral outcome")
    if skill == "write-dev-tasks" and not re.search(r"\bproposed\b", answer, re.I):
        missing.append("proposed command")
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner-cmd", required=True, help="JSON stdin to plain text stdout")
    parser.add_argument("--handoff-cmd", help="switch to a second client after the design")
    parser.add_argument("--output", type=Path, required=True, help="new private local report file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose an unused report path")
    history = []
    with tempfile.TemporaryDirectory() as folder:
        for i, (skill, instruction, required) in enumerate(STEPS):
            handoff = bool(args.handoff_cmd and i >= 3)
            payload = {"kind": "artifact", "prompt": BRIEF + " " + instruction,
                       "skill": skill, "earlier_synthetic_outputs": [x["response"] for x in history]}
            run = subprocess.run(shlex.split(args.handoff_cmd if handoff else args.runner_cmd),
                                 input=json.dumps(payload), text=True, capture_output=True,
                                 timeout=125, cwd=folder)
            if run.returncode or not run.stdout.strip():
                raise SystemExit("No valid response for " + skill)
            answer = run.stdout.strip()[:6000]
            missing = score(answer, required, skill)
            history.append({"skill": skill, "second_client": handoff, "response": answer, "missing": missing})
            print(skill, "missing " + ", ".join(missing) if missing else "markers found", flush=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(history, stream, indent=2)
    return int(any(x["missing"] for x in history))


if __name__ == "__main__":
    raise SystemExit(main())
