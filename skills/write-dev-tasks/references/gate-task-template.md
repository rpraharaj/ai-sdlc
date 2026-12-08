---
type: task
title: "<Release or feature QA gate>"
description: "Final QA / release gate proving Must coverage, zero pending tests, clean acceptance guard, and ready-to-merge verdict."
status: draft
tags: [qa, gate]
sources:
  - path: "<requirements-or-batch-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "TASK-<AREA>-GATE"
x-sdlc-work: "<work-or-issue-id>"
x-sdlc-kind: "gate"
x-sdlc-track: "qa"
x-sdlc-priority: "high"
x-sdlc-phase: "<phase-or-release>"
x-sdlc-task-status: "draft"
x-sdlc-depends-on: []
x-sdlc-covers: []
x-sdlc-files-to-touch: []
x-sdlc-evidence: []
---

# <TASK-ID> — <Release or feature QA gate>

Keep every heading. Write `n/a — <reason>` when a section does not apply.

## 1. Gate scope

- **Upstream tasks gated (`x-sdlc-depends-on`):** <list every implementation task covered by this gate>
- **Target slice / release:** <name or revision>

## 2. Mechanical gate checklist

- [ ] `work_graph.py validate --strict` exits 0
- [ ] `work_graph.py coverage --strict` shows 0 uncovered Must requirements, 0 untested Must requirements, and 0 `must_static_only` source-grep-only tests (or every gap has an explicit `fix now` / `defer` / `withdraw` / `accept` decision)
- [ ] `acceptance_guard.py check --base <base>` reports 0 violations
- [ ] `acceptance_guard.py pending-summary` reports 0 remaining pending tests and no silent conditional skips hiding required suites for gated tasks/requirements
- [ ] If the product has a UI: entry-to-exit walkthrough from signed-in `/` across all primary nav routes confirms shell/auth chrome is intact and zero stale scaffold copy (*"later slices"*, *"coming soon"*) remains
- [ ] `doctor.py closeout --strict` is `clean`
- [ ] `ready-to-merge` printed **Ready** for the exact candidate revision and recorded a `review` record in project memory

## 3. Gap triage

| ID / finding | Category | Decision (`fix now` / `defer` / `withdraw` / `accept`) | Owner & evidence |
| --- | --- | --- | --- |
| | | | |

## 4. Evidence & sign-off

- **Commands & outputs:** <paste exact commands, exit codes, and summary counts>
- **Human sign-off (per `context/decision-rights.md`):** <owner + date + link, or pending>
