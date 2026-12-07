# Evals

Static checks that refusal instructions and fixture labels are present. These checks do not demonstrate that a model follows the instructions.

```sh
python3 scripts/check-evals.py
```

`scripts/check-pack.py` runs this too.

## What is automated

- **Static eval cases (`evals/cases.json`, 75 cases):**
  - Skill bodies keep required refusal and guardrail instructions (`stop`, next skill, `unknown`, loop limits, `acceptance_guard.py`, Journey Gap Triage, Two-Stage review, RED-before-GREEN proof, Anti-rationalization guards, `pack-doctor` tier boundaries, agent-owned `context/resources.yaml` capture, `project-wiki`, `command-center`, `create-mockup`, and onboarding/context/CI-CD checks for `onboard-codebase`, `setup-context`, and `setup-ci-cd`).
  - “Good” fixtures keep the headings a stranger would need.
  - “Bad” fixtures keep their `eval-fail` markers so we do not accidentally clean them into passing docs.
- **Validator & installer regressions (`scripts/test-check-pack.py`):** forbidden or malformed frontmatter, broken references, unknown workflow skills/profiles, incompatible test authorship, missing quality bars, AST stdlib-only / dangerous-API / invisible-Unicode / secret-hygiene / zero-CDN ratchets, non-overwriting installation, `--preset` (`minimal`/`starter`/`engineering`/`full`), `--adapter`, `--skip-existing-skills`, `--plan-update`, `--accept-local`, ignored-file exclusion, tracked-secret refusal, dirty/unversioned-source refusal, retained regular assets, refreshed inventory digests, navigation rows/files, and pin upgrades.
- **Bundled stdlib helper suites (6 suites):**
  - `scripts/test-project-memory.py` — `--hops`, `--active-only`, `stale_evidence`, PII guard (masked errors, `--redact`, no false positives on dates/SHAs), append-only source status, untrusted-text ANSI/bidi sanitization, resolution parity (`review` / `verified` `fix`), confirmed micro-skills (`kind: "lesson"` + `lessons --promotable`), `resume` / `log`, and `--compact`.
  - `scripts/test-scan-repo.py` — multi-language AST/import graph, `tsconfig` `@/*` & workspace aliases, `.gitignore` + `.agentsignore` exclusion, curated `important_configs`, token-budgeted Personalized PageRank `map --focus --budget`, God Nodes, clusters, CI-vs-README drift, `--scope`, `--cache`/`--write-cache`, and `--compact`.
  - `scripts/test-work-graph.py` — OKF work-graph `validate` (including `type: wiki`/`solution`, `archived`, `x-sdlc-updates`, external `DESIGN.md`, and working-tree `stale_sources`), `analyze` (orphans, duplicate IDs, weasel words, missing artifacts, broken `key_links`, stub markers), `next` (`parallel_safe`, `x-sdlc-priority`, `unblocks_count`, `split_recommended`, `--claim`/`release`), `context-for` globs, `packet`, `status`, `coverage`, `impact`, `view`, `status: stable` / `done` evidence gates, `type: task-batch` parsing, test-file coverage (`tested_in`, `must_untested`), `mark`, the task-batch eval fixtures, and cycle detection.
  - `scripts/test-acceptance-guard.py` — guarded acceptance/QA test anti-tamper checks and explicit human waiver handling.
  - `scripts/test-doctor.py` — `pack-doctor` (`doctor.py`) read-only checks, Tier 0 dry-run/apply ephemeral auto-healing, tracked-file safety boundaries, `context/resources.yaml` validation (enums, path freshness, embedded secret & prod-datastore blockers), Tier 2 repo-trap checks (`git config` hooks, IDE auto-exec, invisible Unicode) & hard stops, slice `closeout`, and error triage classification.
  - `scripts/test-command-center.py` — offline HTML dashboard build (`--no-docs`, secret redaction, inline JSON escaping, zero-CDN check, atomic writes) and loopback `serve` security headers (`Host` DNS-rebinding `403`, CSP, `405` on mutating verbs).

## Opt-in live behavioral & skill-trigger benchmark harness

For live model benchmarking (never invoked by offline CI `scripts/check-pack.py`), run `scripts/run-live-evals.py` against `evals/live/trigger-cases.json` (24 natural-language skill-routing cases) and `evals/live/behavioral-cases.json` (14 refusal/adherence cases):

```sh
# Offline schema validation + lexical trigger baseline + zero-CDN HTML report
python3 scripts/run-live-evals.py --dry-run --preset full --html /tmp/ai-sdlc-eval.html

# Live run against any local CLI agent wrapper reading JSON prompts on stdin
python3 scripts/run-live-evals.py --runner-cmd "<your-agent-wrapper>" --mode all --preset starter --html /tmp/ai-sdlc-live.html
```

## What is not automated in offline CI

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
| [task-batch-good.md](fixtures/task-batch-good.md) | Slice task batch in the tracked format (`type: task-batch`, evidence on done tasks) |
| [task-batch-untracked.md](fixtures/task-batch-untracked.md) | Invented frontmatter and a done task without evidence; `work_graph.py validate` must fail |
| [task-batch-requirements.md](fixtures/task-batch-requirements.md) | Must requirements the task-batch fixtures trace to |
| [requirements-qualified-good.md](fixtures/requirements-qualified-good.md) | Qualified `R-AUTH-001` / `@SC-AUTH-01` IDs, `outline`/`withdrawn`, `@deferred`, and `BR-AUTH-01` table |
| [requirements-qualified-bad.md](fixtures/requirements-qualified-bad.md) | Duplicate active ID and reused withdrawn ID (`x-sdlc-strict: true`) |
