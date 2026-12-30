---
name: write-dev-tasks
description: >
  Break an approved PRD or technical design into ordered, testable developer
  tasks with yes/no acceptance. Use when asked for dev tasks, tickets, or a
  work breakdown. Do not write code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.10.0"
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

Carry an assumptions register across handoffs. Separate sourced facts from proposals, including transport, response codes, runtimes and test commands. Label unverified commands proposed. For each unresolved choice affecting observable behavior, record the D-* ID, owner if known, impact and required answer. Declare the IDs in `x-sdlc-assumptions` on the scoped document. Block dependent implementation until resolution and refresh the register on approval.

Put every applicable requirement, scenario and test-case ID in the task’s machine-readable `x-sdlc-covers` or batch Traces to list. Verify against approved sources with `work_graph.py trace <TASK-ID> --plan --compact` before setting ready. Carry unresolved assumptions forward as actual D-* blockers.

For UI tasks link the approved view IDs, screen paths, UI spec and design revision when present. Include expected responsive/state behavior and visual comparison in verification. A requested prototype with missing or stale evidence blocks readiness.

Run `work_graph.py artifacts --compact` before drafting. Resolve upstream prerequisites first. Use thin vertical slices with actual TC references, acceptance criteria, verification commands and expected files. Validate newly ready tasks again before handoff.

Use [candidate verification](../project-memory/references/verification.md) to link scope, obtain digest-bound approvals, and map required check IDs to the actual commands.

Use [project memory](../project-memory/SKILL.md) to retrieve the work ID and accepted baseline. Reuse existing issue or task IDs. Capture each actionable task with its design or acceptance references before handing off.

1. Read `AGENTS.md`, applicable requirements, and the named PRD/design. Check revision-bound prerequisite approvals from `context/decision-rights.md`. Stop for unapproved design, unresolved blocking review findings, or missing applicable requirements; use `shape-work` for an explicitly small change.
2. Find the home: first existing `docs/tasks/`, `docs/dev/`, a path `AGENTS.md` names, or a sibling of the design. **Adaptive task layout:**
   - **Tier S (`<= 4` tasks / single feature):** one batch file `docs/tasks/<slug>.md` (`type: task-batch` from [references/dev-tasks-template.md](references/dev-tasks-template.md)).
   - **Tier M / L (`>= 5` tasks or multi-module):** default to **one OKF file per task** (`type: task` from [references/task-item-template.md](references/task-item-template.md)) under `docs/tasks/<area-or-phase>/TASK-<AREA>-NN-<slug>.md` plus a gate task from [references/gate-task-template.md](references/gate-task-template.md). This eliminates single-file churn, unlocks goal-backward `x-sdlc-key-links` / `must-haves` checks, and supports **rolling-wave detailing** (later tasks may start at `x-sdlc-task-status: outline` with goal/covers/dependencies and be detailed to `ready` with **Read first**, **Verify**, and **Landmines** just before implementation).
3. Check the **Definition of ready** in `context/definition-of-done.md` (fallback if absent: clear scope boundaries, yes/no acceptance, zero unresolved blocking `D-*` decisions, linked contracts/mockups or `n/a`, and known verification commands). If Tier M/L requirements include auth/RBAC/PII (`R-AUTH-*`, `PERM/ABUSE`) and `docs/security/threat-model.md` does not exist yet, prompt once to initialize it (or record an explicit waiver) so `x-sdlc-threats` is populated rather than left empty. Complete the **Journey gap triage** table (`NOT A GAP` / `MUST-ADD` / `DEFER`) before slicing, order tasks as **skeleton (pending acceptance tests) → contract / schema → implement → QA / gate**, set `x-sdlc-qa-required: true` on slices needing a gate, and create a gate task from [references/gate-task-template.md](references/gate-task-template.md). Record blocking choices in `## Open decisions` (`D-<AREA>-N`) + `- **Blocked by:**` (and record each as a project-memory `decision` with `status: proposed` and `topic: D-<AREA>-N`; an accepted decision on that topic resolves it, a newer proposal reopens it, and older `question` records still work) so `work_graph.py next` holds blocked tasks until resolved. Use optional `x-sdlc-phase` (or `- **Phase:**`) when slicing multi-phase releases. In **Tier L** (`- **Delivery tier:** L` in `context/definition-of-done.md`): give every feature a QA task (`kind: qa`) that covers its requirements and every phase a gate task, use per-task files with a filled coverage checklist, and keep future phases at `outline` (rolling wave); `work_graph.py validate` warns when a feature has no QA or gate task. After writing tasks, run `python3 .agents/skills/project-memory/scripts/work_graph.py validate`, `work_graph.py analyze --compact`, `work_graph.py index --doc docs/index.md` (when `docs/index.md` exists), and `work_graph.py next`.
4. Each task: one kind, one priority (`high | medium | low`), one next skill, yes/no acceptance, real likely files or “could not find”, and traces to applicable requirement ids and design slice (or shaped-work id for a small change), qualified by artifact path and revision. No drive-by world refactor inside a feature task. **Complexity / Split Gate:** if a task touches 6+ likely files, spans 2+ subsystems/tracks, or modifies a God Node from `scan_repo.py impact` with mixed risks, split it into smaller independently shippable slices before coding.
5. **Tracked format (required):** per-task files use `type: task` (`x-sdlc-task-status: outline | draft | ready | in_progress | in_review | changes_requested | blocked | done | withdrawn`), and batch files use `type: task-batch` OKF frontmatter with a valid `status` (`outline | draft | review | stable | deprecated | archived | withdrawn`) where every task is a `## Task N — <title>` section with `- **Id:**`, `- **Priority:**`, `- **Status:**`, `- **Traces to:**` (R-/SC-/TC- ids), and `- **Evidence:**` bullets exactly as the template shows. Do not invent other frontmatter (`kind:`, `okf:`, `status: active`) or drop frontmatter on later slices: `work_graph.py` reads these fields, and anything else makes the work graph, coverage, and `next` silently empty. Before handoff, `work_graph.py validate` must exit 0 and `work_graph.py status` must list the new tasks.
6. Order is dependency-real (expand before readers). Parallel only with no shared contract. **Mid-flight re-scoping:** when an earlier task pivots from plan, run `work_graph.py impact <TASK-ID> --compact` and update only affected `draft`/`ready` downstream tasks — **never rewrite `done` tasks** (add a new follow-up task if completed work must change).

## Output

- Path: `docs/tasks/<slug>.md` (or per-task OKF files under `docs/tasks/<slug>/TASK-*.md`)
- Template: `references/dev-tasks-template.md` (and optional per-task `references/task-item-template.md`)

## Quality bar

- [ ] Task 1 is the smallest slice that proves the approach
- [ ] Later tasks do not assume code Task 1 has not shipped
- [ ] Batch done would fail today
- [ ] Count is as small as the risks require
- [ ] Applicable Must coverage is complete across the batch, or gaps block handoff; approvals match the source revisions
- [ ] `work_graph.py validate` exits 0 and `work_graph.py coverage` shows no untraced Must ids (or each gap is recorded as out of this release)
- [ ] Status changes later go through `work_graph.py mark <TASK-ID> --status done --evidence "<sha>: <check output>"`, not hand edits

## Done

1. Path
2. Task count and first title
3. Next skill for Task 1: `shape-work` or `implement-change`
