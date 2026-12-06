---
type: qa
title: "Performance baseline: <project-or-surface>"
description: "Measured latency, throughput, and memory baselines with exact hardware, dataset size, command, and regression budget."
status: draft
tags: [qa, performance, baseline]
sources:
  - path: "<nfr-or-design-path>"
    revision: "<git-sha-or-unknown>"
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "QA-PERF-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Performance baseline: <project-or-surface>

Product path: `docs/testing/perf-baseline.md`. Record only real measurements; write `unverified` or `not configured` rather than inventing numbers.

## 1. Measurement environment

- **Commit SHA:** `<git-sha>`
- **Date:** `<YYYY-MM-DD>`
- **Hardware / runtime:** <CPU, RAM, OS, language/runtime version>
- **Dataset / fixture size:** <row count, file count, concurrency, warm-up runs>

## 2. Baseline measurements

| Surface / command | Metric | Baseline | Regression budget (from NFR or user) | Last measured SHA | Status |
| --- | --- | --- | --- | --- | --- |
| | p50 / p95 / p99 / RSS / throughput | | | | pass / unverified |

## 3. How to rerun

```sh
<exact non-interactive benchmark command>
```

## 4. Change log

| Date | Commit SHA | Change | Before → After | Verdict |
| --- | --- | --- | --- | --- |
| | | | | |
