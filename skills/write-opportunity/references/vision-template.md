---
type: vision
title: "Product vision: <product>"
description: "North Star problem, target customer segments, strategic principles, capability horizons, non-goals, and child PRD map."
status: draft
stale_after: "<YYYY-MM-DD>"
tags: [discover, vision, strategy]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: "VIS-01"
x-sdlc-work: "<work-or-issue-id>"
---

# Product vision: <product>

Top-level North Star anchoring multiple PRDs across a complex or multi-quarter product. Use `opportunity-template.md` instead for a single initiative. Keep every heading; write `n/a — <reason>` when unused. Do not invent market size, users, or KPI targets.

- **Status:** draft | review | stable | deprecated
- **Date:** <YYYY-MM-DD>
- **Owner / sponsor:** <named human from `context/decision-rights.md` or `unassigned`>
- **Related:** `context/glossary.md`, `docs/index.md`

## 1. North Star problem & value proposition

<who struggles today, what painful outcome we eliminate, and why now — grounded in real evidence or explicitly tagged `unknown`>

## 2. Target segments & out-of-audience

- **Primary segment(s):** <real named user/buyer segments>
- **Secondary segment(s):** <list or `none`>
- **Explicitly out of audience:** <who we are NOT building for>

## 3. Product principles & differentiators

Decision-making tie-breakers that every child PRD and UI/architecture choice must honor:

1. <principle + what trade-off it settles>
2. <principle + what trade-off it settles>

## 4. Strategic non-goals

What this product deliberately refuses to become in the foreseeable horizon:

- <non-goal>

## 5. Capability map & horizons

| Horizon | Theme / capability | Dependent systems / surfaces (Web, API, Mobile, Integrations) | Child PRD (`docs/prd/...`) | Status |
| --- | --- | --- | --- | --- |
| Now (MVP / Release 1) | | | | planned |
| Next (Scale / Expansion) | | | | planned |
| Later (Platform / Ecosystem) | | | | exploratory |

## 6. Top-level success metrics (KPIs)

Use baselines/targets set by the product owner; otherwise write `unknown — owner to set`.

| KPI | Current baseline | Target | Source / measurement home |
| --- | --- | --- | --- |
| | | | |

## 7. Key risks & strategic bets

- <market, technical, regulatory, or adoption risk + what evidence would falsify the bet>

## 8. Open questions

- Blocking: <none | list>
- Non-blocking: <none | list>

## Next

<write-prd (for Horizon 1 capability) | synthesize-discovery | prioritize-backlog | stop — need user>
