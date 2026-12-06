---
type: design
title: "Phase 8: reliable records and a Tier L (edsure-depth) delivery profile"
description: "Plan to fix the project-memory gates, enrich bug, issue, and decision records, and add an opt-in Tier L profile that enforces edsure-level documentation depth mechanically."
status: draft
stale_after: "2027-03-01"
tags: [framework, project-memory, work-graph, traceability, tier-l]
sources:
  - path: docs/plans/2026-12-adopt-edsure-pcm.md
  - path: ../edsure
  - path: ../product-catalog-manager
generated:
  by: "ai-session"
  at: "2026-12-06"
verified: []
x-sdlc-id: "PLAN-ADOPT-02"
---

# Plan: Phase 8 — reliable records and a Tier L delivery profile

Keep every heading. Write `n/a` when a section does not apply.

- **Status:** in progress — 8.0 and 8a–8d implemented; 8e–8f pending
- **Date:** 2026-12-06
- **Follows:** [Phases 0–7](2026-12-adopt-edsure-pcm.md) (implemented)
- **Scope:** this `ai-sdlc` repository only. `edsure`, `product-catalog-manager` (PCM), and `home-hub` are read-only references. Any testing against them uses clones in `/tmp`. No edsure or PCM content is committed here; fixtures are synthetic and only modelled on their shapes.

## Summary

Phase 8 has three goals:

1. **Make the existing gates true.** Today an open blocker never stops a task, and an open S1/S2 bug recorded against one task never stops that task from being marked `done`. Proposed decisions never close. These checks silently pass.
2. **Make records hold what real builds need.** That means bug repro, expected, and actual; decision question, options, and reason; closure reasons; reopen; and readable references. It reuses the existing content-addressed record store.
3. **Offer edsure-level depth as Tier L.** Tier L is an opt-in delivery profile in which PRD → feature → task → test traceability, coverage categories, and spec status are enforced by the helpers. Tiers S and M stay as light as today.

Sub-phases 8.0 to 8f each end with a green `python3 scripts/check-pack.py` and one commit.

## Problem

Evidence gathered on 2026-12-06:

| Source | Finding |
| --- | --- |
| End-to-end test (full preset in a temp repo, edsure-shaped PRD, 2 feature specs, task batch) | A memory blocker on `task:TASK-ATT-01-06` did not remove the task from `work_graph.py next`. `memory.py` requires typed refs (`task:…`), but `work_graph.py` matches bare task IDs. |
| Same test | An open S1 bug with `work: task:TASK-ATT-01-02` did not stop `mark TASK-ATT-01-02 --status done`, and `validate` reported no error. A bug under the batch work ID blocks **every** task in the batch, including unrelated finished ones. No test covers either path. |
| Same test | An accepted decision with `topic: D-ATT-1` did not unblock the task. Only editing the spec's `D-*` table did, or putting the ID in the summary text (`work_graph.py` regex). |
| Replay of all edsure bug, issue, and decision history into `memory.py` (315 records, 0.14–0.22 s per view) | Open and closed state matched one-to-one, so the record model is sound. **26 proposed decisions stayed "active" forever** (71 active versus 45 real). `log --kind decisions --open-only` returned all 71. |
| Same replay | 32 of 51 `verified` fixes were rejected because verification must repeat `fix_commit` and `regression_test` already given on the earlier `fixed` record. |
| Same replay | Fields lost: repro 53, expected 54, actual 53, root cause 13, decision options 15, reasons 19. Reopen is unsupported (4 bugs, 10 entries; PCM decision D1 was reopened). |
| `memory.py` and `work_graph.py` code | Any `review` with `resolves` closes an S1 bug with no fix commit, test, or reason. |
| edsure repository | IDs (`BUG-`, `ISS-`, `DEC-`) are cited 1,242 times in docs, tests, and code. Issue kinds: risk 17, doc_gap 17, blocker 16. RAID (`update-raid`) exists only in the `full` preset. |
| edsure depth and drift | 53,407 lines of Markdown in 317 files against about 117,000 lines of code (16 PRDs, 103 features, 139 tasks; median task 121 lines). 125 tasks are `done`, yet all 103 features and all 16 PRDs still say `Draft`. A generated release summary was corrupted by tool output. **Machine-checked rules held; hand-maintained ones drifted.** |
| ai-sdlc templates | The PRD template already has `TS-`/`AC-` tables, requirements have `R-`/`BR-`/`@SC-` and a 13-category coverage checklist, and tasks have test cases and done criteria. **The helpers do not check** PRD `AC-` coverage by features or empty coverage-category rows. |

