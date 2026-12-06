# HTML mockup blueprint & quality standard

Open this reference whenever running `create-mockup` to keep every generated HTML mockup offline-ready, consistent with `DESIGN.md`, and maintainable across the entire project lifecycle.

## 1. Canonical folder layout

```text
docs/mockups/                         # (or .agents/cache/mockups/ when scratch-only)
├── tokens.css                        # Single CSS custom-property source derived 1:1 from DESIGN.md
├── preview-chrome.js                 # Tiny zero-dep collapsible preview toolbar shared by all mockups
├── index.html                        # Visual Token & Component Specimen + Clickable Screen/Journey Gallery
├── screens/
│   ├── <primary-view>.html           # Full screen mockup (imports ../tokens.css and ../preview-chrome.js)
│   └── <new-feature-screen>.html     # Added incrementally later in the lifecycle
└── components/
    └── <element>-variants.html       # Side-by-side Option A / B / C exploration + interactive states
```

- Keep all links **relative** (`../tokens.css`, `screens/dashboard.html`) so double-clicking `index.html` from a file manager or serving via any local static server works identically on macOS, Linux, and Windows.
- Never place external CDN `<script src="https://...">` or `<link href="https://...">` tags in mockups. Use the open-source/system font stacks recorded in `DESIGN.md`.

## 2. Lifecycle scenario matrix

| Scenario | Files to create / update | Required interactive affordances |
| --- | --- | --- |
| **Design Guide (Sample Screens)** | `tokens.css`, `preview-chrome.js`, `index.html`, plus 2–3 representative `screens/*.html` | Live token swatches (light/dark), component specimen, state switcher on sample screens |
| **Full-App Clickable Mockup** | `tokens.css`, `preview-chrome.js`, `index.html`, plus every primary journey in `screens/*.html` | Working sidebar/topbar links across all screens, modal/drawer open/close, form submit feedback, state toggles |
| **Incremental New Screen** | Reuse existing `tokens.css` (extend only if `DESIGN.md` added a token), create `screens/<slug>.html`, add card to `index.html` | Matches existing shell & tokens; includes `Happy` / `Empty` / `Loading` / `Error` states |
| **Component / Element Variants** | Reuse existing `tokens.css`, create `components/<slug>.html`, add card to `index.html` | 2–3 labeled side-by-side variants (`Option A`, `Option B`, `Option C`) + state matrix (`default`, `hover`, `focus`, `loading`, `disabled`, `error`) |
| **Brownfield Screen (No `DESIGN.md`)** | Extract live CSS variables/palette from existing repo styles into `tokens.css`, create `screens/<slug>.html` + `index.html` | Visually indistinguishable from the live app's existing chrome; flags any extracted assumptions |
| **Redesign / Style Comparison** | Keep same screen HTML; add `tokens-option-a.css` / `tokens-option-b.css` (or `data-variant="a|b"` in `tokens.css`) | 1-click variant switcher comparing aesthetic directions on the exact same real domain content |

## 3. Shared `tokens.css` contract (1:1 with `DESIGN.md`)

Map every semantic token from `DESIGN.md` directly to CSS custom properties under `:root` and `[data-theme="dark"]` (when dark mode is supported):

```css
:root {
  /* Surface ladder (Level 0 -> Level 2) */
  --bg-canvas: #faf9f5;
  --bg-surface: #ffffff;
  --bg-elevated: #f5f4ed;
  --bg-subtle: #f0eee6;

  /* Ink & borders */
  --text-primary: #141413;
  --text-secondary: #5e5d59;
  --text-muted: #87867f;
  --border-default: #dedcd1;
  --border-strong: #c2c0b6;

  /* Accent (scarce — primary CTA, focus ring, active indicator only) */
  --accent-primary: #0f766e;
  --accent-hover: #0d9488;
  --on-accent: #ffffff;

  /* Semantic status */
  --status-success: #15803d;
  --status-warning: #b45309;
  --status-danger: #b91c1c;

  /* Typography, spacing & radii */
  --font-sans: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --radius-xs: 4px;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;
}
```

Replace placeholder values above with the product's actual `DESIGN.md` values — never copy demo hex values blindly.

## 4. `index.html` — Visual Token Specimen + Gallery

Include two clean sections in `docs/mockups/index.html`:

1. **Mockup Gallery & Journeys (top):** clickable cards linking to every screen (`screens/*.html`) and component sandbox (`components/*.html`) with status tags (`Draft`, `In review`, `Approved`) and linked requirement/slice IDs.
2. **Live `DESIGN.md` Specimen (below):**
   - Color & surface ladder swatches showing token name, hex value, and WCAG contrast target
   - Typography hierarchy rendered at actual size, weight, line-height, letter-spacing, and `font-variant-numeric: tabular-nums`
   - Core primitive gallery: buttons (primary, secondary, ghost, danger, loading, disabled), inputs (default, focus, invalid, disabled), badges/alerts, sample data table, and dialog trigger

## 5. Collapsible Preview Toolbar (`preview-chrome.js`)

Attach a small, unobtrusive top bar (`data-mockup-chrome`, height `40px`) on screen/component pages with:

- **Back to Gallery / Screen Switcher:** `<select>` or links to jump between `index.html` and every sibling screen
- **State Switcher:** `Happy` | `Empty` | `Loading` | `Error` (toggles `data-state="..."` on `<main>` so CSS/JS swaps realistic states cleanly)
- **Theme Toggle:** `Light` | `Dark` (toggles `document.documentElement.dataset.theme`, persisted in `localStorage`)
- **Viewport Frame:** `Full` | `Desktop 1440` | `Tablet 768` | `Mobile 375` (resizes a clean centered preview frame without breaking native scroll)
- **Hide Bar button** (`H` shortcut or subtle corner pill to restore) so stakeholders can take clean screenshots

## 6. Anti-slop craft checklist (apply to every HTML mockup)

- **Realistic domain content:** real entity names, real dates, real currency/metric values with `tabular-nums`, and at least one realistic long title/edge case to prove truncation works. Zero `Lorem ipsum`, `Card 1`, or `John Doe`.
- **Intentional layout rhythm:** vary visual weight around the screen's primary job — avoid defaulting every page to identical 3-column symmetric cards or decorative stat grids.
- **Honest states:** `Empty` state explains what belongs here + offers one clear action; `Loading` uses geometry-matched skeletons; `Error` preserves user input and gives a concrete retry/recovery step.
- **Accessibility built into the HTML:** semantic landmarks (`<header>`, `<nav>`, `<main>`), native `<button>` / `<a href>` / `<dialog>`, visible focus rings (`:focus-visible`), `prefers-reduced-motion` support, and `>= 44px` tap targets in mobile viewport mode.
- **No external runtime leaks:** avoid `innerHTML` with unescaped strings; keep mockups strictly offline and read-only.
