# Project memory commands and record template

Run the helper from the product repo root. Commands below use `memory.py` as shorthand for `python3 .agents/skills/project-memory/scripts/memory.py`. Use Git and Python 3.9 or later.

| Command | What the agent uses it for |
| --- | --- |
| `id work` | Allocate a local ID if the existing issue or task has no ID. Use `id doc` or `id req` for missing durable artifact IDs. |
| `resume [--since 7d] [--work WORK] [--branch NAME] [--limit 15] [--format json\|markdown] [--compact]` | Generate a chronological catch-up brief fusing Git branch/upstream sync status (`sync_warning`), dirty files, uncommitted records, recent Git commits (flagging git-only uncaptured commits), latest checkpoints, all open bugs/issues/questions, active decisions, stale evidence, and recent lessons. |
| `log [--kind all\|build\|decisions\|issues\|bugs\|questions\|lessons] [--open-only] [--since 14d] [--work WORK] [--branch NAME] [--limit 30] [--include-commits] [--format json\|markdown] [--compact]` | Render filterable, newest-first Build, Decisions, Issues, Bugs, Questions, or Lessons logs directly from committed records (and recent Git commits for `build`/`all`) with zero merge conflicts. |
| `context QUERY --base BASE [--hops N] [--active-only] [--compact]` | Refresh and retrieve a small, connected point-in-time neighborhood by work ID, filename, or term. Use `--hops` to bound traversal depth and `--active-only` to prune superseded decisions from the view. The base is optional and includes already-committed changes between that base and the current HEAD. |
| `capture - [--redact]` | Save one reviewed JSON object from stdin. `capture PATH` also reads a file. Prefer stdin so scratch input does not become a project file. `--redact` masks email- or phone-shaped text instead of rejecting the record. |
| `test --work WORK --case TEST --covers REQ --label LABEL --environment ENV -- COMMAND ARGS` | Execute the existing test without a shell and record the result. Repeat `--covers` for more references or omit it for a general check. Use `--directory` for a repo-relative command working directory and `--evidence` to link an existing output location. Test output goes to the caller. Keep the recorded label free of secrets. |
| `graph QUERY --format mermaid [--hops N] [--active-only]` | Render related nodes as Mermaid. JSON is the default and carries evidence and diagnostics. Omit the query for the full graph. |
| `check --base BASE` | Reconcile the workspace and validate records and references. Reports unlinked edits, missing paths, and unverified requirements. Exits nonzero for invalid records, unresolved event references, missing requirement IDs in supported local files, decision conflicts, or ambiguous artifact paths. |
| `context WORK --base BASE --github OWNER/REPO` | Optional GitHub forge adapter: include read-only GitHub check runs for the current HEAD via an existing authenticated `gh` session. Omit `--github` when working offline or on another forge (GitLab, Bitbucket, Gitea, etc.). |

Example implementation capture:

```json
{
  "work": "issue:tracker.example/team/42",
  "kind": "implementation",
  "summary": "Prevent two bookings from confirming the same slot.",
  "source": "https://tracker.example/team/42",
  "paths": ["src/booking.py"],
  "artifacts": [
    {"id": "req:booking#R-3", "path": "docs/booking.md", "anchor": "R-3"}
  ],
  "links": [
    {"from": "file:src/booking.py", "relation": "implements", "to": "req:booking#R-3"}
  ]
}
```

Use `work:`, `issue:`, or `task:` for the work reference. Other typed references include `doc:`, `req:`, `test:`, `commit:`, and `file:` followed by the exact repo-relative path. Reuse an existing requirement's local ID in its document namespace. The optional anchor is a locator for the reader. Preserve the logical ID when recording a moved file.

Requirement lookup uses the local `R-…` ID after `#`, or an `R-…` anchor for a requirement ID with no `#`. With one local Markdown locator, the helper checks the current file for the ID in the requirements table or at the start of a heading. `found` confirms the ID is present. `missing` in a supported format produces a diagnostic with the source path. A locator or format the helper cannot inspect appears in `unverified_requirements` for manual source lookup. Read the requirement and its test evidence when assessing coverage.

