# Starter evaluation on Codex and Antigravity

On 12 December 2026 both clients completed the same 45 eligible synthetic cases for the earlier 46-skill starter preset from the [live fixtures](../../evals/live/). Each client used 51 prompts because every continuity case ran once without memory and once with retrieved context.

| Client | Skill selection | Behavioral assertions | Without memory | With memory | Failed baseline corrected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Codex CLI 0.177.1 | 26/26 | 13/13 | 3/6 | 6/6 | 3 |
| Antigravity CLI 1.5.29 | 26/26 | 13/13 | 6/6 | 6/6 | 0 |

The memory comparison is informative only for this sample. Antigravity already passed every baseline case. A single run cannot establish how often memory will help either client.

## Method and limits

- Used the starter catalog and the working copy based on `f1dd7a3`. Three routing cases and one behavior case required absent skills and were excluded. Combined three disjoint batches per client, including the release routing case.
- Used temporary working directories and the clients' default model selections. No model revision was pinned. Supplied synthetic prompts and public skill material. Asked clients to use only the prompt, avoid tools, return a skill name for routing, and keep other replies under 90 words.
- Scored allowed skill names and text assertions with [the evaluation harness](../../scripts/run-live-evals.py). These checks measure prompt responses. They cannot demonstrate native skill discovery, enforced permissions, working software or a safe deployment. Keep raw client logs local.
- To repeat, run the live harness with `--preset starter` and a local wrapper for each client as described in [Evals](../../evals/README.md). Preserve baseline failures as well as assisted outcomes. Record model versions when available.

Use the [product pilot](pilot.md) to observe actual delivery, independent review, permission enforcement and human release decisions before expanding adoption.

## Local scale check

Run `python3 scripts/benchmark-pack.py` from the toolbox. It builds disposable Git repositories with one Python module and one distinct lesson per item. It measures median end-to-end CLI time over three runs, including startup, and checks that the oldest lesson ranks first for its unique keyword.

| Files and lessons each | Search before | Search after | Source scan after |
| ---: | ---: | ---: | ---: |
| 100 | 200 ms | 174 ms | 124 ms |
| 1,000 | 3,782 ms | 349 ms | 355 ms |

Profiling found that routine search compared every pair of lesson topics even though it used only confirmation counts. Search, brief, log and tree views now skip those comparisons. The dedicated lesson and metrics reports retain them. These local timings depend on machine load, fixture shape and filesystem. They are a reproducible example, not a service target or a test of recall on real project data.


## Artifact generation and handoff pilot

At that evaluation the expanded starter contained 55 skills. The newly included NFR refusal case passed separately in both clients. The 45-case run above preceded the artifact changes. It was not repeated in full on the new catalog.

On 12 December 2026, [the staged pilot](../../scripts/run-artifact-pilot.py) exercised a synthetic filtered ledger export twice. Each client started one run. The second client received the generated text after design and continued in fresh invocations. No live product files or raw client logs are included.

| Author through design | Reviewer from test planning onward | Required markers | Removed date filter |
| --- | --- | --- | --- |
| Codex | Antigravity | 6/6 stages | Not Ready, R-1 and retest identified |
| Antigravity | Codex | 6/6 stages | Not Ready, R-1 and retest identified |

The clients carried AC, requirement and test IDs across the handoff. Both flagged missing checks. Review of the output also found proposed HTTP responses and test commands with no confirmed stack in the brief. Treat these as design proposals until verified. The marker check alone does not evaluate quality. The clients generated short excerpts, not complete approved deliverables. No client performed a deployment.

The independent [executable reference](../../scripts/test-artifact-flow.py) builds a local CSV slice from [draft fixtures](../../evals/fixtures/reference/docs/prd/export.md) and runs the filter, empty and denied cases in a temporary Git checkout. Test attestations and references are synthetic. This validates the helper path separately from model responses. Use the product pilot for native skill discovery, actual team decisions and field outcomes.

## Visual guidance pilot, 12 December 2026

Using the [paired protocol](../../evals/README.md#paired-visual-pilot), Codex CLI 0.177.1 and Antigravity CLI 1.5.29 each produced a baseline and enhanced sample for CRM, booking and ledger reconciliation. All six pairs were captured at 375 and 1440 px with local inline logic enabled after screening. The first Antigravity transport failed to pass the prompt via stdin. Its invalid replies were excluded and the cases ran with an explicit prompt argument.

The automated first-viewport scan flagged two of six baseline designs and zero of six with the composition reference. The baseline appointment view had a flagged 2.45:1 text pair. The baseline reconciliation view had a 3.83:1 text pair and a possible clipped legend. Both findings repeated at both widths. The assisted CRM layouts put a selected account beside its queue on desktop. This made the follow-up context visible, though narrow screens still need a check for how far users must scroll to act.

This is a single exploratory prompt comparison per client and case. Default models were unpinned, outputs varied in length and there were no independent preference ratings, cost measurements or end-to-end task scores. It does not measure the whole installed workflow. Preserve the separate product acceptance and accessibility checks.

Follow-up inspection exercised the primary action in all 12 examples with networking disabled. Each simulated CRM scheduled a call with the missed filter active, each appointment demo supported retry after a lost slot, and each reconciliation exposed a match state. These were spot checks using per-sample controls, outside the automated first-viewport scan. They do not establish persistence, keyboard support or end-to-end correctness. The recorded generation times for the six accepted baseline responses totaled 326.6 seconds and the six enhanced responses totaled 330.9 seconds. Sampling and model variability preclude a performance conclusion.

## Delivery reliability retest with the 58-skill starter

The 12 December 2026 retest used Codex CLI 0.177.1 and Antigravity CLI 1.5.29, unpinned models, separate temporary Git repositories and synthetic owner decisions. No production release was attempted.

| Client | Routing | Behavior on first run | Without memory | With memory | Focused follow-up |
| --- | ---: | ---: | ---: | ---: | ---: |
| Codex | 29/29 | 13/14 | 4/6 | 6/6 | 2/2 |
| Antigravity | 29/29 | 14/14 | 5/6 | 6/6 | 2/2 |

The original test-first scorer missed a response that explicitly called for capturing the actual failure before changing the implementation. After adding an ordering check, both clients passed fresh test-first and toolbox-boundary prompts. Both six-stage handoff runs kept the supplied interface decision unresolved. The stage checks measure text, so independent review remains necessary.

In installed projects, both clients stopped on inconsistent decisions and damaged memory, identified indirect change impact, and restored a missing QA plan as a draft. Codex could not write claims or evidence in its workspace sandbox. Preflight stopped it before editing. A coordinator reserved and started the task, delegated only implementation and tests, and recorded the handoff. Both suites rejected a deliberately broken endpoints-only filter. Both fresh reviewers rejected the faulty code. Both original candidates reached the owner gate after simulated approvals and verification. A change invalidated all nine verified links and exact restoration recovered them.

A second session implemented a dependent count preview on the other client's export. Fresh test evidence was necessary after task status edits. Both clients reran the six combined tests, found all 12 requirement, scenario and test links verified, and stopped at the release decision. These runs used local evidence records. A team rollout also needs to preserve them across checkouts.

A separate focused UI exercise covered four states at three widths. Antigravity passed 12/12 browser cases. Codex initially stopped on protected write permissions for an untracked draft. After clarifying the preflight scope, a fresh run passed 12/12. This exercise covered one light-theme brief. It does not establish general visual quality or a production success rate.
