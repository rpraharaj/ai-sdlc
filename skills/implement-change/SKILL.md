---
name: implement-change
description: >
  Implement a scoped change in this repository using existing patterns.
  Use when the user wants a feature, bug fix, or code change applied and
  the ask is already shaped or is a clear small change. Do not claim
  done without command output.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "40-build"
---

# Implement change

Apply the smallest change that satisfies the request. Do not orchestrate other agents unless the user asked.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Empty tree / no app | `start-project` |
| Vague ask, several product decisions | `shape-work` first |
| Production incident | `incident-triage` |
| Known failure, find the cause | `debug` |

A clear small change (one behavior, likely files obvious) does not need a shape document.

## Required inputs

- A shaped task or a clear small change
- `AGENTS.md` commands
- Applicable requirement/defect or shaped-work acceptance references and approved baseline when the program requires it

## Human decisions (do not invent)

- Adding a new dependency when a lower rung would do (say why if you add one)
- Waiving an engineering-bar fail

## Procedure

Use [project memory](../project-memory/SKILL.md) to retrieve the task, accepted decisions, and current unlinked changes before editing. Record actual changed paths and the requirements or issues they address at a meaningful checkpoint and before handoff.

1. Read `AGENTS.md` and **only the task's subgraph** before editing: the task spec, linked requirements/contracts/ADRs (`work_graph.py impact` when present), `scan_repo.py impact` on target files, and active decisions/open issues (`memory.py context --active-only`). Use recorded commands from `AGENTS.md`.
2. If the target has no runnable product yet, run `start-project` and verify the scaffold before implementing the shaped feature. Installed pack files and planning artifacts are bootstrap inputs. Hand off to the user if the scaffold needs a stack decision.
3. If the request is vague, run `shape-work` and stop unless they already told you to implement the result.
4. Load `../engineering-bar/SKILL.md`. Climb Minimum path. Search this repo for an existing helper first.
5. Bug fix: find every caller; fix the shared cause once.
6. Touch only files the request and its tests need. No drive-by refactors. Do not edit generated paths in `AGENTS.md`.
   Preserve requirement/defect or shaped-work acceptance references through implementation and tests. Stop if the applicable approved baseline is missing, stale, or has unresolved blocking findings; check evidence using `context/decision-rights.md` when installed. When touching a high-fan-in module or certified glossary entity, check `scan_repo.py impact <path>` (if `onboard-codebase` is installed) and `context/glossary.md` so you do not break callers or conflate domain terms. When editing high-fan-in modules or certified domain entities named in `context/glossary.md`, check blast radius via `onboard-codebase`'s `scan_repo.py impact <path>` (if installed) and avoid silent cross-boundary coupling.
7. Prove: focused test, then **Test**, then **Lint** / **Typecheck** if known. Never claim pass without this session’s output. Missing tests → `write-tests`. UI → `verify-ui`. **Loop limit:** after 3 failed fix or validator attempts on the same failure (or 2 failed review/QA rounds), stop, mark the task `blocked`, and escalate to the human owner with root-cause options instead of thrashing.
8. Walk the diff against `engineering-bar`. Fix fails or get an explicit waiver.

## Output

- Path: the product diff
- Template: [references/implement-report.md](references/implement-report.md)

## Quality bar

- [ ] Acceptance checks pass or were not specified
- [ ] Commands run are listed with exit status
- [ ] No secrets
- [ ] Engineering-bar fails are fixed or waived

## Done

Fill the report template. Do not commit unless asked. Next: `write-tests` / `verify-ui` / `ready-to-merge`.
