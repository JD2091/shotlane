---
name: setup
description: Install ShotLane's core tools into the user's home folder, then check them. Use when the user types /setup or asks to install or repair ShotLane. The full first-run wizard (name, niche, brand, add-ons) is added in a later phase.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/selftest.sh" *)
---

# Setup

This version installs the core tools only. The profile wizard arrives in a later phase. Optional add-ons (for example yt-dlp, for downloading a reference video from a link) are not installed here: `/teardown` offers them when needed, and each one needs the creator's own yes.

1. Tell the creator in two sentences what will happen: ShotLane installs its tools into a `ShotLane` folder in their home folder, needs no admin password, downloads about 2 GB (the speech model is the biggest part) and takes several minutes.
2. Ask for a go-ahead before running anything.
3. Run `"${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh"`. It is safe to run again, so use it for repairs too. If the creator closes the window or loses internet, running it again resumes.
4. Run `"${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" --json` and explain the result as the `doctor` skill does.
5. When the check is all OK, run `"${CLAUDE_PLUGIN_ROOT}/setup/selftest.sh" --quick` (a few minutes; it uses temporary files and never touches the creator's videos). Say in one sentence whether everything passed. If any line starts with FAIL, name it in plain words and offer to repair with step 3 once. Skip this step for a repair run that only changed one tool.
6. If the installer fails, summarise the plain-English message it printed. Do not paste logs. Offer to try once more. If it fails twice, stop and tell the creator where the log is (`~/ShotLane/logs/`).

Rules:
- Never use sudo or ask for an admin password.
- Never edit the creator's PATH or shell settings.
- Follow the pipeline rules in `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` for anything beyond installing.
