---
type: requirements
title: Fixture Ledger export
description: Synthetic example for disposable delivery checks.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: [requirements]
verified: []
sources:
  - path: docs/prd/export.md
---

# Export behavior

## Functional requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-EXP-1 | Export the selected book and inclusive dates | Must | AC-01 | Exclude other books and dates | Fixture |
| R-EXP-2 | Keep column names on empty results | Must | AC-02 | Header only | Fixture |
| R-EXP-3 | Reject callers without journal-read | Must | AC-03 | Permission error before output | Fixture |

## Business rules
BR-EXP-1 Only posted entries matching both filters can leave the ledger.

## Tiered risk coverage checklist
| Tier | Category | Scenarios | N/A reason |
| --- | --- | --- | --- |
| Core | POS | SC-EXP-1 | |
| Core | NEG/ERR | SC-EXP-3 | |
| Core | EDGE | SC-EXP-2 | |
| Core | PERM/ABUSE | SC-EXP-3 | |
| Core | DATA/STATE | SC-EXP-1 | |
| Core | COMPAT | | Existing CLI behavior is unchanged |

## Testable scenarios

@SC-EXP-1 @R-EXP-1
Given two books and a selected day
When the analyst exports the first book
Then only matching posted entries appear

@SC-EXP-2 @R-EXP-2
Given no entries in range
When export runs
Then only column names appear

@SC-EXP-3 @R-EXP-3
Given no read permission
When export runs
Then access is denied before writing
