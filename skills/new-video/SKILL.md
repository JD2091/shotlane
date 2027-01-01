---
name: new-video
description: Start a new video project, bring the creator's recordings in from the inbox, and begin the pipeline at the right stage. Use when the user types /new-video or says they want to make a new video.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/new-video" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# New video

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first.
2. If `~/ShotLane/workspace/profile/` doesn't exist, ask the creator to run `/setup` first and stop.
3. Ask for a short name for the video (lowercase letters, numbers and dashes, like `my-first-reel`) and what it's about, in their own words.
4. Tell them recordings go in the `inbox` folder of their ShotLane workspace (offer to open it). Then run `"${CLAUDE_PLUGIN_ROOT}/bin/new-video" <name>` (or `--all` if they say every file is for this video). It copies, checks and only then removes from the inbox. Recordings from Cap are named by date, not by video, so a plain run may report "Nothing was moved" and list the files: show the creator that list, ask which belong to this video, then re-run with `--all` or `--match <text from the name>`.
5. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` and read its next step and notes. Then decide the starting stage:
   - no recording yet → director (brief and shot checklist), then writer, then the teleprompter (`/studio`)
   - a recording and no script → director, then writer (script from what was said)
   - a script already → straight to the Studio script card
   - one long recording to make Shorts from → the `shorts` skill (no brief or script needed first)
6. Open the Studio (`"${CLAUDE_PLUGIN_ROOT}/bin/studio"`) when something needs their approval, and say what is waiting.

Rules:
- Never delete anything in `raw/` or `inbox/`.
- Don't type terminal commands for the creator. Offer to open folders for them.
