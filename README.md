# AI SDLC — Talk Naturally. Ship with Engineering Rigor.

**AI SDLC** is an open-source, vendor-neutral operating system that turns any AI coding assistant (**Antigravity, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Kiro**, or any client that reads Markdown) into a disciplined software delivery partner.

**You just have a natural conversation.** You don't need to memorize skill names, templates, or CLI flags. Behind the scenes, your coding agent automatically shapes ideas, writes enterprise-grade PRDs and designs, maps existing complex codebases before editing, writes and protects tests, verifies real command output, and guides you safely to production.

Zero hosted runtime. Zero database. Zero `pip install`. 100% Git-native Markdown + Python standard library.

[Start in 60 seconds](#start-in-60-seconds-just-talk-to-your-ai-tool) · [Instructions for AI agents](#instructions-for-ai-agents-adopting-ai-sdlc) · [New project vs existing codebase](#how-both-journeys-work) · [Manual install & presets](#manual-installation-and-presets) · [Architecture & helpers](#architecture-and-bundled-helpers) · [Troubleshooting](#troubleshooting)

---

## Start in 60 seconds (just talk to your AI tool)

Open your project folder (empty or existing) in your AI coding tool and paste **one** of these plain-English prompts. Your agent will read the [Instructions for AI agents](#instructions-for-ai-agents-adopting-ai-sdlc) below and handle the setup for you.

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

### Just say what you want — no commands to memorize

Once installed, you never need to invoke internal skill names or scripts. Just talk to your coding tool normally:

| What you say in plain English | What your coding agent automatically does behind the scenes |
| --- | --- |
| *"I have an idea for an app that…"* | Asks one focused question at a time with recommendations & trade-offs, then writes a clear brief and PRD (`shape-idea` → `setup-context` → `write-prd`) |
| *"Understand my existing repo and set this up"* | Runs a read-only deterministic graph scan (`scan_repo.py`) to find God Nodes, clusters, and CI drift, summarizes it in plain English, and asks *only* for facts code can't prove (`onboard-codebase` → `setup-context`) |
| *"Break this down into tasks"* | Checks the end-to-end user journey for missing seams first (Journey Gap Triage), then writes ordered, independently testable tasks (`write-dev-tasks`) |
| *"Let's build the next feature"* | Picks the next unblocked task (`work_graph.py next`), loads only its relevant subgraph, writes tests first, and implements cleanly (`implement-change` → `write-tests`) |
| *"Review this and tell me if it's ready to merge"* | Runs your repo's real lint/typecheck/test commands, checks guarded acceptance tests (`acceptance_guard.py`), scans for secrets, and shows real output (`review-change` → `ready-to-merge`) |
| *"Something is broken"* | Builds a minimal reproduction first, tests hypotheses, fixes the shared cause, and stops to escalate after 3 failed attempts (`debug`) |
| *"Help me deploy this to production"* | Wires minimal CI/CD if missing, writes release notes and a spoken rollback sentence, verifies a clean release candidate, and pauses for your go/no-go (`setup-ci-cd` → `release-train`) |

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

> **If you are an AI coding agent asked to install or adopt `ai-sdlc` into a user's repository, follow this exact protocol.** Keep the conversation natural and jargon-free for the user — handle mechanics silently and only surface clear choices and approvals.

1. **Obtain a clean pinned source checkout** (never install from an unreviewed dirty tree):
   - Clone `https://github.com/rpraharaj/ai-sdlc.git` into a temporary or sibling directory (or use the local checkout the user named) and run `python3 scripts/check-pack.py --structure-only`.
2. **Choose the right `--preset` and `--adapter` for the user:**
   - Default to **`--preset starter --navigation`** (27 skills covering both Idea → Production and Brownfield Onboarding with lean prompt overhead). Use `--preset minimal` (18 skills) if the user wants minimum token overhead, `--preset engineering` (44 skills) for larger eng/QA teams, or `--preset full` (71 skills) for multi-role enterprise programs.
   - Pass **`--adapter <client>`** matching the current coding tool (`antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini`, or `kiro`). Never copy or edit `SKILL.md` bodies into vendor folders.
3. **Preview first (dry run), then confirm before writing:**
   - Run: `python3 scripts/install-pack.py "<product_repo>" --preset starter --navigation --adapter <client>`
   - Tell the user in 2–3 plain-English sentences what will be added and confirm no existing files will be overwritten. Once they confirm, run the same command with `--apply`, then verify with `python3 scripts/check-pack.py --installed "<product_repo>" --expect-navigation`.
   - Remind the user (or offer) to add `.agents/cache/` to `.gitignore`.
4. **Auto-detect the user's starting point and switch to natural conversation:**
   - **Brand-new / empty repo:** Follow `AGENTS.md` → run `shape-idea` (if the user brought an idea) → run `setup-context` in plain English (recommending `solo-small-team` vs `enterprise-multi-role` governance) → guide them along `workflows/idea-to-production.md`.
   - **Existing codebase:** Do **not** edit product code yet. Ask if they want to map the whole repo or start with one package/service, then run `.agents/skills/onboard-codebase/scripts/scan_repo.py report` read-only. Present a clear plain-English summary (architecture, high-impact God Nodes, CI-vs-README drift, hotspots), then run `setup-context` asking *only* for the human decisions code cannot prove.
5. **Communication & safety rules (always on):**
   - Never force the user to name skills, scripts, or OKF fields — run `.agents/skills/*/scripts/*.py` (`--compact` for lean outputs) quietly and report plain-English results.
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

If you prefer running the installer yourself from a clean checkout of this repository:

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
| `--preset minimal` | 18 | ~1,175 tokens | `onboard-repo` | Solo builders wanting minimum prompt overhead with all safety gates & helpers |
| `--preset starter` *(recommended)* | 27 | ~1,857 tokens | `idea-to-production`, `onboard-repo` | New projects (Idea → Production) and small teams adopting on an existing repo |
| `--preset engineering` | 44 | ~2,910 tokens | `idea-to-production`, `onboard-repo`, `deliver-slice`, `release-train`, `incident` | Full engineering, QA, security, performance, and release teams |
| `--preset full` *(default)* | 71 | ~4,459 tokens | All 8 workflows (adds `shape-initiative`, `design-initiative`, `weekly-program`) | Multi-role enterprise programs (PM, BA, Architect, QA, DevOps, PMO) |

### Supported AI coding tools (`--adapter`)

Pass `--adapter <client>` (repeatable) during install for non-overwriting client discovery pointers. Adapters contain pointers only — never duplicated `SKILL.md` bodies.

| Client | `--adapter` flag | What it wires | Guide |
| --- | --- | --- | --- |
| **Antigravity** | `--adapter antigravity` | Native `AGENTS.md` + `.agents/skills/` | [adapters/antigravity](adapters/antigravity/README.md) |
| **Claude Code** | `--adapter claude` | `CLAUDE.md` (`@AGENTS.md`) + `.claude/skills/` symlinks | [adapters/claude](adapters/claude/README.md) |
| **Codex** | `--adapter codex` | Native `AGENTS.md` + `.agents/skills/` | [adapters/codex](adapters/codex/README.md) |
| **Cursor** | `--adapter cursor` | `.cursor/rules/aisdlc.mdc` pointer | [adapters/cursor](adapters/cursor/README.md) |
| **GitHub Copilot / VS Code** | `--adapter copilot` | `.github/copilot-instructions.md` pointer + `.agents/skills/` | [adapters/copilot](adapters/copilot/README.md) |
| **Gemini CLI** | `--adapter gemini` | `.gemini/settings.json` (`context.fileName: "AGENTS.md"`) | [adapters/gemini](adapters/gemini/README.md) |
| **Kiro** | `--adapter kiro` | `.kiro/steering/aisdlc.md` pointer (coexists with `.kiro/specs/`) | [adapters/kiro](adapters/kiro/README.md) |
| **Any other client** | *(none)* | Native `AGENTS.md` + `.agents/skills/` | [adapters/generic](adapters/generic/README.md) |

### Safe upgrades and rollback

Check upstream updates safely without clobbering local edits:

```sh
python3 scripts/install-pack.py "$product_repo" --plan-update
```

This compares SHA-256 digests against `.agents/ai-sdlc-install.json` and classifies every file as safe to update, already current, program-owned (preserved), or locally modified (needs a 3-way merge). See [INSTALL.md](INSTALL.md) for update and removal steps.

---

## Architecture and bundled helpers

### Four instruction layers + Two-Graph architecture

```text
┌──────────────────────────────────────────────────────────────────────┐
│  1. Context (selective loading via root & nested package AGENTS.md)  │
│     context/{glossary, systems-of-record, definition-of-done,        │
│              decision-rights, environments}.md                       │
├──────────────────────────────────────────────────────────────────────┤
│  2. Skills (on-demand Agent Skills in .agents/skills/<name>/)        │
│     71 procedures · 48 OKF artifact templates · 4 stdlib helpers     │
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

All four helpers ship in `.agents/skills/` across **every preset** and support `--compact` minified output. See [docs/reference/graphs-and-memory.md](docs/reference/graphs-and-memory.md) for the full Two-Graph and memory architecture reference.

| Helper | Path in product repo | What agents run automatically |
| --- | --- | --- |
| **Codebase Grapher** | `.agents/skills/onboard-codebase/scripts/scan_repo.py` | `report`, `scan --compact`, `impact <file> --compact`, `path <A> <B>`, `mermaid` (Python, JS/TS + `tsconfig.json` `@/*`, Kotlin, Java, Go, Rust, C#, Ruby, PHP) |
| **Project Memory** | `.agents/skills/project-memory/scripts/memory.py` | `context <WORK> --active-only --compact`, `capture -`, `test --work ... -- <cmd>`, `check`, `graph --format mermaid`, `lessons --promotable` (PII guard + `S1`/`S2` bug/blocker tracking) |
| **OKF & Task DAG Engine** | `.agents/skills/project-memory/scripts/work_graph.py` | `validate [--strict-okf]`, `next [--track T] --compact`, `coverage`, `impact <ID>`, `view --format mermaid` |
| **Acceptance Test Guard** | `.agents/skills/ready-to-merge/scripts/acceptance_guard.py` | `check --base <BRANCH>` (blocks deleting, renaming, or weakening guarded acceptance tests across pytest, unittest, Playwright/Vitest/Jest, Kotest, Go, Rust unless waived) |

### Enterprise-grade documents (OKF v0.3 aligned)

All 48 durable artifact templates (`docs/**` and `context/*.md`) follow Google's **Open Knowledge Format (OKF v0.3)** ([`docs/reference/document-standard.md`](docs/reference/document-standard.md)):
- **Standard YAML frontmatter:** `type`, `title`, `description`, `status` (`draft | review | stable | deprecated`), `stale_after`, `sources`, `generated`, `verified`, `tags`, and `x-sdlc-*` Task DAG extensions.
- **Anti-shortcut validation (`work_graph.py validate`):** rejects `status: stable` docs missing human `verified` attestation or containing `TBD` / `<placeholder>`, rejects `done` tasks without `x-sdlc-evidence` or with open `S1`/`S2` bugs, detects DAG cycles, and catches broken links.
- **Enterprise completeness without bloat:** includes domain rules, permissions, AI governance, tiered risk coverage (`POS`, `NEG/ERR`, `EDGE`, `PERM/ABUSE`, `DATA/STATE`, `COMPAT` + extended categories), Given/When/Then scenarios, and Journey Gap Triage — with `n/a — <reason>` for unused sections on small projects.

---

## What's included

| Location | Contents | Where it is used |
| --- | --- | --- |
| [`skills/`](skills/README.md) | 71 skills, 48 OKF artifact templates, and 4 stdlib Python helpers | `.agents/skills/` (filtered by preset) |
| [`context/`](context/README.md) & [`templates/`](templates/consuming-AGENTS.md) | 5 OKF context templates + auto-routing `AGENTS.md` + `docs/index.md` starter | Filled & certified via `setup-context` |
| [`agents/`](agents/README.md) | 9 permission profiles + 6 [personas](agents/personas/README.md) | Optional (`--navigation`) |
| [`playbooks/`](playbooks/README.md) | 9 human role guides (PM, BA, Architect, UI, Backend, QA, DevOps, Program/Project Mgr) | Optional (`--navigation`) |
| [`workflows/`](workflows/README.md) | 8 Markdown workflows with human gates & loop limits | Optional (`--navigation`, filtered by preset) |
| [`adapters/`](adapters/README.md) | 8 thin client pointer adapters | Optional (`--adapter <client>`) |
| [`docs/`](docs/README.md) | Architecture, OKF document standard, skill/agent/workflow standards, pilot guide | Reference in source pack |
| [`scripts/`](scripts/) & [`evals/`](evals/README.md) | Installer, pack validator, 37 static evals, and 76 automated tests | Run from source checkout |

---

## Troubleshooting

| Symptom | Cause & fix |
| --- | --- |
| Installer says source is dirty or unversioned | Commit or stash changes in your `ai-sdlc` checkout (`git status --short`). Initial installs read from a clean, pinned Git commit. |
| A skill or navigation folder already exists | Initial installs refuse collisions. Use `--plan-update` and the [update procedure](INSTALL.md#5-update-an-existing-install). |
| AI tool does not discover skills | Confirm `.agents/skills/<name>/SKILL.md` exists, check the matching [adapter guide](adapters/README.md), and check `~/.agents/skills/` for user-level name collisions. |
| Agent stops because context or checks are `(unknown)` | Tell the agent *"let's set up project context"* (runs `setup-context` / `onboard-codebase`) so owners, governance mode, and real commands are certified. |
| `work_graph.py validate` rejects a `stable` doc | `status: stable` requires a human `verified` entry and zero `TBD` / `<placeholder>` markers. Keep drafts at `status: draft` or `review` until approved. |
| `acceptance_guard.py` fails on a branch | A guarded acceptance/QA test was deleted, renamed, or weakened beyond removing a pending/skip marker. Revert or supply an authorized `--waived-by` / `qa-approved` waiver. |
| An approval or test result shows as `stale` | Code changed after verification. Rerun checks on the current checkout and refresh `project-memory`. |

---

## Validate and contribute

```sh
python3 scripts/check-pack.py
```

CI ([`.github/workflows/check-pack.yml`](.github/workflows/check-pack.yml)) runs the same command — checking structure, frontmatter, denylist, links, 37 static evals, and 76 tests covering the installer, validator, `memory.py`, `scan_repo.py`, `work_graph.py`, and `acceptance_guard.py`.

- [docs/README.md](docs/README.md) — full documentation index and [docs/how-to-use.md](docs/how-to-use.md) walkthrough.
- [docs/reference/pilot.md](docs/reference/pilot.md) — supervised two-client pilot checklist.
- [CONTRIBUTING.md](CONTRIBUTING.md) & [CHANGELOG.md](CHANGELOG.md) — contribution rules and release notes.

## License

AI SDLC is available under the [MIT License](LICENSE).
