# ShotLane (repo: shotlane)

*From your first shot to your next post.* Website: shotlane.in (GitHub Pages)

Open-source kit that takes a creator from **raw recordings → published videos**, with AI helping at every stage (idea → script → edit → publish → analytics). It ships as a **Claude Code plugin** plus a GitHub repo that is its own plugin marketplace.

## Who it's for (this shapes every decision)
- **End users:** general influencers and creators. **Non-technical, and never using the terminal.**
- **Platform v1:** macOS on Apple silicon only. Plan: Claude **Pro** or higher.
- **Builder:** Jeet. He can use the terminal during development, but the product must never require it.
- **Test case:** Jeet's own software tutorial and demo videos, using the `profiles/tech-demo/` profile. It is only an example. Never hard-code anything creator-specific outside that profile.

## Where things are
- Full build plan (phases, product design, pipeline rules): `docs/dev/build-plan.md`. **Read only the section for the current task, not the whole file.**
- Progress and handoff between sessions: `docs/dev/BUILD_LOG.md`. **Read it at the start of every session.**
- Places the product still needs the terminal: `docs/dev/TERMINAL_DEBT.md`
- Decisions already made (don't reopen them without asking): `docs/dev/DECISIONS.md`
- Open questions: `docs/dev/OPEN_QUESTIONS.md`
- Layout: `skills/` (one per stage plus setup and doctor), `commands/`, `bin/` (scripts), `studio/` (local web app, 127.0.0.1 only: projects, approval cards, teleprompter), `templates/` (HyperFrames), `presets/`, `profiles/`, `setup/` (installer, add-ons, versions.lock, doctor), `examples/`, `docs/`

## How to work
1. **One phase (or one task) per session.** Start by reading BUILD_LOG.md and the relevant section of the build plan, then give a short plan and wait for my OK before building.
2. Finish each session with `/wrap-up`, which updates BUILD_LOG.md (done, versions, decisions, problems, next step).
3. **AI where it adds judgement, code where it adds reliability.** Mechanical steps (cutting, encoding, captions, export) are scripts in `bin/`. Claude handles ideas, scripts, clip choice, fixing captions and post copy.
4. Before adding a dependency or tool: propose its source, licence and size, and why it's needed. Wait for OK.
5. Check plugin, skill and MCP formats against the **current official Claude Code docs** (use Context7 or the docs). Never guess manifest fields or CLI flags.
6. Follow `~/reference/anthropic-skills` patterns when writing skills: short SKILL.md, details in reference files, scripts kept separate.

## Product rules (never break these)
- **No terminal for end users.** Everything is driven by `/setup`, `/new-video`, `/doctor` and the local Studio page in the browser (127.0.0.1 only). If you add anything that needs the terminal, log it in TERMINAL_DEBT.md.
- **No sudo, no admin password, no Homebrew requirement.** Install into `~/ShotLane/` (user space) from pinned, checksum-verified official downloads (`setup/versions.lock`). Never touch the user's PATH or shell config files.
- Installers and scripts must be **safe to re-run** (idempotent). They print plain-English results and log details to `~/ShotLane/logs/`.
- **Never bundle third-party code.** Install each tool from its own source and record its licence in `LICENSES.md` (watch for AGPL, CC-BY-NC models and the Remotion company licence).
- **No telemetry.** The pipeline never uploads, posts or schedules anything for the creator.
- User content lives in `~/ShotLane/workspace/`, never inside the plugin.
- All creator-specific settings come from the profile (`profile.yaml`, `brand.json`, `glossary.txt`). Never hard-code them.

## Repo hygiene (this repo will be public)
- No personal details, customer names, customer data, employer or third-party internal material, API keys or `.env` contents in code, commits, docs, examples or tests. Personal context lives in `CLAUDE.local.md`, which is gitignored.
- Media files and models are never committed (see `.gitignore`). Sample assets must be royalty-free or recorded by Jeet.
- Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`). Small commits. **Never push, make the repo public or rewrite history without asking.**

## Code conventions
- Shell: `bash` with `set -euo pipefail`, and `shellcheck`-clean. Python 3.12 in `~/ShotLane/.venv`, managed with `uv`. Node 22+ only where a tool needs it.
- Every script in `bin/` has `--help`, takes paths as arguments and never deletes anything in `raw/` or `inbox/`.
- Tests: `setup/selftest.sh` runs the whole pipeline on `examples/sample-assets/`. Run it before saying a phase is done.

## Usage (Pro plan)
- No subagents or parallel agents unless I ask. No long autonomous loops.
- Search large files (`rg`) rather than reading them whole. Convert PDF, Office and other documents with `md` (MarkItDown) before reading them.
- If something fails twice, stop and show me the error.

## Definition of done (for any phase)
Works on a fresh macOS user account with no developer tools, `setup/selftest.sh` passes, docs are updated, TERMINAL_DEBT.md is updated, BUILD_LOG.md has the entry, and nothing personal or secret is in the diff.
