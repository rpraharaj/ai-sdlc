---
type: task-batch
title: "Slice 2 — expense loop"
description: "Fixture: a later slice written in the tracked batch format."
status: review
sources: []
x-sdlc-id: "BATCH-EXP-02"
x-sdlc-work: "work:fixture-hub"
---

<!-- eval: fixture — not a live program -->
<!-- eval-pass: tracked-task-batch -->

# Dev tasks: Slice 2 — expense loop

## Task 1 — Add expense

- **Id:** `TASK-EXP-11`
- **Kind:** dev
- **Track:** fullstack
- **Priority:** high
- **Status:** done
- **Depends on:** none
- **Traces to:** R-1, SC-01
- **Likely files (`files_to_touch`):** `src/server/expenses.ts` — create handler
- **Evidence:** commit abc1234; vitest tests/server/expenses.test.ts 6/6 pass

## Task 2 — Split an expense

- **Id:** `TASK-EXP-12`
- **Kind:** dev
- **Track:** fullstack
- **Priority:** medium
- **Status:** ready
- **Depends on:** `TASK-EXP-11`
- **Traces to:** R-2
- **Evidence:**
