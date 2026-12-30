---
name: verify-mockup
description: >
  Exercise an offline HTML prototype, capture screenshots and report missing screens, broken
  interactions and responsive defects. Use to verify a mockup before visual review or after an edit.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "50-verify"
---

# Verify mockups

Produce reproducible browser evidence for the exact declared preview.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Build or repair the suite | `create-mockup` |
| Judge hierarchy and visual polish | `review-mockup` |
| Exercise a production UI | `verify-ui` |

## Required inputs

- Read AGENTS.md, context/decision-rights.md, the UI inventory, prototype manifest and [suite contract](../create-mockup/references/suite.md). Stop on unknown scope.

## Human decisions (do not invent)

- Confirm platform exclusions, authorized evidence storage and manual verification identity. Never install browser tools implicitly.

## Procedure

Browser evidence is mandatory. At each width check the visible control, keyboard focus and result. Verify fixed actions leave the last entry reachable and full descriptions accessible. A static pass alone leaves verification pending.

1. As verifier, inspect HTML and scripts for unexpected code, private data or external resources before execution. Reject unsafe input. Compare required views, transitions, themes and states to the manifest. Run `python3 .agents/skills/verify-mockup/scripts/verify.py docs/mockups` with the actual folder. This runs the static check, then uses an optional installed Python browser automation library and compatible browser. Select an installed channel with `--channel` where necessary.
2. Without that runner, use `--plan` and save the printed JSON **outside the suite**. Exercise every target in the existing preview tool or ask the human verifier. Save clean PNGs under `reviews/screenshots/<id>-<width>-<state>-<theme>.png`. Record the browser name in `browser`, set `interactions_checked` true only after exercising every declared interaction, and record real findings, by and observations, mark passed only if witnessed and rerun with `--manual <witness.json>`. Without evidence report pending. Never copy old screenshots to cover gaps.
3. Inspect every rendered screen. Exercise primary journeys end to end, controls, modal focus and return, keyboard-only navigation, visible focus, reduced motion, long content, retry, pending double submit, back and state preservation. Check overlays, wrapping, sticky controls, theme contrast including gradients and hover, missing assets, empty states and actual mobile readability. Walk the preview controls and component gallery. Automated checks sample declared transitions and opaque text colors. Record all remaining issues for the reviewer.
4. For milestones include narrow and wide boundaries (320, 430, 1024 and 1920 when relevant). Review any warnings. Return defects to the author. Verify the revised suite again. Preserve the same environment and deterministic fixtures for comparisons.

## Output

- Use [output guidance](references/evidence.md) when preparing the handoff.
- `reviews/verification.json`, clean screenshots and observed journey results. Use the printed verification hash for review.

## Quality bar

- [ ] Every declared case passed with a screenshot and every critical route was exercised.
- [ ] No missing screens, blocked actions, unreviewed warnings or unresolved visual defects are reported as verified.

## Done

Give the path, case count, outstanding findings and next skill `review-mockup` or `create-mockup`.
