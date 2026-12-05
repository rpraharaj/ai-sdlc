---
name: review-change
description: >
  Review a local or branch diff for bugs and engineering-bar failures.
  Use when the user wants a code review, review of uncommitted work, or
  a second look at a branch. Write structured findings. Do not edit
  product code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.6.0"
  stage: "50-verify"
---

# Review change

Read-only review of a **diff**. Do not edit product source. Do not commit.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Delete-list / over-engineering only | `lean-review` |
| Merge gate with commands | `ready-to-merge` |
| Architecture doc | `review-architecture` |

## Required inputs

- A diff: named PR/branch, or local staged+unstaged+untracked
- `AGENTS.md`

If the diff is empty, **stop**. If it is huge, summarize by file and ask what to narrow.

## Human decisions (do not invent)

- Posting the review to a host (only if they asked and a host CLI already works)
- Approving/requesting changes on the host

## Procedure

Refresh [project memory](../project-memory/SKILL.md) for the review base and candidate. Include missing or stale links in the findings and carry the work ID into the review report. Hand off any capture requiring write access.

1. Collect the diff and read only the task's subgraph: applicable `AGENTS.md` files, linked spec/contracts/ADRs (`work_graph.py impact`), `scan_repo.py impact` on modified modules (if installed), and active decisions/open issues (`memory.py context --active-only`). When a change affects a callable interface, contract, or shared behavior, trace affected callers and consumers, including unchanged code and tests. Tie each regression finding to a reachable case and the behavior it breaks.
2. Load `../engineering-bar/SKILL.md` and `../engineering-bar/references/bar.md`.
3. Also look for incorrect behavior vs stated intent, missing tests (`write-tests`), authz (`security-pass`), over-engineering (`lean-review` — do not turn this into a delete-list).
4. If a shape-work / spec exists, report spec axis separately (missing / extra / wrong).
5. Severity: **bug** / **suggestion** / **nit**. Do not flood nits when there are bugs.
6. Write findings from [references/review-template.md](references/review-template.md). Empty Issues is valid after you read the diff. **Loop limit:** after 2 `changes_requested` review rounds on the same task, mark the task `blocked` and escalate to the owner with root-cause options instead of looping further; human reopen is required to continue.

## Output

- Path: reply, or a file if they asked
- Template: `references/review-template.md`

## Quality bar

- [ ] Every issue has a file path
- [ ] Product code was not edited
- [ ] No invented findings
- [ ] Spec is n/a if none exists

## Done

Issue counts by severity. Do not implement fixes unless asked (`implement-change` / `debug`).
