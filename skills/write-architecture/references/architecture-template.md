---
type: architecture
title: "<system or area>"
description: "<durable system boundaries, data ownership, control flow, and quality attributes>"
status: draft
stale_after: "<YYYY-MM-DD>"
tags: []
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "ARCH-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Architecture: <system or area>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent services, SLOs, or vendors.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Source revision / approval evidence:** <revision and reference in the home named by context/decision-rights.md, or unassigned; status stays draft/review until evidenced and recorded in `verified`>
- **Author:** <names or "this session">
- **Reviewers:** <names or none>
- **Related:** <PRD / design / ADR / threat-model / logical-model paths, or none>

## Summary

<three to six sentences: what the system is, the proposed shape, the main trade-off>

## Context

<what system, who uses it, why the shape is in question>

## Scope of this doc

- In (areas, services):
- Out:

## Goals and non-goals

- Goals:
- Non-goals:

## Current state

<what exists today, with real paths/services — link `docs/architecture/baseline-evaluation.md` if brownfield, or greenfield>

## Actors and systems

<people, apps, and external systems that talk to this area — or n/a>

## System diagram

```mermaid
flowchart LR
  %% Replace with real components and trust boundaries, or write n/a
  Client["Client"] --> Service["Service"]
```

## Proposed shape

### Boundaries

<apps, packages, services, trust boundaries — things that can fail or deploy apart>

### Data

<stores, who owns them, how data moves — link `docs/data/logical-model.md` if present>

### Control flow

<request path, jobs, events, sync vs async>

### Identity, tenancy, and trust boundaries

<authn/authz, tenant isolation, trust-boundary crossings — link `docs/security/threat-model.md` if present, or n/a>

### External

<third parties, auth, payments — or none>

## Technology stack

One row per layer the system actually has. Pinned versions, `license_policy`, and registries stay in `context/resources.yaml` (`stack_boundaries`, `package_registries`, `license_exceptions`); link them here instead of copying. Each choice that is expensive to reverse points at an ADR.

| Layer | Choice | Version policy (`pinned` / `latest-lts` / `latest-stable`) | Licence | Why (vs. the main alternative) | ADR |
| --- | --- | --- | --- | --- | --- |
| <runtime / framework / datastore / queue / hosting> | | | | | <`docs/adr/NNNN-…` or none> |

## Architectural invariants and fitness functions

Rules that CI or architecture tests must enforce (for example: no cross-module DB joins, no circular package imports, API-only module boundaries — or `n/a`).

- ...

## Deployment and environments

<how it runs: regions, envs, runtime — from this repo, or n/a>

## Quality attributes

Use numbers this repo already has, or targets the user set. Otherwise `n/a` — do not invent SLOs.

- Availability:
- Consistency:
- Latency:
- Throughput:
- Durability:
- Security / tenancy:
- Cost:

## Data classification

<PII / secrets / residency / retention — or n/a>

## Migration and coexistence

<how current and proposed live together, expand-then-contract — or n/a / greenfield>

## Alternatives considered

### A. <name>

- Pros:
- Cons:

### B. <name>

- Pros:
- Cons:

## Decisions

- <one-liner + pointer to an ADR, or "none yet — run record-decision">

## Risks and operability

- Failure modes:
- Observability:
- Rollback:
- Disaster recovery (RPO/RTO if this repo has them):

## Evolution

<what we will not solve yet, and the trigger to revisit>

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-design | record-decision | write-dev-tasks | stop — need user>
