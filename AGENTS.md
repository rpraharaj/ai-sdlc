# AGENTS.md

This repository is the **source** of a portable AI SDLC pack.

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
- `scripts/check-pack.py` — pack validator (includes static evals and unit/regression suites for `check-pack`, `project-memory`, `scan_repo`, `work_graph`, and `acceptance_guard`)
- `scripts/install-pack.py` — non-overwriting initial installer (`--preset`, `--adapter`, `--navigation`, `--plan-update`); dry run unless `--apply`
- `docs/reference/pilot.md` — consuming-program pilot evidence and exit criteria
