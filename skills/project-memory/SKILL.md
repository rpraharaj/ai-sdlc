---
name: project-memory
description: >
  Capture and recall project decisions (what we decided and why), build
  checkpoints, bugs, issues, and test evidence. Use to resume, catch up,
  recall decisions, or view build/bug logs.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.10.0"
  stage: "70-govern"
---

# Project memory

Keep the project's decision and delivery history available to the next session. Use the same work reference when writing, implementing, testing, and reviewing a change.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Decide what to do with an idea | `shape-idea`, then capture the accepted answers |
| Record an irreversible technical decision | `record-decision`, then link the existing ADR |
| Decide whether a candidate is Ready or authorized to ship | `ready-to-merge` or `cut-release` with the original checks and approvals |
| No product repo yet | Carry the brief, decisions, work reference, and open questions in the handoff for later capture |

## Required inputs

- An existing Git checkout and Python 3.9 or later for the helper. For chat-only or read-only sessions, retain the proposed records in the handoff.
- Current task/issue, relevant existing IDs and paths, and observed evidence for any outcomes. Use `AGENTS.md` and `context/decision-rights.md` where available.

## Human decisions (do not invent)

- Capture what the authorized person actually chose. Pass an unresolved conflict or missing approval to its owner. A recorded answer or a CI check alone grants no authority.
- Use the program's allowed evidence sources. Summarize project-relevant facts without credentials, personal data, or transcripts. Keep restricted evidence in its authorized home and only link it where the audience is allowed to see the reference.

## Procedure

Run `work_graph.py preflight [TASK-ID] --compact` at setup and before tracked edits. This probes temporary writes. If dispatch returns `reconcile_task`, inspect `work_graph.py reconcile <TASK-ID> --compact` with the owner, verify the existing diff, run checks and `work_graph.py trace <TASK-ID> --compact`, mark in review only when justified, then refresh evidence via `memory.py test` for the updated snapshot. If direct context is empty follow the suggested impact query for indirect dependencies.

For cross-checkout release handoffs follow [candidate verification](references/verification.md). Use `work_graph.py evidence --expect <digest> --compact` to compare local proof with the authorized report before presenting the owner gate.

Use [artifact flow](references/artifacts.md) for project profiles, lifecycle checks, independent ratings, task prerequisites and test evidence. On resume, reconcile the returned delivery action with current sources.

1. From the product root, use the shipped helper `python3 .agents/skills/project-memory/scripts/memory.py`. Read [references/record-template.md](references/record-template.md) for the exact commands and record fields.
2. **Session resume & catch-up (solo multi-day or multi-person team):** run `work_graph.py status --compact` or `memory.py resume --branch-scope current --compact` (or `--format markdown` for a human-readable brief) to fuse live Git branch/upstream sync status, dirty WIP, recent commits (including teammates' non-AI commits), latest checkpoints (`status` + `next_step`), open bugs/issues/questions, active decisions, ready tasks, and stale evidence. Warn immediately if `sync_warning` shows the branch is behind upstream so teammates' merged logs are pulled first. To inspect a specific log, run `memory.py log --kind build|decisions|issues|bugs|questions|lessons [--open-only] [--since 7d] --format markdown`. Before editing tracked work, confirm dispatch and retrieve `work_graph.py packet <TASK-ID> --compact` with the reservation owner when claimed. Read omitted sources on demand. If memory is invalid, inspect `memory.py check` and restore the trusted records. Resolve decision conflicts with an owner-backed acceptance that supersedes the competing event IDs. Use `context` for supplementary details. Reuse the existing external tracker or task ID (`issue:PROJ-123` when a tracker is configured in `context/resources.yaml`); allocate a local `work:` ID only when the change has no existing identity. For long-running repositories with hundreds of closed records, periodically run `memory.py compact --before YYYY-MM-DD --apply` to roll up old closed/superseded events non-destructively without losing open issues or Git auditability.
3. **Silent milestone capture:** at meaningful checkpoints — completed slice, decision made, bug or blocker found (`category: "bug"|"issue"|"blocker"|"tech_debt"`), verified fix, answered question (`resolves: ["event:..."]`), failed approach/gotcha (`lesson`), or pausing work (`checkpoint` with `status` and `next_step`) — capture a concise record without asking the user to write manual logs. Supply existing artifact IDs and explicit semantic links. Use Git for changed paths and record the paths whose current contents the event describes. Stage and save `.agents/knowledge/records/*.json` with the work in the normal product diff and review flow (never maintain hand-edited append-only `BUILD_LOG.md` or `BUGS_LOG.md` files that cause merge conflicts). **Never hand-edit `.agents/knowledge/records/*.json`** — records are immutable and content-addressed by SHA-256, so manual edits break their ID hash; always append a new record via `memory.py capture`. Put proof in `evidence` (commit SHA + check result) on `checkpoint` and `implementation` records. If `capture` rejects text as PII (for example a phone-shaped number in a summary), reword it or use `capture --redact`; do not stop capturing. A lesson that changes how code is written goes into `docs/solutions/<slug>.md` (`type: solution`, `x-sdlc-applies-to`) the same day, plus `docs/engineering/dev-guidelines.md` when it is a standing rule.
4. Follow [candidate verification](references/verification.md) for approvals and current check evidence. **Close each slice:** run `python3 .agents/skills/pack-doctor/scripts/doctor.py closeout`; it lists stale memory, task statuses without evidence, untraced or untested Must requirements, unsynced wiki pages, and missing Ready evidence.
5. For an authorized existing test command, use `test` with its work ID, case ID, environment, and applicable requirement or defect IDs. Each attempt records its checkout, exit code, and status. For GitHub PR review, read existing check runs with `context --base BASE --github OWNER/REPO WORK_ID` when the authenticated read connection is available. This attaches observed checks to their commit. Trace specific acceptance checks separately in the existing Ready report.
6. At handoff and review, repeat `context` or `check` for the current revision. If code changed after verification, record the earlier run as historical and run the required checks again under the work's normal test and approval policy. If interrupted, use the observed unlinked paths and existing checkpoints to resume. If writing is unavailable, hand off a proposed record and state where persistence is pending.

## Output

- Durable records under `.agents/knowledge/records/` when the session may write there, or a proposed record in the handoff.
- Context and graph views generated from the checkout on demand.
- Template: `references/record-template.md`

## Quality bar

- [ ] One consistent work reference ties the outputs together.
- [ ] Decision, document, and test links cite their sources and exact revisions where available.
- [ ] A changed checkout shows earlier test results as stale, and uncaptured file changes are visible.
- [ ] Open conflicts and missing evidence remain open until resolved.
- [ ] Repeating an identical capture does not create another record.

## Done

Give the work reference, relevant evidence, and unresolved items. State when capture or a source lookup could not complete.
