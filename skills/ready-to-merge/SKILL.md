---
name: ready-to-merge
description: >
  Verify if a change or release candidate is ready to merge: run checks,
  secret scan, acceptance guard, engineering bar, and needed specialist
  passes. Use when asked ready to merge, ship check, or are we done.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.11.0"
  stage: "50-verify"
---

# Ready to merge

Gate the **current change**. Do not add features. Do not declare ready without this session’s command output.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Still implementing | `implement-change` |
| Review comments only | `review-change` |
| Cut a release | `cut-release` after this is Ready |

## Required inputs

- A non-empty diff
- `AGENTS.md` commands
- `context/definition-of-done.md` and `context/decision-rights.md` when installed; identify any missing required check or approval policy before a verdict
- For release verification, an explicit base revision (previous release or a named first-release baseline), candidate revision, and target environment

If the diff is empty, **stop**.

## Human decisions (do not invent)

- Waivers (must be explicit)
- Commit / open PR (only if they asked)

## Procedure

Consult [artifact flow](../project-memory/references/artifacts.md). Inspect the actual output and trace each Must ID to an executed case. Record the current walkthrough and regression evidence. Treat a comment, an unrelated passing command or an empty suite as missing proof. Confirm proposed protocols, commands and targets against the repository.

Refresh [project memory](../project-memory/SKILL.md) for the target and base before verifying. Use current CI runs and recorded test attempts as evidence for their exact scope. Keep any unlinked changes, conflicting decisions, or stale results visible in the report. Save findings and proposed records through the permitted evidence home.

1. Identify the target and base. For local work, include staged, unstaged, and untracked changes. For a clean feature branch without an explicit range, use its merge-base with the intended merge target.
   - For a release, resolve the provided base and candidate to full commit IDs. Require the base to be an ancestor of the candidate and inspect `git diff BASE CANDIDATE --` with those IDs. Stop for an unresolved, unrelated, or empty range. This applies when the candidate is already on the default branch or has a new ID after a squash merge.
   - Run checks from a clean checkout at the candidate. If the current workspace is dirty or at another commit, use a separate clean checkout or ask the owner to prepare one. Leave the current workspace intact. Reconfirm the candidate and clean state before recording the result.
2. Inventory required checks from root and applicable nested `AGENTS.md` files and the program's definition of done. Include required checks for the affected packages and any applicable repository-wide checks. Use current package scripts or CI, when available, to check stated commands and working directories. Flag an unresolved command conflict and mark the required check `unknown`.
   - Run format, lint, typecheck, focused tests, Test, and any required build or other check from the directory each check expects. Record each as `pass`, `fail`, `not applicable`, `unknown`, or `not run`, with the command and working directory together, exit status, output, and target revision. Give a reason for `not applicable`. Reject **vacuously true** passes (0 executed tests, empty filter match, conditional `describe.skip` hiding required integration suites, or `work_graph.py coverage` reporting behavioral Must IDs proved only by `static_only_tests` source-text greps).
   - Required checks that are `unknown`, `not run`, or `fail` block Ready unless a human authorized in `context/decision-rights.md` explicitly waives that check for this revision. Return unverified if there is no evidence from executable checks.
3. Secret scan via `engineering-bar`. Any match is not ready. Also check the diff for leftover unresolved `AI:` / `AI!` inline instruction comments; any remaining directive marker is not ready until resolved or removed.
   - If the repository has guarded acceptance/QA tests (or `Guarded acceptance tests:` in `AGENTS.md`), run `python3 .agents/skills/ready-to-merge/scripts/acceptance_guard.py check --base <BASE>` (require 0 violations unless waived per `context/decision-rights.md`) and `acceptance_guard.py pending-summary` to surface any remaining pending tests for the slice.
   - Triage every remaining coverage, test, or verification gap with the four-way vocabulary: **fix now** (resolve before Ready), **defer** (tag `@deferred` with target slice and owner sign-off), **withdraw** (retire as `withdrawn`; ID never reused), or **accept** (explicit revision-bound human waiver per `context/decision-rights.md`).
   - **Governance preflight** (repeat after recording evidence if initially incomplete) run `python3 .agents/skills/pack-doctor/scripts/doctor.py closeout --compact` (it already runs `work_graph.py validate`, `work_graph.py coverage`, memory, and wiki drift checks in one pass — only invoke `work_graph.py validate` / `work_graph.py analyze --compact` / `work_graph.py coverage --compact` separately if `doctor.py` is absent or to drill into a failure). Check `project-memory` for `open_severe_bugs` (`S1`/`S2`) and `open_blockers` tied to this work/release; unresolved `S1`/`S2` bugs, blockers, doc-validator errors, unsynced `x-sdlc-updates`, or slice/release IDs in `must_uncovered` / `must_untested` block Ready unless waived or recorded out of scope. If `stale_sources` flags a `docs/wiki/**` page for a behavioral or `BR-*` change, auto-sync it via `project-wiki` (or log a `project-memory` follow-up on emergency P0 hotfixes).
