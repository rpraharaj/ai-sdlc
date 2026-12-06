---
type: design-system
title: "Design system: <product>"
description: "Product-wide visual direction, semantic design tokens, surface ladder, typography, component primitives, layout shell, wireframes, responsive behavior, and accessibility rules."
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

Single visual source of truth for humans, HTML mockups (`docs/mockups/tokens.css`), and AI coding agents. Every feature UI spec (`docs/ui/*.md`), mockup, and frontend slice must follow these tokens and primitives. Keep every heading; write `n/a — <reason>` when unused.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **External Figma / Storybook / reference `DESIGN.md` (if any):** <URL/path or `none` — synced in `context/resources.yaml`>

## 1. Visual direction & anti-patterns

- **Brand / aesthetic mood:** <e.g. calm editorial workspace, crisp dense enterprise console, high-contrast minimal utility>
- **Information density:** compact | balanced | spacious
- **Color modes:** light-only | dark-only | light + dark (respect `prefers-color-scheme` + explicit toggle)
- **Depth strategy:** tonal surface ladder + 1px hairlines | subtle elevation shadows | hybrid
- **Component library / CSS foundation:** <human-chosen library or native CSS/Tailwind — never invent an unapproved dependency>
- **Accent scarcity rule:** <name the exact surfaces where `--accent-primary` is allowed (e.g. primary CTA, active focus ring, active nav indicator) and where it is forbidden (e.g. card fills, section backgrounds)>
- **Do (positive visual discipline):**
  - <e.g. Step surfaces cleanly along the surface ladder (`--bg-canvas` -> `--bg-surface` -> `--bg-elevated`) rather than adding arbitrary shadows>
  - <e.g. Use `tabular-nums` (`tnum`) on every table column, price, counter, and timestamp>
- **Do not (anti-slop rules):**
  - <e.g. No unrequested neon gradients, decorative glassmorphism, or hardcoded hex colors outside tokens>
  - <e.g. Never invent a second button/modal/table pattern or exceed the documented radius ceiling>

## 2. Semantic design tokens

Define semantic roles first so light/dark theming, HTML mockups (`docs/mockups/tokens.css`), and code refactors stay 1:1.

### Colors

| Token | Role | Light value | Dark value (or `n/a`) | Contrast target |
| --- | --- | --- | --- | --- |
| `--bg-canvas` | Page background (Level 0) | | | — |
| `--bg-surface` | Cards, panels, dialogs (Level 1) | | | — |
| `--bg-elevated` | Hovered cards, popovers, featured panels (Level 2) | | | — |
| `--bg-subtle` | Secondary fills, table stripes, hover rows | | | — |
| `--text-primary` | Primary body and headings | | | >= 4.5:1 vs canvas/surface |
| `--text-secondary` | Captions, metadata, labels | | | >= 4.5:1 |
| `--text-muted` | Disabled labels, placeholders, footnotes | | | >= 3:1 (or decorative only) |
| `--border-default` | 1px hairlines, dividers, card borders | | | >= 3:1 for interactive inputs |
| `--border-strong` | Input focus borders, emphasized dividers | | | >= 3:1 |
| `--accent-primary` | Primary CTA, active focus, active link | | | >= 4.5:1 with `--on-accent` |
| `--accent-hover` | Primary CTA hover state | | | >= 4.5:1 with `--on-accent` |
| `--on-accent` | Label/icon on `--accent-primary` | | | >= 4.5:1 |
| `--status-success` | Success badges, confirmations | | | >= 4.5:1 |
| `--status-warning` | Warnings, degraded state | | | >= 4.5:1 |
| `--status-danger` | Destructive actions, errors | | | >= 4.5:1 |

### Surface ladder & elevation

| Level | Treatment | Use |
| --- | --- | --- |
| 0 (Canvas) | `--bg-canvas`, no shadow, no border | Page background, reading prose, footer |
| 1 (Surface) | `--bg-surface` + 1px `--border-default` (or subtle shadow) | Default cards, sidebars, form panels |
| 2 (Elevated) | `--bg-elevated` + 1px `--border-strong` | Featured cards, dropdowns, popovers, hovered tiles |
| 3 (Overlay) | `--bg-surface` + modal scrim + shadow | Dialogs, drawers, command palettes |
| 4 (Focus) | 2px `--accent-primary` focus ring (with 2px offset) | Keyboard-focused interactive controls |

### Typography, spacing, radius & breakpoints

