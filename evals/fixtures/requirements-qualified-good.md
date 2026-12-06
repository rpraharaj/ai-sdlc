---
type: requirements
title: "Auth requirements (qualified IDs)"
description: "Sample requirements fixture using qualified R-/SC- IDs, outline/withdrawn statuses, @deferred, and business rules."
status: draft
tags: [eval, requirements]
sources:
  - path: "evals/fixtures/prd-good.md"
    revision: "fixture"
generated:
  by: "eval-fixture"
  at: "2026-12-01"
verified: []
x-sdlc-id: "REQ-AUTH-01"
x-sdlc-work: "work:auth-eval"
---

<!-- eval-pass: qualified-requirements -->

# Requirements: Auth

## Functional requirements

| Id | Statement | Priority | Status | Traces to | Acceptance |
| --- | --- | --- | --- | --- | --- |
| R-AUTH-001 | WHEN credentials are valid, THE SYSTEM SHALL issue a short-lived token | Must | active | G-1 | 200 + JWT |
| R-AUTH-002 | WHEN SSO is enabled, THE SYSTEM SHALL redirect to configured IdP | Should | outline | G-1 | 302 |

## Business rules

| Id | Rule | Source / Owner | Enforced by |
| --- | --- | --- | --- |
| BR-AUTH-01 | Lock account for 15 minutes after 5 consecutive failed logins | Security | auth service |

## Deferred requirements

| Id | Statement / summary | Target slice | Owner & reason |
| --- | --- | --- | --- |
| R-AUTH-003 | Hardware passkey enrollment @deferred | Slice 2 | PM |

## Withdrawn requirements

| Id | Reason | Replaced by | Date |
| --- | --- | --- | --- |
| R-AUTH-004 | Legacy basic auth removed (never reuse ID) | R-AUTH-001 | 2026-12-01 |

## Testable scenarios (Given / When / Then)

```gherkin
@SC-AUTH-01 @R-AUTH-001 @POS
Scenario: Valid login issues token
  Given an active user account
  When valid credentials are submitted
  Then a signed access token is returned
```
