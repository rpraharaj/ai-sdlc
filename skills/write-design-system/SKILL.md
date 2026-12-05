---
name: write-design-system
description: >
  Create or update a product-wide visual design system and wireframe specification
  (DESIGN.md or docs/ui/design-system.md) with design tokens, typography, color
  palette, component primitives, layout shell, accessibility baseline, and low-fi
  screen wireframes so AI agents build consistent, non-generic UI across features.
  Use when starting a UI-heavy product or standardizing frontend look-and-feel
  before writing per-feature UI specs or code. Do not write application code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "30-design"
---

# Write design system

Produce a single product-wide visual design system and wireframe reference (`DESIGN.md` or `docs/ui/design-system.md`) so every frontend feature shares one cohesive visual language, token scale, component inventory, and accessibility bar. This is not `write-ui-spec` (per-feature screens) and not `implement-change`.

Do not invent brand guidelines that already exist in Figma, Storybook, or CSS variables — inspect `context/resources.yaml` (`design_and_ui`) and existing stylesheets first.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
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

- Visual aesthetic direction and brand personality (propose 2–3 clear options with trade-offs; let the human choose)
- Color palette, light/dark mode support, and density (compact enterprise vs. spacious consumer)
- Target WCAG level (default recommendation: WCAG 2.1 AA) and supported viewports/breakpoints
- Adoption of an existing UI component library vs. custom primitives

## Procedure

Use [project memory](../project-memory/SKILL.md) to check existing UI/design decisions and link the resulting design system under the active work ID. Work in `planner` or `shaper` mode.

1. Check `context/resources.yaml` (`design_and_ui`) and scan existing CSS/Tailwind/token files in the repo so existing brand tokens or component libraries are preserved, never duplicated.
2. If no visual direction is decided yet, propose a concrete recommendation (with 1–2 alternatives and trade-offs covering layout density, color mood, typography pairing, and component library) and get human confirmation.
3. Open [references/design-system-template.md](references/design-system-template.md). Fill every section cleanly (write `n/a — <reason>` if truly inapplicable):
   - OKF v0.3 frontmatter (`type: design-system`, `x-sdlc-id: DESIGN-SYS-01`, `sources` pointing to the PRD/brief)
   - Aesthetic direction, do/don't rules (anti-slop constraints), and light/dark mode policy
   - Design tokens (semantic colors, typography scale, spacing/radius/elevation, breakpoints)
   - Application shell & navigation layout + low-fi ASCII or Mermaid wireframes for primary views
   - Core component primitives & interactive patterns (buttons, forms, tables, modals/drawers, feedback/toasts, empty/error states)
   - Accessibility (WCAG), responsive rules, motion/reduced-motion, and copy/i18n conventions
4. Save to `DESIGN.md` (repo root) or `docs/ui/design-system.md` (matching the repo's existing docs home), link it in `docs/index.md`, and offer in one line to register it in `context/resources.yaml` (`design_and_ui`) followed by `doctor.py check --compact`.
5. Validate OKF frontmatter with `work_graph.py validate` and capture the artifact link in `project-memory`.

## Output

- Path: `DESIGN.md` or `docs/ui/design-system.md`
- Template: [references/design-system-template.md](references/design-system-template.md)
- Keep every heading; write `n/a — <reason>` when unused

## Quality bar

- [ ] Aesthetic direction, palette/mode, and component-library choices were confirmed by a human or extracted from existing repo/Figma tokens
- [ ] Semantic design tokens (colors, typography, spacing, radius, breakpoints) are concrete enough that two engineers produce matching UI
- [ ] Primary application shell and core views include clear low-fi wireframes (ASCII or Mermaid)
- [ ] Accessibility baseline (keyboard, focus, contrast, reduced motion) and anti-patterns ("do not") are explicit
- [ ] Registered in `docs/index.md` and `context/resources.yaml` (`design_and_ui`) when confirmed

## Done

1. Path to `DESIGN.md` / `docs/ui/design-system.md`
2. One-line summary of the chosen aesthetic direction, token system, and component primitives
3. Next skill: `write-ui-spec` (per-feature screens), `write-design`, or `start-project`
