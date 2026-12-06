---
type: design
title: "Adopt edsure and product-catalog-manager practices into AI SDLC"
description: "Phased plan to bring the documentation and traceability practices observed in edsure and product-catalog-manager into the ai-sdlc framework without breaking existing installs."
status: draft
stale_after: "2027-03-01"
tags: [framework, traceability, planning, work-graph, doctor]
sources:
  - path: ../edsure
  - path: ../product-catalog-manager
  - path: ../home-hub
generated:
  by: "ai-session"
  at: "2026-12-06"
verified: []
x-sdlc-id: "PLAN-ADOPT-01"
---

# Plan: Adopt edsure and product-catalog-manager practices

Keep every heading. Write `n/a` when a section does not apply.

- **Status:** draft (awaiting maintainer approval per phase)
- **Date:** 2026-12-06
- **Scope:** this `ai-sdlc` repository only. `home-hub`, `edsure`, and `product-catalog-manager` are read-only references; any testing against them uses clones in `/tmp`.

## Summary

The edsure and product-catalog-manager (PCM) repositories show strong documentation habits that ai-sdlc does not yet support: qualified requirement IDs, withdrawn and deferred requirements, a definition of ready, a shared test world, pending tests, task landmines, open-decision tables, and release gates. This plan adds them in eight phases (0 to 7). Each phase ends with a green `python3 scripts/check-pack.py` and one commit.

## Problem

All three reviewed repositories share the same failures:

- Spec statuses stay `draft` after the work is done.
- Hand-kept totals (requirement counts, test counts) drift from reality.
- Summary files get corrupted or go stale (edsure `R5-summary.md`).

Confirmed gaps in ai-sdlc: definition of ready, test world, withdrawn IDs, `@deferred`, task Landmines, pending tests and a pending summary, minimum dependency age, an explicit "not configured" marker, and Open decisions.

## Principles

1. **No breaking changes by default.** New rules emit warnings. They become errors only with `--strict` or `x-sdlc-strict: true` in the document frontmatter.
2. **Old ID formats stay valid.** `R-001`, `SC-01`, and `TASK-…` keep working alongside the new qualified forms.
3. **No new `context/` files.** `doctor.py` checks a fixed `CORE_CONTEXT_FILES` list. New templates live under skill `references/`.
4. **Stdlib only, Python 3.9+, no vendor names.** No JSON-schema validator is shipped.
5. **New statuses reach every consumer.** Any new status must be handled in `work_graph.py`, `dashboard.py`, `mark`, and all templates in the same phase.
6. **One home per rule.** Each rule is documented once under `docs/reference/` and linked elsewhere.

## Decisions (defaults, change before Phase 1 if needed)

| Topic | Default |
| --- | --- |
| Qualified requirement IDs | `R-<AREA>-NNN` (e.g. `R-AUTH-001`) |
| Qualified test case IDs | `TC-<TASK-ID>-NN` |
| Open decisions | `D-<AREA>-N` table in the spec, `- **Blocked by:** D-…` on tasks, plus a matching project-memory `question` record |
| Test result ingest | JUnit XML via `coverage --junit <file>`, with a size cap and DOCTYPE rejection (no entity expansion) |
| Review records | Gain `verdict` and `task` fields so loop limits can be counted |
| Test world location | Template `skills/write-tests/references/test-world-template.md`; product path `docs/testing/test-world.md`, OKF type `qa` |
| Definition of ready | New section in the definition-of-done context template, with a skill-level fallback when absent |

## Phases

### Phase 0 — Baseline

1. Run `python3 scripts/check-pack.py`; record exit code, test counts, and runtime (current: exit 0, 59 static evals, 159 tests, about 140 s).
2. Clone home-hub, edsure, and PCM into `/tmp`.
3. On each clone, record output and timing of `work_graph.py validate`, `coverage`, `status`, `next`, and `doctor.py closeout`.
4. Install each of the 4 presets into fresh temp repos, plus one "old install" fixture from the last commit, for upgrade testing.
5. Save the baseline outputs under `/tmp/ai-sdlc-baseline/` (not committed).

Exit: baseline files exist for all three repos and all presets.

### Phase 1 — ID grammar and statuses

1. Extend the ID parser in `work_graph.py` to accept qualified `R-<AREA>-NNN`, `SC-<AREA>-NN`, and `TC-<TASK-ID>-NN` alongside the old forms.
2. Add requirement statuses `outline` and `withdrawn`. Withdrawn IDs are never reused and are excluded from coverage gaps.
3. Duplicate-ID and reused-withdrawn-ID checks: warning by default, error in strict mode.
4. Update `document-standard.md`, requirements template, `dashboard.py`, and tests.

Exit: all Phase 0 baselines produce identical results; new fixtures cover each ID form.

### Phase 2 — Traceability

