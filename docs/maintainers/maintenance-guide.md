# Maintaining the framework

[Maintainer handbook](README.md) · [Contributing](../../CONTRIBUTING.md) · [Governance](../reference/governance.md)

## Before making a change

1. Classify the request. Product work belongs in a separate checkout. For pack work, identify a reproducible gap and the source file that owns the behavior.
2. Record the source revision, existing local changes and a baseline result. Preserve unrelated changes. Review both the installed and source paths involved.
3. Follow the links below to the authoritative contract. Add a failing example for behavior changes. A documentation clarification can instead reproduce the ambiguity and verify links and payload isolation.

| Change | Inspect together | Verification focus |
| --- | --- | --- |
| Skill or reference | [Skill standard](../reference/skill-standard.md), metadata version, preset policy, catalog, procedure and referenced output | Trigger ambiguity, missing inputs, stop conditions, alternative routes and missing-skill behavior |
| Artifact or context | [Document standard](../reference/document-standard.md), template, artifact resolver, parser, affected examples and wiki | Accept old and new structures during migration. Verify invalidation and recovery before retiring the old form |
| Memory or graph | [Graph reference](../reference/graphs-and-memory.md), dispatch, validation, doctor and dashboard | Damaged and stale evidence, branch boundaries, budget omissions, claims and candidate identity |
| Agent or workflow | [Agent standard](../reference/agent-standard.md), [workflow standard](../reference/workflow-standard.md), role cards and router | Check every actor can perform its step. Include failure, human stop and retry paths |
| Adapter or update | [Portability](../reference/portability.md), payload policy, installer and inventory validation | Clean and existing products, skipped folders, adapter collisions and upgrade diff |
| Source explanation | Existing authoritative document, handbook links and dated assessment | Keep product examples in fixtures. Check paths and byte-level installation parity |

## Check the change

Run from the toolbox root. Structural checks are useful while editing. The full command is the repository release check.

```sh
python3 scripts/check-pack.py --structure-only
python3 scripts/check-pack.py
```

If the catalog actually changed, review the generated diff after `python3 scripts/check-pack.py --refresh-catalog --structure-only` and repeat the full check. Browser coverage is opt-in through `MOCKUP_BROWSER` with a supported installed channel and Python Playwright. The Command Center loopback test needs permission to bind locally. Keep skipped tests and environment-specific reruns visible.

## Verify source isolation

Use separate temporary Git copies of the reviewed source before and after the change. Never clean a contributor's worktree to run an install. Use [the installation procedure](../../INSTALL.md) in fresh sibling targets for the four presets, toggling navigation. Include a pre-existing team file and one or more adapter variants. Record paths and content digests before dry run, after install and after an update plan. Compare inventory provenance separately. A documentation-only change should have no effect on installed payload paths or bytes.

For a behavior change, verify the smallest supported preset and a full installation, upgrade from a reviewed previous revision and inspect any team-owned changes. Keep the previous source pin and product installation commit available for rollback. Rehearse a supervised [pilot](../reference/pilot.md) before claiming host enforcement or production suitability.

## Keep this handbook useful

Update the architecture when boundaries change. Update the walkthrough when a handoff changes. Keep rules, examples and generated catalogs in their established homes. Add a dated review when repeating an assessment. The explorer and coverage matrix describe the indicated snapshot. Recheck their links, counts, keyboard operation and narrow layout when updating them. Never publish real program data, raw client logs, credentials or personal paths here.
