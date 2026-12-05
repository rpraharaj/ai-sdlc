# Minimal CI/CD & release plan

Keep every heading. Write `n/a` with a reason when unused. Never place secret values in this document.

- **Chosen CI provider:** `<human-selected>` (or `n/a` — local-only)
- **Chosen release / deploy target:** `<human-selected>` (or `n/a` — library / local CLI)
- **Production deploy authority:** `<role from context/decision-rights.md>`

## CI verification gates

| Job | Trigger | Working directory | Exact command (matches `AGENTS.md`) | Required for merge? |
| --- | --- | --- | --- | --- |
| | PR / push | `.` | | yes / no |

## Release & promotion path

1. **Candidate verification:** `ready-to-merge` on clean candidate commit + `build-regression-pack`
2. **Human go/no-go:** recorded per `context/decision-rights.md`
3. **Release / deploy command or workflow:** `<command or workflow file>`
4. **Spoken rollback sentence:** `<how a human reverts this deploy in one sentence>`

## Secret names (configured by human in secret store)

| Secret name | Used by | Environment | Owner |
| --- | --- | --- | --- |
| `(none)` | | | |

## One-time human setup steps

- [ ] Configure named secrets in the host secret store (never in Git)
- [ ] Enable required status checks / branch protection on default branch (if applicable)
- [ ] Confirm first green CI run on a real PR
