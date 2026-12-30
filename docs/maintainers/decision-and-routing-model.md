# Decision and routing model

[Maintainer handbook](README.md) · [First-session instructions](../../templates/consuming-AGENTS.md) · [Dispatch contract](../../skills/drive-delivery/references/dispatch-contract.md)

## Five decisions that users experience as one conversation

| Decision | Who supplies it | What it controls |
| --- | --- | --- |
| Installation preset and navigation | Person installing the pack | Which skills and workflow files exist. See the [generated inventory](../../README.md) |
| Project tier and profile | Owner with setup assistance | Which artifacts apply. Tier S supports a small scoped outcome. M and L require broader evidence. L adds strict traceability |
| Risk of this change | Agent checks the requested work and actual diff | Quick Change, standard slice or high-risk checks. A tiny billing edit still needs specialist scrutiny |
| Governance and authority | Team decisions in [decision rights](../../context/decision-rights.md) | Who can resolve scope, accept a waiver or approve release |
| Session profile | Client and host | Which actions the current worker can actually perform. If permissions are insufficient, hand off |

A starter install can support a full-stack app. A particular migration can still need a skill outside starter. Changing the installation changes available procedures. Changing the product profile changes what the work requires.

## First session

```mermaid
flowchart TD
  Request[User request] --> Root{Which checkout?}
  Root -->|Toolbox adoption| Target[Choose a separate target and plan installation]
  Root -->|Toolbox maintenance| Maintain[Source instructions and source checks]
  Root -->|Product| State{Certified context?}
  State -->|No| Code{Existing application code?}
  Code -->|Yes| Scan[Read-only onboarding and owner review]
  Code -->|Uncertain| Inspect[Pause for inspection and confirm scope]
  Code -->|No| Idea[Clarify the smallest useful outcome]
  Scan --> Setup[Set context and decision owners]
  Idea --> Setup
  Setup --> Scope[Determine tier, profile and scope]
  State -->|Yes| Scope
  Scope --> Need{Request type}
  Need -->|Question| Read[Read relevant evidence]
  Need -->|Small independent edit| Risk[Apply risk checks]
  Need -->|Tracked delivery| Plan[Inspect artifacts and dispatch]
  Plan --> Gate{Human gate?}
  Gate -->|Yes| Stop[Present the decision and stop]
  Gate -->|No| Act[Run the permitted next step]
  Act --> Plan
```

A fresh target with placeholder context starts at discovery. An existing brief or tier moves the conversation to setup. An incomplete repository probe stops for inspection. See [first-session checks](../reference/graphs-and-memory.md) for detection limits and the separate delegation check.

## How the artifact plan works

The [resolver](../../skills/project-memory/scripts/artifacts.py) reads the definition of done, active documents and tasks. It groups work by identifier, considers shared baselines and selects roles from the profile, declared needs and task file clues. It evaluates each matching document for content, scope, approval and freshness. Release rows become blocking at release. See the [profile contract](../../skills/project-memory/references/artifacts.md) for exact values and combined files.

- A small local CLI can have zero missing artifact roles during planning. A zero count says nothing about whether its commands are known or tested.
- Adding a web interface and database brings in design system, UI specification and data model. A requested prototype also needs an explicit declaration so deleting its files cannot erase the obligation.
- Integration can require a contract and a threat model. Hosted deployment adds monitoring and a runbook. A storage migration is a distinct need.
- When one file covers several roles, its explicit role list replaces inference. Missing substantive sections still matter. Approved exceptions for optional work cannot waive a newly required role.

## Interpreting dispatch

[work_graph.py](../../skills/project-memory/scripts/work_graph.py) computes a recommendation on each invocation. Read the action, scope, human gate, recommended skill, profile, blockers and next commands together. The order below groups related results for diagnosis. The implementation resolves precedence.

| Returned action | Meaning and safe response |
| --- | --- |
| `fix_validation`, `fix_blocker` | Inspect validation errors, release checks or severe issues. Obtain the indicated profile before repairing anything |
| `run_skill` | Bootstrap or fill a prerequisite. Check the named skill is installed and its inputs exist |
| `wait_on_claims`, `reconcile_task` | Inspect ownership and existing edits. Preserve the diff and avoid duplicate work |
| `dispatch_task`, `dispatch_batch`, `continue_task` | Check the packet and reservation. Batch only explicitly compatible tasks with disjoint declared files and adequate host isolation |
| `review_task`, `rework_task`, `write_tests` | Separate review from authorship. Refresh handoff evidence on changes. Close uncovered behavior with executable cases |
| `scope_empty`, `phase_complete`, `track_complete` | Stop at the requested scope. An empty selection may indicate a filter mistake |
| `verify_release` | Inspect the recommended skill. It may request Ready checks or execution of the regression pack |
| `human_gate`, `escalate`, or any true human gate | Stop. Present exact evidence, alternatives and decision owner. A suggested release skill is conditional on authorization |

**Quick Change** is limited to a clear edit of at most three files without authentication, authorization, schema, migration, public contract, money, secret, crypto, dependency or high-fan-in risk. Reassess when the diff grows. Keep recorded checks, secret review and applicable approvals. Tracked tasks still have explicit preflight and evidence requirements. Use [the eligibility check](../../skills/implement-change/SKILL.md) before entering the full workflow. Mandatory independent reviews, releases and Tier L stay on the full path.
