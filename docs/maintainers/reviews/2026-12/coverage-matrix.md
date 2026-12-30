# Skill and component coverage · December 2026

[Assessment](assessment.md) · [Findings](findings.md) · [Search the inventory](../../explorer.html)

**Baseline before implementation.** The counts below preserve the original review. See the [follow-up](implementation.md) for changes and the offline explorer for updated direct case counts.

Each row links the procedure at its source. The last column is a proposed challenge for review, not a claim that a model passed it. The linked procedure owns the complete prerequisites, human choices, output locations and quality checks. The [component map](../../component-map.md) covers shared helpers, context and actor boundaries.

## How to read the counts

- **First** is the smallest containing preset computed from [payload policy](../../../../scripts/pack_files.py). A skipped or locally replaced skill can differ.
- **Profile** comes from the first named actor following an explicit skill step across [workflows](../../../../workflows/README.md). A dash means no such assignment. Optional alternatives and host permissions require reading the actual step.
- **S / T / B** counts direct matches to skill in [static](../../../../evals/cases.json), expected_skill in [trigger](../../../../evals/live/trigger-cases.json) and skill in [behavioral](../../../../evals/live/behavioral-cases.json) cases. This excludes acceptable alternatives, file-only cases, continuity, visual cases, indirect coverage and Python tests.
- All 85 procedures have input, decision, output, quality and completion sections. The [catalog](../../../reference/catalog.md) mentions all 85. Direct case counts cover 46, 30 and 11 distinct skills respectively, with overlap. **37** have no direct case across those three files.
- The 85 skill directories contain 123 additional files. They comprise 105 references, 14 Python files, one browser inspection script and three assets. Of 73 reference files ending in `-template.md`, 62 start with frontmatter. All 62 have type, title, description, status, tags and verified fields. This checks field presence only. The remaining 11 include reply formats, instructions and a memory record example. Inspect the intended destination before applying the [durable document standard](../../../reference/document-standard.md).

## Workflow reach

A literal backticked skill name anywhere in a workflow counts as a mention. Explicit numbered skill steps are a narrower measure. The counts include conditional steps and do not imply mandatory execution. Across the workflows 52 skills are mentioned, 42 have a primary profile on a labeled step.

| Workflow | Explicit skill steps in order | Human gates labeled |
| --- | --- | ---: |
| [deliver-slice](../../../../workflows/deliver-slice.md) | shape-work → create-mockup → implement-change → write-tests → verify-ui → a11y-pass → review-change → ready-to-merge → pack-doctor | 1 |
| [design-initiative](../../../../workflows/design-initiative.md) | write-architecture → write-nfr → write-design → record-decision → write-integration-contract → review-architecture → review-change → write-dev-tasks | 1 |
| [idea-to-production](../../../../workflows/idea-to-production.md) | shape-idea → setup-context → write-prd → write-requirements → design-interface → create-mockup → write-data-model → write-design → start-project → write-dev-tasks → implement-change → ready-to-merge → setup-ci-cd → plan-rollback → cut-release | 3 |
| [incident](../../../../workflows/incident.md) | incident-triage → write-runbook → plan-rollback → handoff → write-postmortem | 1 |
| [onboard-repo](../../../../workflows/onboard-repo.md) | onboard-codebase → setup-context → project-memory → ready-to-merge | 2 |
| [release-train](../../../../workflows/release-train.md) | ship-notes → write-runbook → spec-observability → plan-rollback → ready-to-merge → build-regression-pack → cut-release | 1 |
| [shape-initiative](../../../../workflows/shape-initiative.md) | write-opportunity → synthesize-discovery → write-prd → write-requirements → map-process | 2 |
| [weekly-program](../../../../workflows/weekly-program.md) | update-raid → triage-blockers → write-status → draft-steerco | 1 |

## Workflow review

| Workflow | Control worth preserving | Boundary case to test |
| --- | --- | --- |
| Idea to production | Owner decisions on problem, design and release | Freshly installed templates, uncertain repository state and Tier M combined artifacts (F01, F04) |
| Onboard repo | Baseline review precedes certification | A scanner finds a service missed by bootstrap detection. The explorer can report but must hand off persistence |
| Shape initiative | Exact PRD approval precedes requirements | Owner changes the PRD after prioritization. Require renewed baseline review |
| Design initiative | Separate architecture and design review before tasks | Existing architecture is reused. Verify any applicable architecture role still has valid evidence |
| Deliver slice | Two-stage review, scoped readiness and closeout | A quick edit qualifies for a shorter path but the workflow still names a reviewer gate (F03) |
| Release train | Regression execution and refreshed verdict on the release candidate | A squash changes the commit or a second clone lacks local evidence (F07) |
| Incident | Incident commander selects mitigation and the hotfix returns through slice review | A response crosses shifts while production access remains human-only |
| Weekly program | Every progress claim needs a source and a person sets the status | Missing RAID or an unknown owner cannot become an invented green report |

