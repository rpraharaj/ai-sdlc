---
type: design
title: "CRM pilot enhancements: integrity, granular specs/tasks/records, and living-doc coherence"
description: "Phased plan to fix memory/doctor/dashboard silent failures, break the wiki SHA commit loop, adopt adaptive granular requirements/tasks/records, detect static-only tests, and catch living-doc drift observed in the crm-app pilot."
status: draft
stale_after: "2027-03-08"
tags: [framework, project-memory, work-graph, pack-doctor, command-center, scan-repo]
sources:
  - path: docs/plans/2026-12-records-and-tier-l.md
  - path: ../crm-app
  - path: ../edsure
  - path: ../product-catalog-manager
generated:
  by: "ai-session"
  at: "2026-12-08"
verified: []
x-sdlc-id: "PLAN-CRM-PILOT-01"
---

# Plan: CRM pilot enhancements

Keep every heading. Write `n/a` when a section does not apply.

- **Status:** implemented (Phases A–E); verified via `scripts/test-crm-pilot-enhancements.py`, `/tmp` `crm-app` clone audit, and `scripts/check-pack.py`
- **Date:** 2026-12-08
- **Follows:** [Phase 8: reliable records and a Tier L delivery profile](2026-12-records-and-tier-l.md)
- **Scope:** this `ai-sdlc` repository only. `crm-app`, `edsure`, and `product-catalog-manager` are read-only references; any upgrade or validation tests against `crm-app` run on clones in `/tmp`.

## Summary

Auditing the `crm-app` end-to-end build (25 commits, 8 tasks, Tier M, `starter` preset) against `edsure` and `product-catalog-manager` surfaced concrete defects and workflow friction: silent swallowing of `memory.py` crashes in `doctor.py` and `dashboard.py`, a wiki/QA `sources[].revision` double-commit loop, one-way decision drift checks, monolithic requirements/tasks and coarse memory records, static `readFileSync` coverage tests, living-doc/context freeze after scaffold, and inaccurate `scan_repo.py` signals. This plan resolves them in five phases (A through E) with zero breaking changes to existing installs.

## Phases

### Phase A — Reliability and integrity fixes

1. **`memory.py`, `doctor.py`, and `dashboard.py` corrupt-record reporting:**
   - `memory.py check` collects all invalid or hash-mismatched record files into structured JSON (`corrupt_records`) and exits non-zero instead of aborting on the first file.
   - `doctor.py check_memory()` verifies content-addressed record IDs, checks `memory.py check` exit status and stderr, and emits a Tier 1 `MEMORY_CORRUPT_STORE` finding instead of silently reporting `ok`.
   - `doctor.py closeout` surfaces a blocking `MEMORY_CORRUPT_STORE` item when project memory cannot be verified.
   - `dashboard.py` records helper failures in `helper_errors` and renders an explicit warning banner in `template.html` instead of silently showing zero decisions/bugs.
   - `project-memory/SKILL.md` explicitly prohibits hand-editing `.agents/knowledge/records/*.json`.
2. **Wiki/QA `sources[].revision` freshness and `sync-sources`:**
   - `work_graph.py` treats a source as fresh when the doc and source share the same last commit (`git_file_head(doc) == git_file_head(src)`) or the doc's last commit is a Git descendant of the source's last commit.
   - `type: wiki` and `type: qa` code/test sources may omit `revision` and rely on Git ancestry plus dirty-tree checks; upstream contract docs keep pinned revisions.
   - Add `work_graph.py sync-sources [--apply]` to deterministically refresh pinned `sources[].revision` values.
3. **Reverse decision drift (`DECISION_MEMORY_DRIFT`):**
   - `work_graph.py` and `doctor.py closeout` detect when a `D-*` decision is marked `resolved` in a spec/task table while its latest project-memory record for `topic == D-*` is still `proposed` (warning by default; blocking in `--strict`/Tier L).
4. **Ergonomics polish:**
   - `doctor.py` treats `.env`, `.env.local`, `.env.development`, and `.env.test` as satisfying `.env.example`.
   - `work_graph.py mark --evidence` deduplicates identical/overlapping evidence entries.
   - Remove the empty placeholder row in `context/decision-rights.md`.

### Phase B — Granular requirements, per-task files, and granular memory records

