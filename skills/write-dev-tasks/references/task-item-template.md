---
type: task
title: "<Task title>"
description: "<one-sentence summary of the single deliverable slice>"
status: draft
tags: []
sources:
  - path: "<requirements-or-design-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "TASK-<AREA>-01"
x-sdlc-work: "<work-or-issue-id>"
x-sdlc-kind: "dev"
x-sdlc-track: "backend"
x-sdlc-priority: "medium"
x-sdlc-phase: ""
x-sdlc-qa-required: false
x-sdlc-task-status: "draft"
x-sdlc-blocked-by: []
x-sdlc-assumptions: []
x-sdlc-depends-on: []
x-sdlc-covers: []
x-sdlc-threats: []
x-sdlc-files-to-touch: []
x-sdlc-key-links: []
x-sdlc-updates: []
x-sdlc-evidence: []
---

# <TASK-ID> — <Task title>

Write section 2 before section 3, and section 3 before code (red → green → refactor). Keep every heading; write `n/a — <reason>` when unused.

## 1. Goal

<one or two sentences describing the change and its boundaries>

## 2. Test cases (write first)

Include the applicable requirement, scenario and test-case IDs in `x-sdlc-covers` and beside the matching assertions. Check a positive interior example and independent exclusions for filters. Record the deliberately broken variant and expected failure for critical rules.

### 2.1 Tiered coverage checklist

Check **Core 6** on every task; check **Extended** categories when applicable or write an explicit `n/a` reason.

| Tier | Category | Test cases (`TC-`) | N/A reason |
| --- | --- | --- | --- |
| Core | `POS` | TC-01 | |
| Core | `NEG/ERR` | | |
| Core | `EDGE` | | |
| Core | `PERM/ABUSE` | | |
| Core | `DATA/STATE` | | |
| Core | `COMPAT` | | |
| Extended | `CONC` / `PRIV` / `A11Y` / `PERF` / `INTL` / `OFF` / `OBS` | | |

### 2.2 Test cases

| TC | Category | Level | Given | When | Then (exact expected result) | Proves (`R-` / `SC-`) |
| --- | --- | --- | --- | --- | --- | --- |
| TC-01 | POS | unit | | | | |

## 3. Done criteria

| DC | Criterion (yes/no) | Proven by |
| --- | --- | --- |
| DC-01 | | TC-01 |

### 3.1 Goal-backward verification (must-haves)

- **Observable truths:** <end-to-end runtime behaviors that must hold when this slice is done>
- **Required artifacts (non-stub):** <concrete files that must exist and contain real implementation>
- **Key wiring links (`x-sdlc-key-links`):** `<from_file -> to_file>` (e.g., route registered in app router, UI calls real API module; write `n/a — isolated module` if none)

## 4. Implementation notes & subgraph

- **Read first:** `<upstream-spec-or-contract-path>` (also surfaced by `work_graph.py packet <TASK-ID>`)
- **Verify:** `<focused test / lint / typecheck command>`
- **Landmines:** <known traps, past `docs/solutions/` notes, or `none`>
- **Subgraph to read:** run `work_graph.py packet <TASK-ID> --compact` (or load linked requirements/design, contracts, ADRs, `work_graph.py context-for`, `scan_repo.py map --focus`, and `memory.py context --active-only`).
- **Out of scope:** <what must not sneak into this task>

## 5. Likely files (`files_to_touch`)

- `<path>` — <why>

## 6. Evidence & verification

<observed command, environment, and expected outcome for the linked tests>

- [ ] Every TC was written first and seen failing (for behavioral changes)
- [ ] Every TC passes and every DC is met with captured command output
- [ ] Guarded acceptance tests were not weakened (`acceptance_guard.py` clean if configured)
- [ ] `x-sdlc-evidence` populated with commit SHA + command results before `x-sdlc-task-status: done`

## 7. Open questions

- Blocking: none
- Non-blocking: none
