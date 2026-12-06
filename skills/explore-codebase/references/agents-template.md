# Agent defaults

These rules apply in every session in this repository, in any coding agent.

## How to work with the human

- Let the human talk naturally; silently match requests to skills in `.agents/skills/` and run bundled helpers behind the scenes.
- On first session with blank `context/`: if empty repo, guide `shape-idea` → `setup-context` along `workflows/idea-to-production.md`; if existing codebase, offer `onboard-codebase` → `setup-context` along `workflows/onboard-repo.md` before blind edits.
- On a returning session (or *"resume"*, *"catch me up"*), run `memory.py resume --compact` first. For the full router and context table, see `.agents/ai-sdlc/consuming-AGENTS.md` (installed by `install-pack.py`).

- Do not claim tests, types, lint, or builds passed unless this session ran the command and captured the output.
- Do not commit secrets, `.env` files, credentials, private keys, or `.agents/cache/`.
- Match this repository's tools and style. Do not introduce a new stack or formatter.
- Smallest change that satisfies the request. Prefer reuse, the standard library, and native platform features over new code or new dependencies. No drive-by refactors.
- Do not force-push shared branches. Do not amend other people's commits.
- Do not delete or skip a failing test to get a green run.

Run `ready-to-merge` before calling a change done. It applies `engineering-bar`.

## This repo

<!-- managed-by: explore-codebase -->

- **Root:** (unknown)
- **Languages:** (unknown)
- **Install:** (unknown)
- **Run:** (unknown)
- **Test:** (unknown)
- **Lint:** (unknown)
- **Typecheck:** (unknown)
- **Build:** (unknown)
- **Guarded acceptance tests:** (none)
- **Layout:** (unknown)
- **Do not edit:** (unknown)

<!-- end-managed-by: explore-codebase -->

## Glossary

<!-- managed-by: explore-codebase-glossary -->

See `context/glossary.md`; keep domain facts there.

<!-- end-managed-by: explore-codebase-glossary -->

## Program context (selective loading)

Load only the context files your current stage needs (`glossary.md` + `definition-of-done.md` for coding/tests; `environments.md` + `decision-rights.md` for releases; `glossary.md` + `systems-of-record.md` for discovery/design) plus relevant sections of `context/resources.yaml` (connected MCPs, CLIs, datastores, API contracts, design systems, observability/flags, sibling repos, and reference artifacts). Use permitted resources before asking the user to paste external info. Never ask the user to hand-edit `context/resources.yaml` — offer in one line to save newly discovered or mentioned resources (stripping any secrets, defaulting to `read-only` and `prod_rule: human-only`), update it yourself on yes, and verify with `doctor.py check --compact`. Load `context/decision-rights.md` and `context/environments.md` immediately whenever a task touches approvals, waivers, contracts, or deployment. Missing facts stay unknown. The glossary has one home in `context/glossary.md`; do not maintain a second glossary here.

## Package instructions

For each affected path, read the root and any nested `AGENTS.md` files that apply. Use the closest file for package-specific rules and keep all applicable repository-wide checks and approval gates. Run checks from their recorded working directories.

## Skills

Project skills live in `.agents/skills/`. Follow the matching skill when the task matches its `description`. Do not invent users, SLOs, vendors, or RAG status. If the previous artifact in the chain is missing, stop and name the skill that produces it. Approval evidence and waivers follow `context/decision-rights.md`.

If a matching skill or workflow step names a skill that is not in `.agents/skills/` (or a workflow that is not in `workflows/`), say so in one sentence, never improvise its procedure, and offer to add it from the pinned `ai-sdlc` source with `install-pack.py "<this repo>" --plan-update --preset <starter|engineering|full> --apply` (plus `--navigation` for a workflow). Helper commands use `python3` (3.9+, standard library only) on macOS and Linux; on Windows use `py -3` or `python`.

## Project memory, logs & work graph

Use `.agents/skills/project-memory/SKILL.md` as the repo's shared, merge-conflict-free Build, Decisions, Issues, Bugs, and Lessons log (never keep hand-edited append-only `BUILD_LOG.md` or `BUGS_LOG.md` files). At the start of a returning session (or when asked to catch up or show logs), run `memory.py resume --compact` (or `memory.py log --kind build|decisions|issues|bugs --open-only --format markdown`), warn if `sync_warning` shows the branch is behind upstream, and capture lightweight checkpoints (`status` + `next_step`), decisions, issues/bugs, verified fixes, and failed-approach lessons as you work — staging `.agents/knowledge/records/*.json` with the normal commit. When the user wants a visual repo overview, run `.agents/skills/command-center/scripts/dashboard.py build` to refresh the gitignored `.agents/cache/command-center.html` dashboard. Keep the living Project Wiki (`docs/wiki/` via `.agents/skills/project-wiki/SKILL.md`, one file per capability under `docs/wiki/capabilities/` with `BR-*` business rules and `sources:` revision pinning) automatically in sync whenever user-facing behavior, feature flags, reverts, deprecations, or business rules change (logging a memory follow-up on emergency hotfixes and skipping prose churn on pure refactors). Reuse the task or external tracker ID across decisions, docs, code, tests, and reviews. Validate OKF frontmatter and task DAGs with `.agents/skills/project-memory/scripts/work_graph.py validate`, and surface recurring repo lessons via `memory.py lessons --promotable`.

## Token & loop hygiene

Read only the task's subgraph (`scan_repo.py map --focus <files> --budget 2048`, `scan_repo.py impact --compact`, `work_graph.py impact --compact`, `memory.py context --active-only --compact`), put noisy fixtures or generated assets in `.gitignore` or an optional repo-root `.agentsignore`, redirect immediately on a repeated identical error (cap: 2 review rounds or 3 fix retries → `blocked` + escalate), keep failure excerpts focused on assertions/root frames instead of full passing logs, and keep `.agents/cache/` gitignored. When a pack helper fails unexpectedly, you hit a loop cap, or context/docs/memory look broken or drifted, run `.agents/skills/pack-doctor/scripts/doctor.py check --compact` (max 1 pass per failure) and follow `.agents/skills/pack-doctor/SKILL.md`: silently apply Tier 0 ephemeral-only fixes, ask yes/no for Tier 1 tracked-file repairs, and hard-stop on Tier 2 boundaries.

Replace `(unknown)` with commands evidenced by `explore-codebase` / `onboard-codebase` or the README / CI config. A planner may persist the proposed map; a verifier runs checks. Never infer pass from discovering a command. When updating an existing file, preserve its unmanaged text and context pointers. For legacy managed glossary blocks, move evidenced terms into `context/glossary.md` before replacing the duplicate block with a pointer.
