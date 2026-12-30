# Role cards

One page per role. Indexes into skills — not agents. Everyone also uses `explore` / `explain-code`.

| Role | File | Profile |
| --- | --- | --- |
| Program manager | [program-manager.md](program-manager.md) | coordinator |
| Project manager | [project-manager.md](project-manager.md) | coordinator |
| Product manager | [product-manager.md](product-manager.md) | shaper |
| Business analyst | [business-analyst.md](business-analyst.md) | shaper |
| Solution architect | [solution-architect.md](solution-architect.md) | planner |
| UI developer | [ui-developer.md](ui-developer.md) | implementer |
| Backend developer | [backend-developer.md](backend-developer.md) | implementer |
| QA | [qa.md](qa.md) | verifier |
| DevOps | [devops.md](devops.md) | releaser |

## Find the smallest preset

Each row adds to the previous one. Check the actual folder under `.agents/skills/` because a team can preserve or replace a skill. If a skill is absent, identify the first preset below that includes it and review the update with the owner. Never claim an unavailable step ran.

<!-- availability:start -->
| First preset | Skills added |
| --- | --- |
| `minimal` | `command-center`, `commit`, `cut-release`, `debug`, `engineering-bar`, `explore-codebase`, `implement-change`, `onboard-codebase`, `pack-doctor`, `plan-rollback`, `project-memory`, `project-wiki`, `ready-to-merge`, `resolve-conflicts`, `review-change`, `setup-ci-cd`, `setup-context`, `shape-idea`, `shape-work`, `start-project`, `write-prd`, `write-tests` |
| `starter` | `a11y-pass`, `build-regression-pack`, `create-mockup`, `data-change`, `design-interface`, `drive-delivery`, `explain-code`, `fix-ci`, `handoff`, `open-pr`, `performance`, `production-pass`, `record-decision`, `refactor-safely`, `revert-change`, `review-mockup`, `security-pass`, `ship-notes`, `spec-observability`, `triage-defect`, `upgrade-deps`, `verify-mockup`, `verify-ui`, `write-architecture`, `write-data-model`, `write-design`, `write-design-system`, `write-dev-tasks`, `write-docs`, `write-integration-contract`, `write-nfr`, `write-requirements`, `write-runbook`, `write-test-plan`, `write-test-strategy`, `write-ui-spec` |
| `engineering` | `incident-triage`, `lean-review`, `review-pipeline`, `sunset-feature`, `write-postmortem` |
| `full` | `assess-change`, `charter-exploratory`, `classify-data`, `design-experiment`, `diff-environments`, `draft-steerco`, `map-dependencies`, `map-design-handoff`, `map-process`, `plan-data-migration`, `plan-increment`, `plan-uat`, `prioritize-backlog`, `review-architecture`, `spec-analytics`, `synthesize-discovery`, `triage-blockers`, `update-raid`, `write-api-examples`, `write-opportunity`, `write-spike`, `write-status` |
<!-- availability:end -->
