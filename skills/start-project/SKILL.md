---
name: start-project
description: >
  Scaffold a new runnable project using the user's chosen stack. Use when
  there is no existing app or asked to scaffold a greenfield project. Do not
  invent a stack.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.7.0"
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

**Source toolbox boundary.** If the current folder is the AI SDLC source toolbox (root maintainer instructions or the pack installer and source catalog), stop. Never scaffold a product, configure product context or offer a nested alternative here. Keep the toolbox untouched. Ask for a separate sibling project folder or the path of an existing product repository. Follow the root installation instructions there.

Carry the idea or task's work ID into the new checkout. After scaffolding, use [project memory](../project-memory/SKILL.md) to capture the scaffold paths, link the brief, and bring forward any decisions that were recorded before the repo existed.

1. Check `context/resources.yaml` (`package_registries` and `stack_boundaries`) before running any package-manager command. Never pull from public registries when `public_allowed: no`, and respect any pinned enterprise runtime/framework versions. When no pinned version is mandated, choose the **latest actively maintained stable/LTS versions** with lowest known vulnerability footprint and pin via lockfile.
2. Prefer the official init for the confirmed toolchain and package manager. Run the ecosystem's vulnerability audit command (e.g., `npm audit`, `pip-audit`, `govulncheck`, `cargo audit`) if available; the scaffold must end with **zero critical or high advisories** (upgrade, or record a waiver with the advisory id), and record the confirmed stack, `license_policy`, and `audit_command` in `context/resources.yaml` (`stack_boundaries`). Capture the stack choice as a project-memory `decision` (`topic: "stack"`, the evaluated `options`, the `reason`, `decided_by`, and the human confirmation as `source`) so the rationale survives without a separate document.
3. One entry point that runs. One test that fails if the entry is broken, in that toolchain’s runner.
4. Add Install / Run / Test to the root `README` using commands you actually ran. Preserve existing project information.
5. If `AGENTS.md` exists, fill its `## This repo` command fields from observed commands, respecting any managed block. **Fill every field on its own line** (Install, Run, Test, Lint, Typecheck, Build): do not fold lint or typecheck into the Test line while leaving their own field `(unknown)`. Keep existing rules, context and skill pointers, and approval gates. Flag conflicting commands for the owner. Use `../explore-codebase/references/agents-template.md` only to create a missing `AGENTS.md`. Mark inapplicable checks `n/a` with a reason and unknown checks `(unknown)`. Mirror the same commands into `context/definition-of-done.md` (replace its template placeholders), update pre-scaffold notes in `context/environments.md` (`dev` row), `context/systems-of-record.md` (source/identity/design), `context/resources.yaml` (local datastore/stack), and `docs/index.md` links in the same commit, and ask the owner which test globs to list under `Guarded acceptance tests:` (or record `(none)` as their choice). Run `python3 .agents/skills/pack-doctor/scripts/doctor.py check` until `AGENTS_UNKNOWN_CMD` and `CONTEXT_TEMPLATE_PLACEHOLDERS` are gone.
6. **Scaffold vs design baseline:** if `DESIGN.md` or a design system already names a styling approach, component library, or tokens, check that the scaffold actually installs and wires it (for example the CSS framework named in `DESIGN.md`). A mismatch is a blocking finding, not a later fix. Add `.DS_Store`, editor folders, local env files (`.env*.local`), and tool caches the stack creates (for example `.wrangler/`) to `.gitignore`.
7. For multi-slice or full-stack projects (Tier M/L), create by default (or record the owner's decline in `docs/decisions/` or project memory) `docs/engineering/dev-guidelines.md` from [references/dev-guidelines-template.md](references/dev-guidelines-template.md) capturing the stack's module boundaries, backend/API conventions, modern web/frontend guidance (Core Web Vitals, a11y, state, XSS/CSP), and testing rules — then link it from `docs/index.md` and `AGENTS.md`.
8. Load `engineering-bar`. Climb Minimum path. No extra CI unless asked. No secrets.

## Output

- Path: new project files + `AGENTS.md` + `README.md` (plus optional `docs/engineering/dev-guidelines.md` for Tier M/L projects)
- Session report: [references/start-notes.md](references/start-notes.md)
- Templates: `references/dev-guidelines-template.md` and `../explore-codebase/references/agents-template.md`

## Quality bar

- [ ] Stack is user-named
- [ ] Existing `AGENTS.md` rules and product context are preserved
- [ ] Test command was run or marked unverified
- [ ] Every `AGENTS.md` command field is filled on its own line, mirrored in `context/definition-of-done.md`, and `doctor.py check` shows no `AGENTS_UNKNOWN_CMD`
- [ ] Dependency audit shows zero critical/high advisories or a recorded waiver
- [ ] Scaffold matches the styling/component approach in `DESIGN.md` when one exists
- [ ] No extra dependencies you were not asked for
- [ ] No secrets committed

## Done

1. Stack and kind
2. Files created
3. Commands run and results
4. Next: `write-prd` if product is open, else `shape-work`
