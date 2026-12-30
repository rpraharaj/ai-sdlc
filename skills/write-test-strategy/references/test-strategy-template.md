---
type: qa
title: "Test strategy: <slug>"
description: "Test levels, risk focus, environments, and quality gates for an initiative."
status: draft
tags: [qa, strategy]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-artifacts: [test-strategy]
x-sdlc-work: "<work-or-issue-id>"
---

# Test strategy: <title>

Keep every heading. Write `n/a` when a section does not apply. Do not invent environments or commands.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Related:** <requirements / NFR / contracts / process / none>

## Summary

<how we will know this change is safe, in a few sentences>

## Scope

- In:
- Out:

## Risks and layers

| Risk | Traces to | Layer that catches it | Notes |
| --- | --- | --- | --- |
| | requirement / NFR / contract | unit / contract / UI / UAT / monitor | |

## Environments

<names from `context/environments.md` only — or `unknown`>

## Commands

- Mechanical tests: <from `AGENTS.md` or `(unknown)`>

## Will not automate

- <what + why>

## Open questions

- Blocking:
- Non-blocking:

## Next

<plan-uat | write-test-plan | write-tests | stop — need user>
