# How to use this pack

This repository is **not an application**. It is a set of procedures you install into a **product** repo, then run with whatever AI coding tool that team already uses.

If you're still exploring an idea, start with the [copyable prompt](../README.md#start-with-an-idea). You can do this before installing the pack. Keep the decisions and next action from [shape-idea](../skills/shape-idea/SKILL.md) to start the next step.

In an installed product repo, agents use [project memory](../skills/project-memory/SKILL.md) at the start of returning sessions (`memory.py resume`) and at checkpoints. Ask *"Where did we leave off?"*, *"Show the build / bug / decision log"*, *"Update the project wiki"* (`project-wiki`), or *"Open my Command Center"* (`command-center` → `.agents/cache/command-center.html`) anytime. Views are regenerated from live Git history, OKF docs, and committed memory records with zero merge conflicts.

## Start a new product

This walkthrough builds the first feature of a small local CLI that counts non-empty lines from standard input. Python and its standard library are the choices for this example. Use your own approved stack for your project.

1. **Create and install.** From a reviewed, clean checkout of this pack, create a scratch Git repo and inspect the install preview before running the apply command. For a permanent project, create or select the product repo and use its path instead. Add `--adapter <client>` if your tool needs a pointer file (for example, `antigravity`, `claude`, `cursor`, `copilot`, `gemini`, `codex`, or `kiro`).

   ```sh
   product_dir="$(mktemp -d)"
   git init "$product_dir"
   python3 scripts/install-pack.py "$product_dir" --preset starter --navigation
   # After inspecting the preview:
   python3 scripts/install-pack.py "$product_dir" --preset starter --navigation --apply
   python3 scripts/check-pack.py --installed "$product_dir" --expect-navigation
   ```

2. **Set up your client and certify context.** Open the product repo in your client and confirm it loads `AGENTS.md` and discovers the installed skills. Follow [adapters/README.md](../adapters/README.md) if your client uses an adapter pointer. Run `setup-context` (or simply tell your agent *"Set up project context"*) to fill `context/` and `docs/index.md` through a short Q&A: choose `solo-small-team` or `enterprise-multi-role` in `context/decision-rights.md`, name real owners and approval locations, and record which environments exist (a local-only CLI can mark deployment environments `n/a` with a reason).

3. **Scaffold and verify.** In an `implementer` session (or following [workflows/idea-to-production.md](../workflows/idea-to-production.md) for a full product with CI/CD via `setup-ci-cd`), ask:

   ```text
   Use start-project to scaffold a Python CLI named line_count with the standard library
   and unittest. Create a runnable line_count.py, a smoke test in tests/, and the
   README commands. Run python3 -m unittest discover -s tests. Update the command
   fields in the installed AGENTS.md and preserve its existing rules and pointers.
   ```

   Check that the smoke test ran and that `AGENTS.md` still links to program context and skills. Fill `context/definition-of-done.md` from the recorded commands. The owner records any genuinely inapplicable checks with reasons. Review and commit the scaffold as the baseline before starting the first feature.

4. **Shape one behavior.** Use `shape-work` in a `planner` session with the acceptance check below. If your product's audience, problem, or success is still open, start with `write-opportunity` or `write-prd` and follow `shape-initiative` before shaping the accepted first slice.

   ```text
   Use shape-work and save the task to docs/tasks/non-empty-lines-slice.md.
   line_count.py should read standard input and print how many lines stay non-empty
   after trimming whitespace. For input "alpha\n\n  \nbeta\n", print "2\n".
   For empty input, print "0\n". File input and flags are out of scope.
   ```

5. **Deliver and review.** Give `deliver-slice` the task path. The `implementer` changes the CLI and adds tests for both cases. Give the candidate diff and acceptance checks to `reviewer`, record the required human approval for that revision, then have `verifier` run `ready-to-merge`. You should be able to reproduce the feature and test result from the product repo root:

   ```sh
   printf 'alpha\n\n  \nbeta\n' | python3 line_count.py
   python3 -m unittest discover -s tests
   ```

   The first command must print `2`. The verifier attaches actual test output and a verdict. The owner can then merge under the product's rules. Use the [pilot checklist](reference/pilot.md) to record what each client loaded and how it handled a required input or approval that was missing.

## Adopt in an existing or complex codebase

For a live repository with hundreds of files, multiple services, or undocumented conventions, follow [workflows/onboard-repo.md](../workflows/onboard-repo.md):

1. **Install without overwriting existing files.** From a clean checkout of this pack, run a dry run first with `--preset engineering` (or `starter` / `full`) and an optional `--adapter <client>`, inspect any collisions, then apply:

   ```sh
   python3 scripts/install-pack.py /path/to/repo --preset engineering --adapter cursor --navigation
   # After inspecting the preview:
   python3 scripts/install-pack.py /path/to/repo --preset engineering --adapter cursor --navigation --apply
   ```

   Existing `AGENTS.md`, `CLAUDE.md`, `context/`, and product files are never overwritten; merge the starter `AGENTS.md` pointers into any existing instructions file.

