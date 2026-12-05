# AI SDLC Agent Skills and Software Development Workflows

AI SDLC is an open-source pack of portable **AI agent skills, `AGENTS.md` templates, and workflows** for the **software development lifecycle (SDLC)**. Product, engineering, QA, DevOps, and program teams use it to turn ideas into testable requirements, implement and review changes, and prepare releases with evidence a human can inspect.

Install it alongside your product code and use the AI coding assistant your team already runs. The pack connects requirements, architecture decisions, implementation, tests, and release approvals through versioned artifacts. It runs from repository files and uses your project's existing tools and checks.

[Quick start](#quick-start-install-into-a-product-repository) · [Choose a workflow](#how-the-development-workflow-fits-together) · [Skill catalog](docs/reference/catalog.md) · [Repository map](#whats-included) · [Troubleshooting](#troubleshooting) · [Contributing](CONTRIBUTING.md)

## Start with an idea

Paste this into your AI assistant. You can start before you have a repo.

```text
I have an idea: [describe it in one sentence]. Help me find the smallest useful version.
Ask one question at a time. Recommend an answer with its main benefit and trade-off.
When we have enough to move forward, summarize our decisions and give me one next action.
```

If the pack is installed, use [shape-idea](skills/shape-idea/SKILL.md) to carry your answers into discovery, a product spec, or your first scoped task. [See three example conversations](evals/fixtures/shape-idea-conversations.md).

## What does this AI SDLC pack do?

Each [`SKILL.md`](docs/reference/skill-standard.md) explains when to use the skill, what evidence it needs, what a human must decide, and how to check the output. Start with the next deliverable you need. When a required artifact or approval is missing, the skill tells you what to resolve before proceeding.

| Work you need to do | Example skills | Output or evidence |
| --- | --- | --- |
| Decide what to do with an idea | [shape-idea](skills/shape-idea/SKILL.md) | A short brief and one next action |
| Specify and review a UI before building | [write-ui-spec](skills/write-ui-spec/SKILL.md), [map-design-handoff](skills/map-design-handoff/SKILL.md) | UI states, accessibility checks, and a map from design frames to components |
| Resume work or trace a change | [project-memory](skills/project-memory/SKILL.md) | Linked decisions, docs, code changes, and revision-bound test evidence |
| Define a product problem | [write-opportunity](skills/write-opportunity/SKILL.md), [write-prd](skills/write-prd/SKILL.md) | Opportunity brief and product requirements document |
| Specify behavior and interfaces | [write-requirements](skills/write-requirements/SKILL.md), [write-integration-contract](skills/write-integration-contract/SKILL.md) | Testable requirements and API, event, or file contracts |
| Design the solution | [write-architecture](skills/write-architecture/SKILL.md), [write-design](skills/write-design/SKILL.md), [record-decision](skills/record-decision/SKILL.md) | Architecture, technical design, and architecture decision records |
| Implement a scoped change | [shape-work](skills/shape-work/SKILL.md), [implement-change](skills/implement-change/SKILL.md), [debug](skills/debug/SKILL.md) | A defined slice, code changes, and verification results |
| Test and review the change | [write-tests](skills/write-tests/SKILL.md), [review-change](skills/review-change/SKILL.md), [ready-to-merge](skills/ready-to-merge/SKILL.md) | Tests, findings, and a readiness record with command output |
| Prepare release and operations | [build-regression-pack](skills/build-regression-pack/SKILL.md), [plan-rollback](skills/plan-rollback/SKILL.md), [write-runbook](skills/write-runbook/SKILL.md) | Regression evidence, rollback plan, and operational instructions |
| Respond to an incident | [incident-triage](skills/incident-triage/SKILL.md), [handoff](skills/handoff/SKILL.md) | Incident evidence, decision ownership, and a continuation brief |
| Coordinate delivery | [update-raid](skills/update-raid/SKILL.md), [write-status](skills/write-status/SKILL.md), [map-dependencies](skills/map-dependencies/SKILL.md) | Risks, assumptions, issues, dependencies, and sourced status |

Browse the [AI SDLC skill catalog](docs/reference/catalog.md).

## How the development workflow fits together

Artifacts are the handoff between roles. A requirement points to a product goal; design and tasks preserve its reference; tests record the requirement, defect, or shaped acceptance check they verify.

```text
Opportunity → PRD → Requirements + process
                         ↓
             Architecture / design / contracts / ADRs
                         ↓
                 Tasks → shaped slice
                         ↓
              Implementation + tests + UI verification
                         ↓
               Review → ready-to-merge
                         ↓
             Release evidence → human go/no-go
                         ↓
                Runbooks / RAID / status
```

The [artifact chain](docs/reference/artifact-chain.md) maps default paths and traceability across roles. Follow a workflow when several skills and handoffs apply. For a small, clear defect, a shaped acceptance check can anchor the implementation and tests.

| Start with | Use | Finish with |
| --- | --- | --- |
| A problem or opportunity to investigate | [Shape an initiative](workflows/shape-initiative.md) | Reviewed scope and testable requirements |
| Approved requirements that need a solution | [Design an initiative](workflows/design-initiative.md) | Reviewed design, contracts, and build tasks |
| One scoped feature or defect | [Deliver a slice](workflows/deliver-slice.md) | Implemented change, review, and readiness evidence |
| A candidate to release | [Run a release train](workflows/release-train.md) | Regression evidence, notes, rollback plan, and a recorded go/no-go |
| A recurring delivery review | [Coordinate the program](workflows/weekly-program.md) | Sourced status, dependencies, blockers, and decisions needed |
| An active production issue | [Triage an incident](workflows/incident.md) | Stabilization evidence and an explicit handoff |

## Quick start: install into a product repository

You need Git, Python 3.10 or later, a product repository, and an AI coding client that can read repository files. Use the product's existing language, package manager, and test runner. For a new product, the [first-feature walkthrough](docs/how-to-use.md#start-a-new-product) goes from an empty Git repository to a reviewed feature.

### 1. Review the source revision

Clone the pack or open an existing clean source checkout. Review the source and retain its full commit ID for the install record.

```sh
git clone https://github.com/rpraharaj/ai-sdlc.git ai-sdlc
cd ai-sdlc
git rev-parse HEAD
python3 scripts/check-pack.py
```

### 2. Preview, install, and verify

Replace the example path with the absolute path to your product repository. Run these commands from the pack checkout.

```sh
product_repo="/absolute/path/to/my-product"
python3 scripts/install-pack.py "$product_repo" --navigation
```

Review the preview for collisions and instructions to merge existing files. Apply the reviewed plan and then check the installation.

```sh
python3 scripts/install-pack.py "$product_repo" --navigation --apply
python3 scripts/check-pack.py --installed "$product_repo" --expect-navigation
```

The installer creates `.agents/skills/` from committed source files, fills in missing `context/` templates, and records the source revision in `.agents/ai-sdlc-install.json`. The `--navigation` flag also installs `agents/`, `playbooks/`, and `workflows/`. Existing `AGENTS.md` and program context are preserved. Follow [installation, updates, and removal](INSTALL.md) for collision handling, manual merges, and rollback.

### 3. Set up project context and client permissions

Open the **product repository** in your AI coding client. Fill the relevant files with facts from your project.

| File in the product repository | What to record |
| --- | --- |
| `AGENTS.md` | Real setup and verification commands, generated paths, and pointers to the skills and context. Use [package instructions](templates/consuming-AGENTS.md#package-instructions) where each package has its own rules or check directory. |
| `context/glossary.md` | Domain terms and identifiers used by the team. |
| `context/systems-of-record.md` | Which tracker, repository, CI system, or artifact holds each fact. |
| `context/definition-of-done.md` | Required checks and acceptance evidence for the change or release. |
| `context/decision-rights.md` | Decision owners, approval evidence, and waiver rules. |
| `context/environments.md` | Real environments and who can promote or act in them. |

Confirm the client loads the root `AGENTS.md` and a skill from the project's `.agents/skills/`. Map the [permission profiles](agents/README.md) to the client's capabilities. Pick a feature and a small defect for the [supervised two-client pilot](docs/reference/pilot.md). See [how to use AI SDLC](docs/how-to-use.md) for the day-one walkthrough.

## Example requests for your AI coding assistant

Name the next deliverable and point to a real input. Replace the example paths and IDs with those used by your project.

```text
Use write-requirements with the approved PRD at <prd-path>.
Preserve goal references and flag missing approval evidence or priorities.

Use implement-change for the accepted task at <task-path>.
Follow this repository's patterns and run its recorded checks.

Use write-ui-spec for the journey in <requirements-path>.
Trace screen states and accessibility checks to the source requirements.

Use ready-to-merge on this change.
Show acceptance evidence, required check results, and anything unverified.

Use write-status for <reporting-window> from <raid-path>, git, and CI evidence.
Leave the overall RAG rating unassigned unless a human has set it.
```

Use natural language or the skill name. Slash-command discovery depends on your client.

### Specify and hand off a UI design

Give [write-ui-spec](skills/write-ui-spec/SKILL.md) a named journey and its source requirements. It records the main flow, empty, loading, and error states, and keyboard and accessibility requirements. With design frames in hand, use [map-design-handoff](skills/map-design-handoff/SKILL.md) to identify reusable components and gaps. After implementation, [verify-ui](skills/verify-ui/SKILL.md) exercises the changed flow across relevant states and viewports.

### Resume work with project memory

Keep the same work reference in decisions, artifacts, code changes, and test evidence. Ask the assistant to retrieve it, or inspect the current checkout directly. These examples run from an installed product repository.

```sh
python3 .agents/skills/project-memory/scripts/memory.py context TASK-42
python3 .agents/skills/project-memory/scripts/memory.py graph TASK-42 --format mermaid
```

The view shows linked records, unlinked edits, and evidence tied to older revisions. Durable records live in `.agents/knowledge/records/`. See the [project memory reference](skills/project-memory/references/record-template.md) for capturing records, recording test results, and reconciling a branch before handoff.

## What's included

| Source location | What you will find | Where it is used |
| --- | --- | --- |
| [`skills/`](skills/README.md) | 68 procedures, with artifact templates, reference files, and helpers where needed | Installed at `.agents/skills/` |
| [`context/`](context/README.md) and [`templates/`](templates/consuming-AGENTS.md) | Five program context templates and a starter `AGENTS.md` | Filled in by the product team |
| [`agents/`](agents/README.md) | Nine permission profiles plus [optional review and writing personas](agents/personas/README.md) | Mapped to the host's read, write, and execution capabilities |
| [`playbooks/`](playbooks/README.md) | Nine role guides with entry points, responsibilities, and decisions | Read by each delivery role |
| [`workflows/`](workflows/README.md) | Six Markdown sequences with inputs, outputs, and human gates | Followed by the people and agents delivering work |
| [`adapters/`](adapters/README.md) | Six client setup guides and discovery pointers | Selected for the tools your team uses |
| [`docs/`](docs/README.md) | Product requirements, architecture, design, operating rules, and pilot guidance | Read when adopting, running, or maintaining the pack |
| [`scripts/`](scripts/) and [`evals/`](evals/README.md) | Installer, validators, regression tests, and sample artifacts | Run from a source checkout |

Skills follow the [Agent Skills specification](https://agentskills.io/specification), with `SKILL.md` and references loaded as needed. Project rules and context use [AGENTS.md](https://agents.md/). The [pack architecture](docs/architecture/operating-system.md) explains how these parts fit together.

### Client adapters and portability

This repository includes pointer adapters for [Claude Code](adapters/claude/README.md), [Codex](adapters/codex/README.md), [Cursor](adapters/cursor/README.md), [GitHub Copilot](adapters/copilot/README.md), [Gemini CLI](adapters/gemini/README.md), and a [generic client](adapters/generic/README.md).

Use the adapter for discovery and record the loaded skill path and version during the pilot. The [portability reference](docs/reference/portability.md) explains the expected file layout, nested project instructions, and how to keep a single copy of each skill.

## Who should use it?

Use AI SDLC when multiple delivery roles need shared AI-assisted development procedures, traceable handoffs, and explicit decision ownership. It can also give a smaller team a consistent path from a scoped request to reviewed, tested code.

| Your role | Start here |
| --- | --- |
| Product manager | [Product discovery, prioritization, and PRDs](playbooks/product-manager.md) |
| Business analyst | [Requirements, process maps, and UAT](playbooks/business-analyst.md) |
| Solution architect | [Architecture, technical design, and decisions](playbooks/solution-architect.md) |
| UI developer | [UI implementation and verification](playbooks/ui-developer.md) |
| Backend developer | [Service implementation, APIs, and data changes](playbooks/backend-developer.md) |
| QA | [Test strategy, cases, regression, and acceptance](playbooks/qa.md) |
| DevOps | [Pipelines, release preparation, and operations](playbooks/devops.md) |
| Program or project manager | [Program governance](playbooks/program-manager.md) and [project delivery](playbooks/project-manager.md) |

## Human oversight and pilot status

Humans own decisions about scope, priority, irreversible technology choices, go-live, production, money, and legal matters. Record approvals and waivers in the home your program names in `context/decision-rights.md`. Recheck the affected evidence when an approved artifact or release candidate changes.

The host client and team enforce access boundaries. In the [supervised pilot](docs/reference/pilot.md), observe what each client loads, how it routes work, whether it stops at required approvals, and what evidence it produces. Keep merge and production release under human control during the first pilot. The source validator checks the pack's structure and regression cases. Behavior and adoption outcomes need observations in the product repository.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| The initial installer says the source is dirty or unversioned | Run `git status --short` in the pack checkout and use a clean Git checkout at the reviewed source commit. The installer reads its payload from that commit. |
| A skill or navigation directory already exists | Review the files and use the [update and merge procedure](INSTALL.md#5-update-an-existing-install) for an existing installation. The initial installer preserves files and stops at collisions. |
| The client cannot find a skill | Open the product repository in the client, confirm `.agents/skills/<name>/SKILL.md` exists, and check the matching [adapter guide](adapters/README.md) and possible user-level name collisions. |
| Verification is `unknown` or `not run` | Check `AGENTS.md`, the affected package's instructions, and the definition of done for the required command and working directory. Ask the verifier for current output or follow the program's waiver procedure. |
| The installed check reports a missing source commit or local drift | Make the inventory's source revision available in the pack checkout. Compare the installed files with the pinned source and review the changes before updating the inventory. |
| An approval or test result refers to an older revision | Refresh [project memory](skills/project-memory/SKILL.md), then rerun affected checks and obtain approval for the revision in scope. |

## Frequently asked questions

### Is AI SDLC an application or an agent orchestration platform?

Your AI coding client reads the skills, templates, profiles, and workflow documents in the product repository. Git and Python run the pack's installation and validation helpers.

### How is this different from a prompt library?

Skills have required inputs, named outputs, templates, handoff guidance, human decision points, and quality checks. Shared program context gives facts a single home, and artifact references connect work across roles.

### Can I use it with an existing application?

Yes. Install alongside existing product code and keep the project's commands, conventions, and documentation homes. Review collisions and merge missing context pointers using the [installation guide](INSTALL.md).

### Do I need every skill for every change?

Start with the skill that produces the next artifact. A small, clear change can go through `shape-work` or `implement-change`. A new initiative can start with discovery and follow the design workflow after requirements are approved.

### Where should requirements, approvals, and status evidence live?

Use the product's existing artifact homes and decision records. Link issues and reports to the canonical artifact, requirement or work ID, and relevant revision. Use the [artifact chain](docs/reference/artifact-chain.md) for default paths when a home is needed.

## Validate the pack

From this source repository:

```sh
python3 scripts/check-pack.py
```

The [source CI workflow](.github/workflows/check-pack.yml) runs the same command. It checks skill frontmatter, headings, quality bars, template links, workflow skill and profile assignments, adapter pointers, static evals, and regression tests for the installer, validator, and bundled evidence helpers. See [evaluation coverage and fixtures](evals/README.md) for examples you can exercise in the pilot.

Installed validation checks the actual skills, links, inventory, and pack-owned navigation against the source revision. Run it from a checkout that has the inventory's pinned commit available. Use `--expect-navigation` to require the profiles, playbooks, and workflows installed in the [quick start](#quick-start-install-into-a-product-repository).

## Documentation and contributing

- Read the [documentation index](docs/README.md) for the product rationale, architecture, design, and operating rules.
- Use the [skill authoring standard](docs/reference/skill-standard.md), [agent profile standard](docs/reference/agent-standard.md), and [workflow standard](docs/reference/workflow-standard.md) when editing pack files.
- Follow the [contributing guide](CONTRIBUTING.md) to propose a change with a real failed trace, preserve portability, and run the checks.
- Open a [GitHub issue](https://github.com/rpraharaj/ai-sdlc/issues) with the skill name, source revision, input artifact type, and observed behavior.
- Read the [changelog](CHANGELOG.md) before upgrading an installation.

## License

AI SDLC is available under the [MIT License](LICENSE).
