---
name: yt-signals
description: Turn on the optional YouTube data provider and pull real numbers for channels the creator picks, flagging outlier videos for idea discovery. Use when the creator asks for real competitor or trend data, or to study which videos beat their channel's usual views.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/yt-signals" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/keychain" has *)
---

# yt-signals (optional provider, off by default)

Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first. Never show, ask for or repeat an API key in the chat.

1. **Say what it does and what leaves the Mac** before anything else: the channel handles the creator gives are sent to Google; nothing else. It is free (about 3 of the key's 10,000 daily units per channel).
2. **Check it is on.** `keychain has youtube-api-key`. If there is no key, walk the creator through it in plain steps:
   1. Go to the Google Cloud console and make a project (a name like "ShotLane" is fine).
   2. Turn on **YouTube Data API v3** for it (link on the Studio Keys page).
   3. Create an **API key** (Credentials, Create credentials, API key). No sign-in method or billing is needed.
   4. Open the Studio (`/studio`), go to **Keys**, paste it into the YouTube card and save.
   Tell them to paste it there, not into the chat.
3. **Switch it on:** `youtube` must be in `providers:` in `~/ShotLane/workspace/profile/profile.yaml`. With the creator's OK, add it.
4. **Ask for 3 to 10 channels** (handles like `@somechannel`) and, if they want, their own handle for `--own`.
5. **Run** `yt-signals --channel @a --channel @b ...`. It saves `ideas/signals/youtube-YYYY-MM-DD.csv`. Report the line it prints (channels, videos, outliers).
6. **Hand over to idea discovery.** Outliers (3 times or more the channel's median views, and at least 3 days old) are the signal. Copy the numbers from the CSV, never work them out. Then follow `${CLAUDE_PLUGIN_ROOT}/skills/idea-discovery/SKILL.md`.

If it says the key was refused or the daily limit is used up, say so plainly and point to the Keys page. Do not retry more than once.
