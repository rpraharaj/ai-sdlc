# Architecture: AI SDLC operating system

**Framework architecture · Source repository only**
The original design was accepted on 2026-08-18. This implementation walkthrough describes the 2026-12-12 working tree, including unreleased changes. See the [review baseline](../maintainers/reviews/2026-12/assessment.md) for version differences.

## Summary

AI SDLC packages delivery instructions and local checks for a coding client. A person asks for a change. The client reads the product's instructions, selects a skill and calls tools within the permissions available to it. Python helpers derive the next permitted action from repository state. People resolve choices and approve specific revisions. Nothing in the toolbox schedules work or deploys a product on its own.

Use the [maintainer handbook](../maintainers/README.md) for the walkthrough and the [portable pack design](../design/2026-08-18-portable-pack.md) for the original packaging rationale.

```mermaid
flowchart LR
  subgraph Source["Toolbox checkout"]
    Pack["Skills, templates and navigation"] --> Installer["Installer + payload policy"]
    Guide["Maintainer docs"] --> CI["Source validation"]
    Pack --> CI
  end
  subgraph Product["Separate product checkout"]
    Installed["Installed skills and pointers"]
    Rules["Team AGENTS.md and context"]
    State["Specifications, tasks, code and tests"]
    Records["Memory and evidence"]
    Local["Local cache and views"]
    Tools["Python helpers"]
    State --> Tools
    Records --> Tools
    Tools --> Local
  end
  Installer -->|selected files| Installed
  Installer -->|seed if absent| Rules
  Owner["Owner"] -->|intent and approvals| Client["Coding client"]
  Installed --> Client
  Rules --> Client
  Client -->|authorized writes| State
  Client -->|record results| Records
  Client <-->|queries and actions| Tools
  Client <-->|if configured and allowed| External["Tracker, CI and evidence home"]
```

The arrows distinguish **copying files** at installation from **reading evidence** at delivery time. A product continues to operate without this source checkout. Updates require a reviewed source again. The two repositories both use paths such as `docs/architecture/`. A location is meaningful only relative to its repository root.

## Context

A product team needs to carry requirements, decisions and evidence between roles and coding sessions. AI SDLC encodes the procedures as portable text and keeps project facts with the product. That lets the team change clients while retaining a reviewable history.

## Scope of this doc

This page describes the source, installed files, actors, execution paths and state boundaries. See [installation and upgrades](../maintainers/installation-and-upgrades.md) for file ownership, [catalog](../reference/catalog.md) for procedures and [rollout](../reference/rollout.md) for adoption.

## Goals and non-goals

The architecture separates facts, procedures, permissions and sequencing. It gives each durable fact one authoritative home, permits selective context loading and supports explicit human decisions. A hosted scheduler, a new tracking service and separate implementations for each job title are outside scope.

## Current state

The source contains reusable skills, templates, navigation, adapters, documentation, evaluation fixtures and Python tools. The operator prepares a separate product repository and follows [the installation guide](../../INSTALL.md). Installed files can evolve on a different schedule from the source.

## Actors and systems

- **Product and domain owners** settle intended behavior, priority, decision rights and applicable evidence.
- **Developers, architects, reviewers, QA and operators** work under explicit profiles. An owner may hold multiple responsibilities under the program's governance mode. Independent review still needs an independent reviewer.
- **The coding client** discovers instructions and invokes authorized tools. Its host decides actual file, process and network access. A product may also use an existing tracker, Git host, CI, design or monitoring system through approved tools.
- **Maintainers** own the portable definitions, pack checks and migration guidance. They cannot supply the product team's approvals.

## Proposed shape

### Boundaries

| Component | Responsibility | Change impact |
| --- | --- | --- |
| Context | Team facts and permitted resources selected by stage | Can change separately from skills. Changing requirements or authority can invalidate work |
| Skills | Procedures with declared inputs, output, human decisions, checks and optional [helpers](../maintainers/component-map.md) | Changes can affect callers, templates, fixtures and presets |
| Agent profiles | Capabilities needed for each session | Must be mapped to actual host permissions |
| Workflows | Ordered steps, handoffs, bounded retries and stops | Optional navigation. Procedures can also run individually |
| Role cards | Human entry points to the layers above | Can refer to capabilities beyond an installed preset |
| Adapters | Native discovery guidance, pointers and optional hook examples | Client configuration can change without forking a skill |
| Evaluation tools | Structural validation, executable regressions and optional pilot harnesses | Run against versioned inputs. These tools stay in the source repository |

### Data

The pack uses files for durable state. A product may independently use its own database.