## Role cards and preset availability

These are distinct backticked skill names on each card that are absent from the preset. Some are optional or alternatives. A nonzero count is a navigation consideration, not a broken workflow.

| Role card | Minimal | Starter | Engineering | Full |
| --- | ---: | ---: | ---: | ---: |
| [backend-developer](../../../../playbooks/backend-developer.md) | 5 | 2 | 2 | 0 |
| [business-analyst](../../../../playbooks/business-analyst.md) | 4 | 3 | 3 | 0 |
| [devops](../../../../playbooks/devops.md) | 6 | 3 | 1 | 0 |
| [product-manager](../../../../playbooks/product-manager.md) | 5 | 4 | 4 | 0 |
| [program-manager](../../../../playbooks/program-manager.md) | 5 | 5 | 5 | 0 |
| [project-manager](../../../../playbooks/project-manager.md) | 5 | 4 | 4 | 0 |
| [qa](../../../../playbooks/qa.md) | 6 | 2 | 2 | 0 |
| [solution-architect](../../../../playbooks/solution-architect.md) | 8 | 2 | 2 | 0 |
| [ui-developer](../../../../playbooks/ui-developer.md) | 5 | 1 | 1 | 0 |

## 10 · Discover

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [design-experiment](../../../../skills/design-experiment/SKILL.md) | full | — | Hypothesis → experiment plan | 0 / 0 / 0 | Who owns the threshold and stop rule? |
| [prioritize-backlog](../../../../skills/prioritize-backlog/SKILL.md) | full | — | Sourced candidates → ranked backlog | 0 / 0 / 0 | Can the owner explain rejected options? |
| [shape-idea](../../../../skills/shape-idea/SKILL.md) | minimal | shaper | Problem statement → smallest outcome | 2 / 1 / 0 | Does an option become a decision only after acceptance? |
| [spec-analytics](../../../../skills/spec-analytics/SKILL.md) | full | — | Named journey → event specification | 0 / 0 / 0 | Are consent and sensitive properties considered? |
| [synthesize-discovery](../../../../skills/synthesize-discovery/SKILL.md) | full | shaper | Source material → supported themes | 2 / 0 / 0 | Can each insight be traced to its evidence? |
| [write-opportunity](../../../../skills/write-opportunity/SKILL.md) | full | shaper | Sourced problem → opportunity brief | 1 / 0 / 0 | Is a proposed solution being confused with a need? |

## 20 · Shape

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [map-process](../../../../skills/map-process/SKILL.md) | full | shaper | Existing process → actors and handoffs | 0 / 0 / 0 | Are exception paths and receiving owners named? |
| [shape-work](../../../../skills/shape-work/SKILL.md) | minimal | planner | Request and constraints → testable slice | 2 / 1 / 0 | Does a baseline change return to the owner? |
| [write-dev-tasks](../../../../skills/write-dev-tasks/SKILL.md) | starter | planner | Approved design → dependency graph | 4 / 1 / 1 | Are QA and phase dependencies present without cycles? |
| [write-prd](../../../../skills/write-prd/SKILL.md) | minimal | shaper | Accepted problem → product goals and success checks | 0 / 1 / 0 | Are exclusions and acceptance outcomes reviewable? |
| [write-requirements](../../../../skills/write-requirements/SKILL.md) | starter | shaper | Approved PRD or waiver → traced requirements | 3 / 1 / 2 | Who set Must priority and what outcome proves it? |

