---
type: design-system
title: "Design system: <product>"
description: "Product-wide visual direction, semantic design tokens, component primitives, layout shell, wireframes, and accessibility rules."
status: draft
tags: [ui, design-system, tokens]
sources:
  - path: "<prd-or-vision-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "DESIGN-SYS-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Design system: <product>

Single visual source of truth for humans and AI coding agents. Every feature UI spec (`docs/ui/*.md`) and frontend slice must follow these tokens and primitives. Keep every heading; write `n/a — <reason>` when unused.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **External Figma / Storybook (if any):** <URL or `none` — synced in `context/resources.yaml`>

## 1. Visual direction & anti-patterns

- **Brand / aesthetic mood:** <e.g. calm editorial workspace, crisp dense enterprise console, high-contrast minimal utility>
- **Information density:** compact | balanced | spacious
- **Color modes:** light-only | dark-only | light + dark (respect `prefers-color-scheme` + explicit toggle)
- **Component library / CSS foundation:** <human-chosen library or native CSS/Tailwind — never invent an unapproved dependency>
- **Do not (anti-slop rules):**
  - <e.g. No unrequested neon gradients, decorative glassmorphism, or hardcoded hex colors outside tokens>
  - <e.g. Never invent a second button/modal/table pattern when a primitive below exists>

## 2. Semantic design tokens

Define semantic roles first so light/dark theming and refactors stay clean.

### Colors

| Token | Role | Light value | Dark value (or `n/a`) | Contrast target |
| --- | --- | --- | --- | --- |
| `--bg-canvas` | Page background | | | — |
| `--bg-surface` | Cards, panels, dialogs | | | — |
| `--bg-subtle` | Secondary surfaces, hover rows | | | — |
| `--text-primary` | Primary body and headings | | | >= 4.5:1 vs canvas/surface |
| `--text-secondary` | Captions, metadata, labels | | | >= 4.5:1 |
| `--border-default` | Dividers, inputs, card borders | | | >= 3:1 for interactive inputs |
| `--accent-primary` | Primary CTA, active focus | | | >= 4.5:1 with CTA label |
| `--status-success` | Success badges, confirmations | | | >= 4.5:1 |
| `--status-warning` | Warnings, degraded state | | | >= 4.5:1 |
| `--status-danger` | Destructive actions, errors | | | >= 4.5:1 |

### Typography, spacing, radius & breakpoints

- **Fonts:** Display `<family>`, Body `<family>`, Monospace `<family>` (with system fallbacks)
- **Type scale:** H1 / H2 / H3 / Body / Small / Caption (size, line-height, weight)
- **Spacing scale:** <e.g. 4px base unit: 4, 8, 12, 16, 24, 32, 48, 64>
- **Border radius & elevation:** <card, input, pill radii; flat borders vs. shadow tiers>
- **Breakpoints:** Mobile `<640px`, Tablet `640px–1024px`, Desktop `>1024px` (or `n/a — desktop-only`)

## 3. Application shell & low-fi wireframes

Sketch the primary layout shell and core screen archetypes using clean ASCII or Mermaid so layout hierarchy is unmistakable before coding.

```text
+------------------------------------------------------------------+
| Top Bar: [Logo] [Global Search / Context]        [Actions][User] |
+----------------+-------------------------------------------------+
| Sidebar Nav    | Page Header: Title + Primary CTA                |
| - Dashboard    | +---------------------------------------------+ |
| - Items        | | Main Content / Filter Bar / Data Table      | |
| - Settings     | | (empty, loading skeleton, error fallback)   | |
|                | +---------------------------------------------+ |
+----------------+-------------------------------------------------+
```

## 4. Core component primitives & states

| Primitive | Variants | Required states | Accessibility & interaction rule |
| --- | --- | --- | --- |
| Button | primary, secondary, ghost, danger | default, hover, focus-visible, loading, disabled | Native `<button>`, visible focus ring, `aria-busy` while submitting |
| Form field | text, select, checkbox, date | default, focus, invalid, disabled, read-only | Programmatic `<label>`, inline error via `aria-describedby` |
| Data table / list | compact, standard | loaded, empty, loading skeleton, error, filtered-empty | Semantic table headers, keyboard row actions, explicit pagination |
| Dialog / drawer | confirm, form, detail | open, submitting, closing | Native `<dialog>` or focus trap, Esc closes, focus returns to trigger |
| Feedback | toast, inline banner, badge | info, success, warning, error | `role="status"` / `aria-live="polite"` (never steal focus) |

## 5. Accessibility, motion & copy standards

- **Target standard:** WCAG 2.1 AA (or program-specified target)
- **Keyboard & focus:** 100% keyboard operable; visible focus ring on every interactive control; skip-to-content link
- **Motion:** Honor `prefers-reduced-motion: reduce`; keep transitions <= 200ms
- **Copy & formatting:** <concise button verb style, date/timezone/currency formatting, truncation & tooltip policy>

## 6. Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-ui-spec | map-design-handoff | start-project | stop — need user>
