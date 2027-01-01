---
type: guidelines
title: "Engineering & web development guidelines: <project>"
description: "Project constitution: reusable primitives registry, backend/API, database query, external integration, modern frontend/web, and testing standards."
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [engineering, guidelines, constitution]
sources:
  - path: "<architecture-or-prd-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "GUIDE-ENG-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Engineering & web development guidelines: <project>

Project constitution for humans and AI coding agents. Loaded on demand during build, review, and test phases so `AGENTS.md` stays short while every slice follows one consistent, reusable, low-boilerplate engineering bar. Keep every heading; write `n/a — <reason>` when unused.

> **Hub-and-Spoke & Indexed Stack Rulebook pattern:** Keep this as a single file while under ~150 lines. On large multi-stack or monorepo projects (Tier L), keep Sections 1–3 here as the shared Hub and split stack-specific sections into optional spokes (`docs/engineering/{frontend,backend,database,integrations}.md`) linked directly from nested package `AGENTS.md` files (such as `apps/web/AGENTS.md` and `services/api/AGENTS.md`). When adopting a large external language/platform guideline (e.g. a 100 KB+ Rust, Go, or accessibility checklist), keep 5–7 non-negotiable invariants in `AGENTS.md`, place the full text in `docs/engineering/references/` (registered in `context/resources.yaml` under `artifacts` or `third_party_skills`), and expose a compact grep-indexed rule-ID map so agents load only the rule they need on demand.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Stack:** <user-chosen languages, frameworks, runtime versions>
- **Related:** `AGENTS.md`, `DESIGN.md` (if UI), `docs/data/logical-model.md`, `docs/security/threat-model.md`, `context/resources.yaml`

## 0. Precedence order (when sources conflict)

When two documents or comments disagree, follow the highest source that applies and update the stale lower source in the same change:

1. `context/decision-rights.md` and `context/compliance-privacy.md` (human approvals, safety, regulatory rules)
2. Canonical contracts (`docs/contracts/`, OpenAPI/schemas) and stable requirements (`docs/requirements/`)
3. Accepted ADRs (`docs/decisions/`) and this engineering guidelines file (`docs/engineering/dev-guidelines.md`)
4. Task specs (`docs/tasks/`) and `AGENTS.md` working notes
5. Ephemeral chat or PR comments

## 1. Non-negotiable project principles (constitution)

- **Smallest complete change (evaluate before coding):** climb `Need? → Already here? → House component / stdlib / native platform? → Already installed? → Clear one-liner? → Minimum code`. A **house component beats a native widget**, and both beat adding a new dependency.
- **Lazy on the solution, never on the change:** finish every caller, test, fixture, config, and export affected. Code moved or merged keeps its error handling and validation.
- **No shortcuts on safety:** fail loudly at trust boundaries; never cut input validation, error handling preventing data loss, authZ, secret handling, or interactive UI accessibility.
- **Explicit debt markers:** any deliberate simplification with a known ceiling gets a grep-able code comment: `shortcut: <the limit>, <when to upgrade>` (for example, `// shortcut: in-memory cache, move to Redis at >1 replica`).
- **Agent-readable code:** explicit typed inputs/outputs at module boundaries (no `any` or untyped object bags), flat control flow (early-return guard clauses), zero magic strings/numbers, and a 1-line intent/invariant docstring on every exported reusable helper. Clear code beats clever one-liners.

## 2. Reusable primitives & shared building blocks registry

Check this table (and `context/resources.yaml` shared repos) **before writing new helpers, components, hooks, query scopes, or API clients**. When creating a shared primitive used by 2+ callers or a cross-cutting concern, register it here in the same change so future agents discover and reuse it immediately. Do **not** build speculative abstractions for a single caller.

| Primitive / module | Path | Contract & invariants | When to reuse instead of writing new |
| --- | --- | --- | --- |
| *(e.g. Auth/Tenant middleware)* | | | |
| *(e.g. Typed API client)* | | | |
| *(e.g. Repository tenant scope)* | | | |
| *(e.g. Shared UI primitives)* | | | |

## 3. Repository layout & module boundaries

- **Folder structure & ownership:** <map `src/`, `packages/`, `services/`, `tests/`>
- **Dependency direction rules:** <e.g. `ui -> api-client`, `routes/handlers -> services -> repositories`; no circular imports or cross-module direct DB reads>
- **Generated / do-not-edit paths:** <list or `none`>

## 4. Backend & API conventions

Write `n/a — frontend-only` if unused.

