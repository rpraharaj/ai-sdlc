---
name: upgrade-deps
description: >
  Upgrade packages and dependencies or patch CVEs with this repo's package
  manager, obeying registry, stack-boundary, and 7-day age rules, and fix
  breaking changes. Use when upgrading dependencies or patching a CVE.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.1.0"
  stage: "40-build"
---

# Upgrade dependencies

Update dependencies safely using this repository's existing package manager and lockfile, then prove nothing broke. This is not `start-project` (picking an initial stack) and not `refactor-safely` (unrelated structural cleanup).

Do not bypass private registry rules, pinned enterprise versions, or the 7-day minimum package publication age rule without explicit human approval. Do not disable or delete failing tests to make an upgrade look green.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Choose an initial stack for an empty repo | `start-project` |
| Fix a failing CI job without changing dependencies | `fix-ci` |
| Threat-model a code diff beyond package advisories | `security-pass` |
| Undo a broken dependency bump already merged | `revert-change` |

## Required inputs

- Target package(s), advisory/CVE IDs, or upgrade scope (patch / minor / major / security-only)
- `AGENTS.md` check commands and the repository's existing manifest + lockfile
- `context/resources.yaml` (`package_registries`, `stack_boundaries`, `license_exceptions`) when present

If no package manifest exists in the repository, **stop** and say so.

## Human decisions (do not invent)

- Upgrading a **major** version with breaking changes or changing a runtime/framework marked `policy: pinned` in `context/resources.yaml`
- Overriding the **7-day minimum package publication age** rule for an urgent zero-day CVE
- Accepting a license outside `license_policy` or waiving an unresolved critical/high advisory (must follow `context/decision-rights.md`)

## Procedure

Use [project memory](../project-memory/SKILL.md) to check prior dependency decisions or open security issues, and capture the upgrade rationale, advisories resolved, and any waivers under the active work ID.

1. **Read policy and establish baseline:**
   - Read `AGENTS.md` and `context/resources.yaml` (`package_registries`, `stack_boundaries`, `license_exceptions`). Never pull from public registries when `public_allowed: no`. Never bump a `pinned` runtime/framework without human approval.
   - Run the repo's recorded baseline checks (**Test**, **Lint**, **Typecheck**, **Build**) or confirm the latest clean baseline. If the tree is already red before upgrading, stop and route to `debug` first unless the upgrade itself fixes a broken toolchain.
2. **Audit and plan the upgrade set:**
   - Run the ecosystem's read-only outdated and vulnerability audit commands (for example `npm outdated` / `npm audit`, `pip-audit`, `uv`/`poetry`, `govulncheck`, `cargo audit`, `bundle audit`, `composer audit`, `dotnet list package --vulnerable`, `dart pub outdated`, `mix hex.outdated`).
   - Check publication dates for every candidate new version: enforce a **7-day minimum publication age** to avoid fresh supply-chain compromises. If a critical zero-day CVE requires a version published <7 days ago, pause and get explicit human approval before installing.
   - Group upgrades conservatively: security/patch updates first, minor updates next, major updates isolated in their own slice with a review of upstream changelogs/migration notes.
3. **Apply upgrades through the repo's own package manager:**
   - Use the lockfile manager the repo already uses; do not switch package managers or hand-edit lockfiles.
   - Inspect breaking API changes in this repository's callers (`scan_repo.py impact` when installed) and apply the minimal code updates required to stay compatible. Do not mix unrelated feature changes or refactors.
4. **Verify cleanly:**
   - Re-run the vulnerability audit command: confirm **zero new critical or high advisories** (or list any remaining advisory with an explicit human waiver and `review_by` date).
   - Run full recorded checks from `AGENTS.md` (**Install** / lockfile integrity, **Test**, **Lint**, **Typecheck**, **Build**). Capture real exit codes and output.
   - Load `engineering-bar` and verify no secrets, stray cache files, or weakened tests entered the diff.
   - If `docs/wiki/` exists, skip prose churn unless user-facing behavior changed (only update `sources[].path` if a file moved).

## Output

- Path: updated manifest(s), lockfile(s), minimal compatibility fixes, and upgrade report
- Template: [references/upgrade-report.md](references/upgrade-report.md)

## Quality bar

- [ ] `package_registries`, `stack_boundaries`, and `license_policy` in `context/resources.yaml` were respected
- [ ] Every bumped package satisfied the 7-day minimum publication age rule (or recorded explicit human approval for an urgent CVE)
- [ ] Lockfile was regenerated with the repo's own package manager and vulnerability audit output is recorded
- [ ] Recorded `AGENTS.md` checks passed after the upgrade with real command output
- [ ] No failing test was deleted or weakened to mask a breaking dependency change

## Done

Fill [references/upgrade-report.md](references/upgrade-report.md). Do not commit or push unless asked. Next: `review-change` / `ready-to-merge`.
