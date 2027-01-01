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
type: prd                    # required by OKF: vision | prd | requirements | architecture | design | design-system | data-model | threat-model | guidelines | decision | contract | nfr | task | runbook | rollback | postmortem | evaluation | context | index | wiki | solution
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

### Unresolved assumptions

Use `x-sdlc-assumptions: [D-INTERFACE]` on a document with an explicit `x-sdlc-work`. Each ID identifies a pending decision affecting all tasks in that work item. Use task-level `x-sdlc-blocked-by` for a narrower dependency. Record the proposed choice, supporting source or missing evidence, impact, owner when known and question to resolve. A proposal cannot serve as approval. Resolve the exact decision in scope, refresh affected documents and obtain fresh approval when content changes.

### Task DAG extensions (`type: task`)

Per-task spec files (and structured task batches) use OKF's `x-sdlc-*` extension namespace so the stdlib `work_graph.py` helper can compute `next`, `coverage`, `impact`, and Mermaid views without external YAML libraries:

- `x-sdlc-id`: unique task ID (e.g. `TASK-CHK-01-01`)
- `x-sdlc-kind`: `skeleton` | `dev` | `qa` | `gate` | `docs`
- `x-sdlc-track`: `backend` | `web` | `mobile` | `data` | `infra` | `qa` | `fullstack`
- `x-sdlc-task-status`: `outline` | `draft` | `ready` | `in_progress` | `in_review` | `changes_requested` | `blocked` | `done` | `withdrawn` (`outline` marks rolling-wave tasks held out of `next` until detailed to `ready`)
- `x-sdlc-strict`: optional `true` to promote strict traceability and ID-hygiene warnings in this document to validation errors
- `x-sdlc-priority`: optional `high` | `medium` | `low` (defaults to `medium`; used by `work_graph.py next` alongside `parallel_safe` and `unblocks_count`)
- `x-sdlc-depends-on`: list of upstream task IDs (must form an acyclic DAG)
- `x-sdlc-covers`: list of requirement (`R-`), scenario (`SC-`) and test-case (`TC-`) IDs proven by this task. Include the IDs in referenced QA rows and in the executable tests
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

## Artifact roles

Use the [artifact policy](../../skills/project-memory/references/artifacts.md) for profile fields, optional decisions and multiple roles. Add `x-sdlc-artifacts` as a list when the OKF type is broader than its purpose, for example `[test-strategy, test-plan]` on a QA document. Preserve the native type of PRD and requirements files so acceptance links resolve. Use `x-sdlc-needs` for changes such as a new integration or reviewed prototype. Attach owner evidence and a revisit point to optional deferrals.

For prototype documents, `x-sdlc-views` lists selected stable view IDs and `x-sdlc-mockup` points to the local suite. Follow the [suite contract](../../skills/create-mockup/references/suite.md).

## Verification fields

For a stable upstream document linked to delivery (including `type: decision` ADRs), each approval in `verified` records `by`, `at`, `revision` and `evidence`. Obtain the content digest for `revision` from `work_graph.py validate --compact`. Keep lifecycle `status` and `verified` approvals strictly in YAML frontmatter (never duplicated in body `- **Status:**` / `- **Approval evidence:**` lines) so promoting a document to `status: stable` never self-invalidates its approval digest. When a new ADR supersedes an earlier one, list the replaced ADR ID/path in `x-sdlc-supersedes` and mark the earlier ADR `status: deprecated` with `x-sdlc-superseded-by`. The definition of done declares required test IDs as a nonempty list in `x-sdlc-required-checks` (default `[test:repo]`). See [candidate verification](../../skills/project-memory/references/verification.md) for the distinction between an approved specification and a verified checkout.

## Delivery tiers and enforced traceability

`context/definition-of-done.md` records `- **Delivery tier:** S | M | L` (absent or unknown keeps the default behaviour). The helpers compute two traceability checks for every repo and report them once a tier is set:

- **PRD acceptance coverage:** each `AC-NN` row in a `type: prd` acceptance table must appear in the `Traces to` column of an active requirement row in a feature spec (`type: requirements` or `feature-spec`), or on its `**PRD acceptance covered:**` line (a `| **PRD ACs covered** | … |` header row also counts). A feature scopes plain `AC-NN` to the PRDs in its `sources:` (or the only PRD); `<PRD-ID>.AC-NN` names one explicitly. `work_graph.py coverage` reports `prd_acceptance` (`uncovered`, `enforced_uncovered`, `unscoped`).
- **Coverage categories:** each `Core` row of a spec's or task's tiered coverage checklist names an `SC-` scenario or a reason (`n/a — <reason>`); each `Extended` row names a scenario, a reason, or `n/a`. Reported as `category_gaps`; in Tier L a feature spec without the checklist is itself a gap.

A gap is enforced once its spec is `review` or `stable`, or a task covering it is `ready` or later. Tiers S and M show gaps as `validate` warnings and closeout notes. Tier L behaves as `--strict` everywhere (validate and `doctor.py closeout`) and makes enforced gaps blocking closeout items (`PRD_AC_NOT_COVERED`, `COVERAGE_CATEGORY_GAPS`); it also warns when a feature has no QA or gate task. `work_graph.py index --doc <path>` writes a generated PRD and feature table (status, requirement count, tasks done, acceptance covered) between `<!-- ai-sdlc:index:start -->` / `<!-- ai-sdlc:index:end -->` markers so totals are never kept by hand.

## Anti-shortcut and trust rules

Validated mechanically in consuming repos by `python3 .agents/skills/project-memory/scripts/work_graph.py validate`:

1. **No self-certification:** An agent leaves `status: draft` or `status: review` and `verified: []`. Only human confirmation (per `context/decision-rights.md`, supporting both `solo-small-team` and `enterprise-multi-role` modes) populates `verified` and promotes a document to `status: stable`.
2. **No placeholders in `stable` docs:** Unfilled angle-bracket prompts (`<title>`), `TBD`, or `(none yet)` fail validation on any `status: stable` document.
3. **Explicit `n/a` with reason:** Keep every template heading. Unused sections are marked `n/a — <reason>`, never silently deleted.
4. **Freshness (`stale_after`):** Expired `stale_after` dates surface as warnings/stale diagnostics so runbooks, evaluations, and context never rot silently.
5. **Evidence before `done`:** A task with `x-sdlc-task-status: done` fails validation if `x-sdlc-evidence` is empty or if an open `S1`/`S2` bug or blocker references it in `project-memory`.
