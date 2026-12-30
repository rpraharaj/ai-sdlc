---
name: implement-change
description: >
  Implement a scoped feature, bug fix, or code change using repo patterns.
  Use when implementing a shaped task or clear small change. Never claim
  done without command output.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.9.0"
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

**Quick Change fast-path.** Only for a clear, independent edit of `<= 3 files` in Tier S or M (or an independent low-risk edit without a tier). Count the complete change, including tests. Exclude tracked tasks, Tier L, releases, required independent reviews and any change touching auth/authz, DB schemas/migrations, public API/event contracts, billing/money, secrets/crypto, new dependencies or high-fan-in shared modules. When uncertain use the full procedure.

Apply `engineering-bar` inline. Run focused and repository checks, applicable lint/typecheck, UI checks and a secret scan. Preserve team approvals. Recheck scope before each expansion and before reporting. If the change grows beyond three files or crosses a risk boundary, stop the shortcut and resume the full path with existing work preserved. Otherwise report commands, results and `Not checked / risks`. No separate slice review is introduced for this path. A merge or release request still needs its own readiness checks.

## Required inputs

- A shaped task or a clear small change
- `AGENTS.md` commands
- Applicable requirement/defect or shaped-work acceptance references and approved baseline when the program requires it

## Human decisions (do not invent)

- Adding a new dependency when a lower rung would do (say why if you add one)
- Waiving an engineering-bar fail

## Procedure

For critical predicates, include a positive interior value, both boundaries and outside values. Vary exclusions independently. In a disposable copy deliberately break the predicate (for example, endpoints only), prove the test fails for the expected reason and passes on the original. Report unexecuted checks. Cite each applicable R-, SC- and TC- ID next to its real assertion. For portable I/O specify encoding, newline ownership and byte expectations. Exercise translating and non-translating streams, or explicitly constrain the caller contract.

For tracked work run `python3 .agents/skills/project-memory/scripts/work_graph.py preflight <TASK-ID> --compact` before editing. If denied, stop before edits unless an authorized coordinator has already reserved and marked the task in progress and explicitly owns the evidence and status writes. Never bypass permissions. On an interrupted handoff use `work_graph.py reconcile <TASK-ID> --compact` and inspect existing changes before any reassignment.

For UI work check the linked approved view, state matrix, design tokens and assets before coding. Match the approved interaction, density and responsive behavior. Preserve the prototype as evidence. Escalate intentional differences for owner review.

Use [project memory](../project-memory/SKILL.md) to retrieve the task, accepted decisions, and current unlinked changes before editing (`memory.py resume --compact` when returning to an active repo, and `memory.py context WORK_ID --active-only --compact` for the task). Silently record actual changed paths (`implementation`), any failed approaches (`lesson`), or a `checkpoint` (`status` + `next_step`) at meaningful milestones and before handoff so the next session can pick up immediately.

