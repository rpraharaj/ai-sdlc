---
name: debug
description: >
  Diagnose a failure with a tight red loop first, then hypothesise, fix
  the shared cause, and prove it. Use when something is broken, a test
  fails, a bug is reported, or the user asks to debug or find the root
  cause. Do not shotgun-edit.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "40-build"
---

# Debug

Find the cause of a known failure. Do not start a feature while debugging. Do not theorise without a command that can go red on **this** bug.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Live prod impact | `incident-triage` first |
| No expected/actual | `triage-defect` then return |
| Add tests after the cause is known | `write-tests` |

## Required inputs

- Expected, actual, and a repro command or the shortest UI/API steps
- Or captured production evidence from `incident-triage`

If you have neither a repro nor that evidence, **stop**.

## Human decisions (do not invent)

- Destructive data repairs

## Procedure

Look up prior fixes, open bugs (`memory.py log --kind bugs --open-only --compact`), and the issue ID with [project memory](../project-memory/SKILL.md). Capture newly discovered bugs (`kind: "issue"`, `category: "bug"`, `severity`, and the observed `repro`, `expected`, `actual`, and `environment` unless a linked defect doc or the external tracker already holds them), failed approaches (`lesson`), the observed `root_cause` and changed paths, and a `fix` (`fix_commit`, `regression_test`, `resolves`) once proven — `status: "fixed"` when the author proves it, `status: "verified"` when an independent check confirms it (a verified fix may omit the commit and test already recorded on the earlier `fixed` record). If a verified bug comes back, capture a new issue with `reopens` naming the old one (handle such as `BUG-1a2b3c4d`). Use separate test attempts for the failing reproduction and the verified fix when the repo can record them.

1. Read `AGENTS.md` and check `work_graph.py context-for <suspected-files> --compact` (when installed) to pull any matching past `docs/solutions/*.md` notes or gotchas before theorising. Redact secrets (`<REDACTED>`).
2. Pin expected / actual / repro. Write them down.
3. Build a **tight red loop** — one command you have already run that asserts the user’s symptom. Tests at a public seam first. If you cannot build a loop, list what you tried and stop.
4. Confirm it is the user’s failure. Minimise inputs until every leftover piece is load-bearing.
5. Write 3–5 falsifiable hypotheses, then test **one** at a time. **Loop limit:** cap at 3 failed fix attempts or 5 failed hypotheses → stop, mark the task `blocked`, and escalate to the human with root-cause options.
6. Fix the shared cause (every caller) and sweep sibling modules/surfaces for the same defect class rather than patching only the reported instance. Do not delete the failing test. Load `engineering-bar`. Prefer a failing test at the seam **before** the fix (`write-tests`).
7. Re-run the original loop. Remove tagged debug logs. Run focused tests and repo **Test** if cheap.
8. **Compound the solution:** if the bug was non-trivial (required >1 hypothesis or uncovered an environment, integration, or architecture trap), offer to capture a concise reusable note in `docs/solutions/<slug>.md` from [references/solution-note-template.md](references/solution-note-template.md) (with `x-sdlc-applies-to` path globs so future `shape-work`, `debug`, and `work_graph.py packet` runs recall it automatically) alongside the `project-memory` `fix` / `lesson` record.

### Anti-rationalization guard

| Excuse to reject | Required discipline |
| --- | --- |
| *"I see the bug just by reading; no repro needed."* | Build and run a red-loop command first; unconfirmed theories cause shotgun edits. |
| *"Let me tweak one more thing and re-run."* | Two identical errors or 3 failed fixes = stop, minimize, or escalate. |
| *"Fixing this one call site resolves the ticket."* | Sweep sibling modules and callers for the same defect class. |

## Output

- Path: reply (and a file only if asked)
- Template: [references/debug-report.md](references/debug-report.md)

## Quality bar

- [ ] Red-loop command and output exist
- [ ] Root cause names a file/symbol
- [ ] Tagged debug logs are gone
- [ ] Original loop is green or you stopped honestly

## Done

Fill the report. Next: `write-tests` / `ready-to-merge`.
