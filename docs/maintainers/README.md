# AI SDLC maintainer handbook

**Source toolbox only.** These pages explain how AI SDLC works. They are excluded from product installs. For an application, start with [installation](../../INSTALL.md) and use the instructions in that application's root.

## How one request becomes a change

A user describes a problem. The coding client reads the product rules and finds a procedure. The procedure may ask for a decision, write a document, change code or verify evidence. Local helpers read the resulting files to determine what is missing. The next session can reconstruct progress from those files. People remain responsible for approving scope, reviewing behavior and authorizing a release.

[Explore the lifecycle offline](explorer.html) · [Open the architecture diagrams](../architecture/operating-system.md) · [Read the engineering assessment](reviews/2026-12/assessment.md)

| If you want to understand… | Read |
| --- | --- |
| Where the framework ends and an application begins | [System architecture](../architecture/operating-system.md) |
| Which files are installed, preserved or updated | [Installation and upgrades](installation-and-upgrades.md) |
| Why two requests can take different paths | [Decision and routing model](decision-and-routing-model.md) |
| A new app from idea to owner sign-off, plus common variations | [Execution lifecycle](execution-lifecycle.md) |
| Which code, instructions and permissions support each step | [Component map](component-map.md) |
| How approvals, test evidence and recovery work | [Verification and recovery](verification-and-recovery.md) |
| How to change the pack without breaking consumers | [Maintenance guide](maintenance-guide.md) |

## December 2026 review

[Implementation follow-up](reviews/2026-12/implementation.md) covers changes made after the baseline and the remaining rollout checks.

Start with the [evidence and limitations](reviews/2026-12/assessment.md), then inspect the [component coverage matrix](reviews/2026-12/coverage-matrix.md), [findings](reviews/2026-12/findings.md) and [improvement roadmap](reviews/2026-12/improvement-roadmap.md). These are dated observations and recommendations. The current procedures live in the linked source files.

In this handbook, **source** means the toolbox checkout. **Product** means a separate repository with its own instructions, decisions and code. **Candidate** means the particular revision and contents evaluated. Paths in scenario descriptions are relative to the product. Repository links open the corresponding source definition.
