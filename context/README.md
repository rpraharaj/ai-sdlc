# Program context templates

Copy this folder into a **consuming** product repository as `context/`. Fill every file with facts about **that** program — either by hand or through the guided `setup-context` skill. Leave a heading as `n/a` only when it truly does not apply. Do not invent users, SLOs, vendors, or systems.

Each file uses OKF `type: context` frontmatter and is routed selectively by work stage from the consuming repo’s `AGENTS.md` (see `templates/consuming-AGENTS.md`) so sessions load only the context files needed for the current task.

| File | Owner | Fill with |
| --- | --- | --- |
| [glossary.md](glossary.md) | BA + architect | Domain terms as this program uses them, with ontology-lite columns (`Source of truth`, `Not to be confused with`, `Status`) |
| [systems-of-record.md](systems-of-record.md) | PMO + architect | Where truth lives (tracker, git, CI, design, …) |
| [resources.yaml](resources.yaml) | Tech lead + agents | Non-secret pointers and allowed modes for connected MCPs, CLIs, datastores, contracts, design systems, observability/flags, sibling repos, and reference artifacts (agent-maintained after human confirmation) |
| [definition-of-done.md](definition-of-done.md) | Eng + QA + DevOps | Story / release / hotfix done — commands, not slogans |
| [decision-rights.md](decision-rights.md) | Program manager | Governance mode (`solo-small-team` or `enterprise-multi-role`), who decides what, and what AI may draft vs a human must sign |
| [environments.md](environments.md) | DevOps | Dev / test / stage / prod and who may promote |

Skills stop if a required file here is missing. They do not invent the contents.
