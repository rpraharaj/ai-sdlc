---
name: pack-doctor
description: >
  Diagnose and repair AI SDLC pack, context, work-graph, memory, cache, or
  close-out issues automatically. Use when a pack helper fails, a loop caps
  out, context drifts, or a slice closes out. Do not bypass gates.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.4.0"
  stage: "70-govern"
---

# Pack doctor

Diagnose why an AI SDLC workflow, helper, or repository setup failed, apply strictly safe Tier 0 ephemeral repairs, and guide or route recovery cleanly. Not a product debugger and never a way to bypass human gates.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Known product code or test failure in application logic | `debug` |
| Failing CI pipeline job on product code | `fix-ci` |
| Live production outage or customer impact | `incident-triage` |
| Git merge or rebase conflict to resolve hunk by hunk | `resolve-conflicts` |
| Brand-new or existing repo simply hasn't been onboarded yet | `onboard-codebase` then `setup-context` |

## Required inputs

- Current repository checkout and the failing command, error excerpt, or stuck workflow step (if any)
- Access to `.agents/skills/pack-doctor/scripts/doctor.py` (read-only for diagnosis)

## Human decisions (do not invent)

- Never silently edit git-tracked files (`AGENTS.md`, `context/*.md`, `.gitignore`, `docs/**`, `.agents/knowledge/records/*.json`, or product code) — propose Tier 1 repairs and wait for a clear yes/no.
- Never auto-resolve git conflicts, remove or waive guarded acceptance tests (`acceptance_guard.py`), clear severe bugs without a verified fix, or invent missing human approvals/waivers (`context/decision-rights.md`).
- Never delete corrupted memory records; quarantine them into `.agents/knowledge/quarantine/` only after human confirmation.

## Procedure

Inspect the [artifact inventory](../project-memory/references/artifacts.md) before closeout. Name the first incomplete prerequisite and the owner skill. Check release roles only for a release candidate.

Open `references/recovery-playbook.md` when `doctor.py` reports a non-`ok` status or when all checks pass on an unknown failure.

1. **Enforce max-1 doctor pass per failure.** Never let a failing `pack-doctor` invocation trigger another `pack-doctor` invocation. If one pass cannot isolate or resolve the issue, stop and present a crisp plain-English escalation card to the human.
2. **Run deterministic read-only checks first (<1s).** In `explore` or the active session, run:
   - `python3 .agents/skills/pack-doctor/scripts/doctor.py check --compact`
   - Or, when triggered by a specific error excerpt: `python3 .agents/skills/pack-doctor/scripts/doctor.py triage --error "<excerpt>" --compact`
3. **Apply Tier 0 silent auto-heal (ephemeral/untracked state only).** If `tier0` findings exist (corrupt `.agents/cache/*.json`, missing `.agents/knowledge/records/` directory, or untracked dangling adapter symlinks whose target exists in `.agents/skills/`):
   - Preview with `python3 .agents/skills/pack-doctor/scripts/doctor.py heal --compact` and apply with `python3 .agents/skills/pack-doctor/scripts/doctor.py heal --apply --compact`.
   - Re-run `doctor.py check --compact`. If healthy and no other error remains, resume the interrupted task seamlessly with a one-line footnote stating what was auto-repaired.
