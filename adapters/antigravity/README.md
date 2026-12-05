# Antigravity

Install the pack first. Start from the product repo root.

Antigravity reads root `AGENTS.md` (and nested package `AGENTS.md` files) and discovers project skills under `.agents/skills/` natively. Nothing needs to be copied or symlinked.

## Avoid skill-name collisions

If you also keep personal skills in `~/.agents/skills/`, confirm the workspace skill in `.agents/skills/<name>/SKILL.md` is the one loaded during your pilot (project skills take precedence, or use `--preset starter` to keep only the active set in the repo).

Do not paste `SKILL.md` bodies into `.agent/` or global config files.