## Goals and non-goals

**Goals**

- Every gate documented in `graphs-and-memory.md` and `document-standard.md` holds in an end-to-end test.
- An edsure-style build (PRDs, features, tasks, QA and gate tasks, bugs, issues, decisions) runs end to end in a consuming repo, and the helpers catch drift.
- Tier L is chosen once per project. Tiers S and M see no new errors.

**Non-goals**

- No sequential `BUG-0001` IDs, JSONL logs, committed summaries, or a separate build log.
- No new skills, agent profiles, `context/` files, OKF document types, or third-party dependencies.
- No change to what a human must approve (`context/decision-rights.md`).
- Tier L does not make every task doc get written up front. Task docs are still written just before a feature is built.

## Principles

Phases 0–7 principles still apply: no breaking changes by default, old formats stay valid, no new `context/` files, stdlib only with Python 3.9+, every status reaches every consumer, and one home per rule. Phase 8 adds:

1. **Records stay immutable and content-addressed.** A change of state is a new record. No record is ever rewritten. Existing record IDs never change.
2. **Detail lives in one place.**
   - A routine bug keeps its detail in its memory record.
   - A bug that needs blast-radius analysis gets a `triage-defect` doc, and the record links to it without repeating the detail.
   - With an external tracker, the tracker holds repro and assignment, and memory holds root cause and fix.
   - An irreversible choice gets an ADR, and the decision record links to it.
3. **Approval stays human.** An accepted decision still needs `source` (approval evidence). `decided_by` is a label, not evidence.
4. **Enforce only what a helper can check.** Tier L adds no rule that depends on a human remembering it.
5. **Old helpers keep working.** A teammate on an older pack version can read new records. `read_records` validates structure only, never data keys, and this stays so.

## Decisions (defaults, change before 8a if needed)

| Topic | Default |
| --- | --- |
| Task reference matching | `task:TASK-X`, `TASK-X`, and `issue:`/`work:` refs equal to a task's `x-sdlc-work` all target that task. A work-wide match keeps today's behaviour. |
| Proposed decision closure | A later `accepted` or `rejected` decision on the same `topic` closes earlier proposals. A proposal newer than the accepted decision means the decision is reopened. |
| Spec decision link | An accepted decision whose `topic` equals a `D-*` ID resolves it. The summary-text match stays for back-compat. |
| Severe closure without fix | `review` closing an S1/S2 bug needs `resolution` in `{wont_fix, duplicate, not_reproducible, accepted_risk}` plus `source`. Warning by default; error under `--strict` or Tier L. |
| Detail field limit | 1,000 characters each, single line, PII-guarded like `summary` |
| Readable handle | Display `BUG-`/`ISS-`/`DEC-`/`Q-` + the first 8 hex characters. Accept any unique prefix of 8+ hex characters in CLI arguments and `resolves`. An ambiguous prefix is an error. |
| New issue categories | `risk`, `doc_gap` (not bugs, not blockers) |
| Tier setting | `- **Delivery tier:** S \| M \| L` line in a new `## Delivery profile` section of `context/definition-of-done.md`. Absent or unknown means today's behaviour. |
| Tier L enforcement point | Warnings while a spec is `draft`. Errors once the spec is `review`/`stable` or any task covering it is `ready` or later. |
| Synthetic fixture | Invented records generated inside the tests, shaped like edsure's (no copied text) |

## Sub-phases

### 8.0 — Baseline

1. Run `python3 scripts/check-pack.py`; record the exit code, the static eval and unit test counts (current: 68 evals, 178 tests), and runtime.
2. Clone `edsure`, `product-catalog-manager`, and `home-hub` into `/tmp`. Record `work_graph.py validate|coverage|status|next` and `doctor.py closeout` output and timing.
3. Re-run the edsure log replay locally (`/tmp` only) and save its counts: records written, rejections by reason, dropped fields, and final open sets.
4. Script the end-to-end temp-repo scenario from the Problem section as `scripts/test-records-loop.py` in **red** form. It asserts today's failures so 8a can turn them green.
5. Save an "old install" fixture from the current commit, with records, for the upgrade test.

Exit: baseline outputs exist under `/tmp/ai-sdlc-p8-baseline/`; `test-records-loop.py` fails exactly on the known defects.

### 8a — Gate fixes (urgent, ships first)

**8a-1. Task reference matching**

