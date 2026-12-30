# Graphs and project memory

How AI SDLC gives AI coding agents accurate structural awareness and durable institutional memory — using only Git, Markdown, and the Python standard library (zero databases, zero vector stores, zero external packages).

---

## 1. The Two-Graph model

AI SDLC separates **what the codebase looks like right now** from **why decisions were made and what was verified**:

```mermaid
flowchart LR
  Code["Source code, manifests,\nCI configs & schemas"] --> Scan["scan_repo.py\n(Codebase Graph)"]
  Scan --> Cache[".agents/cache/repo-graph.json\n(optional, gitignored)"]
  Scan --> Eval["docs/architecture/\nbaseline-evaluation.md"]

  Docs["OKF docs & tasks\n(docs/** & context/*.md)"] --> WG["work_graph.py\n(OKF & Task DAG)"]
  MemStore[".agents/knowledge/records/*.json\n(committed, content-addressed)"] --> Mem["memory.py\n(Project Memory)"]
  MemStore --> WG
  Git["Git HEAD + working tree\ncontent fingerprint"] --> Mem

  Scan --> Agent["Coding agent\n(reads ONLY task subgraph)"]
  WG --> Agent
  Mem --> Agent
```

| Dimension | Graph 1: Codebase Graph (`scan_repo.py`) | Graph 2a: Project Memory (`memory.py`) | Graph 2b: OKF Work Graph (`work_graph.py`) |
| --- | --- | --- | --- |
| **Question answered** | *What exists, what depends on what, and what is the blast radius?* | *What was decided, what failed, what passed on this exact checkout?* | *Which docs are certified/stale, what is the next unblocked task, and what is covered?* |
| **Source of truth** | Live repository files (AST, imports, manifests, CI, schemas, Git log) | Immutable JSON event files in `.agents/knowledge/records/` | OKF YAML frontmatter + Markdown links in `docs/**` and `context/*.md` |
| **Storage in Git** | Generated on demand; optional cache in `.agents/cache/` (**gitignored**) | **Committed** alongside code in normal PRs/commits | **Never committed** as a giant JSON blob; computed on demand in milliseconds |
| **Execution profile** | `explore` (read-only by default; `--write-cache` is opt-in) | `planner` / `implementer` / `verifier` (read-only `context` allowed in `explore`/`reviewer`) | Any profile for queries. Authorized writers only for task edits, claims and generated documents. |

### Why this design (key invariants)
- **No committed `work-graph.json` blob:** Committing a generated multi-megabyte graph file creates massive diff churn and merge conflicts on every PR. Generating views on demand keeps Git clean.
- **Content-addressed per-event files (`event:<sha256>.json`), not sequential JSONL:** Two developers or parallel worktrees capturing decisions simultaneously will never collide on `DEC-0042` or conflict on the last line of a shared log file. Repeating an identical capture is idempotent.
- **No vector store / fuzzy RAG chunking:** Explicit references give reproducible traces. Static analysis can miss runtime dependencies. Treat inferred links as review leads.

---

## 2. Storage layout and Git policy (in a consuming repo)

| Path | Committed in Git? | Purpose |
| --- | --- | --- |
| `.agents/knowledge/records/<sha256>.json` | **Yes** | Immutable, content-addressed project memory events (decisions, links, test runs, issues, fixes, lessons) |
| `.agents/cache/repo-graph.json` | **No (`.gitignore`)** | Optional local incremental file-hash cache for fast repeated `scan_repo.py` runs |
| `.agents/cache/command-center.html` | **No (`.gitignore`)** | Self-contained offline Software Factory Command Center HTML dashboard (`dashboard.py`) |
| `docs/index.md`, `docs/**`, `context/*.md` | **Yes** | OKF-aligned human- and agent-readable specs, task DAGs, and certified program context |
| `.agents/ai-sdlc-install.json` | **Yes** | Pack provenance inventory (pinned source commit, preset, navigation selection, SHA-256 digests) |

---

## 3. Graph 1 — Codebase Graph (`scan_repo.py`)

Location in an installed product repo: `.agents/skills/onboard-codebase/scripts/scan_repo.py`

