---
name: setup-context
description: >
  Bootstrap and human-certify context/ files, resources.yaml, owners,
  delivery tier, and governance mode. Use when asked to set up or configure
  this project/framework or certify onboarding drafts. Do not invent owners.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.4.0"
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
- External systems of record and connected resources not visible in code (MCP servers, dev datastores, CLIs, sibling repos, design systems, observability/flags, external docs) plus their allowed `mode` (`read-only` / `draft-only` / `write-with-approval` / `forbidden`)
- Certification of any `INFERRED` or `AMBIGUOUS` domain glossary terms and forbidden confusions

## Procedure

After installation run `python3 .agents/skills/project-memory/scripts/work_graph.py preflight --compact` in the actual client session. Report denied write capabilities and arrange an authorized handoff before tracked edits.

**Source toolbox boundary.** If the current folder is the AI SDLC source toolbox (root maintainer instructions or the pack installer and source catalog), stop. Never scaffold a product, configure product context or offer a nested alternative here. Keep the toolbox untouched. Ask for a separate sibling project folder or the path of an existing product repository. Follow the root installation instructions there.

Record the applicable [project profile](../project-memory/references/artifacts.md) in the definition of done for M/L and specialist S projects. Run `work_graph.py artifacts --compact` before generating documents. Establish build commands after scaffolding, then certify the definition of done.

Use [candidate verification](../project-memory/references/verification.md) to link scope, obtain digest-bound approvals, and map required check IDs to the actual commands.

Use [project memory](../project-memory/SKILL.md) to capture the certified context baseline under a dedicated onboarding work ID once the human confirms the answers. Work in `planner` mode when persisting docs; preserve every non-template fact already in `AGENTS.md` or `context/`.

1. **Extract:** Inspect `AGENTS.md`, `context/*.md`, and any `docs/architecture/baseline-evaluation.md` from `onboard-codebase`. Classify the repo as **greenfield** (no runnable app yet) or **brownfield** (existing codebase).
2. **Draft:** Pre-fill everything already proven by observed files (`EXTRACTED`) — check commands, CI, local schemas, existing doc homes, IaC environments, and non-secret `context/resources.yaml` clues (plus any MCP servers/CLIs already visible in the host session, defaulting to `mode: read-only` and `prod_rule: human-only`). Keep every unverified guess labeled `INFERRED` and every conflict or missing human policy labeled `AMBIGUOUS`.
3. **Validate:** Check drafted commands against CI/manifests, check glossary terms for duplicate or conflicting meanings across services, and verify no secret values or connection-string passwords appear anywhere.
4. **Human-Certify (targeted interview — never ask the user to hand-edit YAML):** Open [references/context-interview.md](references/context-interview.md) (and [references/resources-guide.md](references/resources-guide.md) when populating `context/resources.yaml`). Present what you already detected as a short plain-English recommendation, and ask **only** for the missing or `INFERRED`/`AMBIGUOUS` items — never re-ask facts already extracted from the repo and never interrogate all 8 resource sections upfront. Ask one focused question at a time (or at most one short batch of 3–5 independent questions):
   - Governance mode (`solo-small-team` vs `enterprise-multi-role`) and named owner(s)
   - Delivery tier (`S`, `M`, or `L` from `workflows/idea-to-production.md`), recorded as `- **Delivery tier:**` under `## Delivery profile` in `context/definition-of-done.md`; recommend one from the project's shape and let the owner choose (Tier L turns on enforced traceability)
   - Approval home and production deploy rule (remember: money, billing, and unattended production deploy remain human-controlled in *every* mode)
   - External systems (`systems-of-record.md`), recommended connected MCPs/dev datastores/CLIs/reference docs (`context/resources.yaml`, confirming `read-only` vs `write-with-approval`), and real environments (`environments.md`, or `n/a` with reason for local-only tools)
   - Domain terms and "not to be confused with" distinctions (`glossary.md`)
5. **Persist & verify:** Update `context/decision-rights.md`, `context/glossary.md`, `context/systems-of-record.md`, `context/resources.yaml`, `context/definition-of-done.md`, `context/environments.md`, and root/package `AGENTS.md` (preserving existing rules). Strip any accidentally pasted credentials before writing `context/resources.yaml`, then run `python3 .agents/skills/pack-doctor/scripts/doctor.py check --compact` (if installed) to confirm zero syntax, secret, prod-rule, or local-path errors. If `docs/index.md` does not exist yet, create it from [references/docs-index-template.md](references/docs-index-template.md) linking the repo's canonical doc homes (including optional `docs/security/threat-model.md` and `docs/data/logical-model.md`). Mark confirmed glossary entries `certified` with signer/date and populate `verified` in OKF frontmatter; leave anything still open as `unknown` or `draft`.
6. Record the certified baseline revision in `project-memory` (or hand off the proposed record if read-only). When `project-wiki` is installed and `docs/wiki/index.md` does not exist yet, seed the greenfield skeleton (`Planned` capabilities) or bootstrap the brownfield Day-1 Spine (`index.md`, `capabilities/_index.md`, `personas/engineering.md`), then silently refresh the visual Command Center via `python3 .agents/skills/command-center/scripts/dashboard.py build --compact` (when installed) so the user can open `.agents/cache/command-center.html` immediately.

## Output

- Path: updated `context/*.md`, `context/resources.yaml`, `AGENTS.md`, and `docs/index.md` (plus nested package `AGENTS.md` for monorepos when confirmed)
- Template: [references/context-interview.md](references/context-interview.md), [references/resources-guide.md](references/resources-guide.md), and [references/docs-index-template.md](references/docs-index-template.md)

## Quality bar

- [ ] Governance mode (`solo-small-team` or `enterprise-multi-role`) and real owner(s) are explicitly recorded in `context/decision-rights.md`
- [ ] Hard safety rows (production change, money/billing, legal/compliance) remain human-controlled
- [ ] Every fact extracted from files cites its source; every certified term/rule was confirmed by a human
- [ ] Unknown commands or environments remain `(unknown)` or `n/a` with reason — never invented
- [ ] Existing `AGENTS.md` rules and program facts were preserved, not overwritten

## Done

1. List of updated context files, chosen governance mode, and delivery tier
2. Remaining `unknown` or `draft` items (if any)
3. Next skill: `shape-idea` / `write-prd` / `start-project` (greenfield) or `verifier` baseline check → `shape-work` / `deliver-slice` (brownfield)
