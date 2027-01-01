---
type: data-model
title: "Logical data model: <system>"
description: "Canonical domain entities, ERD relationships, tenant boundaries, state machines, indexes, caching, and retention rules."
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [data, model, schema]
sources:
  - path: "<architecture-or-requirements-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "DATA-MODEL-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Logical data model: <system>

Living canonical data model for this repository. Every schema migration (`data-change`), API contract (`write-integration-contract`), and backend slice must align with these entities, keys, and invariants. Keep every heading; write `n/a — <reason>` when unused. Keep lifecycle `status` and human `verified` approvals solely in YAML frontmatter (and the approval home) so approval digests never self-invalidate.

- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Datastores:** <link `context/resources.yaml` (`datastores`)>
- **Related:** <architecture / PRD / requirements / classify-data / threat-model>

## 1. Entity-relationship diagram

```mermaid
erDiagram
  TENANT ||--o{ ACCOUNT : owns
  ACCOUNT ||--o{ ORDER : places
```

## 2. Tenancy, ownership & datastore boundaries

- **Multi-tenancy model:** <single-tenant | shared-table `tenant_id` (enforced on every query) | schema-per-tenant | database-per-tenant>
- **Primary datastore(s):** <engine + canonical schema/migration path from `context/resources.yaml`>
- **Cross-service data rule:** <e.g. no direct cross-module DB joins; read via API/events only>

## 3. Core entities & invariants

Repeat this block per core entity (names must match `context/glossary.md`).

### Entity: `<EntityName>`

- **Owner module / service:** `<module>`
- **Store / table / collection:** `<store>.<table>`
- **Primary key & tenant key:** `<id type (e.g. UUIDv7/ULID), tenant_id>`
- **Invariants:** <uniqueness, referential integrity, non-negative constraints, immutability rules>

| Field | Type | Nullable | Constraints / default | Sensitivity (`public` / `internal` / `PII` / `restricted`) | Meaning |
| --- | --- | --- | --- | --- | --- |
| `id` | | no | PK | internal | |
| `tenant_id` | | no | FK / indexed | internal | Tenant isolation boundary |
| `created_at` | timestamp (UTC) | no | default now | internal | |

## 4. State machines & legal transitions

List stateful entities so backend code and tests enforce exact allowed transitions (or `n/a — no stateful workflows`).

| Entity | Field | Allowed transitions (`from -> to`) | Trigger / actor | Forbidden transitions / terminal states |
| --- | --- | --- | --- | --- |
| | `status` | | | |

## 5. Access patterns, indexes & caching

| Query / access pattern | Expected volume / hot path? | Required index / partition key | Cache keyspace, TTL & invalidation (or `none`) |
| --- | --- | --- | --- |
| | | | |

## 6. Event projections & external system sync

Map any outbox/CDC events, search indexes, or external ID mappings (or `n/a — single transactional store`).

| Source entity | Event / topic / projection | Delivery guarantee | External ID / reconciliation rule |
| --- | --- | --- | --- |
| | | at-least-once / transactional outbox | |

## 7. Privacy, retention & deletion lifecycle

Link `docs/data/classify-*.md` when present. Never invent legal retention periods; write `unknown — need human` when undecided.

| Entity / field group | PII / regulated? | Retention window | Deletion / anonymization rule (soft vs. hard delete / GDPR) |
| --- | --- | --- | --- |
| | | | |

## 8. Conventions (all entities)

Rules every table or collection follows, so individual entities only list their exceptions. Large models may move sections 8–11 into `docs/data/data-architecture.md` (`type: data-model`) and link it here.

- **Identifiers:** <key type and generation, e.g. UUIDv7 / ULID / bigint identity; external IDs kept separately>
- **Common columns:** <e.g. `tenant_id`, `created_at`, `updated_at`, `created_by`, `version` — or n/a>
- **Naming:** <table, column, index, and constraint naming rules>
- **Money, time, and units:** <minor units + currency, UTC timestamps, unit columns — or n/a>
- **Cross-module access:** <owner-only writes; reads via API/events/views — link section 2>

## 9. History & versioning pattern

How records change over time. Pick one pattern per aggregate and name it; do not mix silently.

| Aggregate / entity group | Pattern (`overwrite` / `soft delete + archive` / `effective-dated rows` / `versioned aggregate` / `append-only events`) | Who may rewrite history | Notes |
| --- | --- | --- | --- |
| | | nobody / owner with audit | |

## 10. Volume & growth

Use numbers the owner or existing data gives; otherwise `unknown — need human`. Drives partitioning, indexes, and archive jobs.

| Entity | Rows now / per tenant | Growth (per day or year) | Partition or archive rule |
| --- | --- | --- | --- |
| | | | |

## 11. Backup & restore

- **Backup and point-in-time recovery:** <mechanism and retention from `context/environments.md`, or `unknown — need human`>
- **Restore drill / runbook:** <link `docs/runbooks/<name>.md`, or n/a>
- **Per-tenant export or erasure:** <how one tenant's data is exported or deleted, or n/a>

## 12. Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-design | write-integration-contract | classify-data | data-change | stop — need user>
