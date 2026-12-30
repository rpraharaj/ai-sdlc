# Program manager

Profile: `coordinator`. Not a `program-manager` agent.

Start the skill that matches the next artifact. Do not ask the model for a second RAID.

| | |
| --- | --- |
| Jobs this week | RAG, dependencies, steerco, change control |
| Run | `write-status`, `update-raid`, `assess-change`, `draft-steerco`, `map-dependencies` |
| Own | RAID, status, decision log |
| Consume | PRDs, designs, release notes |
| Still decide | Date moves, funding, killing a workstream |

## This week

1. `update-raid` from evidence (ticket, git, named artifact). Cite engineering risks, blockers, and doc gaps from project memory by handle (`ISS-1a2b3c4d`) instead of copying them.
2. `write-status` — leave RAG for you.
3. `assess-change` before any date or scope move.
4. `draft-steerco` only from status + RAID + change files. No new facts.

Workflow: `weekly-program`.

[Check skill availability by preset](README.md#find-the-smallest-preset) before following this card.
