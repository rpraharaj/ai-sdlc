---
name: write-dev-tasks
description: >
  Break a PRD or technical design into ordered tasks with yes/no
  acceptance. Use when the user asks for tickets, a task breakdown,
  detailed dev tasks, or a work plan. Do not write product code. Do not
  invent a backlog for a one-file change.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "20-shape"
---

# Write dev tasks

Turn an agreed **what/how** into ordered slices. This is not a PRD, not a design, and not `shape-work`.

Do not implement. Do not open tracker issues unless the user asked and a tracker CLI this repo already uses works.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Product why still open | `write-prd` |
| How still open | `write-design` |
| Exactly one small slice | `shape-work` |
| Start coding | `implement-change` |

If there is only one small task, **stop** and run `shape-work`.

## Required inputs

- PRD and/or design the user pointed at
- Applicable requirements and approved design revision, or an explicitly shaped small-change baseline
- `AGENTS.md`

If none exists and the work is large, **stop** and offer `write-prd` or `write-design`.

## Human decisions (do not invent)

- Opening tracker issues
- Parallelism that shares a contract

## Procedure

Use [project memory](../project-memory/SKILL.md) to retrieve the work ID and accepted baseline. Reuse existing issue or task IDs. Capture each actionable task with its design or acceptance references before handing off.

1. Read `AGENTS.md`, applicable requirements, and the named PRD/design. Check revision-bound prerequisite approvals from `context/decision-rights.md`. Stop for unapproved design, unresolved blocking review findings, or missing applicable requirements; use `shape-work` for an explicitly small change.
2. Find the home: first existing `docs/tasks/`, `docs/dev/`, a path `AGENTS.md` names, or a sibling of the design. Name: `docs/tasks/<slug>.md`.
3. Open [references/dev-tasks-template.md](references/dev-tasks-template.md). Copy every heading. Write `n/a — <reason>` when unused. For multi-task features or releases, complete the **Journey gap triage** table (`NOT A GAP` / `MUST-ADD` / `DEFER`) before slicing so missing API bridges, seed wiring, or UI seams are caught up front. For multi-track DAG execution, optionally create per-task OKF spec files from [references/task-item-template.md](references/task-item-template.md) (including `x-sdlc-key-links` and goal-backward `must-haves` for critical wiring), then run `python3 .agents/skills/project-memory/scripts/work_graph.py validate`, `work_graph.py analyze --compact` (pre-execution cross-artifact consistency check for uncovered requirements, orphan tasks, duplicate IDs, and vague acceptance criteria), and `next`.
4. Each task: one kind, one priority (`high | medium | low`), one next skill, yes/no acceptance, real likely files or “could not find”, and traces to applicable requirement ids and design slice (or shaped-work id for a small change), qualified by artifact path and revision. No drive-by world refactor inside a feature task. **Complexity / Split Gate:** if a task touches 6+ likely files, spans 2+ subsystems/tracks, or modifies a God Node from `scan_repo.py impact` with mixed risks, split it into smaller independently shippable slices before coding.
5. Order is dependency-real (expand before readers). Parallel only with no shared contract. **Mid-flight re-scoping:** when an earlier task pivots from plan, run `work_graph.py impact <TASK-ID> --compact` and update only affected `draft`/`ready` downstream tasks — **never rewrite `done` tasks** (add a new follow-up task if completed work must change).

## Output

- Path: `docs/tasks/<slug>.md` (or per-task OKF files under `docs/tasks/<slug>/TASK-*.md`)
- Template: `references/dev-tasks-template.md` (and optional per-task `references/task-item-template.md`)

## Quality bar

- [ ] Task 1 is the smallest slice that proves the approach
- [ ] Later tasks do not assume code Task 1 has not shipped
- [ ] Batch done would fail today
- [ ] Count is as small as the risks require
- [ ] Applicable Must coverage is complete across the batch, or gaps block handoff; approvals match the source revisions

## Done

1. Path
2. Task count and first title
3. Next skill for Task 1: `shape-work` or `implement-change`
