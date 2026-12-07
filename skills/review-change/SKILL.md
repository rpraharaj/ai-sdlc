---
name: review-change
description: >
  Read-only code review of a local or branch diff for bugs, spec compliance,
  and engineering-bar issues. Use when asked for a code review or second
  look. Do not edit product code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.8.0"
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

1. Collect the diff and read only the task's subgraph: applicable `AGENTS.md` files, `docs/engineering/dev-guidelines.md` (and `DESIGN.md` / `docs/data/logical-model.md` if relevant), path-scoped guides and past solutions (`work_graph.py context-for <changed-files> --compact` when installed), linked spec/contracts/ADRs (`work_graph.py impact`), `scan_repo.py impact` and/or `scan_repo.py map --focus <changed-files>` on modified modules (if installed), and active decisions/open issues (`memory.py context --active-only`). When a change affects a callable interface, contract, or shared behavior, trace affected callers and consumers, including unchanged code and tests. State the **assumed load** (e.g., single-user CLI vs. concurrent multi-tenant web traffic) before judging scale issues.
2. **Stage 1 — Spec & Scope Compliance (blocking gate, run BEFORE code quality):** if a shaped slice, task spec, or requirement exists, map every acceptance check, `R-*`/`SC-*` ID, and goal-backward `must_have` (`truths`, `artifacts`, `key_links`) to concrete lines/tests in the diff. Flag missing behavior, unfinished stubs (`TODO`, `NotImplementedError`, empty placeholders), or unrequested scope drift (`missing / extra / wrong`). Clean code that missed a requirement cannot pass Stage 1.
3. **Stage 2 — Engineering Quality & Assumed-Load Audit:** load `../engineering-bar/SKILL.md` and `../engineering-bar/references/bar.md` (and open only the matching section of `../engineering-bar/references/craft-lenses.md` if a concrete UX, resilience, metric, or contract tradeoff appears — apply at most 1–3 lenses in plain language). On large or high-risk diffs (where the host supports parallel subagents), optionally split Stage 2 into independent focused lenses (correctness/architecture, security/authz, performance/tests) and merge findings.
4. Evaluate Stage 2 in priority order: **correct, safe, holds under assumed load, tested, fast, lean**. Flag duplicated helpers or boilerplate that bypassed an existing entry in the **Reusable Primitives Registry** (`dev-guidelines.md`), missing tests (`write-tests`), authz/DB/integration bugs (`security-pass`), or over-engineering (`lean-review` — do not turn this into a delete-list). When reviewing a bug fix, check whether sibling modules carry the same defect class; on cross-subsystem diffs, inspect seam boundaries (auth/role asymmetry, API↔UI contract drift, cache/lifecycle edges).
5. **No concrete case, no finding:** every issue must name a concrete failing input or scenario (*"this input or situation leads to this wrong result"*). Re-read lines to confirm callers exist and values can really be empty. Treat a documented `shortcut: <ceiling>, <trigger>` code comment as an explicit decision, not a finding — unless expected load already crosses its ceiling; by contrast, flag any leftover unresolved `AI:` / `AI!` instruction comment in the diff so unfinished directive markers do not ship. Zero style-taste nitpicks or vague *"consider..."* filler.
6. Group numbered findings across **Must fix** (`bug` / spec miss / security / data loss / breaks at load), **Should fix** (`suggestion` / missing test / duplication / mixed jobs), and **Nice to have** (`nit` / minor speedup). Do not flood nits when there are bugs or Stage 1 spec misses.
7. Write findings from [references/review-template.md](references/review-template.md) with Stage 1 spec compliance first, plain-English `What this is / Problem / Fix / If we skip it`, a crisp `Verdict`, and an honest `Not checked:` line. Empty Issues is valid after you read the diff. **Loop limit:** after 2 `changes_requested` review rounds on the same task, mark the task `blocked` and escalate to the owner with root-cause options instead of looping further; human reopen is required to continue.

## Output

- Path: reply, or a file if they asked
- Template: `references/review-template.md`

## Quality bar

- [ ] Every issue has a file path
- [ ] Product code was not edited
- [ ] No invented findings
- [ ] Spec is n/a if none exists

## Done

Present findings cleanly in plain English (verdict, Must/Should/Nice counts, concrete file+scenario items, and `Not checked:`; omit empty boilerplate sections). Do not implement fixes unless asked (`implement-change` / `debug`).
