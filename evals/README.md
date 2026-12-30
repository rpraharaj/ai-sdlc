# Evals

Static checks that refusal instructions and fixture labels are present. These checks do not demonstrate that a model follows the instructions.

```sh
python3 scripts/check-evals.py
```

`scripts/check-pack.py` runs this too.

## What is automated

- **Static eval cases (`evals/cases.json`):**
  - Skill bodies keep required refusal and guardrail instructions (`stop`, next skill, `unknown`, loop limits, `acceptance_guard.py`, Journey Gap Triage, Two-Stage review, RED-before-GREEN proof, Anti-rationalization guards, `pack-doctor` tier boundaries, agent-owned `context/resources.yaml` capture, `project-wiki`, `command-center`, `create-mockup`, and onboarding/context/CI-CD checks for `onboard-codebase`, `setup-context`, and `setup-ci-cd`).
  - “Good” fixtures keep the headings a stranger would need.
  - “Bad” fixtures keep their `eval-fail` markers so we do not accidentally clean them into passing docs.
- **Validator & installer regressions (`scripts/test-check-pack.py`):** forbidden or malformed frontmatter, broken references, unknown workflow skills/profiles, incompatible test authorship, missing quality bars, AST stdlib-only / dangerous-API / invisible-Unicode / secret-hygiene / zero-CDN ratchets, non-overwriting installation, `--preset` (`minimal`/`starter`/`engineering`/`full`), `--adapter`, `--skip-existing-skills`, `--plan-update`, `--accept-local`, ignored-file exclusion, tracked-secret refusal, dirty/unversioned-source refusal, retained regular assets, refreshed inventory digests, navigation rows/files, and pin upgrades.
- **Selected helper suites:**
  - `scripts/test-project-memory.py` — `--hops`, `--active-only`, `stale_evidence`, PII guard (masked errors, `--redact`, no false positives on dates/SHAs), append-only source status, untrusted-text ANSI/bidi sanitization, resolution parity (`review` / `verified` `fix`), confirmed micro-skills (`kind: "lesson"` + `lessons --promotable`), `resume` / `log`, and `--compact`.
  - `scripts/test-scan-repo.py` — multi-language AST/import graph, `tsconfig` `@/*` & workspace aliases, `.gitignore` + `.agentsignore` exclusion, curated `important_configs`, token-budgeted Personalized PageRank `map --focus --budget`, God Nodes, clusters, CI-vs-README drift, `--scope`, `--cache`/`--write-cache`, and `--compact`.
  - `scripts/test-context-flow.py` exercises decision scope and conflicts, invalid memory, lifecycle filtering, cross-branch handoff, claim ownership, joined impact and packet size in disposable checkouts.
  - `scripts/test-work-graph.py` — OKF work-graph `validate` (including `type: wiki`/`solution`, `archived`, `x-sdlc-updates`, external `DESIGN.md`, and working-tree `stale_sources`), `analyze` (orphans, duplicate IDs, weasel words, missing artifacts, broken `key_links`, stub markers), `next` (`parallel_safe`, `x-sdlc-priority`, `unblocks_count`, `split_recommended`, `--claim`/`release`), `context-for` globs, `packet`, `status`, `coverage`, `impact`, `view`, `status: stable` / `done` evidence gates, `type: task-batch` parsing, test-file coverage (`tested_in`, `must_untested`), `mark`, the task-batch eval fixtures, and cycle detection.
  - `scripts/test-acceptance-guard.py` — guarded acceptance/QA test anti-tamper checks and explicit human waiver handling.
  - `scripts/test-doctor.py` — `pack-doctor` (`doctor.py`) read-only checks, Tier 0 dry-run/apply ephemeral auto-healing, tracked-file safety boundaries, `context/resources.yaml` validation (enums, path freshness, embedded secret & prod-datastore blockers), Tier 2 repo-trap checks (`git config` hooks, IDE auto-exec, invisible Unicode) & hard stops, slice `closeout`, and error triage classification.
  - `scripts/test-command-center.py` — offline HTML dashboard build (`--no-docs`, secret redaction, inline JSON escaping, zero-CDN check, atomic writes) and loopback `serve` security headers (`Host` DNS-rebinding `403`, CSP, `405` on mutating verbs).

