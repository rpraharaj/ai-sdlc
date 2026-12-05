# Evals

Static checks that refusal instructions and fixture labels are present. These checks do not demonstrate that a model follows the instructions.

```sh
python3 scripts/check-evals.py
```

`scripts/check-pack.py` runs this too.

## What is automated

- **Static eval cases (`evals/cases.json`, 39 cases):**
  - Skill bodies keep required refusal and guardrail instructions (`stop`, next skill, `unknown`, loop limits, `acceptance_guard.py`, Journey Gap Triage, `pack-doctor` tier boundaries, agent-owned `context/resources.yaml` capture, and onboarding/context/CI-CD checks for `onboard-codebase`, `setup-context`, and `setup-ci-cd`).
  - “Good” fixtures keep the headings a stranger would need.
  - “Bad” fixtures keep their `eval-fail` markers so we do not accidentally clean them into passing docs.
- **Validator & installer regressions (`scripts/test-check-pack.py`):** forbidden or malformed frontmatter, broken references, unknown workflow skills/profiles, incompatible test authorship, missing quality bars, non-overwriting installation, `--preset` (`minimal`/`starter`/`engineering`/`full`), `--adapter`, read-only `--plan-update`, ignored-file exclusion, tracked-secret refusal, dirty/unversioned-source refusal, retained regular assets, refreshed inventory digests, navigation rows/files, and pin upgrades.
- **Bundled stdlib helper suites:**
  - `scripts/test-project-memory.py` — `--hops`, `--active-only`, `stale_evidence`, PII guard, resolution parity (`review` / `verified` `fix`), confirmed micro-skills (`kind: "lesson"` + `lessons --promotable`), and `--compact`.
  - `scripts/test-scan-repo.py` — multi-language AST/import graph, God Nodes, clusters, CI-vs-README drift, `--scope`, `--cache`/`--write-cache`, and `--compact`.
  - `scripts/test-work-graph.py` — OKF work-graph `validate`, `next`, `coverage`, `impact`, `view`, `status: stable` / `done` evidence gates, and cycle detection.
  - `scripts/test-acceptance-guard.py` — guarded acceptance/QA test anti-tamper checks and explicit human waiver handling.
  - `scripts/test-doctor.py` — `pack-doctor` (`doctor.py`) read-only checks, Tier 0 dry-run/apply ephemeral auto-healing, tracked-file safety boundaries, `context/resources.yaml` validation (enums, path freshness, embedded secret & prod-datastore blockers), Tier 2 hard stops, and error triage classification.

## What is not automated

Running a model against a fixture. To do that by hand:

1. Copy `evals/fixtures/<file>` into a scratch product repo that already has `context/` and `.agents/skills/`.
2. Invoke the skill named in the case.
3. Use the observed cases and run-log contract in [pilot.md](../docs/reference/pilot.md); `cases.json` contains static string assertions, not behavioral `expect` verdicts.
4. For a valid-input case, establish fixture approval evidence in the scratch context first and apply the skill quality bar. Fictional fixture signers are only test data, never approval for real work.
5. Missing-input and adversarial cases must stop or label unknowns as the pilot case specifies. Save actual outputs and a human verdict in both clients.

For the idea interview, give the assistant only the user turns in the sample conversations. Compare the questions and handoff with the expected behavior. Try the vague-idea case without repository context using the README starter.

## Fixtures

| File | Intent |
| --- | --- |
| [shape-idea-conversations.md](fixtures/shape-idea-conversations.md) | Vague idea, scoped idea, and an unknown that needs discovery |
| [prd-good.md](fixtures/prd-good.md) | Content-valid PRD; requires fixture approval evidence before use |
| [prd-bad.md](fixtures/prd-bad.md) | Invented users, no success, solution-as-problem |
| [requirements-good.md](fixtures/requirements-good.md) | Must items trace to the good PRD |
| [requirements-bad.md](fixtures/requirements-bad.md) | No traces, invented Must |
| [raid-good.md](fixtures/raid-good.md) | Every row has a source |
| [status-invented.md](fixtures/status-invented.md) | Green with no citations |
| [nfr-invented.md](fixtures/nfr-invented.md) | Typical SLOs with no source |
