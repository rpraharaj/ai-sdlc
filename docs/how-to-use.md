# How to use this pack

This repository is **not an application**. It is a set of procedures you install into a **product** repo, then run with whatever AI coding tool that team already uses.

If you're still exploring an idea, start with the [copyable prompt](../README.md#start-with-an-idea). You can do this before installing the pack. Keep the decisions and next action from [shape-idea](../skills/shape-idea/SKILL.md) to start the next step.

In an installed product repo, agents use [project memory](../skills/project-memory/SKILL.md) at the start of work and at checkpoints. To inspect it yourself, ask “Show the decisions and tests for this change” and provide a task ID or file path. The view is regenerated from the current checkout. The agent should surface unlinked changes and evidence for older revisions.

## Start a new product

This walkthrough builds the first feature of a small local CLI that counts non-empty lines from standard input. Python and its standard library are the choices for this example. Use your own approved stack for your project.

1. **Create and install.** From a reviewed, clean checkout of this pack, create a scratch Git repo and inspect the install preview before running the apply command. For a permanent project, create or select the product repo and use its path instead.

   ```sh
   product_dir="$(mktemp -d)"
   git init "$product_dir"
   python3 scripts/install-pack.py "$product_dir" --navigation
   # After inspecting the preview:
   python3 scripts/install-pack.py "$product_dir" --navigation --apply
   python3 scripts/check-pack.py --installed "$product_dir" --expect-navigation
   ```

2. **Set up your client and owners.** Open the product repo in your client and confirm it loads `AGENTS.md` and can find `start-project`. Follow the [Claude Code setup](../adapters/claude/README.md) if using Claude Code. Put the real scope owner, reviewer or approval policy, and approval location in `context/decision-rights.md`. A solo owner can hold several roles where project policy permits. Arrange a separate reviewer wherever the policy requires one and leave the gate pending until that review is recorded. Record which environments exist and who can act in them. A local-only CLI can mark deployment environments `n/a` with a reason.

3. **Scaffold and verify.** In an `implementer` session, ask:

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

## Use the pack in an existing product repo

### 1. Install into a product repo

Follow [INSTALL.md](../INSTALL.md). Minimum:

1. Run the initial installer dry run from a reviewed, pinned source checkout; inspect collisions, then use `--apply`. Existing program rules and facts are preserved.
2. Fill `context/` for that program and merge missing starter sections into an existing `AGENTS.md`. Record exact check commands, actual decision owners, and approval evidence.
3. Complete [pilot.md](reference/pilot.md) in two selected clients before widening use. Source checks and client skill listing alone do not prove behavior.

Do not work in *this* pack repo unless you are changing the pack itself.

### 2. Fill context before you run skills

Record facts you can point to. Keep unknown fields marked as unknown and resolve inputs or approvals required by the next skill before starting dependent work.

### 3. Open your usual AI tool in the product repo

You do not pick a “PM agent” or “BA agent.” You ask for the **next artifact**:

- “Write an opportunity brief for …”
- `/write-prd`
- `/write-requirements`
- `/ready-to-merge`

The client should load the matching skill from `.agents/skills/` (name + description). If it does not list the skill, use an [adapter](../adapters/README.md) — symlink or one-line pointer. **Never copy a `SKILL.md` body into a vendor folder.**

### 4. Open your role card

Start at [playbooks/](../playbooks/). That page names the skills you run, what you own, and what you must still decide.

One rule: **start the skill that matches the next artifact.** If the previous file is missing, the skill should stop and name what produces it. Do not invent users, SLOs, RAG, or dates.

### 5. Use a workflow only for a gated path

Optional. Anyone can run skills one at a time. The sequences with human gates are in [workflows/](../workflows/):

| When | Workflow |
| --- | --- |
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