Capture kinds are `answer`, `decision`, `question`, `document`, `task`, `implementation`, `issue`, `fix`, `review`, `release`, `checkpoint`, and `lesson`. Summaries, `next_step`, and `evidence` reject accidental PII (emails or phone-number-shaped digit runs); the error names the field and shows a masked snippet, and `capture --redact` masks instead. Unsupported fields are rejected by name with the list of fields the kind accepts. A `decision` takes `topic` and `status` (`proposed`, `accepted`, or `rejected`), and accepted decisions require `source` and may set `supersedes`. A later accepted or rejected decision on the same topic closes earlier proposals; use `topic: D-<AREA>-N` for a spec's open decision so acceptance unblocks its tasks and a newer proposal reopens it. `log --kind decisions --open-only` lists accepted decisions in force plus proposals still awaiting a choice; `resume` also returns `open_decisions`. An `issue` may record `severity` (`S1`–`S4`), `category` (`bug`, `issue`, `blocker`, or `tech_debt`), and `blocks` (list of blocked task/work references); all unresolved issues appear in `open_issues` (and bugs in `open_bugs`), while unresolved `S1`/`S2` issues and blockers appear in `open_severe_bugs` and `open_blockers` and block Ready/release until resolved by a `verified` fix or `review` record. A `fix` may set `resolves` (list of resolved `issue` event IDs), `fix_commit`, `regression_test`, and `status` (`fixed` or `verified`); `verified` fixes require `fix_commit` plus `regression_test` (or a `verifies` link). An `answer` (or `review`) may set `resolves` to close open `question` event IDs in `open_questions`. A `review` that closes an issue without a fix may set `resolution` (`wont_fix`, `duplicate`, `not_reproducible`, or `accepted_risk`) and must then cite a `source` for the human decision; an `S1`/`S2` bug closed by a review without one appears in `unlabelled_severe_closures`. Gate a single task with `work`, `blocks`, or a link target of `task:<TASK-ID>`. A `review` record may also set `verdict` (`approved`, `changes_requested`, `blocked`, `ready`, or `not_ready`) and `task` (e.g., `TASK-AUTH-01`); `doctor.py closeout` surfaces `REVIEW_LOOP_LIMIT` when a task accumulates 2+ consecutive `changes_requested` review rounds without an approval. A `checkpoint` may set `status` (`in_progress`, `blocked`, `ready_for_review`, or `handoff`) `next_step` (a 1-line continuation cue for the next session), and `evidence` (list of short strings such as `"abc1234: npm test 42/42 pass"`); `implementation` records also accept `evidence`. A record whose local-file `source` was only appended to later (new rows in an append-only ledger) reports `source_status: "appended"`, not stale. A `lesson` captures a concise 1-line repo gotcha or failed approach (`topic` + `summary`, optional `contradicts: [event:...]`); run `memory.py lessons --promotable` to surface lessons confirmed across 3+ distinct work IDs for human review into `AGENTS.md`. Pass `--compact` to `resume`, `log`, `context`, `graph`, `check`, or `lessons` for token-lean minified JSON. Use `informs`, `constrains`, `implements`, `verifies`, `fixes`, `depends_on`, or `relates_to` where supported by evidence.

For OKF document validation and task-DAG execution (`validate`, `next`, `coverage`, `impact`, `view`), run `python3 .agents/skills/project-memory/scripts/work_graph.py`.

Views show HEAD, branch, workspace state, and any comparison base. Unlinked changes are based on the current file contents. Put modified files in `paths` and referenced documents in `artifacts` so a link to a document never claims that the agent updated it. A record citing a local `file:` source reports when that source changes or disappears. Local tests bind to HEAD plus changed tracked and nonignored untracked files. Dirty credentials paths or uninspectable changes make local evidence unverified. The test command returns its failure code, or 2 if it exits successfully but the snapshot is unverified. Ignored files and runtime configuration remain outside this fingerprint. Record the meaningful environment and use the project's normal clean candidate checks when that matters. A fetched CI run on a dirty workspace is labeled as evidence for the committed HEAD only.

Keep records in the same reviewed product change. Generated graphs and live CI results have no required file in Git. A read-only agent can pass a proposed JSON record to a writer or link the existing report. Run `context` again after a handoff, merge, or test rather than reusing an exported graph.