### What it parses (100% Python stdlib)
- **Languages, imports & symbol outlines:** Python (`ast`, including `from pkg import submodule` and class/method/function signatures), JavaScript/TypeScript (relative imports, `tsconfig.json`/`jsconfig.json` `compilerOptions.paths` aliases like `@/*`, monorepo `package.json` workspace package names like `@org/pkg`, and exported/top-level symbols), Kotlin & Java (including `src/main/{kotlin,java}` and semicolon-optional Kotlin imports), Go, Rust, C#, Ruby, PHP.
- **Workspaces, configs & infra:** `package.json`, `pnpm-workspace.yaml`, `pyproject.toml`, `go.mod`/`go.work`, `Cargo.toml`, Gradle/Maven, `.csproj`/`.sln`, `Dockerfile`, Compose, Terraform, Wrangler, Serverless, `Makefile`, Nx/Turbo, plus curated root/tooling `important_configs` (`.editorconfig`, `.pre-commit-config.yaml`, `ruff.toml`, `mypy.ini`, `pyrightconfig.json`, `biome.json`, `eslint.config.*`, `jest/vitest/playwright.config.*`, `vercel.json`, `netlify.toml`, `fly.toml`, `CODEOWNERS`, `.secrets.baseline`, runtime pins, etc.).
- **CI, schemas, resource clues & hotspots:** `.github/workflows/*.yml`, `.gitlab-ci.yml`, `Jenkinsfile`, SQL/Prisma/OpenAPI/GraphQL/Protobuf specs, non-secret `resource_clues` (`.mcp.json` server names, Compose service images, API specs, Storybook/design tokens, seed scripts — feeding `context/resources.yaml`), generated/do-not-edit dirs, untested areas, and Git commit churn (last 200 commits).
- **Ignore rules & security boundary:** Automatically respects root and nested `.gitignore` files plus an optional repo-root `.agentsignore` (using gitignore glob syntax, including `!negation`) to keep generated bundles, fixtures, and noise out of scans and maps. Never reads `.env*` (except key *names* from `.env.example`) or private-key/credential files; never follows symlinks outside the repository.

### Epistemic confidence tags
Every discovered signal carries an explicit certainty label:
- **`EXTRACTED`** — parsed deterministically from AST, manifests, schemas, CI configs, or Git history.
- **`INFERRED`** — reasoned from naming, comments, or README commands (requires human confirmation before certification).
- **`AMBIGUOUS`** — conflicting or missing evidence (for example, CI and README disagreeing on test commands; blocks certification until resolved by the owner).

### Graph analytics & commands
```sh
# Token-budgeted Personalized PageRank symbol map focused on active files (or global without --focus)
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py map --focus path/to/file --budget 2048

# Human-readable Markdown report (God Nodes, clusters, surprising edges, CI drift, hotspots, Mermaid)
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py report [--scope <subdir>]

# Blast radius before editing a file (upstream callers, cross-area dependents, God Node warning)
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py impact <path> --hops 2 --compact

# Shortest directed import path between two modules
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py path <from> <to> --compact

# Area-scoped incremental scan with optional local cache (add .agents/cache/ to .gitignore)
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py scan --scope packages/api \
  --cache .agents/cache/repo-graph.json --write-cache --compact
```

*(Optional interop: if a repository already maintains `graphify-out/GRAPH_REPORT.md`, `scan_repo.py report` detects and surfaces it as an optional accelerator without depending on external tools.)*

---

## 4. Graph 2a — Project Memory (`memory.py`)

Location in an installed product repo: `.agents/skills/project-memory/scripts/memory.py`

### Record kinds & schema
Each event is saved under `.agents/knowledge/records/<sha256>.json` with `schema: 1`, `id: "event:<sha256>"`, `data`, `paths` (file SHA-256 hashes at capture time), `source_state`, `basis`, and `snapshot` (`head`, `branch`, `fingerprint`, `dirty`).

Supported `kind` values: `answer`, `decision`, `question`, `document`, `task`, `implementation`, `issue`, `fix`, `review`, `release`, `checkpoint`, `lesson`, `rollup`, plus internal `test-run` (created by `memory.py test`). `issue` and `task` records also accept optional `discovered_from` provenance references. For long-running repos, run `memory.py compact --before YYYY-MM-DD [--apply]` to create a non-destructive `rollup` record over old closed/superseded events while preserving open issues, active decisions, and full Git history.

### Shared team logs & session resume (zero merge conflicts)
Instead of committing hand-edited append-only `BUILD_LOG.md`, `DECISIONS_LOG.md`, or `BUGS_LOG.md` files (which cause constant PR merge conflicts, ID collisions, and token bloat), `memory.py` treats `.agents/knowledge/records/*.json` as the single conflict-free event store and generates live views fused with Git:

```sh
# Morning catch-up / returning session brief (Git status + upstream sync warning + uncaptured commits + checkpoints + open bugs/issues/questions + active decisions)
python3 .agents/skills/project-memory/scripts/memory.py resume --since 7d --format markdown
python3 .agents/skills/project-memory/scripts/memory.py resume --since 7d --compact

# On-demand Build, Decisions, Issues, Bugs, Questions, or Lessons logs
python3 .agents/skills/project-memory/scripts/memory.py log --kind build --since 14d --format markdown
python3 .agents/skills/project-memory/scripts/memory.py log --kind bugs --open-only --format markdown
python3 .agents/skills/project-memory/scripts/memory.py log --kind decisions --open-only --format markdown

# Ranked 3-way hybrid search (stdlib BM25 + graph neighborhood + temporal RRF, token-budgeted)
python3 .agents/skills/project-memory/scripts/memory.py search "retry backoff billing" --active-only --budget 1500 --format markdown

# Local-only memory health metrics & deterministic OKF memory tree projection (gitignored)
python3 .agents/skills/project-memory/scripts/memory.py stats --compact
python3 .agents/skills/project-memory/scripts/memory.py export-tree --out .agents/cache/memory-tree --compact
```

