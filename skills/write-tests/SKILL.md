---
name: write-tests
description: >
  Add unit or regression tests at public seams using this repo's runner and
  independent expected values. Use when asked for tests, coverage, or a
  red-green loop.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "40-build"
---

# Write tests

Match **this** repository. Do not introduce a new test framework or folder layout.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Test strategy / what not to automate | `write-test-strategy` |
| Scripted case list | `write-test-plan` |
| Find why a test is red | `debug` |
| Behavior-preserving cleanup | `refactor-safely` |

Red-green rule: for every bug fix and new behavior, write one failing test at a confirmed seam first, run it, and capture the **RED failure output** before writing only enough code to pass (**GREEN**). Do not write a bulk suite then implement. (If writing a characterization test for existing legacy behavior, record `RED n/a — characterization test` explicitly.)

## Required inputs

- The change or behavior to pin
- Applicable requirement / defect ids and source revisions, or a named shaped-work acceptance check for a small change
- `AGENTS.md` **Test** command, or a runner from the manifest / existing tests

If you cannot find a runner or any existing test, say so. Ask before generating a new harness.

### Brownfield / zero-test bootstrap

When an existing codebase has **no test runner or zero tests yet**, do not deadlock and do not silently invent a test stack:
1. Recommend the standard runner for the detected stack (use a Top-3 pros/cons comparison only when multiple runners compete) and confirm in one plain-English question.
2. Once confirmed, wire the smallest working harness plus **one characterization test** pinning current observable behavior (`RED n/a — characterization test`), run it, and record the observed **Test** command in `AGENTS.md` and `context/definition-of-done.md`.
3. Proceed with normal RED-before-GREEN tests for the new change or bug fix.

## Human decisions (do not invent)

- Creating a new harness when none exists

## Procedure

For critical predicates, include a positive interior value, both boundaries and outside values. Vary exclusions independently. In a disposable copy deliberately break the predicate (for example, endpoints only), prove the test fails for the expected reason and passes on the original. Report unexecuted checks. Cite each applicable R-, SC- and TC- ID next to its real assertion. For portable I/O specify encoding, newline ownership and byte expectations. Exercise translating and non-translating streams, or explicitly constrain the caller contract.

Use [project memory](../project-memory/SKILL.md) to retrieve the work ID and acceptance or defect references. Capture the test files and link native test case IDs to those references. Use the helper's test wrapper when permitted to bind each executed check to the checkout it tested.

1. Read `AGENTS.md` Test command. Open 2–3 existing tests nearest the change. Copy naming, location, fixtures.
2. Name the **seam** (public boundary a caller already uses) in one line. Prefer an existing seam.
3. Smallest set that would have failed before the change: happy, edge, error if the change handles failure.
4. Do not add tautologies, private-method tests, source-text grep tests (`readFileSync`/`open` + `toContain` without executing app code), or “does not throw” only. Never satisfy behavioral Must requirements (`R-AUTH-*`, `R-UX-*`, `SC-*`) solely with static file-content checks (`work_graph.py coverage` flags static-only test files). Expected values are independent literals or spec examples. Mock only external I/O boundaries, never internal helpers or the standard library; mocking 3+ dependencies in one unit test is a red flag that the seam is wrong or the unit is doing too much. Skip unit tests for trivial getters/setters, pure pass-through wrappers, and static config objects. Reject **vacuously true** runs: confirm the runner actually executed >0 real test cases/assertions (not an empty filter, zero-match glob, or conditional `describe.skip` hiding an entire integration suite).
5. Put tests next to existing ones of the same kind. Run the focused file **before** the fix/feature to record RED failure proof, then after to prove GREEN, then run repo **Test** if known. Keep output. When the first behavioral integration or acceptance test lands and `AGENTS.md` still lists `Guarded acceptance tests: (none)`, offer in one line to configure the test glob so `acceptance_guard.py` protects future edits.
6. **Put the requirement id in the test name or tag** (for example `it("[R-16] rejects a split that does not sum to the total")`, `def test_r16_split_must_sum()`, or `@pytest.mark.req("SC-03")`). Test-case ids of your own (`TC-xx`) may sit next to it but never replace it: `work_graph.py coverage` scans test files for R-/SC- ids, and a test that names only `TC-xx` counts as untested. Record each behavior/test's source as artifact path + requirement/defect id and revision, or the named shaped-work acceptance check. List uncovered applicable Must items as gaps; do not invent ids. Test authorship needs `implementer`; a `verifier` runs existing tests and writes reports only.

### Pending-test recipes per runner (for skeleton tasks)

When writing acceptance skeletons before implementation, mark unimplemented tests with one of the runner markers recognized by `acceptance_guard.py` (never delete assertions later — only remove the pending marker once implemented; inspect remaining pending items with `acceptance_guard.py pending-summary`):

- **pytest:** `@pytest.mark.xfail(strict=True, reason="TASK-...")` or `@pytest.mark.skip(reason="TASK-...")`
- **unittest:** `@unittest.skip("TASK-...")`
- **Playwright:** `test("[R-...] ...", { tag: "@pending" }, async () => { test.fail(); ... })`
- **Vitest / Jest:** `it.skip("[R-...] ...", ...)` or `test.skip(...)`
- **Go:** `t.Skip("TASK-...")`
- **Rust:** `#[ignore = "TASK-..."]`
- **Kotlin / Kotest:** `Pending` or `NamedTag("pending")`
- **Swift (XCTest / Swift Testing):** `try XCTSkip("TASK-...")` or `.disabled("TASK-...")`
- **Dart / Flutter:** `skip: "TASK-..."` (or `skip: true`)
- **Elixir ExUnit:** `@tag :skip` or `@tag skip: "TASK-..."`
- **C++ GoogleTest / ScalaTest:** `GTEST_SKIP() << "TASK-...";` or `ignore("...")`

### Anti-rationalization guard

| Excuse to reject | Required discipline |
| --- | --- |
| *"This change is too small to test first."* | Small changes still regress. One focused RED test takes seconds. |
| *"I already know the test would fail before my fix."* | Run it and capture the actual RED error line — untested assertions often pass vacuously. |
| *"Mocking the internal helper is faster."* | Mock only external I/O boundaries; 3+ mocks signals a bad seam. |
| *"The runner exited 0, so tests passed."* | Verify `>0` real cases ran; a 0-test filter match is unverified. |

## Output

- Path: test files next to existing tests (and optional `docs/testing/test-world.md` for shared deterministic fixtures/personas)
- Template: [references/tests-report.md](references/tests-report.md) (and [references/test-world-template.md](references/test-world-template.md) for `docs/testing/test-world.md`)

## Quality bar

- [ ] Seam named
- [ ] Runner is this repo’s
- [ ] Command output recorded including RED-before-GREEN failure proof (or explicit `n/a` reason for characterization tests)
- [ ] No new framework
- [ ] Tests trace to the named requirement, defect, or shaped-work acceptance; coverage gaps are explicit
- [ ] Each test that proves a requirement names its R-/SC- id, and `work_graph.py coverage` lists it under `tested_in`

## Done

Fill the report. Do not commit unless asked.