- **Thin handlers, pure services, thin repositories:** route/RPC/job handlers only parse, validate, authorize, delegate, and map responses — zero business logic or raw queries in handlers.
- **Eliminate route boilerplate via middleware/interceptors:** centralize authN, authZ/tenant context injection, schema validation, correlation-ID propagation, structured request logging, rate limiting, and error-to-status mapping in one shared pipeline (never copy-paste auth or `try/catch` boilerplate into each endpoint).
- **Deny-by-default authZ & actor derivation:** derive actor, roles, and tenant strictly from verified session/token middleware — never trust client-supplied `user_id`, `tenant_id`, `role`, or `price`.
- **Explicit allowlisted response DTOs:** serialize explicit response schemas — never return raw ORM/database entities directly (prevents accidental PII or internal field leaks).
- **Concurrency, rolling deploys & transactions:** use optimistic locking (`version`) or row locks on contested state/balance transitions; **never hold a DB transaction open across external HTTP/network calls**; use a transactional outbox for DB + event atomicity; keep cache keys, sessions, and queue/event payloads backward-compatible for **N-1 / N rolling-deploy coexistence**.
- **Money & time precision:** never use binary floats for money (store integer minor units + ISO-4217 currency or fixed-point `Decimal` with explicit rounding); store timestamps in UTC and user/org IANA timezones separately (distinguish calendar dates from instants).
- **Observability, audit trail & feature flags:** canonical error envelope (no stack traces/secrets), structured JSON logs with correlation IDs and PII redaction; separate **immutable audit trail** (`actor_id`, `impersonator_id`, `tenant_id`, action, resource, redacted diff, UTC timestamp) for compliance-sensitive mutations; ship risky features behind default-off **kill-switch flags** with an owner and removal/expiry date.

## 5. Database queries & persistence rigor

Write `n/a — stateless / no database` if unused.

- **Zero injection:** 100% bound/parameterized queries; explicit allowlist for any dynamic `ORDER BY`, filter column, or sort direction.
- **Centralized tenant & soft-delete scoping:** enforce `tenant_id` (and `deleted_at IS NULL` if soft-deleting) through **one** reusable repository scope helper — never ad-hoc `WHERE` clauses where one missed filter leaks cross-tenant data.
- **Explicit columns & no N+1:** ban `SELECT *` in application code; avoid queries inside loops (use `JOIN`, batched `IN (...)`, or DataLoader).
- **Bounded pagination & indexes:** every list query enforces pagination and a hard upper page-size cap (prefer cursor/keyset pagination over deep `OFFSET` on large tables). Every new `WHERE` / `JOIN` / `ORDER BY` pattern must match an index in `docs/data/logical-model.md`.
- **Batching, timeouts & migrations:** batch bulk writes instead of row-by-row loops; set explicit query timeouts; evolve schemas strictly via expand-then-contract (`data-change`) with lock-timeout and online/concurrent index guards.

## 6. External integrations, webhooks & async jobs

Write `n/a — no external integrations or async jobs` if unused.

- **One typed Anti-Corruption Layer client per external system:** wrap each third-party API/SDK behind a single reusable module translating external DTOs/errors into internal domain types — never scatter raw `fetch`/SDK calls across business logic.
- **Timeouts, cancellation & bounded retries:** explicit connect/read timeouts and `AbortSignal`/`context` propagation on every outbound call; retry with exponential backoff + jitter **only** on transient failures (`429`, `502–504`, network timeout) using an `Idempotency-Key` for mutating calls; never retry `400`/`401`/`403`/`404`/`422`.
- **Webhooks & event consumers:** verify cryptographic signature on raw request bytes + replay timestamp window; enforce **idempotent deduplication** (`event_id`) so redeliveries never double-charge or double-create; acknowledge fast (`2xx`) and process heavy work asynchronously with a Dead-Letter Queue (DLQ) for poison messages.
- **Safe test isolation:** route local and CI runs to sandboxes or recorded contract doubles in `context/resources.yaml` (`apis_and_contracts`) — never live payment, email, or production endpoints.

## 7. Frontend & modern web guidance

Write `n/a — backend/CLI only` if unused.