4. **Handle Tier 1 findings (1-click guided recovery for tracked files).** Explain the root cause in two plain-English sentences, show the exact minimal fix from `references/recovery-playbook.md`, and ask one clear yes/no question before editing any git-tracked file (in `planner` for docs/context/AGENTS or `implementer` for build/toolchain config).
5. **Enforce Tier 2 hard stops.** For git conflicts, secret files in the working tree, unresolved S1/S2 severe bugs, tampered guarded acceptance tests, or missing approvals, stop immediately, show the exact evidence, and route to the specialist skill (`resolve-conflicts`, `debug`, `fix-ci`, `incident-triage`) or named human owner.
6. **Run the 4-point Forensic Snapshot for "unknown unknowns".** If `doctor.py check` returns `status: "ok"` yet the agent is still stuck or hit a loop limit, gather the read-only snapshot defined in `references/recovery-playbook.md` (recent git mutations, active project-memory slice, failing stderr + runtime versions, and `scan_repo.py impact --compact`), classify whether it is an environment/state problem or a product bug, and route accordingly.
7. Use `doctor.py readiness --scope build|release --compact` to locate facts needed for the current activity. Stop on `HELPER_UNAVAILABLE` until validation works. In `doctor.py check`, the scanner also catches `HELPER_VERSION_MISMATCH` (when an older installed helper rejects newer flags — upgrade via `install-pack.py --plan-update`, never quarantine memory), structural living-context drift (`CONTEXT_ENV_DRIFT`, `CONTEXT_SYSTEMS_DRIFT`, `CONTEXT_DOD_DRIFT` across root and nested package `AGENTS.md` files), `UNREGISTERED_THIRD_PARTY_SKILL` (unmanifested `.agents/skills/*` not recorded under `third_party_skills:` in `context/resources.yaml`), Tier 2 `THIRD_PARTY_SKILL_REMOTE_EXEC` (unapproved remote binary downloaders/shell-exec scripts in third-party skills), `DOCS_PUBLIC_IP_DETECTED` (live public IPv4 addresses in tracked docs/context), and `APPROVAL_LOG_BLOATED` notes (>25 rows in `context/decision-rights.md`). **Slice close-out (`closeout`).** At the end of each delivered slice (or when `deliver-slice` / `idea-to-production` reach their close-out step), run `python3 .agents/skills/pack-doctor/scripts/doctor.py closeout [--strict] --compact`. It exits 1 with `needs_closeout` and one item per missing piece of bookkeeping: `TASKS_INVALID` (work graph errors such as `done` without evidence), `MUST_NOT_TRACED` / `MUST_NOT_TESTED` (from `work_graph.py coverage`), `MEMORY_STALE` (3+ commits since the last project-memory record; `--commits N` changes the window), `NO_READY_EVIDENCE` (missing current [candidate verification](../project-memory/references/verification.md)), `WIKI_NOT_SYNCED`, `AGENTS_UNKNOWN_CMD`, `CONTEXT_TEMPLATE_PLACEHOLDERS`, and `EVALUATION_LOG_STALE`. Advisory notes `SPEC_STATUS_DRIFT` (all tasks done while requirements remain draft), `TRACE_WARNINGS` (two-way coverage mismatches), `REVIEW_LOOP_LIMIT` (2+ consecutive `changes_requested` review rounds on a task), `DECISION_SPEC_DRIFT`, `SEVERE_CLOSURE_UNLABELLED`, and `CONTEXT_ENV_DRIFT` / `CONTEXT_SYSTEMS_DRIFT` / `CONTEXT_DOD_DRIFT` become blocking items under `--strict` or `x-sdlc-strict: true` (while `MEMORY_WORK_ID_BLOATED` and `CHANGELOG_STALE` surface as advisory closeout notes). Once `context/definition-of-done.md` sets a `- **Delivery tier:**`, closeout also reports `PRD_AC_NOT_COVERED` and `COVERAGE_CATEGORY_GAPS`; Tier L closes out as if `--strict` were always passed, while Tier S softens pure bookkeeping nudges (`MEMORY_STALE`, `WIKI_NOT_SYNCED`) into notes while keeping all engineering gates (`TASKS_INVALID`, `MUST_NOT_TESTED`, `NO_READY_EVIDENCE`, `AGENTS_UNKNOWN_CMD`) strictly blocking. `doctor.py check` adds the note `TIER_NOT_SET` when two or more PRDs exist without a tier. In `doctor.py check`, `context/resources.yaml` accepts `not configured` for deferred sections/fields and flags expired `license_exceptions` (`review_by < today`) as `LICENSE_EXCEPTION_EXPIRED`. Each item names its fix; work through them and re-run until it prints `clean`. Closeout is read-only.
8. **Prevent recurrence.** After recovering from a repo-specific gotcha (for example, a required local runtime step or env setup), record a `kind: "lesson"` entry via `project-memory` when authorized so future sessions avoid the same trap.

## Output

- Compact diagnosis summary (status, tier, root cause, action taken or needed) following the recovery tiers and escalation format in `references/recovery-playbook.md`
- No permanent artifact file is required unless the human approves a Tier 1 repair to a tracked file or authorizes a `project-memory` lesson record

## Quality bar

- [ ] `doctor.py check --compact` (or `triage`) ran before guessing or proposing fixes
- [ ] Silent Tier 0 auto-heals touched strictly untracked/ephemeral state (zero unconfirmed edits to git-tracked files)
- [ ] No human gate, approval, waiver, secret check, or guarded acceptance test was bypassed
- [ ] At most one doctor pass ran for this failure (no recursive doctor loops)
- [ ] Product code bugs, CI failures, merge conflicts, and live outages were routed to `debug`, `fix-ci`, `resolve-conflicts`, or `incident-triage`

## Done

1. State what was found (by tier) and any Tier 0 ephemeral repair applied (1 line)
2. Give either the plain-English yes/no Tier 1 proposal, the Tier 2 stop/decision needed, or confirmation that the interrupted task can resume
3. Name the next skill (resume the interrupted skill, or hand off to `debug`, `fix-ci`, `resolve-conflicts`, `setup-context`, or `incident-triage`)