4. Walk `engineering-bar` on the diff and run **Goal-Backward Verification**: confirm every declared `must_have` (`truths`, required `artifacts`, and `key_links` wiring in the import graph) is satisfied and no unfinished stubs (`NotImplementedError`, `TODO: implement`, placeholder throws) remain outside explicit `shortcut:` comments. If `onboard-codebase` is installed, run `scan_repo.py impact` on changed modules (or review `baseline-evaluation.md`) and flag any modified God Node, unexpected new cross-boundary import, or edit to a certified entity in `context/glossary.md` without matching spec/test coverage. For a major milestone or release candidate, also run a brief cold-eye check from the tracked `README.md` / CLI / UI as a first-time user to catch broken setup commands or onboarding blind spots.
5. Acceptance: read the shaped slice, named task, and applicable Must requirements. Link each acceptance check to its evidence. Missing acceptance is unverified; use `n/a` only for an explicitly explained non-behavioral change. Verify required human approvals and waivers using the evidence convention in `context/decision-rights.md`. A label such as `accepted` is insufficient. For a release range, trace included changes to their review and acceptance evidence, using PR or merge records to map squash commits. Run checks on the actual candidate and refresh any approval the policy binds to that candidate. Release go/no-go follows this verification. If the diff changes after verification, rerun affected checks and obtain any affected approval again.
6. Dispatch when the diff introduces genuine risk in that area — load sibling `../NAME/SKILL.md` (for a trivial low-risk edit such as a copy fix or minor non-boundary tweak, apply the matching `engineering-bar` section inline instead of loading extra skill files):

| Diff signal | Run |
| --- | --- |
| Auth/authz, untrusted input parsing, uploads, HTML/SQL/URLs, secrets, PII | `security-pass` |
| Query/RPC in a loop, pagination, hot path, large import | `performance` guard |
| Network I/O, queue, job, webhook, retry, timeout, feature flag | `production-pass` |
| Containers, reverse proxy, or deploy config (`Dockerfile*`, `compose*.yml`, `docker-compose*.yml`, `deploy/**`, `nginx*`) | `production-pass` + `security-pass` |
| Schema, migration, protobuf, OpenAPI, event shape | `data-change` (check plan; do not start a new migration unless asked) |
| Interactive UI components, routes, layout/CSS, views, client state | `verify-ui` |

Silent skips are **not ready**. If a matching sibling skill is not installed in the active preset (for example under `minimal`), never silently ignore the risk: follow `AGENTS.md` to offer widening the preset, or explicitly apply the matching `engineering-bar` checks, note the missing specialist skill under `Not checked / risks`, and require human confirmation before marking high-risk diffs Ready.

### Anti-rationalization guard

| Excuse to reject | Required discipline |
| --- | --- |
| *"All tasks are marked done, so it must be wired."* | Run Goal-Backward Verification (`truths`, `artifacts`, `key_links`, no stubs). |
| *"CI passed earlier on a previous commit."* | Re-run required checks against the exact candidate revision. |
| *"Lint/typecheck isn't listed, so I'll mark it pass."* | Unknown or unrun required checks are `unknown`/`not run` and block Ready. |
| *"Only comments or a helper changed."* | Any post-verification diff invalidates prior evidence; re-run affected checks. |
| *"E2E tests passed in dev/bypass auth mode or default-tenant fixture."* | Does not prove production auth/config behavior; exercise real auth modes (including null/disabled optional providers) and a non-default tenant. |

When handing the final candidate to another checkout, follow [candidate verification](../project-memory/references/verification.md). Compare `work_graph.py evidence --expect <digest> --compact` against the trusted report. A mismatch leaves the handoff pending.

**Run this per slice, not only at release.** Every delivered slice gets its own verdict before the next slice starts. A document that claims a release or slice is "ready" (for example `docs/release/release-readiness.md`) is only valid when it links this skill's verdict for the same revision; otherwise treat the claim as unverified.

## Output

- Path: reply for a local check. For a release, save the report in the existing PR, CI, or QA evidence home outside the candidate commit and return its link or path. If the verifier lacks write access there, hand off the report for the owner to save before go/no-go.
- Template: [references/rtm-template.md](references/rtm-template.md)
- Release summary (when the owner wants a standing go/no-go page such as `docs/release/release-readiness.md`): [references/release-readiness-template.md](references/release-readiness-template.md)

## Quality bar

- [ ] Ready only if every required check and dispatch passed or has a revision-bound human waiver, secrets are clean, the bar has no unwaived fails, acceptance is evidenced or explicitly not applicable, and required approvals are current
- [ ] Command output from this session
- [ ] Unknown or unrun required checks cannot silently pass; target revision and base are recorded
- [ ] For a release, verification ran against the exact candidate, the target environment is recorded, and the Ready report is available for go/no-go

## Done

State the verdict clearly in plain English (for routine local checks in chat, give a crisp 4–6 line summary: verdict, exact checks run with pass/fail counts, any blocking items, and `Not checked / risks`; output the full structured `references/rtm-template.md` audit table for releases, PR/CI evidence files, Tier L, or when asked). Use the [candidate verification procedure](../project-memory/references/verification.md) to record checks and the scoped verifier verdict, then confirm clean closeout. A test alone cannot establish Ready. Refresh `.agents/cache/command-center.html` via `command-center` only at release candidates or when the user asks for the dashboard. For local work, next is `commit` then `open-pr` if asked. For a release candidate, pass the evidence to `release-train` for regression and human go/no-go.
