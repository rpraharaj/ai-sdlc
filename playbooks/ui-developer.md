# UI developer

Profile: `implementer`. Not a separate UI agent.

| | |
| --- | --- |
| Jobs this week | Slice, UI, accessibility |
| Run | `shape-work`, `implement-change`, `write-ui-spec`, `verify-ui`, `write-tests`; hand `a11y-pass` to `reviewer` and `ready-to-merge` to `verifier` |
| Own | UI slices, UI spec |
| Consume | PRD, design, contracts |
| Still decide | Shipping unverified UI |

## This week

1. `shape-work` the slice; do not pad a PRD for a one-line fix.
2. `write-ui-spec` for empty / error / loading if those states are new.
3. `map-design-handoff` before inventing a component that already exists.
4. Run `verify-ui`. For changed interactive UI, pass the diff and prepared preview to `reviewer` for `a11y-pass`.
5. After review and the human gate, give the exact revision and acceptance evidence to `verifier` for `ready-to-merge`.

Workflow: `deliver-slice`.
