---
type: design
title: "Memory Defense, hybrid RRF search, lesson evolution, and compaction-resilient hooks"
description: "Phased stdlib-only enhancements inspired by hindsightai/hindsight while preserving AI SDLC's zero-dependency, Git-native, deterministic invariants."
status: draft
stale_after: "2027-03-11"
tags: [framework, project-memory, work-graph, pack-doctor, command-center, hooks, evals]
sources:
  - path: docs/reference/graphs-and-memory.md
  - path: docs/reference/portability.md
generated:
  by: "ai-session"
  at: "2026-12-11"
verified: []
x-sdlc-id: "PLAN-MEMORY-ENH-01"
---

# Plan: Memory Defense, hybrid RRF search, lesson evolution, and compaction-resilient hooks

Keep every heading. Write `n/a` when a section does not apply.

- **Status:** implemented (Phases 1–5); verified via `scripts/test-hindsight-enhancements.py` and `scripts/check-pack.py`
- **Date:** 2026-12-11
- **Scope:** `ai-sdlc` framework only. 100% Python 3.9+ stdlib, zero external dependencies, zero databases/daemons, zero breaking changes to existing installs or records.

## Summary

After assessing `hindsightai/hindsight` against AI SDLC's existing two-graph architecture, we kept AI SDLC's deterministic Git-native core (rejecting Postgres/pgvector, background LLM consolidation, transcript scraping, and host-config auto-mutation) and adopted five stdlib-only improvements covering security, search recall, learning quality, session continuity, and evals.

## Phases

### Phase 1 — Unified Memory Defense
- Expanded `memory.py capture` scanning from emails/phones to ~44 secret/credential patterns (LLM/cloud/VCS/payment/comms keys, credentialed DB URLs, PEM private keys, JWTs, Bearer tokens) plus US SSN and Luhn-validated credit cards.
- Typed redaction (`[REDACTED:<type>]`) with `--redact` (preserving `[redacted]` for legacy email/phone) and `--exclude-pattern <label>` for narrow PII exceptions only (credential patterns cannot be excluded).
- Synced expanded secret patterns into `doctor.py`, `dashboard.py`, and `.githooks/pre-commit` staged-diff scanning.

### Phase 2 — Deterministic Hybrid Search & RRF
- Added `memory.py search` fusing stdlib BM25 keyword ranking, BFS graph neighborhood, and temporal recency/window spread via Reciprocal Rank Fusion (`k=60`) within a `--budget` token cap.
- Added BM25 fallback to `memory.py context` when exact/substring lookup finds no match on multi-word queries.
- Added `work_graph.py search` for document-level stdlib BM25 search across OKF docs (`docs/wiki/`, `docs/solutions/`, `docs/adr/`, specs) weighting `title`, `x-sdlc-answers`, tags, headings, and `BR-*`/`R-*`/`D-*` rows, with `status` and `stale` flags.

### Phase 3 — Lesson Evolution, Proof Counts, Branch Provenance & OKF Tree
- Added Git-ancestry `branch_status` (`ancestor` / `current_branch` / `other_branch`) and `--branch-scope all|merged|current` across `memory.py log`, `resume`, and `search`.
- Enriched `lesson` records with optional `refines: ["event:..."]`, preserved chronological `history` (`evolution_count`) in `memory.py lessons`, rendered `(confirmed: N works)` proof badges across views, and added token+trigram near-duplicate topic hints (`similar_topics`) on capture (non-persisted) and listing.
- Added `memory.py export-tree [--out .agents/cache/memory-tree]` for deterministic, zero-LLM OKF Markdown projection of active decisions, consolidated lessons, and open issues.

### Phase 4 — Compaction-Resilient Hooks, Pinned Context & Hierarchical Packets
- Added optional `session_context:` pinned paths in `context/resources.yaml` (validated by `doctor.py` and surfaced in `work_graph.py status` and `packet`).
- Added compact fail-open `work_graph.py status --brief` (~250–350 tokens) and updated opt-in pointer-only hook templates (`adapters/claude/hooks-example.json`, `adapters/codex/hooks-example.json`, `adapters/cursor/hooks-example.json`) wired into `install-pack.py --with-hooks`.
- Ordered `work_graph.py packet` hierarchically (Tier 1 curated `docs/wiki/` excerpts → Tier 2 `docs/solutions/` & confirmed lessons → Tier 3 task memory), added optional `x-sdlc-answers` to `capability-template.md`, and added an anti-circular wiki warning in `work_graph.py validate`.

### Phase 5 — Memory Continuity Evals, Local Stats & Optional MCP Interop
- Added `evals/live/continuity-cases.json` (6 "last-mile project rule" cases) and `--mode continuity` in `scripts/run-live-evals.py` (offline stdlib BM25 recall precision + live baseline-vs-memory correction-avoidance delta).
- Added local-only `memory.py stats` (fed into `dashboard.py`) and documented optional external memory MCP coexistence boundaries in `docs/reference/graphs-and-memory.md`.
