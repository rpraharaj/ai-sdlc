# Documentation index

Wave 0–3 (pack files) are in the tree: context, skills, agents, playbooks, workflows, pointer adapters, static evals. Observed two-client behavior is still on the consuming program; use the pilot record below.

## Start here

1. [Interactive Visual Guide](guide.html) — offline single-file HTML walkthrough (decision wizard, interactive install command builder, 4-layer + Two-Graph architecture, searchable 81-skill catalog, power-user tips, and troubleshooting).
2. [How to use this pack](how-to-use.md) — install, fill context, run a skill, open your playbook. External changes: [CONTRIBUTING.md](../CONTRIBUTING.md).
3. [PRD](prd/2026-08-18-ai-sdlc-pack.md) — why this pack exists and what success is.
4. [Architecture](architecture/operating-system.md) — four layers, no hosted runtime.
5. [Design](design/2026-08-18-portable-pack.md) — source tree, `.agents/skills/` install, adapter policy.
6. [Plan: adopt edsure and PCM practices](plans/2026-12-adopt-edsure-pcm.md) — phased framework upgrade (implemented).
7. [Plan: Phase 8 records and Tier L](plans/2026-12-records-and-tier-l.md) — gate fixes, richer records, opt-in edsure-depth profile (implemented).

## Reference (one home per topic)

| Topic | File |
| --- | --- |
| Rules that apply everywhere | [principles](reference/principles.md) |
| Any-tool constraint | [portability](reference/portability.md) |
| Context / skills / agents / workflows | [layers](reference/layers.md) |
| How to write a skill | [skill-standard](reference/skill-standard.md) |
| OKF-aligned document & task DAG standard | [document-standard](reference/document-standard.md) |
| Two-Graph & project memory architecture | [graphs-and-memory](reference/graphs-and-memory.md) |
| Nine permission profiles | [agent-standard](reference/agent-standard.md) |
| Markdown workflows | [workflow-standard](reference/workflow-standard.md) |
| What files hand off to what | [artifact-chain](reference/artifact-chain.md) |
| What to build, in what wave | [catalog](reference/catalog.md) |
| Who runs what | [role-cards](reference/role-cards.md) |
| How to introduce this to a program | [rollout](reference/rollout.md) |
| Pilot cases, evidence, exit and stop criteria | [pilot](reference/pilot.md) |
| README positioning and search-discovery follow-ups | [search discovery](reference/search-discovery.md) |
| Who owns and versions the pack | [governance](reference/governance.md) |

## Implemented in this repo

- `context/` — Wave 0 templates (5 OKF `type: context` docs + `resources.yaml` registry for MCPs, CLIs, `package_registries`, `stack_boundaries`, datastores, contracts, design systems, observability/flags, sibling repos, and reference artifacts)
- `skills/` — full standalone catalog (82 skills: onboarding, design system, HTML mockups, data modeling, thin delivery dispatch, living `project-wiki`, visual `command-center`, program, recovery, and core engineering) plus 6 stdlib helpers (`scan_repo.py`, `memory.py`, `work_graph.py`, `acceptance_guard.py`, `doctor.py`, `dashboard.py`)
- `agents/` — nine permission profiles + six optional personas
- `playbooks/` — nine role cards
- `workflows/` — eight Markdown workflows (including `idea-to-production` and `onboard-repo`)
- `adapters/` — eight pointer adapters (Antigravity, Claude, Codex, Copilot, Cursor, Gemini, Kiro, generic)
- `evals/` — fixtures + `cases.json` (82 static eval cases) + opt-in live trigger/behavioral benchmark suite (`evals/live/`, `scripts/run-live-evals.py`)
- `templates/consuming-AGENTS.md`, `templates/docs-index.md`, `INSTALL.md`, `scripts/pack_files.py`, and non-overwriting `scripts/install-pack.py` (`--preset`, `--adapter`, `--with-hooks`, `--skip-existing-skills`, `--plan-update`, `--accept-local`)
- `scripts/test-check-pack.py`, `scripts/test-project-memory.py`, `scripts/test-scan-repo.py`, `scripts/test-work-graph.py`, `scripts/test-acceptance-guard.py`, `scripts/test-doctor.py`, `scripts/test-command-center.py`, `scripts/test-check-mockups.py`, `scripts/test-gate-selftest.py`, `scripts/test-delivery-loop.py`, `scripts/test-records-loop.py`, `scripts/test-tier-l.py`, and `scripts/test-crm-pilot-enhancements.py` — automated validator, installer, gate self-test, delivery-loop, records-to-task gate, Tier L, CRM pilot enhancement, and helper test suites (208 tests)

## Not in this tree yet

Generated per-client skill copies (forbidden). A marketplace.
