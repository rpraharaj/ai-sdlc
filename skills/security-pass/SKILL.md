---
name: security-pass
description: >
  Threat-model a diff or update docs/security/threat-model.md and security
  audits (authz, STRIDE, injection, secrets, PII, supply chain). Use for
  auth, input, HTML, URLs, webhooks, secrets, or threat model updates.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.4.0"
  stage: "50-verify"
---

# Security pass

Adversarial security review of **a code delta** OR creation/maintenance of the repository's living **system threat model** (`docs/security/threat-model.md`). Do not edit product code unless asked to fix what you found.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Data classification and retention rules only | `classify-data` |
| Compliance / legal audit outside engineering scope | stop — escalate to security/legal owner |
| Merge gate | `ready-to-merge` (it dispatches this) |

## Required inputs

- For a **diff pass**: the current diff + `AGENTS.md` + `docs/security/threat-model.md` (if present)
- For a **living threat model**: architecture/design/PRD docs, `context/resources.yaml`, and `docs/data/logical-model.md` (if present)

## Human decisions (do not invent)

- Broadening authz to “fix” a fail (forbidden)
- Accepting any residual security risk (requires a named human signer from `context/decision-rights.md`)

## Procedure

1. Choose mode:
   - **Diff pass (default during review / `ready-to-merge`):** inventory new/changed reachable surfaces, trust boundaries, authz, secrets/PII. If empty, report **no new reachable surface** and still scan for leaked secrets. Walk authorization (IDOR/tenant isolation), untrusted input to sinks, injection/traversal, SSRF, uploads, XSS/CSP, secrets, and PII. Check that tracked docs/plans contain no live public server IPv4 addresses or production PaaS resource IDs (use RFC 5737 placeholders such as `203.0.113.10`). When the diff touches containers or reverse-proxy config (`Dockerfile*`, `nginx*`, `deploy/**`), verify security headers (`Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`) on **every** route class (`/`, `/assets/*`, `/healthz`, runtime config JSON) — explicitly catching Nginx `location`-level `add_header` blocks that silently drop server-level headers. Write [references/security-template.md](references/security-template.md) with `file:line` findings (`bug` / `suggestion` / `nit`). If a new trust boundary or external integration was added, note the follow-up update to `docs/security/threat-model.md`.
   - **Living threat model (`docs/security/threat-model.md`):** open [references/threat-model-template.md](references/threat-model-template.md), map assets, trust boundaries, authN/authZ/tenant invariants, STRIDE threats (`TM-01`, `T-*`), supply chain/secrets controls (including 7-day minimum dependency publication age and `license_exceptions` review dates), and AI/LLM threats (or `n/a`). Link tasks mitigating threats via `x-sdlc-threats: ["TM-01"]` so `work_graph.py` validates threat traceability. Leave residual risk sign-off unassigned until a human signs; validate with `work_graph.py validate` and link in `docs/index.md`.
   - **Point-in-time security audits (`docs/security/audits/`):** store date-stamped audit reports as immutable snapshots at `docs/security/audits/<YYYY-MM-DD>-<scope>.md` (OKF `type: threat-model` or `qa`) and keep `docs/security/threat-model.md` as the living baseline.

## Output

- Path: reply (diff pass) OR `docs/security/threat-model.md` (living threat model)
- Template: `references/security-template.md` (diff pass) or `references/threat-model-template.md` (living threat model)

## Quality bar

- [ ] Reachable surfaces and trust boundaries are explicitly inventoried
- [ ] Secrets check is explicit (`pass` or `fail`); zero secrets written
- [ ] Every diff finding cites a concrete `file:line` and real attack path (no hypothetical noise)
- [ ] Living threat models cover all STRIDE categories and leave residual risk sign-off to a named human

## Done

Pass | fail (for diff pass) or path to `docs/security/threat-model.md`. Code fixes are `implement-change` + `write-tests`.
