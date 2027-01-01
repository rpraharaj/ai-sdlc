---
name: drive-delivery
description: >
  Orchestrate multi-step app delivery deterministically from work_graph.py
  dispatch, delegating each step to its least-privilege agent profile in a
  fresh sub-session when supported and stopping at every human gate. Use when
  the user asks to keep going, drive the next milestone, build through the
  backlog until sign-off, or orchestrate tasks across phases. Do not invent
  approvals or bypass reviewer/verifier separation.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.4.0"
  stage: "70-govern"
---

# Drive delivery

Thin, gate-respecting delivery dispatcher that advances an application slice by slice using deterministic repo state (`work_graph.py dispatch`), delegating each step to its matching agent profile instead of acting as an all-powerful master agent. Not a replacement for human gates, not a way to review your own diff, and not a shortcut past checks.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Independent low-risk edit within the Quick Change rules | `implement-change` directly. Keep tracked work on the full path |
| Brand-new vague idea not shaped yet | `shape-idea` first |
| One known product bug or test failure to diagnose | `debug` |
| Live production incident or customer outage | `incident-triage` |
| Pack helper failure or broken context/work-graph state | `pack-doctor` |
| Simply pausing work and leaving a continuation note | `handoff` |

## Required inputs

- A product repository with `.agents/skills/` installed and access to `python3 .agents/skills/project-memory/scripts/work_graph.py`
- Scope boundary from the user when narrower than the full repo (optional `--phase <phase>`, `--track <track>`, or *"stop after this milestone"*)
- `context/decision-rights.md` and `context/definition-of-done.md` when present

## Human decisions (do not invent)

- Never skip, auto-approve, or soften any `human_gate: true` stop (PRD approval, design/stack approval, open `D-*` decisions, blocked-task escalation, or go-live sign-off).
- Never invent stack choices, priority trade-offs, scope cuts, waivers, or `status: stable` / `verified` entries on behalf of a human.
- Never allow an `implementer` session to grade its own `review-change` or `ready-to-merge` pass when the host supports fresh sub-sessions, and never allow `reviewer` to edit code or `verifier` to weaken or skip failing tests.
- Never run unattended production deploys, purchases, or cloud-account changes.

## Procedure

For tracked work run `python3 .agents/skills/project-memory/scripts/work_graph.py preflight <TASK-ID> --compact` before editing. If denied, stop before edits unless an authorized coordinator has already reserved and marked the task in progress and explicitly owns the evidence and status writes. Never bypass permissions. On an interrupted handoff use `work_graph.py reconcile <TASK-ID> --compact` and inspect existing changes before any reassignment.

At setup and every restart, inspect the [artifact plan](../project-memory/references/artifacts.md) with `work_graph.py artifacts --compact`. Resolve missing, incomplete or stale roles in order. Include work, approvals, changed inputs, missing capabilities, active task and next action in the handoff. A manually created task gets the same checks.

Open [references/dispatch-contract.md](references/dispatch-contract.md) before starting a multi-task loop or parallel batch so every delegation packet, claim lock, and stop condition matches the contract.

1. **Resolve state mechanically first (never guess from chat memory).** Run:
   `python3 .agents/skills/project-memory/scripts/work_graph.py dispatch --delegate [--phase <phase>] [--track <track>] [--max-parallel N] --compact`
   Use `--delegate` for every worker assignment, including a single session acting under a profile. Plain dispatch is for inspection. A missing option, unreadable inventory or unavailable profile blocks delegation. Never fall back to an unchecked assignment. Read the actual profile and confirm host permissions before claiming work.
2. **Honor hard stops and human gates immediately.**
   - If `action` is `fix_validation`: run `pack-doctor` (`doctor.py check --compact`) or fix the reported OKF errors before dispatching any feature work.
   - If `human_gate` is `true` (`human_gate` or `escalate`): **stop the loop immediately.** Present the crisp escalation / decision card from [references/dispatch-contract.md](references/dispatch-contract.md) naming the exact artifacts, open `D-*` IDs, or blocked tasks, one recommended option with trade-offs where applicable, and the exact yes/no approval needed. In `solo-small-team` mode (`context/decision-rights.md`), multiple pending drafts for the same milestone (e.g., PRD + Requirements + ADR + Design) may be grouped into one compact **Bundled Milestone Approval Card** listing each artifact's `approval_digest` and open defaults so the owner can review and confirm cleanly in one turn. Do not continue until the human responds.
