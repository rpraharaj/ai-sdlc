# idea-to-production

Take a brand-new product from a one-sentence idea to a verified, human-approved production release.

## When to use

Starting a new project, MVP, or greenfield product from scratch (from an idea in chat or an empty Git repository).

## When not to use

Adopting this pack in an existing complex codebase — use `onboard-repo` first. Implementing one small change in an already running repo — use `deliver-slice`.

## Inputs

- A one-sentence idea or problem statement
- A clean product Git repository (created before scaffolding; optional during `shape-idea`)
- Installed `.agents/skills/` and `context/` templates

## Outputs

- Idea brief and certified `context/*.md` (including `solo-small-team` or `enterprise-multi-role` governance)
- PRD (plus optional requirements/design/tasks for multi-slice scopes)
- Runnable scaffold, tested slices, Ready-to-merge evidence
- Minimal CI/CD & release path, rollback plan, release notes, and human-approved release

## Steps

1. Skill: `shape-idea`
   Agent profile: `shaper`
   Stop if: the user has not accepted the smallest useful outcome or a blocking unknown needs discovery first
2. Skill: `setup-context`
   Agent profile: `planner`
   Stop if: governance mode (`solo-small-team` vs `enterprise-multi-role`), decision owners, or environment policy are still unassigned
3. Skill: `write-prd` (skip only for a tiny single-behavior tool that goes straight to `shape-work`)
   Agent profile: `shaper`
   Stop if: problem or yes/no success checks are invented
4. **Human gate:** Owner / product manager confirms the PRD problem, non-goals, and success checks for this revision per `context/decision-rights.md`.
5. Skill: `write-requirements` (optional for a small solo MVP; required for multi-role initiatives)
   Agent profile: `shaper`
   Stop if: PRD approval is missing or Must vs Should is invented
6. Skill: `write-design` (and `write-architecture` / `record-decision` when system boundaries or irreversible choices exist; optional for a single-slice MVP)
   Agent profile: `planner`
   Stop if: product why is still open
7. **Human gate:** Owner / architect approves the approach and stack choice per `context/decision-rights.md`.
8. Skill: `start-project`
   Agent profile: `implementer`
   Stop if: the user has not chosen the stack
9. Skill: `write-dev-tasks` (use `shape-work` instead when there is only one slice)
   Agent profile: `planner`
   Stop if: tasks lack yes/no acceptance checks
10. Skill: `implement-change` (repeat per slice with `write-tests`, `verify-ui` if UI, and `review-change` — or follow `deliver-slice`)
    Agent profile: `implementer`
    Stop if: checks are claimed passing without command output
11. Skill: `ready-to-merge`
    Agent profile: `verifier`
    Stop if: any required check is failed, unknown, or not run without an authorized waiver
12. Skill: `setup-ci-cd` (when no CI or release path exists yet)
    Agent profile: `implementer`
    Stop if: the user has not chosen a CI provider or deployment target, or if a command would spend money
13. Skill: `plan-rollback` (plus `ship-notes` and `write-runbook` for production services)
    Agent profile: `releaser`
    Stop if: no spoken rollback sentence exists
14. **Human gate:** Named go-live owner signs off on the exact release revision, target environment, Ready evidence, and rollback plan per `context/decision-rights.md`.
15. Skill: `cut-release`
    Agent profile: `releaser`
    Stop if: go/no-go is unsigned or production execution belongs to a human

## Failure

Missing stack choice, missing approval, unrun checks, weakened acceptance tests (`acceptance_guard.py`), open `S1`/`S2` bugs, or missing rollback sentence → stop and name the exact blocking gap. **Loop limits:** after 2 failed review/QA rounds or 3 failed fix/validator retries on the same task, mark the task `blocked` and escalate to the owner with root-cause options; require explicit human reopen. Never invent users, SLOs, CI vendors, or approvals to keep moving.

## Done

- [ ] Governance mode and `context/*.md` are certified
- [ ] First slice (or MVP) is implemented, tested, reviewed, and marked Ready with real command output
- [ ] CI and release path exist (or marked `n/a` with reason for local-only tools)
- [ ] Rollback can be stated in one spoken sentence and go-live is human-approved for the exact release revision
