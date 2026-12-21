# Decisions

Settled decisions. Don't reopen them without asking Jeet. New entries go at the bottom.

| # | Date | Decision | Why |
|---|---|---|---|
| 1 | 2026-12-11 | End users are general influencers and creators who never use the terminal | Wider audience. The product must be driven entirely through Claude and a browser review page |
| 2 | 2026-12-11 | v1 supports macOS on Apple silicon only | Ghost Editor and mlx-whisper are Mac-only, and that's the hardware the builder can test on |
| 3 | 2026-12-11 | Distributed as a GitHub repo plus a Claude Code plugin marketplace | Standard install route for Claude Code users, versioned releases |
| 4 | 2026-12-11 | MIT licence for our code. Third-party tools are never bundled | Permissive for creators, and avoids redistribution problems with AGPL and other licences |
| 5 | 2026-12-11 | Designed to work on Claude Pro. Usage per video is measured and documented | Most creators will be on Pro |
| 6 | 2026-12-11 | AI does the judgement steps, scripts do the mechanical steps | Cost, repeatability, easier debugging |
| 7 | 2026-12-11 | No AI character or animation stage by default. AI image and video generation is an optional provider, off by default | Cost, consistency, platform policy risk |
| 8 | 2026-12-11 | HyperFrames is the default for motion graphics. Remotion is an optional add-on with a licence notice | Apache-2.0 compared with Remotion's company licence |
| 9 | 2026-12-11 | The publisher never uploads or posts. The creator uploads by hand | Platform API overhead, safety, creator control |
| 10 | 2026-12-11 | Everything installs in user space (`~/ShotLane/`), with no sudo or Homebrew | Required for the no-terminal experience |
| 11 | 2026-12-20 | Name: **ShotLane** (display), `shotlane` (repo, plugin and folder slug). Domain **shotlane.in**, used as a custom domain for GitHub Pages. Tagline: "From your first shot to your next post." | English and easy to understand worldwide. No SHOTLANE trademark at USPTO or WIPO (searched 2026-12-20). Rollcue was dropped because of an active Rollcue app (rollcue.com). Known overlap: shotlane.app is an unrelated AI storyboard product, an accepted risk that we'll monitor |
| 12 | 2026-12-20 | Approvals happen in a local **Studio** web app bound to 127.0.0.1, with checksummed approval cards. It replaces the static review page | A static HTML file can't write approvals to disk. Checksums stop approved files being changed silently (an idea from Crewcut) |
| 13 | 2026-12-20 | Adopted from the competitive review: reference teardowns, optional YouTube Data API signals, animated word captions, optional stock B-roll and music, silence removal, logo overlay, subtitle translation, a critic QA step, a phone teleprompter, a style pack and voice-learning loop, a monthly spending cap (default $0), an optional blog draft | Closes the gaps with ViralMint and Crewcut while keeping our approach. Never copy their code (ViralMint is AGPL) |
| 14 | 2026-12-20 | Not in v1: TikTok/Douyin scraping, reusing other people's footage, faceless generation by default, messaging bots, Docker, automatic uploads | Terms of service, platform policy risk, no Apple GPU access in Docker, creator control |
| 15 | 2026-12-20 | API keys for optional providers are stored in the macOS Keychain, never in files | Security. The repo is public |
| 16 | 2026-12-20 | Builder helper commands are written as skills in `~/.claude/skills/`, not as `commands/` files | The current Claude Code docs recommend skills; `commands/` still works but skills allow supporting files |
| 17 | 2026-12-20 | Copyright holder for the MIT licence is **Jeet Doshi** | Personal project built on own time and equipment. A named person is a clearer holder than "contributors" |
| 18 | 2026-12-20 | The existing public repo `JD2091/shotlane` is the canonical repo. No private repo. Its history was replaced with one fresh commit (noreply author) | The starter-kit history held employer-specific planning text and a personal email. The repo is also the plugin marketplace, so users install from it |
