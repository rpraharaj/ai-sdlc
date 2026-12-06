---
type: wiki
title: "Project Wiki — Home"
description: "Self-explanatory living overview of the product, system diagram, capability map, and persona entry guides."
status: draft
tags: [wiki, overview]
sources: []
generated:
  by: "this-session"
  at: "<YYYY-MM-DD>"
verified: []
x-sdlc-id: WIKI-HOME
---

# Project Wiki — <Product Name>

> **Living documentation:** This wiki describes how **<Product Name>** works **right now**. Delivery specs live in `docs/prd/` and `docs/design/`; domain terms live in `context/glossary.md`.

## What this product does (60-second overview)

- **Problem solved:** <one-sentence plain-English summary>
- **Primary users / personas:** <list real personas or `unassigned`>
- **Current lifecycle stage:** <Greenfield Seed | Active Build | Production | Maintenance>

## High-level system view

```mermaid
flowchart LR
  User["Users / Clients"] --> App["<Product Name>"]
  App --> Store["Primary Datastore"]
  App --> Ext["External Integrations"]
```

## Start here by role (Persona guides)

Keep these as backticked paths until each guide exists; replace a path with a relative Markdown link only in the change that creates that guide (a link to a missing page fails `work_graph.py validate`):

| If you are… | Start with | What you will find |
| --- | --- | --- |
| **Product / Business / Leadership** | `personas/product-and-business.md` | Live capabilities, business rules (`BR-*`), user journeys, and product links |
| **Engineer / New Developer** | `personas/engineering.md` | Architecture map, local setup, dev guidelines, God Nodes, and key code entry points |
| **QA / Support / Operations** | `personas/qa-and-support.md` | End-to-end flows, edge cases, error behaviors, and runbook links |
| **End User / Admin** *(optional)* | `personas/end-user-guide.md` | Step-by-step plain-English usage guide for live features |

## Capabilities & business rules

- **Capability & Feature Matrix:** `capabilities/_index.md` — every product capability (`Planned`, `Beta / Flagged`, `Live`, `Deprecated`) with links to its functional guide and business rules (`BR-*`).

## Canonical reference links (linked, never duplicated)

- **Domain glossary:** `context/glossary.md`
- **Architecture & baseline evaluation:** `docs/architecture/`
- **Logical data model:** `docs/data/logical-model.md`
- **Visual design system:** `DESIGN.md`
- **Security threat model:** `docs/security/threat-model.md`
- **Engineering guidelines:** `docs/engineering/dev-guidelines.md`
- **Architecture Decision Records (ADRs):** `docs/adr/`
- **Runbooks:** `docs/runbooks/`