3. **Dispatch by least-privilege profile (thin driver, fresh context).**
   - **When the host supports sub-sessions:** keep this driver session thin (do not implement product code, edit diffs, or absorb giant build logs here). For each dispatched item, pass only the compact packet (`work_graph.py packet <TASK-ID> --compact`), the target skill (`recommended_skill`), the matching profile rules from `agents/<agent_profile>.md`, and the expected exit artifact:
     - `shaper` / `planner` for `shape-idea`, `setup-context`, `write-prd`, `write-design`, `write-dev-tasks`
     - `implementer` for `implement-change`, `write-tests`, `verify-ui`, `debug`
     - **Fresh read-only** `reviewer` for `review-change` (and `a11y-pass`, `security-pass`, `performance` fan-out when applicable)
     - **Fresh** `verifier` for `ready-to-merge` and `doctor.py closeout`
     - `releaser` for `plan-rollback` and human-approved `cut-release`
   - **When the host does not support sub-sessions (portable fallback):** run one step or slice at a time in the current session while strictly honoring each profile's `Must not` rules, checkpoint to `project-memory`, and prompt the human to open a fresh session before the next slice (or before adversarial review on Tier M/L changes) to prevent context rot.
4. **Parallel fan-out (opt-in, strictly bounded).** Default to one worker. Check that the host enforces isolation and role permissions. Only run multiple tasks concurrently when `work_graph.py dispatch` returns `action: "dispatch_batch"` (distinct tracks and disjoint non-empty `x-sdlc-files-to-touch`) and the host supports isolated sub-sessions (using separate git worktrees when editing code concurrently). Use the same owner for packet, mark and release during the reservation. Claim each task first via `work_graph.py next --claim --task <ID> --owner <worker-id> --compact`, verify and integrate results sequentially, and release claims via `work_graph.py release <ID> --owner <worker-id>` on completion or failure. Never batch tasks with unspecified `files_to_touch`.
5. **Enforce slice close-out and loop caps on every iteration.**
   - After an `implementer` finishes a task and its tests pass, transition the task (`work_graph.py mark <ID> --status in_review`), refresh the actual test evidence for that updated snapshot using the returned handoff targets, release the claim and confirm review dispatch before starting a fresh `reviewer` (`review-change`).
   - Record every review verdict in `project-memory`. If `changes_requested`, mark `changes_requested` and dispatch `implementer` to fix; if a task reaches **2 `changes_requested` rounds** or **3 failed fix retries**, mark it `blocked` and stop (`escalate`).
   - Confirm the author and reviewer accept the reviewed revision. Record completion with `work_graph.py mark <ID> --status done --evidence "<sha>: <check output>"`, then run `ready-to-merge` in `verifier` on the resulting checkout following [candidate verification](../project-memory/references/verification.md). Verify `python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --compact` prints `clean`.
6. **Loop until gate, boundary, or clean completion.** Re-run `work_graph.py dispatch --delegate --compact` after each completed step. Stop as soon as you hit: (a) `human_gate: true`, (b) the user's requested phase/milestone boundary, (c) a loop cap or Tier 2 blocker, or (d) `phase_complete`, `track_complete` or `scope_empty` (stop without a release claim). Only unfiltered dispatch can propose a release. Capture a concise `project-memory` checkpoint before stopping.

## Output

- Compact delivery run summary (completed steps/tasks with commit SHAs and check counts, active claims released, and the exact human gate, blocker, or next milestone) following [references/dispatch-contract.md](references/dispatch-contract.md)
- Updated task statuses (`docs/tasks/`), `project-memory` records (`.agents/knowledge/records/*.json`), and `doctor.py closeout` evidence produced by the delegated skills — no extra orchestrator-only state files in git

## Quality bar

- [ ] Every dispatch decision came from `work_graph.py dispatch` rather than chat memory
- [ ] Every `human_gate: true` stop halted execution and requested real human sign-off (zero invented approvals or decisions)
- [ ] Code review (`review-change`) and release verification (`ready-to-merge`) ran under `reviewer` / `verifier` separation without self-editing reviewed diffs or weakening tests
- [ ] Any parallel batch contained only `dispatch_batch` tasks with distinct tracks, disjoint non-empty `files_to_touch`, and active claims released afterward
- [ ] Every finished slice exited with real check output and `doctor.py closeout` clean (or stopped honestly on the exact blocking gap)
- [ ] Loop caps (max 2 review rejections / 3 fix retries) were honored and escalated to `blocked`

## Done

1. Summarize what completed across this run (tasks/steps done, exact checks run with pass/fail counts, commits)
2. State clearly why the driver stopped (human gate needed, milestone complete, or blocker/loop cap with root-cause options)
3. Name the exact next action or skill once the human approves or unblocks
