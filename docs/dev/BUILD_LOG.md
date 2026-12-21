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

## 2026-12-20: Phase 1: Repo scaffold and profile system
**Done:**
- Repo scaffold from build-plan §1.3 (skills, commands, bin, studio, templates, presets, setup, examples, docs). Empty folders hold a `.gitkeep`.
- `.claude-plugin/plugin.json` and `marketplace.json` (version 0.1.0), written from the current docs. `claude plugin validate` passes. The plugin loads with `claude --plugin-dir .` and shows `shotlane:setup` and `shotlane:doctor` (placeholder skills).
- MIT `LICENSE` (holder: Jeet Doshi), `README.md`, `LICENSES.md` and `PRIVACY.md` (headings only).
- `profiles/_template/` (profile.yaml with plain-English comments, brand.json, glossary.txt, prerecord-checklist.md) and `profiles/tech-demo/` (Appendix B).
- `bin/new-workspace`: shellcheck-clean, has `--help`, safe to re-run, tested twice against a temp folder.
- Removed employer-specific wording from `.claude/commands/`.
- Privacy scan of the tree and of the whole history. Found the old starter-kit history already public (employer-specific planning text, a personal email in commits). Replaced it with one fresh commit (`e1ca705`, GitHub noreply author) and force-pushed. Verified on the remote.
**Not done / carried over:**
- Brand kit for `tech-demo` (colours, font, logo) is still empty (Open Q #6).
- Old commit SHAs may stay reachable on GitHub, and in existing forks or clones, for a while. Contact GitHub Support if a purge is wanted.
- Local branch `backup/pre-fresh-history` holds the old history. Never push it. Delete it when no longer needed.
- Future commits still use the personal email unless git is set to the noreply address (Open Q #15).
- Product rules (Appendix A) must ship inside skills, because a root CLAUDE.md is not loaded as plugin context. Not changed yet (see Open Q #14).
- `setup/selftest.sh` does not exist yet (later phase), so it was not run.
- Fresh-session check from Phase 0 and Context7 sign-in (Open Q #13) still open.
**Versions installed / pinned:**
- shellcheck 0.12.0 (darwin aarch64, GPL-3, used as a separate tool, not bundled) in `~/.local/bin/`. SHA-256 matched GitHub's published digest (`4ea9ce68...c11a`). The tarball is about 6 MB.
**Decisions:** (also added to DECISIONS.md)
- Copyright holder is Jeet Doshi. The existing public repo `JD2091/shotlane` is the canonical repo (no private repo). The public history was replaced by one fresh commit.
**Problems / workarounds:**
- `~/.local/bin` is not on PATH, so call shellcheck and `claude` by full path.
- A VS Code `git pull` failed with "divergent branches" after the history rewrite. This is expected. Never pull or sync, only force-push the fresh branch.
- The validator warns that claude.ai refuses plugins with files in `bin/`. It doesn't affect the macOS Claude Code target.
**Next step:** Phase 2 (core installer plus doctor). Start by reading its section of the build plan, and settle Open Q #14 (where the Appendix A rules ship) first.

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
