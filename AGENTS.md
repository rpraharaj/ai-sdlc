# AGENTS.md — AI SDLC Source Toolbox (NOT a product repository)

This repository is the **source toolbox** of the portable AI SDLC pack. It helps people set up and run AI-assisted delivery in a **separate target product repository** (new or existing).

## STOP — Check the user's intent first

Before editing any file, determine which of these two things the user wants:

### Case A — The user wants to start a new app/project OR work on an existing product repo *(most users)*

- **NEVER write product code, create product PRDs/designs, or fill `context/` templates inside THIS `ai-sdlc` repository.** If the user starts asking to build their app here, politely explain: *"You've opened the `ai-sdlc` toolbox folder itself — let's keep this clean and set up your own separate project folder so nothing gets mixed up."*
- **Ask one simple question** if the target folder is not clear yet: *"Are we starting a brand-new project (what folder name should I create, e.g. `../my-app`), or adding AI SDLC to an existing project folder (what's its path)?"*
- **Any OS:** the installer and helpers need Git and Python 3.9+ and run on macOS, Linux, and Windows. On Windows, use `py -3` (or `python`) wherever these instructions say `python3`.
- **Handle ZIP downloads cleanly:** `scripts/install-pack.py` requires a clean Git checkout. If this `ai-sdlc` folder has no `.git` directory (the user downloaded a ZIP), explain in one plain sentence and clone a clean copy into a temporary or sibling folder (never inside the target product repo) before running the installer.
- **Install into the target repo (never nested inside `ai-sdlc`):**
  1. For a brand-new project, create the separate target directory (e.g. `../my-app`) and run `git init` there.
  2. Follow `README.md` → *Instructions for AI agents (adopting AI SDLC)*: run `python3 scripts/install-pack.py "<target_repo>" --preset starter --navigation --adapter <client>` (dry-run → 2-sentence plain-English confirmation → `--apply`). This installs `.agents/skills/`, `context/` (including `resources.yaml`), navigation (`agents/`, `playbooks/`, `workflows/`), and `templates/consuming-AGENTS.md` (NEVER copy this root `AGENTS.md`!).
  3. If `<target_repo>/AGENTS.md` already exists, `install-pack.py` preserves it untouched — immediately offer to safely append/merge the AI SDLC sections from `<target_repo>/.agents/ai-sdlc/consuming-AGENTS.md` (the installed copy of `templates/consuming-AGENTS.md`) into `<target_repo>/AGENTS.md` without altering existing team rules.
  4. Verify with `python3 scripts/check-pack.py --installed "<target_repo>" --expect-navigation` and tell the user clearly: *"Everything is set up in `<target_repo>`. Open `<target_repo>` in your coding tool so all your code, docs, and context live there — leave `ai-sdlc` untouched."*

### Case B — The user explicitly wants to modify the `ai-sdlc` framework itself *(pack maintainers)*

Follow the maintainer rules below:

## Do

- Edit `docs/` when the operating model changes. Keep one home per fact.
- Edit `skills/<name>/` using `docs/reference/skill-standard.md`. Frontmatter: spec fields only (no `/<skill>` slash triggers in descriptions).
- Edit durable artifact templates (`skills/*/references/*-template.md`, `context/*.md`, `templates/docs-index.md`) using `docs/reference/document-standard.md` (OKF v0.3 frontmatter).
- Edit repo-graph, work-graph, or project-memory helpers using `docs/reference/graphs-and-memory.md`.
- Edit `agents/`, `playbooks/`, `workflows/` using the matching standard under `docs/reference/`.
- Stay vendor-neutral. See `docs/reference/portability.md`.
- After edits, run `python3 scripts/check-pack.py`.

## Do not

- Do not add vendor-only frontmatter, vendor tool names, or orchestration DSLs to `skills/`, `context/`, `templates/`, `agents/`, `playbooks/`, or `workflows/`.
- Do not invent SLOs, users, or a live program’s systems of record in templates.
- Do not commit secrets.
- Do not put procedure steps in `adapters/`. Pointers only.

## Commands

- **Install:** n/a for this repo. Consuming repos follow `INSTALL.md`.
- **Run:** n/a
- **Test:** `python3 scripts/check-pack.py`
- **Lint / Typecheck / Build:** none

## Layout

- `context/` — templates for a consuming program’s always-on facts
- `skills/` — full standalone catalog (program + core engineering)
- `agents/` — nine permission profiles + optional personas
- `playbooks/` — one page per role
- `workflows/` — Markdown sequences with human gates
- `templates/consuming-AGENTS.md` — starter `AGENTS.md` for a product repo (with natural-conversation router and selective context pointers)
- `templates/docs-index.md` — starter `docs/index.md` knowledge catalog
- `adapters/` — client pointers to `AGENTS.md` and `.agents/skills/` (8 clients)
- `evals/` — fixtures + static cases (`scripts/check-evals.py`)
- `docs/` — PRD, architecture, design, reference
- `scripts/pack_files.py` — shared install-preset and file manifest
- `scripts/check-pack.py` — pack validator (includes static evals and unit/regression tests for `check-pack`, `project-memory`, `scan_repo`, `work_graph`, `acceptance_guard`, `doctor`, `command-center`, `check_mockups`, `gate-selftest`, `delivery-loop`, `delivery-gates`, `records-loop`, `tier-l`, `crm-pilot-enhancements`, `hindsight-enhancements`, and `pack-hardening`)
- `scripts/install-pack.py` — non-overwriting initial installer (`--preset`, `--adapter`, `--with-hooks`, `--navigation`, `--skip-existing-skills`, `--plan-update`, `--accept-local`); dry run unless `--apply`
- `scripts/run-live-evals.py` — opt-in stdlib live behavioral & skill-trigger benchmark harness (`evals/live/`) with zero-CDN HTML report viewer
- `docs/reference/pilot.md` — consuming-program pilot evidence and exit criteria
