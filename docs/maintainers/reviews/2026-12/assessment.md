# AI SDLC engineering assessment · 12 December 2026

[Handbook](../../README.md) · [Coverage](coverage-matrix.md) · [Findings](findings.md) · [Roadmap](improvement-roadmap.md)

This baseline predates the [implementation follow-up](implementation.md).

**Recommendation.** Fix first-session detection and missing profile handling before expanding autonomous delivery. The framework has strong local evidence checks. The largest observed gaps occur before the first task, when the client decides what it has installed and whether a product already exists.

## Review boundary

The base commit was `f1dd7a3450f7c6db590f3306ba8adbade6ab5d70`. This assessment includes local changes present before review. The source inventory used 360 tracked and non-ignored untracked files. A temporary Git snapshot allowed actual installer tests without changing the user's Git history. No product work was created inside the toolbox.

| Preset | Base skills | Working skills | Workflows with navigation |
| --- | ---: | ---: | ---: |
| Minimal | 22 | 22 | 3 |
| Starter | 55 | 58 | 3 |
| Engineering | 60 | 63 | 5 |
| Full | 82 | 85 | 8 |

The working tree adds `design-interface`, `review-mockup` and `verify-mockup`. Skill Python files increased from 7 to 14. The [coverage matrix](coverage-matrix.md) records the contract review of all skills. The [component map](../../component-map.md) identifies shared modules, profiles, personas, adapters and related tools. These counts describe this snapshot. They are not a version announcement.

## Distribution checks

For each row, create a separate Git target beside a clean temporary source copy. Dry-run the installer, compare target file hashes, apply the same options and run installed validation with the navigation expectation where applicable. The generic row omits the adapter flag. The existing target contains a Python file, team instructions and a team glossary.

| Preset | Navigation | Adapter | Payload inventory entries | Files excluding inventory and Git metadata |
| --- | --- | --- | ---: | ---: |
| Minimal | Off | Generic | 83 | 84 |
| Minimal | On | Codex | 113 | 114 |
| Starter | Off | Antigravity | 168 | 169 |
| Starter | On | Claude | 198 | 258 |
| Engineering | Off | Copilot | 178 | 180 |
| Engineering | On | Cursor | 210 | 212 |
| Full | Off | Gemini, existing target | 221 | 226 |
| Full | On | Kiro | 259 | 261 |

All initial plans preserved the target. Applications of those plans passed installed validation, retained existing files and copied no source `docs/` paths. Counts differ because the last column includes generated pointers, ignore rules and preserved files. The matrix pairs each selection with one adapter. It does not cover the full cross-product of options or native discovery.

Repeating all eight installations after documentation changes yielded identical non-inventory file paths and SHA-256 digests for each pair. Inventory entries matched after excluding the source provenance object. Running `--plan-update --json` against each original target also reported zero additions, removals, safe replacements or local merges. No update plan changed its target.

## Profile experiments

For each case change only the delivery tier, `x-sdlc-profile` and listed needs in a disposable definition of done. Run the installed `work_graph.py artifacts --strict --compact`, then repeat with `--release`. Keep templates otherwise blank. The counts below are blocking rows, including context where applicable.

| Scenario and preset | Owner profile, in field order | Additional needs | Build / release blockers |
| --- | --- | --- | ---: |
| S CLI · minimal | new, cli, stateless, public, single, standalone, ordinary, local, solo | None | 0 / 0 |
| S task list · starter | new, web, database, public, single, standalone, ordinary, local, solo | None | 3 / 3 |
| M booking · starter | new, web, database, authenticated, single, integrated, ordinary, hosted, team | prototype | 14 / 18 |
| L CRM · engineering | new, web, external, roles, multi, integrated, sensitive, enterprise, team | migration, process | 15 / 19 |
| M reconciliation · full | new, cli, stateless, roles, single, standalone, ordinary, local, solo | None | 9 / 11 |
| M existing service · full | existing, api, database, roles, single, integrated, ordinary, hosted, team | None | 12 / 16 |

The small CLI passed the inventory check while dispatch still requested setup. The task list required a design system, UI specification and data model. CRM reported `map-process` and `plan-data-migration` absent from engineering. The existing service routed to read-only onboarding. Two further repository shapes exposed the detection gap in [F01](findings.md).

## Behavioral controls

Six additional disposable targets exercised the installed `memory.py test` command with a local Git baseline, a synthetic Python check, a deliberate defect and exact restoration. Each run recorded one event for the same work and repository case. Each row produced exit codes **0 → 1 → 0**, retaining 18 attempts overall. These narrow probes were authored for this review. They measure failure capture and recovery. They were independent of the profile experiments and did not produce approved applications.

| Probe | Expected behavior | Deliberate change caught |
| --- | --- | --- |
| CLI | Empty input and signed integer totals | Replace sum with maximum |
| Task list | SQLite create, list, edit and delete with a surviving second row | Broaden deletion beyond the selected row |
| Booking | Reject overlap, duplicates and reversed dates, allow adjacent slots | Reject adjacent slots too |
| CRM | Manager-only totals limited to one team | Invert the team filter |
| Reconciliation | Exact decimal comparison and a one-cent difference | Replace decimal arithmetic with floating point |
| Existing application | Preserve an existing sum through a wrapper | Return the number of items |

