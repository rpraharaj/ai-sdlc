# Engineering findings · 12 December 2026

[Assessment](assessment.md) · [Roadmap](improvement-roadmap.md) · [Coverage](coverage-matrix.md)

Severity reflects likely consequences for a consuming team. High means a whole workflow or a trust boundary can be affected. Medium means ambiguous or missing guidance can cause rework. Low means documentation upkeep. Effort is a relative estimate for the proposed fix. These are findings about the reviewed working tree. These observations predate the [implementation follow-up](implementation.md).

## F01 · Existing applications can miss read-only onboarding

**High · Reproduced · Medium effort.** In a fresh starter installation with navigation, run the installed `work_graph.py dispatch --compact` and `scan_repo.py scan --compact` on separate copies with blank templates.

| Added files | Scanner | Dispatch |
| --- | --- | --- |
| None | Zero code files | `setup-context` |
| Root `app.py` | One Python file | `onboard-codebase` |
| `pubspec.yaml` and `lib/main.dart` | One Dart file | `setup-context` |
| 401 text files in `a/` and `z/app.py` | One Python file | `setup-context` |

[Bootstrap detection](../../../../skills/project-memory/scripts/work_graph.py) uses a limited marker and suffix list and returns false at 400 inspected files. The [scanner](../../../../skills/onboard-codebase/scripts/scan_repo.py) recognizes more cases. Separately, present but blank templates follow the placeholder path, while the [first-session router](../../../../templates/consuming-AGENTS.md) starts a new idea with discovery. The observed error concerns the recommendation. We observed no automatic overwrite.

**Change and acceptance.** Share a bounded read-only detection policy. Return an explicit uncertain result when a search is truncated. Prefer inspection or an owner question before treating a repository as empty. Align new-project discovery with existing brief and context state. Test all four inputs plus a resumed project. Keep known Python routing and the no-write property.

## F02 · A valid installation can lack the profiles its dispatcher requests

**High · Reproduced file gap · Medium effort.** Install starter without navigation. Installed validation passes and `drive-delivery` exists. The [dispatch contract](../../../../skills/drive-delivery/references/dispatch-contract.md) requests the rules in `agents/<profile>.md`, yet the target has no agents folder. The [payload selector](../../../../scripts/pack_files.py) correctly makes navigation optional. The [router](../../../../templates/consuming-AGENTS.md) also names workflows absent without navigation. Whether a particular host would continue with insufficient context remains untested.

**Change and acceptance.** Before delegation, check for the required local profile or an explicit equivalent approved by the owner. Offer the navigation upgrade when missing. Preserve standalone skills and existing team controls. Test both install modes and a locally preserved profile. A successful installation must remain distinct from readiness for delegated execution.

## F03 · Quick Change gives conflicting review instructions

**Medium · Source comparison · Small effort.** The [product router](../../../../templates/consuming-AGENTS.md) skips a separate review turn for a qualifying edit while preserving human gates. [Deliver slice](../../../../workflows/deliver-slice.md) skips steps 1, 2, 7 and 10, leaving step 8 requiring author and reviewer acceptance of a reviewed revision. [Implement change](../../../../skills/implement-change/SKILL.md) also describes a shortcut and a separate tracked-work preflight. An agent can either stall or assume a missing approval.

**Change and acceptance.** Define the approval path for an independent low-risk edit separately from contracted tracked work. Preserve applicable owner rules. Test a typo, a one-file authorization change, a tracked one-file fix and an edit that expands past three files. Require the same route and decision owner across all three entry points.

## F04 · The Tier M summary understates the required work

**Medium · Reproduced · Small effort.** The [summary table](../../../../workflows/idea-to-production.md) highlights architecture and nonfunctional requirements under L. Detailed steps 9–10 and [applicability](../../../../skills/project-memory/scripts/artifacts.py) require architecture, nonfunctional requirements, test strategy and test plan for M too. A minimal M CLI profile with role-based access produced nine missing build roles including those four. A combined file can satisfy multiple roles.

**Change and acceptance.** Reference the calculated plan from the summary and give one combined-document example. Compare documented examples against S, M, L and changed-scope tests. Avoid forcing additional files where one approved artifact covers several roles.

## F05 · Role cards can lead to unavailable procedures

**Medium · Counted references · Small effort.** With navigation, every preset includes the same role cards. The [coverage matrix](coverage-matrix.md) shows 49 distinct card/skill pairs absent from minimal, 26 from starter and 24 from engineering. For example the [business analyst](../../../../playbooks/business-analyst.md) names process mapping and UAT planning. The missing-skill rule already offers a recovery. The numbers include optional routes.

**Change and acceptance.** Show availability alongside recommendations or link to a preset-aware lookup. Preserve the role cards as human indexes. Test that unavailable procedures identify the smallest compatible preset without silently substituting a different procedure.

## F06 · The direct case sets leave important handoffs unmeasured

**Medium · Coverage observation · Medium effort.** [37 procedures](coverage-matrix.md) lack a direct case in the three inspected files. Examples include architecture, UI specifications, test strategy, test plans and implementation UI verification. Existing Python tests and fixture checks cover parts of those paths. Offline matches cannot establish that a client followed the intended procedure.

**Change and acceptance.** Start with paired positive and refusal cases across design, QA and release. Include missing sources, misleading approvals, inaccessible views and an incorrect passing test. Demonstrate that a deliberately wrong result fails. Keep lexical scores, real model outputs and executable outcomes separate.

## F07 · A fresh clone can lack the final verification records

**Medium · Reproduced with synthetic records · Medium effort.** The [client retest](../../../reference/pilot-results.md) used local records. [Candidate verification](../../../../skills/project-memory/references/verification.md) binds proof to HEAD and contents. Committing final evidence moves HEAD. In the [two-checkout experiment](assessment.md), the clone requested verification until it had four local records. Committing them required verification again. Invalidation worked as intended. The operational gap is how a second verifier obtains trusted evidence without changing the candidate.

**Change and acceptance.** Rehearse the authorized evidence handoff on a second clean clone. Record which artifacts are committed, which are external and how a fresh verifier checks scope, time, authority and revision. A changed candidate and absent report must remain unverified. Keep existing record formats readable.

## F08 · Documentation inventory and dependency claims drift

**Low · Confirmed · Small effort.** Before review, the architecture reported 143 tests and the index 208. The validator ran 274. The original index named six helpers while the skill tree had 14 Python files including imported modules. [Installation requirements](../../../../INSTALL.md) describe standard-library helpers, while [automatic mockup verification](../../../../skills/verify-mockup/scripts/verify.py) optionally imports Playwright and needs a browser.

**Change and acceptance.** This review removed stale counts from the canonical architecture and index and linked the active checks. Clarify the browser dependency and existing witnessed fallback in operator guidance in a follow-up. Check setup both with and without the optional runner. Avoid maintaining test totals in multiple living documents.
