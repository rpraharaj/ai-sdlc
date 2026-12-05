# Project memory commands and record template

Run the helper from the product repo root. Commands below use `memory.py` as shorthand for `python3 .agents/skills/project-memory/scripts/memory.py`. Use Git and Python 3.10 or later.

| Command | What the agent uses it for |
| --- | --- |
| `id work` | Allocate a local ID if the existing issue or task has no ID. Use `id doc` or `id req` for missing durable artifact IDs. |
| `context QUERY --base BASE` | Refresh and retrieve a small, connected set of results by work ID, filename, or term. The base is optional and includes already-committed changes between that base and the current HEAD. Use the intended review baseline. |
| `capture -` | Save one reviewed JSON object from stdin. `capture PATH` also reads a file. Prefer stdin so scratch input does not become a project file. |
| `test --work WORK --case TEST --covers REQ --label LABEL --environment ENV -- COMMAND ARGS` | Execute the existing test without a shell and record the result. Repeat `--covers` for more references or omit it for a general check. Use `--directory` for a repo-relative command working directory and `--evidence` to link an existing output location. Test output goes to the caller. Keep the recorded label free of secrets. |
| `graph QUERY --format mermaid` | Render related nodes as Mermaid. JSON is the default and carries evidence and diagnostics. Omit the query for the full graph. |
| `check --base BASE` | Reconcile the workspace and validate records and references. Reports unlinked edits, missing paths, and unverified requirements. Exits nonzero for invalid records, unresolved event references, missing requirement IDs in supported local files, decision conflicts, or ambiguous artifact paths. |
| `context WORK --base BASE --github OWNER/REPO` | Include read-only GitHub check runs for the current HEAD via an existing authenticated `gh` session. Omit `--github` when working offline or on another forge. |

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

Capture kinds are `answer`, `decision`, `question`, `document`, `task`, `implementation`, `issue`, `fix`, `review`, `release`, and `checkpoint`. A decision also takes `topic` and `status` (`proposed` or `accepted`). An accepted decision needs a source, such as the approved artifact or a durable summary of the user's choice in the idea brief. For a replacement, set `supersedes` to the IDs of the accepted records it replaces on that topic. Review the program's actual approval evidence separately. Use `informs`, `constrains`, `implements`, `verifies`, `fixes`, `depends_on`, or `relates_to` where supported by evidence.

Views show HEAD, branch, workspace state, and any comparison base. Unlinked changes are based on the current file contents. Put modified files in `paths` and referenced documents in `artifacts` so a link to a document never claims that the agent updated it. A record citing a local `file:` source reports when that source changes or disappears. Local tests bind to HEAD plus changed tracked and nonignored untracked files. Dirty credentials paths or uninspectable changes make local evidence unverified. The test command returns its failure code, or 2 if it exits successfully but the snapshot is unverified. Ignored files and runtime configuration remain outside this fingerprint. Record the meaningful environment and use the project's normal clean candidate checks when that matters. A fetched CI run on a dirty workspace is labeled as evidence for the committed HEAD only.

Keep records in the same reviewed product change. Generated graphs and live CI results have no required file in Git. A read-only agent can pass a proposed JSON record to a writer or link the existing report. Run `context` again after a handoff, merge, or test rather than reusing an exported graph.
