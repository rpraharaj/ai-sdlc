---
type: nfr
title: "<title>"
description: "<measurable quality targets and missed-target behaviors>"
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [nfr]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "NFR-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# NFR: <title>

Keep every heading. Write `n/a` when a section does not apply. Do not invent numbers. Keep lifecycle `status` and human `verified` approvals solely in YAML frontmatter (and the approval home) so approval digests never self-invalidate.

- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Related:** <PRD / requirements / architecture / none>

## Summary

<which quality attributes this initiative must not make worse, or must newly meet>

## Targets

For each row: value + source, or `unknown`.

| Attribute | Target | Applies to | Source | Missed-target behavior |
| --- | --- | --- | --- | --- |
| Availability | | | | |
| Latency | | | | |
| Throughput | | | | |
| Durability | | | | |
| Consistency | | | | |
| Recovery (RPO/RTO) | | | | |
| Security / tenancy | | | | |
| Accessibility | | | | |
| Other | | | | |

## Web & frontend performance budgets

Write `n/a — no web UI` if unused. Never invent targets without owner confirmation or existing telemetry.

| Metric | Budget | Scope (route / viewport / network) | Measurement tool |
| --- | --- | --- | --- |
| LCP (Largest Contentful Paint) | | | |
| INP (Interaction to Next Paint) | | | |
| CLS (Cumulative Layout Shift) | | | |
| Initial JS / CSS bundle size | | | |

## API, datastore & caching budgets

Write `n/a — local CLI/library` if unused.

- **Critical endpoint latency (p50 / p95 / p99):** <from owner or existing SLOs, else `unknown`>
- **Payload & pagination caps:** <max request/response bytes, max page size>
- **Caching & query guards:** <cache TTL/invalidation home in `docs/data/logical-model.md`, zero N+1 queries on hot paths, query timeout>

## Load, soak & stress testing plan

- **When load testing is required:** <e.g. before major release, schema/hot-path change, or `n/a`>
- **Tool & synthetic workload:** <tool name + realistic non-PII traffic profile, or `unknown`>
- **Pass / fail threshold:** <must hold target latency and error rate with zero memory/connection leaks>

## Multi-tenant isolation & noisy-neighbor quotas

Write `n/a — single-tenant / local tool` if unused.

- **Per-tenant rate limits & quotas:** <API req/min, storage/export caps, burst policy>
- **Queue & worker fairness:** <per-tenant concurrency caps so one tenant cannot starve shared queues>
- **Heavy operations:** <offload bulk imports, reports, and exports asynchronously with statement timeouts>

## Dependency resilience, degradation & DR drills

Explicitly decide **fail-open** vs. **fail-closed** before an outage happens (or `n/a`).

| Dependency | Failure mode | Policy (`fail-open` / `fail-closed`) | Degraded user behavior | DLQ replay / recovery throttle |
| --- | --- | --- | --- | --- |
| | | | | |

- **Backup & restore verification:** <RPO/RTO target if set by owner + scheduled restore-drill cadence; untested backups do not count>

## Cost, FinOps & telemetry cardinality budgets

- **Telemetry cardinality rule:** never attach unbounded high-cardinality IDs (`user_id`, `request_id`, raw URLs) as metric labels/tags; bound hot-path log volume.
- **Cloud / warehouse / AI spend guards:** <per-tenant/per-request AI token caps, query byte limits, storage lifecycle/retention rules, or `n/a`>

## Out of scope

- …

## Open questions

- Blocking:
- Non-blocking:

## Next

<write-design | write-test-strategy | stop — need user>
