# Bar checks

Walk each section on the **current diff**. Pass, fail, or n/a.

## How to load

Other skills load `../engineering-bar/SKILL.md`, then this file. Also read `docs/engineering/dev-guidelines.md` (and `DESIGN.md` if UI, `docs/data/logical-model.md` if DB) when present in the consuming repo.

## Secret files

Fail commit and ready-to-merge if the change adds:

- `.env`, `.env.*` except a tracked `.env.example`
- private keys, `*.pem`, `*.p12`, `id_rsa`, `id_ed25519`
- credential files, keystores, dumped tokens
- secrets pasted into otherwise-normal files or exposed via public client env prefixes

## Defaults when AGENTS.md is missing

- Do not claim tests, types, lint, or builds passed unless this session ran the command and captured the output.
- Do not commit secrets.
- Match this repository. Do not introduce a new stack, formatter, or test runner.
- Smallest complete change. Prefer reuse, house components, stdlib, and native platform features. No drive-by refactors.
- Do not force-push shared branches. Do not amend other people's commits.
- Do not delete or skip a failing test to get a green run.

## Correctness

- Acceptance checks from `shape-work` / task spec (if any) are met, or the task is not done.
- Happy path, edge cases (empty, zero, boundaries, time zones), and error paths this change can hit are handled.
- No **vacuously true** claims: every test or check run must prove >0 real cases/assertions executed (never treat *"0 tests ran"* or empty globs as passing).
- No empty `catch` / swallowed rejection / ignored error return.
- Code moved or merged keeps its original error handling and validation.
- All affected callers, tests, fixtures, config, and exports are updated (lazy about the solution, never about the change itself).

## Minimum path & reusability

Stop at the first rung that holds: Need? Already here (check `docs/engineering/dev-guidelines.md` Reusable Primitives Registry)? House component or stdlib/native platform (**a house component beats a native widget**)? Already installed? Clear one-liner (not cryptic)? Only then write the minimum code that works.

- **Eliminate boilerplate, avoid premature abstraction:** centralize cross-cutting concerns (auth, validation, error mapping, logging, fetch/API clients, tenant query scopes) in shared middleware/primitives rather than copy-pasting across handlers or components; never build speculative factories/wrappers for a single caller.
- **Pit of success & agent-readable reusable code:** design primitives so the safest path is the default/easiest path; use explicit typed inputs/outputs at module boundaries, flat guard-clause control flow, zero magic constants, and a 1-line intent/invariant docstring on new exported reusable helpers (registered in `docs/engineering/dev-guidelines.md` when present).
- **Never cut** to win a smaller diff: validation at trust boundaries, error handling that prevents data loss, authorization, secret handling, or accessibility of new interactive UI.
- **Explicit debt markers:** if you accept a known ceiling, mark it in code as `shortcut: <the limit>, <when to upgrade>` (and summarize it in the report).

## Change hygiene

- Smallest complete diff after Minimum path.
- No unused code, commented-out blocks, or unrelated cleanup.
- No interface/factory/config/type-conversion wrapper for a single implementation or a value that never changes; keep values in the form the platform already gives you.

## Structure

- Logic lives in the layer that already owns that concept (thin handlers, pure services, thin repositories; presentational primitives separated from feature containers).
- Split by job, never by line count — do not grow a function/component that mixes unrelated jobs, and do not extract single-use helpers solely to shrink line count.
- Do not add a flag that turns one function into two programs.

## Failure & external integrations

- Every I/O or external API call has an explicit timeout (and cancellation propagation where supported).
- Retries are bounded (backoff + jitter) and applied **only** on idempotent transient failures (`429`, `502–504`, timeout), with `Idempotency-Key` on mutations — never on `4xx` validation/auth errors.
- Each third-party API/SDK is wrapped in one typed Anti-Corruption Layer client (not raw `fetch`/SDK calls scattered across business logic).
- Webhooks verify signatures on raw bytes, check replay windows, and deduplicate by `event_id`; failures carry debug context and never secrets.

