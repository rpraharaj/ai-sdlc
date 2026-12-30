---
type: design
title: "<initiative>"
description: "<technical approach, contracts, failure modes, security, and ordered delivery slices>"
status: draft
tags: []
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "DES-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
x-sdlc-assumptions: []
---

# Design: <initiative>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent APIs, SLOs, or files.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Reviewers:** <names or none>
- **PRD:** <path or none>
- **Architecture:** <path or none>
- **ADRs:** <paths or none>
- **Requirements / NFRs / contracts:** <applicable paths and source revisions, or small-change reason>
- **Approval evidence:** <reference in the home named by context/decision-rights.md, or unassigned; status stays draft/review until recorded in `verified`>

## Assumptions requiring decisions

| Decision ID | Proposed choice | Evidence or open question | Impact | Owner if known |
| --- | --- | --- | --- | --- |

Keep the pending IDs in `x-sdlc-assumptions` until resolved. Distinguish proposed commands and interfaces from confirmed contracts.

## Requirement coverage

| Requirement (path + id) | Source revision | Design slice / contract | Verification plan | Gap / blocking question |
| --- | --- | --- | --- | --- |
| | | | | |

## Summary

<one paragraph: what we will build, the approach, the first slice>

## Problem

<one paragraph from the PRD or the user>

## Goals and non-goals

- Goals:
- Non-goals:

## Constraints

<this repo's patterns, compatibility, SLAs, time>

## Current vs proposed

- Today:
- After this initiative:

## Approach

<how we will build it, in this repo's terms — types, APIs, files, layers>

## Public surface

<HTTP/RPC/CLI/events/UI the outside world sees — shapes or examples, or n/a>

## Data and contracts

<schema / API / events. Name exact contract and migration paths updated in the same change. Expand then contract — name `data-change` if a stored shape moves>

## Sequence

<how a user action, request, or job moves through the system>

## UI

<screens, states, a11y — or n/a. Verification is verify-ui>

## Failure

<timeouts, retries, idempotency, what the user sees>

## Security

<authz, untrusted input, secrets, PII, abuse/threat cases linked to `docs/security/threat-model.md` if present — or n/a and why>

## Performance

<bounds, pagination, hot-path cost — or n/a>

## Observability

<logs, metrics, traces this repo already uses — or n/a>

## Rollout and rollback

<flag, default, spoken rollback sentence, how to undo in production>

## Compatibility and migration

<old clients, backfill, dual-write — or n/a>

## Config

<env/flag *names* this change needs — never values or secrets>

## Testing

Map scenarios (`SC-`) / requirements (`R-`) to test seams and levels (unit, integration, e2e, a11y) that fail before this ships.

## Alternatives

### A. <chosen>

- Why:

### B. <not chosen>

- Why not:

## Key decisions

- <decision> — <why>. ADR: <path or none — not sticky>

## Risks

- Blast radius (cite God Nodes from `scan_repo.py` if brownfield):
- Data / compatibility:
- Security / privacy:

## Assumptions

- ...

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Delivery

Ordered slices. Each must be independently reviewable. Detailed tickets live in `write-dev-tasks`.

1. <slice> — <why first>
2. ...

## Next

<write-dev-tasks | record-decision | shape-work | stop — need user>
