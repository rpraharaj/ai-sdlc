---
type: requirements
title: "<title>"
description: "<testable functional contract and Given/When/Then scenarios tracing to the approved PRD>"
status: draft
tags: []
sources:
  - path: "<prd-path-or-waiver>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "REQ-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
x-sdlc-updates: []
---

# Requirements: <title>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent users, SLAs, or priority.

- **Status:** outline | draft | review | stable | deprecated | withdrawn
- **Date:** <YYYY-MM-DD>
- **Source revision / approval evidence:** <revision and reference in the home named by context/decision-rights.md, or unassigned; status stays draft/review until evidenced and recorded in `verified`>
- **Author:** <names or "this session">
- **PRD:** <path or `waived: <reason>`>
- **PRD acceptance covered:** <`AC-NN` list this feature proves (also traced per requirement in `Traces to`), or n/a>
- **Related:** <process map / NFR / design / threat-model / logical-model / none>

## Summary

<what contract this file is, in three sentences or fewer>

## Scope

- In:
- Out:

## Assumptions

- … or `none`

## Actors and use cases

| UC | Actor | Use case | Traces to PRD goal / rule |
| --- | --- | --- | --- |
| UC-01 | | | G-1 |

## Functional requirements

Write each `Statement` using **EARS syntax** (`THE SYSTEM SHALL …` / `WHEN <trigger>, THE SYSTEM SHALL …` / `WHILE <state>, THE SYSTEM SHALL …` / `IF <unwanted>, THE SYSTEM SHALL …`) with concrete thresholds — avoid vague words (`fast`, `gracefully`, `properly`).

Use area-qualified IDs (`R-<AREA>-001`, e.g. `R-AUTH-001`) on multi-module specs or short IDs (`R-1`) on single-slice specs. Mark early rows `outline` and retired rows `withdrawn` (never reuse a withdrawn ID).

| Id | Statement | Priority | Traces to | Acceptance | Accountable |
| --- | --- | --- | --- | --- | --- |
| R-1 | | Must / Should / Later / unassigned | PRD goal / AC-01 | yes/no check | role or `unassigned` |

## Business rules

Capture domain invariants separately from functional requirements so calculations, policies, and state rules stay testable (`n/a — no domain rules beyond functional requirements` if none).

| Id | Rule | Source / Owner | Enforced by |
| --- | --- | --- | --- |
| BR-01 | | <owner or policy> | <task / service / test> |

## Delta specification (brownfield changes only)

When changing an existing capability, list canonical doc/wiki paths in `x-sdlc-updates` and capture only what changes (`n/a — net-new capability` otherwise):

- **ADDED:** <new requirement IDs / behaviors>
- **MODIFIED:** <existing behavior: Before → After>
- **REMOVED:** <deprecated or removed behaviors + migration note>

## Tiered risk coverage checklist

Check all **Core 6** categories on every specification; check **Extended** categories when applicable or record an explicit `n/a` reason.

| Tier | Category | Scenarios (`SC-`) | N/A reason (required if empty) |
| --- | --- | --- | --- |
| Core | `POS` (happy path) | SC-01 | |
| Core | `NEG/ERR` (invalid input, errors, failures) | | |
| Core | `EDGE` (boundaries, empty, limits) | | |
| Core | `PERM/ABUSE` (authz, tenant isolation, abuse) | | |
| Core | `DATA/STATE` (transitions, persistence, idempotency) | | |
| Core | `COMPAT` (backward/forward compatibility, migrations) | | |
| Extended | `CONC` (races, locking, retries) | | |
| Extended | `PRIV` (PII, masking, consent, retention) | | |
| Extended | `A11Y` (keyboard, screen reader, contrast) | | |
| Extended | `PERF` (budgets, pagination, scale) | | |
| Extended | `INTL` (locale, timezone, formatting) | | |
| Extended | `OFF` (offline / degraded network) | | |
| Extended | `OBS` (audit logs, metrics, alerts) | | |

## Testable scenarios (Given / When / Then)

Expand key requirements into executable scenarios. Use qualified `@SC-<AREA>-01` or short `@SC-01`, and optionally `TC-<TASK-ID>-01` for test cases. Tag intentionally deferred items with `@deferred` so `work_graph.py coverage` tracks them separately from gaps. Reference as `<doc-slug>.SC-01`.

```gherkin
@SC-01 @R-1 @POS
Scenario: <one observable behavior>
  Given <precondition>
  When <action>
  Then <exact observable outcome>
```

## Permissions and boundaries

| Action | Required permission / role | Scope / tenant boundary | Expected deny result |
| --- | --- | --- | --- |
| | | | |

## API and event surface

High-level interactions only (detailed schemas belong in `write-integration-contract`). Write `n/a — <reason>` if none.

| Kind | Name / endpoint / event | Traces to | Contract path |
| --- | --- | --- | --- |
| | | | |

## Non-functional pointers

Point at `write-nfr` output. Do not hide SLOs here.

- NFR doc: <path or `none — run write-nfr`>

## Data and privacy notes

List entities/fields touched, sensitivity classification (public / internal / confidential / PII / restricted), retention, and link `docs/data/logical-model.md` if present (or `n/a` / `unknown`).

## Deferred requirements

Track requirements intentionally deferred to a later slice (`@deferred`). `work_graph.py coverage` reports these separately instead of flagging them as missing coverage.

| Id | Statement / summary | Target slice | Owner & reason |
| --- | --- | --- | --- |
| | | | |

## Withdrawn requirements

Retired requirements stay recorded here for audit history. **Never reuse a withdrawn ID.**

| Id | Reason | Replaced by | Date |
| --- | --- | --- | --- |
| | | | |

## Open questions

- Blocking:
- Non-blocking:

## Next

<map-process | write-nfr | write-design | write-architecture | stop — need user>
