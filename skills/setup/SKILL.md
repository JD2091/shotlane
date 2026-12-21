---
name: setup
description: Install ShotLane's core tools into the user's home folder, then check them. Use when the user types /setup or asks to install or repair ShotLane. The full first-run wizard (name, niche, brand, add-ons) is added in a later phase.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" *)
---

# Setup

This version installs the core tools only. The profile wizard arrives in a later phase.

1. Tell the creator in two sentences what will happen: ShotLane installs its tools into a `ShotLane` folder in their home folder, needs no admin password, downloads about 2 GB (the speech model is the biggest part) and takes several minutes.
2. Ask for a go-ahead before running anything.
3. Run `"${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh"`. It is safe to run again, so use it for repairs too. If the creator closes the window or loses internet, running it again resumes.
4. Run `"${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" --json` and explain the result as the `doctor` skill does.
5. If the installer fails, summarise the plain-English message it printed. Do not paste logs. Offer to try once more. If it fails twice, stop and tell the creator where the log is (`~/ShotLane/logs/`).

Rules:
- Never use sudo or ask for an admin password.
- Never edit the creator's PATH or shell settings.
- Follow the pipeline rules in `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` for anything beyond installing.
