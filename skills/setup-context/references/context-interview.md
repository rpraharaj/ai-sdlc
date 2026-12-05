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

## 2. Systems of record (`context/systems-of-record.md`)

Show any `EXTRACTED` systems (Git host, CI, local `docs/`) and ask only for missing external tools:
- Work tracker (or `none` / Git issues)
- Design tool, observability/monitoring, identity provider (or `none`)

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