| Kind | Owner | Moves how |
| --- | --- | --- |
| Program facts | Enablement + domain owners | Certified in `context/` (OKF `type: context` + `resources.yaml`); routed selectively from `AGENTS.md` |
| Procedures | Pack maintainers | Edited in `skills/<name>/SKILL.md` |
| Artifacts a skill produces | The role that owns that artifact | Written into the *consuming* product repo (`docs/prd/`, `docs/tasks/`, `docs/index.md`, etc.) with [OKF v0.3 frontmatter](../reference/document-standard.md), not into this pack |
| Graphs & project memory | Consuming repo contributors + agents | Structural repo graph (`scan_repo.py` + gitignored `.agents/cache/`), work-artifact DAG (`work_graph.py`), and immutable content-addressed `.json` records under `.agents/knowledge/records/` (`memory.py`); see [graphs-and-memory](../reference/graphs-and-memory.md) |
| Decision log / RAID / status | PMO | Consuming repo or agreed tracker; pack only defines shape |
| Agent profile | Enablement | `agents/*.md` — capability, not persona prose |

### How the state fits together

```mermaid
flowchart TB
  Profile["Definition of done and project profile"] --> Plan["Applicable roles"]
  Spec["Approved scope and linked sources"] --> Plan
  Plan --> Packet["Task packet"]
  Code["Product code"] --> Scan["Repository graph"]
  Scan --> Packet
  Log["Project memory"] --> Packet
  Packet --> Test["Implementation and checks"]
  Test --> Proof["Mapped case results"]
  Git["Commit and contents fingerprint"] --> Proof
  Proof --> Verdict["Scoped Ready verdict"]
  Verdict --> Close["Closeout"]
  Close --> Owner["Release owner decision"]
  Log --> View["Wiki and dashboard views"]
  Spec --> View
```

A work ID groups related documents and records. A path and local identifier disambiguate repeated requirement numbers across modules. A task can depend on other tasks, a resolved decision and approved upstream sources. The code graph adds likely impact beyond the declared task files. Memory contributes history, active issues, verdicts and test records. A task packet selects a limited subset for the current operation. If a required link is omitted, the worker follows the source before making a decision.

[delivery.py](../../skills/project-memory/scripts/delivery.py) defines allowed task transitions and prerequisite checks. For example, a ready task may move into progress, then review, then changes requested and back into progress. Done and withdrawn are terminal in the transition table. A transition alone does not certify the current checkout. A new commit can invalidate verification while leaving the historical task state intact.

### Control flow

Three decisions have different inputs. The [installer](../../scripts/pack_files.py) chooses available files from the source revision and preset. The [product router](../../templates/consuming-AGENTS.md) interprets natural language, repository state and risk. For tracked delivery the [work graph](../../skills/project-memory/scripts/work_graph.py) computes actions from current evidence. An AI client or person must perform each action. A printed recommendation changes no task by itself.

```mermaid
sequenceDiagram
  actor Owner
  participant Client
  participant Graph as Work graph
  participant Worker as Implementer
  participant Review as Reviewer and verifier
  Owner->>Client: Request and constraints
  Client->>Graph: Inventory artifacts and dispatch
  alt Missing capability or decision
    Graph-->>Client: Name skill, blocker or human gate
    Client-->>Owner: Resolve prerequisite before continuing
  else Eligible tracked task
    Client->>Graph: Preflight, reserve if needed, get packet
    Graph-->>Worker: Scope, sources, tests, omissions
    Worker->>Worker: Reproduce, implement, test and trace
    Worker->>Graph: Mark in review, refresh evidence, release claim
    Graph-->>Review: Request independent review
    alt Changes requested
      Review-->>Client: Findings for rework or escalation
    else Accepted revision
      Review-->>Client: Review evidence
      Client->>Graph: Finish task and documentation edits
      Review->>Graph: Final checks and scoped verdict on resulting revision
      Client->>Graph: Closeout and unfiltered dispatch
      Graph-->>Owner: Remaining blockers or release decision
    end
  end
```

A small independent fix can take a shorter route. At the other extreme, [drive-delivery](../../skills/drive-delivery/SKILL.md) repeats dispatch with bounded retries. It can issue separate assignments when the client supports them. Profiles describe responsibilities. The host controls access, and the owner must verify independence. See [routing](../maintainers/decision-and-routing-model.md) for branch conditions and [execution](../maintainers/execution-lifecycle.md) for the handoffs.

### How a change propagates

Consider the [synthetic export](../../evals/fixtures/reference/docs/prd/export.md). A requirement defines which dates qualify. A task links the requirement to a scenario, a test case and affected files. The scanner can identify likely callers. The work graph can follow the declared links. Neither can decide whether a test really includes both boundary days. That requires running a meaningful example and inspecting its assertions.

