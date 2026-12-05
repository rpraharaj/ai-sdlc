---
type: prd
title: "<title>"
description: "<one-sentence summary of the product change and outcome>"
status: draft
tags: []
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "PRD-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# PRD: <title>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent users, metrics, or legal rules.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Source revision / approval evidence:** <revision and reference in the home named by context/decision-rights.md, or unassigned; status stays draft/review until evidenced and recorded in `verified`>
- **Author:** <names or "this session">
- **Reviewers:** <names or none>
- **Related:** <design / architecture / ADR / threat-model / logical-model / task-list paths, or none>

## Summary

<one paragraph: who, problem, proposed product change, what success looks like>

## Problem

<who is hurt, how, and what evidence we have — not a solution in disguise>

## Current behavior

<what happens today, or none / greenfield>

## Audience

- Primary:
- Secondary:
- Out of audience:

## Goals

- `G-1`: <measurable or observable outcome>

## Non-goals

- <what this PRD deliberately does not cover>

## Scope

- In:
- Out:

## Domain concepts and business rules

Define shared entities, state models, and invariants referenced by downstream requirements (`context/glossary.md` remains the canonical home for program-wide terms). Write `n/a — <reason>` if none.

- `BR-1`: <rule or state invariant>

## Success

- Baseline today: <metric this product already has, or n/a>
- Target: <user-set or existing target, or n/a>
- Checks (at least one fails today):
  - [ ] <observable or measurable>

## User stories

1. As <role>, I can <action>, so that <outcome>.

## Journeys

- Happy path:
- Empty / first-time:
- Error / denied:
- Permission / role variants:

## Requirements

### Must

- ...

### Should

- ...

### Later

- ...

## Permissions and access control

Default-deny matrix for actions introduced or changed (or `n/a — single-user local tool`).

| Action | Required permission / role | Tenant / scope boundary | Deny behavior |
| --- | --- | --- | --- |
| | | | |

## Test scenarios and acceptance criteria

Write test scenarios (`TS-`) first, then derive yes/no acceptance criteria (`AC-`) that trace to Goals (`G-`) and scenarios (`TS-`). Downstream requirements and feature specs expand each `TS-` into Given/When/Then scenarios.

| TS | Goal | Category | Scenario | Priority |
| --- | --- | --- | --- | --- |
| TS-01 | G-1 | POS | | Must / Should |

| AC | Yes/no criterion | Proven by |
| --- | --- | --- |
| AC-01 | | TS-01 |

## UX notes

<layout, copy, empty/error, a11y, i18n — or n/a, not a UI change>

## Analytics

<events or dashboards this product already uses, or n/a>

## Privacy and data

<personal data collected, sensitivity classification, who can see it, retention, residency — link `docs/data/logical-model.md` if present, or n/a>

## AI and automated decisions

If this product uses AI/ML or automated decisions, record risk class, human approval boundary, logging, and fallback behavior; otherwise write `n/a — no AI features`.

| Capability | Human approval / override | Risk tier | Audit logged | Fallback |
| --- | --- | --- | --- | --- |
| n/a | | | | |

## Constraints

- Technical:
- Legal / privacy:
- Timeline:
- Budget / staffing:

## Dependencies

<other teams, vendors, systems, PRDs — hard vs soft, or none>

## Rollout and deactivation

- Flag / experiment:
- Markets / segments:
- Support / comms:
- Rollback of the product change:
- Switch-off / offboarding behavior (what stops, becomes read-only, or is archived when disabled — or `n/a`):

## Risks

- ...

## Assumptions

- ...

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Revision history

| Version | Date | Author | Summary of changes (note if scope/approval invalidated) |
| --- | --- | --- | --- |
| 0.1 | <YYYY-MM-DD> | | Initial draft |

## Next

<write-requirements | write-architecture | write-design | write-dev-tasks | shape-work | stop — need user>
