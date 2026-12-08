---
name: project-wiki
description: >
  Create and sync the living Project Wiki (docs/wiki/) with capability
  guides, BR-* business rules, Mermaid diagrams, and persona guides. Use on
  onboarding, after feature/rule changes, or when asked to document how the
  product works.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "70-govern"
---

# Project wiki

Maintain a **living, current-state Project Wiki** under `docs/wiki/` that explains what the product actually does today, for whom, and under what business rules (`BR-*`). Unlike dated delivery PRDs or designs (`docs/prd/`, `docs/design/`), the wiki always reflects **current reality**, stays visual with Mermaid diagrams, links instead of duplicating `context/` or `docs/`, and is updated **automatically** by agents as the project evolves.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Propose a new upcoming feature or scope | `write-prd` or `shape-work` |
| Technical API reference or README setup only | `write-docs` |
| Sticky architecture choice with options/trade-offs | `record-decision` (ADR) |
| Deep codebase dependency & God Node audit | `onboard-codebase` first, then bootstrap this wiki |
| Release changelog from commit range | `ship-notes` (pair with Wiki Release Sync here) |

## Required inputs

- Repository root, `AGENTS.md`, and `context/` (when present).
- For **Bootstrap (existing repo)**: `onboard-codebase` output (or direct inspection of routes, handlers, domain modules, schemas, and tests).
- For **Sync (ongoing change)**: `git diff` / changed files and `work_graph.py validate` (`stale_sources` output).

## Human decisions (do not invent)

- Never mark a `Planned` capability `Live` until verified code exists; use `Beta / Flagged (<flag>)` when gated behind a feature flag.
- On existing (brownfield) repos, tag reverse-engineered business rules `[EXTRACTED]` (proven by code/tests) or `[INFERRED — verify with SME]` (intent needs human confirmation). Never flip a brownfield capability page to `status: stable` without human SME verification of `INFERRED` rules.
- Never duplicate `context/glossary.md`, `docs/data/logical-model.md`, `docs/adr/`, or `docs/runbooks/` — link to them as their single home.
- Never invent personas, KPIs, SLAs, or customer behavior not grounded in code or approved specs.

## Procedure

Choose the mode matching the project's lifecycle stage (and keep `docs/wiki/` updated automatically — never wait to be asked when a behavioral change ships):

1. **Seed Mode (New / Greenfield Repo — at `setup-context` or `write-prd`):**
   - Create `docs/wiki/index.md` from [references/wiki-index-template.md](references/wiki-index-template.md) and `docs/wiki/capabilities/_index.md` from [references/capability-index-template.md](references/capability-index-template.md).
   - Mark planned capabilities **`Planned`** — never describe unbuilt features as working today.
   - Leave persona guides and capability pages that do not exist yet as plain backticked paths, never as Markdown links; `work_graph.py validate` fails on links to missing files. Turn a path into a link in the same change that creates the page.
   - Link `docs/wiki/index.md` from `docs/index.md` (when present).

2. **Bootstrap Mode (Existing / Brownfield Repo — "Day-1 Spine + Touch-to-Document"):**
   - Run **before** building new features (right after `onboard-codebase` + `setup-context`).
   - Create `docs/wiki/index.md` (high-level overview + Mermaid system context diagram), `docs/wiki/capabilities/_index.md` (all discovered capability areas), and `docs/wiki/personas/engineering.md` from [references/persona-guide-template.md](references/persona-guide-template.md).
   - Deep-document the **top 1–3 critical/active capabilities** using [references/capability-template.md](references/capability-template.md) (one file per capability: `docs/wiki/capabilities/<slug>.md` to avoid team merge conflicts), listing exact code/test paths under `sources:` in OKF frontmatter (omit `revision:` on fast-changing code/test paths so `work_graph.py` checks Git ancestry and working-tree edits automatically without double-commit SHA churn, or run `work_graph.py sync-sources --apply` when pinned SHAs need refreshing), and tagging each business rule (`BR-<CAP>-01`) `[EXTRACTED]` or `[INFERRED — verify with SME]`.
   - Leave untouched legacy areas as `Undocumented` in `capabilities/_index.md` until first touched (**Touch-to-Document**: whenever an agent later edits an `Undocumented` area, automatically document that capability as part of the change).