- **Non-AI teammates are never invisible:** `resume` and `log --kind build` fuse recent `git log` commits alongside memory records and explicitly flag plain Git-only commits (`captured: false` / `uncaptured_commits`).
- **Multi-person branch sync:** `resume` checks `HEAD...@{upstream}` and emits `sync_warning` whenever a branch is behind upstream so teammates' merged logs and decisions are pulled first.
- **Uncommitted memory guard:** `check` and `resume` report `uncommitted_records` so newly captured `.agents/knowledge/records/*.json` files are staged with the normal commit instead of left behind on one machine.
- **External trackers (enterprise teams):** when Jira, Linear, or GitHub Issues is listed in `context/resources.yaml`, keep it as the System of Record for ticket status/assignment and anchor repo-local engineering truth (root cause, failed approaches, decisions, verified fix commits) to that tracker ID (`work: "issue:PROJ-123"`). For solo/small teams without an external tracker, `.agents/knowledge/records/` serves as the lightweight bug/issue log directly.

### Trust, freshness & mechanical invariants
1. **Tamper detection:** `read_records` recomputes every record's SHA-256 content ID on load; any hand-edited or tampered record fails `check` immediately (emitting structured `corrupt_records` JSON plus stderr), triggers `MEMORY_CORRUPT_STORE` in `doctor.py check` / `closeout`, and surfaces a danger banner in `dashboard.py`.
2. **Granular task and feature scope:** every record kind accepts optional `task` (e.g. `TASK-CRM-05`) and `feature` (e.g. `REQ-QUOTES`) fields (and `memory.py test`, `log`, and `resume` accept `--task` and `--feature`), allowing `work_graph.py packet` and `load_memory_blockers` to scope recall and S1/S2 gates directly to a task.
3. **Workspace fingerprinting (`stale_evidence`):** Local `test-run` records bind to a digest of `HEAD` + every tracked/non-ignored working-tree file. The instant a file changes (or a branch is squash-merged), earlier test runs automatically transition from `pass` to `stale` and appear in `stale_evidence`.
4. **Point-in-time retrieval, hybrid search & branch provenance (`--hops`, `--active-only`, `--branch-scope`):** `context` and `graph` traverse `--hops N` around the query seed (falling back to BM25 on multi-word queries) and support `--active-only` to omit superseded or rejected decisions, closed proposals, retired lessons, resolved issues, stale evidence and conflicting guidance. The complete history remains available without this filter. `memory.py search` fuses stdlib BM25 keyword ranking, BFS graph neighborhood, and temporal recency/window spread via Reciprocal Rank Fusion (`k=60`) within a `--budget` token cap. `log`, `resume`, and `search` annotate every record with Git-ancestry `branch_status` (`ancestor` / `current_branch` / `other_branch`) and accept `--branch-scope all|merged|current` so unmerged branch experiments never silently masquerade as settled truth.
5. **Unified Memory Defense (secrets + PII):** `capture` scans summaries, `next_step`, `evidence`, decision/issue details, and options against ~40 stdlib secret patterns (LLM/cloud/VCS/payment/comms tokens, DB URLs with passwords, PEM private keys, JWTs, Bearer tokens) plus PII (emails, phones, US SSNs, Luhn-validated credit cards). The error names the field and shows a masked snippet; pass `capture --redact` to mask secrets with typed markers (`[REDACTED:<type>]`) and legacy PII (`[redacted]`), or `--exclude-pattern <label>` for narrow PII exceptions (`email`, `phone`, `ssn_us`, `credit_card`; credential patterns can never be excluded). The same secret patterns run in `doctor.py`, `dashboard.py`, and `.githooks/pre-commit`. Unsupported fields are named in the error along with the fields that kind accepts.
6. **Append-only sources:** a record whose `source` is a local file stores the file's size and hash. When a later edit only appends to that file (for example a new row in `context/decision-rights.md`), the record reports `source_status: "appended"` instead of `stale`; any rewrite of earlier content still reports `stale`.
7. **Shared bug, issue, question & blocker contract (aligned with `work_graph.py`):**
   - `issue` records may declare `severity` (`S1`–`S4`), `category` (`bug | issue | blocker | tech_debt | risk | doc_gap`), `blocks: [<ref>]`, bug detail (`repro`, `expected`, `actual`, `environment`, `root_cause`), and `reopens: [<resolved issue>]` (inheriting severity and category). `risk` and `doc_gap` never count as bugs or severe bugs; an explicit `blocks` still holds the task. Detail lives in one place: the record for a routine bug, a linked `triage-defect` doc for one that needs blast-radius analysis, or the external tracker when one is configured.
   - Records have readable handles (`BUG-1a2b3c4d`, `ISS-…`, `DEC-…`, `Q-…`): the shortest unique hash prefix of at least 8 characters, stable because records are never edited. Handles and `event:` prefixes are accepted wherever an event ID is.
   - All open issues appear in `open_issues` (and bugs in `open_bugs`); open `S1`/`S2` issues and blockers appear in `open_severe_bugs` and `open_blockers` and block `ready-to-merge`, `cut-release`, and `work_graph.py validate` (`done` tasks).
   - A `fix` with `status: "verified"` **requires** `fix_commit` (7–64 hex SHA) plus `regression_test` (or a `verifies` link), inherited from an earlier fix that resolves the same issue when omitted.
   - Only a `verified` `fix` or a `review` record listing the issue ID in `resolves` clears an open blocker or `S1`/`S2` bug — enforced identically in both `memory.py` and `work_graph.py`.
   - A `review` that closes an issue without a fix may set `resolution` (`wont_fix | duplicate | not_reproducible | accepted_risk`), which requires a `source` naming the human decision or evidence. An `S1`/`S2` bug closed by a review without a resolution is listed in `unlabelled_severe_closures` and `doctor.py closeout` (`SEVERE_CLOSURE_UNLABELLED`); under `--strict` or `x-sdlc-strict: true` it still blocks its task.
   - Explicit issue `blocks` entries name the affected task or work. An unresolved severe bug anywhere in the project pauses new execution until remediation, matching dispatch. Validation of historical completion uses the affected task and work references.
   - Decisions are `proposed`, `accepted`, or `rejected`. A later accepted or rejected decision on the same `topic` closes earlier proposals (`closed` state); `active_decisions` lists accepted and still-open proposals, and `open_decisions` lists proposals awaiting a choice. A decision whose `topic` is a `D-<AREA>-N` ID resolves that open decision for `work_graph.py next` when accepted; a newer proposal on the same topic reopens it. Drift is checked in both directions: accepted in memory but open in a spec table (`DECISION_SPEC_DRIFT`), and marked resolved in a spec table while still `proposed` in memory (`DECISION_MEMORY_DRIFT`; warnings by default, errors under `--strict`/Tier L).
   - `answer` (or `review`) records close open `question` records via `resolves: ["event:..."]`; `checkpoint` records carry optional `status` (`in_progress | blocked | ready_for_review | handoff`), `next_step` cues, and an `evidence` list (commit SHAs, check outputs); `implementation` records may carry `evidence` too.
