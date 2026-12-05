---
name: lean-review
description: >
  Review a diff or repo for unnecessary complexity and shortcut debt —
  delete-list of reinvented stdlib, duplicated helpers, unneeded deps,
  speculative abstractions, mixed-job functions, and `shortcut:` debt markers.
  Use when the user asks what to delete, whether this is over-engineered,
  a simplify review, a bloat audit, or a shortcut debt ledger. Do not edit product code.
license: MIT
metadata:
  pack: ai-sdlc
  version: "0.4.0"
  stage: "50-verify"
---

# Lean review

Hunt **complexity that does not need to exist**. Not correctness (`review-change`), security, or performance.

## Is this the right skill?

| Signal | Do this instead |
| --- | --- |
| Bugs / bar failures | `review-change` |
| Apply the cuts | `refactor-safely` / `implement-change` |

## Required inputs

- Current diff, or the whole tree if they said “audit”
- `engineering-bar` Minimum path + Never cut

If the target is empty, **stop**.

## Human decisions (do not invent)

- Applying cuts (not this skill)

## Procedure

1. Collect the diff or scan the tree (skip `node_modules`, `.git`, vendored/build). Before calling anything unused, grep the whole tree including tests, fixtures, config, and dynamic references.
2. One line per finding: `<file>:<line>: <tag> <what to cut or simplify>. <what replaces it>.`
3. Tags: `delete` | `reuse` | `stdlib` | `native` | `yagni` | `merge` | `split` | `shrink`. See [references/tags.md](references/tags.md). Split only by unrelated job, never by line count or into single-use helpers.
4. Do not flag trust-boundary validation, error handling preventing data loss, authz, a11y, the focused test for new logic, or documented `shortcut: <ceiling>, <trigger>` markers whose ceiling has not been crossed.
5. **Shortcut debt ledger (on repo audit or when asked for shortcuts/debt):** grep for `shortcut:` comment markers (`git grep --no-index --exclude-standard -nE '(#|//|/[*]) ?shortcut:'`) and list `<file>:<line>, <simplification>. ceiling: <limit>. upgrade: <trigger>.` Flag any marker missing an upgrade trigger with `no-trigger`.
6. Rank biggest cut first. End with `net: -<N> lines` (plus `<K> shortcut markers, <M> with no trigger` if scanned). Nothing to cut: `Lean already.`

## Output

- Path: reply
- Template: `references/tags.md`

## Quality bar

- [ ] Product code not edited
- [ ] Tags from the table only
- [ ] Never-cut items absent from the list

## Done

The delete-list or `Lean already.`
