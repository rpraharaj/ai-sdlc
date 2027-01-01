---
name: setup-ci-cd
description: >
  Set up minimal CI checks and a repeatable deployment path for the human's
  chosen provider. Use when a repo lacks CI/CD or asked how to deploy to
  production. Do not invent vendors or spend money.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "60-release"
---

# Setup CI/CD

Create the **smallest real CI and release path** the owner chose so `ready-to-merge`, `review-pipeline`, and `cut-release` have real machinery to run against. This is not `review-pipeline` (auditing an existing pipeline), not `fix-ci` (repairing a broken run), and not `cut-release` (publishing a release).

Do not invent a CI provider, cloud host, or billing plan. Do not commit secrets or execute unattended production deployments.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| CI already exists and needs an audit | `review-pipeline` |
| An existing CI job is red | `fix-ci` |
| Ready to cut a release on an existing path | `cut-release` |
| Project has no runnable code or tests yet | `start-project` first |
| Environments or deploy authority are not set | `setup-context` first |

## Required inputs

- A runnable project with at least one verified local check command in `AGENTS.md`
- Human-chosen CI system (or `none` / local-only) and target hosting/release destination (or `n/a` with reason)
- `context/environments.md`, `context/definition-of-done.md`, and `context/decision-rights.md`

If the user has not chosen a CI provider or deployment target, **stop** and ask one concise question recommending the simplest option that matches their existing Git host and stack. Do not provision paid infrastructure or accounts.

## Human decisions (do not invent)

- Which CI system and deployment/release target to use
- Which checks are required merge gates vs advisory
- Who holds production credentials and triggers production deployment (secret values stay in the host secret store, never in Git)

## Procedure

Use [project memory](../project-memory/SKILL.md) to recover the project work ID and stack decisions. Capture the new pipeline files and recorded commands once verified. Work in `implementer` (for creating pipeline config files) or `releaser` (for release wiring), respecting `context/decision-rights.md`.

1. Read `AGENTS.md`, `context/environments.md`, `context/definition-of-done.md`, and `context/decision-rights.md`. Verify whether any CI or release config already exists; if so, preserve it and route an audit to `review-pipeline`.
2. Confirm the exact local commands that pass on a clean checkout (`Install`, `Lint`, `Typecheck`, `Test`, `Build`). Do not wire unverified commands into CI as if they pass.
3. Open [references/pipeline-plan.md](references/pipeline-plan.md) and agree on the minimal pipeline shape with the owner:
   - **CI gate job (or Local-Canonical CI + Container Smoke):** runs the exact recorded checks on PRs and default-branch pushes (or locally when the owner prohibits metered/hosted CI); fails fast on errors; never skips failing tests. When containers or PaaS deploy manifests (`Dockerfile*`, `compose*.yml`, `deploy/**`) exist, include a pre-push local smoke step (`docker compose config`, container build/boot, `/healthz` + per-route HTTP security header check) so broken build contexts or reverse-proxy header drops are caught before pushing.
   - **Release / deploy path:** explicit human-triggered or tag-gated workflow (or documented repeatable script) that references secret *names* only, never secret values or live public host IPs, and preserves a spoken rollback command.
4. Create the minimal CI config and release script/workflow for the user's chosen provider.
5. Update `AGENTS.md` (`## This repo` / release command), `context/environments.md` (promotion path and deploy authority), and `context/definition-of-done.md` (required CI checks) without overwriting unrelated rules.
6. Run the local check commands (and config linter/dry-run if available) and record the exact output. **Gate self-test:** verify at least one gate actually fails on a planted bad input (for example a deliberately failing test or `acceptance_guard.py` negative check in a scratch run, reverted cleanly afterward) so misconfigured green-by-default gates are caught early. Print any one-time human setup steps (adding named secrets in the host UI, enabling branch protection).

## Output

- Path: minimal CI/release config file(s) + updated `AGENTS.md`, `context/environments.md`, and `context/definition-of-done.md`
- Template: [references/pipeline-plan.md](references/pipeline-plan.md)

## Quality bar

- [ ] CI provider and release target were explicitly chosen by the human
- [ ] Every CI check matches an observed command recorded in `AGENTS.md`
- [ ] Zero secret values committed; required secret names are listed for human setup in the secret store
- [ ] Production deployment remains human-gated per `context/decision-rights.md`
- [ ] `context/environments.md` and `context/definition-of-done.md` reflect the real setup

## Done

1. Pipeline and release files created
2. Commands verified locally and one-time human setup steps (secrets / branch protection)
3. Next skill: `plan-rollback` and `review-pipeline`, or `release-train` when ready to ship
