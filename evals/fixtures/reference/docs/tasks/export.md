---
type: task
title: Fixture Ledger export
description: Synthetic example for disposable delivery checks.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: []
verified: []
sources:
  - path: docs/qa/export.md
x-sdlc-id: TASK-APP-1
x-sdlc-task-status: ready
x-sdlc-track: cli
x-sdlc-files-to-touch: [export.py, tests/test_export.py]
x-sdlc-covers: [R-EXP-1, R-EXP-2, R-EXP-3, SC-EXP-1, SC-EXP-2, SC-EXP-3, TC-EXP-1, TC-EXP-2, TC-EXP-3]
x-sdlc-evidence: []
---

# Export a filtered ledger

## Goal
Implement only the agreed export path and run the three acceptance cases.

## Test cases
TC-EXP-1, TC-EXP-2 and TC-EXP-3 are defined in the linked test plan.

## Done criteria
The output contains only the selected rows, preserves headers on empty and denies access before output.

## Verification
Run python3 -m unittest discover -s tests. Link each R, SC and TC ID in its executable test.
Prove a temporary endpoints-only predicate fails the positive interior case, then rerun the original.
The caller opens the UTF-8 text stream with newline="" to preserve CSV line endings. Verify the serialized bytes.
