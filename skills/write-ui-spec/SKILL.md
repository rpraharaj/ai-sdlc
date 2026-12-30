---
name: write-ui-spec
description: >
  Specify UI states (happy, empty, error, loading) and accessibility notes
  traced to requirements. Use when asked for a UI spec or screen states. Do
  not implement.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.3.0"
  stage: "30-design"
---

# Write UI spec

Lock **what the person sees and can do** in each state. This is not visual design, not `map-design-handoff`, and not `verify-ui`.

Do not implement. Do not invent journeys.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Product-wide visual tokens and design system (`DESIGN.md`) | `write-design-system` |
| Interactive HTML mockups or layout/component variants | `create-mockup` |
| Frames → existing components | `map-design-handoff` |
| Exercise a built screen | `verify-ui` / `a11y-pass` |
| Functional contract | `write-requirements` |
| How we build it | `write-design` |

## Required inputs

- Requirements or PRD path (journeys)
- Design or architecture if they exist

If there is no journey in a spec, **stop**. Do not spec a screen from a vibe.

## Human decisions (do not invent)

- Copy that is legal/compliance
- Whether a state is in this slice

## Procedure

Use two passes. Before rendering, fill the inventory with stable V- IDs, routes, goals, entry, return, and requirement IDs. Record requested shared prototypes under `x-sdlc-needs`. After rendering, complete a named Views subsection for every ID, remove sample headings, and link the exact suite via the [prototype contract](../create-mockup/references/suite.md). Skip prototype fields if none was requested.

Inventory all routes, navigation links and views. Confirm representative layouts with the owner. Trace each state to a journey, data binding and verification step. Include long content, retry, success, unsaved changes and return behavior where applicable.

Use [project memory](../project-memory/SKILL.md) to recall the work ID and upstream requirements, and capture the saved UI spec linked to those requirements.

1. Read `AGENTS.md` if present. Read the PRD/requirements journeys (happy, empty, error) plus `DESIGN.md` and any approved `docs/mockups/` screens when present so component names and semantic tokens match the product's visual language.
2. Find the home: first existing `docs/ui/`, or offer to create it. Name: `docs/ui/<slug>.md`.
3. Open [references/ui-spec-template.md](references/ui-spec-template.md). Copy every heading. Write `n/a` when unused.
4. Each view: purpose, entry, happy / empty / error / loading / pending (double-submit & optimistic rollback if applicable), input forgiveness (validation timing, preserved input on failure, undo vs. irreversible confirmation), layout stability (reserved space), verb-first action labels, keyboard, and accessible name notes.
5. Trace controls to requirement ids.
6. Do not specify CSS framework or folder layout.

## Output

- Path: `docs/ui/<slug>.md`
- Template: `references/ui-spec-template.md`

## Quality bar

- [ ] Every view traces to a requirement or PRD journey
- [ ] Empty, error, and loading are present or `n/a` with why
- [ ] New interactive controls mention an accessible name
- [ ] Unused headings are `n/a`

## Done

1. Path
2. View count
3. Next skill: `create-mockup`, `map-design-handoff`, `shape-work`, or `implement-change`