1. Add one shared normaliser (duplicated in `memory.py` and `work_graph.py` so each stays standalone) that maps `task:X` to `X`.
2. Use it in `work_graph.py` `load_memory_blockers`, `validate` (done gate), `compute_next`, `build_task_packet` landmines, and `compute_status`. `memory.py` keeps reporting `open_blockers` under the reference as recorded.
3. Make the per-task S1/S2 gate count a bug when its `work`, `blocks`, or `links[].to` names the task.
4. Tests:
   - A blocker on `task:X` removes `X` from `next`.
   - An S1 bug on `task:X` fails `done` for `X` only.
   - A work-wide bug keeps today's behaviour.
   - A verified fix clears both gates.

**8a-2. Decisions**

1. `resolution_sets` and `record_entry` close proposals per the Decisions table. Add `rejected` status.
2. `resume` gains `open_decisions` (proposals with no later accepted or rejected decision). `active_decisions` keeps its meaning (decisions in force plus open proposals) but drops closed and rejected entries.
3. `log --kind decisions --open-only` keeps listing decisions in force and open proposals, and drops closed and rejected entries.
4. `compact` may roll up closed proposals.
5. `work_graph.py`: an accepted decision with `topic == D-*` resolves it. New `doctor.py closeout` note `DECISION_SPEC_DRIFT` fires when a `D-*` is accepted in memory but still open in a spec table (blocking under `--strict`/Tier L).
6. Update `dashboard.py` counts and the template so they show open versus active.

**8a-3. Severe closure**

1. Add `resolution` to `review` (only reviews and verified fixes close issues), then apply the Decisions-table rule.
2. Enforce it identically in `memory.py` (capture warning or error) and `work_graph.py` (an unlabelled closure of an S1/S2 bug does not clear the gate under strict/Tier L).

Exit: `test-records-loop.py` is green. 8.0 baselines are unchanged except for corrected open-decision counts and the newly enforced gates. `check-pack.py` is green.

### 8b — Record enrichment

1. **Bug detail:** `issue` with `category: bug` accepts optional `repro`, `expected`, `actual`, `environment`, and `root_cause`.
2. **Decision detail:** `decision` accepts optional `question`, `options` (list of 2–8 strings), `reason`, and `decided_by`.
3. **Verify without repeating:** a `verified` `fix` with no `fix_commit`/`regression_test` inherits them from an earlier `fixed` fix that resolves the same issue. Capture reads the store once and errors if none exists.
4. **Reopen:** `issue` accepts `reopens: [event:…]`. The new issue inherits the old severity and category unless given, and views show the chain. A decision reopens per 8a-2 with no new field.
5. **Readable handles:** add them to `log`, `resume`, `context`, the markdown renderers, and the dashboard. Prefix resolution goes in CLI and `capture` (`resolves`, `reopens`, `supersedes`, `contradicts`).
6. **Categories:** add `risk` and `doc_gap`. Neither counts as a bug or severe bug; an explicit `blocks` list on them still holds the named task.
7. **Consumers updated in the same commit:** `record_entry` field list, `matches_log_kind`, markdown renderers, `work_graph.py` reader, `dashboard.py` and its template, `doctor.py` memory checks, and `record-template.md`.
8. **Skills:**
   - `debug` and `triage-defect` capture A4 fields per the one-place rule.
   - The `triage-defect` template drops its own `Status:` line and points to memory.
   - `record-decision` links ADR ↔ decision record.
   - `write-dev-tasks` mirrors `D-*` as proposed decisions (question records remain accepted).
   - `start-project` captures the stack choice as a decision record with options and reason.
   - `update-raid` and `triage-blockers` cite `risk`/`blocker` records by handle instead of copying them.

Exit: synthetic records round-trip every field (`scripts/test-records-loop.py`). The local edsure replay shows **zero** rejections for the verify path, zero dropped repro/expected/actual/options/reason fields, and final open sets equal to edsure's.

### 8c — Tier L profile

1. **Setting:**
   - Add `## Delivery profile` with `- **Delivery tier:**` to `context/definition-of-done.md` (template only).
   - `setup-context` records the tier it already recommends.
   - `doctor.py check` reports `TIER_NOT_SET` as a note when `docs/prd/` holds 2+ PRDs and no tier is set.
   - Helpers parse the line with a fixed regex.