## Opt-in live behavioral & skill-trigger benchmark harness

For live model benchmarking (never invoked by offline CI `scripts/check-pack.py`), run `scripts/run-live-evals.py` against `evals/live/trigger-cases.json` (natural-language skill routing) and `evals/live/behavioral-cases.json` (refusal, routing and handoff cases). Six continuity cases use real capture, search, resume, dispatch and packet commands in temporary Git repositories, including in dry runs. Live runs compare baseline and memory-assisted answers. Presets exclude unavailable skills from denominators and list them under `skipped_uninstalled`. Use repeatable `--case ID` filters for a targeted run. Dry runs test routing heuristics and fixture structure. See the [two-client results](../docs/reference/pilot-results.md).

```sh
# Offline schema validation + lexical trigger baseline + zero-CDN HTML report
python3 scripts/run-live-evals.py --dry-run --preset full --html /tmp/ai-sdlc-eval.html

# Live run against any local CLI agent wrapper reading JSON prompts on stdin
python3 scripts/run-live-evals.py --runner-cmd "<your-agent-wrapper>" --mode all --preset starter --html /tmp/ai-sdlc-live.html
```

## Handoff evaluation

Every skill has at least one direct static, trigger or behavioral case. The handoff cases ask which of two proposed actions follows the procedure and require a reason. Focused cases also check quick edits versus tracked work, absent profiles, stale or irrelevant proof and the boundary between a Ready verdict and release. Try `--mode behavioral --case routing-tracked` or `--case handoff-write-test-plan` with the harness above.

Offline validation checks case inventory and scorer controls, including deliberately incorrect decisions. It does not ask a model to do the work. A lexical match cannot establish reasoning quality. Inspect live explanations and actual artifacts before drawing conclusions.

## Cross-client artifacts

Run `python3 scripts/test-artifact-flow.py` for offline regressions and the executable reference example. The reference documents are drafts. The test creates a temporary repository, applies fixture-only approvals, executes the export acceptance checks, tests a missing-proof case and stops at a human gate.

For approved synthetic client runs only, invoke `python3 scripts/run-artifact-pilot.py --runner-cmd "first-wrapper" --handoff-cmd "second-wrapper" --output /tmp/new-report.json`. Each wrapper reads a JSON prompt from stdin, uses a fresh session without tools or project access and prints only its short synthetic response. The next prompt includes earlier outputs. Use wrappers that emit only material approved for both clients. Review the content for invented assumptions after checking IDs. Keep raw reports private.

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

## Paired visual pilot

Run `python3 scripts/benchmark-visual.py --out ../visual-plan` to preview the randomized matrix without spending quota. The three default synthetic cases cover CRM, booking and finance. Add `--cases crm booking finance store projects landing extension` for all seven. Supply a new private directory outside the toolbox each time. The live command sends only the synthetic case and public guidance. Client configuration, tool permissions and billing remain the operator's responsibility. Use clean clients and disable tools.

```sh
python3 scripts/benchmark-visual.py --live --out ../visual-run \
  --runner 'Codex=codex exec --skip-git-repo-check --ephemeral --ignore-user-config --sandbox read-only -' \
  --runner 'Antigravity=agy --disable-slash-commands --print-timeout 160s -p {prompt}'
python3 scripts/render-visual.py ../visual-run --out ../visual-review --channel chrome
```

The benchmark asks for one self-contained HTML file per brief. The baseline uses a short summary of the existing design guidance. The enhanced arm adds the product composition reference. It tests this prompt difference only. Model responses remain inert text. The optional renderer uses the locally installed Python Playwright library, a fresh offline browser context and first-viewport captures at 375 and 1440 CSS pixels. Scripts are off by default, so dynamic screens may be empty. Inspect code before enabling local inline logic with `--reviewed-scripts`. Never execute untrusted replies. Keep any failed sample. Repeat both arms of affected pairs in a fresh folder.

Have independent reviewers open index.html before seeing results.json. Record preferred option or tie for each pair, reasons, scorecard, missing content, journey completion from separate interaction checks, defects and revision effort. Record model versions, time and cost if known. Report incomplete pairs separately. The prompt length target is advisory. Results do not establish native discovery, owner preference or production fitness.