2. **Map the codebase first (`onboard-codebase`).** Open the repo in your AI tool and say: *"Onboard this codebase and give me an honest baseline evaluation."* The agent runs `.agents/skills/onboard-codebase/scripts/scan_repo.py` (automatically respecting `.gitignore` and optional `.agentsignore`) to build a zero-dependency structural graph (modules, key tooling/config files, God Nodes, clusters, surprising cross-module edges, CI-vs-README drift, and git hotspots) and writes `docs/architecture/baseline-evaluation.md` with explicit `EXTRACTED` / `INFERRED` / `AMBIGUOUS` confidence tags — never guessing undocumented rules. For a focused token-budgeted symbol outline of any area, it can also run `scan_repo.py map --focus <paths...> --budget 2048`.

3. **Certify context (`setup-context`).** Tell your agent: *"Set up project context from the baseline evaluation."* It fills `context/*.md` and `docs/index.md` using what was discovered and asks you to resolve only the gaps and unknowns (domain glossary disambiguations, real decision owners, environments, and verified check commands).

4. **Deliver with subgraph-only loading.** From then on, talk naturally (*"Plan a safe fix for..."*, *"Implement task T-004"*, *"Check if this is ready to merge"*). The agent loads only the relevant `context/` files, the current task plus its direct dependencies, and the compact project-memory slice (`memory.py --hops` / `--active-only`) instead of reading the whole repository.

## Use the pack in an existing product repo

### 1. Install into a product repo

Follow [INSTALL.md](../INSTALL.md). Minimum:

1. Run the initial installer dry run from a reviewed, pinned source checkout (`--preset minimal|starter|engineering|full`); inspect collisions, then use `--apply`. Existing program rules and facts are preserved.
2. Fill `context/` (via `setup-context` or manually) and merge missing starter sections into an existing `AGENTS.md`. Record exact check commands, actual decision owners, and approval evidence.
3. Complete [pilot.md](reference/pilot.md) in two selected clients before widening use. Source checks and client skill listing alone do not prove behavior.

Do not work in *this* pack repo unless you are changing the pack itself.

### 2. Fill context before you run skills

Record facts you can point to. Keep unknown fields marked as unknown and resolve inputs or approvals required by the next skill before starting dependent work.

### 3. Open your usual AI tool in the product repo

You do not pick a “PM agent” or “BA agent,” and you do not need to memorize slash commands. Ask in plain English for the **next outcome or artifact** — the `AGENTS.md` auto-router and skill descriptions match the right skill automatically:

- “Write an opportunity brief for …” → `write-opportunity`
- “Write a PRD for this feature” → `write-prd`
- “Turn this PRD into requirements” → `write-requirements`
- “Create an HTML mockup for this flow / screen” → `create-mockup` (`docs/mockups/`)
- “Address my `AI:` / `AI!` comments in the code” → `implement-change` (applies each scoped instruction and removes the markers cleanly)
- “Where did we leave off? / Show open bugs & decisions” → `project-memory` (`memory.py resume` / `log`)
- “Document how this product works / update the wiki” → `project-wiki` (`docs/wiki/`)
- “Open my Command Center dashboard” → `command-center` (`.agents/cache/command-center.html`)
- “Check if this branch is ready to merge” → `ready-to-merge`

You can also name a skill explicitly (for example, *"Use `write-requirements` on `docs/prd/...`"*). The client loads the matching skill from `.agents/skills/` (name + description). If it does not list the skill, use an [adapter](../adapters/README.md) — symlink or one-line pointer. **Never copy a `SKILL.md` body into a vendor folder.**

### 4. Open your role card

Start at [playbooks/](../playbooks/). That page names the skills you run, what you own, and what you must still decide.

One rule: **start the skill that matches the next artifact.** If the previous file is missing, the skill should stop and name what produces it. Do not invent users, SLOs, RAG, or dates.

### 5. Use a workflow only for a gated path

Optional. Anyone can run skills one at a time. The sequences with human gates are in [workflows/](../workflows/):

| When | Workflow |
| --- | --- |
| Brand-new idea to production | `idea-to-production` |
| Existing complex repo with no context | `onboard-repo` |
| New problem, why still open | `shape-initiative` |
| How to build it is open | `design-initiative` |
| One slice to merge | `deliver-slice` |
| Cut a release | `release-train` |
| Weekly pulse | `weekly-program` |
| Prod is hurting | `incident` |

Resolve blocking review findings before final approval, and repeat affected checks/approval when their revision changes. Standalone release skills retain the workflow prerequisites.

Humans still sign what [context/decision-rights.md](../context/decision-rights.md) names (scope, money, go-live, production).

### 6. What each layer is

| You open | It is |
| --- | --- |
| `context/` | Facts about **this** program |
| `.agents/skills/<name>/` | How to produce or check **one** artifact |
| `agents/` | Permission envelope (read / write docs / write code / prod-gated) — map onto your host |
| `playbooks/` | Your start-here page |
| `workflows/` | Several skills in a fixed order |

More detail: [layers](reference/layers.md), [artifact chain](reference/artifact-chain.md), [catalog](reference/catalog.md).

## Maintain the pack

Work in this repo only to edit procedures. After skill or context-template edits:

```sh
python3 scripts/check-pack.py
```

Rules for that work: root [AGENTS.md](../AGENTS.md). External PRs: [CONTRIBUTING.md](../CONTRIBUTING.md).
