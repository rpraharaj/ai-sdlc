---
type: threat-model
title: "Threat model: <system>"
description: "Living STRIDE threat model, trust boundaries, authz/tenant invariants, external integration risks, supply chain, and AI/LLM guardrails."
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [security, threat-model, stride]
sources:
  - path: "<architecture-or-prd-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "THREAT-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Threat model: <system>

Living system threat model for this repository. Update whenever a new trust boundary, auth flow, data store, public API, external integration, or AI capability is introduced. Keep every heading; write `n/a — <reason>` when unused. Never invent compliance claims or store secrets here.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Author:** <names or "this session">
- **Security reviewer / owner:** <name from `context/decision-rights.md` or `unassigned`>
- **Related:** <architecture / logical-model / classify-data / contracts>

## 1. Assets & trust boundaries

```mermaid
flowchart LR
  User["Untrusted Client"] -->|"TLS / AuthN"| Edge["API / Web Edge"]
  Edge -->|"AuthZ + Tenant Scope"| Core["Core Services"]
  Core --> DB[("Datastores")]
  Core -->|"Signed / Scoped"| Ext["External APIs / Webhooks"]
```

| Asset / surface | Sensitivity (`public` / `internal` / `PII` / `restricted`) | Trust boundary crossed | Entry points |
| --- | --- | --- | --- |
| | | | |

## 2. Authentication, authorization, sessions & tenant isolation

- **AuthN & session lifecycle:** <from `context/systems-of-record.md` or `unknown`; short-lived access tokens, refresh-token rotation + reuse detection, logout-everywhere/revocation, MFA/SSO edge cases>
- **AuthZ model:** <default-deny RBAC/ABAC/ReBAC — cite policy file from `context/resources.yaml`>
- **Admin / support impersonation:** <time-boxed, explicit reason, recorded in immutable audit trail as `actor_id` + `impersonator_id`, or `n/a`>
- **Tenant isolation invariant:** <how cross-tenant IDOR is structurally prevented in every query/cache/job>
- **Webhook, SSRF & external integration trust:** <raw-body HMAC signature verification, replay window, outbound SSRF private/link-local/metadata IP blocking (`169.254.169.254`, RFC1918) after DNS resolution and on redirects, or `n/a`>
- **File upload & browser security controls:** <magic-byte MIME verification, size caps, malware scan hook, isolated download origin with `Content-Disposition: attachment`; CSP, HSTS, `X-Content-Type-Options: nosniff`, strict CORS allowlist, or `n/a`>
- **Immutable audit trail:** <tamper-evident log of sensitive mutations with actor, tenant, redacted diff, request ID, and UTC timestamp, or `n/a`>

## 3. STRIDE threat matrix

| ID | Category (`S`/`T`/`R`/`I`/`D`/`E`) | Target surface | Attack scenario | Likelihood / Impact | Concrete mitigation (code / test / infra) | Status (`mitigated` / `open` / `accepted-risk`) |
| --- | --- | --- | --- | --- | --- | --- |
| TM-01 | S (Spoofing) | | | | | |
| TM-02 | T (Tampering) | | | | | |
| TM-03 | R (Repudiation) | | | | | |
| TM-04 | I (Info Disclosure) | | | | | |
| TM-05 | D (Denial of Service) | | | | | |
| TM-06 | E (Elevation of Privilege) | | | | | |

## 4. Supply chain, crypto, key rotation & package governance

- **Secrets & zero-downtime key rotation:** <secret store *name* only from `context/resources.yaml` — never values; Argon2id/bcrypt/scrypt password hashing; constant-time token/HMAC compare; dual-key verify window for signing/webhook key rotation>
- **Package registries, CVE, 7-day age & license policy:** <obey `context/resources.yaml` (`package_registries`, `stack_boundaries`, `license_exceptions` with `review_by` dates); pinned lockfiles; 7-day minimum package publication age for new/upgraded deps (unless urgent zero-day CVE with explicit human approval); automated CVE/SCA audit (`audit_command`) & SBOM check in CI; OSS license allowlist>
- **CI / release provenance:** <branch protection, human approval gates, artifact signing, or `n/a`>

## 5. AI / LLM & automated-agent threats

Cover prompt injection, indirect untrusted data, excessive tool agency, PII leakage, and output validation (or write `n/a — no AI/LLM features`).

| ID | Threat (OWASP LLM) | Mitigation & human-in-the-loop boundary | Verification |
| --- | --- | --- | --- |
| TM-AI-01 | | | |

## 6. Residual risk sign-off

Every `accepted-risk` item requires a named human owner from `context/decision-rights.md`.

| Threat ID | Residual risk | Compensating control | Named signer & date | Review / expiry date |
| --- | --- | --- | --- | --- |
| | | | | |

## Next

<write-design | write-dev-tasks | classify-data | ready-to-merge | stop — need user>
