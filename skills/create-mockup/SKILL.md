---
name: create-mockup
description: >
  Create offline, zero-CDN interactive HTML mockups (docs/mockups/*.html) backed
  by DESIGN.md tokens across the entire project lifecycle — from a Design Guide
  with a few sample screens or a Full-App clickable prototype, to incremental
  new screens, component/element variants, brownfield feature previews, and
  redesign comparisons. Use when the user asks for HTML mockups, UI prototypes,
  visual previews, clickable screens, or layout options. Do not edit application
  source code under src/.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "30-design"
---

# Create mockup

Generate self-contained, offline-openable HTML mockups (`docs/mockups/`) that share one `tokens.css` derived from `DESIGN.md` so humans can visually inspect, click through, and approve look-and-feel, new screens, or component variants in a real browser before writing product code. This is not `write-design-system` (which owns `DESIGN.md`), not `write-ui-spec` (functional state contracts), and not `implement-change` (production code).

Do not write mockups inside application source folders (`src/`, `app/`, `packages/`). Do not rely on external CDNs, remote fonts, or build tools — every mockup must open cleanly by double-clicking or via a local preview server.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Define or update product-wide visual tokens and rules (`DESIGN.md`) | `write-design-system` |
| Specify functional screen states, API bindings, and requirement traces | `write-ui-spec` |
| Map existing external design frames to existing components | `map-design-handoff` |
| Implement production frontend code | `implement-change` |
| Exercise and verify an already-built live UI | `verify-ui` |

## Required inputs

- Product context: PRD, shaped slice, feature request, or existing application screen being extended/redesigned
- Visual foundation: `DESIGN.md` (or `docs/ui/design-system.md`), an external `DESIGN.md` reference, **or** existing repository stylesheets/CSS tokens on brownfield repos
- Confirmed mockup scope from the human owner (ask before generating HTML)

If neither a product journey/feature nor an existing screen to extend is known, **stop** and name `shape-idea`, `write-prd`, or `shape-work`.

## Human decisions (do not invent)

- **Mockup scope** (must ask when a general mockup is requested):
  - **Design Guide mockup (recommended to start):** live token/component specimen (`index.html`) + 2–3 representative sample screens to validate look-and-feel before building
  - **Full-App clickable mockup:** end-to-end clickable HTML prototype covering every primary journey in the PRD/requirements
  - **Focused incremental mockup** *(default when the user names a specific new screen, modal, or UI element mid-lifecycle)*: only the requested screen(s) or 2–3 side-by-side element variants
- **Storage location:** committed under `docs/mockups/` as shared design artifacts (default recommendation) vs. gitignored `.agents/cache/mockups/` for throwaway scratch previews
- **Aesthetic direction (if no `DESIGN.md` or existing app styles exist yet):** confirm via `write-design-system` first (or offer 2–3 visual directions / adapting a user-provided external `DESIGN.md`)
- **Brand identity:** never copy third-party brand names, logos, or copyrighted assets from an external `DESIGN.md` reference

## Procedure

Use [project memory](../project-memory/SKILL.md) to check active UI decisions and capture the approved mockup artifact path under the active work ID. Work in `planner` or `shaper` mode (never edit production source code).

1. **Identify the lifecycle scenario and confirm scope in one concise question:**
   - **Early / greenfield request** (no specific single screen/element named): explicitly ask whether the user wants a **Design Guide mockup** (token specimen + 2–3 sample screens to guide the build) or a **Full-App clickable mockup** covering all main journeys, and confirm `docs/mockups/` vs. `.agents/cache/mockups/`.
   - **Mid-lifecycle new screen or UI element** (user names a specific page, drawer, modal, or component): skip the full-app question — confirm only whether they want **1 recommended layout** or **2–3 side-by-side variants** (plus `docs/mockups/` if not already established).
   - **Redesign / A/B style refresh**: confirm the target screen(s) and the 2 aesthetic options (or external `DESIGN.md` reference) to compare side by side.
2. **Establish the single token source (`tokens.css`):**
   - **If `DESIGN.md` exists:** derive or sync `docs/mockups/tokens.css` 1:1 from its semantic colors, surface ladder (`Level 0–4`), typography scale (using its documented open-source/system font substitutes), spacing, and radii.
   - **If an external `DESIGN.md` was supplied:** run or follow `write-design-system` principles first — keep its token rigor and surface ladder, replace proprietary fonts with open-source/system substitutes, strip third-party brand trademarks, and verify WCAG 2.1 AA contrast.
   - **If brownfield with no `DESIGN.md` yet:** inspect existing CSS/theme variables and component styles read-only so `tokens.css` matches the live application faithfully (and offer to save `DESIGN.md` via `write-design-system`).
3. **Open [references/mockup-blueprint.md](references/mockup-blueprint.md)** and build the HTML files cleanly:
   - Always maintain `docs/mockups/tokens.css`, `docs/mockups/preview-chrome.js`, and `docs/mockups/index.html` (live token & component specimen + clickable screen/component gallery).
   - Put screen mockups in `docs/mockups/screens/<slug>.html` and element/variant sandboxes in `docs/mockups/components/<slug>.html`.
   - **Incremental evolution rule:** when adding a new screen or element later in the project lifecycle, **never overwrite or break untouched mockups** — reuse the shared `tokens.css`, add only the new `.html` file(s), and add a link card in `docs/mockups/index.html`.
   - Wire the lightweight collapsible **Preview Toolbar** (`preview-chrome.js`) into each mockup: Screen switcher, State toggle (`Happy` / `Empty` / `Loading` / `Error`), Light/Dark theme toggle (when supported), Viewport frame (`Desktop 1440px` / `Tablet 768px` / `Mobile 375px`), and a **Hide bar** toggle for clean screenshots.
4. **Apply anti-slop craft & accessibility rigor:**
   - **Zero `Lorem ipsum` or placeholder labels** (`Item 1`, `Test User`) — use realistic domain entities, realistic metrics formatted with `tabular-nums`, edge-case long titles, and honest empty/error copy.
   - **Obey `DESIGN.md` Do's and Don'ts:** enforce accent scarcity (one clear focal primary CTA per view), follow the surface ladder instead of arbitrary shadows, preserve `>= 4.5:1` contrast, keyboard focus rings, and `>= 44px` touch targets on mobile.
   - **Zero external CDNs or network fetches:** all HTML, CSS, and vanilla JS must render offline without external scripts, stylesheets, or tracking URLs.
   - **Clearly mark non-production status:** keep mockups strictly under `docs/mockups/` (or `.agents/cache/mockups/`), never mixed into `src/`.
5. **Inspect before presenting:** when a browser preview tool is available, open and visually inspect the generated mockup(s) at desktop (`~1440px`) and mobile (`~375px`) widths (plus light/dark if enabled) to catch overflow, clipping, contrast issues, or broken links before presenting to the human. If no browser tool is available, state honestly that visual rendering awaits human review in a browser.
6. **Register & hand off:** link `docs/mockups/index.html` in `docs/index.md` (when committed under `docs/mockups/`), capture a concise `document` record in `project-memory`, and summarize what to click and review.

## Output

- Path: `docs/mockups/index.html` (hub + visual token specimen), `docs/mockups/tokens.css`, `docs/mockups/preview-chrome.js`, plus `docs/mockups/screens/<slug>.html` and/or `docs/mockups/components/<slug>.html` (or `.agents/cache/mockups/` if scratch-only)
- Blueprint & template: [references/mockup-blueprint.md](references/mockup-blueprint.md)

## Quality bar

- [ ] Asked and confirmed scope (Design Guide with sample screens vs. Full-App clickable mockup vs. focused screen/component variants) before generating HTML
- [ ] Every HTML file reads tokens from shared `tokens.css` (aligned with `DESIGN.md` or live brownfield styles) with zero external CDN `<script>` or `<link>` dependencies
- [ ] Realistic domain copy and data used throughout (zero `Lorem ipsum`), with working state toggles (`Happy` / `Empty` / `Loading` / `Error`) and responsive viewport preview
- [ ] Incremental additions preserved all untouched existing mockups and updated `docs/mockups/index.html`
- [ ] Zero production source files (`src/`) were edited, and visual inspection status (browser-verified vs. human-to-open) is reported honestly

## Done

1. Clickable paths to `docs/mockups/index.html` and every created/updated screen or component mockup
2. One-line summary of the mockup mode (Guide / Full-App / Incremental Screen / Component Variants / Redesign), screens covered, and visual inspection status
3. Next skill: `write-ui-spec` (lock state contracts), `start-project` / `implement-change` (once approved), or iterate on the mockup based on human feedback
