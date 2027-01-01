---
type: context
title: "Definition of done"
description: "Required verification commands and release/hotfix acceptance criteria."
status: draft
tags: [context, quality]
verified: []
x-sdlc-required-checks: [test:repo]
x-sdlc-profile: []
x-sdlc-needs: []
x-sdlc-exceptions: []
---

# Definition of done

Commands and observations, not slogans. Copy the exact commands from this consuming repo’s `AGENTS.md`. Leave a required command explicitly marked as unknown if the repo has none yet — do not invent `npm test`.

Record each applicable check as pass, fail, not applicable (with reason), unknown, or not run. Unknown and not-run required checks block completion. Waivers and approvals follow `context/decision-rights.md` and apply only to the recorded revision. Name any required format, build, or other checks in addition to those below.

Map each required command to a case ID in `x-sdlc-required-checks`. Use `test:repo` for the repository suite and add distinct IDs for separate checks. The verifier compares actual commands and results with this list. Run final checks after task and documentation changes. See `.agents/skills/project-memory/references/verification.md`.

## Delivery profile

Record the owner-confirmed profile and applicable artifact roles using `.agents/skills/project-memory/references/artifacts.md`. Check the resulting inventory before handoff. Revisit the profile when a change adds a screen, storage, access model, integration or release target.

- **Delivery tier:** (unknown) — `S` (solo MVP), `M` (full-stack app), or `L` (complex or regulated; enforced traceability). Set by the owner with `setup-context`.

Tier L closes out as if `--strict` were always passed and adds two checks: every PRD acceptance criterion (`AC-`) is traced by a feature requirement, and every coverage-checklist row names a scenario or an `n/a` reason. Gaps warn while a spec is draft and block once it is in review or stable, or a task covering it is ready or later. Tiers S and M report the same gaps as notes.

## Definition of ready (before implementation)

A slice or task is ready to implement when all of the following are true:

- [ ] Goal, in-scope, and out-of-scope boundaries are explicit (tasks touching 6+ files or 2+ subsystems are split)
- [ ] Acceptance checks are yes/no and every Must requirement ID (`R-`/`SC-`) is named
- [ ] Open blocking decisions (`D-*` table and project-memory questions) are resolved
- [ ] Required contracts, schema changes, or mockups are linked (or marked `n/a — <reason>`)
- [ ] Verification commands and test cases (`TC-` / `R-` / `SC-`) are known before coding starts

## Story / slice

A slice is done when all of the following are true:

- [ ] Acceptance checks on the shaped work (or the named task) pass
- [ ] Lint: `(unknown)`
- [ ] Typecheck: `(unknown)`
- [ ] Tests: `(unknown)`
- [ ] Nested packages / optional build features: `n/a` (when a monorepo adds package `AGENTS.md` files or optional feature flags, mirror those checks here and add matching `test:*` IDs to `x-sdlc-required-checks`)
- [ ] `ready-to-merge` (or this repo’s equivalent) printed **Ready** with command output
- [ ] No secrets in the diff

## Release

A release is done when:

- [ ] Release notes cover the real commit range
- [ ] Runbook for new failure modes exists or is `n/a` with a reason
- [ ] Rollback sentence can be said out loud
- [ ] Named humans signed go-live (`context/decision-rights.md`)
- [ ] Regression results include the exact release revision, environment, commands, exit status, and output; required failures, gaps, or unrun items are resolved or explicitly waived
- [ ] Ready evidence and go/no-go are current for the exact release revision and environment

## Hotfix

A hotfix is done when:

- [ ] The incident doc names blast radius and the fix
- [ ] The same mechanical checks as a story, or an explicit waiver by the incident commander
- [ ] A follow-up work item exists if the fix is incomplete

## Not done

“LGTM”, “works on my machine”, or a green status with no command output is not done.
