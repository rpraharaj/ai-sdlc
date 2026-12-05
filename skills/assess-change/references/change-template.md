---
type: govern
title: "Change assessment: <slug>"
description: "Scope, schedule, risk, and contract impact of a proposed change."
status: draft
tags: [govern, change]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Change assessment: <title>

Keep every heading. Write `n/a` when a section does not apply. Do not invent dates or capacity.

- **Status:** draft | review | stable | deprecated
- **Change decision:** recommended | approved | approved-with-conditions | rejected
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Decision:** unassigned — need human | accepted | … by <role>
- **Baseline:** <PRD / plan / RAID paths>

## Proposed change

<one paragraph from the user, not improved into a new product>

## Impacts

| Area | What moves | Source |
| --- | --- | --- |
| Scope | | requirement id / PRD section |
| Date | | existing date or `no date on baseline` |
| Contract / NFR | | path |
| UAT / test | | path |
| Team / system | | process map or systems-of-record |

## Options

1. Accept as asked —
2. Smaller alternative —
3. Reject —

## Recommendation

<optional; still not a decision>

## Follow-up if accepted

- `update-raid`
- <skill that edits the moved artifact>

## Open questions

- Blocking:
- Non-blocking:

## Next

<stop — need user | update-raid | write-requirements | write-prd>
