# Component map

[Maintainer handbook](README.md) · [Per-skill coverage](reviews/2026-12/coverage-matrix.md) · [System architecture](../architecture/operating-system.md)

## How instructions reach an actor

The [source installer](../../scripts/install-pack.py) combines the [payload policy](../../scripts/pack_files.py) with client-specific pointer creation. The [product template](../../templates/consuming-AGENTS.md) routes a request to [skills](../reference/catalog.md). [Workflows](../../workflows/README.md) supply an order and human decisions, [playbooks](../../playbooks/README.md) give people entry points and [profiles](../../agents/README.md) describe the permissions each step needs.

| Profiles | Responsibility and boundary | People commonly using them |
| --- | --- | --- |
| [Explore](../../agents/explore.md) | Read and report. Send persistence to a planner | Anyone investigating an existing system |
| [Shaper](../../agents/shaper.md) | Write discovery and requirements from evidence | Product manager and business analyst |
| [Planner](../../agents/planner.md) | Write approved context, design and task definitions. Hand executable checks to others | Solution architect |
| [Implementer](../../agents/implementer.md) | Code and test within scope. No merge or production deployment | UI and backend developers |
| [Reviewer](../../agents/reviewer.md) | Inspect the prepared result and write separate findings. Keep the reviewed diff intact | Independent peer or specialist |
| [Verifier](../../agents/verifier.md) | Execute checks, collect evidence and return implementation failures | QA |
| [Releaser](../../agents/releaser.md) | Prepare metadata, observe and follow the authorized release path | DevOps |
| [Coordinator](../../agents/coordinator.md) | Report sourced status, risks, dependencies and handoffs | Program and project managers |
| [Incident lead](../../agents/incident-lead.md) | Observe impact and record incident decisions. Escalate production actions | Incident response team |

[Personas](../../agents/personas/README.md) pair requirements and design writers with separate reviewers. The security reviewer challenges a design or diff. The status skeptic challenges unsupported progress. Each inherits the underlying profile's limits.

The [context directory](../../context/README.md) separates vocabulary (glossary), authoritative locations (systems of record), permitted resource access (resources registry), checks and project profile (definition of done), authority (decision rights) and target constraints (environments). Blank templates carry questions. Only the program can supply the answers.

## The Python implementation inside skills

| Source | Reads → produces | Important boundary |
| --- | --- | --- |
| [scan_repo.py](../../skills/onboard-codebase/scripts/scan_repo.py) | Code, configuration and Git → structural graph, report, focused maps and impact | Inferred imports and hotspots need confirmation |
| [memory.py](../../skills/project-memory/scripts/memory.py) | Git and content-addressed events → records, tests, resume and search | Preserve provenance and distinguish branch-local facts from history |
| [work_graph.py](../../skills/project-memory/scripts/work_graph.py) | Documents, tasks and records → validation, dispatch, packet, trace, coverage, claims and status updates | Separate read commands from index, claim and mark writes |
| [artifacts.py](../../skills/project-memory/scripts/artifacts.py) | Profile, tier, scope, declared needs and evidence → prerequisite rows, missing skills and proof targets | A quality score cannot clear a blocker |
| [delivery.py](../../skills/project-memory/scripts/delivery.py) | Task state, dependencies, decisions and checks → transition guards, approval digests and verification | Historical completion can coexist with missing current proof |
| [task_context.py](../../skills/project-memory/scripts/task_context.py) | Task and related sources → ranked, bounded context | Check omissions and expand critical links manually |
| [mockups.py](../../skills/project-memory/scripts/mockups.py) | Suite and evidence → prototype integrity and next action | Changed assets require renewed verification |
| [check_mockups.py](../../skills/create-mockup/scripts/check_mockups.py) | Local HTML and suite structure → static findings | Cannot see runtime state or actual rendering |
| [gallery.py](../../skills/create-mockup/scripts/gallery.py) | Suite files and metadata → local gallery support | Generated shell and authored views have different responsibilities |
| [verify.py](../../skills/verify-mockup/scripts/verify.py) | Manifest and browser or witnessed plan → screenshots and verification | Browser automation needs an available runner. Preserve pending checks |
| [compare_ui.py](../../skills/verify-ui/scripts/compare_ui.py) | Approved reference and implementation evidence → comparison | Inspect actual behavior and intentional deviations |
| [acceptance_guard.py](../../skills/ready-to-merge/scripts/acceptance_guard.py) | Git changes and guarded tests → weakening or exclusion signals | Verify configured coverage and investigate changes |
| [doctor.py](../../skills/pack-doctor/scripts/doctor.py) | Product state and helper results → diagnostics, readiness and closeout | Repair authority depends on impact |
| [dashboard.py](../../skills/command-center/scripts/dashboard.py) | Graph and memory → offline view or optional loopback monitor | A snapshot can be stale. Check live state before decisions |

### Browser code and assets

The [gallery template](../../skills/create-mockup/assets/gallery.html) and [preview script](../../skills/create-mockup/assets/preview-chrome.js) present the selected screen, state and theme offline. The [page inspection script](../../skills/verify-mockup/scripts/inspect.js) examines rendered content, including overflow, unnamed controls, image loading and a subset of contrast cases. It cannot determine whether a workflow meets the user's goal. The [Command Center template](../../skills/command-center/assets/template.html) presents project state. The source-only [framework explorer](explorer.html) reads a fixed inventory and never loads product records.

## Adapters and tools outside the product

[Adapter guidance](../../adapters/README.md) covers eight paths. Codex and Antigravity request native discovery without extra files. Claude can receive an instruction import and generated skill pointers. Cursor, Copilot and Kiro receive thin rule files. Gemini uses a settings pointer. Generic means no adapter flag. Hook templates are optional and activation is separate. Test actual client discovery and existing settings before rollout.

| Source tools | Purpose and evidence limits |
| --- | --- |
| [Pack checks](../../scripts/check-pack.py) and [static evals](../../scripts/check-evals.py) | Validate structure, catalog, references, fixture expectations and registered regression suites locally |
| [Live evaluations](../../scripts/run-live-evals.py) and [artifact pilot](../../scripts/run-artifact-pilot.py) | Opt-in synthetic prompts and handoffs. Review actual content in addition to matched markers |
| [Pack benchmark](../../scripts/benchmark-pack.py) | Local synthetic repository and memory measurements. Compare under consistent conditions |
| [Visual benchmark](../../scripts/benchmark-visual.py) and [renderer](../../scripts/render-visual.py) | Controlled comparisons and browser observations. Inspect interaction and accessibility separately |

See [evaluation instructions](../../evals/README.md) for the cases, runner configuration and limitations. See [maintenance](maintenance-guide.md) for changes that require retesting several components.
