# idea-to-production

Take a brand-new product from a one-sentence idea to a verified, human-approved production release.

## When to use

Starting a new project, MVP, or greenfield product from scratch (from an idea in chat or an empty Git repository).

## When not to use

Adopting this pack in an existing complex codebase — use `onboard-repo` first. Implementing one small change in an already running repo — use `deliver-slice`.

## Inputs

- A one-sentence idea or problem statement
- A clean product Git repository (created before scaffolding; optional during `shape-idea`)
- Installed `.agents/skills/` and `context/` templates

## Outputs

- Idea brief (plus `docs/discover/vision.md` for multi-PRD enterprise products) and certified `context/*.md` + `context/resources.yaml`
- PRD (plus adaptive Tier M/L artifacts: `requirements`, `architecture`, `DESIGN.md`, `docs/data/logical-model.md`, `docs/security/threat-model.md`, `design`, `contracts`, `docs/engineering/dev-guidelines.md`, and `dev-tasks`)
- Runnable scaffold, tested slices, Ready-to-merge evidence
- Minimal CI/CD & release path, rollback plan, release notes, and human-approved release

## Adaptive project depth (recommend once — never bury small builds)

Infer the right depth from the user's scope and confirm in one plain-English line during Step 1–2:

| Tier | Best for | Recommended artifact chain | Smallest preset with every skill |
| --- | --- | --- | --- |
| **Tier S — Solo / Quick MVP** | Single-purpose CLI, script, or tiny MVP | `shape-idea` → `setup-context` → `write-prd` → `write-design-system` *(if UI)* → `start-project` → `shape-work` → `deliver-slice` → `setup-ci-cd` → `plan-rollback` | `minimal` (`starter` when the product has a UI) |
| **Tier M — Full-Stack App** | Frontend + backend + API + database | Discovery, PRD, requirements, architecture, nonfunctional requirements, design, test strategy and test plan, then release notes and rollback. Add profile-specific roles such as UI spec, design system, data model, contract and requested prototype. Plan per-task slices with `write-dev-tasks`. | `starter` for the base roles. Check additional needs before work |
| **Tier L — Complex / Regulated Enterprise** | Multi-service, multi-PRD, external integrations, compliance | Extend Tier M with strict traceability, runbook, monitoring and post-release follow-up. The full bundle can include `docs/discover/vision.md`, `write-architecture`, living `docs/security/threat-model.md`, `write-nfr` (Web/API perf budgets), integration contracts, `classify-data`, ADRs, `write-test-plan`, observability, and runbooks. Enforced traceability (`- **Delivery tier:** L` in `context/definition-of-done.md`): PRD `TS-`/`AC-` → feature requirements tracing every `AC-` → tasks with test cases → tests; every coverage-checklist row filled; a QA task per feature and a gate task per phase; task docs written only for the next feature or phase; `work_graph.py index --doc docs/index.md` keeps PRD and feature totals generated; closeout runs strict | `full` |

If the chosen tier needs a skill that the installed preset leaves out, say so before starting and offer the preset upgrade described in `AGENTS.md`; never improvise the missing skill.

Before each stage, run `work_graph.py artifacts --compact`. Its calculated roles govern applicability. For example, one design may cover `x-sdlc-artifacts: [architecture, nfr, design]` when all required sections are present. Check release roles with `--release`. Use `.agents/skills/project-memory/references/artifacts.md` for applicable roles, human review and exceptions. Resolve missing capabilities before starting work. The artifact report governs the sequence on restart.

## Steps

1. Skill: `shape-idea`
   Agent profile: `shaper`
   Stop if: the user has not accepted the smallest useful outcome or a blocking unknown needs discovery first
2. Skill: `setup-context` (then seed `docs/wiki/` as `Planned` via `project-wiki` and refresh `.agents/cache/command-center.html` via `command-center`)
   Agent profile: `planner`
   Stop if: governance mode (`solo-small-team` vs `enterprise-multi-role`), decision owners, or environment policy are still unassigned
3. Skill: `write-prd` (skip only for a tiny single-behavior tool that goes straight to `shape-work`)
   Agent profile: `shaper`
   Stop if: problem or yes/no success checks are invented
4. **Human gate:** Owner / product manager confirms the PRD problem, non-goals, and success checks for this revision per `context/decision-rights.md`. On approval, set the approved artifacts' frontmatter `status: stable`, add a `verified` entry with `by`, `at`, the exact `approval_digests` value from `work_graph.py validate --compact` as `revision`, and the approval reference as `evidence`, and add the row to the decision-rights approval home in the same change. An approval that leaves the artifact `draft` is not recorded.
5. Skill: `write-requirements` (optional for Tier S, required for Tier M/L)
   Agent profile: `shaper`
   Stop if: PRD approval is missing or Must vs Should is invented
6. Skill: `design-interface` for UI work. As planner start the `write-ui-spec` inventory and record any requested prototype before rendering. Then use `write-design-system` (when the product has a web/mobile/desktop UI — produces `DESIGN.md` / `docs/ui/design-system.md` with tokens, primitives, and low-fi wireframes; skip for headless APIs/CLIs)
   Agent profile: `planner`
   Stop if: aesthetic direction or component library was invented without human confirmation
