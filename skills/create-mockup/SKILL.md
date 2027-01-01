---
name: create-mockup
description: >
  Create offline interactive HTML mockups (docs/mockups/*.html) from
  DESIGN.md tokens across Desktop and Mobile. Use when asked for HTML
  mockups, clickable prototypes, UI previews, or layout options. Do not edit
  app code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.2.0"
  stage: "30-design"
---

# Create mockup

Generate high-craft, self-contained, offline-openable HTML mockups (`docs/mockups/`) that share one `tokens.css` derived from `DESIGN.md` — with distinct, idiomatic **Desktop (`>= 1024px`)** and **Non-Desktop (`Tablet 768px` / `Mobile 375px`)** layouts — so humans can visually inspect, click through, and approve look-and-feel, new screens, or component variants in a real browser before writing product code. This is not `write-design-system` (which owns `DESIGN.md`), not `write-ui-spec` (functional state contracts), and not `implement-change` (production code).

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
- **Visual direction lock (greenfield / redesign):** before generating a full multi-screen suite, present 2–3 distinct visual directions on the primary hero screen (`directions/comparison.html`) showing both Desktop and Mobile so the human picks one — never build 6–8 screens in an unvalidated "plain wireframe" style
- **Storage location:** committed under `docs/mockups/` as shared design artifacts (default recommendation) vs. gitignored `.agents/cache/mockups/` for throwaway scratch previews
- **Target form factors:** confirm whether the product requires both Desktop and Non-Desktop (Tablet/Mobile) views (default for web/PWA apps) or is strictly single-platform (`desktop-only` / `mobile-only` with reason)
- **Brand identity:** never copy third-party brand names, logos, or copyrighted assets from an external `DESIGN.md` reference

## Procedure

Drafting a preview without a tracked implementation task requires no claim or task transition. When protected writes are unavailable, draft only in the authorized preview folder and leave registration to the coordinator. Use a single responsive control or declare per-width action selectors in the suite manifest. Keep internal IDs out of visible copy and preserve access to long labels. A static pass is preliminary. Shared previews require browser evidence for every declared width, state, interaction and theme before completion.

Use [project memory](../project-memory/SKILL.md) to check active UI decisions and capture the approved mockup artifact path under the active work ID. Author preview documents as planner or shaper. Hand off shell generation to an implementer limited to preview files and checks to a verifier. Never edit production source code.

Begin with `design-interface` and the preliminary UI inventory. For any shared suite follow the [suite contract](references/suite.md). Record the declared need before authoring. Compare different task flows and reading orders using the same realistic data. Render a complete representative journey including recovery, then refine structure and visual details in separate passes before expanding the suite.

1. **Identify the lifecycle scenario and confirm scope in one concise question:**
   - **Early / greenfield request** (no specific single screen/element named): explicitly ask whether the user wants a **Design Guide mockup** (token specimen + 2–3 sample screens to guide the build) or a **Full-App clickable mockup** covering all main journeys, and confirm `docs/mockups/` vs. `.agents/cache/mockups/`.
   - **Mid-lifecycle new screen or UI element** (user names a specific page, drawer, modal, or component): skip the full-app question — confirm only whether they want **1 recommended layout** or **2–3 side-by-side variants** (plus `docs/mockups/` if not already established).
   - **Redesign / A/B style refresh (or post-ship UI uplift proposal):** confirm the target screen(s) and the 2–3 aesthetic options (or external `DESIGN.md` reference) to compare side by side. For a non-binding uplift study on an already-shipped app, place the study under `docs/mockups/proposals/<slug>/` clearly marked *"Proposed direction for review — running application unchanged"* so it stays separate from the approved production suite.
2. **Direction-First Gate (greenfield & redesigns before multi-screen fan-out):**
   - If no visual direction has been browser-verified by the human yet, generate **`docs/mockups/directions/comparison.html`** first: compare **2–3 genuinely distinct visual personalities** (palette, typography scale, density, surface depth) on the **#1 primary hero screen** with **Desktop and Mobile previews**, and get the owner's pick before generating the remaining screens.
   - Once the owner picks a direction, sync `DESIGN.md` and `docs/mockups/tokens.css` 1:1 before building out the rest of the screens, and prune/archive rejected direction screenshots/HTML once implemented (retaining the compact decision rationale in `DESIGN.md`) so Git does not accumulate dead binary weight. (Skip this gate for focused incremental screens or brownfield apps with an established visual system.)
3. **Establish the single token source (`docs/mockups/tokens.css`):**
   - **If `DESIGN.md` exists:** derive or sync `docs/mockups/tokens.css` 1:1 from its semantic colors, surface ladder (`Level 0–4`), typography scale (using its documented open-source/system font substitutes or self-hosted offline fonts), spacing, radii, and Responsive Adaptation Contract.
   - **If an external `DESIGN.md` was supplied:** follow `write-design-system` principles first — keep its token rigor and surface ladder, replace proprietary fonts with open-source/system substitutes, strip third-party brand trademarks, and verify WCAG 2.2 AA contrast.
   - **If brownfield with no `DESIGN.md` yet:** inspect existing CSS/theme variables and component styles read-only so `tokens.css` matches the live application faithfully (and offer to save `DESIGN.md` via `write-design-system`).
4. **Open [references/mockup-blueprint.md](references/mockup-blueprint.md) and build true Desktop + Non-Desktop mockups:**
   - Always maintain `docs/mockups/tokens.css`, `docs/mockups/preview-chrome.js`, and `docs/mockups/index.html` (live token & component specimen + clickable screen/component gallery).
   - Put screen mockups in `docs/mockups/screens/<slug>.html` and element/variant sandboxes in `docs/mockups/components/<slug>.html`.
   - **True Desktop & Non-Desktop viewport emulation (mandatory):**
     - **Never rely on raw window `@media` queries alone for mockup layout switching** — resizing a `.app-frame` container inside a desktop browser does not trigger `@media`, causing mobile previews to render squished desktop sidebars and desktop previews to collapse in narrow windows.
     - Drive all responsive layout rules via **`html[data-vp="desktop|tablet|mobile"]`** (kept in sync by `ResizeObserver` on `.app-frame` plus `?vp=` URL override) and/or CSS **`@container`** queries, and establish a CSS containing block on `.app-frame` (or use `position: sticky` inside `.app-frame`) so bottom tab bars, FABs, drawers, and sheets stay strictly trapped inside the emulated `375px` / `768px` device frame.
     - Design **Desktop (`>= 1024px`)**, **Tablet (`640–1023px`)**, and **Mobile (`< 640px`)** as idiomatic peer compositions: multi-column / centered workspace + sidebar/topbar + modals/drawers + full data visibility + deduplicated header chrome on Desktop; thumb-zone tab bar/FAB + compact dense rows (`>= 44px` tap targets) + progressive disclosure + bottom sheets on Mobile. Never stretch a single narrow mobile column across 1440px and never squish a desktop sidebar into 375px.
   - **Wire the collapsible Preview Toolbar (`preview-chrome.js`):** Screen switcher, State toggle (`Happy` / `Empty` / `Loading` / `Error`), Light/Dark theme toggle (when supported), Viewport switcher (`Full` / `Desktop 1440` / `Tablet 768` / `Mobile 375` / **`Split` Desktop + Mobile side-by-side**), URL query support (`?vp=...&theme=...&state=...&chrome=0`), and a **Hide bar (`H`)** toggle for clean screenshots.
   - **Incremental & Full-Suite Sync rules:**
     - When adding a new screen/element later, **never overwrite or break untouched mockups** — reuse `tokens.css`, add only the new file(s), and add a card to `docs/mockups/index.html`.
     - Whenever `tokens.css` is revised (e.g. a v1 → v2 re-skin), **update every file including `docs/mockups/index.html`** so zero stale labels or undefined `var(--...)` tokens remain.
5. **Apply top-quality visual craft & accessibility rigor:**
   - **Zero `Lorem ipsum` or placeholder labels** (`Item 1`, `Card 1`, `Test User`, `John Doe`) — use realistic domain entities, realistic metrics formatted with `tabular-nums`, edge-case long titles proving ellipsis/wrapping, and honest empty/error copy.
   - **No wireframe-in-disguise chrome:** use crisp inline SVG icons from **one consistent open-source icon family** (never emoji as UI/navigation icons, never crude mismatched paths), intentional display-vs-body typography contrast, clear surface depth, subtle hairline dividers, and confident semantic chips/status indicators.
   - **Obey `DESIGN.md` Do's and Don'ts:** enforce accent scarcity (one clear focal primary CTA per view), verify `>= 4.5:1` text contrast in **both** Light and Dark modes AND **both** Desktop and Mobile shells (check sidebar CTAs, active nav states, badges, and muted text), visible `:focus-visible` focus rings, and `>= 44px` touch targets on non-desktop viewports.
   - **Zero external CDNs or network fetches:** all HTML, CSS, fonts, and vanilla JS must render 100% offline without external scripts, stylesheets, or tracking URLs.
   - **Clearly mark non-production status:** keep mockups strictly under `docs/mockups/` (or `.agents/cache/mockups/`), never mixed into `src/`.
6. **Verifier handoff.** Use `verify-mockup` for every shared suite. The verifier must run the mechanical audit and inspect supported layouts before presenting:
   - Run the bundled validator from the repository root:
     `python3 .agents/skills/create-mockup/scripts/check_mockups.py docs/mockups`
     Fix every error (external CDN URLs, undefined `var(--...)` references in any HTML/CSS including `index.html`, missing desktop/non-desktop responsive rules, broken relative links, placeholder slop, or emoji in UI chrome) before presenting.
   - When a browser preview tool is available, open and visually inspect **BOTH Desktop (`1440px`) AND Mobile (`375px`)** (plus `Tablet 768px` and Light/Dark if enabled) to verify: no horizontal overflow, no clipped text, no floating tabbars escaping the mobile frame, no lonely stretched mobile strips on desktop, no duplicated header/sidebar chrome, and clean contrast on every interactive control. If no browser tool is available, state honestly that visual rendering awaits human review in a browser.
7. **Independent review.** Use `review-mockup` for shared suites. Resolve findings, re-render, repeat verification and obtain exact owner approval. Scratch previews are exploratory only.
8. **Register & hand off:** link `docs/mockups/index.html` in `docs/index.md` (when committed under `docs/mockups/`), capture a concise `document` + `checkpoint` record in `project-memory` (and refresh `command-center` when present), and summarize what to click and review across Desktop and Mobile.

## Output

- Path: `docs/mockups/index.html` (hub + live visual token specimen), `docs/mockups/tokens.css`, `docs/mockups/preview-chrome.js`, plus `docs/mockups/screens/<slug>.html` (including `directions.html` for greenfield/redesign direction lock) and/or `docs/mockups/components/<slug>.html` (or `.agents/cache/mockups/` if scratch-only)
- Blueprint & reference patterns: [references/mockup-blueprint.md](references/mockup-blueprint.md)
- Automated audit script: `scripts/check_mockups.py`

## Quality bar

- [ ] Asked and confirmed scope (Design Guide mockup vs. Full-App clickable mockup vs. focused screen/component variants) and ran the Direction-First Gate on greenfield/redesign work before building a full multi-screen suite
- [ ] Every HTML file (including `docs/mockups/index.html`) reads valid defined tokens from shared `docs/mockups/tokens.css` with zero external CDN `<script>` or `<link>` dependencies and passes `check_mockups.py` with 0 errors
- [ ] Both Desktop (`>= 1024px`) and Non-Desktop (`Mobile 375px` / `Tablet 768px`) views are designed as idiomatic peer compositions using frame-aware viewport emulation (`html[data-vp]` + `ResizeObserver` and/or `@container`) with fixed chrome confined inside the preview frame and Split Desktop+Mobile preview available
- [ ] High-craft visual execution: realistic domain copy and data throughout (zero `Lorem ipsum`), consistent inline SVG icons (zero emoji as UI chrome), working state toggles (`Happy` / `Empty` / `Loading` / `Error`), and verified contrast across both shells and themes
- [ ] Incremental additions preserved untouched existing mockups; token revisions synced every file including `docs/mockups/index.html`
- [ ] Zero production source files (`src/`) were edited, and visual inspection status across Desktop and Mobile (browser-verified vs. human-to-open) is reported honestly

## Done

1. Clickable paths to `docs/mockups/index.html` and every created/updated screen or component mockup
2. One-line summary of the mockup mode (Direction Gate / Guide / Full-App / Incremental Screen / Component Variants / Redesign), screens covered, `check_mockups.py` result, and Desktop + Mobile visual inspection status
3. Next skill: `write-data-model` / `write-ui-spec` (lock data & state contracts), `start-project` / `implement-change` (once approved), or iterate on the mockup based on human feedback