1. Read `AGENTS.md`, applicable engineering guidelines and only the task's subgraph. For tracked work, check dispatch and obtain `work_graph.py packet <TASK-ID> --compact`. Pass the claim's `--owner` on packet and mark. Resolve refused packets before editing. Inspect `context_usage.omitted`, follow the requirement and acceptance links and expand missing material with a larger budget. For UI, open the approved views, manifest, review, design tokens and interaction states under `ui_guidance`. For database changes read the logical model. Check `work_graph.py impact <path> --compact` for callers, traces and tests. Review inferred and unresolved links manually. Use `work_graph.py context-for <files>`, `scan_repo.py map --focus <files> --budget 2048` and `memory.py context --active-only` for additional details. Use recorded repository commands.
2. If the target has no runnable product yet, run `start-project` and verify the scaffold before implementing the shaped feature. Installed pack files and planning artifacts are bootstrap inputs. Hand off to the user if the scaffold needs a stack decision.
3. If the request is vague, run `shape-work` and stop unless they already told you to implement the result.
4. **Pre-code reuse, stack-boundary & boilerplate audit:** load `../engineering-bar/SKILL.md` and `../engineering-bar/references/bar.md`. Check `context/resources.yaml` (`package_registries`, `stack_boundaries`, `license_policy`) before installing or upgrading any package — never pull from public registries when `public_allowed: no`, never bump pinned enterprise versions without approval, and prefer actively maintained, low-CVE, latest stable/LTS open-source packages otherwise. Check the **Reusable Primitives Registry** in `docs/engineering/dev-guidelines.md` and search this repo (plus shared packages in `context/resources.yaml`) for existing helpers, UI primitives, hooks, middleware, repository scopes, or API clients first. Climb Minimum path (`Need? → Already here? → House component / stdlib / native? → Installed dep? → Clear one-liner? → Minimum code`; **a house component beats a native widget**). Never copy-paste cross-cutting boilerplate; extract a clean, typed, single-responsibility shared primitive when needed by 2+ callers or cross-cutting (and register it in `dev-guidelines.md` with a 1-line intent/invariant docstring so future agents find it). Never create speculative abstractions for a single caller.
5. **Be lazy about the solution, never about the change itself:** list every caller, test, fixture, config, and export your change touches and update them all. For bug fixes, grep every caller and fix the shared root cause once. Code you move or merge must keep its error handling and validation. Mark any deliberate simplification with a grep-able `shortcut: <ceiling>, <trigger to revisit>` code comment.
6. Touch only files the request and its tests need. No drive-by refactors. Do not edit generated paths in `AGENTS.md`. Preserve requirement/defect or shaped-work acceptance references through implementation and tests. **Inline comment handoff:** when the user asks to address inline `AI:` or `AI!` code comments (e.g. `// AI: ...`, `# AI! ...`), search tracked files for those markers, apply each scoped instruction in place, and **delete the `AI:` / `AI!` marker comments** once resolved so no directive markers remain in the diff. Stop if the applicable approved baseline is missing, stale, or has unresolved blocking findings; check evidence using `context/decision-rights.md` when installed. When touching a high-fan-in module or certified domain entity named in `context/glossary.md`, check blast radius via `onboard-codebase`'s `scan_repo.py impact <path>` (if installed) so you do not break callers, conflate domain terms, or introduce silent cross-boundary coupling.
7. Prove: focused test, then **Test**, then **Lint** / **Typecheck** if known. Never claim pass without this session’s output. **Formatter exit-code guard:** if an auto-formatter or pre-commit hook reformats files and exits non-zero on its first pass, re-run it once before treating it as a failure or retry. Missing tests → `write-tests`. UI → `verify-ui`. **Loop limit:** after 3 failed fix or validator attempts on the same failure (or 2 failed review/QA rounds), stop, mark the task `blocked`, and escalate to the human owner with root-cause options instead of thrashing.
8. Walk the diff against `engineering-bar` (and `docs/engineering/dev-guidelines.md` if present). Fix fails or get an explicit waiver. If this task carries a Delta Spec (`x-sdlc-updates`), fold its `ADDED` / `MODIFIED` / `REMOVED` changes into the listed canonical doc/wiki pages in the same PR. If implementation deviated from the planned design or contract, run `work_graph.py impact <TASK-ID> --compact` (when present) to flag or update affected pending/ready downstream tasks — never rewrite already-`done` tasks (add a new follow-up task if completed work must be revisited). If this change added, modified, feature-flagged, or deprecated user-facing behavior or business rules (`BR-*`) — or touched an `Undocumented` brownfield capability — automatically sync the matching `docs/wiki/capabilities/<slug>.md` (and `capabilities/_index.md` + `sources[].revision`) via `project-wiki` in the same diff (skip prose churn on pure internal refactors; on emergency P0 hotfixes, log a `project-memory` follow-up instead of blocking). End your report with an honest `Not checked / risks:` line.
9. **Hand off a tracked task.** Run `work_graph.py trace <TASK-ID> --compact`. Resolve missing R-/SC-/TC- links in the appropriate task or tests before review. After local checks pass use `work_graph.py mark <TASK-ID> --status in_review` with the reservation owner. Rerun the suite via `memory.py test` on that updated snapshot using its work, task and exercised proof targets. Confirm dispatch requests review. A coordinator handling writes must confirm the same result. Independent review precedes completion. On failure report the outstanding action and preserve existing work.

### Anti-rationalization guard

| Excuse to reject | Required discipline |
| --- | --- |
| *"This tweak is tiny; I don't need to check callers."* | Shared modules break silently — run `scan_repo.py impact` before editing. |
| *"I'll leave a quick `TODO` stub and finish wiring later."* | Ship no unrequested stubs; verify every declared artifact and `key_link` is wired. |
| *"Tests passed before my last minor edit."* | Any edit invalidates prior runs — re-run focused tests and recorded checks. |
| *"I'll keep going in this bloated chat for 4 more tasks."* | Checkpoint to `project-memory` and start the next task fresh via `work_graph.py packet`. |

## Output

- Path: the product diff
- Template: [references/implement-report.md](references/implement-report.md)

## Quality bar

- [ ] Acceptance checks pass or were not specified
- [ ] Commands run are listed with exit status
- [ ] No secrets
- [ ] Engineering-bar fails are fixed or waived

## Done

Reply like a clear, concise assistant in plain English (what changed, exact commands run with pass/fail counts, any `Not checked / risks` or decision needed; save the full structured template in `references/implement-report.md` for PRs, Tier L, or when asked). Do not commit unless asked. Next: `write-tests` / `verify-ui` / `ready-to-merge`.
