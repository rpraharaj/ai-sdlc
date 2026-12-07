---
name: sunset-feature
description: >
  Plan phased deprecation, code removal, and wiki archival when sunsetting
  or decommissioning a legacy feature, endpoint, flag, or module. Use when
  sunsetting, deprecating, or removing a feature. Never delete guarded tests
  unapproved.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "60-release"
---

# Sunset feature

Retire an existing feature, route, flag, or module **cleanly and safely** across code, contracts, data, tests, and living docs. This is not `lean-review` (identifying unnecessary code in a fresh diff) and not `revert-change` (undoing a recent broken commit).

Do not delete stored columns/tables or breaking public contracts in the same change as stopping writers (`data-change` expand-then-contract still applies). Do not remove guarded acceptance tests without an explicit human waiver.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Undo a recently merged broken change | `revert-change` |
| Schema or API contract contraction only | `data-change` |
| Trim over-engineered code without changing behavior | `lean-review` / `refactor-safely` |
| Modify an existing feature rather than removing it | `shape-work` -> `implement-change` |

## Required inputs

- Named feature, route, flag, capability, or module to retire
- `AGENTS.md`, `context/decision-rights.md`, and `context/environments.md` (when present)
- Evidence of deprecation approval and replacement path (or explicit owner confirmation that there is no replacement)

If the target is not named or the owner has not confirmed deprecation vs immediate removal, **stop** and ask.

## Human decisions (do not invent)

- Sunset date, deprecation notice window, and replacement path (`Replaced by: ...` or `none`)
- Approving removal of public APIs, stored data, or guarded acceptance tests (`acceptance_guard.py` requires an explicit human waiver)
- Retiring requirement IDs (`withdrawn` in specs; retired IDs are never reused)

## Procedure

Use [project memory](../project-memory/SKILL.md) to recover decisions, active bugs, and references for the feature, and record the sunset plan and retirement revision under the active work ID.

1. **Inventory full blast radius before deleting anything:**
   - Run `scan_repo.py impact <paths>` (when installed) and search callers, routes, navigation entries, feature flags, background jobs, scheduled tasks, configs, docs, and `context/resources.yaml` (`related_repos`, `apis_and_contracts`).
   - Check telemetry/usage evidence if an observability tool is listed in `context/resources.yaml`; if active usage is `unknown`, state `unknown` explicitly so the owner decides whether to deprecate behind a flag/warning first.
2. **Separate safe phases (never break active readers in one jump):**
   - **Phase 1 — Deprecate / Darken:** add deprecation warnings/headers or turn off the feature flag, verify zero active callers/traffic, and document the sunset date and replacement path.
   - **Phase 2 — Remove code & surfaces:** remove dead UI routes/nav, handlers, flag branches, background jobs, dead configs, and unused dependencies. Keep stored schema/event contraction in its own separate `data-change` slice after readers stop reading.
   - **Phase 3 — Retire specs, tests & wiki cleanly:** mark retired requirements `withdrawn` (never reuse their IDs), obtain explicit human approval/waiver before removing guarded acceptance tests (`acceptance_guard.py --waived-by`), and update `docs/wiki/capabilities/<slug>.md` + `docs/wiki/capabilities/_index.md` to `Deprecated (sunset: YYYY-MM-DD)` -> `Archived` with a mandatory **"Replaced by"** pointer (`project-wiki`).
3. **Write the sunset plan** from [references/sunset-plan.md](references/sunset-plan.md) and confirm the phase scope and waivers with the human owner before editing product code.
4. **Execute the approved phase** (in `implementer` profile when editing code) and prove with recorded `AGENTS.md` checks (**Test**, **Lint**, **Typecheck**, **Build**), `work_graph.py validate`, and `acceptance_guard.py check` (with recorded human waiver if guarded tests were retired).

## Output

- Path: `docs/design/YYYY-MM-DD-sunset-<slug>.md` (or reply for a small internal flag/module cleanup) + removal diff when approved
- Template: [references/sunset-plan.md](references/sunset-plan.md)

## Quality bar

- [ ] All callers, routes, flags, jobs, configs, and sibling repos were inventoried before deletion
- [ ] Active usage/traffic evidence is cited or explicitly marked `unknown`
- [ ] Stored schema/contract contraction is separated from code removal (`data-change`)
- [ ] Retired requirement IDs are marked `withdrawn` (never reused) and guarded test removals carry explicit human approval
- [ ] `docs/wiki/` capability status is updated to `Deprecated` or `Archived` with a "Replaced by" pointer when a wiki exists

## Done

1. Path to the sunset plan (and summary of deleted/updated paths if executed)
2. Remaining contraction or cleanup slices (if phased)
3. Next skill: `implement-change` / `data-change` / `ready-to-merge`
