---
type: contract
title: "<title>"
description: "<producer/consumer interface contract, payload examples, authz bounds, compatibility policy, and error shapes>"
status: draft
tags: [contract]
sources:
  - path: "<requirements-or-design-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "CON-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Contract: <title>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent auth or error codes this repo does not use.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Source revision / approval evidence:** <revision and reference in the home named by context/decision-rights.md, or unassigned; status stays draft/review until evidenced and recorded in `verified`>
- **Author:** <names or "this session">
- **Related:** <design / architecture / ADR / OpenAPI or Protobuf path / none>

## Summary

<one paragraph: who talks to whom, over what, why this file exists>

## Parties

- Producer:
- Consumer:
- Transport: <HTTP / event / RPC / file / other already in this program>
- Identity & authorization: <authn mechanism, required role/scope, tenant isolation boundary, or `unknown`>

## Compatibility

- Kind: expand (additive) | break (human accepted) | document-existing
- What old consumers still do:
- What they must not assume:

## Fields

| Name | Type | Required | New? | Constraints / bounds | Meaning |
| --- | --- | --- | --- | --- | --- |
| | | yes / no | yes / no | <min/max, enum, format> | |

## Concrete examples

Provide at least one realistic (non-secret, synthetic) request/response or event payload so producers and consumers cannot drift.

```json
{
  "example": "replace with concrete synthetic request/response or event payload"
}
```

## Limits, pagination & rate bounds

- Pagination / max page size: <existing pattern or `n/a`>
- Payload size / timeout / rate limits: <existing pattern or `unknown — need human`>

## Errors

| Code or name | When | Retryable? | Consumer must |
| --- | --- | --- | --- |
| | | yes / no | |

or `unknown — need human` / `n/a`

## Idempotency and delivery

<idempotency key, ordering, deduplication, retry semantics — existing pattern, or `unknown — need human`, or `n/a`>

## Versioning

<how this shape is versioned and deprecated in this program, or `unknown`>

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-dev-tasks | write-test-strategy | write-api-examples | stop — need user>