## Data & database queries

- Untrusted input is validated at entry; response DTOs are explicitly allowlisted (never return raw DB/ORM entities).
- Queries are 100% parameterized; dynamic `ORDER BY`/filter columns are allowlisted; no `SELECT *` in app code.
- Tenant isolation (`tenant_id`) and soft-delete filters are enforced through a centralized repository scope helper when multi-tenant.
- **Never hold a DB transaction open across external HTTP/network calls.** Contested state/balance updates use optimistic or row locks.
- Schema, public contract, cache key, session, and queue/event payload changes stay backward-compatible for **N-1 / N rolling-deploy coexistence** (expand, then deploy, then contract — not both in one step).
- Money uses integer minor units or fixed-point `Decimal` (never binary floats); timestamps stored in UTC with separate IANA timezones for calendar dates.
- Lists, pages, and jobs are bounded with hard upper limits (cursor/keyset pagination for large tables).

## Security (this delta only)

- New reachable surface has deny-by-default authorization (not only authentication); actor/tenant derived from verified session/token, never client payload.
- Untrusted input stays untrusted (no unsanitized HTML injection, SQLi, path traversal, outbound SSRF to private/metadata IPs, or unverified file uploads served inline on app origin).
- New or updated packages obey `context/resources.yaml` (`package_registries`, `stack_boundaries`, `license_exceptions` with non-expired `review_by`, lockfile pin, low-CVE audit) and satisfy a **7-day minimum publication age** (for example `minimumReleaseAge` / `--exclude-newer` / registry publish-date check) unless responding to an urgent zero-day CVE with explicit human approval.
- Secrets are not in source, logs, client bundles, or fixtures.
- Tracked docs and context contain no live public server IPv4 addresses or production infrastructure resource IDs (use RFC 5737 documentation placeholders such as `203.0.113.10` and keep host inventory outside Git).

## Performance (guard)

- No new query/RPC inside a loop (N+1); bulk writes batched.
- No unbounded work on a request or UI path; new hot `WHERE`/`JOIN`/`ORDER BY` queries backed by indexes.
- No accidental full-collection scan.
- No huge eager import on a hot route; lists >100 rows paginated or virtualized.

Judge scale against the repo's expected load (do not optimize without a measurement unless the diff clearly adds one of the above; guess-caching is a fail).

## UI & modern web

When the diff adds or changes interactive UI:

- Follows `DESIGN.md` / house primitives first; otherwise native web platform (`<dialog>`, `<details>`, `Intl.*`, native forms) before new JS deps.
- Calls backend through the shared typed API layer; cancels stale async requests (`AbortController` / query keys); locks double-submits; pairs any optimistic UI with truthful rollback and server-truth reconciliation.
- New controls have an accessible name (verb-first action labels where appropriate), are keyboard-reachable, have visible focus, and meet contrast targets.
- No layout jump from images/embeds/fonts/skeletons with no reserved size, hydration shifts, or unanchored list prepends.
- Input forgiveness: validate on blur/submit (clear errors as fixed), preserve user input on error, and prefer undo over modal nags for reversible deletes.
- Empty, loading, error, and partial-failure states the change can hit are handled; filters/tabs/pagination live in URL state where appropriate.

Walk-through is `verify-ui`.

## Operability

- A new failure mode is visible with whatever this repo already uses (structured logs + correlation ID; never attach unbounded high-cardinality IDs as metric labels; bound AI/LLM token and spend loops). Every 5xx/internal error mapped to a safe client message MUST emit a structured server-side error log with correlation ID (never silent 500s).
- Sensitive mutations record an immutable audit trail when required; risky features sit behind kill-switch flags with an expiry date.
- Risky behavior has a rollback sentence you can say out loud.
- Docs, types, Reusable Primitives Registry, or generated clients this change made wrong are updated in the same work.

## Output

Report only fails and waivers, then the list of checks that ran.
