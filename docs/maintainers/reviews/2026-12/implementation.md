# Implementation follow-up · December 2026

[Baseline](assessment.md) · [Original findings](findings.md) · [Handbook](../../README.md)

These changes apply to the working tree. Already installed products retain their pinned version. Review the upgrade plan, confirm local overrides, merge the applicable product instructions and validate the installation before relying on the new behavior.

| Finding | Change | Verification and remaining limit |
| --- | --- | --- |
| F01 | The scanner and dispatcher share a read-only [bootstrap probe](../../../reference/graphs-and-memory.md). Missing or truncated scans require inspection | Ignored files, a blank installation, an existing brief, Dart, a manifest, Python after 401 text files and scan limits have focused checks. Unknown languages can still require human inspection |
| F02 | [Delivery driver](../../../../skills/drive-delivery/SKILL.md) checks worker profiles with `dispatch --delegate` | Profile removal, edits, reviewed local variants, mixed workers and navigation upgrades are exercised. Plain dispatch remains advisory. The host enforces actual access |
| F03 | [Quick Change](../../../../skills/implement-change/SKILL.md) governs independent edits before the full workflow | Tracked tasks, protected areas, required reviews and expansion past three files take the full path. The choice is instruction-driven |
| F04 | [Tier guidance](../../../../workflows/idea-to-production.md) names applicable design and QA roles and supports combined documents | Resolver tests distinguish S, M and L, including release-only needs |
| F05 | Every role card links to [generated availability](../../../../playbooks/README.md) | Catalog synchronization checks minimum preset membership. Check actual product folders after skipped skills or overrides |
| F06 | Direct case inventory now covers all 85 skills across static, trigger and behavioral files | The additional cases include 37 two-choice handoffs and 11 focused decisions. Offline scorer tests reject incorrect answers. No new live client results are claimed |
| F07 | The [candidate handoff](../../../../skills/project-memory/references/verification.md) compares the committed revision, contents, tasks, environments and record set through a digest | A synthetic clone verifies matching evidence and rejects missing, additional, failed or stale evidence. Real authority, transfer, retention and access must be verified in the consuming team's approved evidence home |
| F08 | [Installation guidance](../../../../INSTALL.md) distinguishes the optional browser runner from core dependencies | Browser-free installations can use the witnessed procedure. Without verified evidence, UI approval remains pending |

## What changed for an application

On a fresh installation, a blank project starts with discovery. An existing application starts with read-only onboarding. Uncertain results require inspection before setup. A user asking for a small independent change can still take the short route. A driver assigning work needs verified profiles, including when a single session performs the work.

For an existing product, use the [update procedure](../../../../INSTALL.md#5-update-an-existing-install) from a clean reviewed revision. Preview the differences, including navigation if delegated delivery is intended. After applying the reviewed plan, compare the installed `.agents/ai-sdlc/consuming-AGENTS.md` with the product's own `AGENTS.md`. Merge the routing and delegation rules while retaining team requirements. Resolve local edits and validate before using the driver. An old driver or local override can still invoke plain dispatch.

## Verification in disposable repositories

The browser-enabled pack validator passed 87 static cases and 283 tests in 18 suites. After adding a .NET regression and strengthening scoring controls during that run, the final scanner and context suites passed separately with 11 and 20 tests respectively. Static and structure checks passed again.

The installer test inputs were clean temporary snapshots of the working files immediately before and after the functional changes. The original Git history and all actual product repositories were left alone.

| Preset | Without navigation | With navigation | Files updated in place, respectively |
| --- | --- | --- | --- |
| Minimal | Generic | Codex | 8 and 20 |
| Starter | Antigravity | Claude | 10 and 22 |
| Engineering | Copilot | Cursor | 10 and 22 |
| Full | Gemini | Kiro | 10 and 22 |

- Each initial dry run and update preview left product contents unchanged. All eight new installations and all eight applied upgrades passed installed validation. Each upgrade replaced only the expected managed files and refreshed the inventory. The file paths stayed the same. No source handbook, explorer or review file appeared in a product.
- One full installation began with existing rules, glossary and Python code. A separate starter upgrade included locally changed rules, glossary and an edited implementation skill. The updater retained all three edits and reported the skill for manual merge.
- With navigation, all four fresh blank installations were able to assign discovery. Without navigation, three stopped at a missing shaper and the existing application stopped at a missing exploration profile. Standalone recommendations remained available.
- The [offline explorer](../../explorer.html) loaded all 85 details and 220 local link destinations. Search, filters, keyboard selection, reset and eight viewport widths from 320 through 1,440 pixels passed without network requests.

### First-session timing

Each number is the median of three end-to-end local `dispatch --compact` invocations, including Python startup, on a starter install with navigation. File counts are the probe's own counts, including eligible installation files. These figures describe this machine under test load. They are unsuitable as service targets.

| Product contents | Previous recommendation | Updated recommendation | Files inspected now | Previous / updated time |
| --- | --- | --- | ---: | ---: |
| Blank | Setup | Discovery | 3 | 192 / 314 ms |
| 401 text files before Python in another directory | Setup | Read-only onboarding | 405 | 179 / 352 ms |
| 5,001 text files before Python in another directory | Setup | Stop for inspection | 5,000 | 189 / 479 ms |

The extra scanner process adds time at bootstrap. The result for a truncated search now explicitly carries uncertainty. File contents were unchanged after each run. The probe also recognizes Dart, package manifests and standalone .NET project and solution files. It cannot prove absence of code under excluded folders or in an unknown language.

### Evaluation and remaining decisions

The offline runs covered 18 / 19 / 6 cases in minimal, 29 / 44 / 6 in starter, 32 / 46 / 6 in engineering and 32 / 62 / 6 in full, in trigger, behavioral and continuity order. The full inventory has direct references to 46 skills in static cases, 30 in triggers and 49 in behavioral cases, covering 85 distinct skills after removing overlaps. Each of the 48 new behavioral cases accepted its expected example and rejected the opposite choice using the same explanation. These checks validate fixtures and grading rules. They cannot judge the reasoning of a real coding client.

A clean Python environment without Playwright passed the synthetic manual-verification workflow. The browser-enabled suite exercises automated capture separately. Neither path constitutes approval of any product's UI.

**Before rollout**, evaluate the new prompts with an authorized client and inspect its explanations. For a real release handoff, agree on an evidence home and access rules with the release owner. Rehearse a second checkout with the same revision, an independently obtained digest, an authorized record set and a deliberately changed candidate. Record the verifier, scope, environment, time and outcome in that approved location. A match still requires owner sign-off. No external evidence was published or client service invoked during this review.