1. **Adaptive per-feature requirements (`write-requirements`):**
   - Tier S (`<= 15` reqs / 1–2 areas): single `docs/requirements/YYYY-MM-DD-<slug>.md`.
   - Tier M (`> 15` reqs or 3+ modules): 1 file per module/capability under `docs/requirements/<slug>.md` (plus optional cross-cutting `docs/requirements/quality-*.md`) with `work_graph.py index --doc docs/index.md`.
   - Tier L (multi-PRD): `docs/requirements/<prd-area>/REQ-<AREA>-<slug>.md` (or `docs/features/<prd-area>/`).
2. **Per-task files and rolling-wave `outline` status (`write-dev-tasks` + `work_graph.py` + `dashboard.py`):**
   - Tier M/L (`>= 5` tasks or multi-module): default to 1 file per task (`type: task` via `task-item-template.md`) under `docs/tasks/<area>/TASK-*.md` plus a `kind: gate` task.
   - Add `outline` to `VALID_TASK_STATUS` for rolling-wave tasks (excluded from `next` until detailed to `ready`).
3. **Granular `task` and `feature` fields in `project-memory`:**
   - Allow optional `task` and `feature` fields on `implementation`, `checkpoint`, `test-run`, `issue`, `fix`, `decision`, `review`, `document`, and `lesson` records in `memory.py`.
   - Add `--task` and `--feature` flags to `memory.py test`, `log`, `resume`, and `context`.
   - Upgrade `work_graph.py packet <TASK-ID>` to scope memory recall to that task/feature plus shared decisions.

### Phase C — Anti-theatre verification and cross-route checks

1. **Static-only test detection and conditional skip visibility:**
   - `work_graph.py coverage` flags test files claiming `R-*`/`SC-*` IDs that read source text (`readFileSync`/`fs.readFile`/`open(`) with zero imports from app source as `static_only_tests` (warning by default; blocking in `--strict`/Tier L).
   - `acceptance_guard.py pending-summary` surfaces conditional skip wrappers (`describe.skip`, `skipIf`, `pytest.mark.skipif`) on test files covering Must IDs.
   - `write-tests/SKILL.md` and `ready-to-merge/SKILL.md` prohibit satisfying behavioral Must requirements with source-text grep tests.
2. **Entry-to-exit UI navigation and placeholder sweep:**
   - Add mandatory signed-in `/` navigation traversal, auth-chrome check, and stale scaffold-copy sweep to `verify-ui/SKILL.md`, `gate-task-template.md`, and `deliver-slice.md`.
3. **Early threat-model and guarded-test nudges:**
   - `write-dev-tasks` prompts once to initialize `docs/security/threat-model.md` when Tier M/L requirements include auth/RBAC/PII.
   - `deliver-slice` and `write-tests` prompt once to set `Guarded acceptance tests` in `AGENTS.md` when the first behavioral test lands.

### Phase D — Living-doc coherence and `scan_repo.py` accuracy

1. **Post-scaffold and lifecycle coherence in `doctor.py`, `start-project`, and `project-wiki`:**
   - `doctor.py closeout` flags `WIKI_HOME_DRIFT`, `CONTEXT_SCAFFOLD_DRIFT`, `BATCH_STATUS_DRIFT`, and `STACK_RESOURCE_DRIFT` (notes by default; blocking in `--strict`/Tier L).
   - `start-project/SKILL.md` requires updating `context/*.md` and `docs/index.md` in the scaffold commit.
   - `project-wiki/SKILL.md` requires updating `docs/wiki/index.md` on the first `Planned` → `Live` capability flip.
2. **`scan_repo.py` accuracy:**
   - Compute `untested_areas` using the import graph (an area imported by tests counts as tested) and exclude `docs/` from code areas requiring unit tests.
   - Treat `*/lib` and `*/utils` as shared utility areas rather than surprising cross-boundary edges.
   - Expand `package.json` `stack_versions` detection for modern frameworks, ORMs, auth, styling, and test runners.

### Phase E — Tests, evals, reference docs, and `/tmp` `crm-app` validation

1. Add unit/regression tests covering Phases A–D and run `python3 scripts/check-pack.py`.
2. Update `docs/reference/` (one home per rule), `evals/`, and `CHANGELOG.md`.
3. Clone `crm-app` to `/tmp` and verify `--plan-update --apply` plus all new diagnostics cleanly catch the real `crm-app` findings.
