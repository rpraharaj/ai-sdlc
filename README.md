# AI SDLC

**Vendor-neutral, Git-native software delivery workflows for AI coding agents.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+ Stdlib Only](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB.svg)](INSTALL.md)
[![Open Standards: AGENTS.md & Agent Skills](https://img.shields.io/badge/Standards-AGENTS.md%20%2B%20Agent%20Skills-0F766E.svg)](https://agents.md/)
[![Clients: 7+ Supported](https://img.shields.io/badge/Clients-Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Copilot%20%7C%20Gemini%20%7C%20Antigravity%20%7C%20Kiro-334155.svg)](adapters/README.md)

**AI SDLC** gives engineering teams one shared operating model across **Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, Kiro**, or any Markdown-reading coding assistant. Specifications, decisions, and procedures live in Git (`AGENTS.md`, `.agents/skills/`, `context/`). Deterministic Python 3.9+ standard-library helpers map codebases, enforce artifact readiness, protect acceptance tests, and verify evidence against the exact candidate commit — with **no hosted runtime, no database, no telemetry, and no `pip install`**.

[Walkthrough](docs/how-to-use.md) · [Interactive guide](docs/guide.html) · [Quickstart](#quickstart) · [Presets](#presets--client-compatibility) · [Skill catalog](docs/reference/catalog.md) · [Architecture](docs/architecture/operating-system.md) · [Agent install protocol](#instructions-for-ai-agents-adopting-ai-sdlc)

## Why AI SDLC?

| Common failure mode with AI coding agents | How AI SDLC solves it |
| --- | --- |
| **Context rot across sessions** — agents forget settled architecture, re-ask old questions, or drift from specs | Git-native `context/*.md`, OKF frontmatter specs, and append-only `project-memory` records recover decisions and active tasks deterministically |
| **Unverified "LGTM" & weakened tests** — agents skip failing checks, mock out real behavior, or declare work done without proof | `acceptance_guard.py` blocks deleted/weakened acceptance tests; `ready-to-merge` and `doctor.py closeout` verify fresh command output against Git `HEAD` |
| **Tool lock-in across teammates** — prompt packs break when one engineer uses Claude Code and another uses Cursor or Codex | Built on open [`AGENTS.md`](https://agents.md/) + [Agent Skills](https://agentskills.io/specification) standards with thin pointer [adapters](adapters/README.md) |
| **Uncontrolled scope & silent approvals** — agents invent requirements, stack choices, or deploy actions | Explicit human gates (`context/decision-rights.md`), approval-digest tracking, and least-privilege agent profiles (`planner`, `implementer`, `reviewer`, `verifier`, `releaser`) |

## How it works

Keep `ai-sdlc` as a clean source toolbox outside your product repository. Install a preset into your product repo once, then work in natural language while the pack enforces engineering rigor behind the scenes.

```mermaid
flowchart LR
  TB["ai-sdlc toolbox<br/>(separate checkout)"] -->|install-pack.py| REPO["Your product repo<br/>AGENTS.md · .agents/skills/ · context/"]
  subgraph Gated Delivery Loop
    S["Shape & Context<br/>PRD · Requirements · Tier S/M/L"] --> D["Design & Mockups<br/>Architecture · ADRs · HTML Previews"]
    D --> B["Build in Slices<br/>Tasks · Code · Tests"]
    B --> R["Independent Review<br/>Code · Security · Perf · UI"]
    R --> V["Candidate Verify<br/>Checks · Guards · Closeout"]
    V --> G{"Human Gate<br/>Go / No-Go"}
  end
  REPO --> S
```

For example, ask: *“Add CSV export to invoices and stop for review.”* Your coding assistant loads the existing billing rules, identifies affected files, proposes acceptance checks, implements the slice, and hands the diff to an independent reviewer. A verifier runs the required checks on the exact candidate commit, and the human owner decides whether to ship.

| What you ask in plain English | What AI SDLC does first |
| --- | --- |
| *"Start a new app for…"* | Clarifies the smallest useful scope (`shape-idea`) and certifies owners/tier (`setup-context`) before writing code |
| *"Onboard this existing repo"* | Scans architecture, hotspots, and real build/test commands read-only (`scan_repo.py`) before suggesting edits |
| *"Build feature X"* | Links approved requirements, design slices, and acceptance tests (`deliver-slice`) |
| *"Mock up screen Y"* | Builds offline Desktop + Mobile HTML previews (`create-mockup`) with browser verification and visual review |
| *"Fix this bug"* | Reproduces the failure first, isolates the root cause (`debug`), and locks a regression test |
| *"Is this ready to merge?"* | Runs real checks, secret/guard scans, specialist passes, and `doctor.py closeout` against the exact revision |
| *"Catch me up / keep going"* | Recovers current decisions and dispatches the next eligible task (`work_graph.py dispatch`), stopping at human gates |

## Quickstart

Requires **Git** and **Python 3.9+** (`py -3` on Windows). Core helpers use only the Python standard library.

### Option A — Let your AI coding assistant install it

Open your **product folder** (not the `ai-sdlc` folder) in your coding assistant and paste one of the prompts below.

**Brand-new project (Idea → Production):**

```text
Install https://github.com/rpraharaj/ai-sdlc into this repository following its README agent
instructions, then help me take my idea from scratch to production.
My idea: [describe your idea in one sentence].
```

**Existing or complex codebase (read-only onboarding first):**

```text
Install https://github.com/rpraharaj/ai-sdlc into this repository following its README agent
instructions. Do not overwrite my existing files. Once installed, evaluate this codebase
read-only first and help me set up project context before we start making changes.
```

<details>
<summary>Don't have a repository yet? Start with a zero-setup idea interview</summary>

Paste this into any AI chat first; [`shape-idea`](skills/shape-idea/SKILL.md) will carry your answers into the repository later without repeating questions ([example conversations](evals/fixtures/shape-idea-conversations.md)):

```text
I have an idea: [describe it in one sentence]. Help me find the smallest useful version.
Ask one question at a time. Recommend an answer with its main benefit and trade-off.
When we have enough to move forward, summarize our decisions and give me one next action.
```

</details>

### Option B — Install via CLI in 30 seconds

Clone `ai-sdlc` into a separate sibling or temporary folder, preview the install (dry-run by default), apply it, and verify:

```bash
demo_dir="$(mktemp -d)"
git clone https://github.com/rpraharaj/ai-sdlc.git "$demo_dir/ai-sdlc"
git init "$demo_dir/demo"
cd "$demo_dir/ai-sdlc"

# Preview (dry-run), then apply with --apply (choose your client adapter)
python3 scripts/install-pack.py "$demo_dir/demo" --preset starter --navigation --adapter codex
python3 scripts/install-pack.py "$demo_dir/demo" --preset starter --navigation --adapter codex --apply

# Verify the installed pack
python3 scripts/check-pack.py --installed "$demo_dir/demo" --expect-navigation
```

Look for `check-pack: installed pack ok`. Open `$demo_dir/demo` in your coding assistant and try: *“Help me scope a command-line expense tracker. Ask about the first use case before writing code.”*

## What gets installed

`install-pack.py` is **dry-run by default**, **never overwrites existing files** (including existing `AGENTS.md`, `CLAUDE.md`, or team skills), and pins provenance in `.agents/ai-sdlc-install.json` for clean upgrades (`--plan-update`).

```text
your-product-repo/
├── AGENTS.md                        # Product-repo rules, check commands & natural-language router
├── context/
│   ├── decision-rights.md           # Governance mode (solo-small-team | enterprise-multi-role) & approvals
│   ├── definition-of-done.md        # Delivery tier (S | M | L), profile & required verification checks
│   ├── environments.md              # Dev / stage / prod promotion path & deploy authority
│   ├── glossary.md                  # Canonical domain terms & forbidden confusions
│   ├── resources.yaml               # Non-secret pointers to MCPs, CLIs, datastores, & third-party skills
│   └── systems-of-record.md         # Canonical homes for specs, CI, design, identity & observability
├── .agents/
│   ├── ai-sdlc-install.json         # Pinned source commit & SHA-256 install inventory
│   ├── skills/                      # Selected preset of portable Agent Skills + stdlib Python helpers
│   └── knowledge/records/           # Append-only Git-native project memory (decisions, bugs, checks)
└── agents/ playbooks/ workflows/    # Optional navigation (--navigation): role profiles & gated sequences
```

## Core capabilities

| Capability | What it gives your team |
| --- | --- |
| **Right-sized delivery tiers & governance** | Choose `solo-small-team` (fast bundled approvals) or `enterprise-multi-role`, and scale rigor from **Tier S** (solo MVP) to **Tier M** (full-stack) to **Tier L** (enforced strict traceability) |
| **Deterministic work graph & artifact readiness** | `work_graph.py` resolves task DAGs, `artifacts --compact` blockers, `approval_digests` (including ADR `x-sdlc-supersedes`), and `dispatch --delegate` packets |
| **Self-healing `pack-doctor` & supply-chain guardrails** | `doctor.py` auto-heals ephemeral cache issues (Tier 0), catches living-context drift across root and nested `AGENTS.md` files, flags public IPv4 leaks in docs, and hard-stops (Tier 2) on secrets, invisible-Unicode prompt injections, or unapproved remote binary downloaders in third-party skills |
| **Visual UI mockup & live verification pipeline** | Offline Desktop + Mobile interactive HTML prototypes (`design-interface` → `create-mockup` → `verify-mockup` → `review-mockup`) plus live auth/config-matrix and API-to-UI parity checks (`verify-ui`) |
| **Living Project Wiki & offline Command Center** | Auto-synced capability documentation (`project-wiki`) and a zero-CDN single-file HTML dashboard (`command-center`) showing work graph, readiness, memory, and wiki health |
| **Existing codebase onboarding** | Read-only repository graph scanner (`scan_repo.py`) surfacing hotspots, God Nodes, untested areas, and CI-vs-README drift before touching product code |

## Presets & client compatibility

Start with `starter` for most product teams, `minimal` for small personal projects, `engineering` for full engineering + release/incident operations, or `full` for multi-role programs. Expand any install later with `install-pack.py --plan-update --preset <name> --apply`.

<!-- presets:start -->
| Preset | Skills | Workflows with navigation |
| --- | ---: | --- |
| `minimal` | 22 | `deliver-slice`, `idea-to-production`, `onboard-repo` |
| `starter` | 58 | `deliver-slice`, `idea-to-production`, `onboard-repo` |
| `engineering` | 63 | `deliver-slice`, `idea-to-production`, `incident`, `onboard-repo`, `release-train` |
| `full` | 85 | `deliver-slice`, `design-initiative`, `idea-to-production`, `incident`, `onboard-repo`, `release-train`, `shape-initiative`, `weekly-program` |
<!-- presets:end -->

Thin client [adapters](adapters/README.md) point **Antigravity, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, and Kiro** to the same `AGENTS.md` and `.agents/skills/` without duplicating skill bodies.

[Compare skills by preset](docs/reference/catalog.md) · [Choose a client adapter](adapters/README.md) · [Upgrade or remove](INSTALL.md#5-update-an-existing-install)

## Verification, security & honest limits

- **Check artifact readiness & next step:**
  ```bash
  python3 .agents/skills/project-memory/scripts/work_graph.py artifacts --compact
  python3 .agents/skills/project-memory/scripts/work_graph.py dispatch --compact
  python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --compact
  ```
- **Validate the source pack locally:** Run `python3 scripts/check-pack.py` (executes structural validation, link/denylist/hygiene checks, static [evals](evals/README.md), and all 20 unit/regression suites).
- **Security & privacy:** 100% local execution, zero background telemetry, zero external network calls in core helpers. Secrets never belong in Git or `context/resources.yaml`; production deploys, billing, and legal decisions remain strictly human-controlled in every governance mode.
- **Honest limits:** A completed task records work; [candidate verification](skills/project-memory/references/verification.md) validates evidence against the exact Git checkout, but a human still confirms who approved the change, which checks apply, and whether to ship. Agent profiles define least-privilege boundaries that the host client or operator must enforce. Confirm host behavior with the [supervised pilot checklist](docs/reference/pilot.md).

## Frequently asked questions

**Does AI SDLC work with existing repositories?**
Yes. `install-pack.py` never overwrites existing files (including `AGENTS.md`, `CLAUDE.md`, or team skills), and `onboard-codebase` inspects your codebase read-only before suggesting context updates or edits.

**Can teammates use different AI coding assistants on the same repo?**
Yes. Canonical rules live in `AGENTS.md` and `.agents/skills/`. Thin client adapters let teammates mix Claude Code, Cursor, Codex, GitHub Copilot, Gemini CLI, Antigravity, and Kiro against the same context and verification gates.

**Does AI SDLC require a hosted service, database, or extra Python packages?**
No. Everything is stored as Git-native Markdown, YAML, and JSON in your repository, and all core helpers run locally on Python 3.9+ using only the standard library.

## Documentation

| Topic | Reference |
| --- | --- |
| Getting started & upgrades | [Walkthrough](docs/how-to-use.md) · [Installation & Upgrades](INSTALL.md) · [Interactive guide](docs/guide.html) |
| Operating model & standards | [Architecture](docs/architecture/operating-system.md) · [Artifact chain](docs/reference/artifact-chain.md) · [Document standard (OKF)](docs/reference/document-standard.md) · [Graphs & memory](docs/reference/graphs-and-memory.md) |
| Roles, workflows & UI | [Skill catalog](docs/reference/catalog.md) · [Role playbooks](playbooks/README.md) · [Workflows](workflows/README.md) · [UI mockup workflow](docs/reference/mockup-quality.md) |
| Validation & governance | [Pilot checklist](docs/reference/pilot.md) · [Evaluation suite](evals/README.md) · [Full docs index](docs/README.md) |
| Project maintenance | [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Troubleshooting](#troubleshooting) |

## Instructions for AI agents (adopting AI SDLC)

> **If you are an AI coding agent asked to install or adopt `ai-sdlc` into a user's repository, follow this exact protocol.** Keep the conversation natural and jargon-free for the user — handle mechanics silently, catch common repo-boundary mistakes gently, and only surface clear choices and approvals.

1. **Enforce the 2-folder boundary first (catch beginner mistakes early):**
   - **Never build product code, write product PRDs, or fill `context/` inside the `ai-sdlc` source repo itself.** If the user opened `ai-sdlc` directly and asked to build an app, politely explain the 2-folder rule and ask for (or propose creating) a separate target directory outside `ai-sdlc` (e.g., `../my-app` with `git init`) or their existing repo path.
   - **Never clone `ai-sdlc` inside `<product_repo>/ai-sdlc/`.** Always place the source checkout in a temporary or sibling directory (e.g., `/tmp/ai-sdlc` or `~/tools/ai-sdlc`) so two `AGENTS.md` files never collide.
2. **Obtain a clean pinned Git source checkout** (never install from an unreviewed dirty tree or an unversioned ZIP):
   - Run `git status --short` inside the `ai-sdlc` checkout. If the user downloaded a GitHub ZIP (no `.git` folder), explain in one plain sentence and clone a clean copy of `https://github.com/rpraharaj/ai-sdlc.git` into a temporary/sibling folder instead.
   - Verify the source checkout with `python3 scripts/check-pack.py --structure-only`.
3. **Choose the right `--preset` and `--adapter` for the user:**
   - Default to `--preset starter --navigation`. See [Presets & client compatibility](#presets--client-compatibility) for smaller or larger installs.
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

## Troubleshooting

<details>
<summary>Common installation, validation, and runtime issues</summary>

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
| `acceptance_guard.py` fails on a branch | A guarded acceptance/QA test was deleted, renamed, or weakened beyond removing a pending/skip marker. Revert or supply a human-approved `--waived-by signer:reference --waiver-revision SHA` for that exact commit. |
| An approval or test result shows as `stale` | Code changed after verification. Rerun checks on the current checkout and refresh `project-memory`. |
| Something broke unexpectedly or the agent feels stuck | Agents automatically run `.agents/skills/pack-doctor/scripts/doctor.py check --compact` (via `AGENTS.md`) to auto-heal ephemeral issues, propose 1-click fixes for drifted files, or route product bugs cleanly to `debug` / `fix-ci`. |

</details>

## Contributing & license

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and run `python3 scripts/check-pack.py` before opening a PR.

AI SDLC is released under the [MIT License](LICENSE).
