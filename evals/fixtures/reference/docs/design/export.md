---
type: design
title: Fixture Ledger export
description: Synthetic example for disposable delivery checks.
status: draft
x-sdlc-work: work:app
x-sdlc-artifacts: [architecture, nfr, design, threat-model]
verified: []
sources:
  - path: docs/requirements/export.md
---

# CLI export

## Context
The CLI receives posted entries from the existing in-memory query.

## Proposed shape
Apply access checks, filter by book and day, then serialize rows through the standard CSV writer.

## Requirement coverage
R-EXP-1 maps to the predicate, R-EXP-2 to the writer and R-EXP-3 to the permission check.

## Approach
Reuse the filter and keep all writes within the selected stream.

## Failure
Report permission failures before creating output. Return an error on failed writes.

## STRIDE threat matrix
The existing authorization check must run before any ledger data is exported.

## Targets
Process rows in one pass. Verify the input iterator is consumed only once.

## Testing
Exercise both boundary dates, a different book, empty rows and a denied caller.
