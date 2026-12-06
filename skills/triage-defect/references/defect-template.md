---
type: qa
title: "Defect triage: <id>"
description: "Severity, blast radius, reproduction, and ownership for a reported defect."
status: draft
tags: [qa, defect]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Defect: <id or title>

Keep every heading. Write `n/a` when a section does not apply. Do not invent repro or blame.

- **State:** see project memory (`memory.py log --kind bugs`, handle such as `BUG-1a2b3c4d`) — do not track status here
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Tracker:** <id or `none`>
- **Severity:** unassigned — need human | …

## Actual

## Expected

## Repro

<steps or `unknown`>

## Environment

<from context/environments.md or `unknown`>

## Blast radius

<evidence or `unknown`>

## Likely layer

UI / API / data / env / unknown

## Open questions

- Blocking:
- Non-blocking:

## Next

<debug | shape-work | incident-triage | stop — need user>
