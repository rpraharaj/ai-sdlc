# HTML mockup blueprint & quality standard

Open this reference whenever running `create-mockup` to keep every generated HTML mockup high-craft, offline-ready, genuinely responsive across **Desktop** and **Non-Desktop (Tablet/Mobile)** viewports, consistent with `DESIGN.md`, and maintainable across the entire project lifecycle.

## 1. Canonical folder layout

```text
docs/mockups/                         # (or .agents/cache/mockups/ when scratch-only)
├── tokens.css                        # Single CSS custom-property + responsive shell source derived 1:1 from DESIGN.md
├── preview-chrome.js                 # Zero-dep collapsible preview toolbar (Desktop/Tablet/Mobile/Split + states + theme)
├── index.html                        # Visual Token & Component Specimen + Clickable Screen/Journey Gallery
├── fonts/                            # Optional self-hosted open-source woff2 fonts (zero remote requests)
├── screens/
│   ├── directions.html               # Direction-First Gate: 2–3 distinct visual directions on the #1 hero screen
│   ├── <primary-view>.html           # Full screen mockup (imports ../tokens.css and ../preview-chrome.js)
│   └── <new-feature-screen>.html     # Added incrementally later in the lifecycle
└── components/
    └── <element>-variants.html       # Side-by-side Option A / B / C exploration + interactive states
```

- Keep all links **relative** (`../tokens.css`, `screens/dashboard.html`) so double-clicking `index.html` from a file manager or serving via any local static server works identically on macOS, Linux, and Windows.
- Never place external CDN `<script src="https://...">`, `<link href="https://...">`, `@import url("https://...")`, or remote image/font URLs in mockups. Use self-hosted local fonts under `docs/mockups/fonts/` or the system font stacks recorded in `DESIGN.md`.

## 2. Lifecycle scenario matrix

| Scenario | Files to create / update | Required interactive affordances |
| --- | --- | --- |
| **Direction-First Gate (Greenfield / Redesign Pass 1)** | `tokens.css`, `preview-chrome.js`, `screens/directions.html`, `index.html` | 1-click switcher comparing 2–3 genuinely distinct visual personalities on the #1 hero screen across **Desktop AND Mobile** before building remaining screens |
| **Design Guide (Sample Screens)** | `tokens.css`, `preview-chrome.js`, `index.html`, plus 2–3 representative `screens/*.html` | Live token swatches (light/dark), component specimen, Desktop/Tablet/Mobile/Split preview, state switcher |
| **Full-App Clickable Mockup** | `tokens.css`, `preview-chrome.js`, `index.html`, plus every primary journey in `screens/*.html` | Working sidebar/tabbar links across all screens, modal/drawer (desktop) ↔ bottom sheet (mobile), form submit feedback, state toggles |
| **Incremental New Screen** | Reuse existing `tokens.css` (extend only if `DESIGN.md` added a token), create `screens/<slug>.html`, add card to `index.html` | Matches existing Desktop + Non-Desktop shells & tokens; includes `Happy` / `Empty` / `Loading` / `Error` states |
| **Component / Element Variants** | Reuse existing `tokens.css`, create `components/<slug>.html`, add card to `index.html` | 2–3 labeled side-by-side variants (`Option A`, `Option B`, `Option C`) + state matrix (`default`, `hover`, `focus`, `loading`, `disabled`, `error`) |
| **Brownfield Screen (No `DESIGN.md`)** | Extract live CSS variables/palette from existing repo styles into `tokens.css`, create `screens/<slug>.html` + `index.html` | Visually indistinguishable from the live app's existing chrome; flags any extracted assumptions |

## 3. True Desktop & Non-Desktop viewport emulation (CRITICAL)

### Why raw `@media` fails in HTML mockups

Resizing a centered `<div class="app-frame">` to `375px` inside a `1440px` desktop browser window **does NOT trigger `@media (max-width: 640px)`**. Worse, `position: fixed` elements (like mobile bottom tab bars, FABs, or bottom sheets) anchor to the **browser window**, overflowing outside the `375px` preview frame.

### Required responsive architecture

1. **Drive responsive CSS from `html[data-vp="desktop|tablet|mobile"]` (and/or CSS `@container`) — never raw window `@media` alone:**
   - Put a tiny inline script in `<head>` (before paint, preventing layout flash) that reads `?vp=` from `location.search` or derives the initial viewport from `innerWidth`:

```html
<script>
(function () {
  var q = new URLSearchParams(location.search);
  var t = q.get("theme") || localStorage.getItem("mockup-theme") || "";
  if (t) document.documentElement.dataset.theme = t;
  var vp = q.get("vp");
  document.documentElement.dataset.vp =
    (vp === "desktop" || vp === "tablet" || vp === "mobile")
      ? vp
      : (innerWidth >= 1024 ? "desktop" : innerWidth >= 640 ? "tablet" : "mobile");
  if (q.get("chrome") === "0") document.documentElement.dataset.chrome = "0";
})();
</script>
```

   - In `preview-chrome.js`, observe `.app-frame` with `ResizeObserver` so clicking `Full`, `Desktop 1440`, `Tablet 768`, or `Mobile 375` updates `document.documentElement.dataset.vp` from the **actual frame width** (`>= 1024` → `desktop`, `640..1023` → `tablet`, `< 640` → `mobile`). When `?vp=` is locked (e.g. inside an iframe split preview), honor the locked `vp`.
