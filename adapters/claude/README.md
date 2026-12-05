# Claude Code

Install the pack first. Start from the product repo root for the following setup.

Claude Code can load `AGENTS.md` directly in versions and sessions that support it. If the session uses `CLAUDE.md` for project instructions, add the `@AGENTS.md` import from [CLAUDE.md](CLAUDE.md) to the existing file or use that single line to create it. Preserve any existing instructions. Confirm the shared instructions loaded in the session. [Claude Code project instructions](https://code.claude.com/docs/en/memory#agentsmd)

Claude Code discovers project skills in `.claude/skills/`. On a filesystem that supports symbolic links, link each installed skill from the shared location. Existing Claude skills stay in place for collision review.

```sh
mkdir -p .claude/skills
for skill in .agents/skills/*; do
  [ -f "$skill/SKILL.md" ] || continue
  name="${skill##*/}"
  link=".claude/skills/$name"
  if [ -e "$link" ] || [ -L "$link" ]; then
    printf 'Review existing skill: %s\n' "$link"
  else
    ln -s "../../$skill" "$link" || break
  fi
done
```

Open a session, accept workspace trust if appropriate, and check that `/start-project` or `/shape-work` appears. Ask which `SKILL.md` was loaded and confirm the link resolves to the intended installed revision. If your workspace cannot use links, explicitly name `.agents/skills/<name>/SKILL.md` in the request and record manual loading in the pilot. [Claude Code project skills](https://code.claude.com/docs/en/skills#choose-where-skills-load)
