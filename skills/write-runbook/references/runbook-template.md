---
type: runbook
title: "<failure mode>"
description: "<diagnose, mitigate, rollback, and escalation steps for one operational failure mode>"
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [runbook, operations]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Runbook: <failure mode>

Keep every heading. Write `n/a` when a section does not apply. Do not invent dashboards, on-call, or credentials.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Related:** <design / incident / NFR / none>

## Summary

<what is broken and who feels it>

## Symptoms

| Signal | Where (system from systems-of-record) | Looks like |
| --- | --- | --- |
| | or `unknown` | |

## Diagnose

1. <command or click this program already has — or `unknown`>

## Mitigate

1. <human-run step>
2. What this does **not** fix:

Agents do not run production mitigate steps.

## Rollback

<one spoken sentence + steps, or `n/a` and why>

## Escalate

- Role: <from decision-rights or `unassigned`>
- When:

## After

- Follow-up artifact: <incident doc / ticket id / none>

## Open questions

- Blocking:
- Non-blocking:

## Next

<plan-rollback | spec-observability | incident-triage | stop — need user>