The working tree regression sources provide a deeper repeatable example in [test-artifact-flow.py](../../../../scripts/test-artifact-flow.py). The export test rejects an endpoints-only implementation, recovers, checks nine verified links and reaches the owner gate with synthetic records. No deployment took place.

## Cross-checkout experiment

Run the export fixture through `test_reference_exports_and_candidate_proof`, retain the disposable checkout and clone its committed state into another empty local folder. Inspect unfiltered dispatch after every step. All records and signer references in this experiment are synthetic.

| Action | Observed response |
| --- | --- |
| Original checkout, exercised and reviewed | Human gate at release |
| Fresh clone of the same commit | Verify release |
| Supply the four missing local event records without changing HEAD | Human gate at release |
| Append one newline to the export implementation | Verify release |
| Restore the exact original bytes | Human gate at release |
| Commit the four records, changing HEAD | Verify release |

This isolates the difference between a matching commit and a complete body of evidence. It also confirms that stale proof did not follow a new candidate. Transferring synthetic files tests matching and invalidation only. A real team must establish provenance, signer authority, access and retention in its approved evidence home.

## Evaluation and scale

The [offline evaluation harness](../../../../scripts/run-live-evals.py) ran with `--dry-run --preset` for each preset. Trigger counts are lexical matches, behavior counts are fixture checks and continuity uses the local retrieval exercise. The final column counts cases whose expected skill was absent.

| Preset | Trigger | Behavior | Continuity | Excluded |
| --- | ---: | ---: | ---: | ---: |
| Minimal | 18/18 | 10/10 | 6/6 | 18 |
| Starter | 29/29 | 14/14 | 6/6 | 3 |
| Engineering | 32/32 | 14/14 | 6/6 | 0 |
| Full | 32/32 | 14/14 | 6/6 | 0 |

[Local benchmark](../../../../scripts/benchmark-pack.py), three repetitions per size, median elapsed time including CLI startup. At 100 files and 100 records, memory search took 160.4 ms and scanning took 120.0 ms. At 1,000 of each, search took 353.4 ms and scanning took 293.1 ms. The oldest unique-key lesson ranked first. These synthetic observations do not predict real retrieval quality, token usage or production latency.

## Regression evidence by area

On macOS with Python 3.12, `MOCKUP_BROWSER=chrome python3 scripts/check-pack.py` exited 0. All 87 static cases and 274 tests across 18 suites passed without skips, including browser rendering and loopback serving. The preliminary restricted run had one loopback error and skipped the optional browser case. The successful run used local loopback access and installed Chrome. Structural checks were repeated after the final documentation edits.

| Area | Suites and what they exercise |
| --- | --- |
| Distribution | [Pack checks](../../../../scripts/test-check-pack.py) exercise mutations, fresh products, updates, local edits, hooks and adapters |
| Structure and continuity | [Scanner](../../../../scripts/test-scan-repo.py), [memory](../../../../scripts/test-project-memory.py), [retrieval](../../../../scripts/test-hindsight-enhancements.py) and [context](../../../../scripts/test-context-flow.py) cover impact, branch isolation, conflict and resume |
| Delivery | [Work graph](../../../../scripts/test-work-graph.py), [gates](../../../../scripts/test-delivery-gates.py), [loop](../../../../scripts/test-delivery-loop.py) and [records](../../../../scripts/test-records-loop.py) exercise claims, state changes, blockers and closeout |
| Acceptance | [Guard](../../../../scripts/test-acceptance-guard.py), [negative controls](../../../../scripts/test-gate-selftest.py), [strict tier](../../../../scripts/test-tier-l.py) and [CRM cases](../../../../scripts/test-crm-pilot-enhancements.py) exercise weakened checks, trace gaps and conditional skips |
| Operator experience | [Doctor](../../../../scripts/test-doctor.py), [dashboard](../../../../scripts/test-command-center.py), [mockup checks](../../../../scripts/test-check-mockups.py) and [preview flow](../../../../scripts/test-mockup-flow.py) exercise recovery, local serving, rendering and drift |

## Explorer checks

Chrome ran offline against the local HTML file. All 85 detail views resolved their local links (220 distinct paths). The architecture walkthrough, keyboard stage selection, preset sizes, workflow filter, search, empty state, reset and linked-skill navigation were exercised. Widths from 320 to 1,440 pixels were checked for horizontal page overflow. This is a functional smoke test, with no claim of full accessibility conformance.

## Interpretation limits

This review did not invoke paid model runners, publish artifacts, exercise production accounts or deploy a product. No new cross-client or cross-OS claims follow from these local probes. See the [prior client pilot](../../../reference/pilot-results.md) for separately recorded observations and the [supervised pilot](../../../reference/pilot.md) for remaining rollout criteria. Host permission enforcement, independent human judgment and delivered application quality need direct observation.
