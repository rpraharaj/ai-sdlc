---
type: runbook
title: "CI/CD and release plan: <slug>"
description: "Minimal CI verification gates, release promotion path, secret names, and planted-failure gate self-test."
status: draft
tags: [ci-cd, ops, release]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "OPS-CICD-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Minimal CI/CD & release plan

Keep every heading. Write `n/a — <reason>` when unused. Never place secret values in this document.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Chosen CI provider:** `<human-selected>` (or `n/a` — local-only)
- **Chosen release / deploy target:** `<human-selected>` (or `n/a` — library / local CLI)
- **Production deploy authority:** `<role from context/decision-rights.md>`

## CI verification gates

| Job | Trigger | Working directory | Exact command (matches `AGENTS.md`) | Required for merge? |
| --- | --- | --- | --- | --- |
| | PR / push | `.` | | yes / no |

## Release & promotion path

1. **Candidate verification:** `ready-to-merge` on clean candidate commit + `build-regression-pack`
2. **Human go/no-go:** recorded per `context/decision-rights.md`
3. **Release / deploy command or workflow:** `<command or workflow file>`
4. **Spoken rollback sentence:** `<how a human reverts this deploy in one sentence>`

## Gate self-test (planted failure)

Prove the CI gate actually fails when a required check breaks (do not assume green means enforced):

- **Planted failure tested:** <e.g. intentionally failing assertion or lint error on a scratch branch>
- **Observed CI exit / status:** <failed as expected — link or log excerpt>
- **Cleanup verified:** <planted failure reverted and green run confirmed>

## Secret names (configured by human in secret store)

| Secret name | Used by | Environment | Owner |
| --- | --- | --- | --- |
| `(none)` | | | |

## One-time human setup steps

- [ ] Configure named secrets in the host secret store (never in Git)
- [ ] Enable required status checks / branch protection on default branch (if applicable)
- [ ] Confirm first green CI run and planted-failure gate self-test on a real PR
