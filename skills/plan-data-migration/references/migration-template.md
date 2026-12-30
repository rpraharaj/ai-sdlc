---
type: design
title: "Data migration plan: <slug>"
description: "Expand-then-contract data migration phases, backfill, verification, and rollback."
status: draft
tags: [data, migration]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-artifacts: [migration]
x-sdlc-work: "<work-or-issue-id>"
---

# Migration: <title>

Keep every heading. Write `n/a` when a section does not apply. Do not combine expand and contract.

- **Status:** draft | review | in-progress | done
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Current shape:** <path>
- **Desired shape:** <path>

## Slices

| N | Kind | What | Rollback | Next skill |
| --- | --- | --- | --- | --- |
| 1 | expand | | | data-change |
| 2 | dual-write or backfill | | | data-change |
| 3 | switch readers | | | implement-change |
| 4 | contract | | | data-change |

Remove unused rows only if that kind does not apply — then say `n/a` in What.

## Compatibility

<what old readers still do until contract>

## Open questions

- Blocking:
- Non-blocking:

## Next

<data-change | stop — need user>