7. Skill: `create-mockup` (optional when the product has a UI and the owner wants clickable HTML mockups in `docs/mockups/` — ask whether to build a Design Guide mockup with 2–3 sample screens or a Full-App clickable mockup before coding)
   Agent profile: `planner`
   Stop if: mockup scope was guessed without asking the owner
   For shared previews, an implementer generates the offline shell only. Hand off to `verify-mockup` (verifier) and `review-mockup` (reviewer). The owner selects the direction before expansion and approves the verified revision before implementation. Stop on missing evidence.
   For UI work also complete `write-ui-spec` for the screen inventory, navigation, view states, accessibility and bindings before handoff.
8. Skill: `write-data-model` (when the product persists domain entities — produces `docs/data/logical-model.md` with ERD, tenancy, state machines, indexes, and caching; skip for stateless tools)
   Agent profile: `planner`
   Stop if: multi-tenancy or owning datastore is undecided
9. Skill: `write-design` (plus `write-architecture`, `record-decision`, integration contracts + `docs/contracts/error-codes.md`, living `docs/security/threat-model.md` + `docs/security/audits/`, `docs/testing/test-world.md`, and `write-nfr` / `docs/testing/perf-baseline.md` for Tier M/L; optional for a single-slice Tier S MVP)
   Agent profile: `planner`
   Stop if: product why is still open
10. **Human gate:** Owner / architect approves the approach, visual/data direction, and stack choice per `context/decision-rights.md`. Flip each approved artifact (requirements, `DESIGN.md`, logical model, design) to `status: stable` with a `verified` entry and an approval-home row, as in step 4.
   Complete the applicable test strategy and test plan. Link each test case to a requirement or scenario.
11. Skill: `start-project` (also offers `docs/engineering/dev-guidelines.md` for Tier M/L repos)
    Agent profile: `implementer`
    Stop if: the user has not chosen the stack
12. Skill: `write-dev-tasks` (use `shape-work` instead when there is only one slice; follow skeleton → contract → implement → QA sequence, set `x-sdlc-qa-required` + gate task and optional `x-sdlc-phase` for multi-phase releases, and record blocking `D-*` decisions)
    Agent profile: `planner`
    Stop if: tasks lack yes/no acceptance checks or fail Definition of Ready
13. Skill: `implement-change` (repeat per slice with `write-tests`, `verify-ui` if UI, `review-change`, `ready-to-merge`, and automatic `project-wiki` capability sync flipping `Planned` → `Beta / Flagged` → `Live` — or follow `deliver-slice`). Every slice ends with `doctor.py closeout` printing `clean`; new screens or rules found mid-build go back through `shape-work`'s baseline-delta check.
    Agent profile: `implementer`
    Stop if: checks are claimed passing without command output
14. Skill: `ready-to-merge`
    Agent profile: `verifier`
    Note: a release-readiness document that says "ready" must link this verdict for the same revision
    Stop if: any required check is failed, unknown, or not run without an authorized waiver, or `work_graph.py coverage` lists Must ids in `must_uncovered` / `must_untested` without a recorded reason
15. Skill: `setup-ci-cd` (when no CI or release path exists yet)
    Agent profile: `implementer`
    Stop if: the user has not chosen a CI provider or deployment target, or if a command would spend money
16. Skill: `plan-rollback` (plus `ship-notes` and `write-runbook` for production services)
    Agent profile: `releaser`
    Stop if: no spoken rollback sentence exists
   Run the release artifact check with `--release --strict` and execute the current regression plan. Repeat verification after release documentation, pipeline or candidate changes.
17. **Human gate:** Named go-live owner signs off on the exact release revision, target environment, Ready evidence, and rollback plan per `context/decision-rights.md`. Record the sign-off in the approval home and flip the release-readiness document to `status: stable` with a `verified` entry.
18. Skill: `cut-release` (includes `project-wiki` Release Sync refreshing persona guides strictly from `Live` capabilities)
    Agent profile: `releaser`
    Stop if: go/no-go is unsigned or production execution belongs to a human

## Failure

Missing stack choice, missing approval, unrun checks, weakened acceptance tests (`acceptance_guard.py`), open `S1`/`S2` bugs, or missing rollback sentence → stop and name the exact blocking gap. **Loop limits:** after 2 failed review/QA rounds or 3 failed fix/validator retries on the same task, mark the task `blocked` and escalate to the owner with root-cause options; require explicit human reopen. Never invent users, SLOs, CI vendors, or approvals to keep moving.

## Done

- [ ] Governance mode and `context/*.md` are certified
- [ ] First slice (or MVP) is implemented, tested, reviewed, and marked Ready with real command output
- [ ] Approved artifacts are `status: stable` with `verified` entries, and every slice closed with `doctor.py closeout` clean
- [ ] CI and release path exist (or marked `n/a` with reason for local-only tools)
- [ ] Rollback can be stated in one spoken sentence and go-live is human-approved for the exact release revision
