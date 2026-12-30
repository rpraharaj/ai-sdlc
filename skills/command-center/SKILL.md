---
name: command-center
description: >
  Generate and open the interactive Command Center dashboard
  (.agents/cache/command-center.html) visualizing SDLC stages, tasks, bugs,
  decisions, and codebase map. Use when asked for a visual dashboard or
  command center.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.3.0"
  stage: "70-govern"
---

# Command center

Generate a self-contained, offline-ready HTML dashboard that fuses live Git history, project memory, the OKF work graph, the codebase graph, pack diagnostics, and `context/resources.yaml` into one visual command center.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Quick terminal/chat recap only | `project-memory` (`memory.py resume --format markdown`) |
| Weekly executive RAG status paper | `write-status` |
| Deep architecture mapping on a new legacy repo | `onboard-codebase` first, then refresh this dashboard |
| Repair broken pack, context, or memory wiring | `pack-doctor` |

## Required inputs

- A product repository root (Git checkout recommended; works gracefully on new repos too) and Python 3.9 or later.
- Optional existing `docs/`, `context/`, `.agents/knowledge/records/`, and sibling pack helpers (`memory.py`, `work_graph.py`, `scan_repo.py`, `doctor.py`). Missing pieces render honestly as empty or unavailable rather than failing.

## Human decisions (do not invent)

- Never invent metrics, SLOs, coverage numbers, or RAG ratings — render only observed values from repository files, Git, and pack helpers.
- Do not commit `.agents/cache/command-center.html` to Git (generated snapshots cause merge conflicts). Only export outside `.agents/cache/` when the user explicitly requests a shareable snapshot (e.g., for CI artifacts or stakeholder review) and offer `--no-docs` when raw internal specs should stay out of a stakeholder export.

## Procedure

Inspect Context health under Quality & Release for missing guidance, stale sources, memory errors, decision conflicts, unlinked work and unresolved code references. Packet usage applies to the first eligible task only.

Surface each declared prototype with required, generated and verified view counts, review score, owner approval state and the next repair action from the artifact plan.

Use the artifact readiness panel to distinguish approved content from missing roles, incomplete sections, stale sources and deferred work. Confirm the next step with dispatch after refreshing the checkout.

Read the next action, closeout blockers and candidate evidence separately. A completed card or stable document alone cannot establish release readiness. Rebuild after edits.

1. Choose the right execution mode from the user's intent (default to `build` — never leave `serve` blocking your foreground turn):

   | User intent / trigger | Exact command to run | Agent behavior |
   | --- | --- | --- |
   | Onboard/setup or major release milestone (`setup-context`, `onboard-codebase`, `cut-release`) — skip on routine slices unless asked | `python3 .agents/skills/command-center/scripts/dashboard.py build --compact` | Run silently (<1s); mention `.agents/cache/command-center.html` briefly only when relevant or requested. |
   | User says *"open my dashboard"* / *"show command center"* | `python3 .agents/skills/command-center/scripts/dashboard.py build --open` | Generate and launch in local browser (or provide the clickable file path / browser preview if headless). |
   | User wants a live-refresh second-monitor view (*"keep it live"*, *"live dashboard"*) | `python3 .agents/skills/command-center/scripts/dashboard.py serve --port 0 --open` | Start as a **background/daemon** process (`127.0.0.1` loopback only), report the emitted `http://127.0.0.1:<port>/` URL, and tell the user how to stop it. |
   | User wants a shareable executive/stakeholder snapshot | `python3 .agents/skills/command-center/scripts/dashboard.py build --no-docs --output <path>` | Omit internal Markdown bodies, redact any secrets, and never overwrite tracked source files. |

2. Optional window flag: pass `--since 24h|7d|14d|30d|YYYY-MM-DD|all` (defaults to `14d`) to adjust the Build Log and Git commit window.
3. Verify `.agents/cache/` is listed in `.gitignore` so `.agents/cache/command-center.html` is never accidentally committed.
4. Read [references/dashboard-guide.md](references/dashboard-guide.md) when explaining views or troubleshooting missing data.

## Output

- Single-file, zero-CDN, offline-safe HTML dashboard at `.agents/cache/command-center.html` (or `--output PATH`).
- Optional read-only local live-refresh endpoint when `--serve` is requested (`127.0.0.1` only).
- Template / guide: [references/dashboard-guide.md](references/dashboard-guide.md)

## Quality bar

- [ ] Output is written to `.agents/cache/command-center.html` (gitignored) unless the user asked for an explicit `--output` path.
- [ ] No secrets, `.env` values, credentials, or PII appear in the generated HTML payload.
- [ ] All counts, statuses, tasks, bugs, decisions, and codebase metrics come strictly from live repository evidence (nothing invented).
- [ ] Works completely offline with zero external CDN dependencies and safe DOM rendering.

## Done

Give the clickable file path to `.agents/cache/command-center.html` (or the `http://127.0.0.1:<port>/` URL if `--serve` was used) and a 2-line highlight of the top alert or next recommended step shown on the dashboard.
