# Pack changes

## Unreleased

- Clarify the 2-folder boundary between the `ai-sdlc` source toolbox and consuming product repositories: add top intent-router and role banners to root `AGENTS.md` and `templates/consuming-AGENTS.md`, add a visual 2-folder guide and beginner-safe agent adoption protocol (including direct-open, ZIP-download, and pre-existing `AGENTS.md` merge guidance) to `README.md`, and add `WRONG_AGENTS_MD`, `AGENTS_MISSING_PACK_WIRING`, and `NESTED_PACK_CLONE` checks to `doctor.py` + `test-doctor.py`.
- Add `context/resources.yaml` (structured 8-section non-secret registry for MCPs, CLIs, datastores, API contracts, design systems, observability/flags, sibling repos, and reference artifacts) with agent-owned discovery, plain-English recommendations, 1-line just-in-time capture in `AGENTS.md`/`onboard-codebase`/`setup-context`, on-demand `resources-guide.md`, and stdlib schema/secret/prod-safety/path validation in `doctor.py`.
- Add `pack-doctor` (`skills/pack-doctor/SKILL.md`, zero-dependency `scripts/doctor.py`, and `references/recovery-playbook.md`) across all four install presets, with an automatic recovery trigger in `templates/consuming-AGENTS.md` and `skills/explore-codebase/references/agents-template.md`, strict Tier 0 ephemeral-only auto-healing, Tier 1 1-click tracked-file confirmation, Tier 2 hard stops, a 4-point Forensic Snapshot for unknown failures, and unit/CLI coverage in `scripts/test-doctor.py`.
- Add zero-quality-loss token optimizations: `--preset minimal` (19 essential skills), selective `context/` loading and token/loop hygiene in `AGENTS.md` templates, confirmed micro-skills (`kind: "lesson"` + `memory.py lessons --promotable`, 3-confirmation threshold and contradiction retirement), `--compact` minified output across `memory.py`/`scan_repo.py`/`work_graph.py`, and `--adapter <client>` non-overwriting pointer setup in `install-pack.py`.
- Extend OKF v0.3 frontmatter across all 48 durable `docs/` artifact templates, bundle `docs-index-template.md` in `setup-context`, add `tsconfig.json` path-alias (`@/*`) + Kotlin/C#/Ruby/PHP support to `scan_repo.py`, and align `resolves` rules between `memory.py` and `work_graph.py`.
- Align consuming project documents (`docs/**` and `context/*.md`) to Google's Open Knowledge Format (OKF v0.3) via `docs/reference/document-standard.md` and `templates/docs-index.md`, and upgrade core templates (PRD, Requirements, Architecture, Design, Dev Tasks + per-task OKF DAG template, ADR, NFR, Contract, Runbook, Rollback, Baseline Evaluation) with enterprise sections (domain rules, permissions, AI governance, Given/When/Then scenarios, tiered risk coverage, and Journey Gap Triage).
- Add stdlib `skills/project-memory/scripts/work_graph.py` (`validate`, `next`, `coverage`, `impact`, `view`) enforcing OKF anti-shortcut rules, human `verified` attestations on `stable` docs, DAG cycles, parallel-safety `files_to_touch` checks, and evidence before `done`.
- Add stack-agnostic stdlib `skills/ready-to-merge/scripts/acceptance_guard.py` (protecting acceptance/QA tests from weakening or deletion without waiver) and upgrade `memory.py` with PII regex blocking, `severity`/`blocks`/`resolves`, `open_blockers`, `open_severe_bugs`, and `verified`-fix invariants.
- Wire explicit loop limits and escalation circuit breakers (max 2 review/QA rounds, max 3 fix/validator retries), subgraph-only context loading, and planted-failure gate self-tests into skills and workflows.
- Add brownfield codebase onboarding (`onboard-codebase` + stdlib `scan_repo.py`), `setup-context` (Extract → Draft → Validate → Human-Certify lifecycle with `solo-small-team` vs `enterprise-multi-role` governance), `setup-ci-cd`, and end-to-end `workflows/idea-to-production.md` and `workflows/onboard-repo.md`.
- Upgrade `context/glossary.md` to a backwards-compatible ontology-lite table (source of truth, forbidden confusions, certification status) and wire blast-radius/ontology guardrails into `shape-work`, `implement-change`, and `ready-to-merge`.
- Upgrade `project-memory` (`memory.py`) with `--hops`, `--active-only` (pruning superseded decisions), and top-level `stale_evidence`, and link `project-memory` across remaining lifecycle skills.
- Add `--preset starter|engineering|full` and read-only `--plan-update` to `scripts/install-pack.py`, with preset-aware `--installed` verification in `scripts/check-pack.py`.
- Add `adapters/antigravity/` and `adapters/kiro/`, Windows-safe adapter guidance, expanded vendor denylist checks, and client-agnostic skill descriptions (removing `/<skill>` slash triggers).
- Sync `skills/explore-codebase/references/agents-template.md` with `templates/consuming-AGENTS.md` and consolidate duplicate regression steps in `workflows/release-train.md`.
- Add the portable `project-memory` skill. Agents can capture and retrieve durable work records, reconcile changes, and generate a graph from Git and observed evidence. Local test results are tied to their checkout and viewable as stale after a change.
- Add `shape-idea`, a chat-first interview that recommends answers with trade-offs and ends with one next action. Add a copyable starter and three sample conversations.
- Add a walkthrough from an empty repository to a reviewed first feature. Scaffolding updates observed commands while preserving existing `AGENTS.md` rules and context.
- Record navigation selection in format 2 install inventories and verify coverage against the pinned Git tree. Keep format 1 support and allow legacy installs to explicitly require navigation during validation.
- Clarify the Claude Code skill pointers and the UI and architecture review handoffs.
- Verify releases against an explicit base and exact checked-out candidate, including after squash merges. Save Ready evidence for the release gate and add greenfield and post-merge cases to the two-client pilot.

