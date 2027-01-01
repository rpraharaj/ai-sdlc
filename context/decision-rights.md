---
type: context
title: "Decision rights and governance mode"
description: "Governance mode (solo-small-team vs enterprise-multi-role), human signers, approval home, and waiver rules."
status: draft
tags: [context, governance, approvals]
verified: []
---

# Decision rights

Who decides. Skills draft; they do not take these decisions.

For linked upstream approvals, show the owner the artifact and its digest from `work_graph.py validate --compact`. Record the signer, date, digest and approval reference in `verified` and the approval home. Renew approval if the content changes. Bind exceptions to the approved revision, check, reason and expiry. The human owner confirms identity and authority.

## Governance mode

Choose one mode during `setup-context` (do not invent):

- **Mode:** `(unknown)` — set to `solo-small-team` or `enterprise-multi-role`
- **`solo-small-team`:** One owner (or a small team of 2–5) may hold several roles below. An explicit human confirmation in chat, a PR review, or a commit referencing the artifact revision satisfies approval evidence for scope, requirements, and design. For cohesive milestones, the owner may review and confirm a **Bundled Milestone Approval Card** (one table listing each artifact path, its `approval_digest`, and any open defaults) in a single turn while recording each digest cleanly. Hard safety rows (production deploy, money/billing, legal, no secrets, no skipped failing tests) remain strictly human-controlled.
- **`enterprise-multi-role`:** Separate named signers own each role below and record approvals in the named approval home with exact revision and evidence link before dependent work proceeds.

| Decision | Human role | AI may | AI must not |
| --- | --- | --- | --- |
| Problem / success for a product change | Product manager | Draft the PRD | Invent users, metrics, or “this is approved” |
| Must vs Should and the requirements baseline | Business owner + BA | Propose a split and draft requirements | Promote Should to Must or accept the baseline without human evidence |
| Irreversible tech choice | Solution architect | Draft the ADR | Record the choice as decided without a signer |
| Date move, funding, kill a workstream | Program manager | Draft impact (`assess-change`) | Change the plan as if accepted |
| Go-live | Product + DevOps (or the row you name) | Draft the go/no-go pack | Deploy or declare live |
| Production change | Named on-call / releaser | Draft the runbook and rollback | Unattended prod access |
| Money / cloud account | Human in the billing account | Explain what the human would do in a dashboard | Purchase, upgrade, or change the account |
| Legal / compliance | Named counsel or compliance owner | List open questions | Invent a legal rule |

Replace role titles with the real names or team aliases this program uses. Add rows; do not delete the money / production / legal rows.

## Approval evidence

- **Approval home:** `(unknown)` — name the existing decision log, review record, or the table below. Do not create a second approval system.
- An approval identifies the decision, artifact path and exact revision (commit or content digest), human signer, date, outcome, and evidence link. Release approvals also identify the environment and release revision.
- A status label such as `accepted`, a reviewer name, or an AI session is not approval evidence. Until the authorized human's decision is evidenced, record `unassigned` and stop the dependent work.
- A waiver records the specific check or prerequisite, reason, human authorized by the decision table, evidence, revision, and expiry or scope. The agent may draft it; it must not grant it.
- Changes to approved scope, acceptance, contracts, approach, release revision, or environment invalidate the affected approval and downstream checks. Obtain approval again for the changed revision. Editorial changes may retain approval only when the signer explicitly defined that scope.
- Approval permits only the named action. It does not grant production credentials or expand a session's permission profile. For this template's go-live row, a human performs the production deployment.
- **Keep this table lean:** once the table below exceeds ~25 completed rows, archive older completed-milestone rows to `docs/govern/approvals-archive.md` (linking it here) so always-loaded governance context stays concise.

| Decision / waiver | Artifact / release | Revision | Environment or n/a | Human signer | Date | Outcome | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
