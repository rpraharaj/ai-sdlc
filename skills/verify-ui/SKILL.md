---
name: verify-ui
description: >
  Exercise a UI change like a user — changed flow, shared routes,
  empty/error/loading states, and desktop/mobile viewports. Use when a diff
  touches UI or asked to verify UI.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.3.1"
  stage: "50-verify"
---

# Verify UI

Prove the **changed UI** still works for a person. A screenshot of the happy path is not enough.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Keyboard/name/contrast on the diff only | `a11y-pass` |
| Interactive HTML mockups before implementation | `create-mockup` |
| Spec states of a screen | `write-ui-spec` |
| No UI in the diff | report n/a and stop |

## Required inputs

- The UI diff
- `AGENTS.md` Run / e2e command if any

## Human decisions (do not invent)

- Inventing a browser harness (do not)

## Procedure

1. Inventory routes, screens, components, CSS, and client state the change touches.
2. Drive with the first that exists: browser/preview tool; this repo’s UI/e2e runner; running app + script; existing component test. If you cannot drive it, **unverified** and list what a human should click.
3. Exercise: changed flow end to end; shared surfaces; empty/error/loading/denied; pending double-submit, optimistic rollback (if used), preserved form input on error, and layout stability (no CLS/hydration jump); desktop and ~375px if layout changed; `DESIGN.md` Do/Don't rules, touch targets, and approved `docs/mockups/` alignment (when present); bar UI (verb-first labels, accessible name, keyboard, readable).
4. **Entry-to-exit navigation & placeholder sweep (on route/shell changes or milestone gates):** start from the signed-in landing route (`/`), click every primary nav item and back, verify persistent shell and Sign Out / auth chrome stay reachable on every authenticated route (including settings), and check visible routes for stale scaffold copy (*"later slices"*, *"coming soon"*, *"placeholder"*).
5. Write [references/verify-ui-template.md](references/verify-ui-template.md).

## Output

- Path: reply
- Template: `references/verify-ui-template.md`

## Quality bar

- [ ] Not only a screenshot
- [ ] Shared surfaces considered or n/a
- [ ] Unverified if you only read code

## Done

The template. Fixes: `implement-change` then re-run this skill.
