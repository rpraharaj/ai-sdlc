# Install this pack into a product repo

Install from a reviewed, pinned source revision. Procedures stay vendor-neutral; the helper uses Python's standard library and never overwrites an existing file.

## 1. Inspect and pin the source

Run `python3 scripts/check-pack.py` in this pack. Record its full git commit id; use a clean source checkout for the pilot. A tag is optional: the commit id is the pin until a reviewed tag exists. Do not treat a dirty checkout's HEAD as the revision of its uncommitted contents.

The installer requires Git and enforces a clean checkout rooted at the pack, for both dry run and apply. Unversioned archives, staged edits, modified files, and untracked files are refused. Review and commit the source changes before using the installer; running pack checks does not require a clean checkout.

## 2. Plan an initial install

From this pack, with an existing product directory:

```sh
python3 scripts/install-pack.py <product-repo> --preset starter --navigation --adapter claude
```

Choose a `--preset`: `minimal` (21 essential skills + living wiki, visual command center, safety gates, and all 6 helpers; smallest per-turn prompt footprint), `starter` (32 idea-to-production, design-system, data-model, wiki, dashboard, and brownfield onboarding skills), `engineering` (49 core engineering + onboarding + release skills), or `full` (all 76 skills; default when `--preset` is omitted). Add optional `--adapter <client>` (`antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini`, `kiro`; repeatable) to wire non-overwriting client pointers. Add `.agents/cache/` to the product repo's `.gitignore` so local repo-graph caches and generated `.agents/cache/command-center.html` dashboards are never committed.

The default is a dry run. It checks collisions before copying anything. Inspect any existing skill with the same name, including user-level skills in each chosen client. Do not silently replace a team's procedures.

## 3. Apply the inspected plan

```sh
python3 scripts/install-pack.py <product-repo> --navigation --apply
```

The helper:

- Copies only committed payload files into `.agents/skills/`; it excludes the source catalog README. Ignored local files are never selected, even when Git reports a clean checkout. Tracked secret filenames (such as `.env` and private-key files) and source symlinks are refused before any write. Tracked `.env.example` is allowed; executable asset modes are preserved.
- Copies missing `context/*.md` files and creates `AGENTS.md` only when absent.
- Preserves existing `AGENTS.md` and context files. It reports a manual merge: add the program-context, skills, and gate rules from `templates/consuming-AGENTS.md` without replacing existing commands or policies. Update preserved context with new headings such as approval evidence; keep the program's real facts.
- With `--navigation`, copies `agents/`, `playbooks/`, and `workflows/`. Any collision in these directories or a skill directory aborts the initial install. Symlinked destination parents are refused.
- Records source commit, clean state, the `navigation` selection, installed file paths, SHA-256 digests, and preserved paths in the format 2 inventory at `.agents/ai-sdlc-install.json`.

A successful copy is not a completed onboarding. Fill context for the real program, resolve reported merges, and map profiles to the host's actual permissions. Unknown authority or required checks remain blocking. The source pack's [pilot checklist](docs/reference/pilot.md) defines readiness.

When upgrading or preserving an existing `AGENTS.md`, merge the Project memory section from [the consuming template](templates/consuming-AGENTS.md). The memory helper ships with the skill. It requires Git and Python 3.10 or later. Records appear on the first authorized capture in the product repo.

For repositories with separate packages, also merge the Package instructions section and keep existing package-level `AGENTS.md` files.

## 4. Verify the consuming repo

```sh
python3 scripts/check-pack.py --installed <product-repo>
```

Use a Git checkout of the pack with the inventory's pinned commit available locally. The checker derives expected paths from that commit and the recorded selection, then checks inventory completeness, installed file presence and digests, Markdown links, and the structural and portability rules for skills and pack-owned navigation. Unrelated product navigation is outside the inventory. Existing `AGENTS.md` and context may be listed as preserved. Program-owned edits to those files are expected and excluded from digest-drift checks.

Add `--expect-navigation` to assert that profiles, playbooks, and workflows must be present. Format 1 inventories remain readable. Their navigation selection can be inferred if any navigation entries remain, so use this flag when verifying a legacy install originally created with `--navigation`.

Follow [pilot.md](docs/reference/pilot.md) to verify actual client behavior, approval evidence, and program facts. If discovery fails, use the [pointer adapters](adapters/README.md) and merge pointers into existing client files.

## 5. Update an existing install

The initial installer deliberately refuses repeat installs. Update through a reviewed product-repo diff:

1. Keep the old source revision and `.agents/ai-sdlc-install.json`. Obtain the new reviewed source commit and run its checks.
2. Run `python3 scripts/install-pack.py <product-repo> --plan-update` (add `--json` for machine output) to compare each previously installed file against its recorded digest and classify files as already current, safe to update verbatim, new, removed, or locally modified needing a three-way merge (old source, local copy, new source). Do not overwrite locally modified files; preserve filled context and existing `AGENTS.md`.
3. Stage new files and merge template additions. Retain old fields during expand-then-contract migration. Remove a retired skill only after checking references and local modifications.
4. Review the merged content, then set the proposed inventory's `format` to `2` and `navigation` to `true` or `false` for the selected payload. Record the new clean source revision, all selected paths and current digests, and any preserved program-owned paths. Distinguish local merges from verbatim source copies in the update review. Run source checks with `--installed` against the proposed inventory, consuming-repo checks, and affected two-client smoke cases. Resolve any failures before committing the update.
5. Commit the product update and provenance together. A failed update rolls back with that product commit; do not reset unrelated work.

## 6. Remove or roll back

Use the install inventory and product history to identify pack-added files. Revert the reviewed install/update commit when it contains only pack changes. Otherwise remove only unchanged pack-owned files, preserving local edits, program context, specs, and artifacts. Merge out only pack-added instruction/adapter blocks. Do not delete the entire `.agents/skills/` or `context/` directory. No runtime needs undeployment.

Humans use [docs/how-to-use.md](docs/how-to-use.md). Maintainers use root `AGENTS.md` and [CONTRIBUTING.md](CONTRIBUTING.md).
