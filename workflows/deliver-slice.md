# deliver-slice

Take one shaped slice to merge-ready.

## When to use

A task or shaped slice is already clear enough to code.

> **Quick Change fast-path:** apply the eligibility and completion checks in `implement-change` before starting this workflow. A qualifying independent edit finishes there. Tracked tasks, expanded scope and required independent reviews follow the full workflow below, including the author and reviewer gate. Reuse current preflight and clean closeout evidence until the candidate changes.

## When not to use

Why or how is still open — `shape-initiative` or `design-initiative`. Do not start here from a slogan.

## Inputs

- Shaped work or a `write-dev-tasks` item with yes/no acceptance
- `AGENTS.md` commands

## Outputs

- Implementation + tests
- Review findings
- Ready-to-merge record with command output

## Steps

Run `work_graph.py artifacts --strict --compact` for tracked work. Resolve missing or stale build prerequisites. Check linked requirements and approval digests with `work_graph.py validate --compact`. Stop for owner confirmation on missing or changed approvals.

1. Skill: `shape-work` if the task is still loose (verify Definition of Ready in `context/definition-of-done.md` and confirm no blocking open `D-*` decisions)
   Agent profile: `planner`
   Stop if: acceptance checks cannot be written or blocking `D-*` decisions remain open
   Note: record each open choice as a proposed project-memory `decision` with `topic: D-<AREA>-N`; accepting it (with approval evidence as `source`) unblocks the task
2. Skill: `create-mockup` if the slice adds a new screen or UI element and the owner wants an HTML mockup or variant preview first
   Agent profile: `planner`
   For requested previews use `design-interface` first. Have an implementer build the preview shell only. Require `verify-mockup` (verifier), `review-mockup` (reviewer) and owner acceptance of the current revision before implementing.
3. Skill: `implement-change`
   Agent profile: `implementer`
   Note: use a normal branch and start from `work_graph.py packet <TASK-ID> --compact` to avoid context rot (opt-in Git worktree only when running concurrent parallel workers)
4. Skill: `write-tests`
   Agent profile: `implementer`
   Note: capture RED-before-GREEN failure proof for new behavior or bug fixes; name each test after the R-/SC- id it proves (behavioral tests, never `readFileSync` source-text greps). When the first behavioral test lands and `AGENTS.md` still has `Guarded acceptance tests: (none)`, offer in one line to configure the test glob. Capture each bug found as an `issue` tagged with `task: "<TASK-ID>"` (and `feature` when applicable), `severity`, `repro`, `expected`, and `actual`; record the author's `fix` as `fixed`, and the independent check as `verified` (it inherits the commit and test)
5. Skill: `verify-ui` if the slice touches UI
   Agent profile: `implementer`
   Note: include an entry-to-exit navigation walkthrough from signed-in `/` across primary nav routes (checking auth/shell chrome and stale placeholder copy)
6. Skill: `a11y-pass` if the slice adds or changes interactive UI
   Agent profile: `reviewer`
7. Skill: `review-change`
   Agent profile: `reviewer`
   Note: Two-Stage Gate — Stage 1 Spec & Scope Compliance blocks Stage 2 Engineering Quality
   Stop if: reviewer would edit the diff or Stage 1 spec compliance fails
8. **Human gate:** Author + reviewer accept the reviewed revision; record evidence in the approval home named by `context/decision-rights.md`. Resolve blocking findings before the gate.
9. Skill: `ready-to-merge`
   Agent profile: `verifier`
   Note: run `acceptance_guard.py pending-summary`, `work_graph.py coverage` (with `--strict` / `--junit` when configured), and triage any gap as `fix now`, `defer`, `withdraw`, or `accept`
   Stop if: any required check is failed, unknown, or not run without an authorized revision-bound waiver; rerun affected checks and approvals after edits
10. Skill: `pack-doctor` (final slice close-out: `doctor.py closeout [--strict]` — skip re-running if Step 9 already printed `clean` with zero subsequent edits)
    Agent profile: `verifier`
    Note: in Tier L (`context/definition-of-done.md`) closeout runs strict and blocks on PRD acceptance and coverage-checklist gaps; refresh `work_graph.py index --doc docs/index.md`. In Tier S, pure documentation/memory nudges report as notes while engineering gates still block. Mark finished tasks with `work_graph.py mark <TASK-ID> --status done --evidence "<sha>: <check output>"`, capture a concise `project-memory` checkpoint tagged with `task` (and `feature` when applicable), sync `project-wiki` when behavior changed, then repeat checks and the Ready verdict on the resulting candidate as described in `.agents/skills/project-memory/references/verification.md`. Run closeout again after any edits
    Stop if: `closeout` still lists blocking items and no human recorded why they stay open

## Failure

Missing command output → not ready. Deleted or weakened acceptance test (`acceptance_guard.py`) → fail. Unverified UI → fail. Open `S1`/`S2` bug or blocker in `project-memory` → fail. **Loop limits:** after 2 `changes_requested` review/QA rounds or 3 failed fix/validator retries on the same task, mark the task `blocked` and escalate to the human owner with root-cause options; require explicit human reopen before resuming.

## Done

- [ ] Acceptance checks pass
- [ ] `ready-to-merge` printed Ready with command output
- [ ] Reviewer did not edit the author’s diff
- [ ] `doctor.py closeout` prints `clean` (task statuses, Must coverage, memory, wiki, and Ready evidence are current) before the next slice starts
