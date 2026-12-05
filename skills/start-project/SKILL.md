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
  version: "0.5.0"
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

- Language, kind (app / lib / CLI / service), and tools the user named

If any are missing, ask **one** blocking question listing the gaps. Do not recommend a trendy stack. Do not run a third-party `create-*` unless they named that exact tool.

## Human decisions (do not invent)

- The stack

## Procedure

Carry the idea or task's work ID into the new checkout. After scaffolding, use [project memory](../project-memory/SKILL.md) to capture the scaffold paths, link the brief, and bring forward any decisions that were recorded before the repo existed.

1. Prefer the official init for the named toolchain. Match the package manager they named.
2. One entry point that runs. One test that fails if the entry is broken, in that toolchain’s runner.
3. Add Install / Run / Test to the root `README` using commands you actually ran. Preserve existing project information.
4. If `AGENTS.md` exists, fill its `## This repo` command fields from observed commands, respecting any managed block. Keep existing rules, context and skill pointers, and approval gates. Flag conflicting commands for the owner. Use `../explore-codebase/references/agents-template.md` only to create a missing `AGENTS.md`. Mark inapplicable checks `n/a` with a reason and unknown checks `(unknown)`.
5. Load `engineering-bar`. Climb Minimum path. No extra CI unless asked. No secrets.

## Output

- Path: new project files + `AGENTS.md` + `README.md`
- Session report: [references/start-notes.md](references/start-notes.md)
- Template for a missing `AGENTS.md`: `../explore-codebase/references/agents-template.md`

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
