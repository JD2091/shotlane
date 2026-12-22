# Open questions

| # | Question | Needed by | Owner | Status |
|---|---|---|---|---|
| 1 | ~~Project name~~ **Decided: ShotLane.** Done: GitHub org, domain shotlane.in, USPTO and WIPO searches (clear). To do: IP India trademark search (classes 9 and 42), npm name, social handles (@shotlane). Monitor shotlane.app (an unrelated AI storyboard product) for confusion | Now | Jeet | In progress |
| 2 | ~~Rules on publishing product demos~~ Dropped: personal project, no employer rules apply | n/a | n/a | Closed |
| 3 | Remotion licence position. **Narrowed 2026-12-22 (Decision 57):** Claude Shorts' Remotion render stage is replaced by `bin/render-short`, so add-on 2 no longer needs Remotion. Facts: Remotion is free for individuals and for-profit organisations of up to 3 people; larger ones need a Company License ($25 per seat per month, or $0.01 per render with a $100 monthly minimum). **Still open:** the Remotion skills add-on (add-on 6), (Claude Shorts will not be installed: Decision 58) | Phase 6 | Jeet | Partly answered |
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
| 17 | HyperFrames downloads its own Chrome only when no Chrome-type browser is installed. We reuse an installed one (Decision 32), so this is rare. Still to check: the size, source and licence of the fallback download, and test it on a Mac with no browser | Phase 9 | Claude Code (verify) | Narrowed |
| 18 | The HyperFrames skills and FFmpeg Skill install as Claude Code plugins. Docs confirm `marketplace add owner/repo#ref` pins a marketplace, and a plugin entry in a marketplace can carry `ref` and `sha`. Still to decide: do we list them in our own marketplace.json (with sha), and who runs the install in `/setup`? | Phase 2 or 7 | Claude Code (verify) | Open |
| 19 | ~~`mlx-whisper` pulls in `torch`~~ **Decided: accept the install size for v1** (Decision 26) | Phase 3 | n/a | Closed |
| 20 | **Fresh-account test of Phase 2** (new empty macOS user, Claude desktop app only, no Terminal): does it install with no password, and can Claude Code be started from the desktop app? Deferred by Jeet to a later user-testing session | Before release (Phase 8 or 9) | Jeet | Open |
| 21 | Loudness lands about 1.5 to 2 dB under -14 LUFS on the synthetic sample (-15.8), because the true-peak limit (-1.5 dB) stops the gain. The self-test accepts within 2.5 dB. Check on real recordings in Phase 8, and decide whether to relax the peak limit | Phase 8 | Claude Code (verify) | Open |
| 22 | ~~`thumbnail` placeholder~~ **Done in Phase 4**: `bin/thumbnail` renders both sizes | Phase 4 | n/a | Closed |
| 23 | `fetch-reference` with a real link is untested (no third-party video was downloaded). Only the notice, the `--yes` gate and the file route are tested. The yt-dlp binary starts and reports its version | Phase 8 | Jeet | Open |
| 24 | ~~The `published` marker file must be written by the Publisher stage~~ **Done in 5b:** `bin/mark-published`, run by the publisher only after the creator says they posted (Decision 49) | Phase 5b | n/a | Closed |
| 25 | **Fixed by Decision 36** (dedup off). Remaining: is the ~88 px strip caused by using the system Chrome and not HyperFrames' own headless browser? Untested, because it needs a browser download. Also worth reporting upstream (HyperFrames 0.10.56). Re-check after any HyperFrames version bump | Phase 9 | Claude Code (verify) | Narrowed |
| 26 | Template look is a first pass: layout and type were checked on stills only. Needs Jeet's taste on the real brand kit (Open Q #6), and the portrait 9:16 video path was only checked with the lower-third and captions tests | Phase 8 | Jeet | Open |
| 27 | HyperFrames kept its own config in `~/.hyperframes/` with telemetry enabled (created by the CLI on first use, before we set the opt-out). We opt out per render with environment variables. Should the installer also run `hyperframes telemetry disable`? | Phase 7 | Jeet | Open |
| 28 | ~~Teleprompter on a real phone is untested.~~ **Closed 2026-12-22 (Decision 46).** Jeet tried it on a real phone and it worked (QR scan, reading, speed, one-time link). Likely cause of the one-off 5 s hang removed in code (reverse-DNS lookup at start-up); it was never reproduced, so unconfirmed. The firewall prompt on a fresh account stays under Open Q #20 | Phase 5a check | Jeet (phone) | Closed |
| 29 | ~~Studio page look and flow were not checked in a browser by eye.~~ **Closed 2026-12-22.** Jeet checked it in Chrome: project list and "needs you" marker, script and cut cards, video playback and seeking, editing the script (keeps `script.original.md`), request changes needs a note, and an approval voids when a reviewed file changes. All passed. One bug found and fixed (`[object HTMLElement]` in the "You are reviewing" line). Not checked: Safari or Firefox, narrow windows | Phase 5a check | Jeet | Closed |
| 30 | ~~Tesseract for the critic~~ **Closed 2026-12-22: macOS Vision through PyObjC replaces it (Decision 47).** Tested: reads sample text correctly | Phase 5b | n/a | Closed |
| 31 | `analytics-stats` checked against a real YouTube Studio CSV (Dec 2026): column names fixed, Shorts (60 s or less) split out, undated and under-1000-impression videos left out of rankings. **Still open:** per-video audience-retention export format (the content CSV has none) | Phase 8 | Jeet (retention export) | Partly answered |
| 32 | `fetch-reference` with a real link is still untested. The file route and `teardown-stats` were tested on a 17.7-minute clip (transcribe plus scene detection took about 1 minute) | Phase 8 | Jeet | Open (see #23) |
