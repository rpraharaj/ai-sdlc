# Pack doctor recovery playbook

Open this file only when `doctor.py check --compact` returns a non-`ok` status or when all checks pass on an unexplained/looping failure.

## Tier boundaries (hard contract)

| Tier | Scope | Permission | User interaction |
| --- | --- | --- | --- |
| **Tier 0** | Strictly untracked/ephemeral state (`.agents/cache/*.json`, missing `.agents/knowledge/records/` dir, untracked dangling adapter symlinks pointing to existing `.agents/skills/<name>`). | `doctor.py heal --apply` | Silent + 1-line footnote when resuming |
| **Tier 1** | Tracked repo/pack files (`AGENTS.md`, `.gitignore`, `context/*.md`, `docs/index.md`, OKF frontmatter, `.agents/knowledge/records/*.json` quarantine, preset expansion). | `planner` (docs/context/pack) or `implementer` (toolchain/build) | 2-sentence plain-English explanation + 1 yes/no question |
| **Tier 2** | Git conflicts, detached HEAD, secret files, tampered guarded acceptance tests, missing human approvals/waivers, unresolved S1/S2 severe bugs, production/billing actions. | Human decision or specialist skill | Hard stop + crisp escalation card |

## Finding recipes

| Finding ID | Tier | Recovery action |
| --- | --- | --- |
| `CACHE_CORRUPT` | Tier 0 | Run `doctor.py heal --apply` to delete corrupt JSON under `.agents/cache/`; next `scan_repo.py --write-cache` rebuilds it. |
| `MEMORY_DIR_MISSING` | Tier 0 | Run `doctor.py heal --apply` to recreate `.agents/knowledge/records/`. |
| `ADAPTER_BROKEN_SYMLINK_EPHEMERAL` | Tier 0 | Run `doctor.py heal --apply` to repoint the untracked symlink to `../../.agents/skills/<name>`. |
| `CACHE_NOT_GITIGNORED` | Tier 1 | Ask the user to append `.agents/cache/` to `.gitignore` (new installs add it automatically). |
| `INSTALL_MANIFEST_CORRUPT` / `INSTALL_SKILL_MISSING` / `INSTALL_SKILL_DRIFT` | Tier 1 | Inspect git diff/log: restore accidentally missing or modified files from git or the pinned `ai-sdlc` source, or record an intentional reviewed edit with `install-pack.py --plan-update --accept-local <path> --apply`; never overwrite local edits without confirmation. |
| `WRONG_AGENTS_MD` | Tier 1 | The `ai-sdlc` source-toolbox `AGENTS.md` was accidentally copied into a product repo. Offer to replace it with the consuming template (`.agents/ai-sdlc/consuming-AGENTS.md` in the product repo) while preserving any product-specific commands. |
| `AGENTS_MISSING_PACK_WIRING` | Tier 1 | Pre-existing `AGENTS.md` was preserved on install; offer to safely append/merge the AI SDLC routing, `context/`, `resources.yaml`, and `pack-doctor` sections from `.agents/ai-sdlc/consuming-AGENTS.md` without changing existing team rules. |
| `NESTED_PACK_CLONE` | Tier 1 | Recommend moving the nested `ai-sdlc/` clone outside the product repo (e.g., `~/tools/ai-sdlc`) so two `AGENTS.md` files never collide. |
| `ADAPTER_BROKEN_SYMLINK` | Tier 1 | Confirm updating the tracked symlink or removing a symlink whose skill is not installed. |
| `ADAPTER_LINK_CHECKED_OUT_AS_FILE` | Tier 1 | A skill symlink was checked out as a plain text file (Git without symlink support, common on Windows). Offer to replace it with a generated stub skill via `install-pack.py <repo> --plan-update --adapter claude --apply`. |
| `ADAPTER_STUB_ORPHANED` / `ADAPTER_STUB_STALE` | Tier 1 | A generated stub skill (marked `ai-sdlc-stub`) points to a skill that is missing or whose name/description changed. Offer to remove the stub or refresh stubs with `install-pack.py <repo> --plan-update --adapter claude --apply`. |
| `CLIENT_POINTER_MISSING` | Tier 1 | `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md` exists but never mentions `AGENTS.md`. Offer to add the single line `@AGENTS.md` (or, in the Copilot file, one sentence pointing to `./AGENTS.md`) without changing existing instructions. |
| `AGENTS_UNKNOWN_CMD` / `TOOLCHAIN_MISSING_BIN` | Tier 1 | Check actual repo manifests/CI (`scan_repo.py`) and ask to update `AGENTS.md` commands or install/activate the missing runtime binary. |
| `CONTEXT_FILES_MISSING` / `CONTEXT_TEMPLATE_PLACEHOLDERS` | Tier 1 | Offer to run `setup-context` to certify the missing facts in a short Q&A. |
| `WORK_GRAPH_INVALID` | Tier 1 | Show the exact file and rule failed in `work_graph.py validate`, propose the minimal frontmatter/evidence fix, and apply on confirmation. |
| `MEMORY_RECORD_CORRUPT` | Tier 1 | Never delete silently. Ask to move malformed `.json`/`.jsonl` record(s) into `.agents/knowledge/quarantine/<filename>.quarantine` and keep all valid records intact. |
| `MEMORY_CONSISTENCY_ISSUE` | Tier 1 | Run `memory.py check` to show conflicting decisions or broken requirement/file links; ask the owner which decision supersedes or which link to repair. |
| `DOCS_INDEX_BROKEN_LINK` | Tier 1 | Propose updating renamed paths or removing deleted files from `docs/index.md`. |
| `RESOURCES_YAML_INVALID` / `RESOURCES_MISSING_PATH` | Tier 1 | Show the invalid field or moved local path in `context/resources.yaml`, propose the exact fix using `setup-context/references/resources-guide.md`, and update on confirmation. |
| `RESOURCES_SECRET_DETECTED` | Tier 2 | Hard stop; remove embedded credentials/connection strings from `context/resources.yaml` immediately and advise rotating any committed secret. |
| `RESOURCES_UNSAFE_PROD` | Tier 2 | Hard stop; require `prod_rule: human-only` on datastores and never allow writable agent access to production stores. |
| `GIT_IN_PROGRESS` / `GIT_CONFLICT_MARKERS` | Tier 2 | Hard stop; route to `resolve-conflicts`. |
| `GIT_DETACHED_HEAD` | Tier 2 | Hard stop; ask the user which branch to check out before committing. |
| `SECRET_FILE_DETECTED` | Tier 2 | Hard stop; instruct the user to unstage/remove and ignore the secret file immediately. |
| `REPO_GIT_CONFIG_TRAP` / `REPO_IDE_AUTOEXEC_TRAP` / `REPO_INVISIBLE_UNICODE` | Tier 2 | Hard stop; show the flagged `.git/config` hook, `.vscode/tasks.json` `folderOpen` task, or instruction file containing invisible Unicode/bidi characters and ask the user to inspect/remove it before trusting the repo. |
| `MEMORY_OPEN_SEVERE_BUGS` | Tier 2 | Hard stop for merge/release; require a `verified` fix or review record resolving each S1/S2 issue. |

