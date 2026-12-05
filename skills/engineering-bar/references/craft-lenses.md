# Software craft diagnostic lenses

On-demand engineering and UX lenses used by `engineering-bar`, `review-change`, `verify-ui`, `production-pass`, `performance`, and `review-architecture`.

*(Note: This is universal engineering craft vocabulary — separate from a consuming repo's business domain ontology in `context/glossary.md`.)*

## Operating rules

1. **Start from the real diff or symptom, never the list.** Only open the matching section when a concrete design, review, or verification tradeoff warrants it.
2. **Apply at most 1–3 lenses per reply.** Precision beats vocabulary dumping.
3. **Explain in plain language.** Never assume the reader knows a term — turn each lens into a concrete question, fix, and verification check.
4. **Separate adjacent concepts** so teams do not conflate near-synonyms (*perceived latency ≠ actual latency*, *safety ≠ liveness*, *optimistic UI ≠ graceful degradation*).

---

## 1. Evidence & measurement traps

### Vacuously true
- **Meaning:** A universal claim over zero executed cases (*"all tests passed"* when 0 tests ran, or a glob/filter matched nothing).
- **Ask:** How many real assertions executed, and would at least one have failed before this change?
- **Moves:** Report executed test/case counts explicitly; fail CI when a test selector matches zero tests; run a red-first repro on bug fixes.
- **Verify:** Command output shows nonzero executed tests and concrete pass/fail counts.
- **Adjacent:** Tautological test, false positive, unverified claim.

### Denominator blindness
- **Meaning:** Reporting raw counts or rates without defining the true eligible population (*"100 errors"* out of 100 vs. 10M requests).
- **Ask:** What is the exact denominator, and does it exclude dropped, timed-out, or filtered sessions?
- **Moves:** Pair counts with denominators, time windows, and cohort definitions before drawing conclusions.
- **Verify:** Recompute rates including failed/aborted attempts and check whether the conclusion flips.
- **Adjacent:** Survivorship bias, selection bias.

### Survivorship bias
- **Meaning:** Drawing conclusions only from requests, users, or records that completed a funnel while ignoring those that crashed, timed out, or churned early.
- **Ask:** Who or what failed before reaching this log or metric?
- **Moves:** Instrument entry and failure boundaries, not only completion events.
- **Verify:** Compare entry counts against completion + explicit error + timeout counts.
- **Adjacent:** Denominator blindness, missing observability.

### Goodhart's law
- **Meaning:** Once a proxy metric becomes a target, behavior shifts to optimize the proxy while harming the underlying goal (e.g., chasing line-coverage % with assertion-free tests).
- **Ask:** How could someone make this metric look green while making the product worse?
- **Moves:** Pair every primary metric with counter-metrics/guardrails (e.g., speed paired with error rate and rollback rate).
- **Verify:** Confirm guardrails exist in `design-experiment` or `write-nfr` and remain healthy.
- **Adjacent:** Vanity metric, proxy drift.

---

## 2. Frontend UX craft, async honesty & forgiveness

### Perceived latency
- **Meaning:** How fast an interaction *feels* to a human, which depends on immediate acknowledgment and progressive feedback as much as raw round-trip time.
- **Ask:** Does the user get honest feedback within ~100ms, or does the interface feel frozen while waiting on the server?
- **Moves:** Render immediate pending/skeleton feedback, stream or progressively reveal high-value content first, and avoid blocking full views on secondary calls.
- **Verify:** Exercise on throttled network and confirm immediate feedback without jarring flashes.
- **Adjacent:** Actual latency, optimistic UI, skeleton screen.

### Pending state & double-submit protection
- **Meaning:** Making in-flight actions visibly acknowledged while preventing accidental duplicate mutations.
- **Ask:** If the user double-clicks or loses connectivity mid-submit, what happens to UI state and server side effects?
- **Moves:** Disable/lock mutating submit controls while in flight, show clear in-progress state, send an `Idempotency-Key` on mutations, and keep a recovery path visible.
- **Verify:** Double-click submit, throttle or abort the network request, and confirm zero duplicate writes and preserved form input.
- **Adjacent:** Optimistic UI, idempotency.

### Optimistic UI, rollback & reconciliation
- **Meaning:** Showing the likely result immediately before server confirmation, backed by truthful rollback and server-truth reconciliation when a request fails or conflicts.
- **Ask:** Is failure rare and safely reversible enough for optimism, and what exact state remains if the server rejects it?
- **Moves:** Design rollback before adding optimism; reconcile out-of-order responses with authoritative server state; never apply optimism to irreversible money/billing actions without clear pending status.
- **Verify:** Force a 500/409/timeout during optimistic mutation and confirm clean state reversal plus clear user feedback.
- **Adjacent:** Pending state, graceful degradation, undo.

### Layout stability (reserved space, hydration shift & scroll anchoring)
- **Meaning:** Preventing content from jumping after first paint due to unsized media, late-loaded banners/fonts, SSR hydration mismatches, or prepended items.
- **Ask:** Does anything move under the user's eyes or pointer while the page loads, hydrates, or updates?
- **Moves:** Reserve explicit dimensions/aspect ratios on images, embeds, and skeletons; match skeleton geometry to real content; preserve scroll position when inserting items above the viewport.
- **Verify:** Inspect initial load, hydration, and async updates on desktop and narrow (~375px) viewports for zero unexpected shifts (CLS).
- **Adjacent:** Skeleton screen, perceived latency.

### Input forgiveness (validation timing, preserved input & undo)
- **Meaning:** Accommodating human slips gracefully instead of punishing minor timing/formatting mistakes or throwing away typed work.
- **Ask:** Does the UI scream red errors before the user finishes typing, wipe form fields on a server error, or nag with modal dialogs where undo is safer?
- **Moves:** Validate on blur/submit (then clear errors immediately as the user fixes them); preserve all user input across errors; prefer reversible **Undo** over confirmation dialogs for routine deletes, reserving typed confirmation for truly irreversible actions; normalize harmless whitespace/formatting.
- **Verify:** Enter partial input, trigger a server validation error, and confirm no typed data is lost and recovery takes one step.
- **Adjacent:** Confirmation dialog, error recovery, accessibility.

### Verb-first microcopy & progressive disclosure
- **Meaning:** Action labels name the exact outcome (*"Delete invoice"*, not *"OK"*) and complex controls reveal secondary detail only when needed.
- **Ask:** Can a user predict what a button does without reading the surrounding paragraph, and are rare options kept out of the primary flow?
- **Moves:** Use concrete verb-noun button labels, front-load key meaning, and tuck advanced/rare controls behind native `<details>` or secondary surfaces.
- **Verify:** Scan buttons and empty/error states in isolation to confirm each action and next step is unambiguous.
- **Adjacent:** Information scent, cognitive load.

---

## 3. Resilience, concurrency & performance

### Safety vs. liveness
- **Meaning:** **Safety** guarantees nothing bad happens (no corruption, double-charge, or cross-tenant leak); **liveness** guarantees good work eventually completes (no deadlock, livelock, or infinite wait).
- **Ask:** Under contention or partial outage, can this path either corrupt state (safety) or hang forever without completing or failing fast (liveness)?
- **Moves:** Bound every lock, wait, retry, and queue with explicit timeouts; use optimistic concurrency or atomic compare-and-swap for contested state.
- **Verify:** Test concurrent conflicting writes and stalled downstreams to prove both invariant preservation and bounded termination.
- **Adjacent:** Race condition, deadlock freedom, idempotency.

### Backpressure & load shedding
- **Meaning:** Signaling upstream callers to slow down or rejecting excess work cleanly when queues/workers saturate, instead of buffering unboundedly until OOM.
- **Ask:** What happens when inbound traffic or queue depth jumps 10× while a downstream slows down?
- **Moves:** Cap concurrency, queue depth, and payload size; fail fast with `429`/`503` + `Retry-After` when saturated; isolate slow work in separate pools/bulkheads.
- **Verify:** Confirm bounded queues/limits and explicit overload responses in code and tests.
- **Adjacent:** Rate limiting, circuit breaker, graceful degradation.

### Cache stampede (thundering herd)
- **Meaning:** Many concurrent requests miss an expired hot cache key simultaneously and overwhelm the origin database/API.
- **Ask:** If this cached key expires under peak traffic, do 100 callers recompute it at once?
- **Moves:** Add TTL jitter, single-flight/request coalescing, or stale-while-revalidate refresh before expiry; never add guess-caching without measurement.
- **Verify:** Simulate concurrent misses on one key and confirm origin work stays bounded.
- **Adjacent:** Stale-while-revalidate, backpressure.

### Tail latency (p99 vs. median)
- **Meaning:** Slow worst-case requests (p95/p99) dominate user experience in fan-out services even when the average/median looks fast.
- **Ask:** If one screen or endpoint fans out to 10 sub-calls, what does the p99 tail look like?
- **Moves:** Measure p95/p99 (not only averages), bound fan-out and pagination, set per-call timeouts, and eliminate N+1 loops.
- **Verify:** Check measured percentiles (or explicitly mark `unverified` if unmeasured).
- **Adjacent:** N+1 query, Little's law, perceived latency.

---

## 4. Contracts & product evolution

### Hyrum's law
- **Meaning:** With enough consumers, every observable behavior of an API or output — including undocumented ordering, error wording, or timing — becomes an implicit contract someone depends on.
- **Ask:** What undocumented behavior in this response, schema, or CLI output could existing callers already rely on?
- **Moves:** Keep public shapes narrow and explicitly allowlisted; treat field removals, renames, type shifts, or semantic changes as breaking unless versioned/expanded-then-contracted.
- **Verify:** Check existing consumers/contract tests before changing observable shapes or defaults.
- **Adjacent:** Backward compatibility, expand-then-contract.

### Pit of success
- **Meaning:** Designing APIs, primitives, and defaults so the safest, cleanest, most reusable path is also the easiest path for future developers and AI agents.
- **Ask:** Would a hurried developer or agent naturally fall into the right pattern here, or do they have to remember fragile boilerplate every time?
- **Moves:** Centralize tenant scoping, auth checks, typed API clients, and house UI primitives so safe defaults apply automatically; register new primitives in `docs/engineering/dev-guidelines.md`.
- **Verify:** Inspect a new caller of the primitive — confirm safe defaults require zero copy-pasted guards.
- **Adjacent:** Minimum path, Anti-Corruption Layer, defensive defaults.
