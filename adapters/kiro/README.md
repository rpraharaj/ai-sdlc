# Kiro

Install the pack first. Start from the product repo root.

Kiro loads workspace steering files from `.kiro/steering/`. Copy [aisdlc.md](aisdlc.md) to `<product-repo>/.kiro/steering/aisdlc.md` so Kiro always follows root `AGENTS.md`, nested package `AGENTS.md` files, and the skills in `.agents/skills/`.

## Coexistence with `.kiro/specs/`

Keep canonical specifications in the home named by `context/systems-of-record.md` (default `docs/` in Git). If you also use Kiro's `.kiro/specs/` view, link back to the canonical Git artifact rather than maintaining two competing copies of requirements or designs.

## Skills discovery

If your Kiro version scans `.agents/skills/` natively, no extra links are needed. Otherwise, either reference `.agents/skills/<name>/SKILL.md` explicitly in prompts (works on Windows without symlink privileges) or link `.kiro/skills/<name>` to `../../.agents/skills/<name>` on filesystems that support symlinks. Never copy or fork `SKILL.md` bodies.