8. **Confirmed micro-skills (`lesson`):**
   - Agents capture concise 1-line repo gotchas or failed approaches (`kind: "lesson"`, `topic`, `summary`, optional `refines: ["event:..."]` and `contradicts: ["event:..."]`).
   - `memory.py lessons` preserves full chronological `history` (`evolution_count`) instead of silently overwriting earlier rules, reports `(confirmed: N works)` proof counts across `resume`/`log`/`packet`, flags near-duplicate topics (`similar_topics`) via stdlib token + trigram similarity so confirmation counts do not fragment, and `--promotable` surfaces lessons confirmed across **3 or more distinct work IDs** for human review into `AGENTS.md`.
   - Any later `lesson` listing `contradicts: ["event:..."]` automatically retires the outdated lesson.
   - `memory.py export-tree --out .agents/cache/memory-tree` optionally projects active decisions, consolidated lessons, and open issues into a deterministic, zero-LLM OKF Markdown tree for plain `ls`/`rg` browsing.
   - A lesson that changes how code is written (a test-isolation rule, a bundling boundary, a runtime workaround) is promoted the same day into `docs/solutions/<slug>.md` (`type: solution`, with `x-sdlc-applies-to` globs) and, when it is a standing rule, into `docs/engineering/dev-guidelines.md`; `work_graph.py packet` and `context-for` then feed it to every later task that touches those paths.

Full command syntax: [`skills/project-memory/references/record-template.md`](../../skills/project-memory/references/record-template.md).

---

## 5. Graph 2b — OKF Work Graph (`work_graph.py`)

Location in an installed product repo: `.agents/skills/project-memory/scripts/work_graph.py`

Parses OKF v0.3 YAML frontmatter across `docs/**` and `context/*.md` (stdlib-only parser, no `pyyaml`) and cross-checks `.agents/knowledge/records/`. Tasks come from two formats: one task per file (`type: task`, `x-sdlc-task-status`, ...) and batch files (`type: task-batch`) whose `## Task N — <title>` sections carry `- **Id:**`, `- **Priority:**`, `- **Status:**`, `- **Depends on:**`, `- **Traces to:**`, and `- **Evidence:**` bullets. A file under `docs/tasks/` without frontmatter, an invalid batch status or priority, a duplicate task ID, or a `done` task with empty evidence is a validation error, so task files can never be silently ignored.

