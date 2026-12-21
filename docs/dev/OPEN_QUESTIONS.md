# Open questions

| # | Question | Needed by | Owner | Status |
|---|---|---|---|---|
| 1 | ~~Project name~~ **Decided: ShotLane.** Done: GitHub org, domain shotlane.in, USPTO and WIPO searches (clear). To do: IP India trademark search (classes 9 and 42), npm name, social handles (@shotlane). Monitor shotlane.app (an unrelated AI storyboard product) for confusion | Now | Jeet | In progress |
| 2 | ~~Rules on publishing product demos~~ Dropped: personal project, no employer rules apply | n/a | n/a | Closed |
| 3 | Remotion licence position (affects Claude Shorts and the Remotion add-on for commercial creators) | Phase 6 | Jeet | Open |
| 4 | Exact no-terminal way to add the marketplace and install the plugin from the Claude desktop app | Phase 9 | Claude Code (verify) | Open |
| 5 | Apple Developer account for notarising a helper app, if one is needed | Phase 9 | Jeet | Open |
| 6 | Brand kit for the tech-demo profile (colours, font, logo) | Phase 1 | Jeet | Open |
| 7 | Beta testers in 2–3 non-tech niches | Phase 10 | Jeet | Open |
| 8 | Languages beyond English in v1? | Phase 7 | Jeet | Open |
| 9 | ~~Copyright holder name for the LICENSE file~~ **Decided: Jeet Doshi** | Phase 1 | Jeet | Closed |
| 10 | Automatic YouTube upload with approval cards in v2? | After v1 | Jeet | Open |
| 11 | Re-check competitors (Crewcut, ViralMint, others) before launch and sharpen how we're different | Phase 11 | Claude Code | Open |
| 12 | Install the official `code-review` plugin? It uses multiple agents, which conflicts with the no-subagents rule | Phase 1 | Jeet | Open |
| 13 | Context7 sign-in (run `/mcp` in an interactive session) | Phase 1 | Jeet | Open |
| 14 | ~~Where do the Appendix A rules ship?~~ **Decided: shared file `skills/_shared/pipeline-rules.md`** (Decision 19). The stage skills point to it when they are written in Phase 5 | Phase 2 | n/a | Closed |
| 15 | ~~Git email~~ **Done: noreply address set globally** (Decision 22) | Next commit | n/a | Closed |
| 16 | claude.ai refuses plugins with files in `bin/`. Fine for the macOS Claude Code target, but confirm before any claude.ai plan | Phase 9 | Claude Code (verify) | Open |
| 17 | HyperFrames (puppeteer-core) is expected to download a Chrome build on first render. Check the source, size and licence, and whether we can pin and checksum it or install it ourselves | Phase 2 or 4 | Claude Code (verify) | Open |
| 18 | The HyperFrames skills and FFmpeg Skill install as Claude Code plugins. Docs confirm `marketplace add owner/repo#ref` pins a marketplace, and a plugin entry in a marketplace can carry `ref` and `sha`. Still to decide: do we list them in our own marketplace.json (with sha), and who runs the install in `/setup`? | Phase 2 or 7 | Claude Code (verify) | Open |
| 19 | ~~`mlx-whisper` pulls in `torch`~~ **Decided: accept the install size for v1** (Decision 26) | Phase 3 | n/a | Closed |
| 20 | **Fresh-account test of Phase 2** (new empty macOS user, Claude desktop app only, no Terminal): does it install with no password, and can Claude Code be started from the desktop app? Deferred by Jeet to a later user-testing session | Before release (Phase 8 or 9) | Jeet | Open |
| 21 | Loudness lands about 1.5 to 2 dB under -14 LUFS on the synthetic sample (-15.8), because the true-peak limit (-1.5 dB) stops the gain. The self-test accepts within 2.5 dB. Check on real recordings in Phase 8, and decide whether to relax the peak limit | Phase 8 | Claude Code (verify) | Open |
| 22 | `thumbnail` is a placeholder until the HyperFrames `thumbnail` template exists (Phase 4). It reports that and exits with code 3 | Phase 4 | Claude Code | Open |
| 23 | `fetch-reference` with a real link is untested (no third-party video was downloaded). Only the notice, the `--yes` gate and the file route are tested. The yt-dlp binary starts and reports its version | Phase 8 | Jeet | Open |
| 24 | The `published` marker file (Decision 29) must be written by the Publisher stage in Phase 5 | Phase 5 | Claude Code | Open |
