---
type: wiki
title: "Capability: <Capability Name>"
description: "Living functional guide, visual flow, and business rules for <Capability Name>."
status: draft
tags: [wiki, capability]
sources:
  - path: "<src/path/to/primary-module>"
    revision: "<git-sha>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: WIKI-CAP-<SLUG>
x-sdlc-answers: "How does <Capability Name> work today and what business rules govern it?"
---

# Capability: <Capability Name>

- **Lifecycle status:** `Planned` | `Beta / Flagged (<flag>)` | `Live` | `Deprecated (sunset: YYYY-MM-DD)` | `Archived`
- **Owner:** `<team or role, or unassigned>`
- **Replaced by:** `n/a` *(required if Deprecated or Archived)*

## What it does & who uses it

<Plain-English 2–4 sentence explanation that a non-engineer can understand immediately.>

## Visual user journey & state flow

```mermaid
flowchart LR
  Start["Trigger / Entry"] --> Validate["Validate Business Rules"]
  Validate -->|valid| Execute["Apply Action & Persist"]
  Validate -->|invalid| Reject["Return Clear Error"]
  Execute --> Done["Confirmed Outcome"]
```

## Features & key user flows

1. **<Primary flow>:** <step-by-step behavior as it actually works today>
2. **<Key edge case or exception flow>:** <what happens on invalid input, failure, or permission denial>

## Business rules catalog

> Tag each rule `CERTIFIED` (human SME verified), `EXTRACTED` (observed in code/tests), or `INFERRED` (needs SME sign-off).

| Rule ID | Business Rule | Verification | Enforced in (Code / Test) |
| --- | --- | --- | --- |
| `BR-<CAP>-01` | <Plain-English rule statement with exact threshold/condition> | `EXTRACTED` | `<path/to/file>` · `<path/to/test>` |

## Data, APIs & integrations touched

- **Entities / tables:** `<link to docs/data/logical-model.md>` (or `n/a`)
- **APIs / events:** `<link to docs/contracts/...>` (or `n/a`)
- **External systems:** `<names matching context/systems-of-record.md>` (or `n/a`)
- **Feature flags / config:** `<flag names from context/resources.yaml>` (or `n/a`)

## Known limits, troubleshooting & FAQ

- <Real observed limitation, quota, or support note — or `n/a`>
