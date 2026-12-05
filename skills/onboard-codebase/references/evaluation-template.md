---
type: evaluation
title: "Project baseline evaluation: <repo or scope>"
description: "<deterministic codebase graph, God Nodes, CI drift, health risks, and context drafts>"
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [onboarding, architecture]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Project baseline evaluation: <repo or scope>

Keep every heading. Write `n/a` when unused. Tag every discovered claim `EXTRACTED` (parsed from files), `INFERRED` (reasoned, needs human confirmation), or `AMBIGUOUS` (conflicting or missing, must be resolved by owner).

- **Date:** YYYY-MM-DD
- **Revision:** `<git commit SHA>`
- **Scope:** `.` (or `<subdir>`)
- **Status:** `draft` (until owner reviews and `setup-context` certifies context)

## System & workspace topology

- **Repo shape:** monolith / monorepo / service in polyrepo (`EXTRACTED` or `INFERRED`)
- **Languages & runtimes:** …
- **Existing doc homes preserved:** …
- **Generated / do-not-edit paths:** …

| Package / service | Path | Manifest | Primary role | Nested `AGENTS.md` needed? | Confidence |
| --- | --- | --- | --- | --- | --- |
| | | | | yes / no | EXTRACTED |

## Structural graph & blast radius

Paste the Mermaid area/module diagram from `scan_repo.py mermaid` here.

### God Nodes (highest fan-in)

| Module | Area | In-degree | Why it matters | Confidence |
| --- | --- | --- | --- | --- |
| | | | | EXTRACTED |

### Subsystem clusters & surprising cross-boundary edges

- **Clusters:** …
- **Surprising edges:** … (or `none detected`)

## Schemas, contracts & external boundaries

- **Local schemas / migrations / specs:** …
- **External services / polyrepo dependencies:** … (`INFERRED` / `AMBIGUOUS`)

## Commands & CI-vs-README drift

| Check | Working directory | Observed command | Source | Status | Confidence |
| --- | --- | --- | --- | --- | --- |
| Install | `.` | `(unknown)` | | not run | |
| Test | `.` | `(unknown)` | | not run | |
| Lint | `.` | `(unknown)` | | not run | |
| Typecheck | `.` | `(unknown)` | | not run | |
| Build | `.` | `(unknown)` | | not run | |

- **Drift findings:** list any mismatch between CI configs and README (`AMBIGUOUS`).

## Engineering health & risk signals

- **Untested areas:** …
- **High-churn hotspots:** …
- **Missing CI / release path:** …
- **Other observed risks (cite files):** …

## Proposed context drafts & human gaps

Summarize what can be pre-filled from evidence and list only the `INFERRED` / `AMBIGUOUS` items for `setup-context`:

- **Draft glossary candidates (term → source file → status):** …
- **Draft systems of record (observed tools):** …
- **Draft environments (observed IaC/deploy configs):** …
- **Needs human input (cannot infer from code):** governance mode (solo/small-team vs enterprise), decision owners, approval home, tracker/observability URLs, forbidden term confusions.

## Next

1. Review this evaluation and run `setup-context` to certify `context/*.md` and `AGENTS.md`.
2. Hand discovered check commands to `verifier` to record baseline pass/fail on a clean checkout.
