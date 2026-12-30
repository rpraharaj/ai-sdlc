---
type: prd
title: Fixture Ledger export
description: Synthetic example for disposable delivery checks.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: [discovery, prd]
verified: []
---

# Export filtered ledger entries

## Problem
Analysts repeatedly copy posted entries from a filtered ledger by hand.

## Audience
An analyst with journal-read access needs the active book and date range.

## Assumptions
The existing read permission and posted-entry query are authoritative. Confirm both before rollout.

## Goals
G-1 Export the rows currently in scope without manual copying.

## Non-goals
Scheduled jobs and other formats are out of scope.

## Scope
Use the existing read-only ledger source and export CSV on demand.

## Journeys
US-1 Select a book and a date range, request export, then compare rows.
An empty range returns only headers. A denied request creates no file.

## Success
The downloaded rows and column order match the filtered view.

## Test scenarios and acceptance criteria

| Scenario | Goal | Expected |
| --- | --- | --- |
| TS-01 | G-1 | Active book and dates only |
| TS-02 | G-1 | Header only on empty |
| TS-03 | G-1 | Permission denial |

| ID | Outcome | Scenario |
| --- | --- | --- |
| AC-01 | CSV matches the active filters | TS-01 |
| AC-02 | Empty ranges retain the header | TS-02 |
| AC-03 | Denied requests create no output | TS-03 |
