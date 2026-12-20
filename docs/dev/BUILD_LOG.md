# Build log

Newest entry at the top. Claude Code adds to this through `/wrap-up` at the end of every session.

## Template

```
## YYYY-MM-DD: Phase N: <short title>
**Done:**
-
**Not done / carried over:**
-
**Versions installed / pinned:**
-
**Decisions:** (also added to DECISIONS.md)
-
**Problems / workarounds:**
-
**Next step:** <one specific first action for the next session>
```

---

## 2026-12-20: Phase 0: Builder's Claude Code setup
**Done:**
- Backed up `~/.claude/settings.json` to `~/.claude/backup-2026-12-20/` (there was no global CLAUDE.md or commands folder).
- Installed MarkItDown with `uv`, plus the `md` helper at `~/.local/bin/md` (called by full path, PATH untouched). Tested: converts next to the input, skips files already converted.
- Wrote the global `~/.claude/CLAUDE.md` (35 lines).
- Added six manual-only skills in `~/.claude/skills/`: tech-lead, audit-codebase, security-audit, debug, md, learn-repo.
- Installed the Context7 plugin (user scope).
- Cloned `anthropics/skills` to `~/reference/anthropic-skills` and `anthropics/claude-cookbooks` to `~/reference/claude-cookbooks`, with a README and `LEARNING.md`.
**Not done / carried over:**
- Fresh-session check of answer style, plan-first behaviour and `/md` (needs a new session, Jeet to run).
- Context7 sign-in (interactive `/mcp`, Jeet).
- Official `code-review` plugin skipped (multi-agent, needs a GitHub PR; a built-in `/code-review` already exists). Can add if wanted.
- shellcheck not installed yet (needed from Phase 1).
**Versions installed / pinned:**
- markitdown 0.1.10 on Python 3.12 (about 307 MB)
- Context7 plugin from the Anthropic plugin directory
- Reference repos are shallow clones (anthropic-skills 17 MB, claude-cookbooks 414 MB)
**Decisions:** (also added to DECISIONS.md)
- Builder helpers are skills, not `commands/` files, because the docs now recommend skills.
**Problems / workarounds:**
- `uv` resolved to Python 3.15 and installed markitdown 0.0.2. Fixed by reinstalling with `--python 3.12`. Pin the Python version for any other `uv tool install`.
- The `[all]` extra didn't exist on 0.0.2. It works on 0.1.10.
- I started a subagent by mistake (the project rules say none unless asked) and stopped it at once. Nothing was lost.
**Next step:** In a fresh session, confirm the global CLAUDE.md behaviour and `/md`, then run `/phase 1` (repo scaffold and profile system). Install shellcheck at the start of Phase 1.

## YYYY-MM-DD: Project created
**Done:**
- Starter kit added (project named ShotLane on 2026-12-20, previously Rollcue): CLAUDE.md, CLAUDE.local.md, .claude/settings.json, commands (/phase, /wrap-up, /privacy-check), docs/dev files.
**Next step:** Run `/phase 0` (builder's Claude setup), then `/phase 1` (repo scaffold and profile system).
