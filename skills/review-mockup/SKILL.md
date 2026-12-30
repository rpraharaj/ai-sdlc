---
name: review-mockup
description: >
  Critique rendered prototype screenshots and interactions against a product brief, score the
  design and prioritize fixes. Use when a mockup feels generic or needs independent design review.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "50-verify"
---

# Review mockups

Provide an independent visual assessment backed by observed screens.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Generate or edit a screen | `create-mockup` |
| Gather missing browser evidence | `verify-mockup` |

## Required inputs

- Read AGENTS.md, context/decision-rights.md, the approved brief, UI inventory, manifest, fresh verification and screenshots. Stop if unavailable.

## Human decisions (do not invent)

- Design direction, scope or score exception and final approval belong to the owner. Require a reviewer independent of the author for final scoring. If unavailable leave review pending.

## Procedure

1. As reviewer, inspect clean screens before reading the author's rationale. Identify the intended task, first focal point, likely first click and recovery path. Compare with the brief, design tokens, task traces and references. Consult approved reference-only review guidance in context/resources.yaml when applicable. Keep the local scorecard authoritative. Inspect motion, busy states and small viewports in the prepared preview.
2. First critique structure, hierarchy, navigation, density, interactions and unnecessary decoration. Then evaluate typography, spacing, readability, alignment, originality, copy and final feedback. For every finding give view ID, evidence filename, severity, effect and recommended edit. Return edits to the author. Require fresh verification after changes.
3. Score only observed work using [the scorecard](references/scorecard.md). Save a separate review. A missing screen, failed journey, blocked keyboard or primary action, clipping, overflow, inaccessible content, missing required state, unverified view or unapproved design change always blocks handoff.
4. When ready, send the exact current digest from the verifier's work graph validation to the authorized owner. Record the actual decision per context/decision-rights.md. Never self-approve or edit reviewed mockups.

## Output

- Use [output guidance](references/scorecard.md) when preparing the handoff.
- `reviews/review.json` in the suite and a short findings summary.

## Quality bar

- [ ] Each checked view has traceable evidence and reasons for deductions. Unconfirmed outcomes remain pending.
- [ ] No rating overrides blockers. Approval references the current bundle.

## Done

Return review path, score, critical fixes and next step in `create-mockup` or `write-ui-spec`.
