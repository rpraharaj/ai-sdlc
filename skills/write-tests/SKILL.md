---
name: write-tests
description: >
  Add tests for a change using this repository's runner and style, at
  public seams, with independent expected values. Use when the user
  asks for tests or coverage, after an implementation, for a regression
  check, or for a red-green loop.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.5.1"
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

Red-green: one failing test at a confirmed seam, then only enough code to pass. Do not write a bulk suite then implement.

## Required inputs

- The change or behavior to pin
- Applicable requirement / defect ids and source revisions, or a named shaped-work acceptance check for a small change
- `AGENTS.md` **Test** command, or a runner from the manifest / existing tests

If you cannot find a runner or any existing test, say so. Ask before generating a new harness.

## Human decisions (do not invent)

- Creating a new harness when none exists

## Procedure

Use [project memory](../project-memory/SKILL.md) to retrieve the work ID and acceptance or defect references. Capture the test files and link native test case IDs to those references. Use the helper's test wrapper when permitted to bind each executed check to the checkout it tested.

1. Read `AGENTS.md` Test command. Open 2–3 existing tests nearest the change. Copy naming, location, fixtures.
2. Name the **seam** (public boundary a caller already uses) in one line. Prefer an existing seam.
3. Smallest set that would have failed before the change: happy, edge, error if the change handles failure.
4. Do not add tautologies, private-method tests, or “does not throw” only. Expected values are independent literals or spec examples. Mock only external I/O boundaries, never internal helpers or the standard library; mocking 3+ dependencies in one unit test is a red flag that the seam is wrong or the unit is doing too much. Skip unit tests for trivial getters/setters, pure pass-through wrappers, and static config objects. Reject **vacuously true** runs: confirm the runner actually executed >0 real test cases/assertions (not an empty filter or zero-match glob).
5. Put tests next to existing ones of the same kind. Run the focused file, then repo **Test** if known. Keep output.
6. Record each behavior/test's source as artifact path + requirement/defect id and revision, or the named shaped-work acceptance check. List uncovered applicable Must items as gaps; do not invent ids. Test authorship needs `implementer`; a `verifier` runs existing tests and writes reports only.

## Output

- Path: test files next to existing tests
- Template: [references/tests-report.md](references/tests-report.md)

## Quality bar

- [ ] Seam named
- [ ] Runner is this repo’s
- [ ] Command output recorded (or unverified)
- [ ] No new framework
- [ ] Tests trace to the named requirement, defect, or shaped-work acceptance; coverage gaps are explicit

## Done

Fill the report. Do not commit unless asked.
