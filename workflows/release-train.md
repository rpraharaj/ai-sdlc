# release-train

Ship a named range with notes, a rollback, and a human go/no-go.

## When to use

A release (or hotfix) is about to be cut.

## When not to use

The work is not merge-ready. A live incident — use `incident` first.

## Inputs

- Named release base (previous release or first-release baseline), exact candidate commit, and target environment
- Review and acceptance evidence for changes in the range
- `context/environments.md` and `context/decision-rights.md`

If release preparation changes files that will ship, the release owner gets those changes reviewed and committed before handing the final candidate to the verifier. Refresh any artifacts whose content depends on the changed range.

## Outputs

- Release notes
- Runbook updates for new failure modes
- Rollback plan
- Ready and regression evidence for the release candidate
- Cut performed only after the gate

## Steps

1. Skill: `ship-notes`
   Agent profile: `releaser`
   Stop if: the commit range is unknown
2. Skill: `write-runbook` for each new failure mode (or `n/a` with reason)
   Agent profile: `releaser`
3. Skill: `spec-observability` if the runbook symptoms are `unknown`
   Agent profile: `releaser`
4. Skill: `plan-rollback`
   Agent profile: `releaser`
   Stop if: no spoken rollback sentence
5. Skill: `ready-to-merge` if matching Ready evidence does not already exist
   Agent profile: `verifier`
   Stop if: checks or required approvals are missing for the candidate. Pass the release base, exact candidate, and target environment. Verify the candidate after squash or merge changes its commit ID. Save the Ready record outside the candidate commit.
6. Skill: `build-regression-pack` (draft the revision-scoped regression list, then execute every required item on the clean candidate checkout and attach command output)
   Agent profile: `verifier`
   Stop if: required items fail, are unknown or not run, or coverage gaps lack an authorized revision-bound waiver
   Record `release:regression` evidence and refresh the candidate verdict. Run `work_graph.py artifacts --release --strict --compact`, strict closeout and unfiltered dispatch. Resolve gaps before asking for authorization.
7. **Human gate:** DevOps + product go/no-go for the exact release revision and environment, with Ready evidence, executed regression output, notes, and rollback. Record evidence using `context/decision-rights.md`.
8. Skill: `cut-release`
   Agent profile: `releaser`
   Stop if: the gate was not signed; do not unattended-prod

## Failure

No rollback sentence → do not cut. Money or account changes → stop (human in the billing account).

## Done

- [ ] Notes cover the real range
- [ ] Rollback can be said out loud
- [ ] The persisted Ready record names the release base, exact candidate commit, and target environment
- [ ] Required regression items passed or have authorized waivers, with output for the exact release revision
- [ ] Named humans signed go-live for the exact revision and environment; production execution follows decision rights
