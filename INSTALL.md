# Install this pack into a product repo

Install from a reviewed, pinned source revision. Procedures stay vendor-neutral; the helper uses Python's standard library and never overwrites an existing file.

## Requirements and operating systems

Installation, pack validation and core helpers use Git and Python 3.9 or later with the standard library. Automated prototype capture additionally uses Python Playwright and a compatible installed browser. Without them, use the [witnessed verification procedure](skills/verify-mockup/SKILL.md) and keep missing observations pending. They run on macOS, Linux, and Windows. Commands in this guide use `python3`; on Windows, use `py -3` (or `python` when it is Python 3.9+), for example `py -3 scripts\install-pack.py C:\src\my-app --preset starter --navigation`. Quote paths that contain spaces. Output is UTF-8 on every platform, including legacy Windows consoles and pipes.

The repository ships a `.gitattributes` that keeps text files on LF line endings, so checkouts with `core.autocrlf=true` keep clean installs and matching digests.

## 1. Inspect and pin the source

Run `python3 scripts/check-pack.py` in this pack. Record its full git commit id; use a clean source checkout for the pilot. A tag is optional: the commit id is the pin until a reviewed tag exists. Do not treat a dirty checkout's HEAD as the revision of its uncommitted contents.

The installer requires Git and enforces a clean checkout rooted at the pack, for both dry run and apply. Unversioned archives, staged edits, modified files, and untracked files are refused. Review and commit the source changes before using the installer; running pack checks does not require a clean checkout.

## 2. Plan an initial install

From this pack, with an existing product directory:

```sh
python3 scripts/install-pack.py <product-repo> --preset starter --navigation --adapter claude
```