- **Fonts:** Display `<family>`, Body `<family>`, Monospace `<family>`
- **Open-source / system substitutes (for offline HTML mockups & licensing):** Display/Body `<e.g. Inter, system-ui, -apple-system, sans-serif>`, Mono `<e.g. JetBrains Mono, ui-monospace, Menlo, monospace>`

| Role | Size | Weight | Line height | Letter spacing | Numeric / OpenType | Use |
| --- | --- | --- | --- | --- | --- | --- |
| `display` | | | | | | Hero / top-level page title |
| `h1` | | | | | | Primary view title |
| `h2` | | | | | | Section heading |
| `h3` | | | | | | Card / panel title |
| `body` | | | | | | Default body copy |
| `body-sm` | | | | | | Dense lists, table cells, descriptions |
| `label` | | | | | | Buttons, form labels, nav items |
| `caption` | | | | | | Metadata, timestamps, helper text |
| `mono` | | | | | `tabular-nums` | IDs, code, metrics, money columns |

- **Spacing scale:** <e.g. 4px base: `4, 8, 12, 16, 24, 32, 48, 64` (`--space-1`..`--space-8`)>
- **Border radius scale:** <e.g. `--radius-xs: 4px` (badges), `--radius-sm: 6px` (inputs/small buttons), `--radius-md: 8px` (buttons), `--radius-lg: 12px` (cards), `--radius-pill: 9999px` (pills/avatars)>

| Breakpoint | Width | Layout & collapsing behavior |
| --- | --- | --- |
| Desktop | `>= 1024px` | Full sidebar + multi-column grids (`3-up` or `2-up`) |
| Tablet | `640px–1023px` | Collapsible sidebar; `3-up` grids collapse to `2-up` |
| Mobile | `< 640px` | Single column; nav collapses to drawer/menu; wide tables scroll horizontally or stack; display type scales down |

- **Touch targets:** Interactive controls hold `>= 40px` height on desktop/compact controls where appropriate and `>= 44px × 44px` tap targets on touch/mobile viewports.

## 3. Application shell & low-fi wireframes

Sketch the primary layout shell and core screen archetypes using clean ASCII or Mermaid so layout hierarchy is unmistakable before mockups or coding.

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

| Primitive | Variants | Anatomy (tokens, height, padding, radius) | Required states | Accessibility & interaction rule |
| --- | --- | --- | --- | --- |
| Button | primary, secondary, ghost, danger | `--accent-primary` / `--on-accent`, `--radius-md`, `36px` tall, `8px 14px` | default, hover, focus-visible, loading, disabled | Native `<button>`, visible focus ring, `aria-busy` while submitting |
| Form field | text, select, checkbox, date | `--bg-surface`, 1px `--border-default`, `--radius-sm`, `36px`–`40px` tall | default, focus, invalid, disabled, read-only | Programmatic `<label>`, inline error via `aria-describedby` |
| Data table / list | compact, standard | `--bg-surface` header, 1px `--border-default` rows, `tabular-nums` | loaded, empty, loading skeleton, error, filtered-empty | Semantic table headers, keyboard row actions, explicit pagination |
| Dialog / drawer | confirm, form, detail | Level 3 overlay, `--radius-lg`, `24px` padding | open, submitting, closing | Native `<dialog>` or focus trap, Esc closes, focus returns to trigger |
| Feedback | toast, inline banner, badge | `--status-*` tokens, `--radius-sm` / `--radius-pill` | info, success, warning, error | `role="status"` / `aria-live="polite"` (never steal focus) |

## 5. Accessibility, motion & copy standards

- **Target standard:** WCAG 2.1 AA (or program-specified target)
- **Keyboard & focus:** 100% keyboard operable; visible Level 4 focus ring on every interactive control; skip-to-content link
- **Motion:** Honor `prefers-reduced-motion: reduce`; keep transitions <= 200ms
- **Copy & formatting:** <concise verb-first button style, date/timezone/currency formatting, truncation & tooltip policy>

## 6. Iteration guide & known gaps

### Iteration guide (for humans and AI agents)
1. Reference semantic tokens by exact name (`--bg-surface`, `--accent-primary`, `--radius-md`) — never hardcode raw hex values in new components or mockups.
2. Decide a new component's surface level (`Level 0–3`) before styling borders or shadows.
3. Add new variants as explicit rows in Section 4 (and sync `docs/mockups/tokens.css` when mockups exist).
4. Run `create-mockup` to validate major visual changes in a browser before editing production code.

### Known gaps (honest unknowns)
- <list uninspected views, deferred themes (e.g. dark mode), or undecided states — or `none`>

## 7. Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<create-mockup | write-ui-spec | map-design-handoff | start-project | stop — need user>
