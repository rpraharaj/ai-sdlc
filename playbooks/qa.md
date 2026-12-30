# QA

Profile: `verifier`; use `implementer` for `write-tests` authorship, then return to `verifier` to run checks.

| | |
| --- | --- |
| Jobs this week | Strategy, cases, defects, UAT support |
| Run | `write-test-strategy`, `write-test-plan`, `write-tests`, `charter-exploratory`, `triage-defect`, `plan-uat`, `build-regression-pack`, `ready-to-merge` |
| Own | Strategy, plans, defect quality |
| Consume | Requirements, contracts |
| Still decide | Declaring “pass” without a command or a charter log |

## This week

1. `write-test-strategy` before a pile of cases. Will-not-automate is required.
2. `write-test-plan` traces to requirement or defect ids.
3. `plan-uat` with the BA. You do not invent the signer.
4. `triage-defect` names blast radius and likely layer — not blame. Log each defect as a project-memory bug against its task (severity, repro, expected, actual); verify fixes with a `verified` fix record and reopen with `reopens` if it comes back.
5. `build-regression-pack` for the release train.

Pass without output is a fail.

[Check skill availability by preset](README.md#find-the-smallest-preset) before following this card.
