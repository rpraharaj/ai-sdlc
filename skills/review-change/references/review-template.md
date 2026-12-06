# Review

## Summary

- **What this change does:** <two or three plain-English sentences>
- **Assumed load:** <single-user CLI / batch job / concurrent multi-tenant service — from README/deploy config>

## Spec

**Stage 1 — Spec & Scope Compliance (blocking gate):** `pass` | `fail (missing / extra / wrong)` | `n/a — <reason>`

- Acceptance / `R-*` / `SC-*` coverage: `<each check mapped to diff evidence, or gap>`
- Goal-backward wiring (`artifacts` / `key_links` / no stubs): `<verified | gap | n/a>`

## Issues

**Stage 2 — Engineering Quality & Assumed-Load Audit:** number findings continuously across **Must fix** (`bug`), **Should fix** (`suggestion`), and **Nice to have** (`nit`) so the owner can say *"fix 1 and 3"*. Omit empty groups. Every finding requires a concrete failing case.

### Issue 1 — Must fix (Severity: bug | suggestion | nit)

- **File:** `<path:Lstart-Lend>`
- **What this is:** <1 sentence explaining what the code does>
- **Problem (concrete case):** <exact input/situation that produces the wrong result>
- **Fix (Suggestion):** <smallest concrete fix>
- **If we skip it:** <real consequence for users, data, or callers>
- **Status:** open

## Bar

<engineering-bar & `docs/engineering/dev-guidelines.md` summary; note any `shortcut:` ceilings checked>

## Verdict

- **Verdict:** Ship | Fix <issue numbers> first
- **Not checked:** <anything important that could not be verified, or `none`>
