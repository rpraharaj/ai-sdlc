---
type: task-batch
title: "<initiative>"
description: "<ordered, independently verifiable delivery slices with journey gap triage and coverage>"
status: draft
tags: []
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "BATCH-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Dev tasks: <initiative>

Keep every heading. Write `n/a — <reason>` when a section does not apply. Keep `type: task-batch` frontmatter and the `- **Id:**` / `- **Status:**` / `- **Evidence:**` bullets exactly as shown: `work_graph.py` parses them, and `work_graph.py validate` must exit 0. Change task status with `work_graph.py mark <TASK-ID> --status <s> --evidence "<sha>: <check output>"`. Copy the Task block once per task (or create per-task OKF spec files using `references/task-item-template.md` for multi-track DAG execution with `work_graph.py`). Do not invent files or acceptance.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Source:** <PRD / design / architecture / user>
- **Related:** <paths or none>
- **Source revisions / approval evidence:** <baseline revisions and references in the approval home, or unassigned>

## Goal

<one or two sentences>

## Journey gap triage

Walk the end-to-end user journey before slicing tasks (mandatory for multi-task features or releases; `n/a — single-slice change` otherwise). Catch missing seams (API bridges, seed wiring, permission fields, live-vs-mock gaps) up front.

| Journey step | Gap found | Decision (`NOT A GAP` / `MUST-ADD` / `DEFER`) | Action / Task ID |
| --- | --- | --- | --- |
| | | | |

## Prerequisites

<env, access, flags, prior deploys — or none>

## Open decisions

Track blocking decisions (`D-<AREA>-N`) here and mirror unresolved items as project-memory `question` records. Tasks referencing an open `D-*` in `- **Blocked by:**` stay blocked in `work_graph.py next` until its Status is flipped to `resolved` or `accepted`.

| Id | Decision / Question | Status (`open` / `resolved`) | Owner | Resolution / ADR |
| --- | --- | --- | --- | --- |
| | | | | |

## Order

Do in this order. Do not start N+1 until N is shippable unless tasks run on independent tracks with disjoint `files_to_touch`.

## Task 1 — <title>

- **Id:** `TASK-<AREA>-01`
- **Kind:** skeleton | dev | defect | data-change | qa | docs | spike | verify-ui
- **Track:** backend | web | mobile | data | infra | qa | fullstack
- **Priority:** high | medium | low
- **Phase:** <optional phase or release name, or none>
- **QA required:** yes | no
- **Status:** draft | ready | in_progress | in_review | changes_requested | blocked | done | withdrawn
- **Blocked by:** none | `D-<AREA>-1`
- **Depends on:** none | `TASK-...`
- **Traces to:** <PRD requirement / design slice / none>
- **Threats:** none | `TM-01`
- **Read first:** `<upstream-spec-or-contract-path>`
- **Verify:** `<focused test / lint command>`
- **Landmines:** <known pitfalls or `none`>
- **Requirement / defect / shaped acceptance:** <artifact path + id and source revision>
- **In scope:**
- **Out of scope:**
- **Test cases first (`TC` → `DC`):**
  - `TC-01` (`POS`): Given … When … Then …
- **Acceptance:**
  - [ ] <yes/no a stranger can verify>
- **Likely files (`files_to_touch`):** `<path>` — <why>
- **Prove:** <test command, verify-ui, or n/a>
- **Evidence:** <commit SHA + captured check outputs when done>
- **Notes:**
- **Next skill:** `shape-work` | `implement-change` | `data-change` | `write-tests` | `write-docs` | `verify-ui`

## Task 2 — <title>

- **Id:** `TASK-<AREA>-02`
- **Kind:**
- **Track:**
- **Priority:** medium
- **Status:** draft
- **Depends on:**
- **Traces to:**
- **Requirement / defect / shaped acceptance:**
- **In scope:**
- **Out of scope:**
- **Test cases first (`TC` → `DC`):**
- **Acceptance:**
  - [ ]
- **Likely files (`files_to_touch`):**
- **Prove:**
- **Evidence:**
- **Notes:**
- **Next skill:**

## Out of this batch

- <follow-up that must not sneak into Task 1>

## Batch done

- [ ] <the initiative is shipped when these are true>

## Must coverage

| Requirement (path + id) | Source revision | Task ids | Verification | Gap |
| --- | --- | --- | --- | --- |
| | | | | |

## Risks

- Blast radius (cite God Nodes from `scan_repo.py` if brownfield):
- Data / compatibility:
- Security / privacy:

## Next

<shape-work on Task 1 | implement-change on Task 1 | work_graph.py next | stop — need user>