[Choose the preset](README.md#choose-a-preset) that fits your project. Add optional `--adapter <client>` (`antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini`, `kiro`; repeatable) to wire non-overwriting client pointers, and optional `--with-hooks` to install non-overwriting thin hook templates (`.githooks/pre-commit` plus matching client hook templates; Git hooks stay opt-in until you run `git config core.hooksPath .githooks`). The installer adds `.agents/cache/` to the product repo's `.gitignore` so local repo-graph caches, local task claims, and generated `.agents/cache/command-center.html` dashboards are never committed.

Use `--navigation` for delegated delivery. Standalone skills work without navigation. The driver checks each assigned profile against the installed inventory with `work_graph.py dispatch --delegate --compact`. When adding navigation, first inspect `--plan-update --navigation` and preserve team rules. Check actual host permissions separately.

The default is a dry run. It checks collisions before copying anything and lists every clashing path. Inspect any existing skill with the same name, including user-level skills in each chosen client. Do not silently replace a team's procedures. To keep skill folders the product repo already has under `.agents/skills/`, add `--skip-existing-skills`: those skills stay the team's, the pack installs the rest, and the inventory records them in `skipped_skills` (avoid skipping skills that bundle helper scripts — `project-memory`, `onboard-codebase`, `pack-doctor`, `command-center`, `ready-to-merge` — unless equivalent helpers remain wired).

Install at the root of the product's Git repository. Project memory and the Git-based checks work from that root, so the installer prints a note when the target is a sub-folder of a larger repository. A monorepo keeps one install at the root and package-level `AGENTS.md` files.

## 3. Apply the inspected plan

Repeat the exact dry-run command with `--apply`. Keep the same `--preset`, `--navigation`, and `--adapter` flags; a command without `--preset` installs the full catalog (the installer prints a note when you omit it).

```sh
python3 scripts/install-pack.py <product-repo> --preset starter --navigation --adapter claude --apply
```

The helper:

- Copies only committed payload files into `.agents/skills/`; it excludes the source catalog README. Ignored local files are never selected, even when Git reports a clean checkout. Tracked secret filenames (such as `.env` and private-key files) and source symlinks are refused before any write. Tracked `.env.example` is allowed; executable asset modes are preserved.
- Copies missing `context/*.md` files and creates `AGENTS.md` only when absent. It always places a reference copy of the full consuming template at `.agents/ai-sdlc/consuming-AGENTS.md` and of each context template under `.agents/ai-sdlc/context/`, so a later merge never depends on this source checkout.
- Preserves existing `AGENTS.md` and context files. It reports a manual merge: add the program-context, skills, and gate rules from `.agents/ai-sdlc/consuming-AGENTS.md` without replacing existing commands or policies. Update preserved context with new headings such as approval evidence; keep the program's real facts.
- With `--navigation`, copies `agents/`, `playbooks/`, and `workflows/`. If one of these folders already exists, pack files are added beside the team's files; only a file with the same path aborts the install (rename it, or install without `--navigation`). An existing skill folder with a pack skill's name also aborts unless you pass `--skip-existing-skills`. Symlinked destination parents are refused.
- With `--adapter claude`, writes `CLAUDE.md` (`@AGENTS.md`) when absent and a small generated stub `SKILL.md` under `.claude/skills/<name>/` for each installed skill. Stubs are plain text, so they work on macOS, Linux, and Windows without symlinks; each one points to `.agents/skills/<name>/SKILL.md`. Existing Claude skills are left untouched for review.
- Adds `.agents/cache/` to `.gitignore` (creating the file if needed) so local caches and the generated dashboard are never committed.
- Records source commit, clean state, preset, the `navigation` selection, installed file paths, SHA-256 digests, preserved paths, and generated adapter files in the format 2 inventory at `.agents/ai-sdlc-install.json`.
- Notes when the product folder is not a Git repository or has uncommitted changes. Commit the install on its own so it is easy to review and revert.
A successful copy is not a completed onboarding. Fill context for the real program, resolve reported merges, and map profiles to the host's actual permissions. Unknown authority or required checks remain blocking. The source pack's [pilot checklist](docs/reference/pilot.md) defines readiness.

When upgrading or preserving an existing `AGENTS.md`, merge the Project memory section from [the consuming template](templates/consuming-AGENTS.md) (installed as `.agents/ai-sdlc/consuming-AGENTS.md`). The memory helper ships with the skill. It requires Git and Python 3.9 or later. Records appear on the first authorized capture in the product repo.

For repositories with separate packages, also merge the Package instructions section and keep existing package-level `AGENTS.md` files.

## 4. Verify the consuming repo

```sh
python3 scripts/check-pack.py --installed <product-repo>
```

Use a Git checkout of the pack with the inventory's pinned commit available locally. The checker derives expected paths from that commit and the recorded selection, then checks inventory completeness, installed file presence and digests, Markdown links, and the structural and portability rules for skills and pack-owned navigation. Unrelated product navigation is outside the inventory. Existing `AGENTS.md` and context may be listed as preserved. Program-owned edits to those files are expected and excluded from digest-drift checks.

Add `--expect-navigation` to assert that profiles, playbooks, and workflows must be present. Format 1 inventories remain readable. Their navigation selection can be inferred if any navigation entries remain, so use this flag when verifying a legacy install originally created with `--navigation`.

Follow [pilot.md](docs/reference/pilot.md) to verify actual client behavior, approval evidence, and program facts. If discovery fails, use the [pointer adapters](adapters/README.md) and merge pointers into existing client files.

### Inspect configuration

After installation, run `python3 .agents/skills/pack-doctor/scripts/doctor.py readiness --scope build --compact` in the product. Use `--scope release` to include decision rights and environments. Review unknowns with the project owner. The command reports configuration and never executes a project check.

## 5. Update an existing install

The expanded starter preset includes UI specifications, architecture, contracts, non-functional requirements, test strategy and planning, regression packs, monitoring and runbooks. After updating, reconcile the definition of done with the refreshed copy under `.agents/ai-sdlc/context/`. Record the [project profile](skills/project-memory/references/artifacts.md) and run `work_graph.py artifacts --compact` before resuming Tier M or L work. Review existing document roles and linkage. Never sign a pre-existing document just to clear a gap.

**Migration for existing teams.** Update the entire project-memory scripts folder together with pack-doctor and command-center. Review the preserved project files against the installed reference copies. Map actual required checks in the definition of done and refresh the [approval and verification evidence](skills/project-memory/references/verification.md) on the exact candidate. Old test runs and review summaries remain history. PR labels alone cannot waive guarded tests.

The initial installer deliberately refuses repeat installs and points to `--plan-update`. Update through a reviewed product-repo diff:

1. Keep the old source revision and `.agents/ai-sdlc-install.json`. Obtain the new reviewed source commit and run its checks.
2. Run `python3 scripts/install-pack.py <product-repo> --plan-update` (add `--json` for machine output) to compare each previously installed file against its recorded digest and classify files as already current, safe to update verbatim, new, removed, or locally modified needing a three-way merge (old source, local copy, new source). Add `--preset <name>` to move to a larger preset, `--navigation` to add navigation, and `--adapter claude` to create or refresh Claude stub skills.
3. Repeat the same command with `--apply`. It copies new files and files still identical to their recorded digest, refreshes generated adapter stubs, and rewrites the inventory with the new source revision. It never overwrites locally modified files, filled context, or an existing `AGENTS.md`; those keep their old digest so later checks still list them for review. Removed pack files are reported and left in place. A skill folder the pack never installed stays the team's: the update lists it and adds no pack files to it.
4. Finish the listed three-way merges by hand, then record each reviewed file with `python3 scripts/install-pack.py <product-repo> --plan-update --accept-local <path> --apply` (repeat `--accept-local` per file). The inventory stores your version's digest, so verification passes, and the file is listed for review again only when the pack changes it later. Merge template additions from `.agents/ai-sdlc/consuming-AGENTS.md` and `.agents/ai-sdlc/context/`; the update names each reference copy that changed upstream. Retain old fields during expand-then-contract migration. Remove a retired skill only after checking references and local modifications.
5. Run `python3 scripts/check-pack.py --installed <product-repo>`, consuming-repo checks, and affected two-client smoke cases. Resolve any failures before committing.
6. Commit the product update and provenance together. A failed update rolls back with that product commit; do not reset unrelated work.
## 6. Remove or roll back

Use the install inventory and product history to identify pack-added files. Revert the reviewed install/update commit when it contains only pack changes. Otherwise remove only unchanged pack-owned files, preserving local edits, program context, specs, and artifacts. Merge out only pack-added instruction/adapter blocks. Do not delete the entire `.agents/skills/` or `context/` directory. No runtime needs undeployment.

Humans use [docs/how-to-use.md](docs/how-to-use.md). Maintainers use root `AGENTS.md` and [CONTRIBUTING.md](CONTRIBUTING.md).
