---
name: start-project
description: >
  Start a new project from an empty or near-empty directory using the
  stack the user named. Use when there is no existing app, or the user
  says new project, scaffold, greenfield, or from scratch. Do not invent
  a stack they did not choose.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "40-build"
---

# Start project

Create the **smallest runnable project** they asked for. Do not pick a framework for them. Do not add a product feature beyond hello + checks that prove it runs.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Workspace already has an application | `explore-codebase` / `implement-change` |
| Add an app in a monorepo | stay in the named package; match siblings |

Look for existing runnable product code in the target directory. Git files, `AGENTS.md`, installed pack files, and existing planning docs are bootstrap inputs. Preserve them. If an application already exists there, follow the routing table.

## Required inputs

- App need and expected scale, license/cost stance (`open-source-first` recommended default vs. `commercial-allowed`), and any mandated enterprise versions or private package registries (`context/resources.yaml` `package_registries` + `stack_boundaries`)
- Language, kind (app / lib / CLI / service), and tools the user confirmed

If the stack is not decided yet, **do not silently pick one**. First confirm the user's need, whether they prefer cost-efficient **open-source software** or are open to paid/licensed products, and any org version/registry mandates. Then evaluate the **Top 3 candidates** (prioritizing actively maintained, cost-efficient, **open-source**, latest stable/LTS, low-CVE options — including a licensed option only if the user opted in or has a specific need) in a concise **Pros / Cons table** and recommend **1 clear winner** tailored to the app's need. Wait for human confirmation before scaffolding. Do not run a third-party `create-*` unless confirmed.

## Human decisions (do not invent)

- The stack, license/cost preference (`open-source-only` / `open-source-first` / `commercial-allowed`), and any pinned enterprise versions or private registries

## Procedure

Carry the idea or task's work ID into the new checkout. After scaffolding, use [project memory](../project-memory/SKILL.md) to capture the scaffold paths, link the brief, and bring forward any decisions that were recorded before the repo existed.

1. Check `context/resources.yaml` (`package_registries` and `stack_boundaries`) before running any package-manager command. Never pull from public registries when `public_allowed: no`, and respect any pinned enterprise runtime/framework versions. When no pinned version is mandated, choose the **latest actively maintained stable/LTS versions** with lowest known vulnerability footprint and pin via lockfile.
2. Prefer the official init for the confirmed toolchain and package manager. Run the ecosystem's vulnerability audit command (e.g., `npm audit`, `pip-audit`, `govulncheck`, `cargo audit`) if available, and record the confirmed stack, `license_policy`, and `audit_command` in `context/resources.yaml` (`stack_boundaries`).
3. One entry point that runs. One test that fails if the entry is broken, in that toolchain’s runner.
4. Add Install / Run / Test to the root `README` using commands you actually ran. Preserve existing project information.
5. If `AGENTS.md` exists, fill its `## This repo` command fields from observed commands, respecting any managed block. Keep existing rules, context and skill pointers, and approval gates. Flag conflicting commands for the owner. Use `../explore-codebase/references/agents-template.md` only to create a missing `AGENTS.md`. Mark inapplicable checks `n/a` with a reason and unknown checks `(unknown)`.
6. For multi-slice or full-stack projects (Tier M/L), offer to create `docs/engineering/dev-guidelines.md` from [references/dev-guidelines-template.md](references/dev-guidelines-template.md) capturing the stack's module boundaries, backend/API conventions, modern web/frontend guidance (Core Web Vitals, a11y, state, XSS/CSP), and testing rules — then link it from `docs/index.md` and `AGENTS.md`.
7. Load `engineering-bar`. Climb Minimum path. No extra CI unless asked. No secrets.

## Output

- Path: new project files + `AGENTS.md` + `README.md` (plus optional `docs/engineering/dev-guidelines.md` for Tier M/L projects)
- Session report: [references/start-notes.md](references/start-notes.md)
- Templates: `references/dev-guidelines-template.md` and `../explore-codebase/references/agents-template.md`

## Quality bar

- [ ] Stack is user-named
- [ ] Existing `AGENTS.md` rules and product context are preserved
- [ ] Test command was run or marked unverified
- [ ] No extra dependencies you were not asked for
- [ ] No secrets committed

## Done

1. Stack and kind
2. Files created
3. Commands run and results
4. Next: `write-prd` if product is open, else `shape-work`
