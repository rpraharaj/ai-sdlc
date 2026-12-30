# Verification and recovery

[Maintainer handbook](README.md) · [Candidate verification contract](../../skills/project-memory/references/verification.md) · [Graph and memory reference](../reference/graphs-and-memory.md)

## Four different claims

| Claim | Evidence | What still needs judgment |
| --- | --- | --- |
| The owner approved this specification | Linked approval home and stable document with signer, date, evidence and matching digest | Identity, consent and authority |
| This task is complete | Task state, acceptance links, implementation and completion evidence | Whether scope and actual behavior agree |
| This candidate is verified | Current revision and content fingerprint, required case results, scoped verdict after those results, clean closeout | Whether the right tests ran and the reviewer was independent |
| This release is authorized | Current candidate and environment, executed regression, rollback and explicit owner decision | Whether to deploy now and who is permitted to act |

The [delivery module](../../skills/project-memory/scripts/delivery.py) checks record consistency. A digest establishes content identity. It cannot authenticate the person supplying it. A human decision must have a real source.

## Where enforcement lives

| Control | Mechanism | Boundary |
| --- | --- | --- |
| Product separation | Installer target checks and explicit payload selection | The agent must still choose the correct root for later writes |
| Discovery and right-sized execution | Client reads the router and skill descriptions | Natural-language selection and judgment vary by client |
| Actor permissions | Profile instructions plus actual host permissions | Markdown cannot sandbox tools. A writable host does not authorize a release |
| Prerequisites | Artifact resolver, document parsing, stale links and dispatch | Check fields and substantive sections. Humans assess proposed content and unresolved ambiguity |
| Task ownership | Local claim lock, owner checks and reconciliation | Linked worktrees share the Git common directory when available. Independent clones need separate coordination |
| Test integrity | [Acceptance guard](../../skills/ready-to-merge/scripts/acceptance_guard.py), coverage, mapped results and negative cases | Inspect guarded patterns, skipped tests, assertions and changed expectations. Matching IDs alone prove little |
| UI quality | Static suite checks, optional browser or witnessed verification, independent review and implementation comparison | Automated observations sample declared states. Humans assess task success, accessibility and design |
| Retry limits | Dispatch counts consecutive adverse reviews. Delivery instructions also cap failed fixes | Inspect actual attempts. Never assume the host automatically records each failed fix |
| Recovery | [Pack doctor](../../skills/pack-doctor/SKILL.md) diagnoses and classifies | Only allowed ephemeral repairs can be automatic. Tracked repairs need approval. Escalate hard stops |

## Inspect before changing state

In an installed product, start from its root. These commands inspect the current situation. Adapt the interpreter for the host. The paths intentionally refer to the installed copy.

```sh
python3 .agents/skills/project-memory/scripts/memory.py resume --branch-scope current --compact
python3 .agents/skills/project-memory/scripts/work_graph.py artifacts --compact
python3 .agents/skills/project-memory/scripts/work_graph.py validate --compact
python3 .agents/skills/project-memory/scripts/work_graph.py dispatch --compact
```

For a tracked task, inspect the task ID returned by dispatch before taking a reservation. Use its owner consistently. Follow the packet's source links and check omitted material. After a change use trace and current test results. See the [dispatch contract](../../skills/drive-delivery/references/dispatch-contract.md) for exact claim, packet and return fields.

## Diagnose a stalled handoff

| Symptom | Check first | Resume when |
| --- | --- | --- |
| Another session left files modified | Reconcile the task and inspect the diff with the owner. Preserve local edits | Ownership and the next permitted action agree |
| Protected records cannot be written | Inspect preflight and any partial handoff. An authorized coordinator may own protected writes for a reserved task | A fresh read confirms the expected task and evidence state |
| An artifact became stale | Compare its source revision, owner digest and affected dependencies. Restore missing work as draft | The owner reconfirms changed scope and current proof replaces stale proof |
| A decision appears both accepted and open | Check topic, work scope, branch ancestry and supersession. Preserve conflicting records | An authorized resolution identifies what it supersedes |
| Test passed but Ready is missing | Check work, task, case ID, candidate and ordering. New checks need a later scoped verdict | Verifier reviews actual evidence and closeout succeeds |
| Review keeps returning findings | After two failed review rounds or three failed fixes, stop, preserve attempts and present root-cause options | The owner explicitly reopens the work |
| Dashboard and checkout disagree | Inspect live graph and records, then regenerate the local dashboard | The view reflects the current revision and branch |
| Phase complete but release blocked | Remove scope filters and inspect release prerequisites, regression mapping, dirty files and decision rights | The candidate meets release checks and its owner makes the decision |

**Across checkouts.** See the [controlled clone experiment](reviews/2026-12/assessment.md). Keep ordinary durable records in Git according to the [storage policy](../reference/graphs-and-memory.md). Committing a final evidence record moves HEAD. Preserve final reports in the authorized evidence home outside the candidate and confirm a fresh verifier can obtain the necessary records. Use [the evidence comparison](../../skills/project-memory/references/verification.md) on both checkouts. On mismatch reconcile missing records or rerun the applicable checks. Local caches, chat history and dashboard screenshots do not transfer authorization.
