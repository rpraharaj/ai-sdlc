---
type: contract
title: "Error code registry: <service-or-api>"
description: "Canonical machine-readable error codes, HTTP/RPC status mapping, retryability, public message templates, and deprecation policy."
status: draft
tags: [contract, api, error-codes]
sources:
  - path: "<api-contract-or-design-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "CONTRACT-ERR-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Error code registry: <service-or-api>

Product path: `docs/contracts/error-codes.md`. Every machine-readable error code returned to callers must be registered here. Never expose stack traces, SQL errors, or secrets in public error messages.

## 1. Canonical error envelope

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource does not exist.",
    "retryable": false,
    "request_id": "req_01H..."
  }
}
```

## 2. Error code catalog

| Error code | HTTP / RPC status | Retryable (`yes`/`no`) | Public message template | Internal cause / log fields | Owner |
| --- | --- | --- | --- | --- | --- |
| `VALIDATION_FAILED` | `400` / `422` | `no` | Input validation failed (`field`, `reason`). | Schema validation error | |
| `UNAUTHENTICATED` | `401` | `no` | Authentication is required. | Missing/expired token | |
| `FORBIDDEN` | `403` | `no` | You do not have permission for this action. | AuthZ or tenant check failed | |
| `RESOURCE_NOT_FOUND` | `404` | `no` | Requested resource was not found. | Missing entity or tenant-scoped miss | |
| `CONFLICT` | `409` | `no` | Request conflicts with current resource state. | Optimistic lock / duplicate key | |
| `RATE_LIMITED` | `429` | `yes` | Too many requests; retry after backoff. | Rate limiter bucket | |
| `UPSTREAM_UNAVAILABLE` | `503` | `yes` | Service temporarily unavailable. | Downstream timeout / circuit open | |

## 3. Stability & deprecation rules

- **Adding a code:** backward-compatible; register here before shipping.
- **Renaming or removing a code:** breaking change; requires a human breaking-change waiver and deprecation window.
- **Retired codes (never reuse):** <list or `none`>
