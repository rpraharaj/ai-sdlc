# AI SDLC — Open-Source Software Delivery Workflows for AI Coding Agents

**AI SDLC** is a vendor-neutral, Git-native operating model for AI-assisted software engineering. It lets teams use different AI coding assistants — **Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, Kiro**, or any agent that reads Markdown — from a shared set of project facts (`AGENTS.md`), modular Agent Skills (`.agents/skills/`), tasks, and human review gates.

Markdown holds the procedures, specifications, and project decisions. Zero-dependency Python 3.9+ standard-library helpers map codebases, track task dependencies, enforce artifact readiness, guard acceptance tests, and verify evidence against Git — with **no hosted runtime, no database, and no `pip install`**.

For example, ask: *“Add CSV export to invoices and stop for review.”* Your coding assistant finds the existing billing rules, identifies affected files, proposes acceptance checks, and hands the change to an independent reviewer. A verifier runs the required checks on the exact candidate commit, and the release owner decides whether to ship.

[Walkthrough](docs/how-to-use.md) · [Interactive guide](docs/guide.html) · [Installation](INSTALL.md) · [Agent instructions](#instructions-for-ai-agents-adopting-ai-sdlc) · [Skill catalog](docs/reference/catalog.md) · [Pilot checklist](docs/reference/pilot.md) · [UI mockup workflow](docs/reference/mockup-quality.md)

## Supported AI coding assistants and open standards

AI SDLC is built on portable open specifications — [`AGENTS.md`](https://agents.md/) for always-on repository rules and the [Agent Skills specification](https://agentskills.io/specification) (`SKILL.md`) for on-demand procedures — so teammates on different tools share the same delivery workflow without rewriting prompts per client.

| Capability | How AI SDLC implements it |
| --- | --- |
| **Multi-client compatibility** | Thin pointer [adapters](adapters/README.md) for Antigravity, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, and Kiro |
| **Idea-to-production delivery** | Structured workflows for scoping, PRDs, architecture design, UI mockups, task decomposition, implementation, QA, and releases |
| **Existing codebase onboarding** | Read-only repository scanner (`scan_repo.py`) that maps architecture, hotspots, and real build/test commands before editing code |
| **Git-native project memory & work graph** | Deterministic Python helpers (`work_graph.py`, `memory.py`) for task dependencies, artifact readiness, and fresh verification evidence |
| **Human-in-the-loop quality gates** | Acceptance-test protection (`acceptance_guard.py`), independent review roles, and explicit human sign-off before shipping |

## Start with an idea

Don't even have a repository yet? Paste this into any AI chat right now:

```text
I have an idea: [describe it in one sentence]. Help me find the smallest useful version.
Ask one question at a time. Recommend an answer with its main benefit and trade-off.
When we have enough to move forward, summarize our decisions and give me one next action.
```

When you're ready to turn your decisions into a repository, [`shape-idea`](skills/shape-idea/SKILL.md) carries your answers forward without repeating questions. [See three example conversations](evals/fixtures/shape-idea-conversations.md).

---

## Set up AI SDLC in a product repository

Open your **product folder** in your AI coding assistant. Keep the `ai-sdlc` toolbox in a separate checkout outside that folder. You need Git and Python 3.9 or later. The core uses only the Python standard library and runs locally. Automated UI screenshot verification can use an existing browser driver, and a manual verification path is included.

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

## Choose a preset

Start with `starter` for a product team. Choose `minimal` for a small personal project, `engineering` for engineering and operations, or `full` for a multi-role program. The CLI defaults to `full` if you omit `--preset`, and you can expand a smaller installation later with `--plan-update`.

<!-- presets:start -->
| Preset | Skills | Workflows with navigation |
| --- | ---: | --- |
| `minimal` | 22 | `deliver-slice`, `idea-to-production`, `onboard-repo` |
| `starter` | 58 | `deliver-slice`, `idea-to-production`, `onboard-repo` |
| `engineering` | 63 | `deliver-slice`, `idea-to-production`, `incident`, `onboard-repo`, `release-train` |
| `full` | 85 | `deliver-slice`, `design-initiative`, `idea-to-production`, `incident`, `onboard-repo`, `release-train`, `shape-initiative`, `weekly-program` |
<!-- presets:end -->

[Compare skills by preset](docs/reference/catalog.md) · [Choose a client adapter](adapters/README.md) · [Upgrade or remove](INSTALL.md#5-update-an-existing-install)

## Quickstart: try AI SDLC locally

Use Git, Python 3.9+, and Codex (or any supported client adapter). This installs the `starter` preset into a fresh repository next to the toolbox:

```bash
demo_dir="$(mktemp -d)"
git clone https://github.com/rpraharaj/ai-sdlc.git "$demo_dir/ai-sdlc"
git init "$demo_dir/demo"
cd "$demo_dir/ai-sdlc"
python3 scripts/install-pack.py "$demo_dir/demo" --preset starter --navigation --adapter codex --apply
python3 scripts/check-pack.py --installed "$demo_dir/demo" --expect-navigation
```

Look for `check-pack: installed pack ok`. The `starter` preset writes `AGENTS.md`, `.agents/skills/`, and `context/resources.yaml`. Open the `demo` repository in your coding assistant and try: *“Help me scope a command-line expense tracker. Ask about the first use case before writing code.”*

## How the AI software delivery workflow works

| What you ask | First action |
| --- | --- |
| Start an application | Clarify the smallest useful outcome and the decisions needed before code |
| Understand a repository | Map it read-only and record observed build, lint, and test commands |
| Build a feature | Link scope, approved requirements, and acceptance tests |
| Fix a problem | Reproduce the failure first and add a regression test |
| Review a change | Check scope, correctness, and engineering standards independently |
| Continue work | Recover recent project decisions and select an eligible task |
| Prepare a release | Verify the exact candidate commit, rollback plan, and human sign-off |

Use the [Quick Change rules](skills/implement-change/SKILL.md) for independent low-risk edits. Tracked work keeps its review and approval steps. Larger changes follow the [delivery workflow](workflows/deliver-slice.md). Teams select a delivery tier in [definition of done](context/definition-of-done.md). Each project owns its facts, evidence, and decision rights.

## Check artifact readiness and skipped prerequisites

In the product folder, ask: *“Show which artifacts are missing or stale, and stop before implementation until the prerequisites are met.”* For tracked applications, set the delivery tier and [project profile](skills/project-memory/references/artifacts.md) with the owner. The [artifact chain guide](docs/reference/artifact-chain.md) explains how to reuse existing documentation.

```bash
python3 .agents/skills/project-memory/scripts/work_graph.py artifacts --compact
python3 .agents/skills/project-memory/scripts/work_graph.py dispatch --compact
```

Use the Command Center artifact readiness panel to review missing sections and producing skills. [Upgrade existing installations](INSTALL.md#5-update-an-existing-install) to receive the latest helpers while preserving project-owned facts and merging refreshed profile fields.

## Evidence, validation, and limits

Run `python3 scripts/check-pack.py` locally for structural checks and executable regression tests. [Evaluation cases](evals/README.md) exercise skill routing, behavioral responses, UI mockup checks, and project memory. Confirm discovery and permissions in each client with the [supervised pilot checklist](docs/reference/pilot.md).

A completed task records work; [candidate verification](skills/project-memory/references/verification.md) checks current evidence against Git. A human must still confirm who approved the change, which checks apply, and whether to release. Agent profiles describe permissions that the host client or operator must enforce.

## Frequently asked questions

**Does AI SDLC work with existing repositories?**
Yes. `install-pack.py` never overwrites existing files (including `AGENTS.md`, `CLAUDE.md`, or existing skills), and the onboarding workflow inspects your codebase read-only before suggesting context updates or edits.

**Can teammates use different AI coding assistants on the same repo?**
Yes. Canonical rules live in `AGENTS.md` and `.agents/skills/`. Thin client adapters let one developer use Claude Code while another uses Cursor, Codex, GitHub Copilot, Gemini CLI, Antigravity, or Kiro against the same project context and verification gates.

**Does AI SDLC require a hosted service, database, or extra Python packages?**
No. Everything is stored as Git-native Markdown and YAML in your repository, and all helper scripts run locally on Python 3.9+ using only the standard library.

## Documentation and references

[Architecture](docs/architecture/operating-system.md) · [Graphs and memory](docs/reference/graphs-and-memory.md) · [Role playbooks](playbooks/README.md) · [Delivery workflows](workflows/README.md) · [Troubleshooting](#troubleshooting) · [Full docs index](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Instructions for AI agents (adopting AI SDLC)

> **If you are an AI coding agent asked to install or adopt `ai-sdlc` into a user's repository, follow this exact protocol.** Keep the conversation natural and jargon-free for the user — handle mechanics silently, catch common repo-boundary mistakes gently, and only surface clear choices and approvals.

1. **Enforce the 2-folder boundary first (catch beginner mistakes early):**
   - **Never build product code, write product PRDs, or fill `context/` inside the `ai-sdlc` source repo itself.** If the user opened `ai-sdlc` directly and asked to build an app, politely explain the 2-folder rule and ask for (or propose creating) a separate target directory outside `ai-sdlc` (e.g., `../my-app` with `git init`) or their existing repo path.
   - **Never clone `ai-sdlc` inside `<product_repo>/ai-sdlc/`.** Always place the source checkout in a temporary or sibling directory (e.g., `/tmp/ai-sdlc` or `~/tools/ai-sdlc`) so two `AGENTS.md` files never collide.
2. **Obtain a clean pinned Git source checkout** (never install from an unreviewed dirty tree or an unversioned ZIP):
   - Run `git status --short` inside the `ai-sdlc` checkout. If the user downloaded a GitHub ZIP (no `.git` folder), explain in one plain sentence and clone a clean copy of `https://github.com/rpraharaj/ai-sdlc.git` into a temporary/sibling folder instead.
   - Verify the source checkout with `python3 scripts/check-pack.py --structure-only`.
3. **Choose the right `--preset` and `--adapter` for the user:**
   - Default to `--preset starter --navigation`. See [Choose a preset](#choose-a-preset) for smaller or larger installs.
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
| `acceptance_guard.py` fails on a branch | A guarded acceptance/QA test was deleted, renamed, or weakened beyond removing a pending/skip marker. Revert or supply a human-approved `--waived-by signer:reference --waiver-revision SHA` for that exact commit. |
| An approval or test result shows as `stale` | Code changed after verification. Rerun checks on the current checkout and refresh `project-memory`. |
| Something broke unexpectedly or the agent feels stuck | Agents automatically run `.agents/skills/pack-doctor/scripts/doctor.py check --compact` (via `AGENTS.md`) to auto-heal ephemeral issues, propose 1-click fixes for drifted files, or route product bugs cleanly to `debug` / `fix-ci`. |

---

## License

AI SDLC is available under the [MIT License](LICENSE).