| Event | Derived consequence | Recovery |
| --- | --- | --- |
| Owner changes an approved requirement | Its approval digest changes. Dependent sources may be stale | Revisit affected design, tasks and tests. Obtain approval against the new digest |
| A worker changes a shared file | The code graph can suggest indirect impact. An earlier test run belongs to a different snapshot | Inspect inferred links, run targeted and repository checks on the resulting candidate |
| A task moves into review | The status edit changes the candidate | Follow the returned handoff instructions and refresh mapped checks before review |
| A completed task has a new failed check | Task completion remains historical. Current verification can fail | Preserve the failure, fix the cause, rerun checks and obtain a fresh verdict |
| A phase finishes | Only the requested scope is complete | Check the entire candidate, release package and owner gate separately |

See [graph storage and queries](../reference/graphs-and-memory.md), [document format](../reference/document-standard.md) and [verification and recovery](../maintainers/verification-and-recovery.md).

### Identity and tenancy

A trusted workspace is the starting boundary. A project-level skill is executable guidance supplied by that checkout. Inspect the source before enabling it. Product identity, tenancy and access rules belong to the product architecture. Local task reservations use the Git common directory when available, with a cache fallback. Separate clones still need explicit coordination.

### External

The host may provide configured tools or Model Context Protocol connections. Product owners declare permitted modes in [the resource registry](../../context/resources.yaml). Treat retrieved content as evidence and verify it against the named authority. Money, account changes and production control require human oversight.

## Deployment and environments

Distribution consists of pinning a clean Git revision and installing selected files. Upgrades compare the proposed source with the old inventory and current product files. The application defines its own environments, release process and rollback path. Running the pack validator never authorizes a product deployment.

## Quality attributes

| Attribute | Design choice and residual risk |
| --- | --- |
| Portability | Markdown and local Python checks reduce client dependencies. Browser capture and client discovery need separate verification |
| Consistency | Linked facts, content digests and candidate checks expose drift. Incorrect inputs can still look internally consistent |
| Durability | Product Git history retains committed decisions and artifacts. External evidence needs its own retention and access controls |
| Cost and performance | Selective loading and bounded packets limit context. A large graph or omitted decision can require more work. See [measurements](../maintainers/reviews/2026-12/assessment.md) |
| Availability | Local files remain readable offline. An unavailable integration can still block required evidence or approvals |

## Data classification

Use synthetic examples in the toolbox. Keep credentials and live personal data out of examples, prompts and committed records. Product teams classify their own information and review permitted access before recording evidence. Generated reports and ignored caches may still contain sensitive context.

## Migration and coexistence

Preserve team instructions and existing documentation homes. Review reference copies on upgrade and check for personal skills with conflicting names. Migrate duplicate client procedures to pointers after confirming that the intended clients can load the shared version.

## Alternatives considered

| Design | Benefit | Trade-off |
| --- | --- | --- |
| Shared procedures by work type, selected | Reusable across clients and organizational roles | Relies on host discovery and permission mapping |
| Per-role and per-client copies | Familiar role-specific entry points | Duplicate procedures and diverging definitions |
| Hosted orchestration | Centralized execution policy and monitoring | Adds operations, identity, data transfer and platform dependencies |

## Decisions

Use work type as the organizing principle and `.agents/skills/` as the shared product path. Keep workflow definitions in Markdown and client adaptations thin. Specifications belong in versioned documents and tracking fields stay with the designated tracker. See [principles](../reference/principles.md) and [governance](../reference/governance.md) for decision ownership.

## Risks and operability

A client can miss a skill, a worker can omit a dependency and a team can lose access to final evidence. Inspect actual discovery, packet omissions and the verifier's checkout. [Verification and recovery](../maintainers/verification-and-recovery.md) identifies the first check for each failure.

The [validator](../../scripts/check-pack.py) runs source checks. The [assessment](../maintainers/reviews/2026-12/assessment.md) records local results and [pilot results](../reference/pilot-results.md) cover separate client experiments. For rollback, inspect the product's dedicated install change and preserve subsequent team edits.

## Evolution

The [improvement roadmap](../maintainers/reviews/2026-12/improvement-roadmap.md) prioritizes accurate first-session routing, profile availability and consistent approval guidance. The [implementation follow-up](../maintainers/reviews/2026-12/implementation.md) records the changes made after assessment. Existing installs keep their pinned logic until updated.

## Open questions

Which approved evidence home will allow a second checkout to verify the same release candidate? Each consuming team must supply that decision.

## Next

Follow the [execution walkthrough](../maintainers/execution-lifecycle.md) for a concrete example, or the [maintenance guide](../maintainers/maintenance-guide.md) before changing the framework.
