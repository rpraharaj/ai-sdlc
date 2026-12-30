---
name: onboard-codebase
description: >
  Evaluate an existing repo read-only with a dependency graph (God Nodes,
  clusters, CI drift, risks) and draft context/AGENTS.md proposals. Use when
  onboarding or mapping an existing or legacy codebase. Do not edit code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.2.0"
  stage: "40-build"
---

# Onboard codebase

Evaluate an **existing repository** from observed evidence so humans and agents can work safely without guessing architecture, blast radius, or commands. This is not `start-project` (empty repo) and not `implement-change`.

Do not edit product code. Do not read secret files or invent missing owners, environments, or SLOs.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Quick shallow map of a small repo | `explore-codebase` |
| Empty repo with no app yet | `start-project` |
| How one specific feature works | `explain-code` |
| Ready to interview the owner and certify context files | `setup-context` |
| Shape a change in a mapped repo | `shape-work` |

## Required inputs

- An existing codebase with files you can read
- Scope decision for large monorepos: full repository or one target subdirectory (`--scope <path>`)
- Existing `AGENTS.md` and `context/` files if present (read to preserve, never overwrite)

If the repository has no runnable product code yet, **stop** and route to `setup-context` or `start-project`.

## Human decisions (do not invent)

- Whether to onboard the entire repository now or scope to one service/package first
- Resolving CI-vs-README command drift or conflicting existing docs
- Certifying any `INFERRED` or `AMBIGUOUS` domain terms, boundaries, or owners

## Procedure

Use [project memory](../project-memory/SKILL.md) to check for an existing baseline record before scanning. Run the scanner read-only in an `explore` session; hand persistence of the evaluation report and drafts to `planner`, and baseline command execution to `verifier`.

1. For a first-session routing check, `scan_repo.py probe` uses ignored-path rules and file names only. An uncertain result needs read-only inspection before setup or scaffolding. A manifest can indicate an existing project without proving it runs. Check size and structure. If the repo is a multi-package monorepo, ask whether to scan the whole tree or start with one target area (`--scope <subdir>`).
2. Run the deterministic read-only graph scanner from the repo root (it automatically respects `.gitignore` and optional `.agentsignore` while never reading secrets):
   - `python3 .agents/skills/onboard-codebase/scripts/scan_repo.py report` (add `--scope <subdir>` when area-scoped; pass `--cache .agents/cache/repo-graph.json` to reuse an existing cache — keep `.agents/cache/` in `.gitignore` so local caches are never committed).
   - For a compact, token-budgeted symbol outline ranked by Personalized PageRank around key files or the whole repo, run `python3 .agents/skills/onboard-codebase/scripts/scan_repo.py map [--focus <paths...>] --budget 2048`.
   - If the repo already maintains `graphify-out/GRAPH_REPORT.md` or an architecture doc, read it as supplemental input and verify claims against the tree.
3. Inspect the scanner output and read only the key entry points, manifests, tooling/config files (`important_configs`), CI configs, and schemas it identifies:
   - **God Nodes** (highest fan-in modules = blast-radius hotspots)
   - **Subsystem clusters** and **surprising cross-boundary connections**
   - **CI vs README command drift**, **untested areas**, **generated/do-not-edit paths**, and **Git churn hotspots**
   - **Non-secret resource clues for `context/resources.yaml`:** database/event schemas (`migrations/`, `schema.prisma`, `.proto`, SQL), `docker-compose` / local boot & seed scripts, OpenAPI/GraphQL/Postman collections, Storybook/design tokens, feature-flag config files, existing `docs/` artifacts, and server *names* in repo MCP config files (such as `.mcp.json`) — never reading `.env` or secret values
4. Tag every discovered fact with its epistemic confidence:
   - `EXTRACTED` — parsed directly from code, manifests, schemas, or CI
   - `UNKNOWN` — computed or unresolved imports and ambiguous providers. Check manually before relying on impact output.
   - `INFERRED` — reasoned from naming, docs, or comments (needs human review)
   - `AMBIGUOUS` — conflicting or missing evidence (blocks certification until a human resolves it)
5. Open [references/evaluation-template.md](references/evaluation-template.md). Draft the **Project Baseline Evaluation** and concrete proposals for:
   - Root `AGENTS.md` (and nested package `AGENTS.md` for distinct monorepo packages)
   - Pre-filled drafts of `context/glossary.md`, `context/systems-of-record.md`, `context/resources.yaml` (non-secret pointers with safe `read-only` / `prod_rule: human-only` recommendations), `context/definition-of-done.md`, `context/environments.md`, and open gaps for `context/decision-rights.md`
6. Hand off to `planner` to save the evaluation report (without overwriting existing product docs), then run `setup-context` to certify `INFERRED` and `AMBIGUOUS` items with the owner, bootstrap the Day-1 Living Project Wiki Spine (`project-wiki`: `docs/wiki/index.md`, `capabilities/_index.md`, `personas/engineering.md`, and top 1–3 critical capabilities with `[EXTRACTED]`/`[INFERRED]` tags), refresh the visual Command Center (`command-center` `dashboard.py build --compact` when installed) so the owner can browse God Nodes, clusters, CI drift, and the Project Wiki visually, and optionally `verifier` to run discovered baseline checks.

## Output

- Path: `docs/architecture/baseline-evaluation.md` (or the repo's existing architecture home; reply-only in a read-only `explore` session)
- Template: [references/evaluation-template.md](references/evaluation-template.md)

## Quality bar

- [ ] Every command, package, schema, and God Node cites a real file path in the repository
- [ ] Every drafted context fact is tagged `EXTRACTED`, `INFERRED`, or `AMBIGUOUS`
- [ ] CI-vs-README drift, untested areas, and generated paths are called out explicitly
- [ ] No secret files were read and no invented owners, SLOs, or environments appear
- [ ] Existing `AGENTS.md`, `docs/`, and `context/` rules are preserved

## Done

1. Evaluation report path (or full draft if read-only)
2. Top God Nodes, cluster summary, and count of `EXTRACTED` / `INFERRED` / `AMBIGUOUS` items
3. Next skill: `setup-context` to certify the drafted context, then `verifier` for baseline checks