## Follow-up — 2026-10-28 installer and installed-validation fixes

The final review reproduced two remaining failures: an ignored `.env` fixture entered an install marked as coming from a clean source, and an installed skill with forbidden frontmatter passed after its inventory digest was refreshed.

- Select initial payloads only from the clean source commit's file list. Refuse dirty/unversioned sources, prohibited secret filenames even when tracked, and source symlinks. Preserve reviewed executable assets and normalize inventory paths to portable separators.
- Reuse the source structural and portability checks on actual installed skills and pack-owned navigation. Check workflow/profile compatibility and secret filenames independently of refreshed digests, without claiming unrelated product documents.
- Add regression cases for both reproduced failures, tracked-secret refusal, source cleanliness, valid assets, source symlinks, invalid merged quality bars/profiles, and product-document ownership. Isolate temporary Git fixtures from host configuration and background maintenance.
- Update installation, update-review, governance, and evaluation guidance. These changes add no runtime dependency to consuming agents and do not modify the portable skill procedures.

## Unreleased — 2026-10-27 pilot hardening

The critical review found contradictory permission envelopes, workflow-only release gates, weak approval and traceability contracts, unsafe copy instructions, and structural checks that accepted broken packs. The four failing validator traces are now CLI regression cases in [scripts/test-check-pack.py](scripts/test-check-pack.py): vendor-only frontmatter, unknown workflow skill, missing template, and an empty quality checklist.

### Procedures and contracts

- Align profiles and workflow assignments: explore reports a read-only map; planner persists documentation; implementer authors tests; verifier executes them. Coordinator reads git/CI evidence; reviewer may write separate findings and inspect a prepared UI. Production execution still follows program decision rights.
- Require revision-bound human evidence for prerequisite approvals and scoped waivers. Unknown/unrun required checks block Ready, and changed baselines invalidate affected review/checks/approval.
- Require standalone release and rollback paths to honor target/environment authority. Release requires executed regression evidence, notes, rollback, and current go/no-go; triage proposes the commander's decision without changing runtime systems.
- Preserve requirement/defect or shaped-acceptance references through design, tasks, implementation, tests, and the Ready report. Resolve blocking reviews before final design approval.
- Add approval, source-revision, coverage, verification, and release-evidence fields to templates while retaining existing headings and report fields. Existing accepted labels must be supplemented with actual human evidence; they are not grandfathered signatures. Legacy managed glossary sections retain a pointer while facts move to the program glossary.

### Skill versions

- Normalize every legacy two-part version to stable `major.minor.patch`.
- Core skills with changed procedures or templates move to `0.4.0`: `cut-release`, `explain-code`, `explore-codebase`, `implement-change`, `incident-triage`, `open-pr`, `ready-to-merge`, `record-decision`, `revert-change`, `review-change`, `write-architecture`, `write-design`, `write-dev-tasks`, `write-prd`, `write-tests`.
- `synthesize-discovery`, `write-integration-contract`, `write-requirements`, and `write-status` move to `0.2.0`; `build-regression-pack` moves to `0.3.0`.

### Installation and verification

- Add a standard-library initial installer with dry run, collision refusal, preserved program files, exclusive file creation, and commit/digest provenance. Repeated installs are refused; reviewed three-way updates and ownership-aware removal are documented in [INSTALL.md](INSTALL.md).
- Check the frontmatter subset, duplicate keys/headings, versions/stages, actual template/link targets, workflow skill/profile references, critical permission assignments, and installed inventory drift. The default pack command includes static cases and negative validator/installer tests. The source repository CI runs that command; no vendor orchestration is added to the portable pack.
- Define the real-program setup record, two-client smoke cases, measurements, and exit/stop criteria in [pilot.md](docs/reference/pilot.md). Live behavior and real program approvals remain unverified until observed; static validation does not certify model adherence.

Validation: `python3 scripts/check-pack.py`. Updates must also run consuming-repo checks and the affected pilot cases; no consuming program is configured by this source change.
