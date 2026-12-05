---
type: design
title: "Data change plan: <slug>"
description: "Staged schema, migration, backfill, or contract change following expand-then-contract."
status: draft
tags: [data, schema, migration]
sources:
  - path: "<design-or-contract-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "DATA-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Data change plan: <title>

Keep every heading. Write `n/a — <reason>` when unused. Never expand and contract in the same change.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Migration tool / datastore:** <from `context/resources.yaml` (`datastores`) or repo config>
- **Current stage:** expand | dual-write-and-backfill | verify | contract
- **Online / zero-downtime required?:** yes | no (<reason>)

## Phase 1 — Expand (backward-compatible)

- **Additive changes:** <new nullable columns, new tables, new optional fields, concurrent indexes>
- **Lock & timeout guards:** <statement timeout, lock timeout, concurrent index creation, or `n/a`>
- **Old code compatibility:** <confirm old app version still runs cleanly against expanded schema>

## Phase 2 — Dual-write & backfill

- **Backfill mechanism:** <batched/throttled script, idempotent retry, batch size — or `n/a`>
- **Progress & throttling:** <how load/replication lag is monitored and paused>

## Phase 3 — Verify

- [ ] Row-count / checksum / parity check between old and new shapes passes with recorded output
- [ ] Application reads switched to new shape and verified in non-production
- [ ] No remaining readers/writers depend on the deprecated shape

## Phase 4 — Contract (separate later change)

- **Follow-up change ID:** <separate ticket/PR after Phase 3 holds in production>
- **Removals deferred to Phase 4:** <dropping old column/field/index/dual-write code>

## Rollback

- **Spoken rollback sentence:** <how to revert this stage without data loss>
- **Irreversible boundaries:** <explicitly call out any point of no return>