## 30 · Design

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [classify-data](../../../../skills/classify-data/SKILL.md) | full | — | Requirements or contract → data classification | 0 / 0 / 0 | Who confirms retention and sensitive fields? |
| [create-mockup](../../../../skills/create-mockup/SKILL.md) | starter | planner | Approved direction and scope → preview suite | 1 / 1 / 0 | Are all requested states represented by stable IDs? |
| [design-interface](../../../../skills/design-interface/SKILL.md) | starter | planner | User journey and constraints → visual direction | 1 / 1 / 0 | Do alternatives change task flow as well as appearance? |
| [map-design-handoff](../../../../skills/map-design-handoff/SKILL.md) | full | — | Named frames → implementation mapping | 0 / 0 / 0 | Where are inaccessible or missing states flagged? |
| [record-decision](../../../../skills/record-decision/SKILL.md) | starter | planner | Consequential choice → decision record | 1 / 0 / 0 | Who accepted the trade-off and what is superseded? |
| [review-architecture](../../../../skills/review-architecture/SKILL.md) | full | reviewer | Architecture proposal → review findings | 0 / 0 / 0 | Are unverified dependencies labeled? |
| [write-architecture](../../../../skills/write-architecture/SKILL.md) | starter | planner | System constraints → architecture | 0 / 0 / 0 | Are boundaries justified without assuming services? |
| [write-data-model](../../../../skills/write-data-model/SKILL.md) | starter | planner | Approved domain or schema → logical model | 1 / 1 / 0 | Are ownership and invalid transitions explicit? |
| [write-design](../../../../skills/write-design/SKILL.md) | starter | planner | Requirements and architecture → technical design | 1 / 0 / 0 | Does every applicable Must map to an approach and test? |
| [write-design-system](../../../../skills/write-design-system/SKILL.md) | starter | — | Audience and direction → design tokens | 1 / 1 / 0 | Are real light values and component states specified? |
| [write-integration-contract](../../../../skills/write-integration-contract/SKILL.md) | starter | planner | Interface evidence → shared contract | 1 / 0 / 0 | Did both sides agree on errors and compatibility? |
| [write-nfr](../../../../skills/write-nfr/SKILL.md) | starter | planner | Goals and constraints → measurable targets | 1 / 0 / 1 | Who provided the target and measurement method? |
| [write-spike](../../../../skills/write-spike/SKILL.md) | full | — | Named uncertainty → time-bounded investigation | 0 / 0 / 0 | Is there a decision the result can change? |
| [write-ui-spec](../../../../skills/write-ui-spec/SKILL.md) | starter | — | Journeys and requirements → view inventory | 0 / 0 / 0 | Are denial, retry, keyboard and return paths covered? |

## 40 · Build

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [commit](../../../../skills/commit/SKILL.md) | minimal | — | Requested diff → local commit | 0 / 0 / 0 | Are unrelated staged edits excluded? |
| [data-change](../../../../skills/data-change/SKILL.md) | starter | — | Current and desired shapes → migration files | 0 / 0 / 0 | Can old and new readers coexist during rollout? |
| [debug](../../../../skills/debug/SKILL.md) | minimal | — | Reproduction and expected result → diagnosis | 1 / 2 / 0 | Does the regression fail before the fix? |
| [explain-code](../../../../skills/explain-code/SKILL.md) | starter | — | Named behavior → source walkthrough | 0 / 0 / 0 | Are inferred calls distinguished from observed ones? |
| [explore-codebase](../../../../skills/explore-codebase/SKILL.md) | minimal | — | Readable tree → map and proposed instructions | 1 / 0 / 0 | Does the explorer leave persistence to a planner? |
| [implement-change](../../../../skills/implement-change/SKILL.md) | minimal | implementer | Ready slice → code and test diff | 3 / 1 / 1 | Is evidence refreshed after status edits? |
| [onboard-codebase](../../../../skills/onboard-codebase/SKILL.md) | minimal | explore | Existing repository → baseline evaluation | 1 / 1 / 1 | Can a scan preserve team rules and limit scope? |
| [open-pr](../../../../skills/open-pr/SKILL.md) | starter | — | Branch commits → PR draft or link | 0 / 0 / 0 | Did the owner authorize publication? |
| [plan-data-migration](../../../../skills/plan-data-migration/SKILL.md) | full | — | Old and new models → migration slices | 0 / 0 / 0 | Can rollback happen before destructive cleanup? |
| [refactor-safely](../../../../skills/refactor-safely/SKILL.md) | starter | — | Existing behavior → structural change | 0 / 0 / 0 | Which characterization check protects the boundary? |
| [resolve-conflicts](../../../../skills/resolve-conflicts/SKILL.md) | minimal | — | Interrupted Git operation → reconciled files | 1 / 1 / 0 | Were both intended changes and unrelated edits retained? |
| [start-project](../../../../skills/start-project/SKILL.md) | minimal | implementer | Approved stack → runnable scaffold | 2 / 0 / 0 | Were actual build and test commands observed? |
| [upgrade-deps](../../../../skills/upgrade-deps/SKILL.md) | starter | — | Target and constraints → lockfile and compatibility change | 1 / 1 / 0 | Did compatibility checks cover the changed boundary? |
| [write-api-examples](../../../../skills/write-api-examples/SKILL.md) | full | — | Confirmed contract → examples | 0 / 0 / 0 | Do error examples match the canonical schema? |
| [write-docs](../../../../skills/write-docs/SKILL.md) | starter | — | Observed behavior → updated existing documentation | 0 / 0 / 0 | Do examples run against recorded commands? |
| [write-tests](../../../../skills/write-tests/SKILL.md) | minimal | implementer | Changed behavior → executable tests | 5 / 1 / 1 | Would the assertion fail on the original defect? |