- **Presentational vs. feature/container split:** keep reusable UI primitives pure (props in, events out, following `DESIGN.md`, zero direct API calls); put data fetching, permissions, and route state in feature containers; extract shared stateful logic into reusable hooks/composables (no copy-pasted effect/fetch boilerplate).
- **Single typed API & server-state layer:** all backend calls go through one shared typed API client (from contract/OpenAPI/workspace types) with unified error mapping, request deduping, cache invalidation, and optimistic rollback.
- **House component → native web platform → installed dep:** reuse `DESIGN.md` house primitives first; otherwise prefer native web platform APIs (`<dialog>`, `<details>`, `popover`, CSS Grid/Subgrid, Container Queries, `:has()`, `Intl.*`, `URLSearchParams`, native form validation) before adding JS libraries. Keep filters, search, tabs, and pagination in **URL state**.
- **Async race safety, optimism & input forgiveness:** cancel stale requests (`AbortController` / query keys) on rapid input or navigation; lock submit buttons while in flight; back any optimistic UI with truthful rollback and server reconciliation; validate on blur/submit (clearing errors as fixed), preserve user input across errors, prefer Undo over modal nags for reversible deletes, and use verb-first action labels; wrap routes/widgets in Error Boundaries and handle empty, loading skeleton, error, partial-failure, and degraded/offline states explicitly.
- **Core Web Vitals & layout stability:** guard LCP, INP, and CLS (reserve media/embed/skeleton dimensions to prevent hydration shifts and layout jumps, preserve scroll anchoring on prepends, code-split heavy routes/charts/editors, paginate or virtualize lists >100 rows, lazy-load below-the-fold assets).
- **Accessibility, security & i18n:** native controls, full keyboard traversal, visible focus rings, `aria-describedby` form errors; zero unsanitized HTML injection (`innerHTML`/`dangerouslySetInnerHTML`); enforce CSP/SameSite; audit public client env vars so server secrets never enter client bundles; respect light/dark tokens and locale/timezone formatting.
- **Server/client bundle boundary:** keep server-only modules (database clients, auth secrets, Node built-ins such as `Buffer`, `fs`, `crypto`) in a server-only folder or files the client cannot import (for example `*.server.ts` or a `server/` directory, plus the framework's server-only guard). Add a check that fails when the client bundle pulls one in; a polyfill warning during the client build is a bug, not noise.

## 8. Testing, check tiers & dependency policy

### Check tiers (fast, full, release)

| Tier | When to run | Commands | Max target duration |
| --- | --- | --- | --- |
| `fast` | Every edit / inner dev loop | <focused unit tests + typecheck/lint for changed package> | <e.g. <= 30s or `not configured`> |
| `full` | Before opening PR / `ready-to-merge` | <full unit + integration + acceptance + `acceptance_guard.py` + `work_graph.py validate`> | <e.g. <= 5m or `not configured`> |
| `release` | Release gate / tag | <full suite + `work_graph.py coverage --strict` + security/CVE audit + perf baseline check> | <or `not configured`> |

- **Test pyramid & runner:** <unit / integration / acceptance commands from `AGENTS.md`>
- **Test world:** link `docs/testing/test-world.md` (seeded personas, clock/network doubles, test DB reset) or `not configured`.
- **Determinism:** control clocks, randomness, and external network calls (use test doubles or sandboxes from `context/resources.yaml`); synthetic/anonymized fixtures only — never live PII.
- **Test database isolation:** integration tests use their own database (separate file, schema, or container), never the dev database, and reset it per run. If test files share that database, disable cross-file parallelism (for example `fileParallelism: false` in Vitest or `--runInBand` in Jest) or give each worker its own database.
- **Runtime and tooling gotchas:** record each environment trap that cost time (a local runtime that hangs, a test runner that needs a flag, a dev server that needs a port) here and in `docs/solutions/<slug>.md` with the working command.
- **Requirement ids in tests:** name each test that proves a requirement with its R-/SC- id (for example `it("[R-16] ...")`) so `work_graph.py coverage` can count it.
- **Guarded acceptance tests:** never delete, skip, or weaken guarded tests (`acceptance_guard.py`) without an explicit human waiver.
- **Dependency, registry, 7-day age & CVE gate:** obey `context/resources.yaml` (`package_registries`, `stack_boundaries`, and `license_exceptions` with non-expired `review_by` dates) — never pull from public registries when `public_allowed: no` and never bump pinned enterprise versions without an ADR. Require newly added or upgraded packages to meet a **7-day minimum publication age** (`minimumReleaseAge`, `--exclude-newer`, or registry publish-date check) unless patching an urgent zero-day CVE with explicit human approval. Prefer actively maintained, open-source, latest stable/LTS, low-CVE packages; pin lockfiles; verify OSS license compatibility and run the recorded `audit_command` (`npm audit`, `pip-audit`, `govulncheck`, etc.) before merging; critical or high advisories block merge unless waived with the advisory id.

## 9. Anti-patterns & required doc-change table

### Anti-patterns (do not ship)

| Anti-pattern | Why it breaks this repo | Preferred pattern |
| --- | --- | --- |
| *(e.g. Ad-hoc `WHERE` without tenant scope)* | Cross-tenant data leak | Use shared repository tenant scope helper |
| *(e.g. Direct `fetch()` inside UI component)* | Bypasses auth/error mapping | Use typed API client |

### Doc-change table (update in the same commit)

| When this code area changes | Also update |
| --- | --- |
| Public API / request / response / error codes | `docs/contracts/` + error-code registry |
| Database schema / indexes / migrations | `docs/data/logical-model.md` |
| AuthN / AuthZ / tenant boundary / trust zone | `docs/security/threat-model.md` |
| Reusable primitive / shared hook / build command | `docs/engineering/dev-guidelines.md` + `AGENTS.md` |
| Test fixtures / seeded personas / test DB reset | `docs/testing/test-world.md` |

## 10. Lessons promoted from delivery

Add one line per lesson that changed how code is written in this repo, with a link to its `docs/solutions/<slug>.md` note. Promote a project-memory `lesson` here the same day it proves to be a standing rule.

| Lesson | Rule | Solution note |
| --- | --- | --- |
| | | |
