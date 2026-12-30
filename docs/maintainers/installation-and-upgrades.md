# Installation and upgrades

[Maintainer handbook](README.md) · [Operator commands](../../INSTALL.md)

## Two repositories and three kinds of files

The installer reads a clean source revision. It resolves the separate target, plans the selected files and checks collisions. A dry run reports intended writes. Applying performs the copy and records provenance. The product owns its subsequent decisions and application history.

| Source | Product destination | Ownership after installation |
| --- | --- | --- |
| [Source instructions](../../AGENTS.md) and this documentation tree | None | Maintainers only |
| [Product router](../../templates/consuming-AGENTS.md) | Root `AGENTS.md` if absent, plus `.agents/ai-sdlc/consuming-AGENTS.md` | Team owns the root. Reference copy follows the pack |
| [Context](../../context/README.md) | Top-level Markdown and YAML in `context/`, with reference copies except the README under `.agents/ai-sdlc/context/` | Team owns context. Compare the reference copies on upgrade |
| [Skills](../../skills/README.md) | Selected skill folders under `.agents/skills/`, including their references, assets and modules | Pack files tracked by digest. Respect local edits and team-owned folders |
| Agents, playbooks and workflows | Same names at product root with navigation | All profiles and playbooks, filtered workflows. Check [minimum presets](../../playbooks/README.md) and use `dispatch --delegate` before assigning work |
| [Adapters](../../adapters/README.md) and optional hooks | Client pointers and optional hook examples | Inspect existing settings and activation separately. Pointer generation does not enable execution |
| [Index starter](../../templates/docs-index.md) | No automatic copy by the payload selector | [Setup guidance](../../skills/setup-context/references/docs-index-template.md) ships inside the skill. The product builds its own catalog |
| Product work | Code, tests, specifications, records, local cache | Created during delivery. The installer cannot infer owners, policies or product approvals |

## Walk the implementation

1. [Source checks and plan](../../scripts/install-pack.py) select tracked paths from a clean commit. An uncommitted documentation edit also makes this checkout ineligible as an install source. Review changes separately or use a clean pinned checkout. A ZIP has no Git provenance.
2. [Payload policy](../../scripts/pack_files.py) resolves the preset and optional navigation. Omitting the preset selects full. The adoption guide explicitly requests starter. The policy selects whole skill folders, so a stray file beside a skill can ship. Keep source explanations in this documentation tree.
3. The installer preserves existing team rules and context. For a name collision inspect the plan. Keeping an existing skill with `--skip-existing-skills` keeps that folder as a unit. Resolve navigation collisions explicitly. Copying the root toolbox instructions into an app would route its requests back to adoption.
4. On apply, inspect the generated ignore rules, adapter settings and `.agents/ai-sdlc-install.json`. The inventory identifies the source commit, selected paths and file hashes. Compare preserved files with the reference copies and merge only agreed sections. A successful file check cannot prove that the active client loaded the instructions.
5. [Installed validation](../../scripts/check-pack.py) checks the source structure and the target inventory and content. Add `--expect-navigation` when navigation is required. Check actual skill discovery, profile isolation and stop behavior using the [pilot](../reference/pilot.md).

## Predict an update before applying it

Read the old inventory, current product bytes and proposed upstream bytes together. Run the update plan first. If the team changed a file and upstream changed it too, inspect the differences and merge deliberately. Record a reviewed local variant through the documented acceptance flow. A preserved root rule can still need new routing instructions.

| Situation | What to check |
| --- | --- |
| Preset expands | New folders, existing team skills, new workflow dependencies and client pointers |
| Reference context changes | Review the copied upstream template against the team's certified facts. Keep actual decisions with the team |
| Product file differs from both versions | Keep local work, inspect the plan and revalidate the resulting file. Accepting local bytes records ownership of a decision |
| Source changes only under `docs/` | Installed content should be unchanged. A newly pinned source commit can change inventory provenance |
| Interrupted update or removal | Inspect the diff and inventory before retrying. Restore the reviewed installation change from product history and preserve unrelated work |

See the [installer regression suite](../../scripts/test-check-pack.py) for collisions, accepted edits, line endings, symlinks and upgrade cases. The [review](reviews/2026-12/assessment.md) reports separate source-isolation tests.