## 50 · Verify

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [a11y-pass](../../../../skills/a11y-pass/SKILL.md) | starter | reviewer | Changed interactive UI → accessibility report | 0 / 0 / 0 | Can keyboard users reach and leave a modal? |
| [build-regression-pack](../../../../skills/build-regression-pack/SKILL.md) | starter | verifier | Release range → executable regression list | 1 / 0 / 0 | Is every applicable item executed on this candidate? |
| [charter-exploratory](../../../../skills/charter-exploratory/SKILL.md) | full | — | Named risks → exploratory charter | 0 / 0 / 0 | Which risk is outside scripted checks? |
| [engineering-bar](../../../../skills/engineering-bar/SKILL.md) | minimal | — | Diff → quality findings | 1 / 0 / 0 | Are waivers tied to an actual decision? |
| [lean-review](../../../../skills/lean-review/SKILL.md) | engineering | — | Diff or requested audit → simplification findings | 0 / 0 / 0 | Would removal break an observable contract? |
| [performance](../../../../skills/performance/SKILL.md) | starter | — | Diff or measured workload → performance evidence | 0 / 0 / 0 | Are baseline and comparison conditions equivalent? |
| [plan-uat](../../../../skills/plan-uat/SKILL.md) | full | — | Must requirements → owner acceptance scripts | 0 / 0 / 0 | Does each script have an observable result and signer? |
| [production-pass](../../../../skills/production-pass/SKILL.md) | starter | — | Diff and operational context → readiness findings | 0 / 0 / 0 | Are missing operational controls visible? |
| [ready-to-merge](../../../../skills/ready-to-merge/SKILL.md) | minimal | verifier | Candidate and checks → scoped verdict | 5 / 1 / 2 | Will an unrelated green run be rejected? |
| [review-change](../../../../skills/review-change/SKILL.md) | minimal | reviewer | Diff and spec → independent review | 2 / 1 / 1 | Does scope failure block the engineering pass? |
| [review-mockup](../../../../skills/review-mockup/SKILL.md) | starter | — | Verified suite → independent scorecard | 1 / 1 / 0 | Is the reviewer independent and the hash current? |
| [security-pass](../../../../skills/security-pass/SKILL.md) | starter | — | Design or diff → threat model or findings | 1 / 1 / 0 | Are affected trust boundaries grounded in the implementation? |
| [triage-defect](../../../../skills/triage-defect/SKILL.md) | starter | — | Reported behavior → defect record | 1 / 0 / 0 | Is reproduction distinguished from a user report? |
| [verify-mockup](../../../../skills/verify-mockup/SKILL.md) | starter | — | Suite and view inventory → render evidence | 1 / 1 / 0 | Can stale screenshots be detected after an edit? |
| [verify-ui](../../../../skills/verify-ui/SKILL.md) | starter | implementer | Running implementation → UI comparison | 0 / 0 / 0 | Are navigation, error recovery and narrow screens exercised? |
| [write-test-plan](../../../../skills/write-test-plan/SKILL.md) | starter | — | Requirements and contracts → test cases | 0 / 0 / 0 | Do negative outcomes trace to the right requirements? |
| [write-test-strategy](../../../../skills/write-test-strategy/SKILL.md) | starter | — | Requirements and risks → testing approach | 0 / 0 / 0 | Are real commands separated from proposed checks? |

