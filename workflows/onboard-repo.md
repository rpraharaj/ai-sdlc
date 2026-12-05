# onboard-repo

Evaluate an existing codebase, build a deterministic structural graph, and produce human-certified program context before changing product code.

## When to use

Adopting this pack in an existing or complex repository (monolith, monorepo, or multi-service) where `context/` is empty or stale.

## When not to use

Brand-new empty repository with no runnable app yet — use `idea-to-production`. A repo that is already mapped and has certified context — use `deliver-slice` or `shape-initiative`.

## Inputs

- An existing repository with files you can read
- Installed `.agents/skills/` and blank or partial `context/` templates
- Scope choice for large monorepos (full repo or one target package/service)

## Outputs

- Baseline evaluation report (`docs/architecture/baseline-evaluation.md`) with God Nodes, clusters, surprising edges, CI drift, and hotspots
- Certified `context/*.md` files, `context/resources.yaml` (non-secret MCP/CLI/datastore/contract/artifact pointers), and updated root (and optional package) `AGENTS.md`
- Baseline check results and seeded `project-memory` record

## Steps

1. Skill: `onboard-codebase`
   Agent profile: `explore`
   Stop if: no runnable product code exists (route to `idea-to-production`) or secret files would be read
2. **Human gate:** Owner reviews the baseline evaluation, resolves any `AMBIGUOUS` CI-vs-README drift or scope choice, and confirms whether to proceed with full or area-scoped context setup.
3. Skill: `setup-context`
   Agent profile: `planner`
   Stop if: owner has not chosen governance mode (`solo-small-team` vs `enterprise-multi-role`) or confirmed `INFERRED`/`AMBIGUOUS` terms and decision rights
4. **Human gate:** Owner certifies the drafted `context/*.md`, `context/resources.yaml` (allowed `mode` and `prod_rule: human-only`), and `AGENTS.md` updates (recording decision owners, approval home, and certified glossary terms).
5. Skill: `project-memory` (then bootstrap the Day-1 Living Project Wiki Spine via `project-wiki` — `docs/wiki/index.md`, `capabilities/_index.md`, `personas/engineering.md`, and top 1–3 critical capabilities tagged `[EXTRACTED]`/`[INFERRED]` — and run `command-center` `dashboard.py build --compact` so the owner gets an immediate visual Command Center at `.agents/cache/command-center.html`)
   Agent profile: `planner`
   Stop if: baseline revision or certified context paths are missing
6. Skill: `ready-to-merge` (optional baseline check run on the onboarding docs/context change, or hand discovered commands to `verifier` to confirm whether existing tests pass today)
   Agent profile: `verifier`
   Stop if: tests are claimed passing without actual command output

## Failure

Inventing owners, SLOs, or test commands → stop and mark `unknown` or `AMBIGUOUS`. Overwriting existing product docs or `AGENTS.md` rules → fail; preserve and merge.

## Done

- [ ] Deterministic codebase graph and baseline evaluation exist with cited file paths
- [ ] `context/decision-rights.md` records governance mode and real human owners
- [ ] `context/glossary.md`, `systems-of-record.md`, `resources.yaml`, `definition-of-done.md`, and `environments.md` are filled from evidence or marked `unknown`/`n/a`/`[]`
- [ ] Existing `AGENTS.md` rules and doc homes were preserved
- [ ] Baseline revision and context artifacts are linked in `project-memory`
