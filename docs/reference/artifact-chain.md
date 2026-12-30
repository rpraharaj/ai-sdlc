# Artifact chain

The [installed artifact policy](../../skills/project-memory/references/artifacts.md) explains how to select required work, record optional scope and collect evidence. [The resolver](../../skills/project-memory/scripts/artifacts.py) computes that plan on each invocation. The diagram below describes a typical initiative. Use a project profile to determine applicability.

Run `work_graph.py artifacts --compact` in the product repo. Compare `rows`, `blockers`, `missing_skills`, `proof_targets` and `verification` before resuming. The same plan informs dispatch, next, claims, task packets, closeout, resume and Command Center. The [reference example](../../evals/fixtures/reference/docs/prd/export.md) and [executable checks](../../scripts/test-artifact-flow.py) cover the sequence in a disposable repository.

| Scope | Expected behavior |
| --- | --- |
| Small change | Keep existing quick-change boundaries. Use a named shaped slice for simple Tier S behavior. |
| Tier M | Require discovery, PRD, requirements, architecture, non-functional targets, design and QA planning. Verify the user journey and release package. |
| Tier L | Add feature QA and phase gates, monitoring, runbook, strict traceability and a post-release follow-up. |
| Changed scope | Update the profile or additional needs. Re-evaluate dependent artifacts, approval digests and task proof before continuing. |

For UI work use the [visual workflow](mockup-quality.md) to map the primary journey before drawing and track every requested view through verification, independent review, owner acceptance and production comparison.

Use a separate product repo for new work. Resolve missing skills through an installation upgrade. A role can share a file with other roles when each required section remains meaningful. Human review covers suitability, trade-offs and accuracy.

```text
Opportunity  →  PRD  →  Requirements + Process map
                         ↓
              Architecture (if shape changes) + ADRs
                         ↓
                    Design  →  Contracts + NFRs
                         ↓
                   Dev tasks  →  Shaped slice
                         ↓
              Implementation + Tests + UI verify
                         ↓
           Review  →  Ready-to-merge  →  Release notes
                         ↓
              Runbook / observability / RAID / status
```

## Traceability

| From | Must name |
| --- | --- |
| Must requirement | a PRD goal |
| Test case | a requirement or defect id, or a named shaped-work acceptance check for a small change |
| Dev task | a design slice (or a shaped-work id) |
| Status line | a cited milestone/RAID id, git revision, CI run, or named artifact |
| ADR | the decision the architecture/design left open |

References use artifact path + local id and source revision so `R-1` in two initiatives cannot collide. For initiatives, design reads applicable Must requirements and maps them to slices/contracts/verification; tasks preserve these references and test reports record coverage gaps. A small clear change may use a named shaped-work acceptance check instead of inventing a PRD.

Before dependent work, verify approval evidence from the home named by `context/decision-rights.md`. Changed scope, contracts, code, or release targets require affected downstream checks and approval again.

Use [project memory](../../skills/project-memory/SKILL.md) to resolve these links against the current checkout. Existing artifacts and check reports keep their own homes. A shared work reference connects decisions, requirements, docs, changes, and tests across sessions.

## One home per artifact type

Default paths in a **consuming** repo. If that repo already has a home (`docs/product/`, `docs/specs/`, …), use the existing home. Do not invent a second folder.

