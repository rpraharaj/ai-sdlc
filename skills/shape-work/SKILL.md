---
name: shape-work
description: >
  Turn a rough change or feature into a scoped task with in/out of scope and
  yes/no acceptance. Use when the user asks to shape a slice, scope a change,
  or stress-test a plan for one feature. Do not write product
  code. Do not start the first slice unless they asked to implement too.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "20-shape"
---

# Shape work

Turn the ask into a task another session can implement without guessing. Do not edit product code.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Stack trace / “broken” | `debug` (shape the repro; do not skip it) |
| Production down / wrong data in prod | `incident-triage` |
| Asked to scaffold a runnable app and none exists | `start-project` |
| A new product idea with an open audience, problem, or first outcome | `shape-idea` |
| What / why for users | `write-prd` |
| Durable system shape | `write-architecture` |
| How this initiative is built | `write-design` |
| Ticket list | `write-dev-tasks` |
| How does this code work | `explain-code` — no fake task |
| README / API / runbook only | `write-docs` |
| Pure question | Answer; no fake task |

Follow the routing table for an incident or a scaffold request. If asked to scope a first feature, shape it even if code does not exist yet. Record scaffolding as a prerequisite and name `start-project` before implementation. Pack files and planning docs alone do not constitute runnable code.

If **kind is change**, several decisions are open, and they asked to think it through, prefer `write-prd` or `write-design` over a one-shot shape.

## Required inputs

- The user’s ask
- `AGENTS.md` if present. If the change is more than a few lines and the repo is unmapped, run `explore-codebase` or say knowledge is incomplete.

## Human decisions (do not invent)

- Product forks (who it is for, contradicting goals)
- Whether a smaller reuse option is enough

## Procedure

Use [project memory](../project-memory/SKILL.md) to recover the work ID, decisions, and open questions. Capture the shaped slice under that ID with its acceptance references and artifact location if saved.

1. Read `AGENTS.md` and certified terms in `context/glossary.md` if present. Skim only the files needed to name a real approach. Run `work_graph.py context-for <candidate-files> --compact` (when installed) to pull matching path-scoped guidelines and past `docs/solutions/*.md` notes, and in a complex repo with `onboard-codebase` installed, run `scan_repo.py impact <path>` on candidate files to surface God Nodes and cross-boundary blast radius before slicing.
2. Decide the kind (table above). Ask at most a few **blocking** questions. Non-blocking go in the doc.
3. Large ambiguous **change**: decision pass — frontier questions with recommended answers; wait; do not invent lookup-able facts.
4. Check the **Definition of ready** in `context/definition-of-done.md` (if absent, apply the fallback gate: explicit goal + in/out scope, yes/no acceptance with requirement IDs, zero unresolved blocking `D-*` decisions, linked contracts/mockups or `n/a`, and known verification commands). Write the document from [references/shaped-work-template.md](references/shaped-work-template.md). Every acceptance check is yes/no. No “works well.” For brownfield changes to an existing capability, fill the **Delta specification** (`ADDED` / `MODIFIED` / `REMOVED`) and set `x-sdlc-updates` to the canonical doc/wiki paths that must sync when the slice ships. Include **Goal-backward must-haves** (`truths`, `artifacts`, `key_links`) when the slice wires multiple modules together. **Complexity / Split Gate:** if the slice touches 6+ files, spans 2+ subsystems, or modifies a God Node with mixed risks, split it into smaller shippable slices (or route to `write-dev-tasks`) before coding.
5. **Baseline-delta check:** if the slice adds or changes a screen, navigation entry, route, or business rule (`BR-*`) that is not already in the approved requirements, spec, or mockup, it is a scope change, not just a task. Fill `x-sdlc-updates` with the requirements/spec/wiki paths that must change, and either update the mockup or write `Mockup: n/a — <reason>`. Give new behavior real R-/SC- ids (next free number in the requirements file) so coverage can track it; ask the owner to approve the delta before implementation.
6. Save a file only if the user asked or the repo already keeps shapes (`docs/tasks/`). Otherwise print it. A saved shape keeps the template's OKF frontmatter; when it lives under `docs/tasks/`, it also needs `type: task-batch` (or `type: task`) and task bullets so `work_graph.py` tracks it.

## Output

- Path: reply, or `docs/tasks/<slug>-slice.md`
- Template: `references/shaped-work-template.md`

## Quality bar

- [ ] Out of scope is non-empty unless the ask is tiny
- [ ] At least one acceptance check would fail today (change/defect)
- [ ] First slice is smaller than the whole goal when there is more than one risk
- [ ] Likely files are real paths or you say you could not find them
- [ ] New screens, nav, routes, or `BR-*` rules carry `x-sdlc-updates`, new R-/SC- ids, and a mockup update or `n/a — <reason>`

## Done

1. The shaped work
2. Next skill — do not implement unless they said shape **and** implement and slice 1 is fully specified
