# Documentation index

Wave 0–3 (pack files) are in the tree: context, skills, agents, playbooks, workflows, pointer adapters, static evals. Observed two-client behavior is still on the consuming program; use the pilot record below.

## Start here

1. [How to use this pack](how-to-use.md) — install, fill context, run a skill, open your playbook. External changes: [CONTRIBUTING.md](../CONTRIBUTING.md).
2. [PRD](prd/2026-08-18-ai-sdlc-pack.md) — why this pack exists and what success is.
3. [Architecture](architecture/operating-system.md) — four layers, no hosted runtime.
4. [Design](design/2026-08-18-portable-pack.md) — source tree, `.agents/skills/` install, adapter policy.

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

- `context/` — Wave 0 templates (OKF `type: context`, ontology-lite glossary, solo/enterprise governance modes)
- `skills/` — full standalone catalog (71 skills: onboarding, program, and core engineering) plus 4 stdlib helpers (`scan_repo.py`, `memory.py`, `work_graph.py`, `acceptance_guard.py`)
- `agents/` — nine permission profiles + six optional personas
- `playbooks/` — nine role cards
- `workflows/` — eight Markdown workflows (including `idea-to-production` and `onboard-repo`)
- `adapters/` — eight pointer adapters (Antigravity, Claude, Codex, Copilot, Cursor, Gemini, Kiro, generic)
- `evals/` — fixtures + `cases.json` (37 static eval cases)
- `templates/consuming-AGENTS.md`, `templates/docs-index.md`, `INSTALL.md`, `scripts/pack_files.py`, and non-overwriting `scripts/install-pack.py` (`--preset`, `--adapter`, `--plan-update`)
- `scripts/test-check-pack.py`, `scripts/test-project-memory.py`, `scripts/test-scan-repo.py`, `scripts/test-work-graph.py`, and `scripts/test-acceptance-guard.py` — automated validator, installer, and helper test suites

## Not in this tree yet

Generated per-client skill copies (forbidden). A marketplace. Live LLM eval harness.
