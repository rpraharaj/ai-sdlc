---
type: solution
title: "Solution: <short title>"
description: "<one-sentence summary of the non-trivial problem and verified root-cause fix>"
status: draft
tags: [solution]
x-sdlc-applies-to: []
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-work: "<work-or-issue-id>"
---

# Solution: <short title>

Capture hard-won root causes and prevention rules once so future planning and debugging sessions never hit the same trap twice. Keep under 60 lines; no secrets or PII.

## Symptom

<exact error, failing behavior, or environment condition>

## Root cause

<file/symbol and underlying mechanism — not the surface symptom>

## Verified fix

- **Change:** <summary of fix + commit SHA or PR link>
- **Regression test:** <test file/case that pins this behavior>

## Prevention rule (for future sessions)

- <actionable rule or check to run whenever touching paths in `x-sdlc-applies-to`>
