# Add-ons

An add-on is something optional the creator can turn on. Nothing here is installed by default.

Two kinds:

- **Providers** are online services with a key (YouTube data, Pexels, Pixabay). They are listed in `../providers.json`.
  The key is saved on the Studio's **Keys** page (macOS Keychain, never a file). The profile's `providers:` list switches each one on.
  Every paid provider must call `bin/spend-check` first (the default monthly cap is $0).
- **Apps** (yt-dlp, Ghost Editor, Cap, OpenWhispr, VoiceStudio) get one script each here: `setup/addons/<name>.sh`.
  The profile's `addons:` list switches each one on.

## Contract for an app add-on script

Source `_common.sh` and finish with `addon_main <name> info_fn install_fn check_fn remove_fn "$@"`.

| Command | What it does |
|---|---|
| `info` | Prints, in plain English: what it does, size, licence, what leaves the Mac, and the pinned version |
| `install` | Installs into `~/ShotLane/addons/<name>/` (or guides the creator through a `.dmg`). Safe to run again. No sudo, no PATH changes. Downloads are checked against a pinned SHA-256 (`verify_sha256`). On success it writes `~/ShotLane/addons/<name>/installed` |
| `check` | Read-only. Exit 0 if it works |
| `remove` | Removes only what the add-on installed. Never touches the creator's videos |

`/doctor` shows an add-on as **on** when the profile lists it and the `installed` marker exists. Listed but not installed is a warning.

Before pinning any add-on: read its install steps, scripts and skill files in full (they run with Claude Code's permissions), confirm the licence at the pinned version, and add it to `LICENSES.md`.
