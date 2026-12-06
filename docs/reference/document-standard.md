# Document standard (OKF-aligned)

Project documents produced by this pack in a consuming repository (`docs/**` and `context/*.md`) follow the **Open Knowledge Format (OKF)** — plain Markdown files with standard YAML frontmatter — so both humans and AI agents can traverse, trust, and mechanically validate them without a database or proprietary SDK.

*(Note: Skill files under `.agents/skills/*/SKILL.md` follow the [Agent Skills specification](skill-standard.md), not OKF.)*

## OKF bundle layout

A consuming repo's `docs/` directory is a traversable OKF knowledge bundle:

- `docs/index.md` — bundle entry point listing canonical artifact homes (starter: `templates/docs-index.md`), including optional living homes for `docs/wiki/index.md`, `docs/discover/vision.md`, `DESIGN.md` / `docs/ui/design-system.md`, `docs/data/logical-model.md`, `docs/security/threat-model.md`, and `docs/engineering/dev-guidelines.md`.
- Every artifact uses relative Markdown links (path-as-ID) to upstream and downstream documents.

## Standard frontmatter

Every enterprise artifact template starts with OKF-conformant YAML frontmatter:

```yaml
---
type: prd                    # required by OKF: vision | prd | requirements | architecture | design | design-system | data-model | threat-model | guidelines | decision | contract | nfr | task | runbook | rollback | evaluation | context | index | wiki | solution
title: "Checkout v2"         # human-readable title
description: "Short abstract for agent relevance filtering."
status: draft                # outline | draft | review | stable | deprecated | archived | withdrawn
stale_after: "2027-01-01"    # optional ISO 8601 date for freshness checks (recommended for runbooks, context, evaluations, NFRs)
tags: [checkout, payments]   # optional domain/subsystem labels
sources:                     # optional upstream provenance
  - path: docs/discover/2026-10-01-checkout.md
    revision: "<git-sha>"
generated:                   # present when drafted by an agent
  by: "ai-session"
  at: "2026-10-02"
verified: []                 # human attestation entries: [{by: "<owner>", at: "YYYY-MM-DD", evidence: "<link-or-ref>"}]
x-sdlc-id: "PRD-CHK-01"      # OKF x- extension namespace for SDLC metadata
x-sdlc-work: "issue:CHK-42"  # shared work ID linking to project-memory
---
```

### Task DAG extensions (`type: task`)

Per-task spec files (and structured task batches) use OKF's `x-sdlc-*` extension namespace so the stdlib `work_graph.py` helper can compute `next`, `coverage`, `impact`, and Mermaid views without external YAML libraries:

- `x-sdlc-id`: unique task ID (e.g. `TASK-CHK-01-01`)
- `x-sdlc-kind`: `skeleton` | `dev` | `qa` | `gate` | `docs`
- `x-sdlc-track`: `backend` | `web` | `mobile` | `data` | `infra` | `qa` | `fullstack`
- `x-sdlc-task-status`: `draft` | `ready` | `in_progress` | `in_review` | `changes_requested` | `blocked` | `done` | `withdrawn`
- `x-sdlc-strict`: optional `true` to promote strict traceability and ID-hygiene warnings in this document to validation errors
- `x-sdlc-priority`: optional `high` | `medium` | `low` (defaults to `medium`; used by `work_graph.py next` alongside `parallel_safe` and `unblocks_count`)
- `x-sdlc-depends-on`: list of upstream task IDs (must form an acyclic DAG)
- `x-sdlc-covers`: list of requirement (`R-`) or scenario (`SC-`) IDs proven by this task
- `x-sdlc-files-to-touch`: expected repository-relative paths (used to verify parallel-track safety and goal-backward artifact existence)
- `x-sdlc-key-links`: optional list of critical wiring edges (`"src/router.py -> src/billing.py"`) verified mechanically by `work_graph.py analyze`
- `x-sdlc-updates`: optional list of canonical living doc/wiki paths updated by a brownfield Delta Spec (checked by `work_graph.py validate`)
- `x-sdlc-applies-to`: optional list of file globs (`"src/payments/**"`, `"**/*.sql"`) on guidelines, specs, contracts, or `type: solution` notes so `work_graph.py context-for <paths...>` attaches them automatically when touching matching code
- `x-sdlc-evidence`: recorded commit SHAs, captured check commands/outputs, or report paths (required for `done`)

## Requirement, scenario, and test-case ID grammar

Both short legacy IDs and area-qualified IDs are valid across specs, task `covers` lists, and test references:

- **Requirements:** `R-<AREA>-NNN` (preferred for multi-module specs, e.g. `R-AUTH-001`) or legacy `R-1` / `R-001`.
- **Scenarios:** `@SC-<AREA>-NN` (e.g. `@SC-AUTH-01`) or legacy `@SC-01`.
- **Test cases:** `TC-<TASK-ID>-NN` (e.g. `TC-TASK-CHK-01-01`) or legacy `TC-01`.
- **Requirement lifecycle statuses:** active (default), `outline` (early placeholder before full drafting), and `withdrawn` (retired requirement; marked via a `withdrawn` status cell, struck-through ID, `@withdrawn` tag, or `## Withdrawn` section).
- **Never reuse withdrawn IDs:** Once an ID is withdrawn, it is excluded from coverage gaps and must never be reassigned. Duplicate active IDs and reused withdrawn IDs emit warnings by default, and fail validation under `--strict` or `x-sdlc-strict: true`.

## Anti-shortcut and trust rules

Validated mechanically in consuming repos by `python3 .agents/skills/project-memory/scripts/work_graph.py validate`:

1. **No self-certification:** An agent leaves `status: draft` or `status: review` and `verified: []`. Only human confirmation (per `context/decision-rights.md`, supporting both `solo-small-team` and `enterprise-multi-role` modes) populates `verified` and promotes a document to `status: stable`.
2. **No placeholders in `stable` docs:** Unfilled angle-bracket prompts (`<title>`), `TBD`, or `(none yet)` fail validation on any `status: stable` document.
3. **Explicit `n/a` with reason:** Keep every template heading. Unused sections are marked `n/a — <reason>`, never silently deleted.
4. **Freshness (`stale_after`):** Expired `stale_after` dates surface as warnings/stale diagnostics so runbooks, evaluations, and context never rot silently.
5. **Evidence before `done`:** A task with `x-sdlc-task-status: done` fails validation if `x-sdlc-evidence` is empty or if an open `S1`/`S2` bug or blocker references it in `project-memory`.
