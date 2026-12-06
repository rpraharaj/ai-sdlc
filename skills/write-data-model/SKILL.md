---
name: write-data-model
description: >
  Create or update the living logical data model (docs/data/logical-model.md)
  defining domain entities, ERD relationships, primary and tenant isolation keys,
  state machines, indexes, caching/TTL rules, and PII/retention metadata before
  writing migrations or APIs. Use when designing database schemas, domain models,
  or data boundaries on a new or complex project. Do not run destructive schema
  changes or invent compliance rules.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.2.0"
  stage: "30-design"
---

# Write data model

Produce or update the repository's single canonical **living logical data model** (`docs/data/logical-model.md`) so backend, API, analytics, and migration tasks share one agreed entity model, tenancy boundary, and state lifecycle. This is not `data-change` (executing a migration) and not `classify-data` (legal/privacy classification alone).

Do not invent datastore engines, retention periods, or tenant rules — verify against `context/resources.yaml` (`datastores`), `context/glossary.md`, and existing schema/migration files.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Executing an expand-then-contract schema or API migration safely | `data-change` |
| Planning a multi-step backfill or cutover for an existing database | `plan-data-migration` |
| Classifying PII, residency, and legal retention obligations only | `classify-data` |
| Defining an HTTP/event interface between two services | `write-integration-contract` |
| System boundaries and datastore choices are still undecided | `write-architecture` |

## Required inputs

- Approved PRD, requirements, or architecture doc (or existing repo schemas/migrations for a brownfield system)
- `context/glossary.md` (canonical entity names and "not to be confused with" rules) and `context/resources.yaml` (`datastores`)
- Confirmation of multi-tenancy model (single-tenant vs. shared-DB `tenant_id` vs. schema-per-tenant) and datastore engine(s)

If the domain problem or owning system is undefined, **stop** and name `write-prd`, `write-requirements`, or `write-architecture`.

## Human decisions (do not invent)

- Multi-tenancy isolation strategy and soft-delete vs. hard-delete / legal-erasure policy
- Datastore engine choice (SQL vs. NoSQL vs. cache/queue) when not already decided in `write-architecture`
- Data retention windows, archival targets, and PII/residency constraints (keep `unknown` until confirmed)
- Ownership boundaries when two services share or replicate an entity

## Procedure

Use [project memory](../project-memory/SKILL.md) to check prior data decisions and link the model under the active work ID. Work in `planner` mode.

1. Read `context/glossary.md`, `context/resources.yaml` (`datastores`), upstream PRD/requirements/architecture docs, and any existing migrations/ORM schemas (`prisma/`, `migrations/`, `.sql`, `.proto`) so existing tables and naming conventions are respected.
2. Identify every core domain entity, value object, aggregate root, owning service/module, and external-system ID mapping. Verify terms match `context/glossary.md` (flag any conflict instead of inventing synonyms).
3. Open [references/logical-model-template.md](references/logical-model-template.md). Complete every section cleanly (write `n/a — <reason>` when unused):
   - OKF v0.3 frontmatter (`type: data-model`, `x-sdlc-id: DATA-MODEL-01`, `sources` pointing to upstream architecture/requirements/PRD)
   - Mermaid `erDiagram` showing entities, keys, and cardinalities
   - Entity & field specification (types, nullability, uniqueness, tenant scope key, ownership, invariants)
   - State machines & legal transitions (preventing invalid status mutations in backend code)
   - Access patterns, indexes, caching keys/TTL/invalidation, and event/outbox projections
   - Sensitivity, PII masking, encryption-at-rest/in-transit, and retention/deletion rules (cross-linked to `classify-data` when present)
   - Conventions shared by all entities, the history/versioning pattern per aggregate, volume and growth (owner-given numbers or `unknown`), and backup/restore pointers — the data-architecture rules that every migration follows
4. Save to `docs/data/logical-model.md`, verify it is linked in `docs/index.md` and `context/resources.yaml` (`datastores`), validate with `work_graph.py validate`, and capture the link in `project-memory`.

## Output

- Path: `docs/data/logical-model.md` (or the consuming repo's existing data-model home)
- Template: [references/logical-model-template.md](references/logical-model-template.md)
- Keep every heading; write `n/a — <reason>` when unused

## Quality bar

- [ ] Every entity name matches `context/glossary.md` with zero silent synonyms
- [ ] Mermaid `erDiagram` covers all core entities, primary/foreign keys, and cardinalities
- [ ] Multi-tenancy boundary, owning module/service, and critical invariants are explicit on every entity
- [ ] Stateful entities list allowed transitions and forbidden transitions
- [ ] Hot access patterns, required indexes, caching/TTL invalidation, and PII/retention fields are recorded (or `unknown` — never invented)

## Done

1. Path to `docs/data/logical-model.md`
2. Count of entities, owning stores, and any open/blocking human decisions
3. Next skill: `write-design`, `write-integration-contract`, `classify-data`, or `data-change`
