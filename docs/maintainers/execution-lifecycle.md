# How an application moves through AI SDLC

[Maintainer handbook](README.md) · [Interactive walkthrough](explorer.html) · [Artifact homes](../reference/artifact-chain.md)

This is a trace of the source instructions, with a worked example drawn from the [existing export fixture](../../evals/fixtures/reference/docs/prd/export.md). The fixture exercises a slice of the journey. Its approvals are synthetic. The [assessment](reviews/2026-12/assessment.md) distinguishes executed checks from proposed scenarios.

## From one sentence to an executable slice

Suppose the request is to export a ledger for a date range. A useful first question is which records belong in the file. The fixture restricts the result by book, posted status, permission and inclusive dates. A successful download alone would miss most of the requirement.

The [new product workflow](../../workflows/idea-to-production.md) governs the complete path. The following numbering follows the handoffs a maintainer can inspect. Several can share a document. A small scoped fix starts farther down.

| Step | Actor and input | Action and resulting evidence | Stop or next decision |
| --- | --- | --- | --- |
| 01 · Locate | User request and current root | Identify a separate new or existing product checkout. Inspect installation plan and preserved rules | Resolve an ambiguous target or collision before writing |
| 02 · Install | Operator with reviewed source | Apply selected preset, verify inventory and open the product root | Resolve missing discovery or conflicting team rules |
| 03 · Discover | Shaper with the actual problem | `shape-idea` identifies audience, smallest result, exclusions and unknowns | Owner confirms the outcome. For the export, settle who can read which book |
| 04 · Establish facts | Planner with repository evidence | `setup-context` records commands, glossary, systems, resource modes, environments and authority | Owners certify the applicable facts. Unknown commands stay unknown |
| 05 · Choose depth | Planner with owner decisions | Record tier and profile, inspect the artifact plan and missing producers | Resolve missing capabilities or unclear scope. Revisit on material changes |
| 06 · Define success | Shaper with discovery evidence | `write-prd` records goals, non-goals, journeys and acceptance criteria | Owner approves the actual revision. A tiny single behavior can follow scoped shaping |
| 07 · Specify behavior | Shaper with approved intent | `write-requirements` links observable outcomes and scenarios. `map-process` traces cross-team handoffs when needed | Resolve Must priorities and ownership. Include empty and denied outcomes |
| 08 · Design the interface | Planner with journeys and design references | For UI, `design-interface`, `write-ui-spec` and `write-design-system` identify views, actions, states and tokens | Owner selects direction and requested prototype scope. Skip for a CLI |
| 09 · Verify a preview | Planner, implementer, verifier and independent reviewer | For requested previews, declare the need, build the suite, exercise states, review results and retain the selected digest | Return defects for rework. Owner accepts the verified revision |
| 10 · Define technical boundaries | Planner with applicable requirements | Resolve architecture, data model, tenancy, threats, contracts, migration needs, measurable constraints and choices. Map them to design sections | Confirm the approach and stack. Keep proposals distinguishable from decisions |
| 11 · Plan verification | Planner and QA with the baseline | Link risks to test strategy, expected results and cases. For the export include both endpoints and a day between them | Reject an untraceable case or an invented tool command |
| 12 · Scaffold | Implementer with chosen stack | `start-project` creates the runnable base, records actual commands and checks the scaffold | Report failed setup and unapproved dependencies before feature work |
| 13 · Slice | Planner with approved sources | `shape-work` for one outcome or `write-dev-tasks` for dependencies, touched files, acceptance, QA and phase gates | Keep uncertain future work in outline. Resolve blocking decisions before Ready |
| 14 · Prepare | Worker with a tracked task | Inspect dispatch, preflight permissions, reserve where appropriate and load the current packet and linked sources | On conflicting ownership or existing edits, reconcile before changing files |
| 15 · Implement | Implementer with the scoped packet | Capture the failing behavior first, implement the smallest change and run focused and repository checks. Verify actual UI when applicable | Preserve failures. Widen the plan if the actual diff changes risk |
| 16 · Hand off | Implementer with check output | Trace IDs, mark in review, rerun mapped checks against the changed snapshot, release the reservation and confirm review dispatch | A failed evidence write leaves handoff pending |
| 17 · Review | Independent reviewer with diff and baseline | Review specification and scope first, then engineering quality. Obtain specialist findings and record outcomes | Rework within bounds. Author and reviewer accept the exact revision |
| 18 · Verify | Verifier after task, wiki and index edits | Run final candidate checks, acceptance guard and applicable coverage, save a scoped verdict and confirm clean closeout | A completed task can still lack verification. Repeat affected checks after edits |
| 19 · Prepare release | Releaser and verifier with exact base, candidate and environment | Confirm CI path, release notes, rollback, operational evidence and executed regression plan. Refresh Ready after later checks | Use unfiltered dispatch. Stop at the named go-live owner |
| 20 · Release and learn | Authorized owner and releaser | Follow the approved release path, observe outcomes, update live capabilities and record follow-up | If deployment belongs to a human, hand off. On failure use the agreed rollback or incident path |

## Trace a real test through the example

Open [the fixtures](../../evals/fixtures/reference/) and [the executable regression](../../scripts/test-artifact-flow.py). The test prepares a disposable Git repository, computes document digests and supplies fixture attestations. It creates a local export function and exercises filtering, portable bytes, empty results and denial. Identifiers including `R-EXP-1`, `SC-EXP-1` and `TC-EXP-1` link assertions to the source documents. The test checks nine verified links, clean closeout and arrival at the release stage.

A useful negative control is an implementation that exports only the first and last days. A test that checks only endpoints can accept the wrong file. The [earlier client pilot](../reference/pilot-results.md) describes a deliberately faulty implementation and fresh review. That experiment and the helper regression answer different questions.

## Routes that change the sequence

| Situation | Entry and exit |
| --- | --- |
| Existing application | [Onboard](../../workflows/onboard-repo.md) with a read-only scan. Confirm scope, baseline and ambiguous evidence before the planner persists context. Seed memory and wiki, then verify actual commands |
| Small defect | Reproduce with [debug](../../skills/debug/SKILL.md), check the [risk rules](decision-and-routing-model.md), pin a regression and inspect the diff. Escalate if scope grows |
| Initiative across teams | [Shape](../../workflows/shape-initiative.md) from opportunity through signed requirements. [Design](../../workflows/design-initiative.md) through contracts, architecture review, design review, owner decision and tasks |
| Full-stack or regulated work | Use the profile resolver, then [deliver a slice](../../workflows/deliver-slice.md). In L verify acceptance traces, feature QA and phase gates. Run strict closeout and plan post-release review |
| UI-heavy work | Follow the [visual review chain](../reference/mockup-quality.md) through real implementation comparison. A preview screenshot alone cannot prove keyboard operation or persistence |
| Requirement changes during build | Compare with the approved baseline. Find dependent tasks and tests, re-evaluate needs, refresh affected approvals and rerun on the new candidate |
| Worker stops or client changes | Reopen the same work and revision, check branch-scoped memory and dispatch, then reconcile ownership and verify missing local evidence. See [recovery](verification-and-recovery.md) |
| Program reporting | [Weekly program](../../workflows/weekly-program.md) derives RAID, blockers and status from named sources. The program manager chooses RAG and sends the report |
| Release or outage | [Release train](../../workflows/release-train.md) stops for go/no-go. [Incident](../../workflows/incident.md) gives mitigation to the incident commander and routes later fixes through review |
| Framework update | Compare the [proposed upgrade](installation-and-upgrades.md) against local edits, verify the installed result and recheck discovery before resuming work |
