---
type: postmortem
title: "Postmortem: <incident title>"
description: "Blameless post-incident review, factual timeline, contributing factors, and preventative actions."
status: draft
tags: [postmortem, incident, operations]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<incident-or-issue-id>"
---

# Postmortem: <incident title>

Keep every heading. Write `unknown` where telemetry was absent and `n/a — <reason>` where a section does not apply. Never assign personal blame.

- **Status:** draft | review | stable
- **Incident date:** <YYYY-MM-DD>
- **Severity:** <program severity or `unassigned`>
- **Environment:** <from `context/environments.md` or `unknown`>
- **Incident commander / owner:** <name or `unassigned`>
- **Related artifacts:** <incident notes, hotfix PR/commit, revert commit, runbook>

## Summary

<2-3 sentences: what users or systems experienced, duration, and how service was restored>

## Blast radius & impact

- **Affected users / tenants / requests:** <observed evidence or `unknown`>
- **Data integrity impact:** <none | observed impact | `unknown`>
- **Duration (start -> detect -> mitigate -> resolved):** <observed or `unknown`>

## Timeline (observed)

| Time (TZ) | Event / decision | Source |
| --- | --- | --- |
| | | |

## Trigger & contributing factors

- **Immediate trigger:**
- **Contributing factors (system, code, test, rollout, config):**
- **What went well:**
- **What slowed detection or mitigation:**

## Preventative action items

| ID | Category | Action (concrete deliverable) | Priority | Owner | Target / Task |
| --- | --- | --- | --- | --- | --- |
| PM-01 | Prevent / Detect / Mitigate / Verify | | high / medium / low | `unassigned` | |

## Lessons for project memory

- <reusable engineering or operational lesson to capture via `memory.py` or `docs/solutions/`>

## Open questions

- Blocking:
- Non-blocking:

## Next

<write-runbook | spec-observability | shape-work | stop — need owner review>