- **`validate [--strict] [--strict-okf] [--compact]`:** enforces valid OKF `type` (including `wiki` and `solution`) and `status` (`outline`, `draft`, `review`, `stable`, `deprecated`, `archived`, `withdrawn`; skipping `README.md`), accepts qualified (`R-<AREA>-NNN`, `@SC-<AREA>-NN`, `TC-<TASK-ID>-NN`) and legacy short IDs, flags duplicate active IDs, reused withdrawn IDs, unmet `x-sdlc-qa-required` gates, bidirectional decision drift (`decision_drift` / `decision_memory_drift`), unknown `x-sdlc-threats` references (warnings by default, errors under `--strict` or `x-sdlc-strict: true`), and circular capability wiki pages whose `sources:` cite only other wiki pages, checks `sources[].path` and `x-sdlc-updates` targets, warns in `stale_sources` on Git and working-tree drift (treating same-commit or Git-descendant `wiki`/`qa` updates as fresh and supporting unpinned `wiki`/`qa` code/test sources), warns on expired `stale_after` dates, rejects `status: stable` without human `verified` attestation or with `TBD`/`<placeholder>` text, rejects `x-sdlc-task-status: done` without `x-sdlc-evidence` or with open `S1`/`S2` bugs/blockers, detects `x-sdlc-depends-on` cycles, and checks local Markdown links. Documents without OKF frontmatter are warnings, not errors; when more than five lack it they collapse into one summary warning with a `docs_without_frontmatter` count, and `--strict-okf` lists and fails on each one.
- **`sync-sources [--types wiki,qa] [--apply] [--compact]`:** refreshes stale pinned `sources[].revision` SHAs in matching docs deterministically (dry-run by default).
- **`analyze [--compact]`:** cross-artifact consistency and goal-backward verification — catches duplicate `R-*`/`SC-*`/`BR-*` IDs, uncovered requirements, orphan tasks, unquantified weasel words in requirements/acceptance criteria, prerequisite status drift, missing required artifacts on `done`/`in_review` tasks, broken `x-sdlc-key-links` wiring, and unfinished stub markers (respecting explicit `shortcut:` comments).
- **`next [--track T] [--claim --owner ID --ttl 120] [--compact]` & `release <TASK-ID> --owner ID`:** returns ready tasks whose dependencies are `done` and have no open blockers or unresolved `D-*` open decisions (`blocked_by_open_decisions`), ranked by `parallel_safe`, `x-sdlc-priority` (`high > medium > low`), and `unblocks_count` (critical path first), flagging `parallel_safe: false` on overlapping `x-sdlc-files-to-touch` and `split_recommended: true` when a task touches 6+ files. Optional `--claim --owner <id>` stores TTL-bounded local claims in Git's shared common dir (`<git-common-dir>/ai-sdlc-claims.json`, falling back to gitignored `.agents/cache/claims.json` outside Git) so opt-in parallel worktrees share the exact same claim lock.
- **`context-for <PATH...> [--compact]`:** matches repo-relative paths against `x-sdlc-applies-to` globs and document links to return only the relevant path-scoped guidelines, specs, wiki pages, and past `docs/solutions/*.md` notes.
- **`packet <TASK-ID> [--owner ID] [--budget 2048] [--format markdown|json]`** assembles task instructions, exact trace excerpts, approved UI guidance, current decisions, relevant open issues, the latest checkpoint, guides, confirmed lessons, a focused code map and verification targets. See the context policy below.
- **`search <QUERY...> [--types wiki,solution,decision] [--status stable,review] [--budget 1500] [--json] [--compact]`:** runs stdlib BM25 search across OKF docs (weighting `title`, `x-sdlc-answers`, tags, headings, and `BR-*`/`R-*`/`D-*` rows) with conservative suffix stemming, heading-aware section snippets (preserving fenced code blocks), a 0-hit trigram fuzzy fallback for typos, and multi-query deduplication within `--budget`.
- **`status [--format text|json] [--brief] [--compact]`:** unified *"Where am I & what's next?"* view fusing branch/dirty state, validation health, blockers/bugs, pinned `session_context`, in-flight tasks and files, open `D-*` decisions, latest checkpoint `next_step`, active claims, phase progress (`x-sdlc-phase` / `by_phase`), withdrawn counts, top ready tasks, and the next recommended action. `--brief` prints a priority-tiered ~250–350 token plain-text brief (capped under 1600 chars) suitable for fail-open `SessionStart` and post-compaction client hooks (`adapters/*/hooks-example.json`).
- **`dispatch [--delegate] [--phase P] [--track T] [--max-parallel N] [--owner ID] [--format text|json] [--compact]`:** deterministic delivery-driver state resolver used by `drive-delivery`. Computes the exact next action (`fix_validation`, `run_skill`, `fix_blocker`, `review_task`, `rework_task`, `continue_task`, `dispatch_task`, `dispatch_batch`, `write_tests`, `verify_release`, `wait_on_claims`, `human_gate`, or `escalate`), target least-privilege agent profile and skill, mutually disjoint `parallel_safe_batch` (distinct tracks and non-empty disjoint `x-sdlc-files-to-touch`), review loop-cap escalation (`>= 2` consecutive `changes_requested` reviews), and mandatory `human_gate: true` stops (unapproved PRD/design specs, open `D-*` decisions, blocked tasks, and go-live sign-off).
- **`coverage [--strict] [--junit PATH] [--doc PATH] [--compact]`:** maps `R-` requirements, `SC-` scenarios, and `TC-` test cases in `docs/` to covering tasks (`covered_by`), completed tasks with recorded evidence (`completed_by`), tasks with current verification (`verified_by`), and test files (`tested_in`). Excludes `withdrawn` and `@deferred` items from gaps (tracked separately), detects two-way `trace_mismatches`, flags requirements covered solely by static source-text grep tests (`static_only_tests` / `must_static_only`), optionally ingests JUnit XML (10 MiB cap, rejects `<!DOCTYPE`/`<!ENTITY`), optionally writes generated back-links between `<!-- ai-sdlc:coverage:start -->` / `<!-- ai-sdlc:coverage:end -->` via `--doc`, and exits non-zero under `--strict` on Must gaps, `must_static_only`, or JUnit failures. Also returns the delivery `tier`, `prd_acceptance` (PRD `AC-` rows traced by feature requirements), and `category_gaps` (empty coverage-checklist rows); see [document-standard](document-standard.md#delivery-tiers-and-enforced-traceability).
- **`index [--doc PATH]`:** prints (or writes between `<!-- ai-sdlc:index:start -->` / `<!-- ai-sdlc:index:end -->`) a generated table of PRDs and feature specs with status, requirement count, tasks done, and acceptance covered, so index totals are never hand-kept.
- **`mark <TASK-ID> --status S [--owner ID] [--evidence TEXT ...] [--strict]`:** updates one task's status (and evidence) in place for both formats, refuses `done` without evidence, verifies cited Git commit SHAs exist (warning by default, error with `--strict` or `x-sdlc-strict: true`), writes atomically, and re-reads the file to verify the change.
- **`impact <ID-or-path> [--hops 3] [--compact]`** follows source documents, work IDs, decision IDs, coverage and task dependencies. File queries join declared edits and updates with callers from an installed scanner. Inspect `code`, `coverage_gaps`, `traces`, `review_sources`, `decisions`, `tests_to_rerun` and `evidence_to_recheck`. The hop limit applies to code. Mockup file changes map back to the owning prototype. Missing scanner coverage never establishes that a change is safe.
- **`view --format mermaid`:** renders a color-coded Mermaid task DAG on demand.

Document schema & rules: [document-standard.md](document-standard.md).

---

### First session and delegation

Before bootstrap or scaffolding, the work graph calls the sibling scanner's read-only `probe`. It reuses the scanner's manifest and source lists, adds standalone web entry files, respects ignore rules and excludes top-level documentation, context and navigation. It stops on the first product marker or reports uncertainty at the 5,000-file limit. Scanner failure also stops automatic setup. An empty result describes recognized files only. Confirm the intended scope with the owner if repository evidence suggests an unsupported stack. Active tracked tasks avoid this probe.

`dispatch --compact` describes state for inspection. The delivery driver must run `dispatch --delegate --compact` before each assignment. Every requested worker profile must exist in the installation inventory and match its reviewed digest and required fields. A team-approved local digest is supported. Missing or changed rules return a human gate with no work commands. Inspect existing rules and the navigation update before proceeding. Host permissions and actual independence still require verification.

### Reliable handoffs

Use the installed `work_graph.py` from the project-memory scripts directory. Read-only reviewers use dispatch, packet and trace. The following writes and recovery checks belong to the worker or an authorized coordinator.

1. Run `preflight --compact` after installation and `preflight TASK-ID --compact` in each worker session before tracked edits. This briefly acquires the actual claim lock, tries a temporary claim file, exercises record publication by hard link and tests replacement beside the task. It can create an empty store. It never updates a real record or task. A pass is a point-in-time capability check.
2. On denial stop and report the affected operation. A coordinator with the required access can run preflight, reserve via `next --claim --task TASK-ID --owner ID`, then `mark TASK-ID --status in_progress --owner ID` and confirm dispatch with that owner. Explicitly assign only the scoped files to the worker. The coordinator retains ownership of test evidence, task status and release of the claim. Never broaden permissions automatically.
3. For a managed development task still marked ready, edits on declared paths remove it from the ready queue. On `reconcile_task` use `reconcile TASK-ID --compact` and check the diff, current owner, claim, blockers and missing traces. A matching edit is a reason to investigate, never proof of completion. Preserve unrelated changes. After owner confirmation resume existing work via the in-progress transition or complete the handoff. If the edits are unrelated, isolate the task in a clean worktree. This check covers staged, unstaged and untracked Git-visible paths. It cannot infer ownership of already committed changes.
4. Before ready, use `trace TASK-ID --plan --compact`. Before review use `trace TASK-ID --compact`, run the suite and mark in review with the same owner. Because the task edit changes the snapshot, rerun the suite through `memory.py test` with the returned handoff metadata. Release the claim and check that a fresh dispatch requests review. Managed M/L development tasks check declared and tested IDs during that transition. Trace links alone never prove execution. Independent review and candidate-bound verification still apply.

When `context-for` has no direct match for a path, follow its `next_commands` impact suggestion. This keeps indirect findings separate from authored links.

For a release moving between checkouts, [candidate verification](../../skills/project-memory/references/verification.md) describes the read-only `evidence` and `evidence --expect` comparison. Only an unfiltered release owner gate can produce a candidate manifest. Records stay in their existing format.

### Context policy and recovery

1. **Project identity.** Read repository rules, actual commands and active session pins. Keep pins short and local. Avoid loading the full knowledge tree on session start.
2. **Current work.** Run `memory.py resume --work WORK --branch-scope current --compact`. Check branch, changes, checks, open issues and pending decisions. The delivery section recomputes the project action, approval gaps and files in progress. Inspect the returned task ID before resuming. A checkpoint is a continuation hint, never authorization.
3. **Current task.** Run `work_graph.py dispatch --compact`. For a permitted execution task use the returned packet command. Supply the reservation's `--owner` on packet, mark and release. Hand off by capturing a checkpoint and releasing the reservation. Recompute after a branch change, merge, interruption or owner decision.
4. **Specialist material.** Open the applicable sources in `read_first`. For UI work use `ui_guidance` to open approved interface and design documents, suite manifests, view IDs and review evidence. Compare implementation states, responsive variants, tokens and keyboard behavior with the approved revision. The packet references assets by path. A changed suite needs fresh verification, review and approval.
5. **History.** Use filtered searches and logs on demand. Default document search excludes inactive and stale documents. Pass an explicit `--status` list for historical research. Project counts are separate from the focused neighborhood. Confirmed lessons need a relevant work, task or file link and evidence from at least two work IDs.

**Decision integrity.** Use the exact decision ID as the topic, record the matching work or task and cite a source for acceptance. Only a structured acceptance or a resolved status column in an applicable decision table can clear a task decision. Quoting an ID or answering a question cannot grant approval. Reopened decisions, changed file sources and unmerged branch decisions cannot authorize a task. Competing active acceptances pause delivery. Ask the owner to reconcile them and record the resolution with explicit `supersedes` event IDs. An explicit rejection closes the proposal and leaves any required choice outstanding.

**Pending QA.** When the only strict validation findings are completed tasks awaiting required QA, only their linked QA or gate tasks can advance. All other validation failures still block execution. Release requires current verification.

**Memory recovery.** The work graph and memory command use the same schema, path, identity and hash checks. An empty store is valid. For invalid or unreadable records inspect `memory.py check` and `work_graph.py validate --compact`. Recover the original file from a trusted revision. For an unsupported legacy schema, retain the original in history, export it using its matching helper, and recapture reviewed facts through `memory.py capture` in dependency order. Remap references and rerun verification on the current checkout. Never edit IDs to force acceptance. Recheck memory and dispatch before resuming.

**Output limits.** Budgets estimate one token per four serialized characters, including formatting and the final newline. Packet and search commands count compact and indented JSON and Markdown independently. Keep task instructions, source pointers, active decisions, open issues and verification instructions intact. Under pressure, drop supporting excerpts and maps first. Inspect `context_usage.omitted` and follow the expansion hint. If mandatory content cannot fit, increase the reported budget or split the task. Estimates vary by model and language.

**Change review.** Inspect the joined impact view after changes to specifications, contracts, schemas, migrations, dependency manifests, source or test files. Recheck the affected documentation and tests. Source revisions, dates, approval digests and exact checkout evidence drive revalidation. Do not rewrite historical completion or infer verification from a static link. A scanner edge labelled `EXTRACTED` represents a parsed import or literal. Layout conventions, matching endpoint strings and SQL table references are `INFERRED`. Unresolved local paths, computed imports and ambiguous providers appear as `UNKNOWN`. Runtime routes, generated code and dynamic SQL need manual review.

**Diagnostics.** Inspect `validate --compact` for `context_health`. The Quality & Release panel adds coverage gaps, unresolved code links and the first eligible task's estimated packet size and omission count. Rebuild the local dashboard after changes.

### Artifact inventory and candidate evidence

Use `work_graph.py artifacts [--release] [--strict] --compact` to review project applicability and open decisions. See [artifact flow](../../skills/project-memory/references/artifacts.md). The command exposes human score weights and accepts independent ratings as JSON. Approval is a separate human decision.

In coverage output, `tested_in` is a source-reference heuristic. Comments alone are insufficient. `verified_by` requires current mapped test evidence. Use the mapping targets returned by the inventory. The exact result depends on running the actual checks and inspecting any manual mapping. The local dashboard reports inventory and approval separately.

A managed prototype adds its [suite fingerprint](../../skills/project-memory/scripts/mockups.py) to the approval digest before evaluating task prerequisites. Verification covers the render inputs, review covers the verification report and the owner digest covers all files including screenshots. Approval lives outside the suite. Missing or changed evidence reopens the affected check.

### Candidate and scope checks

The shared [candidate verification contract](../../skills/project-memory/references/verification.md) describes approval digests, required case IDs, review scope and migration. The work graph, closeout and dashboard use the same candidate evidence. Task completion alone cannot authorize a release. A phase or track filter stops at scoped completion or an empty scope. Only unfiltered dispatch checks the entire candidate for a human release decision.

Start with one worker. A claim reserves its track and files across worktrees sharing a Git common directory. Unknown file scope prevents parallel reservations. Use the same owner ID to resume or release it. Local claims cannot coordinate independent clones or authenticate the caller.

## 5b. Visual Command Center (`dashboard.py`)

Location in an installed product repo: `.agents/skills/command-center/scripts/dashboard.py`

Fuses live output from `memory.py` (`resume`, `log`, `lessons`), `work_graph.py` (`validate`, `next`, `coverage`, `view`), `scan_repo.py`, `doctor.py`, and `context/resources.yaml` into a single, offline-capable, zero-CDN HTML cockpit at `.agents/cache/command-center.html` (gitignored, zero merge conflicts):

```sh
# Build static single-file HTML snapshot (double-click to view offline)
python3 .agents/skills/command-center/scripts/dashboard.py build [--open] [--since 14d] [--no-docs]

# Optional loopback-only (127.0.0.1) live-refresh monitor
python3 .agents/skills/command-center/scripts/dashboard.py serve [--open]
```

Includes 9 views (Mission Control & 7-stage SDLC pipeline + 14-day velocity + active branches, Project Wiki & searchable `BR-*` Business Rules Explorer with offline inline Mermaid SVG rendering, Delivery Kanban + SVG task DAG + expandable Requirements Traceability Matrix, Build Log fusing memory & Git-only commits, Bugs/Issues/Questions, Decisions/Conflicts/Lessons, Quality & Release gates + `shortcut:` tech-debt radar + RAID/Environments/Print-to-PDF, Codebase Map/God Nodes/Stack Boundaries, and a built-in Markdown Docs Vault drawer), dark/light theme toggle, `Cmd+K` / `/` search, 1-click "Copy Prompt" actions, strict secret redaction, and safe DOM rendering.

---

## 6. Subgraph-only query recipe (how agents stay token-lean)

Before implementing or reviewing a task, an agent runs at most three `--compact` commands instead of scanning the repo:

```sh
# 0. Returning session / catch-up across recent commits, checkpoints, open bugs, and decisions
python3 .agents/skills/project-memory/scripts/memory.py resume --since 7d --compact

# 1. Hierarchical topic lookup before guessing a settled rule (Tier 1 wiki/docs -> Tier 2/3 memory)
python3 .agents/skills/project-memory/scripts/work_graph.py search "<topic or rule>" --types wiki,solution,decision --compact
python3 .agents/skills/project-memory/scripts/memory.py search "<topic or rule>" --active-only --branch-scope current --compact

# 2. Active decisions, open blockers, and stale evidence for a known work item
python3 .agents/skills/project-memory/scripts/memory.py context WORK_ID --active-only --compact

# 3. Downstream specs and dependent tasks in the OKF work graph
python3 .agents/skills/project-memory/scripts/work_graph.py impact TASK_ID --compact

# 4. Structural blast radius, God Node check, and token-budgeted symbol map for target files
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py impact path/to/file --compact
python3 .agents/skills/onboard-codebase/scripts/scan_repo.py map --focus path/to/file --budget 2048
```

### Optional interoperability with external memory MCP servers

Teams that also run an external host-configured memory MCP server (such as Hindsight or another conversational memory service) may register it under `mcps:` in `context/resources.yaml` with `trust: reference-only` and `mode: read-only` (or `draft-only`). Keep the authority boundary strict:

- **AI SDLC (`docs/**`, `context/**`, `.agents/knowledge/records/`)** remains the deterministic, Git-audited **System of Record** for specs, `BR-*` business rules, signed decisions, S1/S2 blockers, and cryptographic test evidence.
- **External memory MCPs & context-compression plugins** (such as Hindsight or host-level output sandboxes like `context-mode`) serve strictly as **advisory recall or raw-output compression layers**; they never grant human approvals, never clear S1/S2 blockers, and never substitute for verified test runs (`memory.py test --compact` / `--intent` provides a built-in stdlib output shield saving raw logs to gitignored `.agents/cache/runs/`).

---

## 7. Troubleshooting

| Symptom | Cause & resolution |
| --- | --- |
| `record ID does not match its content` | A file under `.agents/knowledge/records/` was edited by hand. Restore it from Git; capture a new `supersedes`/`resolves` event instead of mutating history. |
| Earlier test shows `state: stale` | A tracked or non-ignored file changed (or a squash merge changed `HEAD`). Re-run the test on the clean target checkout via `memory.py test`. |
| `missing requirement` diagnostic in `memory.py check` | A linked `R-` ID was removed or renamed in its Markdown requirements file. Restore the ID or capture a new record pointing to the updated requirement locator. |
| `scan_repo.py` misses `@/` TypeScript imports | Confirm the package's `tsconfig.json` / `jsconfig.json` defines `compilerOptions.paths` and is inside the scanned `--scope`. |
| `work_graph.py validate` blocks `done` on a fixed bug | Ensure the resolving `fix` record has `status: "verified"`, `fix_commit`, `regression_test`, and `resolves: ["event:..."]` (unverified `status: "fixed"` records do not clear `S1`/`S2` blockers). |
| Local cache looks out of sync | Delete `.agents/cache/repo-graph.json` (gitignored) and re-run `scan_repo.py report`. |
