---
type: qa
title: "Release readiness: <release or slice id>"
description: "Go/no-go summary for one release candidate, bound to its ready-to-merge verdict and approvals."
status: draft
tags: [qa, release-readiness]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Release readiness: <release or slice id>

This page summarizes; it does not verify. "Ready" here is valid only when the linked `ready-to-merge` verdict is Ready for the same candidate revision. Keep `status: draft` until the go-live owner signs off; then set `status: stable` and add a `verified` entry (who, date, revision).

- **Candidate revision:** <full commit id>
- **Base revision:** <previous release or named first-release baseline>
- **Target environment:** <environment or `local-only — <reason>`>
- **Ready-to-merge verdict:** <link or path to the report for this candidate> — Ready | Not ready
- **Slices included:** <slice or task-batch paths, each with its own ready-to-merge verdict>

## Coverage

From `work_graph.py coverage --compact` at the candidate revision.

| Measure | Value |
| --- | --- |
| Requirements and scenarios | <total_items> |
| Traced by a task | <covered> |
| Named in a test | <tested> |
| Must ids not traced (`must_uncovered`) | <ids or none> |
| Must ids not tested (`must_untested`) | <ids or none, each with a recorded reason> |

## Close-out

- `doctor.py closeout`: clean | items: <ids>
- Open `S1`/`S2` bugs and blockers (`memory.py check`): none | <ids>
- Dependency audit (critical/high advisories): none | <ids with waiver reference>

## Rollback

<one spoken sentence from `plan-rollback`>

## Approvals

| Gate | Approver | Date | Revision | Evidence |
| --- | --- | --- | --- | --- |
| Go-live | | | | <approval-home reference> |

## Not ready because

<blocking gaps, or `none`>
