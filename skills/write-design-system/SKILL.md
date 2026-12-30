---
name: write-design-system
description: >
  Create or update DESIGN.md with visual design tokens, typography, color
  palette, component primitives, layout rules, and low-fi wireframes. Use
  when defining a UI design system before building screens. Do not write app
  code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.3.0"
  stage: "30-design"
---

# Write design system

Produce a single product-wide visual design system and wireframe reference (`DESIGN.md` or `docs/ui/design-system.md`) so every frontend feature shares one cohesive visual language, token scale, component inventory, and accessibility bar. This is not `write-ui-spec` (per-feature screens) and not `implement-change`.

Do not invent brand guidelines that already exist in Figma, Storybook, or CSS variables — inspect `context/resources.yaml` (`design_and_ui`) and existing stylesheets first.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Clickable HTML mockups, visual specimen preview, or screen/component variants | `create-mockup` |
| Detailed screen states and API bindings for one specific feature | `write-ui-spec` |
| Translating an existing Figma file into developer handoff notes | `map-design-handoff` |
| Auditing keyboard/contrast/semantics on an existing code diff | `a11y-pass` |
| Verifying a live UI flow in a browser | `verify-ui` |
| Product problem and target users are still undefined | `write-prd` |

## Required inputs

- Approved PRD (or shaped product brief for an MVP) naming target audience, platforms (web/mobile/desktop), and key user journeys
- Existing design tokens, Storybook, Figma links, or stylesheets listed in `context/resources.yaml` (`design_and_ui`), if any
- Brand, aesthetic, or accessibility requirements from the human owner (ask before inventing a visual direction)

If the product's audience and core journeys are still unknown, **stop** and name `shape-idea` or `write-prd`.

## Human decisions (do not invent)

- Visual aesthetic direction, icon family, and brand personality (propose 2–3 clear options with trade-offs; let the human choose)
- Color palette, light/dark mode support, and density (compact enterprise vs. spacious consumer, plus whether desktop stays compact/dense or opens up)
- Target WCAG level (default recommendation: WCAG 2.2 AA) and supported viewports/breakpoints (Desktop vs. Tablet vs. Mobile shells)
- Adoption of an existing UI component library vs. custom primitives

## Procedure

Start with `design-interface` and the preliminary view inventory. Keep tokens provisional through visual exploration. Finalize the chosen direction once, after owner selection. Use the template token names, including concrete light values for canvas, primary text, accent and on-accent. Test normal labels, placeholders, hints and footnotes at 4.5:1 in every state.

Use [project memory](../project-memory/SKILL.md) to check existing UI/design decisions and link the resulting design system under the active work ID. Work in `planner` or `shaper` mode.

1. Check `context/resources.yaml` (`design_and_ui`), any existing `DESIGN.md`, and CSS/Tailwind/token files in the repo so existing brand tokens or component libraries are preserved, never duplicated.
2. If the user provides an **external `DESIGN.md` reference** (for example, an inspiration spec or exported design-system file): adapt its structural rigor (surface ladder, spacing rhythm, typography hierarchy, component anatomy, and Do/Don't discipline) to this product's own identity — **strip any third-party brand names/trademarks**, replace proprietary fonts with approved open-source or system font substitutes, verify WCAG 2.2 AA contrast ratios, and add OKF v0.3 frontmatter plus app-shell wireframes and interactive states.
3. Otherwise, if no visual direction is decided yet, propose a concrete recommendation (with 1–2 alternatives and trade-offs covering layout density, color mood, surface/elevation style, typography pairing, and component library) and get human confirmation.
4. Open [references/design-system-template.md](references/design-system-template.md). Fill every section cleanly (write `n/a — <reason>` if truly inapplicable):
   - OKF v0.3 frontmatter (`type: design-system`, `x-sdlc-id: DESIGN-SYS-01`, `sources` pointing to the PRD/brief)
   - Aesthetic direction, **visual craft primitives** (consistent inline SVG icon family — never emoji as UI icons — typography pairing, confident semantic chip/status colors), accent-scarcity & token-grounded Do/Don't rules (anti-slop constraints), and light/dark mode policy
   - Semantic design tokens (colors, surface ladder & elevation levels 0–4, typography scale with letter-spacing/`tabular-nums`/font substitutes, spacing, radius, and breakpoints with collapsing strategy & touch targets)
   - **Dual-viewport application shells & Responsive Adaptation Contract:** explicit low-fi wireframes for **BOTH Desktop (`>= 1024px`) AND Non-Desktop (Mobile `< 640px` / Tablet `640px–1023px`)** — write `n/a — <reason>` only for strictly single-platform tools — plus a table locking how navigation, primary CTA, grids/density, overlays (modal/drawer vs. bottom sheet), tables/lists, and header chrome adapt across viewports without stretched mobile voids or squished desktop chrome
   - Core component primitives with concrete token/sizing recipes & interactive states (buttons, forms, tables, modals/drawers/sheets, feedback/toasts, empty/error states)
   - Accessibility (WCAG), responsive collapsing rules, motion/reduced-motion, copy/i18n conventions, plus an Iteration Guide and Known Gaps
5. Save to `DESIGN.md` (repo root) or `docs/ui/design-system.md` (matching the repo's existing docs home), link it in `docs/index.md`, and offer in one line to register it in `context/resources.yaml` (`design_and_ui`) followed by `doctor.py check --compact`.
6. Validate OKF frontmatter with `work_graph.py validate` and capture the artifact link in `project-memory`. If the user wants to visually inspect or validate the look-and-feel in a browser before coding, offer `create-mockup`.

## Output

- Path: `DESIGN.md` or `docs/ui/design-system.md`
- Template: [references/design-system-template.md](references/design-system-template.md)
- Keep every heading; write `n/a — <reason>` when unused

## Quality bar

- [ ] Aesthetic direction, palette/mode, and component-library choices were confirmed by a human or extracted from existing repo/Figma tokens
- [ ] Semantic design tokens (colors, surface ladder/elevation, typography with letter-spacing & font substitutes, icon system, spacing, radius, breakpoints & collapsing strategy) are concrete enough that two engineers produce matching UI
- [ ] Primary application shell includes explicit low-fi wireframes for BOTH Desktop and Non-Desktop (Mobile/Tablet) viewports (or `n/a — <reason>` for single-platform apps) plus a Responsive Adaptation Contract covering nav, CTA, grid density, overlays, and chrome deduplication
- [ ] Accessibility baseline (keyboard, focus, contrast, touch targets, reduced motion) and token-grounded Do/Don't rules (including accent scarcity and banning emoji as UI chrome) are explicit
- [ ] Registered in `docs/index.md` and `context/resources.yaml` (`design_and_ui`) when confirmed

## Done

1. Path to `DESIGN.md` / `docs/ui/design-system.md`
2. One-line summary of the chosen aesthetic direction, token system, and component primitives
3. Next skill: `create-mockup` (interactive HTML token specimen & sample/full-app mockups), `write-ui-spec` (per-feature screens), `write-design`, or `start-project`
