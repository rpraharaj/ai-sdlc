---
type: qa
title: "UAT pack: <slug>"
description: "User acceptance testing scenarios, sign-off criteria, and owners."
status: draft
tags: [qa, uat]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# UAT: <title>

Keep every heading. Write `n/a` when a section does not apply. Do not invent signers or live data.

- **Status:** draft | ready | in-progress | signed | failed
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Requirements:** <path>
- **Signer:** <role from decision-rights or `unassigned — need human`>

## Summary

<what the business will prove>

## Environment

<name from `context/environments.md` or `unknown`>

## Data

- Kind: synthetic | waived by <name>
- Notes:

## Scripts

### U-1 — <name>

- Traces to: R-…
- Actor:
- Steps:
  1.
- Expected:
- Result: pass / fail / not run

### U-2 — …

## Exit criteria

<PRD success checks, copied as yes/no, or `unknown — need human`>

- [ ]

## Open questions

- Blocking:
- Non-blocking:

## Next

<human sign | cut-release | ship-notes | stop — need user>
