# Terminal debt

Every place where the **end-user** experience still needs Terminal, an admin password or developer tools. All of these must be fixed (or have a guided no-terminal path) before release (Phase 9).

| # | Where | What the user would have to do | Proposed no-terminal fix | Status |
|---|---|---|---|---|
| 1 | `/setup` and `/doctor` run shell scripts through Claude Code | The creator approves a permission prompt inside Claude Code (not Terminal) the first time each script runs. The `allowed-tools` lines in the skills limit this to our two scripts | Verify in Phase 7 and Phase 9 that the prompts read clearly, or are skipped | Open |
| 2 | HyperFrames skills and FFmpeg Skill plugins are not installed by `install-core.sh` | They install through `claude plugin ...` commands, which Claude can run, but pinning them to an exact commit is not yet settled | Decide in Open Q #18, then add to `/setup` | Open |
| 3 | HyperFrames downloads Chrome on first render | Nothing to type, but the download is not pinned or checksummed by us | Open Q #17 | Open |
| 4 | Fresh-account test: Xcode Command Line Tools or Gatekeeper prompts | Unknown until tested on a clean macOS user account | Run the Phase 2 test on a new account | Open |
