---
name: write-test-plan
description: >
  Write test cases from requirements and contracts with data and expected
  results. Use when asked for a test plan or QA cases. Do not write product
  code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.3.0"
  stage: "50-verify"
---

# Write test plan

Turn the contract into **cases**. This is not strategy (`write-test-strategy`), not UAT (`plan-uat`), and not `write-tests`.

Do not invent requirements.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Layers / will-not-automate | `write-test-strategy` first if missing |
| Business sign-off scripts | `plan-uat` |
| Code tests in the repo | `write-tests` |
| Time-boxed exploration | `charter-exploratory` |

## Required inputs

- Requirements path and/or contracts
- Test strategy if it exists (honor will-not-automate)

If there is no spec, **stop**.

## Human decisions (do not invent)

- Environment not in `context/environments.md`
- Cases that contradict will-not-automate (must be explicit)

## Procedure

Carry an assumptions register across handoffs. Separate sourced facts from proposals, including transport, response codes, runtimes and test commands. Label unverified commands proposed. For each unresolved choice affecting observable behavior, record the D-* ID, owner if known, impact and required answer. Declare the IDs in `x-sdlc-assumptions` on the scoped document. Block dependent implementation until resolution and refresh the register on approval.

For critical predicates, include a positive interior value, both boundaries and outside values. Vary exclusions independently. In a disposable copy deliberately break the predicate (for example, endpoints only), prove the test fails for the expected reason and passes on the original. Report unexecuted checks. Cite each applicable R-, SC- and TC- ID next to its real assertion. For portable I/O specify encoding, newline ownership and byte expectations. Exercise translating and non-translating streams, or explicitly constrain the caller contract.

Use area-qualified `TC-` IDs and trace each case to a declared requirement or scenario. Confirm fixtures, expected observations, negative paths and the command that can prove them.

1. Read `AGENTS.md` if present. Read strategy, requirements, contracts.
2. Find the home: `docs/qa/plan-<slug>.md`.
3. Open [references/test-plan-template.md](references/test-plan-template.md). Copy every heading. Write `n/a` when unused.
4. Each case: id, traces to requirement or contract or defect, data (synthetic), expected, layer. When the repo has both an in-memory store and a real database, mark persistence-sensitive cases to execute against both backends; for authenticated/multi-tenant UIs, include cases covering disabled/null optional auth providers and a non-default tenant.
5. Include at least one deny/error case when the spec has those journeys.
6. Do not list cases the strategy said will not be automated unless marked `manual`.

## Output

- Path: `docs/qa/plan-<slug>.md`
- Template: `references/test-plan-template.md`

## Quality bar

- [ ] Every case traces to a requirement, contract, or defect id
- [ ] Data is synthetic
- [ ] Will-not-automate from strategy is respected or explicitly overridden
- [ ] Unused headings are `n/a`

## Done

1. Path
2. Case count
3. Next skill: `write-tests`, `charter-exploratory`, `plan-uat`
