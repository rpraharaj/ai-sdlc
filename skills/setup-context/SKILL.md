---
name: setup-context
description: >
  Bootstrap and human-certify a repository's program context files and
  governance mode for either a brand-new project or an existing codebase.
  Use when the user says set up this project, let's get started, configure
  this framework, initialize project rules, or when context templates are
  blank or certifying drafts from onboard-codebase. Do not invent owners,
  SLOs, or production credentials.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "70-govern"
---

# Setup context

Turn blank `context/` templates — or evidence-backed drafts from `onboard-codebase` — into **human-certified program context** so every downstream skill can run without deadlocking on unknown owners or policies. This is not `write-prd` and not `implement-change`.

Do not invent owners, systems, environments, or approval rules. Never mark an `INFERRED` or `AMBIGUOUS` item `certified` without the human's confirmation.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Existing complex repo has not been scanned yet | `onboard-codebase` first, then return here |
| Still exploring an early product idea before a repo | `shape-idea` |
| Ready to scaffold runnable code for a chosen stack | `start-project` |
| Updating one specific architecture decision | `record-decision` |
| Setting up CI or a release pipeline | `setup-ci-cd` |

## Required inputs

- Root `AGENTS.md` and `context/` files (blank templates or existing files to preserve)
- For an existing codebase: the `onboard-codebase` evaluation draft (if absent and runnable code exists, stop and recommend `onboard-codebase` first unless the user explicitly chooses a manual interview)

## Human decisions (do not invent)

- **Governance mode:** `solo-small-team` (one or a few builders; lightweight human confirmation in chat/PR) vs `enterprise-multi-role` (separate named signers and formal approval log)
- Real decision owners, approval home, and production deploy authority
- External systems of record not visible in code (work tracker, observability, design tool)
- Certification of any `INFERRED` or `AMBIGUOUS` domain glossary terms and forbidden confusions

## Procedure

Use [project memory](../project-memory/SKILL.md) to capture the certified context baseline under a dedicated onboarding work ID once the human confirms the answers. Work in `planner` mode when persisting docs; preserve every non-template fact already in `AGENTS.md` or `context/`.

1. **Extract:** Inspect `AGENTS.md`, `context/*.md`, and any `docs/architecture/baseline-evaluation.md` from `onboard-codebase`. Classify the repo as **greenfield** (no runnable app yet) or **brownfield** (existing codebase).
2. **Draft:** Pre-fill everything already proven by observed files (`EXTRACTED`) — check commands, CI, local schemas, existing doc homes, and IaC environments. Keep every unverified guess labeled `INFERRED` and every conflict or missing human policy labeled `AMBIGUOUS`.
3. **Validate:** Check drafted commands against CI/manifests, check glossary terms for duplicate or conflicting meanings across services, and verify no secret values appear anywhere.
4. **Human-Certify (targeted interview):** Open [references/context-interview.md](references/context-interview.md). Ask **only** for the missing or `INFERRED`/`AMBIGUOUS` items — never re-ask facts already extracted from the repo. Ask one focused question at a time (or at most one short batch of 3–5 independent questions):
   - Governance mode (`solo-small-team` vs `enterprise-multi-role`) and named owner(s)
   - Approval home and production deploy rule (remember: money, billing, and unattended production deploy remain human-controlled in *every* mode)
   - External systems (`systems-of-record.md`) and real environments (`environments.md`, or `n/a` with reason for local-only tools)
   - Domain terms and "not to be confused with" distinctions (`glossary.md`)
5. **Persist:** Update `context/decision-rights.md`, `context/glossary.md`, `context/systems-of-record.md`, `context/definition-of-done.md`, `context/environments.md`, and root/package `AGENTS.md` (preserving existing rules). If `docs/index.md` does not exist yet, create it from [references/docs-index-template.md](references/docs-index-template.md) linking the repo's canonical doc homes (including optional `docs/security/threat-model.md` and `docs/data/logical-model.md`). Mark confirmed glossary entries `certified` with signer/date and populate `verified` in OKF frontmatter; leave anything still open as `unknown` or `draft`.
6. Record the certified baseline revision in `project-memory` (or hand off the proposed record if read-only).

## Output

- Path: updated `context/*.md`, `AGENTS.md`, and `docs/index.md` (plus nested package `AGENTS.md` for monorepos when confirmed)
- Template: [references/context-interview.md](references/context-interview.md) and [references/docs-index-template.md](references/docs-index-template.md)

## Quality bar

- [ ] Governance mode (`solo-small-team` or `enterprise-multi-role`) and real owner(s) are explicitly recorded in `context/decision-rights.md`
- [ ] Hard safety rows (production change, money/billing, legal/compliance) remain human-controlled
- [ ] Every fact extracted from files cites its source; every certified term/rule was confirmed by a human
- [ ] Unknown commands or environments remain `(unknown)` or `n/a` with reason — never invented
- [ ] Existing `AGENTS.md` rules and program facts were preserved, not overwritten

## Done

1. List of updated context files and chosen governance mode
2. Remaining `unknown` or `draft` items (if any)
3. Next skill: `shape-idea` / `write-prd` / `start-project` (greenfield) or `verifier` baseline check → `shape-work` / `deliver-slice` (brownfield)
