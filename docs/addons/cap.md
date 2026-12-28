# Cap (screen recorder)

Cap records your screen, microphone and (if you want) your camera. It is the easiest way to capture the raw footage for a tutorial or demo.
It is optional and off by default. ShotLane installs it for you after you agree.

**Good to know**
- Size: about 110 MB to download, about 230 MB installed.
- Licence: AGPL-3.0 (some parts MIT). That is fine for a separate app you run. ShotLane never copies or bundles its code.
- Installs to `Applications` inside your home folder. No admin password.
- ShotLane pins version 0.7.1. Cap publishes no checksum, so ShotLane checks the download against a fingerprint it worked out itself. That catches a changed file, not a bad release by Cap.
- The app is signed under an individual's name (not a company name) and passes Apple's notarization check.

**What leaves your Mac**
- In Studio Mode, signed out, with telemetry and updates off: nothing we know of. We have not watched its network traffic.
- Instant Mode and Cap Cloud upload your recording while you record. Don't use them.

## Set it up (inside Cap)
ShotLane can't click inside another app, so these steps are yours:
1. Open Cap from the Applications folder in your home folder.
2. Allow **Screen Recording** and **Microphone** when macOS asks (Camera only if you want your face on screen). macOS may ask you to quit and reopen Cap.
3. Do not sign in. Choose **Studio Mode**.
4. In Cap's settings:
   - set the recordings location to `~/ShotLane/workspace/inbox/`
   - switch off automatic updates
   - switch off telemetry in the privacy settings
5. Record, then export. The Save box opens in `inbox`. Tell Claude the `.mp4` is there.

> Screenshots for each step are still to be added.

**Tested on 0.7.1 (2026-12-28):** a 15-second test recording exported as an `.mp4` (H.264, 1664 by 1080, 60 frames per second, with audio) straight into `inbox/`.
Cap also writes its own project folder, ending in `.cap`, into the same place. It is Cap's editable copy. Don't move or edit it. The `.mp4` is the file ShotLane works on.

## Check and remove
- `/doctor` lists Cap as on when your profile has `addons: [cap]` and it is installed. It can confirm the app is there. It cannot see your settings.
- To remove it, ask Claude to remove the Cap add-on. Your videos are never touched. Cap's settings stay in `~/Library/Application Support/so.cap.desktop`. Recordings stay where you saved them. Delete them in Finder if you want them gone.

## Notes for builders
- Script: `setup/addons/cap.sh` (`info`, `install`, `check`, `remove`). Pin: `setup/versions.lock`.
- The download link is Cap's own CDN file for 0.7.1, found by following `cap.so/download/apple-silicon`. If it stops working, re-pin.
- Cap 0.6.1 and later is a native Rust app, not the older Tauri one.
