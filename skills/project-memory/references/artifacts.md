# Artifact flow and review

Run `python3 .agents/skills/project-memory/scripts/work_graph.py artifacts --compact` from the product root on setup, resume, scope change and before handoff. Read the first blocker and its owner skill. `--strict` exits nonzero for outstanding prerequisites. Add `--release` for the release package. This inventory never grants release permission. Run unfiltered dispatch for the human decision.

## Setup and scope

Use the owner's facts in the frontmatter of `context/definition-of-done.md`. Ask only about consequential unknowns. Keep the existing delivery tier line in the body. For Tier M and L, choose exactly one value per row for `x-sdlc-profile`. Tier S can use a named shaped slice without the full profile for a small single behavior. For a UI, persistent data, hosted service or other specialist needs, record the profile even in S.

| Decision | Allowed values |
| --- | --- |
| Project | new, existing, enhancement |
| Primary interface | cli, api, web, mobile, desktop |
| Storage | stateless, database, external |
| Access | public, authenticated, roles |
| Tenancy | single, multi |
| Integrations | standalone, integrated |
| Sensitive data | ordinary, sensitive |
| Deployment | local, hosted, enterprise |
| Governance | solo, team |

Example for a local tool, subject to owner confirmation:

```yaml
x-sdlc-profile: [new, cli, stateless, public, single, standalone, ordinary, local, solo]
x-sdlc-needs: []
```

Declare additional applicable roles in `x-sdlc-needs` on context or the affected work, including `contract` for a second API interface, `prototype` after owner selection, `process` for handoffs, `decision` for consequential choices, and `migration` for storage changes. Update the profile when scope changes. File extensions can flag new UI and migration needs. They cannot detect all architectural changes.

For a deferred optional artifact, record a list item under `x-sdlc-exceptions` in the definition of done with `role`, `state` (deferred or not applicable), `reason`, `by`, `evidence` and `revisit`. Check the approval home. A newly required role takes precedence over the exception. A blocker can never be cleared by omitting a file or adding a score.

## Produce the smallest complete set

Use the normal templates. Save each artifact in its existing home in docs, context or root DESIGN.md. Use a common `x-sdlc-work` across an initiative. Use `*` only for explicitly shared baselines. Multiple workstreams need explicit scope. Link actual upstream paths in `sources` and pin revisions. No duplicate source of truth.

- Keep discovery in the PRD if desired with `x-sdlc-artifacts: [discovery, prd]`. Document alternatives, supported assumptions, validation method, reasons the idea could fail, and the smallest useful outcome.
- Each requirement needs a goal or acceptance trace and an observable result. Use separate typed PRD and requirements documents. Keep domain rules in one home with BR IDs. Use US, TS, AC, R, SC, TC and TASK identifiers consistently. Qualify by area across modules.
- Architecture, constraints and technical decisions may share a design document. Declare all occupied roles, such as `x-sdlc-artifacts: [architecture, nfr, design]`. Include each template's relevant headings. Examine dependencies, maintenance cost, fallback, compatibility and rollout.
- For UI work record the navigation map, screen inventory, representative layouts and design tokens. Confirm prototype scope with the owner. For a requested shared prototype, declare `x-sdlc-needs: [prototype]` before generation. In the prototype record include `x-sdlc-artifacts` with prototype, `x-sdlc-views` with selected IDs, and `x-sdlc-mockup` with the suite folder. Link the gallery from a Prototype section. Follow the create-mockup suite contract. The owner digest covers the entire local bundle including evidence. Complete the view states and verification in the UI specification before implementation.
- Test strategy and test plan may share a QA document. Define expected outcomes for positive, denied, failure, boundary, state and compatibility cases. A scenario name must resolve. Link TC cases to their requirement or scenario. Include per-task test cases, done criteria, files and verification command. Plan thin end-to-end slices.
- Before release, record `release-notes` in a Release notes section of an approved document with range and environment. Include a spoken rollback sentence and steps. Confirm monitoring and recovery owners for hosted work. Record actual outcome and lessons in a Post-release review section after deployment for Tier L.

For combined files, `x-sdlc-artifacts` replaces the inferred role. Use the role names reported by the command. Use the first applicable skill to repair gaps. If unavailable, stop and identify the missing capability before requesting an upgrade. Re-run the report after each step. Only the authorized human can promote a draft using the digest, signer, date and evidence in [candidate verification](verification.md).

## Independent quality assessment

Compare each material artifact with source evidence, prerequisites and the working application. Label proposed stack, protocols, commands and numeric targets as proposals until confirmed. Check the actual problem, counterexamples, conflicting assumptions and negative paths. Return a specific correction for every failed dimension. Keep the review with the artifact's approval reference.

Score 0 absent, 1 unsupported, 2 partial, 3 supported with minor gaps or 4 fully evidenced. Supply independent ratings as JSON to `artifacts --ratings`. The weights are completeness 20, correctness 20, testability 15, traceability 15, consistency 10, edge_cases 10 and clarity 10. Scores of 90 or more are candidates for review, 80–89 need minor improvements, 65–79 need revision and lower results need rework. These are starting points for calibration. Scores never replace approval, valid evidence, resolved blockers or mandatory checks.

## Candidate proof

Read `proof_targets` for the task. Use `memory.py test` with repeatable `--covers req:docs/requirements/export.md#R-EXP-1` for the exact declared paths and IDs. Provide `--junit .agents/cache/<unique-run>.xml` when the command generates a fresh report there. The path must be absent before the command. Include IDs in executable test names. The helper requires a passing named case for each claimed ID and rejects failed or empty reports.

For a runner without JUnit or a walkthrough, use `--evidence` pointing to the actual reviewed output mapping the command, steps, observed results and named IDs. Add `--covers journey:primary`, `--covers journey:ui` where applicable, and `--covers release:regression` after executing the candidate regression plan. Use separate case IDs for separate runs. Confirm each mapping independently. The helper cannot authenticate external reports or certify that an assertion exercises the intended behavior.

After new results capture a fresh scoped Ready verdict. Check the exact candidate, environment, outstanding findings, exceptions, rollback and authorization. Failed, unrelated and stale tests cannot substitute for the required mapping. A passing coverage scan on its own only establishes trace information.
