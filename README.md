# AI SDLC: Software Delivery Workflows for AI Coding Agents

## Try it in a disposable repository

Use Git, Python 3.9+, and Codex. This installs the starter preset into a fresh repository next to the toolbox.

```bash
demo_dir="$(mktemp -d)"
git clone https://github.com/rpraharaj/ai-sdlc.git "$demo_dir/ai-sdlc"
git init "$demo_dir/demo"
cd "$demo_dir/ai-sdlc"
python3 scripts/install-pack.py "$demo_dir/demo" --preset starter --navigation --adapter codex --apply
python3 scripts/check-pack.py --installed "$demo_dir/demo" --expect-navigation
```

Look for `check-pack: installed pack ok`. The starter preset writes `AGENTS.md`, `.agents/skills/`, and `context/resources.yaml`. Open the `demo` repository in Codex and try “Help me scope a command-line expense tracker. Ask about the first use case before writing code.”

For the full validation matrix, see [Check pack](https://github.com/rpraharaj/ai-sdlc/actions/workflows/check-pack.yml). For a standalone repository map, see [Context Builder](https://github.com/rpraharaj/context-builder).


**AI SDLC** is an open-source, vendor-neutral operating system that turns any AI coding assistant (**Antigravity, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Kiro**, or any client that reads Markdown) into a disciplined software delivery partner.

**You just have a natural conversation.** You don't need to memorize skill names, templates, or CLI flags. Behind the scenes, your coding agent automatically shapes ideas, writes enterprise-grade PRDs and designs, maps existing complex codebases before editing, writes and protects tests, verifies real command output, and guides you safely to production.

Zero hosted runtime. Zero database. Zero `pip install`. 100% Git-native Markdown + Python standard library.

[Interactive Visual Guide](docs/guide.html) · [Start in 60 seconds](#start-in-60-seconds-just-talk-to-your-ai-tool) · [Instructions for AI agents](#instructions-for-ai-agents-adopting-ai-sdlc) · [New project vs existing codebase](#how-both-journeys-work) · [Manual install & presets](#manual-installation-and-presets) · [Architecture & helpers](#architecture-and-bundled-helpers) · [Troubleshooting](#troubleshooting)

---

## First things first: 2 separate folders (Toolbox vs. Your Project)

Think of **`ai-sdlc`** as a **toolbox**, **not** the folder where you build your app. You keep `ai-sdlc` clean in one folder, and your AI agent installs the skills, `AGENTS.md`, `context/`, `resources.yaml`, and governance files into **your own target project folder** (brand-new or existing):

```text
~/tools/ai-sdlc/   ◀── THE TOOLBOX (clone once, leave untouched; NEVER write app code here)
  ├── AGENTS.md                        Tells agents: "Do NOT build apps here — install into target repo"
  ├── templates/consuming-AGENTS.md ──(installed or safely merged)───┐
  └── skills/, context/, scripts/   ──(installed by preset)────────┐ │
                                                                   │ │
~/projects/my-app/ ◀── YOUR PROJECT REPO (open THIS folder to work)│ │
  ├── AGENTS.md                        Your rules + AI SDLC router ◄─┘
  ├── .agents/skills/                  Installed skills & helpers  ◄─┘
  ├── context/                         Your app's facts + resources.yaml
  ├── docs/                            Your app's PRDs, designs, tasks
  └── src/                             Your app's code
```

> **Quick rule for beginners:** Never write your app's code inside the `ai-sdlc` folder, and never clone `ai-sdlc` *inside* your project folder (`my-app/ai-sdlc/`). If you accidentally open `ai-sdlc` and ask to build your app, your AI agent will gently catch it and offer to set up a separate folder (like `../my-app`) for you.

---

## Start in 60 seconds (just talk to your AI tool)

Open **your own project folder** (empty or existing) in your AI coding tool and paste **one** of these plain-English prompts. Your agent will read the [Instructions for AI agents](#instructions-for-ai-agents-adopting-ai-sdlc) below and handle the setup for you.

### Starting a brand-new project (Idea → Production)

```text
Install https://github.com/rpraharaj/ai-sdlc into this repository following its README agent
instructions, then help me take my idea from scratch to production.
My idea: [describe your idea in one sentence].
```

### Adding AI SDLC to an existing or complex codebase

```text
Install https://github.com/rpraharaj/ai-sdlc into this repository following its README agent
instructions. Do not overwrite my existing files. Once installed, evaluate this codebase
read-only first and help me set up project context before we start making changes.
```

### Already downloaded or cloned `ai-sdlc` and opened it directly?

No problem — just paste this in chat and your agent will create or target your separate project folder for you (leaving `ai-sdlc` clean):

```text
Set up AI SDLC for my project (keep this ai-sdlc folder untouched).
[Either: "Create a brand-new project in ../my-app for <my idea>"
 OR: "Add it to my existing project at /path/to/my-existing-repo"].
```

### Just say what you want — no commands to memorize

Once installed, you never need to invoke internal skill names or scripts. Just talk to your coding tool normally:

| What you say in plain English | What your coding agent automatically does behind the scenes |
| --- | --- |
| *"I have an idea for an app that…"* | Asks one focused question at a time with recommendations & trade-offs, then writes a clear brief and PRD (`shape-idea` → `setup-context` → `write-prd`) |
| *"Understand my existing repo and set this up"* | Runs a read-only deterministic graph scan (`scan_repo.py`) to find God Nodes, clusters, and CI drift, summarizes it in plain English, and asks *only* for facts code can't prove (`onboard-codebase` → `setup-context`) |
| *"Mock up my app / create an HTML mockup of X"* | Asks whether you want a full-app walkthrough or key sample screens, aligns with `DESIGN.md`, and writes self-contained, interactive HTML mockups under `docs/mockups/` (`create-mockup`) |
| *"Break this down into tasks"* | Checks the end-to-end user journey for missing seams first (Journey Gap Triage), then writes ordered, priority-ranked, independently testable tasks (`write-dev-tasks`) |
| *"Let's build the next feature" / "Address my `AI:` comments"* | Picks the next unblocked task (`work_graph.py next`), loads only its relevant subgraph (`scan_repo.py map --focus`), writes tests first, implements cleanly, and strips resolved `AI:`/`AI!` markers (`implement-change` → `write-tests`) |
| *"Review this and tell me if it's ready to merge"* | Runs your repo's real lint/typecheck/test commands, checks guarded acceptance tests (`acceptance_guard.py`), scans for secrets, and shows real output (`review-change` → `ready-to-merge`) |
| *"Something is broken"* | Builds a minimal reproduction first, tests hypotheses, fixes the shared cause, and stops to escalate after 3 failed attempts (`debug`) |
| *"Where did we leave off?" / "Show build, bug, or decision logs"* | Fuses live Git commits (including non-AI teammates), dirty WIP, upstream sync warnings, checkpoints, open bugs/issues/questions, and active decisions with zero merge conflicts (`project-memory`: `memory.py resume` / `log`) |
| *"Document how this product works / update the wiki"* | Builds and automatically keeps up to date a living, visual Project Wiki (`docs/wiki/`) with Mermaid flows, per-capability guides, durable `BR-*` business rules, and persona entry guides — mechanically drift-checked by `work_graph.py` (`project-wiki`) |
| *"Open my Command Center / visualize repo progress"* | Builds a single-file, offline-ready HTML dashboard at `.agents/cache/command-center.html` (gitignored) showing the 7-stage SDLC pipeline, Project Wiki & `BR-*` Business Rules Explorer (with inline Mermaid flow diagrams), Kanban + task DAG, traceability matrix, build logs, bugs, decisions, quality gates, `shortcut:` debt, codebase map, and built-in Markdown docs reader (`command-center`) |
| *"Help me deploy this to production"* | Wires minimal CI/CD if missing, writes release notes and a spoken rollback sentence, verifies a clean release candidate, and pauses for your go/no-go (`setup-ci-cd` → `plan-rollback` → `cut-release`; the full `release-train` workflow ships with the `engineering` and `full` presets) |

---

## Start with an idea

Don't even have a repository yet? Paste this into any AI chat right now:

```text
I have an idea: [describe it in one sentence]. Help me find the smallest useful version.
Ask one question at a time. Recommend an answer with its main benefit and trade-off.
When we have enough to move forward, summarize our decisions and give me one next action.
```

When you're ready to turn your decisions into a repository, [`shape-idea`](skills/shape-idea/SKILL.md) carries your answers forward without repeating questions. [See three example conversations](evals/fixtures/shape-idea-conversations.md).

---

## Instructions for AI agents (adopting AI SDLC)

> **If you are an AI coding agent asked to install or adopt `ai-sdlc` into a user's repository, follow this exact protocol.** Keep the conversation natural and jargon-free for the user — handle mechanics silently, catch common repo-boundary mistakes gently, and only surface clear choices and approvals.

1. **Enforce the 2-folder boundary first (catch beginner mistakes early):**
   - **Never build product code, write product PRDs, or fill `context/` inside the `ai-sdlc` source repo itself.** If the user opened `ai-sdlc` directly and asked to build an app, politely explain the 2-folder rule and ask for (or propose creating) a separate target directory outside `ai-sdlc` (e.g., `../my-app` with `git init`) or their existing repo path.
   - **Never clone `ai-sdlc` inside `<product_repo>/ai-sdlc/`.** Always place the source checkout in a temporary or sibling directory (e.g., `/tmp/ai-sdlc` or `~/tools/ai-sdlc`) so two `AGENTS.md` files never collide.
2. **Obtain a clean pinned Git source checkout** (never install from an unreviewed dirty tree or an unversioned ZIP):
   - Run `git status --short` inside the `ai-sdlc` checkout. If the user downloaded a GitHub ZIP (no `.git` folder), explain in one plain sentence and clone a clean copy of `https://github.com/rpraharaj/ai-sdlc.git` into a temporary/sibling folder instead.
   - Verify the source checkout with `python3 scripts/check-pack.py --structure-only`.
3. **Choose the right `--preset` and `--adapter` for the user:**
   - Default to **`--preset starter --navigation`** (46 skills covering Idea → Production, `DESIGN.md`, HTML `create-mockup`, logical data modeling, Brownfield Onboarding, thin delivery orchestration (`drive-delivery`), everyday engineering passes & fixes (`security-pass`, `performance`, `production-pass`, `data-change`, `a11y-pass`, `refactor-safely`, `upgrade-deps`, `resolve-conflicts`, `fix-ci`, `revert-change`, `triage-defect`, `write-docs`), living `project-wiki`, visual `command-center`, and `pack-doctor`). Use `--preset minimal` (22 skills) for minimum token overhead, `--preset engineering` (55 skills) for larger eng/QA/ops teams (adding incidents, postmortems, feature sunsetting, architecture, and regression packs), or `--preset full` (82 skills) for multi-role enterprise programs.
   - Pass **`--adapter <client>`** matching the current coding tool (`antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini`, or `kiro`). Never copy or edit `SKILL.md` bodies into vendor folders.
4. **Preview first (dry run), confirm, install, and handle pre-existing `AGENTS.md`:**
   - Run: `python3 scripts/install-pack.py "<product_repo>" --preset starter --navigation --adapter <client>`
   - Tell the user in 2–3 plain-English sentences what will be added (`.agents/skills/`, `context/` including `resources.yaml`, `AGENTS.md`, and navigation) and confirm no existing files will be overwritten. Once confirmed, run the same command with `--apply`, then verify with `python3 scripts/check-pack.py --installed "<product_repo>" --expect-navigation`.
   - **If the dry run reports a collision**, it lists every clashing path and nothing is written. For skill folders the team already has under `.agents/skills/`, ask the user whether to keep theirs (repeat with `--skip-existing-skills`) or rename them first; never delete or overwrite a team's skill. For a clashing file in `agents/`, `playbooks/`, or `workflows/`, rename it with the user's agreement or install without `--navigation`.
   - **Never copy `ai-sdlc/AGENTS.md` into `<product_repo>`.** The installer places `templates/consuming-AGENTS.md` when absent and always keeps a reference copy at `<product_repo>/.agents/ai-sdlc/consuming-AGENTS.md`; if `<product_repo>/AGENTS.md` **already existed**, `install-pack.py` preserves it untouched — immediately offer to safely append/merge the AI SDLC routing, context, `resources.yaml`, and `pack-doctor` sections from that copy into `<product_repo>/AGENTS.md` without deleting or rewriting any existing team rules. Do the same for every client file the installer reports as preserved (`CLAUDE.md`, `.github/copilot-instructions.md`, `.gemini/settings.json`): offer to add the one-line pointer to `AGENTS.md` it names, because without it that client never loads the AI SDLC rules. Preserved `context/*.md` files can be compared with the template copies in `<product_repo>/.agents/ai-sdlc/context/`.
   - The installer adds `.agents/cache/` to `<product_repo>/.gitignore` automatically. Suggest committing the install on its own before starting work.
   - **Switch focus to `<product_repo>`:** if the session started inside `ai-sdlc`, clearly tell the user that setup is complete in `<product_repo>` and to open `<product_repo>` in their coding tool for all ongoing work (leaving `ai-sdlc` untouched).
5. **Auto-detect the user's starting point inside `<product_repo>` and switch to natural conversation:**
   - **Brand-new / empty repo:** Follow `<product_repo>/AGENTS.md` → run `shape-idea` (if the user brought an idea) → run `setup-context` in plain English (recommending `solo-small-team` vs `enterprise-multi-role` governance and connected `context/resources.yaml` pointers) → guide them along `workflows/idea-to-production.md`.
   - **Existing codebase:** Do **not** edit product code yet. Ask if they want to map the whole repo or start with one package/service, then run `.agents/skills/onboard-codebase/scripts/scan_repo.py report` read-only. Present a clear plain-English summary (architecture, high-impact God Nodes, CI-vs-README drift, hotspots, and detected schemas/tools), then run `setup-context` asking *only* for the human decisions code cannot prove.
6. **Communication, self-healing & safety rules (always on):**
   - Never force the user to name skills, hand-edit `context/resources.yaml`, or memorize scripts — run `.agents/skills/*/scripts/*.py` (`--compact`) quietly, recommend options in plain English, and update files for them after confirmation.
   - Automatically run `.agents/skills/pack-doctor/scripts/doctor.py check --compact` if a pack helper fails unexpectedly, context/docs look drifted, or you hit a retry loop cap.
   - Never invent users, SLOs, commands, test passes, or approvals. Stop at human gates (scope, stack choice, go-live, production deployment, billing).
   - Redirect immediately on a repeated identical error; escalate after 2 review rejections or 3 failed fix attempts.

---

## How both journeys work

### Journey 1 — Brand-new project (Idea → Production)

Guided by [`workflows/idea-to-production.md`](workflows/idea-to-production.md). Small MVPs can skip optional heavy enterprise docs and go straight from idea → PRD → scaffold → slices → CI/CD → release.

```text
Raw idea ─► shape-idea ─► setup-context (solo or enterprise) ─► write-prd [human gate]
                                                                       ↓
                 optional for larger scopes: write-requirements / write-design / ADRs
                                                                       ↓
            start-project (user-chosen stack) ─► write-dev-tasks (with Journey Gap Triage)
                                                                       ↓
            deliver-slice (implement + tests + verify-ui + review + ready-to-merge)
                                                                       ↓
            setup-ci-cd (minimal CI + release path + gate self-test)
                                                                       ↓
            release-train (ship-notes + spoken rollback + clean Ready check) ─► [go/no-go] ─► cut-release
```

### Journey 2 — Existing or complex codebase (Brownfield Onboarding)

Guided by [`workflows/onboard-repo.md`](workflows/onboard-repo.md). Works on monoliths, giant monorepos (via incremental `--scope <subdir>` onboarding), and legacy repositories with missing docs or tests.

```text
Install (non-overwriting: preserves existing AGENTS.md, docs/, and code)
        ↓
onboard-codebase  ──► Deterministic stdlib graph (`scan_repo.py`, ~2 sec on 1,500+ files):
                      God Nodes · Subsystem clusters · Cross-boundary edges ·
                      tsconfig @/* aliases · Schemas · CI-vs-README drift · Git hotspots
        ↓             [Human reviews plain-English summary & resolves AMBIGUOUS drift]
setup-context     ──► Extract → Draft → Validate → Human-Certify
                      Fills context/*.md, root/package AGENTS.md & docs/index.md
                      Asks ONLY for facts code cannot prove (owners, governance, glossary)
        ↓             [Human certifies context]
Baseline verify   ──► Seeds `project-memory` + runs real tests/checks so Day 1 status is proven
        ↓
Everyday delivery ──► `work_graph.py next` → subgraph-only reads → `acceptance_guard.py` → `ready-to-merge`
```

---

## Manual installation and presets

If you prefer running the installer yourself from a clean checkout of this repository. You need Git and Python 3.9 or later (standard library only); everything runs on macOS, Linux, and Windows. On Windows, replace `python3` with `py -3` (or `python`).

```sh
git clone https://github.com/rpraharaj/ai-sdlc.git ai-sdlc
cd ai-sdlc
python3 scripts/check-pack.py

product_repo="/absolute/path/to/my-product"
python3 scripts/install-pack.py "$product_repo" --preset starter --navigation --adapter claude
python3 scripts/install-pack.py "$product_repo" --preset starter --navigation --adapter claude --apply
python3 scripts/check-pack.py --installed "$product_repo" --expect-navigation
```

### Choose your preset (token-optimized)

| Preset | Skills | Per-turn catalog | Included workflows (`--navigation`) | Best for |
| --- | --- | --- | --- | --- |
| `--preset minimal` | 21 | ~1,380 tokens | `idea-to-production`, `onboard-repo`, `deliver-slice` | Solo builders wanting minimum prompt overhead with all safety gates, living wiki, visual dashboard & helpers |
| `--preset starter` *(recommended)* | 33 | ~2,265 tokens | `idea-to-production`, `onboard-repo`, `deliver-slice` | New projects (Idea → Production, including `DESIGN.md`, HTML mockups, data model, living wiki & Command Center) and small teams adopting on an existing repo |
| `--preset engineering` | 50 | ~3,320 tokens | `idea-to-production`, `onboard-repo`, `deliver-slice`, `release-train`, `incident` | Full engineering, QA, security, performance, and release teams |
| `--preset full` *(default)* | 77 | ~4,870 tokens | All 8 workflows (adds `shape-initiative`, `design-initiative`, `weekly-program`) | Multi-role enterprise programs (PM, BA, Architect, QA, DevOps, PMO) |

### Supported AI coding tools (`--adapter`)

Pass `--adapter <client>` (repeatable) during install for non-overwriting client discovery pointers. Adapters contain pointers only — never duplicated `SKILL.md` bodies.

| Client | `--adapter` flag | What it wires | Guide |
| --- | --- | --- | --- |
| **Antigravity** | `--adapter antigravity` | Native `AGENTS.md` + `.agents/skills/` | [adapters/antigravity](adapters/antigravity/README.md) |
| **Claude Code** | `--adapter claude` | `CLAUDE.md` (`@AGENTS.md`) + generated `.claude/skills/<name>/SKILL.md` stub pointers (no symlinks, works on Windows) | [adapters/claude](adapters/claude/README.md) |
| **Codex** | `--adapter codex` | Native `AGENTS.md` + `.agents/skills/` | [adapters/codex](adapters/codex/README.md) |
| **Cursor** | `--adapter cursor` | `.cursor/rules/aisdlc.mdc` pointer | [adapters/cursor](adapters/cursor/README.md) |
| **GitHub Copilot / VS Code** | `--adapter copilot` | `.github/copilot-instructions.md` pointer + `.agents/skills/` | [adapters/copilot](adapters/copilot/README.md) |
| **Gemini CLI** | `--adapter gemini` | `.gemini/settings.json` (`context.fileName: "AGENTS.md"`) | [adapters/gemini](adapters/gemini/README.md) |
| **Kiro** | `--adapter kiro` | `.kiro/steering/aisdlc.md` pointer (coexists with `.kiro/specs/`) | [adapters/kiro](adapters/kiro/README.md) |
| **Any other client** | *(none)* | Native `AGENTS.md` + `.agents/skills/` | [adapters/generic](adapters/generic/README.md) |

### Safe upgrades and rollback

Check upstream updates safely without clobbering local edits:

```sh
python3 scripts/install-pack.py "$product_repo" --plan-update            # preview
python3 scripts/install-pack.py "$product_repo" --plan-update --apply    # copy new + unchanged files
```

This compares SHA-256 digests against `.agents/ai-sdlc-install.json` and classifies every file as safe to update, already current, program-owned (preserved), or locally modified (needs a 3-way merge). `--apply` copies only new files and files you never edited, then rewrites the inventory; local edits are never overwritten. After you merge a locally modified file by hand, add `--accept-local <path>` so the inventory records your reviewed version and later checks pass. `AGENTS.md` and `context/` are yours and are never updated; the reference copies under `.agents/ai-sdlc/` show what changed in the upstream templates. Add `--preset engineering` (or `full`) to grow into a larger preset. See [INSTALL.md](INSTALL.md) for update and removal steps.

---

## Architecture and bundled helpers

### Four instruction layers + Two-Graph architecture

```text
┌──────────────────────────────────────────────────────────────────────┐
│  1. Context (selective loading via root & nested package AGENTS.md)  │
│     context/{glossary, systems-of-record, definition-of-done,        │
│              decision-rights, environments}.md + resources.yaml      │
├──────────────────────────────────────────────────────────────────────┤
│  2. Skills (on-demand Agent Skills in .agents/skills/<name>/)        │
│     81 procedures · 67 OKF artifact templates · 6 stdlib helpers     │
├──────────────────────────────────────────────────────────────────────┤
│  3. Agent Profiles (9 permission envelopes in agents/)               │
│     explore · planner · shaper · implementer · reviewer · verifier   │
│     releaser · coordinator · incident-lead  (+ 6 optional personas)  │
├──────────────────────────────────────────────────────────────────────┤
│  4. Workflows (8 Markdown sequences with human gates in workflows/)  │
│     idea-to-production · onboard-repo · shape-initiative ·           │
│     design-initiative · deliver-slice · release-train ·              │
│     weekly-program · incident                                        │
└──────────────────────────────────────────────────────────────────────┘
           ▲                                           ▲
  ┌────────┴───────────────┐                 ┌─────────┴────────────────┐
  │ Graph 1: Codebase Graph│                 │ Graph 2: Memory & Work   │
  │ (scan_repo.py)         │                 │ (memory.py +             │
  │ • Multi-lang imports   │                 │  work_graph.py)          │
  │ • tsconfig @/* aliases │                 │ • Revision-bound tests   │
  │ • God Nodes & clusters │                 │ • OKF validation & DAG   │
  │ • CI drift & hotspots  │                 │ • next / coverage / PII  │
  └────────────────────────┘                 │ • Confirmed lessons (3+) │
                                             └──────────────────────────┘
```

### Bundled stdlib Python helpers (zero external dependencies)

All six helpers ship in `.agents/skills/` across **every preset** and support `--compact` minified output. See [docs/reference/graphs-and-memory.md](docs/reference/graphs-and-memory.md) for the full Two-Graph, memory, wiki, and Command Center reference.

| Helper | Path in product repo | What agents run automatically |
| --- | --- | --- |
| **Codebase Grapher** | `.agents/skills/onboard-codebase/scripts/scan_repo.py` | `map --focus <files> --budget 2048` (Personalized PageRank symbol outlines), `report`, `scan --compact`, `impact <file> --compact`, `path <A> <B>`, `mermaid` (Python, JS/TS + `tsconfig.json` `@/*` + monorepo workspaces, Kotlin, Java, Scala, Go, Rust, C#, Ruby, PHP, Swift, Dart/Flutter, C/C++, Elixir, and Terraform/HCL; respects `.gitignore` & optional `.agentsignore`; extracts `important_configs` & non-secret `resource_clues`) |
| **Project Memory & Logs** | `.agents/skills/project-memory/scripts/memory.py` | `resume --compact`, `log --kind build\|decisions\|issues\|bugs --open-only`, `context <WORK> --active-only --compact`, `capture -`, `compact --before YYYY-MM-DD`, `test --work ... -- <cmd>`, `check`, `graph --format mermaid`, `lessons --promotable` (PII guard, untrusted-text sanitization, `discovered_from` provenance, team sync warnings, `S1`–`S4` bug/blocker tracking) |
| **OKF & Task DAG Engine** | `.agents/skills/project-memory/scripts/work_graph.py` | `status`, `validate [--strict-okf]`, `analyze --compact` (orphans, duplicate IDs, weasel words, goal-backward `key_links` & stub checks), `next [--track T] [--claim --owner ID] --compact` (ranked by `parallel_safe`, `x-sdlc-priority`, and `unblocks_count`), `context-for <paths...>`, `packet <TASK-ID>` (fresh-context task bundle), `coverage`, `impact <ID>`, `view --format mermaid` |
| **Acceptance Test Guard** | `.agents/skills/ready-to-merge/scripts/acceptance_guard.py` | `check --base <BRANCH>` (blocks deleting, renaming, or weakening guarded acceptance tests across pytest, unittest, Playwright/Vitest/Jest, Kotest, Go, Rust, Swift XCTest, Dart/Flutter, Elixir ExUnit, C++ GoogleTest, and ScalaTest unless waived) |
| **Pack Doctor** | `.agents/skills/pack-doctor/scripts/doctor.py` | `check --compact`, `heal --apply --compact`, `triage --error "<msg>"` (auto-triggered via `AGENTS.md` on unexpected pack/context/graph/memory/loop failures; Tier 0 ephemeral auto-heal, Tier 1 1-click confirmation, Tier 2 hard stops including repo-trap checks for `git config` hooks, IDE auto-exec, and invisible Unicode; validates `stack_boundaries` & `package_registries`) |
| **Command Center UI** | `.agents/skills/command-center/scripts/dashboard.py` | `build [--open] [--no-docs]` and loopback `serve` (generates offline, zero-CDN `.agents/cache/command-center.html` visualizing the 7-stage SDLC pipeline, Project Wiki & `BR-*` Business Rules Explorer with inline Mermaid flows, Kanban + SVG task DAG, Build Log, Bugs, Decisions, Quality & Release gates, `shortcut:` debt, Codebase Map, and Docs Vault) |

### Enterprise-grade documents (OKF v0.3 aligned)

All 67 durable artifact, wiki, solution, and context templates (`docs/**`, `DESIGN.md`, and `context/*.md`) follow Google's **Open Knowledge Format (OKF v0.3)** ([`docs/reference/document-standard.md`](docs/reference/document-standard.md)):
- **Standard YAML frontmatter:** `type`, `title`, `description`, `status` (`draft | review | stable | deprecated`), `stale_after`, `sources`, `generated`, `verified`, `tags`, and `x-sdlc-*` Task DAG extensions.
- **Anti-shortcut validation (`work_graph.py validate`):** rejects `status: stable` docs missing human `verified` attestation or containing `TBD` / `<placeholder>`, rejects `done` tasks without `x-sdlc-evidence` or with open `S1`/`S2` bugs, detects DAG cycles, and catches broken links.
- **Enterprise completeness without bloat:** includes domain rules, permissions, AI governance, tiered risk coverage (`POS`, `NEG/ERR`, `EDGE`, `PERM/ABUSE`, `DATA/STATE`, `COMPAT` + extended categories), Given/When/Then scenarios, and Journey Gap Triage — with `n/a — <reason>` for unused sections on small projects.

---

## What's included

| Location | Contents | Where it is used |
| --- | --- | --- |
| [`skills/`](skills/README.md) | 82 skills, 67 OKF templates, and 6 stdlib Python helpers | `.agents/skills/` (filtered by preset) |
| [`context/`](context/README.md) & [`templates/`](templates/consuming-AGENTS.md) | 5 OKF context templates + `resources.yaml` (MCPs, datastores, CLIs, `package_registries`, `stack_boundaries`, contracts, design systems, sibling repos, artifacts) + auto-routing `AGENTS.md` + `docs/index.md` starter | Filled & certified via `setup-context` (agent-maintained) |
| [`agents/`](agents/README.md) | 9 permission profiles + 6 [personas](agents/personas/README.md) | Optional (`--navigation`) |
| [`playbooks/`](playbooks/README.md) | 9 human role guides (PM, BA, Architect, UI, Backend, QA, DevOps, Program/Project Mgr) | Optional (`--navigation`) |
| [`workflows/`](workflows/README.md) | 8 Markdown workflows with human gates & loop limits | Optional (`--navigation`, filtered by preset) |
| [`adapters/`](adapters/README.md) | 8 thin client pointer adapters | Optional (`--adapter <client>`) |
| [`docs/`](docs/README.md) | Architecture, OKF document standard, skill/agent/workflow standards, pilot guide | Reference in source pack |
| [`scripts/`](scripts/) & [`evals/`](evals/README.md) | Installer (`--with-hooks`), pack validator, 84 static evals, opt-in live eval harness, and 217 automated tests | Run from source checkout |

---

## Troubleshooting

| Symptom | Cause & fix |
| --- | --- |
| Installer says source is dirty or unversioned | Commit or stash changes in your `ai-sdlc` checkout (`git status --short`). Initial installs read from a clean, pinned Git commit. |
| Installer reports a collision | Nothing was written, and every clashing path is listed. To keep skill folders you already have under `.agents/skills/`, repeat with `--skip-existing-skills`; the pack installs the rest. For a same-path file in `agents/`, `playbooks/`, or `workflows/`, rename yours or install without `--navigation`. |
| Installer says AI SDLC is already installed | Initial installs run once. Use `--plan-update` and the [update procedure](INSTALL.md#5-update-an-existing-install). |
| `check-pack.py --installed` reports local drift | A pack file was edited in the product repo. Review it, then record it with `install-pack.py "$product_repo" --plan-update --accept-local <path> --apply`. |
| `work_graph.py validate` warns that docs have no OKF frontmatter | Normal for documents that predate the pack; they are summarized in one warning. Add frontmatter when you next edit one. `--strict-okf` lists and fails on every one. |
| The agent says a skill is not installed | Smaller presets ship fewer skills. Run `install-pack.py "$product_repo" --plan-update --preset engineering --apply` (or `full`) from a clean `ai-sdlc` checkout. |
| `python3` is not found on Windows, or output shows garbled characters | Use `py -3` (or `python`) with Python 3.9+. Helpers force UTF-8 output, so update to the latest pack if an older copy shows encoding errors. |
| AI tool does not discover skills | Confirm `.agents/skills/<name>/SKILL.md` exists, check the matching [adapter guide](adapters/README.md), and check `~/.agents/skills/` for user-level name collisions. |
| Agent stops because context or checks are `(unknown)` | Tell the agent *"let's set up project context"* (runs `setup-context` / `onboard-codebase`) so owners, governance mode, and real commands are certified. |
| `work_graph.py validate` rejects a `stable` doc | `status: stable` requires a human `verified` entry and zero `TBD` / `<placeholder>` markers. Keep drafts at `status: draft` or `review` until approved. |
| `acceptance_guard.py` fails on a branch | A guarded acceptance/QA test was deleted, renamed, or weakened beyond removing a pending/skip marker. Revert or supply an authorized `--waived-by` / `qa-approved` waiver. |
| An approval or test result shows as `stale` | Code changed after verification. Rerun checks on the current checkout and refresh `project-memory`. |
| Something broke unexpectedly or the agent feels stuck | Agents automatically run `.agents/skills/pack-doctor/scripts/doctor.py check --compact` (via `AGENTS.md`) to auto-heal ephemeral issues, propose 1-click fixes for drifted files, or route product bugs cleanly to `debug` / `fix-ci`. |

---

## Validate and contribute

```sh
python3 scripts/check-pack.py
```

CI ([`.github/workflows/check-pack.yml`](.github/workflows/check-pack.yml)) runs the same command on Linux, macOS, and Windows with Python 3.9 and 3.13 — checking structure, frontmatter, denylist, AST/hygiene ratchets, links, 84 static evals, and 217 tests covering the installer, validator, `memory.py`, `scan_repo.py`, `work_graph.py`, `acceptance_guard.py`, `doctor.py`, `dashboard.py`, `check_mockups.py`, gate self-tests, end-to-end delivery loop, records-to-task gates, Tier L traceability, CRM pilot enhancements, and `run-live-evals.py --dry-run`.

- [docs/README.md](docs/README.md) — full documentation index and [docs/how-to-use.md](docs/how-to-use.md) walkthrough.
- [docs/reference/pilot.md](docs/reference/pilot.md) — supervised two-client pilot checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md) & [CHANGELOG.md](CHANGELOG.md) — contribution rules and release notes.

## License

AI SDLC is available under the [MIT License](LICENSE).
