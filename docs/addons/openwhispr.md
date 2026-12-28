# OpenWhispr (voice dictation)

Press a key, speak, and your words are typed where your cursor is. Useful for first drafts of scripts, captions and post copy.
It is optional and off by default. ShotLane installs it for you after you agree.

**Good to know**
- Size: about 375 MB to download, about 900 MB installed, plus a speech model (0.1 to 1.6 GB, your choice).
- Licence: MIT (free for personal and commercial use). The Mac app is signed and notarized by Gizmo Labs Inc.
- Installs to `Applications` inside your home folder. No admin password.
- ShotLane pins version 1.12.8 and checks the download against a fingerprint before installing.

**What leaves your Mac**
- With a local speech model and no sign-in: nothing about your voice.
- OpenWhispr's default is its own cloud service, which sends your voice to its servers. Do not choose it.
- The app checks GitHub for app updates unless you switch that off in Settings, System (found the switch there on 1.12.8). It also downloads a model when you pick one. In version 1.12.8 the Privacy page shows usage analytics and model-list updates off by default.

## Set it up (inside OpenWhispr)
ShotLane can't click inside another app, so these steps are yours:
1. Open OpenWhispr from the Applications folder in your home folder.
2. Allow the **Microphone** and **Accessibility** permissions when macOS asks. Accessibility is what lets it type for you.
3. Pick a **local** speech model (for example Whisper or Parakeet) and let it download. Do not sign in.
4. In Settings, **Privacy & Data**, check that Sync, Leaderboard, Usage analytics and Model list updates are all **off**. In version 1.12.8 they are off by default. Data Retention keeps your dictation history on your Mac only. Shorten Transcript Retention, or switch Data Retention off, if you don't want that history kept.
5. In Settings, **System**, switch off automatic updates, because ShotLane pins a tested version.
6. Add your glossary words so your names and product terms are spelled right. Open **Settings, System, Import Hub** and use the **Dragon NaturallySpeaking** row, **Choose file**, with a plain text file that has one word or phrase per line (the correct spellings only, not the `wrong => Right` lines). ShotLane makes this file for you from your glossary (`bin/glossary-export`, run by `/setup`): it is `glossary-words.txt` in your profile folder. Ask Claude to make it again after you change your glossary. Tested on version 1.12.8 with 6 terms: they imported, and "FFmpeg" and "HyperFrames" were typed correctly in a dictation. Skip the macOS Text Replacements "Quick import": it would pull in your personal Mac text shortcuts.

> Screenshots for each step are still to be added.

## Check and remove
- `/doctor` lists OpenWhispr as on when your profile has `addons: [openwhispr]` and it is installed. It can confirm the app is there. It cannot see your settings, so step 3 to 5 are on you.
- To remove it, ask Claude to remove the OpenWhispr add-on. Your videos are never touched. Its own settings and models stay in `~/Library/Application Support/OpenWhispr`: delete that folder in Finder to clear them.

## Notes for builders
- Script: `setup/addons/openwhispr.sh` (`info`, `install`, `check`, `remove`). Pin: `setup/versions.lock`.
- We use the release `.zip`, not the `.dmg`, because it needs no disk-image mounting (Decision 66).