| Artifact | Default path | Produced by | Consumed by |
| --- | --- | --- | --- |
| Idea brief (optional starting point) | Conversation, or `docs/discover/<slug>-idea.md` when saved | `shape-idea` | Discover evidence, `write-prd`, or `shape-work` |
| Baseline evaluation (brownfield) | `docs/architecture/baseline-evaluation.md` | `onboard-codebase` | `setup-context`, `write-architecture`, `shape-work` |
| Certified program context & resources | `context/*.md`, `context/resources.yaml`, `AGENTS.md` | `setup-context` | Every downstream skill |
| OKF bundle index (optional) | `docs/index.md` | `setup-context` | All agents & humans |
| Living Project Wiki & Business Rules | `docs/wiki/index.md`, `docs/wiki/capabilities/<slug>.md`, `docs/wiki/personas/*.md` | `project-wiki` (auto-synced across lifecycle) | All personas, `command-center`, `implement-change`, `ready-to-merge` |
| Product vision (multi-PRD, optional) | `docs/discover/vision.md` | `write-opportunity` | `write-prd`, `prioritize-backlog` |
| Visual design system & wireframes | `DESIGN.md` or `docs/ui/design-system.md` | `write-design-system` | `create-mockup`, `write-ui-spec`, `implement-change`, `verify-ui` |
| Interactive HTML mockups | `docs/mockups/index.html`, `docs/mockups/tokens.css`, `docs/mockups/screens/*.html`, `docs/mockups/components/*.html` | `create-mockup` | `write-ui-spec`, `implement-change`, `verify-ui` |
| Living logical data model | `docs/data/logical-model.md` | `write-data-model` | `write-prd`, `write-requirements`, `write-design`, `write-integration-contract`, `data-change` |
| Living threat model | `docs/security/threat-model.md` | `security-pass` | `write-architecture`, `write-design`, `ready-to-merge` |
| Engineering & web dev guidelines | `docs/engineering/dev-guidelines.md` | `start-project` | `implement-change`, `write-tests`, `review-change` |
| Opportunity brief | `docs/discover/YYYY-MM-DD-<slug>.md` | `write-opportunity` | `write-prd` |
| Discovery synthesis | `docs/discover/YYYY-MM-DD-<slug>-synthesis.md` | `synthesize-discovery` | `write-prd`, `prioritize-backlog` |
| Backlog rank | `docs/discover/backlog-YYYY-MM-DD.md` | `prioritize-backlog` | `write-prd`, `write-dev-tasks` |
| Experiment | `docs/discover/experiment-YYYY-MM-DD-<slug>.md` | `design-experiment` | `spec-analytics`, `shape-work` |
| Analytics spec | `docs/analytics/<slug>.md` | `spec-analytics` | `implement-change`, `classify-data` |
| PRD | `docs/prd/YYYY-MM-DD-<slug>.md` | `write-prd` | requirements, design, tasks |
| Requirements | `docs/requirements/YYYY-MM-DD-<slug>.md` | `write-requirements` | design, tests, UAT |
| Process map | `docs/process/<slug>.md` | `map-process` | architecture, UAT, change |
| Architecture | `docs/architecture/<area>.md` | `write-architecture` | design, NFR, contracts |
| Design | `docs/design/YYYY-MM-DD-<slug>.md` | `write-design` | tasks, implement, contracts |
| ADR | `docs/adr/NNNN-<slug>.md` | `record-decision` | design, implement |
| NFR spec | `docs/nfr/<slug>.md` | `write-nfr` | design, test strategy, DevOps |
| Integration contract | `docs/contracts/<slug>.md` | `write-integration-contract` | UI, backend, QA |
| Architecture review | `docs/architecture/<area>-review.md` | `review-architecture` | architecture revision |
| Spike | `docs/spikes/YYYY-MM-DD-<slug>.md` | `write-spike` | `record-decision` |
| Data classification | `docs/data/classify-<slug>.md` | `classify-data` | `security-pass` |
| UI spec | `docs/ui/<slug>.md` | `write-ui-spec` | implement, `verify-ui` |
| Design handoff | `docs/ui/<slug>-handoff.md` | `map-design-handoff` | `write-ui-spec`, implement |
| API examples | `docs/contracts/<slug>-examples.md` | `write-api-examples` | `write-tests` |
| Migration plan | `docs/data/migration-<slug>.md` | `plan-data-migration` | `data-change` |
| Dev tasks | `docs/tasks/<slug>.md` | `write-dev-tasks` | `shape-work`, implement |
| Shaped slice | in the conversation or `docs/tasks/<slug>-slice.md` | `shape-work` | implement |
| Test strategy | `docs/qa/strategy-<slug>.md` | `write-test-strategy` | test plan, UAT |
| Test plan | `docs/qa/plan-<slug>.md` | `write-test-plan` | write-tests, UAT |
| Exploratory charters | `docs/qa/charter-<slug>.md` | `charter-exploratory` | `triage-defect` |
| Defect triage | `docs/qa/defect-<id>.md` when blast-radius analysis is needed; otherwise the project-memory `issue` record (repro, expected, actual) is the defect's only home | `triage-defect` | `debug` |
| A11y pass | `docs/qa/a11y-<slug>.md` | `a11y-pass` | `ready-to-merge` |
| Regression pack | `docs/qa/regression-<slug>.md` | `build-regression-pack` | release |
| UAT pack | `docs/qa/uat-<slug>.md` | `plan-uat` | BA, QA, PM |
| Ready-to-merge record | PR body or `docs/qa/rtm-<id>.md` | `ready-to-merge` | release |
| Release notes | repo’s existing notes path | `ship-notes` | comms, support |
| Runbook | `docs/runbooks/<name>.md` | `write-runbook` | incident, release |
| Pipeline review | `docs/ops/pipeline-review-YYYY-MM-DD.md` | `review-pipeline` | `fix-ci` |
| Minimal CI/CD & release plan | `docs/ops/YYYY-MM-DD-ci-cd-plan.md` + CI config + `context/environments.md` | `setup-ci-cd` | `review-pipeline`, `plan-rollback`, `cut-release` |
| Environment diff | `docs/ops/env-diff-YYYY-MM-DD.md` | `diff-environments` | DevOps |
| Observability spec | `docs/ops/observability-<slug>.md` | `spec-observability` | runbook |
| Rollback plan | `docs/ops/rollback-<slug>.md` | `plan-rollback` | `cut-release` |
| RAID | `docs/govern/raid.md` | `update-raid` | status, change |
| Status | `docs/govern/status-YYYY-MM-DD.md` | `write-status` | steerco |
| Change assessment | `docs/govern/change-YYYY-MM-DD-<slug>.md` | `assess-change` | decision-rights owner |
| Increment plan | `docs/govern/increment-YYYY-MM-DD.md` | `plan-increment` | `deliver-slice` |
| Blocker triage | `docs/govern/blockers-YYYY-MM-DD.md` | `triage-blockers` | `update-raid` |
| Steerco pack | `docs/govern/steerco-YYYY-MM-DD.md` | `draft-steerco` | program manager |
| Dependency map | `docs/govern/dependencies.md` | `map-dependencies` | contracts, RAID |
| Handoff | `docs/handoffs/YYYY-MM-DD-<slug>.md` | `handoff` | next human or session |

Operational skills that do **not** add a new program-artifact type (they change code, run a check, or write a session report): `explore-codebase`, `explain-code`, `implement-change`, `write-tests`, `debug`, `refactor-safely`, `data-change`, `start-project`, `write-docs`, `commit`, `open-pr`, `review-change`, `lean-review`, `engineering-bar`, `security-pass`, `performance`, `production-pass`, `verify-ui`, `cut-release`, `incident-triage`, `fix-ci`, `revert-change`. They still refuse when their required input is missing.

## Tracker vs git

| Lives in git markdown | Lives in the tracker |
| --- | --- |
| Problem, success, requirements, design, contracts, runbooks, RAID narrative, status narrative | Id, owner, date, state, link back to the git path |

Skills that talk to a tracker write **ids and links**. They do not treat the ticket description as the spec if a git artifact exists.