2. **Trap fixed/sticky overlays strictly inside `.app-frame`:**
   - Give `.app-frame` a CSS containing block when emulating a device frame (`transform: translateZ(0)` or `contain: layout style`, plus `overflow-x: clip` and `min-height: calc(100vh - 40px)`) — or position bottom tab bars and FABs using `position: sticky; bottom: 0` inside `.shell` — so fixed bottom bars, FABs, drawers, and modal scrims **never** bleed outside the `375px` or `768px` frame.
3. **Include a 1-click `Split` (`Desktop + Mobile`) comparison mode in `preview-chrome.js`:**
   - Clicking **Split** opens a clean side-by-side stage containing two offline relative `<iframe>`s pointing to the current page:
     - Left pane (`flex: 1`, `min-width: 1024px` or scaled cleanly): `<current-screen>.html?vp=desktop&theme=<cur>&state=<cur>&chrome=0`
     - Right pane (`width: 390px`, phone bezel): `<current-screen>.html?vp=mobile&theme=<cur>&state=<cur>&chrome=0`
   - Because `?vp=` and `?chrome=0` are passed in the URL query string, this works cleanly both over `file://` and via any local static server with zero cross-origin scripting errors.

## 4. Idiomatic Desktop vs. Non-Desktop composition rules

Design **Desktop**, **Tablet**, and **Mobile** as distinct, first-class layouts — never "mobile stretched wide" and never "desktop squished narrow":

| Dimension | Desktop (`data-vp="desktop"`, `>= 1024px`) | Tablet (`data-vp="tablet"`, `640–1023px`) | Mobile (`data-vp="mobile"`, `< 640px`) |
| --- | --- | --- | --- |
| **Shell & framing** | Centered cohesive workspace (`max-width: 1120–1280px`) or full-bleed app shell with recessed left sidebar (`216–248px`) or top nav bar | Comfortable reading/grid width (`600–720px`) with collapsible drawer or compact nav | Edge-to-edge dense single column (`375–430px`) with compact top bar + bottom tab bar (<= 5 slots) |
| **Grid & density** | Multi-column layout (`1.15fr 1fr`, `2-up`, `3-up`, or master-detail split) — hero full-width, primary/secondary panes side-by-side, full dataset visible | `2-up` cards or wider single-column groups | Single column with progressive disclosure (top N items + "See all") so key metrics fit above the fold |
| **Primary action** | Inline button in sidebar or page header (never floating FAB over content; verify contrast!) | Inline header button or clean compact action | Thumb-zone FAB or sticky bottom CTA (`>= 44px` tap target) |
| **Forms & overlays** | Centered modal (`480–560px`) or right slide-over drawer with keyboard Esc/focus ring | Centered modal or adaptive sheet | Bottom sheet (top radius `16px`) or dedicated single-column flow with native keypad hints (`inputmode="decimal"`) |
| **Tables & lists** | Dense multi-column table or scannable horizontal rows with inline hover actions | Compact rows or 2-line cards | Stacked grouped-inset rows (`>= 44px` min-height, inset hairline dividers, right-aligned `tabular-nums`) |
| **Chrome deduplication** | User profile/avatar & brand live in the sidebar footer/header — **hidden** from the main page header | Show header avatar only when sidebar is hidden | Compact header with title/context + avatar; sidebar hidden (`display: none`) |

### Top 6 responsive mockup defects to avoid

1. **Lonely mobile strip on Desktop:** centering a `480px` single column inside a `1440px` monitor with huge empty margins.
2. **Escaping fixed chrome:** `.tabbar { position: fixed; max-width: 480px }` floating outside a `375px` mobile preview frame.
3. **Fake viewport buttons:** changing `.app-frame` width while CSS still checks `@media (min-width: 1024px)`.
4. **Duplicated chrome on Desktop:** rendering both a sidebar brand/avatar AND a top header brand/avatar, or both a sidebar "+ Add" button AND a bottom FAB.
5. **Broken contrast on shell-specific controls:** e.g. accent-colored text on an accent-colored sidebar primary button, or invisible borders in dark mode.
6. **Un-synced `index.html` after a token re-skin:** rewriting `tokens.css` for v2 while leaving `index.html` referencing deleted v1 CSS custom properties (`--bg-elevated`, `--border-default`, `--space-*`).

## 5. Shared `tokens.css` contract (1:1 with `DESIGN.md`)

