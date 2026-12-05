# Lean tags

| Tag | Means |
| --- | --- |
| `delete` | Dead code, unused options/flags/config, speculative features. Replacement: nothing. |
| `reuse` | Duplicates a helper, component, or primitive already in this repo (check `docs/engineering/dev-guidelines.md`). Name the exact path. |
| `stdlib` | Hand-rolled thing the language standard library already ships. Name it. |
| `native` | Code or dependency doing what the platform already does (unless a house component exists — house component beats native widget). |
| `yagni` | Abstraction with one implementation, factory with one product, wrapper that only passes calls through, config nobody sets. |
| `merge` | Near-copies in two places that must change together. Keep one shared source. |
| `split` | One function or component doing several unrelated jobs, making it hard to read or test. Split by job, never by line count, and never into single-use helpers just to look shorter. |
| `shrink` | Same logic, fewer clear lines (never a cryptic one-liner). Show the shorter form. |
| `no-trigger` | A `shortcut:` comment that names no upgrade trigger/ceiling and risks silently rotting. |
