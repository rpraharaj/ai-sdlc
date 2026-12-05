# Command center guide and CLI reference

Run the helper from the product repository root. Commands below use `dashboard.py` as shorthand for `python3 .agents/skills/command-center/scripts/dashboard.py`. Requires Python 3.10 or later (standard library only, zero external packages).

## Commands

| Command | Purpose |
| --- | --- |
| `dashboard.py build` | Generate a single-file, offline-ready HTML snapshot at `.agents/cache/command-center.html` (gitignored). |
| `dashboard.py build --open` | Generate `.agents/cache/command-center.html` and open it in the default browser. |
| `dashboard.py build --since 30d` | Widen or narrow the Build Log and Git commit window (`24h`, `7d`, `14d`, `30d`, `YYYY-MM-DD`, or `all`). |
| `dashboard.py build --no-docs --output PATH` | Generate a lightweight/executive snapshot without full Markdown document bodies at a chosen path. |
| `dashboard.py serve [--port 0] [--open]` | Run a read-only loopback (`127.0.0.1`) server with a live **Refresh** button (`GET /api/data`) for keeping the dashboard pinned on a second monitor. |

## Views included

1. **Mission Control:** Pack health (`doctor.py`), 7-stage SDLC pipeline (`10 Discover` through `70 Govern`), team sync warnings (`ahead/behind` upstream), uncommitted memory record alerts, latest checkpoints (`next_step`), next ready tasks, 14-day activity sparkline, and active team branches.
2. **Project Wiki:** Persona entry doors (`Product & Business`, `Engineering`, `QA & Support`, `End User`), capability matrix (`Live`, `Beta / Flagged`, `Planned`, `Deprecated`, `Undocumented`, `Stale`), searchable `BR-*` business rules catalog, and offline inline SVG rendering for Mermaid flowcharts inside the document drawer.
2. **Delivery & Tasks:** Kanban board (`Ready`, `In Progress`, `In Review`, `Blocked`, `Done`), interactive SVG dependency DAG, and expandable Requirements & Scenarios Traceability Matrix (`R-*` / `@SC-*`).
3. **Build Log:** Unified reverse-chronological feed fusing project memory events and plain Git commits (`Tracked` vs. `Git-only`), filterable by kind, branch, and text.
4. **Bugs, Issues & Questions:** Severity-filterable (`S1`–`S4`) open/resolved issues and unanswered questions with 1-click **Copy Prompt** actions.
5. **Decisions & Lessons:** Active vs. superseded decisions, branch conflict alerts, and recurring repo lessons with confirmation progress toward `AGENTS.md` promotion.
6. **Quality & Release:** Verified `AGENTS.md` commands & guarded acceptance globs, revision-bound test-run matrix, CI workflows & drift, OKF validation & stale-source alerts, `shortcut:` tech-debt radar, Git release tags & unreleased commits, environments, decision rights, RAID summary, and Print-to-PDF support.
7. **Codebase & Stack:** Language mix, module area dependency SVG map, God Nodes, Git churn hotspots, untested areas, and non-secret `context/resources.yaml` stack boundaries.
8. **Docs Vault:** Built-in formatted Markdown reader drawer for `docs/**`, `context/*.md`, `DESIGN.md`, and `AGENTS.md` (omitted when `--no-docs` is passed).

## Security & hygiene invariants

- **Zero external CDNs:** works offline and inside air-gapped enterprise networks.
- **No secrets or PII:** skips `.env*` and key files, redacts accidental credential patterns with `<REDACTED>`, and renders repository text strictly via safe DOM text nodes (`createElement`/`textContent`).
- **Zero Git merge conflicts:** default output lives in gitignored `.agents/cache/command-center.html`.
