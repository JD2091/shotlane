---
name: setup
description: Install ShotLane's core tools into the user's home folder, then check them, and install or remove optional app add-ons (Cap, OpenWhispr, VoiceStudio, yt-dlp). Use when the user types /setup, asks to install or repair ShotLane, or asks to add or remove one of those add-ons. The full first-run wizard (name, niche, brand) is added in a later phase.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/selftest.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/cap.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/openwhispr.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/voicestudio.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/yt-dlp.sh" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/glossary-export" *)
---

# Setup

This version installs the core tools and, when asked, the optional app add-ons. The profile wizard arrives in a later phase. If the creator only asked about an add-on, skip to "Optional add-ons".

1. Tell the creator in two sentences what will happen: ShotLane installs its tools into a `ShotLane` folder in their home folder, needs no admin password, downloads about 2 GB (the speech model is the biggest part) and takes several minutes.
2. Ask for a go-ahead before running anything.
3. Run `"${CLAUDE_PLUGIN_ROOT}/setup/install-core.sh"`. It is safe to run again, so use it for repairs too. If the creator closes the window or loses internet, running it again resumes.
4. Run `"${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" --json` and explain the result as the `doctor` skill does.
5. When the check is all OK, run `"${CLAUDE_PLUGIN_ROOT}/setup/selftest.sh" --quick` (a few minutes; it uses temporary files and never touches the creator's videos). Say in one sentence whether everything passed. If any line starts with FAIL, name it in plain words and offer to repair with step 3 once. Skip this step for a repair run that only changed one tool.
6. If the installer fails, summarise the plain-English message it printed. Do not paste logs. Offer to try once more. If it fails twice, stop and tell the creator where the log is (`~/ShotLane/logs/`).
7. If the doctor result warns that an add-on is "turned on in your profile but not installed", offer that add-on as below. Do not offer add-ons the creator has not asked for or listed.

## Optional add-ons

Each app add-on has one script, `"${CLAUDE_PLUGIN_ROOT}/setup/addons/<name>.sh"`, with `info`, `install`, `check` and `remove`, and a guide in `${CLAUDE_PLUGIN_ROOT}/docs/addons/<name>.md`.

| Name | What it is |
|---|---|
| `cap` | Screen and camera recorder that saves into the inbox |
| `openwhispr` | Voice dictation with a local speech model |
| `voicestudio` | Local voiceover in the creator's own cloned voice (about 10 GB with its models) |
| `yt-dlp` | Downloads a reference video from a link, for study only (`/teardown` also offers it) |

To install one:
1. Run `<name>.sh check`. If it passes, say it is already installed and stop.
2. Run `<name>.sh info` and tell the creator, in plain words: what it does, the download size, the licence, and what leaves their Mac. Ask for a clear yes.
3. Only after a yes, run `<name>.sh install`. It is safe to run again. If it fails, give its plain message and offer one retry. If it fails twice, stop.
4. For an app (Cap, OpenWhispr, VoiceStudio), walk the creator through the "Set it up" steps in the guide, one step at a time. ShotLane can't click inside another app, so those steps are theirs. For OpenWhispr, run `"${CLAUDE_PLUGIN_ROOT}/bin/glossary-export"` first and give the creator the file path it prints for the glossary import step. For VoiceStudio, see "VoiceStudio" below.
5. Offer to add the name to `addons:` in `~/ShotLane/workspace/profile/profile.yaml`, so `/doctor` shows it. Change only that list, and only after they agree.

To remove one: say what will be removed (the guide's "Check and remove" section), ask for a yes, run `<name>.sh remove`, then offer to take the name out of `addons:`. Their videos are never touched.

## VoiceStudio

- Say plainly before installing: the default voice model is **non-commercial**. If the creator earns money from videos, they must pick a model with a commercial licence (the guide lists candidates) and read its licence in VoiceStudio's Model Manager.
- Only the creator's **own** voice. Never help clone anyone else's voice, even with a claim of permission.
- After their in-app steps, offer to fill the profile's `voice:` block (`source: local-model`, `local_model`, `local_voice`, `model_licence`) with the values they tell you. Change only those keys, and only after they agree. Write the licence exactly as they read it; never fill it in yourself.

Rules:
- Never use sudo or ask for an admin password.
- Never edit the creator's PATH or shell settings.
- Never install an add-on without the creator's yes in this conversation.
- Follow the pipeline rules in `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` for anything beyond installing.
