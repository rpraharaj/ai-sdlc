# Adapters

Pointer files only. Procedure text lives in `skills/` and `AGENTS.md`. Deleting this directory must not lose a step.

Copy the file named in each client README into the **consuming** product repo. Do not edit a copy of `SKILL.md` into a vendor skills folder.

| Client | What to copy | Destination in the product repo |
| --- | --- | --- |
| [antigravity](antigravity/README.md) | nothing (verify workspace discovery) | native `AGENTS.md` + `.agents/skills/` |
| [claude](claude/README.md) | import `AGENTS.md` when needed; `--adapter claude` generates stub skill pointers | `CLAUDE.md` and `.claude/skills/<name>/SKILL.md` |
| [cursor](cursor/README.md) | `aisdlc.mdc` | `.cursor/rules/aisdlc.mdc` |
| [copilot](copilot/README.md) | `copilot-instructions.md` | `.github/copilot-instructions.md` |
| [gemini](gemini/README.md) | snippet in that README | `.gemini/settings.json` |
| [kiro](kiro/README.md) | `aisdlc.md` | `.kiro/steering/aisdlc.md` |
| [codex](codex/README.md) | nothing | native `AGENTS.md` + `.agents/skills/` |
| [generic](generic/README.md) | nothing extra | any client that already reads those two |

If a client still cannot see `.agents/skills/`, point its skills folder at the shared skill directory rather than copying a rewritten body. For Claude Code, `install-pack.py --adapter claude` generates small stub `SKILL.md` pointers that work on every operating system. For other clients on macOS or Linux, symlink *the skill directory*:

```sh
mkdir -p <product>/.cursor/skills
ln -s ../../.agents/skills/write-requirements <product>/.cursor/skills/write-requirements
```

On Windows, symlinks need Developer Mode or admin rights and Git only creates them with `core.symlinks=true`; otherwise a committed symlink becomes a small text file. Prefer the client's native `.agents/skills/` discovery, a generated stub pointer, or naming `.agents/skills/<name>/SKILL.md` directly in the request. Never maintain hand-edited copies in a vendor folder. Humans do not maintain the link or stub target as a second source.
