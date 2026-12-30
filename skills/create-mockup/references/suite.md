# Shared prototype contract

Use the existing UI spec or a scoped design document **outside the rendered folder** with a meaningful `## Prototype` section linking the gallery and identifying the selected direction and approval reference. Keep approvals outside the folder to avoid circular hashes. Set the following OKF fields for a combined spec, preserving other roles. Use only `[prototype]` for a separate record.

```yaml
x-sdlc-work: "<same work ID as the tasks>"
x-sdlc-needs: [prototype]
x-sdlc-artifacts: [ui-spec, prototype]
x-sdlc-mockup: docs/mockups
x-sdlc-views: [V-1]
```

Record requested scope on the upstream UI spec before generation. Enumerate all selected view IDs, including focused previews. A full suite must cover the entire scoped inventory. Use a separate `docs/mockups/<slug>` per independent workstream. Shared previews need a managed delivery profile. Scratch explorations never grant approval.

## Build

1. In the chosen folder write `manifest.json` from the agreed scope. Use one unique file per view, stable IDs, the actual requirement, journey and all required states. The example shows the shape of one entry. Replace all example values.

```json
{
  "title": "Review title",
  "work": "<work ID>",
  "scope": "focused",
  "themes": ["light"],
  "screens": [
    {
      "id": "V-1",
      "file": "screens/primary.html",
      "title": "Primary view",
      "journey": "Journey name",
      "requirement": "R-1",
      "states": ["happy", "empty", "loading", "error"],
      "widths": [375, 768, 1440],
      "actions": [{"click": "#retry", "state": "error", "expect": "#restored"}]
    }
  ]
}
```

2. Scope is `guide`, `full` or `focused`. Declare supported themes and, only for an agreed single platform, a `single_platform_reason` with appropriate widths. Include happy and every applicable state. Actions are independent probes starting from a fresh page. Use unique CSS selectors. The expected result must become visible only after clicking. For navigation add `"to": "V-2"` and the matching destination ID and file. For a static guide or focused view only, use an empty actions array with a substantive `static_reason`. Exercise complex multi-step journeys separately.
   Prefer a single responsive control. When layouts use different controls, add `"click_by_width": {"375": "#export-mobile"}` beside `"click": "#export"` on the action. Keys must be declared widths. Every selector must resolve to one visible, focusable control with the expected effect. Keep traces in metadata and provide a way to read truncated content.
3. Write tokens.css, licensed local assets, and each file under screens/ or components/. Link ../tokens.css. Include a viewport meta tag, a .app-frame containing main and actual scene content inside elements with `data-scene` equal to the state. Load ../preview-chrome.js at the end of body. It sets main's data-state and root data-theme and data-vp, and hides inactive scenes. Respect [hidden] in styles. Keep all rendered dependencies outside reviews/. Optionally include directions/comparison.html and components/index.html.
4. Hand off shell generation to the implementer profile, limited to the mockup folder. Run `python3 .agents/skills/create-mockup/scripts/gallery.py docs/mockups` with the actual directory. This regenerates index.html and preview-chrome.js only if absent or still managed. For a custom shell preserve it and merge changes manually using a scratch copy. Keep gallery links relative. Inspect the gallery and split preview before handoff.
5. Use verify-mockup and review-mockup. Save only evidence in reviews/. Every change outside reviews/ requires fresh browser evidence. Changes within reviews/ also invalidate prior owner approval. Record the exact digest from work_graph.py validate after verification and review. Keep dates, owner approval and subsequent decision records outside the hashed suite.