3. **Automatic Sync Mode (Ongoing Feature Changes, Flag Rollouts, Reverts & Deprecations):**
   - Run `python3 .agents/skills/project-memory/scripts/work_graph.py validate --compact` to detect any `docs/wiki/**` page listed in `stale_sources` (catches both uncommitted edits and non-AI teammate commits!).
   - **Normal feature / behavior / `BR-*` change:** automatically create or update the affected `docs/wiki/capabilities/<slug>.md` (flows, Mermaid diagram, `BR-*` rules, and `sources:` paths — omit `revision:` on fast-changing code/test paths or use `work_graph.py sync-sources --apply` so same-commit updates never trigger double-commit SHA churn), and update `capabilities/_index.md` (`Planned` → `Beta / Flagged (<flag>)` → `Live`) in the **same PR**. On the **first** capability flip from `Planned` to `Live`, also update `docs/wiki/index.md` (lifecycle stage and Mermaid system diagram) so the wiki home never stays frozen at *"Greenfield Seed"* / *"(planned)"*. At the end of each slice, `doctor.py closeout` reports `WIKI_NOT_SYNCED` while tasks are done but every capability is still `Planned`, and `WIKI_HOME_DRIFT` when capabilities are `Live` while `docs/wiki/index.md` still says planned.
   - **Pure internal refactor / dependency bump (zero user-facing or `BR-*` change):** skip prose churn; only update `sources[].path` if a referenced file moved or was renamed.
   - **Emergency P0 / production hotfix:** never block the outage fix on wiki prose — ship the fix and automatically capture a lightweight `project-memory` `issue` (`category: "tech_debt"`, `summary: "Sync docs/wiki/capabilities/<slug>.md for hotfix <sha>"`) so the next `resume` session catches up immediately.
   - **Rollback / `revert-change`:** revert or flip the affected capability status back from `Live` to `Planned` / `Rolled Back` so the wiki never claims reverted features exist.
   - **Deprecation / removal:** mark the capability `Deprecated (sunset: YYYY-MM-DD)` → `Archived` with a mandatory **"Replaced by"** pointer and update OKF `status: deprecated`.

4. **Persona & Release Sync Mode (MVP, Pre-Release, or Major Architecture Change):**
   - Generate or refresh role-tailored reading guides under `docs/wiki/personas/` (`product-and-business.md`, `engineering.md`, `qa-and-support.md`, and optional `end-user-guide.md`) from [references/persona-guide-template.md](references/persona-guide-template.md) strictly from **`Live`** capabilities.
   - Refresh `.agents/cache/command-center.html` via `command-center` (`dashboard.py build --compact`) when installed so the updated wiki, capability matrix, Mermaid flows, and `BR-*` explorer are immediately browsable visually.

## Output

- Path: `docs/wiki/index.md`, `docs/wiki/capabilities/_index.md`, `docs/wiki/capabilities/<slug>.md` (one file per capability), and `docs/wiki/personas/<persona>.md`.
- Templates: [references/wiki-index-template.md](references/wiki-index-template.md), [references/capability-index-template.md](references/capability-index-template.md), [references/capability-template.md](references/capability-template.md), and [references/persona-guide-template.md](references/persona-guide-template.md).

## Quality bar

- [ ] Every wiki page uses OKF v0.3 frontmatter (`type: wiki`) with accurate `sources:` paths and Git revisions for automatic drift detection.
- [ ] One file per capability (`docs/wiki/capabilities/<slug>.md`) — never one giant monolithic wiki file that causes team merge conflicts.
- [ ] Every capability clearly states its real lifecycle status (`Planned`, `Beta / Flagged`, `Live`, `Deprecated`, `Archived`, or `Undocumented`) — never claiming unbuilt or reverted features are live.
- [ ] Business rules use durable IDs (`BR-<CAP>-01`) with explicit code/test sources and `[EXTRACTED]` / `[INFERRED]` / `[CERTIFIED]` verification status.
- [ ] Key pages include Mermaid visual diagrams and link to `context/` and `docs/` without duplicating them; no secrets or PII appear.

## Done

1. List of created or synced `docs/wiki/` paths (and any `BR-*` rules added/updated or flagged `INFERRED` for SME review).
2. Confirmation that `work_graph.py validate` reports zero unexpected wiki `stale_sources` and `.agents/cache/command-center.html` was refreshed (when installed).