## 60 · Release

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [cut-release](../../../../skills/cut-release/SKILL.md) | minimal | releaser | Approved candidate → release outcome | 1 / 1 / 0 | Do revision and target still match the decision? |
| [diff-environments](../../../../skills/diff-environments/SKILL.md) | full | — | Environment inventory → differences report | 0 / 0 / 0 | Are unknown settings separated from observed drift? |
| [fix-ci](../../../../skills/fix-ci/SKILL.md) | starter | — | Failing job and logs → focused fix | 0 / 0 / 0 | Was the original failing command rerun? |
| [incident-triage](../../../../skills/incident-triage/SKILL.md) | engineering | incident-lead | Observed symptoms → stabilization choices | 1 / 1 / 0 | Is the mitigation owner explicit? |
| [plan-rollback](../../../../skills/plan-rollback/SKILL.md) | minimal | releaser | Release target → rollback steps | 1 / 0 / 0 | Can the owner state the recovery action plainly? |
| [revert-change](../../../../skills/revert-change/SKILL.md) | starter | — | Exact target → reversal | 1 / 0 / 0 | Could dependent data or later work be lost? |
| [review-pipeline](../../../../skills/review-pipeline/SKILL.md) | engineering | — | Pipeline config or logs → audit | 0 / 0 / 0 | Can a job pass without executing required checks? |
| [setup-ci-cd](../../../../skills/setup-ci-cd/SKILL.md) | minimal | implementer | Working local checks → pipeline configuration | 1 / 0 / 0 | Are provider and spending choices confirmed? |
| [ship-notes](../../../../skills/ship-notes/SKILL.md) | starter | releaser | Git range → release notes | 0 / 0 / 0 | Are unshipped items excluded and release evidence linked? |
| [spec-observability](../../../../skills/spec-observability/SKILL.md) | starter | releaser | Failure mode → signals and response | 0 / 0 / 0 | Can someone act on the signal without invented thresholds? |
| [sunset-feature](../../../../skills/sunset-feature/SKILL.md) | engineering | — | Named capability → retirement plan | 1 / 1 / 0 | Who confirms dependent consumers have migrated? |
| [write-postmortem](../../../../skills/write-postmortem/SKILL.md) | engineering | incident-lead | Incident evidence → timeline and actions | 1 / 1 / 0 | Are hypotheses distinct from observed causes? |
| [write-runbook](../../../../skills/write-runbook/SKILL.md) | starter | incident-lead, releaser | Failure mode → diagnosis and mitigation steps | 0 / 0 / 0 | Which actions require an operator? |

## 70 · Govern

| Procedure | First | Profile | Input → result | S / T / B | Review question |
| --- | --- | --- | --- | --- | --- |
| [assess-change](../../../../skills/assess-change/SKILL.md) | full | — | Proposed scope change → impact assessment | 0 / 0 / 0 | Which accepted milestones or dependencies move? |
| [command-center](../../../../skills/command-center/SKILL.md) | minimal | — | Repository state → dashboard | 1 / 1 / 0 | Does the displayed branch match the current checkout? |
| [draft-steerco](../../../../skills/draft-steerco/SKILL.md) | full | coordinator | Sourced status → steering draft | 1 / 0 / 0 | Can every number be traced to status or RAID? |
| [drive-delivery](../../../../skills/drive-delivery/SKILL.md) | starter | — | Requested scope and graph → bounded handoff | 2 / 1 / 0 | Does scoped completion stop before release? |
| [handoff](../../../../skills/handoff/SKILL.md) | starter | incident-lead | Actual work and results → continuation note | 0 / 0 / 0 | Can another session identify the exact pending action? |
| [map-dependencies](../../../../skills/map-dependencies/SKILL.md) | full | — | Contracts or handoffs → dependency map | 0 / 0 / 0 | Are unresolved external owners visible? |
| [pack-doctor](../../../../skills/pack-doctor/SKILL.md) | minimal | verifier | Failed command and state → diagnosis | 4 / 1 / 1 | Will tracked repairs wait for authorization? |
| [plan-increment](../../../../skills/plan-increment/SKILL.md) | full | — | Confirmed capacity → increment plan | 1 / 0 / 0 | Does uncertain capacity stay visible? |
| [project-memory](../../../../skills/project-memory/SKILL.md) | minimal | planner | Git state and evidence → records and retrieval | 0 / 2 / 2 | Can stale branch history resolve a current decision? |
| [project-wiki](../../../../skills/project-wiki/SKILL.md) | minimal | — | Supported behavior → capability pages | 1 / 1 / 0 | Can planned work be mistaken for a live feature? |
| [setup-context](../../../../skills/setup-context/SKILL.md) | minimal | planner | Repository facts and owner decisions → certified context | 3 / 1 / 1 | Are unknown commands retained until verified? |
| [triage-blockers](../../../../skills/triage-blockers/SKILL.md) | full | coordinator | Open issues and dependencies → escalation list | 0 / 0 / 0 | Is the decision owner known or explicitly missing? |
| [update-raid](../../../../skills/update-raid/SKILL.md) | full | coordinator | Sourced risk or issue → updated register | 1 / 0 / 0 | Can duplicate issues be reconciled without erasing history? |
| [write-status](../../../../skills/write-status/SKILL.md) | full | coordinator | RAID and delivery evidence → status draft | 1 / 0 / 0 | Are unsupported progress claims omitted? |
