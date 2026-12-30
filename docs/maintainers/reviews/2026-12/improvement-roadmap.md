# Improvement roadmap · December 2026

[Findings and acceptance checks](findings.md) · [Assessment](assessment.md) · [Maintainer handbook](../../README.md)

See [implementation status and residual risks](implementation.md) for the follow-up. The recommended sequence protects existing applications first. Each row is a separate change that can be reviewed and reverted on its own. Responsibilities follow [governance](../../../reference/governance.md). No release dates, named owners or implementation approvals are assumed.

| Order | Work | Suggested lead | Dependency and exit evidence |
| --- | --- | --- | --- |
| 1 | F01 · Distinguish empty, existing and uncertain repositories | Engineering | Start with failing bootstrap cases. Require read-only results for Dart and late Python, plus regression checks for empty and resumed projects |
| 2 | F02 · Check available profile rules before dispatch | Enablement + engineering | Independent of F01. Exercise navigation on and off, preserved rules and explicit refusal to delegate without an approved envelope |
| 3 | F03 · Make quick-change decisions consistent | Engineering + QA | Decide what owner evidence is required for each risk class. Test expansion, tracked fixes and protected areas |
| 4 | F04, F05, F08 · Align tier guidance, role availability and browser requirements | Enablement | Use the actual resolver and installed contents as the comparison. Retest every preset. Keep browser-free workflows usable |
| 5 | F06 · Add evaluation cases for vulnerable handoffs | QA + architecture | Build on agreed routing and approval behavior. Pair each expected success with a negative control and record the observed outcome |
| 6 | F07 · Pilot the tested handoff with an authorized evidence home | QA + release owner | Agree on the existing evidence home. Verify the exact candidate on a fresh checkout and reject stale results before broader rollout |

## First change in detail

Start in the [work graph tests](../../../../scripts/test-work-graph.py) and [installer regressions](../../../../scripts/test-check-pack.py). Reproduce F01 with fresh installations. Independently test the scanner and recommendation. Verify that the probe leaves tracked files, context and memory untouched. Compare elapsed time and inspected file count on a large tree.

Then evaluate a shared detection helper against a smaller explicit uncertainty fallback. Prefer the smallest change that preserves ignored paths, handles a missing optional scanner and never treats a truncated search as proof of emptiness. Avoid a project-wide scan on every unrelated dispatch. Keep the output format compatible or document a transition for existing clients.

## Release discipline

Capture a failing example first. Change the owning procedure or helper, update the linked contract and skill version where applicable, and rerun source and installed checks. Compare an upgrade on a locally customized product with a fresh install. Revert any change that overwrites team rules, weakens owner gates or accepts stale proof. Pilot client behavior separately from file-level validation.

Defer catalog consolidation, a hosted orchestrator or a new memory store until measurements show a problem that cannot be solved within the existing design. Current evidence supports targeted improvements to routing, visibility and verification.
