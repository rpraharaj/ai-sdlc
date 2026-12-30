# Dispatch contract (`drive-delivery`)

Deterministic state-machine rules, delegation packet shape, and escalation templates for `drive-delivery`. This file defines portable behavior for any coding client; client-specific sub-session wiring belongs only in `adapters/<client>/`.

## 1. Deterministic dispatch actions (`work_graph.py dispatch`)

Run `python3 .agents/skills/project-memory/scripts/work_graph.py dispatch --delegate [--phase P] [--track T] [--max-parallel N] --compact` at the start of every driver turn.

A profile gate names the unavailable profiles under `blockers.profiles`. Check the installed inventory and review the navigation update or team-approved local merge. Keep existing team rules. If rules cannot be verified, stop the driver. Standalone skill use under existing team permissions remains available. A file digest establishes consistency only. Confirm actual permissions and reviewer independence in the host.

| `action` | `human_gate` | Target profile & skill | Driver behavior |
| --- | --- | --- | --- |
| `reconcile_task` | `true` | Coordinator → handoff | Inspect the existing changes with the owner. Run the suggested read-only reconciliation command. Avoid assigning a second implementation. |
| `fix_validation` | `false` | `explore` → `pack-doctor` | Fix OKF/work-graph errors before dispatching delivery work. |
| `run_skill` | `false` | Listed `agent_profile` → `recommended_skill` | Run the named lifecycle skill (`shape-idea`, `onboard-codebase`, `setup-context`, `write-prd`, `write-design`, `write-dev-tasks`, `shape-work`). |
| `fix_blocker` | `false` | `implementer` → `debug` | Resolve and verify open `S1`/`S2` bugs before advancing other slices. |
| `review_task` | `false` | Fresh read-only `reviewer` → `review-change` | Dispatch a fresh read-only review pass; never edit product code in this step. |
| `rework_task` | `false` | `implementer` → `implement-change` | Address review findings from the latest `changes_requested` record (max 2 rounds). |
| `continue_task` | `false` | Task's profile (`implementer` or `verifier`) | Finish the active `in_progress` task (optionally fan out `parallel_safe_batch` if host supports isolated workers). |
| `dispatch_task` | `false` | Task's profile (`implementer` / `verifier` / `planner` / `releaser`) | Build `work_graph.py packet <ID> --compact` and dispatch one fresh worker session. |
| `dispatch_batch` | `false` | Task profiles for each item in `parallel_safe_batch` | Claim each task (`work_graph.py next --claim --task <ID> --owner <id>`), dispatch isolated workers, release claims on finish, integrate & verify sequentially. |
| `write_tests` | `false` | `implementer` → `write-tests` | Add behavioral tests naming uncovered/untested `R-`/`SC-` Must IDs. |
| `verify_release` | `false` | Fresh `verifier` → `ready-to-merge` or `build-regression-pack` as directed | Run full checks, `acceptance_guard.py`, `work_graph.py coverage --strict`, and `doctor.py closeout`. |
| `scope_empty` | `false` | Stop | Check the requested phase or track. No work matched. |
| `phase_complete` or `track_complete` | `false` | Stop | Report scoped completion. Run unfiltered dispatch separately for release. |
| `wait_on_claims` | `false` | `coordinator` → `handoff` | Wait for active worker claims to finish or confirm stale claims can be released. |
| `human_gate` | `true` | Stop — human owner | **Halt immediately.** Present the Decision / Gate Card below and wait for explicit human sign-off. |
| `escalate` | `true` | Stop — human owner | **Halt immediately.** Mark loop-capped tasks `blocked`, present root-cause options, and require explicit human reopen. |

## 2. Sub-session delegation packet (when host supports sub-sessions)

Keep the driver's own context window tiny. Pass every worker sub-session only:

1. **Profile envelope:** the exact `Mode`, `May edit product code`, `May run commands`, and `Must not` rules from `agents/<agent_profile>.md`.
2. **Skill:** path to `.agents/skills/<recommended_skill>/SKILL.md`.
3. **Fresh packet:** output of `python3 .agents/skills/project-memory/scripts/work_graph.py packet <TASK-ID> --compact` (or relevant upstream artifact paths for non-task lifecycle steps).
4. **Expected return payload:**
   - Status (`completed`, `changes_requested`, `blocked`, or `needs_human`)
   - Changed files and commit SHA (if any)
   - Exact commands run and pass/fail counts (or `not run`)
   - Blocking findings or open decisions (exact IDs, never vague prose)

Do **not** paste full passing test logs or unrelated chat history back into the driver session.

## 3. Single-session portable fallback (hosts without sub-sessions)

When the client has only one chat session:

1. Run `work_graph.py dispatch --delegate --compact`.
2. Execute **one** step or slice in the current session, explicitly obeying the step's `agents/<profile>.md` boundaries (do not silently weaken tests or skip review checklists).
3. Run `doctor.py closeout --compact` and capture a concise `project-memory` checkpoint.
4. Before starting the next slice — or before adversarial `review-change` / `ready-to-merge` on Tier M/L changes — recommend starting a fresh chat session with *"resume with drive-delivery"* so context rot cannot accumulate.

## 4. Parallel batch safety rules

- Only run tasks in parallel when `work_graph.py dispatch` places them in the same `parallel_safe_batch` (distinct `x-sdlc-track` and disjoint non-empty `x-sdlc-files-to-touch`).
- Pass the same `--owner <worker-id>` on packet, mark and release while a reservation is active. If the packet is refused, resolve the reported condition and recompute dispatch. For omitted excerpts use the linked sources or increase `--budget`.
- Acquire a claim per worker (`work_graph.py next --claim --task <ID> --owner <worker-id>`) and isolate file edits (for example, one git worktree per concurrent `implementer`).
- Always release claims (`work_graph.py release <ID> --owner <worker-id>`) when a worker finishes or fails.
- Run final integration checks, `review-change`, `ready-to-merge`, and `doctor.py closeout` on the merged branch before advancing to the next batch.

## 5. Run summary & Human Gate Card format

When stopping at a milestone, `human_gate: true`, or `escalate`, reply concisely in plain English:

```markdown
### Delivery run summary
- **Completed:** <TASK-IDs or lifecycle steps with commit SHAs>
- **Checks run:** <exact command(s) + pass/fail counts, or "none (docs/gate only)">
- **Closeout:** `clean` | <exact open items>

### Decision / gate needed (stopped here)
- **Gate:** <PRD approval | Design approval | Open D-* decision | Loop cap escalation | Go-live sign-off>
- **Artifacts / IDs:** <exact paths or IDs>
- **Options & recommendation:** <1–2 crisp options with trade-offs + 1 recommended default>
- **Reply to continue:** <exact yes/no or choice needed from the human owner>
```
