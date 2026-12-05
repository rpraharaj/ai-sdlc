# Claude Code

Install the pack first. Start from the product repo root for the following setup.

Claude Code can load `AGENTS.md` directly in versions and sessions that support it. If the session uses `CLAUDE.md` for project instructions, add the `@AGENTS.md` import from [CLAUDE.md](CLAUDE.md) to the existing file or use that single line to create it. Preserve any existing instructions. Confirm the shared instructions loaded in the session. [Claude Code project instructions](https://code.claude.com/docs/en/memory#agentsmd)

Claude Code discovers project skills in `.claude/skills/`. Install with `--adapter claude` and the installer writes `CLAUDE.md` when absent plus one generated stub `.claude/skills/<name>/SKILL.md` per installed skill. A stub copies only the skill's `name` and `description` and tells Claude to read `.agents/skills/<name>/SKILL.md`. Stubs are plain files, so they work the same on macOS, Linux, and Windows (no symlinks or Developer Mode needed) and survive any Git checkout. Existing Claude skills stay in place for collision review.

Do not edit stubs. After an update changes the skill set or a description, refresh them from the pinned `ai-sdlc` source; this also replaces older pack symlinks with stubs:

```sh
python3 scripts/install-pack.py <product-repo> --plan-update --adapter claude --apply
```

`pack-doctor` reports stale or orphaned stubs (`ADAPTER_STUB_STALE`, `ADAPTER_STUB_ORPHANED`) and symlinks that were checked out as plain files (`ADAPTER_LINK_CHECKED_OUT_AS_FILE`).

Open a session, accept workspace trust if appropriate, and check that `/start-project` or `/shape-work` appears. Ask which `SKILL.md` was loaded and confirm it followed the stub to `.agents/skills/<name>/SKILL.md` at the intended installed revision. If a skill still does not appear, explicitly name `.agents/skills/<name>/SKILL.md` in the request and record manual loading in the pilot. [Claude Code project skills](https://code.claude.com/docs/en/skills#choose-where-skills-load)