## 4-point Forensic Snapshot (for "unknown unknowns")

When `doctor.py check --compact` reports `status: "ok"` yet the working agent is stuck, hit the loop cap, or encountered an unknown error, collect these four read-only facts in a single pass (do not loop):

1. **Recent git mutations:** `git status --short`, `git log -5 --oneline`, `git diff --stat` — did a manual edit, branch switch, or partial change shift the ground under the task?
2. **Active work & memory state:** `memory.py context --active-only --compact` and `work_graph.py next --compact` (if installed) — what task, decision, or blocker is active?
3. **Exact failing command & environment:** capture exit code, failing assertion/root stack frame (not full passing logs), and runtime version (`python3 --version` or `py -3 --version` on Windows, `node -v`, etc. matching the failing command). Check if `.env.example` exists without `.env`.
4. **Structural blast radius:** if files changed, run `scan_repo.py impact <changed-files> --compact` (if installed) to check whether a God Node or cross-module contract was unexpectedly touched.

### Route the result

- **Environment / setup / missing dependency / drifted command** → propose a concise Tier 1 fix; after recovery, record a `kind: "lesson"` entry in `project-memory` so future sessions avoid the same trap.
- **Application code or test bug** → hand off the 4-point Forensic Snapshot directly to `debug` (do not start rewriting product code inside `pack-doctor`).
- **Failing CI job** → hand off to `fix-ci`.
- **Live production impact** → hand off to `incident-triage`.

## Escalation card format (when stopping)

Keep it plain English and under 10 lines:

```text
What happened: <1 sentence plain-English cause>
Checked: <doctor.py check result (status + finding IDs) + key forensic evidence>
Why I stopped: <Tier 1 confirmation needed OR Tier 2 safety/human boundary>
Recommended next step: <1 clear yes/no question or next skill>
```
