---
type: qa
title: "Test plan: <slug>"
description: "Risk-tiered traceable test cases, environment/fixtures, guarded acceptance paths, and exit criteria."
status: draft
tags: [qa, test-plan]
sources:
  - path: "<requirements-or-strategy-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-artifacts: [test-plan]
x-sdlc-id: "TP-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Test plan: <title>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent requirements or fake pass criteria.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Related:** <strategy / requirements / contracts / design / none>

## Test environment, fixtures & guarded paths

Check `context/resources.yaml` (`clis`, `datastores`, `artifacts`) for local stack boot and anonymized seed scripts.

- **Environment & boot command:** <command or `existing unit runner`>
- **Test data & fixtures:** <synthetic/anonymized fixture paths — never live PII or prod credentials>
- **Guarded acceptance test paths (`acceptance_guard.py`):** <glob paths from `AGENTS.md`, or `n/a`>

## Tiered risk coverage

Verify all **Core 6** categories are represented (or record an explicit `n/a` reason).

| Tier | Category | Case IDs (`TC-`) | N/A reason (required if empty) |
| --- | --- | --- | --- |
| Core | `POS` (happy path) | TC-1 | |
| Core | `NEG/ERR` (invalid input, errors, failures) | | |
| Core | `EDGE` (boundaries, empty, limits) | | |
| Core | `PERM/ABUSE` (authz, tenant isolation, abuse) | | |
| Core | `DATA/STATE` (transitions, persistence, idempotency) | | |
| Core | `COMPAT` (backward/forward compatibility, migrations) | | |
| Extended | `CONC` / `PRIV` / `A11Y` / `PERF` / `INTL` / `OFF` / `OBS` | | |

## Cases

| Id | Category | Traces to (`R-` / `SC-`) | Layer | Data | Expected (exact observable outcome) | Auto / manual |
| --- | --- | --- | --- | --- | --- | --- |
| TC-1 | POS | | unit / integration / e2e | synthetic | | auto |

## Entry & exit criteria

- **Entry:** <prerequisites before running this plan>
- **Exit:**
  - [ ] All automated cases pass with captured command output on the target checkout
  - [ ] Guarded acceptance tests pass `acceptance_guard.py` with zero unauthorized modifications
  - [ ] Zero unresolved `S1`/`S2` defects in `project-memory`

## Out of plan

<strategy will-not-automate, plus anything explicitly deferred>

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-tests | charter-exploratory | plan-uat | stop — need user>
