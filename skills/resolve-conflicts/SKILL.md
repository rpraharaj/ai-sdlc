---
name: resolve-conflicts
description: >
  Resolve git merge, rebase, or cherry-pick conflicts hunk by hunk from each
  side's intent, run checks, and finish safely. Use when conflict markers
  appear or asked to resolve merge conflicts. Never weaken tests.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "40-build"
---

# Resolve conflicts

Reconcile conflicting Git hunks by preserving the **real intent of both sides**, then prove the merged result with this repository's checks. This is not `revert-change` (undoing a completed commit) and not `refactor-safely` (cleaning up conflict-free code).

Do not run blanket `--ours` or `--theirs` across the tree without inspecting each file. Never drop guarded tests, approval records, or another teammate's bug fix silently.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Undo an already-committed merge or change | `revert-change` |
| No conflict markers; tests are failing after a clean merge | `debug` |
| Pack metadata or `.agents/` wiring is corrupt | `pack-doctor` |
| Clean up code after conflicts are resolved and green | `refactor-safely` |

## Required inputs

- A Git repository with an in-progress merge, rebase, or cherry-pick, or files containing conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`)
- `AGENTS.md` check commands

If there is no in-progress conflict and no conflict markers in the working tree, **stop** and say so.

## Human decisions (do not invent)

- Resolving genuinely contradictory product requirements, business rules (`BR-*`), or contract shapes where both sides cannot be true at once
- Choosing whether to abort (`git merge --abort` / `git rebase --abort`) vs resolve forward when the conflict spans unrelated large refactors
- Pushing or force-pushing a rebased branch (never force-push a shared branch)

## Procedure

Use [project memory](../project-memory/SKILL.md) to check active decisions and work IDs on both sides if `.agents/knowledge/records/` is present. Never delete valid per-record JSON files under `.agents/knowledge/records/`; keep all unique record files from both sides.

1. **Inspect Git state without mutating:** run `git status`, identify the exact operation (`MERGE_HEAD`, `rebase-merge`/`rebase-apply`, `CHERRY_PICK_HEAD`), and list every unmerged path (`git diff --name-only --diff-filter=U`). Check recent commits on both tips (`git log --oneline --left-right --merge -n 10` or `git log -n 5` on each side) to understand each side's intent.
2. **Classify every conflicted file before editing:**
   - **Generated / lockfiles:** inspect first; prefer regenerating cleanly with the repo's package manager or build tool after source manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, etc.) are reconciled, rather than hand-merging hundreds of lockfile lines.
   - **Project memory / docs / OKF specs:** keep both sides' non-conflicting records under `.agents/knowledge/records/`; for `docs/` or `docs/wiki/` files, preserve all active requirement IDs (`R-`, `SC-`), `BR-*` business rules, and `verified` entries — never silently delete a human verification entry.
   - **Guarded acceptance tests:** never weaken assertions or drop test cases during conflict resolution.
   - **Product code & configs:** resolve hunk by hunk from both sides' intent. If two hunks represent contradictory product or contract decisions, **stop** and ask the human owner which behavior wins.
3. **Resolve each file cleanly** and verify zero leftover conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) across tracked files. Stage only resolved files (`git add <path>`).
4. **Verify before finishing the operation:**
   - Run the repo's recorded checks from `AGENTS.md` (focused tests on conflicted modules, then **Test**, **Lint**, **Typecheck**, **Build** as available). Record actual command output.
   - If the repo uses guarded acceptance tests, run `python3 .agents/skills/ready-to-merge/scripts/acceptance_guard.py check --base <BASE>` (when installed) to confirm resolution did not weaken guarded tests.
   - If `work_graph.py` or `memory.py` is installed, run `work_graph.py validate --compact` and `memory.py check --compact` when docs or records were touched.
5. **Complete the Git operation:** run `git merge --continue`, `git rebase --continue`, or `git cherry-pick --continue` (non-interactively) once all conflicts are resolved and checks pass — or stop and ask if another rebase commit hits a fresh conflict. Never pass `--no-verify` unless the user explicitly asked. Do not push unless asked.

## Output

- Path: resolved working tree and completed merge/rebase/cherry-pick commit(s)
- Template: [references/conflict-report.md](references/conflict-report.md)

## Quality bar

- [ ] Every conflicted file was resolved from both sides' intent (no blind blanket `--ours`/`--theirs`)
- [ ] Zero conflict markers remain in tracked files
- [ ] Contradictory product/contract conflicts were escalated to the human instead of guessed
- [ ] Recorded `AGENTS.md` checks ran on the resolved state and output is cited
- [ ] No guarded acceptance tests, secrets policy, or project-memory records were silently dropped

## Done

Fill [references/conflict-report.md](references/conflict-report.md). Do not push unless asked. Next: `ready-to-merge` or `open-pr`.