Map every semantic token from `DESIGN.md` directly to CSS custom properties under `:root` and `[data-theme="dark"]` (plus `@media (prefers-color-scheme: dark)` respecting `:root:not([data-theme="light"])` when dark mode is supported):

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
  --font-display: "Space Grotesk", system-ui, -apple-system, sans-serif;
  --font-sans: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --radius-xs: 4px;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;
}
```

Replace placeholder values above with the product's actual `DESIGN.md` values — never copy demo hex values blindly. Every `var(--...)` referenced in `index.html`, `screens/*.html`, or `components/*.html` **must** be defined in `tokens.css` (or that file's `<style>`).

## 6. `index.html` — Visual Token Specimen + Gallery

Keep `docs/mockups/index.html` cleanly synchronized with `tokens.css` and `DESIGN.md`:

1. **Mockup Gallery & Journeys (top):** clickable cards (with crisp inline SVG icons — never emoji) linking to every screen (`screens/*.html`) and component sandbox (`components/*.html`), showing status tags (`Draft`, `In review`, `Approved`), linked requirement/slice IDs, and quick **Desktop** / **Mobile** launch links (`?vp=desktop`, `?vp=mobile`).
2. **Live `DESIGN.md` Specimen (below):**
   - Color & surface ladder swatches showing token name, actual rendered swatch, and WCAG contrast target
   - Typography hierarchy rendered at actual size, weight, line-height, letter-spacing, and `font-variant-numeric: tabular-nums`
   - Core primitive gallery: buttons (primary, secondary, ghost, danger, loading, disabled), inputs (default, focus, invalid, disabled), badges/alerts, sample data list/table, and dialog/sheet preview

## 7. Collapsible Preview Toolbar (`preview-chrome.js`)

Attach a compact, unobtrusive top bar (`data-mockup-chrome`, height `40px`, hidden when `html[data-chrome="0"]`) on screen/component pages with:

- **Back to Gallery / Screen Switcher:** `<select>` to jump between `index.html` and every sibling screen
- **State Switcher:** `Happy` | `Empty` | `Loading` | `Error` (toggles `data-state="..."` on `<main>`, highlights active button, honors `?state=`)
- **Theme Toggle:** `Light` | `Dark` (toggles `document.documentElement.dataset.theme`, persisted in `localStorage`)
- **Viewport Switcher:** `Full` | `Desktop 1440` | `Tablet 768` | `Mobile 375` | `Split (D+M)` (updates `.app-frame` width, syncs `html[data-vp]` via `ResizeObserver`, highlights active mode, and opens the Desktop + Mobile side-by-side comparison stage in `Split` mode)
- **Hide Bar button** (`H` shortcut + subtle corner pill to restore) so stakeholders can take clean screenshots

## 8. Top-quality visual craft checklist (apply to every HTML mockup)

- **Direction-first validation:** on greenfield/redesigns, prove the look-and-feel on 1 hero screen across 2–3 distinct directions (`screens/directions.html`) in both Desktop and Mobile before generating the remaining screens.
- **Consistent inline SVG icons:** use one crisp open-source icon family (e.g. Phosphor, Lucide, or Heroicons inline `<svg>`) across nav, cards, buttons, and gallery cards. **Never** use emoji (`🏠`, `⚙`, `🔑`, `✨`) as UI chrome icons.
- **Typographic & numeric polish:** give hero totals/titles intentional display presence (weight + tight letter-spacing), pair with crisp secondary captions/eyebrows, and enforce `font-variant-numeric: tabular-nums` on every number, price, percentage, or counter.
- **Realistic domain content:** real entity names, real dates, realistic distributions, and at least one realistic long title/edge case proving truncation works. Zero `Lorem ipsum`, `Card 1`, `Item 1`, or `John Doe`.
- **Honest states:** `Empty` state explains what belongs here + offers one clear action; `Loading` uses geometry-matched skeletons; `Error` preserves user input and gives a concrete retry/recovery step.
- **Accessibility built into the HTML:** semantic landmarks (`<header>`, `<nav>`, `<main>`), native `<button>` / `<a href>` / `<dialog>`, visible `:focus-visible` rings, `prefers-reduced-motion` support, and `>= 44px` tap targets in mobile viewport mode.
- **No external runtime leaks:** avoid `innerHTML` with unescaped strings; keep mockups strictly offline and read-only.

## 9. Automated mechanical audit (`check_mockups.py`)

Before presenting any mockup to the human, run:

```bash
python3 .agents/skills/create-mockup/scripts/check_mockups.py docs/mockups
```

The script mechanically fails on:
- External CDN / remote `http(s)://` scripts, stylesheets, fonts, images, or CSS `@import`/`url()` fetches (SVG XML namespaces excluded)
- Undefined CSS custom properties (`var(--...)`) in any HTML or CSS file (catches stale v1 tokens in `index.html` or screens)
- Missing Desktop and/or Non-Desktop responsive layout rules, or raw `@media` width breakpoints without frame-aware `data-vp` / `@container` viewport emulation (pass `--single-platform` only when `DESIGN.md` explicitly declares a desktop-only or mobile-only app)
- Broken relative `href` / `src` / `url()` asset links or unlinked screens missing from `index.html`
- Placeholder slop (`Lorem ipsum`, `John Doe`, `Jane Doe`, `Test User`, `Card 1`, `Item 1`)
- Raw emoji used inside UI chrome elements (`<nav>`, `<button>`, `.glyph`, `.tab`, `.sidebar`, `<header>`)
