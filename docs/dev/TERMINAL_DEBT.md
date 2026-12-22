# Terminal debt

Every place where the **end-user** experience still needs Terminal, an admin password or developer tools. All of these must be fixed (or have a guided no-terminal path) before release (Phase 9).

| # | Where | What the user would have to do | Proposed no-terminal fix | Status |
|---|---|---|---|---|
| 1 | `/setup` and `/doctor` run shell scripts through Claude Code | The creator approves a permission prompt inside Claude Code (not Terminal) the first time each script runs. The `allowed-tools` lines in the skills limit this to our two scripts | Verify in Phase 7 and Phase 9 that the prompts read clearly, or are skipped | Open |
| 2 | HyperFrames skills and FFmpeg Skill plugins are not installed by `install-core.sh` | They install through `claude plugin ...` commands, which Claude can run, but pinning them to an exact commit is not yet settled | Decide in Open Q #18, then add to `/setup` | Open |
| 3 | HyperFrames downloads Chrome on first render, only if no Chrome-type browser is installed | Nothing to type. `render-template` reuses an installed Chrome, Chromium, Edge or Brave, and `/doctor` reports which. The fallback download is not pinned or checksummed by us and is untested | Open Q #17 | Mostly fixed. Fallback open |
| 4 | Fresh-account test: Xcode Command Line Tools or Gatekeeper prompts | Unknown until tested on a clean macOS user account | Run the Phase 2 test on a new account | Open |
| 5 | Every `bin/` script (and `setup/selftest.sh`) is run by Claude from a skill | Same permission prompt as row 1, per script. Phase 5 skills must list each script in `allowed-tools`. Link downloads and `clean-up --apply` should always be confirmed by the creator in plain words before Claude adds `--yes` or `--apply` | Check the prompts read clearly in Phase 7 and 9 | Open |
| 6 | `yt-dlp` release binary runs unsigned | It is downloaded by our installer (no quarantine flag), and ran fine here. Not yet tested on a fresh account | Covered by the fresh-account test (Open Q #20) | Open |
| 7 | Phone teleprompter listens on the local network | macOS may show an "accept incoming network connections" dialog for the ShotLane Python the first time (click Allow). No Terminal. The Studio page tells the creator to expect it. Untested on a real Mac with the firewall on and on a fresh account | Phone test passed 2026-12-22 (Open Q #28 closed). The firewall prompt on a fresh account is still to check in the fresh-account test (Open Q #20) | Open |
| 8 | The monthly review needs a YouTube Studio CSV export | The creator downloads it in the browser (Content, Advanced mode, Export) and tells Claude where it is. No Terminal. The skill explains the clicks in plain words | Check the wording against the real Studio screens in Phase 8 | Open |
