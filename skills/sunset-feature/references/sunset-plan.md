---
type: design
title: "Sunset plan: <feature or module>"
description: "Phased deprecation, decommissioning, contract safety, and cleanup plan."
status: draft
tags: [sunset, deprecation, cleanup]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Sunset plan: <feature or module>

Keep every heading. Write `n/a — <reason>` when a section does not apply.

- **Status:** draft | review | stable
- **Owner:** <name or `unassigned`>
- **Sunset date:** <YYYY-MM-DD or `immediate (approved)`>
- **Replaced by:** <capability / endpoint / doc link or `none`>

## Blast radius inventory

- **Code & entry points:**
- **Callers / external consumers / related repos:**
- **Feature flags / configs / scheduled jobs:**
- **Stored data / schemas / contracts:**
- **Observed active usage / traffic:** <evidence or `unknown`>

## Phased removal plan

1. **Phase 1 — Deprecate / disable:** <flag off, deprecation headers/notices, or `n/a — internal unused`>
2. **Phase 2 — Remove code & routes:** <exact files/surfaces to remove>
3. **Phase 3 — Contract / data contraction (separate change via `data-change`):** <or `n/a — stateless`>

## Spec, test & wiki retirement

- **Requirements retired (`withdrawn`, never reused):** <R-/SC- IDs or `n/a`>
- **Guarded acceptance tests affected (requires human waiver):** <paths + waiver ref or `n/a`>
- **Living wiki update (`docs/wiki/`):** <capability slug -> `Deprecated` / `Archived` + `Replaced by`>

## Rollback sentence

<one spoken sentence to re-enable during Phase 1, or state explicitly when Phase 2/3 removal is irreversible>

## Verification checks

- Commands to run (`AGENTS.md`):
- Post-removal checks (`work_graph.py validate`, `acceptance_guard.py check`):

## Next

<implement-change | data-change | ready-to-merge | stop — need owner approval>
