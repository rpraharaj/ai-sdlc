---
name: write-postmortem
description: >
  Write a blameless postmortem (RCA) from observed incident timeline, blast
  radius, contributing causes, and follow-up actions. Use after an outage is
  resolved or asked for a postmortem or RCA. Never blame individuals.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "60-release"
---

# Write postmortem

Turn a resolved incident into a **blameless, evidence-backed post-incident review** with concrete follow-up work that prevents recurrence. This is not `incident-triage` (active fire response) and not `debug` (finding an active bug in code).

Do not assign blame to individuals or teams. Do not invent timestamps, customer counts, SLO impact, or root causes when telemetry was missing — write `unknown` and capture the observability gap as a follow-up action.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Incident is still active / users impacted right now | `incident-triage` first |
| Need operational diagnose/mitigate steps for on-call | `write-runbook` |
| Need to define missing logs, metrics, or alerts | `spec-observability` |
| Non-urgent bug without an incident | `triage-defect` or `debug` |

## Required inputs

- Incident notes (from `incident-triage`), alert/deploy timeline, or observed logs/commits
- `context/environments.md`, `context/decision-rights.md`, and `context/systems-of-record.md` when present

If there is no observed incident record or timeline at all, **stop** and ask the owner for the observed start, detection, mitigation, and symptom facts.

## Human decisions (do not invent)

- Final incident severity classification and external customer-communication decisions
- Priority, owner, and due dates for preventative follow-up actions
- Publishing or sharing the postmortem outside the repository

## Procedure

Use [project memory](../project-memory/SKILL.md) to recover the incident work ID, related fix commits, revert records, and open bugs. Capture the postmortem path and link each high-priority preventative action back to the incident work ID (or external tracker ID from `context/resources.yaml`).

1. Read `AGENTS.md`, `context/environments.md`, `context/systems-of-record.md`, and any linked incident notes, revert commits, hotfix PRs, or runbooks.
2. Reconstruct the **factual timeline** strictly from observed evidence (timestamps with timezone, deploys, alerts, human decisions, mitigation, full recovery). Mark unrecorded intervals `unknown`.
3. Separate **trigger** (what started the failure), **contributing factors** (architecture, guardrails, config, testing, rollout, or process gaps that allowed it), and **detection / mitigation friction** (why it took as long as it did). Write in blameless systems language — focus on mechanisms, never people.
4. Quantify **blast radius and impact** strictly from observed telemetry or ticket counts; label unmeasured impact `unknown` (never guess percentages or revenue loss).
5. Draft concrete **preventative action items** categorized across `Prevent`, `Detect` (`spec-observability`), `Mitigate` (`write-runbook` / `plan-rollback`), and `Verify` (regression tests / `acceptance_guard.py`). Every action must have a concrete deliverable, priority, and named owner (or `unassigned` for human assignment).
6. Open [references/postmortem-template.md](references/postmortem-template.md) and write the OKF artifact to `docs/ops/postmortem-YYYY-MM-DD-<slug>.md` (or the repo's existing postmortem home). Keep `status: draft` and `verified: []` until the incident owner reviews and approves it. Link it from `docs/index.md` if present.

## Output

- Path: `docs/ops/postmortem-YYYY-MM-DD-<slug>.md` (or the consuming repo's existing incident review home)
- Template: [references/postmortem-template.md](references/postmortem-template.md)
- Keep every heading; write `n/a` with a reason if unused

## Quality bar

- [ ] Strictly blameless: focuses on system/process mechanisms, never individuals
- [ ] Every timeline entry and impact metric cites observed evidence or is explicitly marked `unknown`
- [ ] Distinguishes trigger, contributing factors, and detection/mitigation gaps
- [ ] Every preventative action names a concrete artifact/change, category, and owner (or `unassigned`)
- [ ] Artifact uses OKF frontmatter with `status: draft` and `verified: []` pending human sign-off

## Done

1. Path to the postmortem document
2. Summary of root trigger, key contributing gaps, and count of follow-up actions
3. Next skill: `write-runbook`, `spec-observability`, or `shape-work` for the highest-priority preventative action
