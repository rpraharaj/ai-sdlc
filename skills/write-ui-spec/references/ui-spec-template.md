---
type: design
title: "UI spec: <slug>"
description: "Screen flows, design-system bindings, responsive/interactive states, API contracts, permissions, and accessibility traces."
status: draft
tags: [ui, design]
sources:
  - path: "<requirements-or-prd-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-artifacts: [ui-spec]
x-sdlc-id: "UI-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# UI spec: <title>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Do not invent journeys, tokens, or API fields. Keep lifecycle `status` and human `verified` approvals solely in YAML frontmatter (and the approval home) so approval digests never self-invalidate.

- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Related:** <PRD / requirements / design / contract / none>

## Design system & component reuse

Check `context/resources.yaml` (`design_and_ui`) before inventing new components or styles.

- **Design system / Storybook / Figma:** <path, URL, or `none`>
- **Tokens & typography:** <token file / CSS variables path, or `existing repo defaults`>
- **Reused components:** <list existing components to reuse>
- **New components required:** <list or `none`>

## Navigation and screen inventory

| View ID | Route | User goal | Entry | Return path | Linked requirement |
| --- | --- | --- | --- | --- | --- |
| V-1 | | | | | |

## Views

### V-1 — <name>

- **Traces to:** <`R-` / `SC-` / `UC-` IDs>
- **Entry & route:** <route/trigger and how the user arrives>
- **Permissions & role visibility:** <who sees it; hidden vs disabled vs 403/redirect on deny>
- **API / data binding:** <endpoint, query, or DTO contract path + fields rendered>
- **Success and return:** <visible confirmation and where navigation returns>
- **Unsaved changes:** <cancel, leave and recovery behavior or a reason this cannot apply>
- **Long content:** <wrapping, overflow and realistic values on narrow screens>
- **Happy state:** <primary layout and data shown>
- **Empty / first-time state:** <message and primary CTA>
- **Loading & skeleton state:** <initial load and in-flight mutation/optimistic state>
- **Validation & error states:** <inline field validation, recoverable API error, retry/fallback>
- **Responsive behavior:** <mobile / tablet / desktop breakpoints or `n/a — desktop-only`>
- **Copy, formatting & i18n:** <truncation, dates/currencies/timezones, localization keys or `n/a`>
- **Accessibility (a11y):** <landmarks, accessible names, keyboard tab order, modal focus trap/return, contrast/reduced-motion>

<!-- Repeat the complete subsection once per inventory ID. -->

## Verification (`verify-ui`)

Concrete checks an engineer or verifier can run in a live browser/viewport:

- [ ] <flow exercised across happy, empty, and error states>
- [ ] <keyboard-only traversal and focus management verified>
- [ ] <responsive layout verified at target viewports>
- [ ] <auth/session/runtime-config matrix: disabled/null optional auth providers, non-default tenant, deep-link `returnTo`, deliberate logout with unsaved-work guard & full state/storage wipe, or `n/a — unauthenticated UI`>
- [ ] <API-to-UI capability parity: all contract-required CRUD/admin fields and confirmed destructive actions wired without hardcoded defaults, or `n/a — read-only UI`>

## Out of this slice

- …

## Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<map-design-handoff | write-dev-tasks | shape-work | implement-change | stop — need user>
