---
name: project-memory
description: >
  Capture and recall project answers, decisions, artifacts, changes, and
  revision-bound test evidence. Use before and after substantive project work,
  on handoff or review, or when asked what changed, why, or what was verified.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.2.0"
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

- An existing Git checkout and Python 3.10 or later for the helper. For chat-only or read-only sessions, retain the proposed records in the handoff.
- Current task/issue, relevant existing IDs and paths, and observed evidence for any outcomes. Use `AGENTS.md` and `context/decision-rights.md` where available.

## Human decisions (do not invent)

- Capture what the authorized person actually chose. Pass an unresolved conflict or missing approval to its owner. A recorded answer or a CI check alone grants no authority.
- Use the program's allowed evidence sources. Summarize project-relevant facts without credentials, personal data, or transcripts. Keep restricted evidence in its authorized home and only link it where the audience is allowed to see the reference.

## Procedure

1. From the product root, use the shipped helper `python3 .agents/skills/project-memory/scripts/memory.py`. Read [references/record-template.md](references/record-template.md) for the exact commands and record fields.
2. Before work, retrieve `context` using the work ID or relevant file. Pass the known base revision if reviewing a branch. Inspect changed files with no matching capture, unresolved links, and conflicts. Follow up on unverified requirements in the program's named source. Reuse the existing tracker or task ID. Allocate a local `work:` ID only when the change has no existing work identity. A read-only session can retrieve through the helper if its profile allows it, or inspect the recorded docs and handoff directly.
3. At a meaningful checkpoint, capture the accepted answer, decision, document, task, fix, or handoff. Supply existing artifact IDs and explicit semantic links. Allocate missing document or requirement IDs only when they will be referenced, and preserve them when the document moves. Use Git for changed paths. Record the paths whose current contents the event describes. Save the record with the work in the normal product diff and review flow.
4. For an authorized existing test command, use `test` with its work ID, case ID, environment, and applicable requirement or defect IDs. Each attempt records its checkout, exit code, and status. For GitHub PR review, read existing check runs with `context --base BASE --github OWNER/REPO WORK_ID` when the authenticated read connection is available. This attaches observed checks to their commit. Trace specific acceptance checks separately in the existing Ready report.
5. At handoff and review, repeat `context` or `check` for the current revision. If code changed after verification, record the earlier run as historical and run the required checks again under the work's normal test and approval policy. If interrupted, use the observed unlinked paths and existing checkpoints to resume. If writing is unavailable, hand off a proposed record and state where persistence is pending.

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