2. **PRD acceptance coverage:**
   - `work_graph.py` parses `TS-`/`AC-` tables in `type: prd` docs.
   - A requirements doc's `Traces to` column links `AC-NN`, scoped to the PRD named in its `sources[].path`. Qualified `<PRD-ID>.AC-NN` is also accepted.
   - `coverage` reports `prd_acceptance` (`uncovered`, `enforced_uncovered`, `unscoped`); `validate` warns and `closeout` reports `PRD_AC_NOT_COVERED` once a tier is set (note in S/M, blocking item in L).
3. **Coverage categories:**
   - Parse the `Tiered risk coverage checklist` table in requirements and task-item docs.
   - A Core row with no `SC-` and no N/A reason is missing. An Extended row needs `SC-`, a reason, or the explicit literal `n/a`.
   - Reported as `category_gaps` in `coverage`, a `validate` warning, and `COVERAGE_CATEGORY_GAPS` in closeout (blocking at the Tier L enforcement point).
4. **Strict by default:** Tier L behaves as `--strict` in `validate` and `closeout`, so `SPEC_STATUS_DRIFT`, `DECISION_SPEC_DRIFT`, `TRACE_WARNINGS`, `SEVERE_CLOSURE_UNLABELLED`, and the other strict-promoted rules block without the flag.
5. **Generated indexes:** `work_graph.py index [--doc PATH]` reuses the `coverage --doc` marker approach for a PRD and feature table (status, requirements, tasks done, acceptance covered) so totals are never hand-kept.
6. **QA and gates by default:**
   - In Tier L, `write-dev-tasks` sets `x-sdlc-qa-required: true` on every feature batch, adds a release gate task per phase, and prefers per-task files from `task-item-template.md`.
   - `validate` warns when a Tier L feature has no QA task.
7. **Just-in-time tasks:** the Tier L guidance in `write-dev-tasks` and `idea-to-production` keeps task docs for the next feature or phase only (rolling wave).
8. **Strictness precedence:** `--strict` > `x-sdlc-strict: true` > Tier L > default.

Exit (`scripts/test-tier-l.py`): a synthetic Tier L repo with an uncovered PRD `AC-`, an empty Core category, and a finished-but-draft spec fails `closeout` on exactly those three. The same repo set to Tier M reports them as notes only. Every 8.0 clone (no tier set) shows identical results.

### 8d — Template additions

1. **Logical model template:** add `Conventions (all entities)`, `History and versioning pattern`, `Volume and growth`, and `Backup and restore` (pointer to the runbook). Note that large models may split conventions into `docs/data/data-architecture.md` (`type: data-model`).
2. **Architecture template:** add a `Technology stack` section (layer, choice, version policy, licence, why, ADR). Pinned versions and `license_policy` stay in `context/resources.yaml` and are linked, not copied.
3. **Requirements template:** add an optional `PRD acceptance covered` line so the 8c check has an obvious place to point; `work_graph.py` counts it, and an edsure-style `| **PRD ACs covered** | … |` header row, as an acceptance trace.

Exit: `check-pack.py` template checks pass; `stable` placeholder rules still apply.

### 8e — Wiring, docs, and evals

1. **Reference docs** (one home per rule):
   - `graphs-and-memory.md` (records, gates, handles, one-place rule)
   - `document-standard.md` (Tier L checks, `AC-` scoping)
   - `artifact-chain.md`
2. **Workflows, router, playbooks, profiles:**
   - `workflows/idea-to-production.md` (Tier L row), `deliver-slice.md` (bug capture, decision proposals)
   - `templates/consuming-AGENTS.md` router ("log a bug", "what did we decide about X", "reopen", "what tier are we")
   - Playbooks `qa.md`, `program-manager.md`, `solution-architect.md`
   - `agents/verifier.md` wording: memory issue and test records are QA reports. No permission change.
3. **Evals:**
   - Static eval cases for each new rule.
   - A synthetic fixture generator under `evals/fixtures/`.
   - Live trigger cases for "log a bug" and "reopen", validated in dry-run.
4. **Counts and changelog:** update `AGENTS.md`, `README.md`, `docs/README.md`, `evals/README.md`, and `CHANGELOG.md`.

Exit: `check-pack.py` green; no count drift.

### 8f — Validation

