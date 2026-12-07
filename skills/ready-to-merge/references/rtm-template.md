---
type: qa
title: "Ready-to-merge: <id>"
description: "Revision-bound verification verdict, check outputs, mechanical guards, dispatches, and approvals."
status: draft
tags: [qa, ready-to-merge]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Ready to merge: yes | no

<!-- For routine local checks in chat, present a concise plain-English summary (Verdict, Checks run + counts, Blocking issues, Not checked / risks). Use the full audit table below for PRs, releases, Tier L, or when asked. -->

- Mechanical checks: pass | fail | blocked
- Secrets scan: pass | fail
- Acceptance guard (`acceptance_guard.py`): pass | fail | waived (<ref>) | n/a (<reason>)
- Work-graph & OKF (`work_graph.py validate`): pass | fail | n/a (<reason>)
- Project memory blockers & `S1`/`S2` bugs (`memory.py check`): clear | blocked (<ids>) | n/a
- Pack doctor (`doctor.py check`): ok | needs_attention | blocked | n/a
- Slice close-out (`doctor.py closeout`): clean | needs_closeout (<item ids>) | n/a
- Must coverage (`work_graph.py coverage`): traced <covered>/<total>, tested <tested>/<total>; untraced Must: <ids or none>; untested Must: <ids or none>
- Engineering bar: pass | fails… | waivers…
- Acceptance criteria: pass | fail | n/a
- Dispatched passes: <security-pass / performance / production-pass / data-change / verify-ui / none>

## Verification evidence

- Target revision / working-tree content digest:
- Base revision:
- Target release environment, or `n/a` for a local merge check:
- Check environment and checkout revision for release verification:
- Definition of done / acceptance sources:
- Human approval and waiver evidence (from the home named in `context/decision-rights.md`):

| Required check / guard / dispatch / acceptance id | Command or observation | State | Exit status | Output / evidence | Revision | Waiver or n/a reason |
| --- | --- | --- | --- | --- | --- | --- |
| | | pass / fail / not applicable / unknown / not run | | | | |

## Gap triage

Classify any uncovered requirement, pending test, or failed non-waived check as `fix now`, `defer`, `withdraw`, or `accept` (revision-bound human waiver):

| Gap / ID | Disposition (`fix now` / `defer` / `withdraw` / `accept`) | Target / Owner / Waiver ref |
| --- | --- | --- |
| | | |

Required unknown, unrun, or failed checks block Ready without an authorized, revision-bound waiver. Retain the fields above for older consumers; this table adds evidence to them.
