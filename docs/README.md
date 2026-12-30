# Documentation index

**Maintaining the toolbox?** Start with the [framework handbook](maintainers/README.md), [offline explorer](maintainers/explorer.html) or [December assessment](maintainers/reviews/2026-12/assessment.md). These describe the source pack and stay outside product installs.

**Using the pack in an application?** Start with the installation walkthrough below. See [pilot results](reference/pilot-results.md) for the scope and limitations of existing experiments.

## Start here

1. [Interactive Visual Guide](guide.html) — offline single-file HTML walkthrough (decision wizard, interactive install command builder, 4-layer + Two-Graph architecture, searchable skill catalog, power-user tips, and troubleshooting).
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
| Design and verify UI prototypes | [Mockup quality](reference/mockup-quality.md) |
| What files hand off to what | [artifact-chain](reference/artifact-chain.md) |
| What to build, in what wave | [catalog](reference/catalog.md) |
| Who runs what | [role-cards](reference/role-cards.md) |
| How to introduce this to a program | [rollout](reference/rollout.md) |
| Pilot cases, evidence, exit and stop criteria | [pilot](reference/pilot.md) |
| README positioning and search-discovery follow-ups | [search discovery](reference/search-discovery.md) |
| Who owns and versions the pack | [governance](reference/governance.md) |

## Implementation and tests

The [context templates](../context/README.md), [skill source](../skills/README.md), [agent profiles](../agents/README.md), [role cards](../playbooks/README.md), [workflows](../workflows/README.md) and [adapter inventory](../adapters/README.md) are the source for distribution. The [installer](../scripts/install-pack.py) selects files using the [preset manifest](../scripts/pack_files.py).

The [component map](maintainers/component-map.md) links the installer, context templates, helper modules, permission profiles, adapters, workflows and evaluation tools. The [catalog](reference/catalog.md) explains each skill. For current preset membership use the [generated tables](../README.md) or the interactive guide.

Run `python3 scripts/check-pack.py` locally for current source checks. Historical counts and coverage gaps belong in [dated reviews](maintainers/reviews/2026-12/coverage-matrix.md).
