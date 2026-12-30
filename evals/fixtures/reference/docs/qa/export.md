---
type: qa
title: Fixture Ledger export
description: Synthetic example for disposable delivery checks.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: [test-strategy, test-plan]
verified: []
sources:
  - path: docs/design/export.md
---

# Export acceptance

## Risks and layers
Check filter behavior at unit level and compare the final CSV end to end.

## Commands
Run the isolated export checks with python3 -m unittest discover -s tests.

## Cases

| ID | Category | Traces to | Layer | Input | Expected | Mode |
| --- | --- | --- | --- | --- | --- | --- |
| TC-EXP-1 | POS | R-EXP-1, SC-EXP-1 | integration | Days 1–5, select 2–4, include a posted row on day 3 plus independent wrong-book and unposted rows | Only posted rows of the selected book on days 2, 3 and 4 | auto |
| TC-EXP-2 | EDGE | R-EXP-2, SC-EXP-2 | integration | Empty range | Header only | auto |
| TC-EXP-3 | PERM | R-EXP-3, SC-EXP-3 | integration | Denied reader | No output | auto |

## Entry & exit criteria
Start from approved filters. All three checks must pass on the candidate.
