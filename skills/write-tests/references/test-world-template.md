---
type: qa
title: "Test world: <project>"
description: "Shared deterministic test environment: seeded personas, tenants, fixtures, clock/network controls, and database reset strategy."
status: draft
tags: [qa, testing, test-world, fixtures]
sources:
  - path: "docs/engineering/dev-guidelines.md"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "QA-WORLD-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Test world: <project>

Product path: `docs/testing/test-world.md`. Keep every heading; write `n/a — <reason>` or `not configured` when a section does not apply.

## 1. Seeded personas & accounts

Synthetic accounts only — never real user PII or production credentials.

| Persona ID | Role / permissions | Tenant / org | Fixture handle / seed helper | Notes |
| --- | --- | --- | --- | --- |
| `persona-admin` | admin | `tenant-a` | | |
| `persona-member` | member | `tenant-a` | | |
| `persona-other-tenant` | member | `tenant-b` | | Cross-tenant isolation checks |

## 2. Shared fixtures & factories

| Fixture / factory | Path | Creates | Reset / cleanup rule |
| --- | --- | --- | --- |
| | | | |

## 3. Determinism controls

- **Clock / time:** <frozen clock helper, UTC default, timezone override — or `not configured`>
- **Randomness / IDs:** <seeded PRNG or deterministic UUID generator — or `not configured`>
- **External network & webhooks:** <recorded doubles, local stub server, or sandbox from `context/resources.yaml` — never live prod>

## 4. Test database & state isolation

- **Test store:** <separate test DB / schema / container — never dev DB>
- **Reset strategy:** <per-test transaction rollback / truncate / snapshot restore>
- **Parallelism rule:** <e.g., per-worker DB or `fileParallelism: false` when sharing one test DB>

## 5. Runner commands & known gotchas

- **Fast tests:** `<command>`
- **Full / integration tests:** `<command>`
- **Acceptance / E2E tests:** `<command>`
- **Gotchas:** <link `docs/solutions/<slug>.md` or `none`>
