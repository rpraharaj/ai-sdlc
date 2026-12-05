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

Living canonical data model for this repository. Every schema migration (`data-change`), API contract (`write-integration-contract`), and backend slice must align with these entities, keys, and invariants. Keep every heading; write `n/a — <reason>` when unused.

- **Status:** draft | review | stable | deprecated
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

## 8. Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-design | write-integration-contract | classify-data | data-change | stop — need user>