1. `python3 scripts/check-pack.py` passes.
2. `scripts/test-records-loop.py` (new): bug → blocked done → fixed → verified (inherited) → done; blocker → `next` skip → resolve; proposed → accepted decision → unblocked; reopen; severe closure with and without `resolution`.
3. `scripts/test-delivery-loop.py` extended with a Tier L run (PRD `AC-` coverage, categories, drift).
4. Backward compatibility: rerun 8.0 commands on all clones. Outputs match the baseline except for corrected decision counts and the newly enforced gates, and each difference is listed in the CHANGELOG.
5. Mixed versions: records written by the new helper load in the 8.0 old-install helper (`check`, `resume`, `log` exit 0). Records written by the old helper load in the new one.
6. Upgrade: `install-pack.py --plan-update --apply` on the old-install fixture keeps local edits and existing records. A context file without `## Delivery profile` behaves as today.
7. Fresh installs of all 4 presets pass `check-pack.py --installed`.
8. Performance: each helper is at most 25% slower than baseline and under 1 s on a 1,000-record synthetic store.
9. Portability: no vendor names, stdlib only, Python 3.9 syntax.
10. Live-eval dry run passes.

Exit: all ten checks pass and the results are recorded in the CHANGELOG entry.

## Scenario impact

| Scenario | Impact |
| --- | --- |
| `minimal` / `starter` preset | 8a and 8b work (`project-memory`, `debug`, `start-project`, `review-change` are in every preset). Bug detail comes from `debug`. Tier L is offered only with the `full` preset recommendation. |
| `engineering` preset | Adds the `triage-defect` doc path and the architecture stack section. The one-place rule prevents duplicate bug detail. |
| `full` preset with RAID | `update-raid` cites `risk` records by handle. The dashboard shows RAID and memory side by side, as today. |
| `solo-small-team` / `enterprise-multi-role` | Approval evidence (`source`) comes from the approval home in `decision-rights.md`. Solo keeps one owner; `decided_by` is a label. |
| External tracker configured | The tracker owns repro, assignment, and status. Memory records anchor on `issue:PROJ-123` with root cause, fix, and decisions; skills skip A4 fields that the tracker already holds. |
| Greenfield / brownfield | Greenfield sets the tier in `setup-context`. Brownfield (`onboard-repo`) leaves it unset (today's behaviour) until the owner picks one. |
| Existing install upgrade | Record IDs are unchanged and views are corrected. Gates that silently passed now fail, and the CHANGELOG lists this as an intended behaviour change. `AGENTS.md` and context merges stay manual. |
| Teammates on different pack versions | Old helpers read new records. Old helpers cannot write new fields and still show closed proposals as active until upgraded. |
| Parallel branches / worktrees | No ID collisions (content addressing). Handles are hash prefixes, so they are stable. |
| Read-only, reviewer, or chat-only session | Unchanged: proposed records go in the handoff. `reviewer` still does not write records. |
| PII | New free-text fields use `guard_pii` and `--redact`. |
| Compaction | Closed proposals and reopened chains compact; open items never do. |
| `--strict` or `x-sdlc-strict` users | Same as today plus the new rules, as errors. |

## Not adopted

- Sequential IDs, JSONL logs, committed release summaries, and a separate build log: these conflict with content addressing and were the source of edsure drift.
- `owner`, `due`, and `area` record fields: assignment belongs to the tracker or RAID, and topics and work IDs scope queries.
- Personas, event-envelope, and standalone technology or data-architecture templates: covered by existing templates or deferred until a real failure.
- Mandatory edsure depth for Tiers S and M.

## Rollback

Each sub-phase is one commit. Revert it to roll back. Tier L is opt-in, so reverting 8c affects only projects that set it. 8a reverts restore today's (silently passing) gates; record files written meanwhile stay readable.

## Risks

- **Newly enforced gates surprise existing users.** Mitigation: CHANGELOG callout, `doctor.py` messages that name the record and the exact fix, and the 8f backward-compatibility diff.
- **Prefix handles collide in large stores.** Mitigation: 8-character minimum, an ambiguity error, and handles that lengthen when needed.
- **`AC-` scoping misreads PRDs with non-standard tables.** Mitigation: parse only the template's table headers; anything else is reported as `unverified`, never as a gap.
- **Tier L becomes noise.** Mitigation: drafts get warnings only, errors start at review or ready, and closeout groups items.
- **Runtime growth from parsing PRDs and categories.** Mitigation: the 8f performance gate.

## Open questions

- Blocking: none. Defaults above apply unless the maintainer changes them before 8a.
- Non-blocking:
  - Should Tier L also require per-task files, rather than prefer them?
  - Should `TIER_NOT_SET` become a closeout item for repos with 5+ PRDs?

## Next

1. Maintainer approves or edits the Decisions table.
2. Run 8.0, then ship 8a on its own, since it fixes shipped defects.
