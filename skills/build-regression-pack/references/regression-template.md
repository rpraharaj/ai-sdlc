---
type: qa
title: "Regression pack: <slug>"
description: "Release regression test set and executed verification evidence."
status: draft
tags: [qa, regression]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Regression pack: <train or range>

Keep every heading. Write `n/a` when a section does not apply. Do not invent tests.

- **Status:** draft | running | done
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Range:** <commits / tag / `unknown`>
- **Executed revision / environment:** <exact revision and environment, or `not run`>

## Must run

| Item | How (command or path) | Why | Result |
| --- | --- | --- | --- |
| | from AGENTS.md or repo | | not run / pass / fail |

## Execution evidence

| Item | Revision | Environment | Command / observation | Exit status | Output | Waiver evidence |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | not run | none |

Required failures, unknowns, unrun items, and gaps block release without a revision-bound waiver from the human authorized in `context/decision-rights.md`.

## Gaps

| Risk or feature | Missing coverage |
| --- | --- |
| | or `none` |

## Open questions

- Blocking:
- Non-blocking:

## Next

<write-tests | cut-release | ready-to-merge | stop — need user>