1. `@deferred` tag on requirements and tests; deferred items are reported separately, not as gaps.
2. `coverage --strict` turns MUST gaps into a non-zero exit.
3. `coverage --junit <file>` ingests JUnit XML to mark tests passed, failed, or skipped (size cap, DOCTYPE rejected).
4. Two-way links: task `covers` must match test references; mismatches reported.
5. Business-rule (BR) table support in the requirements template.
6. `coverage --doc <path>` writes generated back-links between markers so totals are never hand-kept.
7. New `doctor.py closeout` items: `SPEC_STATUS_DRIFT` (all tasks done, spec still draft) and `TRACE_WARNINGS`.

Exit: edsure and PCM clones show drift findings that match the manual review; no new errors without `--strict`.

### Phase 3 — Planning

1. Definition of Ready section and skill fallback in `shape-work` and `write-dev-tasks`.
2. Task sequence skeleton → contract → implement → QA, with pending-test recipes per runner.
3. `acceptance_guard.py pending-summary` lists pending or skipped tests by task and requirement.
4. `x-sdlc-qa-required` frontmatter plus a gate-task template.
5. Task packet gains **Read first**, **Verify**, and **Landmines** sections.
6. Review loop limit derived from review records (`verdict`, `task`); doctor warns after the limit.
7. Open decisions table and `Blocked by` handling in `work_graph.py next`.
8. Optional `x-sdlc-phase` on tasks; `status` groups by phase.
9. Gap-triage vocabulary (fix now, defer, withdraw, accept) in `ready-to-merge`.

Exit: a sample task batch with open decisions is blocked by `next` until the decision is resolved.

### Phase 4 — Templates (can run in parallel with Phase 5)

1. Test world template.
2. `dev-guidelines` template: precedence order, anti-patterns, doc-change table, check tiers (fast, full, release).
3. Requirements template additions: BR table, withdrawn section, deferred section.
4. Performance baseline template.
5. Explicit `not configured` marker in `resources.yaml` and templates, accepted by doctor.
6. `mark --evidence` checks that a cited commit SHA exists.

Exit: `check-pack.py` template checks pass; `stable` placeholder rules still apply.

### Phase 5 — Security and supply chain (can run in parallel with Phase 4)

1. `docs/security/audits/` folder convention and `x-sdlc-threats` frontmatter linking tasks to threats.
2. Contract error-code registry template.
3. `license_exceptions` with `review_by` dates; doctor item `LICENSE_EXCEPTION_EXPIRED`.
4. 7-day minimum dependency age rule in `upgrade-deps`.
5. Gate self-test: each gate script proves it fails on a known-bad fixture.

Exit: expired-exception and bad-fixture tests pass.

### Phase 6 — Wiring, docs, and evals

1. Update skills, workflows (`deliver-slice`, `idea-to-production`), `templates/consuming-AGENTS.md`, and `docs/reference/` (one home per rule).
2. Add static eval cases and fixtures for every new rule; add live cases (dry-run validated).
3. Update counts in `AGENTS.md`, `README.md`, `docs/README.md`, `evals/README.md`, and `CHANGELOG.md`.

Exit: `check-pack.py` green; no count drift.

### Phase 7 — Validation

1. `python3 scripts/check-pack.py` passes.
2. New `scripts/test-delivery-loop.py`: end-to-end shape → tasks → implement → mark → coverage → closeout on a temp repo.
3. Backward compatibility: rerun Phase 0 commands on all clones; outputs match baseline except for new warnings.
4. Strict accuracy: `--strict` findings on edsure and PCM match the manual review findings.
5. Upgrade path: `install-pack.py --plan-update` on the old-install fixture works without overwriting local edits.
6. Fresh installs of all 4 presets pass `check-pack.py --installed`.
7. Performance: each helper at most 25% slower than baseline and under 10 s on the edsure clone.
8. `dashboard.py` renders new statuses.
9. Portability check: no vendor names, stdlib only, Python 3.9 syntax.
10. Live-eval dry run passes.

Exit: all ten checks pass and results are recorded in the CHANGELOG entry.

### Phase 8 — Records and Tier L

Follow-up plan: [Phase 8: reliable records and a Tier L delivery profile](2026-12-records-and-tier-l.md).

## Not adopted

Practices from the review that stay out: project-specific folder names, hand-maintained summary totals, vendor-specific tooling, and any JSON-schema dependency.

## Rollback

Each phase is one commit. Revert the phase commit to roll back. Strict mode is opt-in, so consuming repos see only warnings until they enable it.

## Risks

- Parser changes could misread existing IDs. Mitigation: Phase 0 baselines and byte-for-byte comparison in Phase 7.
- New warnings could be noisy on large repos. Mitigation: `--compact` output and per-item grouping in closeout.
- Runtime growth in `coverage` from test scanning and JUnit ingest. Mitigation: performance gate in Phase 7.
