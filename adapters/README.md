# Adapters

Pointer files only. Procedure text lives in `skills/` and `AGENTS.md`. Deleting this directory must not lose a step.

Copy the file named in each client README into the **consuming** product repo. Do not edit a copy of `SKILL.md` into a vendor skills folder.

| Client | What to copy | Destination in the product repo |
| --- | --- | --- |
| [antigravity](antigravity/README.md) | nothing (verify workspace discovery) | native `AGENTS.md` + `.agents/skills/` |
| [claude](claude/README.md) | import `AGENTS.md` when needed and link project skills | `CLAUDE.md` and `.claude/skills/` |
| [cursor](cursor/README.md) | `aisdlc.mdc` | `.cursor/rules/aisdlc.mdc` |
| [copilot](copilot/README.md) | `copilot-instructions.md` | `.github/copilot-instructions.md` |
| [gemini](gemini/README.md) | snippet in that README | `.gemini/settings.json` |
| [kiro](kiro/README.md) | `aisdlc.md` | `.kiro/steering/aisdlc.md` |
| [codex](codex/README.md) | nothing | native `AGENTS.md` + `.agents/skills/` |
| [generic](generic/README.md) | nothing extra | any client that already reads those two |

If a client still cannot see `.agents/skills/`, symlink *the skill directory* (not a rewritten body):

```sh
mkdir -p <product>/.claude/skills
ln -s ../../.agents/skills/write-requirements <product>/.claude/skills/write-requirements
```

On Windows without symlink privileges (or restricted filesystems), name `.agents/skills/<name>/SKILL.md` directly in the request or enable Developer Mode / directory junctions — never maintain hand-edited copies in a vendor folder. Humans do not maintain the symlink target as a second source.
