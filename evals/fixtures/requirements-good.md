---
type: requirements
title: Ledger export behavior
description: Synthetic CSV export requirements linked to a PRD.
status: draft
verified: []
x-sdlc-id: REQ-LEDGER
x-sdlc-work: work:ledger
sources:
  - path: evals/fixtures/prd-good.md
    revision: fixture
---

<!-- eval: fixture — not a live program -->
<!-- eval-pass: traces -->
<!-- eval-pass: acceptance -->

# Requirements: Fixture Ledger export

- **Status:** draft
- **Date:** 2026-01-16
- **Author:** fixture
- **PRD:** evals/fixtures/prd-good.md
- **Related:** none

## Summary

Testable contract for CSV export of the posted-journals screen filter.

## Scope

- In: export of the current filter
- Out: warehouse, other screens

## Assumptions

- Posted-journals query is reused

## Functional requirements

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | Analyst with journal-read can download the active book+date filter as CSV | Must | PRD goal G-1 / AC-01 | Control exists; file contains exactly the rows on screen for that filter | unassigned |
| R-2 | Empty filter result yields header-only CSV | Must | AC-02 | File has headers and zero data rows | unassigned |
| R-3 | Caller without journal-read is denied | Must | AC-03 | Denied response; no file | unassigned |
| R-4 | Filename includes book id and dates | Should | PRD Should | Filename contains book id and both dates | unassigned |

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

@SC-EXP-1 @R-1
Given two books and a selected day
When the analyst exports the first book
Then only matching posted entries appear

@SC-EXP-2 @R-2
Given no entries in range
When export runs
Then only column names appear

@SC-EXP-3 @R-3
Given no read permission
When export runs
Then access is denied before writing

## Non-functional pointers

- NFR doc: none — run write-nfr

## Data and privacy notes

Amounts may appear. No new personal fields.

## Open questions

- Blocking: none
- Non-blocking: filename exact pattern

## Next

write-design
