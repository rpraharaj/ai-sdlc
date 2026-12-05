# Context setup & certification checklist

Use this during `setup-context`. Only ask the user for items that could not be `EXTRACTED` from the repository.

## 1. Governance mode & decision rights (`context/decision-rights.md`)

Recommend one mode based on team size and let the user choose:

| Mode | Best for | How approvals work | Safety gates preserved |
| --- | --- | --- | --- |
| `solo-small-team` | Solo builder or 2–5 person startup | Owner holds multiple roles; explicit human confirmation in chat, PR, or commit message counts as revision-bound approval | No secrets, no skipped failing tests, no unattended prod deploy or billing changes |
| `enterprise-multi-role` | Multi-team or regulated program | Separate named signers per role; recorded in the named approval home with exact revision and evidence link | All formal role gates + waivers |

Questions (ask only what is still missing):
- Which governance mode fits this project, and who is the named owner / signer(s)?
- Where should approval records live (e.g. PR reviews, `context/decision-rights.md`, or an existing decision log)?

## 2. Systems of record & connected resources (`context/systems-of-record.md`, `context/resources.yaml`)

Show any `EXTRACTED` systems (Git host, CI, local `docs/`, DB/API schemas, `docker-compose`, design tokens, `.mcp.json` server names, detected runtime/framework versions, and non-secret private package registry URLs) plus any MCP servers or CLIs already connected in the host session. Present a **short plain-English recommendation** (never raw YAML, never asking all sections upfront):

- Recommend saving detected non-secret pointers into `context/resources.yaml` with safe defaults (`mode: read-only`, `prod_rule: human-only`, `license_policy: open-source-first`).
- If existing enterprise versions (e.g. Java 17, Angular 17) or private registries (`.npmrc`, `pip.conf`) were detected, recommend locking them in `stack_boundaries` (`policy: pinned`) and `package_registries` (`public_allowed: no` if internal-only) so agents never pull blindly from public registries or bump major versions.
- Ask **one** concise question:
  > *"Want me to save these detected tools, runtime/framework boundaries, and registries in `context/resources.yaml`? Should we stick to open-source / cost-efficient packages by default (or allow licensed tools when needed), and are there any other connected MCPs, dev datastores, sibling repos, design systems, or external docs I should note?"*
- Ask only for missing external systems in `systems-of-record.md` (work tracker, design tool, observability, identity — or `none`).
- Never ask the user to hand-edit `context/resources.yaml`; update it yourself following `references/resources-guide.md`, strip any accidentally pasted credentials, and run `doctor.py check --compact`. Leave unused sections as `[]` for just-in-time capture later.

## 3. Environments & definition of done (`context/environments.md`, `context/definition-of-done.md`)

Show any `EXTRACTED` commands and IaC/deploy configs, then confirm:
- Which environments exist (`dev`, `test`, `stage`, `prod`, or `n/a` for a local CLI/library) and who may deploy to production?
- Which check commands are required for a slice to be Done (and which are `n/a` with reason)?

## 4. Certified domain ontology (`context/glossary.md`)

Present any `INFERRED` or `AMBIGUOUS` terms found in code/schemas and ask the owner to confirm or correct:
- Canonical term & meaning here
- Source of truth (file, table, schema, or service)
- "Not to be confused with" (critical distinctions such as gross vs net, user vs account)
- Mark confirmed rows `certified (owner, YYYY-MM-DD)` and leave unconfirmed rows `draft`.
