#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# Add-on: OpenWhispr (voice dictation: press a key, speak, text appears where you type). Optional, off by default.
# Puts OpenWhispr.app in ~/Applications (no admin password) and a marker in ~/ShotLane/addons/openwhispr/.
# No sudo, no PATH changes. Safe to run again. It never changes OpenWhispr's own settings: the creator does that
# (the steps are printed at the end of install and in docs/addons/openwhispr.md).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/addons/_common.sh
. "$SCRIPT_DIR/_common.sh"

# Tests may swap in a local file (never in normal use: it needs SHOTLANE_ADDON_TEST=1).
t_ver="${OPENWHISPR_VERSION:-}" t_url="${OPENWHISPR_URL:-}" t_sha="${OPENWHISPR_SHA256:-}"
# shellcheck source=setup/versions.lock
. "$SCRIPT_DIR/../versions.lock"
if [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] && [ -n "$t_url" ]; then
  OPENWHISPR_VERSION="$t_ver" OPENWHISPR_URL="$t_url" OPENWHISPR_SHA256="$t_sha"
fi

APPS_DIR="${SHOTLANE_APPS_DIR:-$HOME/Applications}"
APP_PATH() { printf '%s/OpenWhispr.app' "$APPS_DIR"; }
app_version() { /usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$(APP_PATH)/Contents/Info.plist" 2>/dev/null || true; }

guide_text() {
  cat <<TXT

Set it up (this is done inside OpenWhispr, ShotLane can't click for you):
  1. Open OpenWhispr from your Applications folder (the one in your home folder).
  2. When it asks, allow the Microphone and Accessibility permissions.
     (Accessibility lets it type the words where your cursor is.)
  3. Choose a LOCAL speech model (for example Whisper or Parakeet) and let it download.
     Do not sign in and do not pick a cloud option: cloud dictation sends your voice to a server.
  4. Settings > Privacy & Data: check that Sync, Leaderboard, Usage analytics and Model list updates are OFF
     (they were off by default in version 1.12.8). Data Retention only keeps history on your Mac.
  5. If you see an automatic-update option, switch it off. ShotLane pins version $OPENWHISPR_VERSION.
  6. Custom dictionary: Settings > System > Import Hub > "Dragon NaturallySpeaking" > Choose file, with a text
     file of your glossary words (one per line, correct spellings only). Do not use the macOS Text Replacements
     "Quick import": it pulls in your personal Mac shortcuts.
TXT
}

info_fn() {
  cat <<TXT
OpenWhispr (voice dictation)
  What it does: press a key, speak, and the words are typed where your cursor is. Handy for scripts and notes.
  Size: about 375 MB to download, about 800 MB installed, plus 0.1 to 1.6 GB for each speech model you choose.
  Licence: MIT. ShotLane does not bundle it. The Mac app is signed and notarized by Gizmo Labs Inc.
  What leaves your Mac: nothing if you choose a local model and do not sign in. Its default is
        "OpenWhispr Cloud", which sends your voice to its servers, so follow the setup steps. It also
        checks GitHub for app updates and downloads models when you ask. Its Privacy page shows analytics and
        model-list checks off by default.
  Where it goes: ~/Applications/OpenWhispr.app (no admin password). Remove it with the remove command.
  Version: $OPENWHISPR_VERSION (checked against a pinned fingerprint)
TXT
}

install_fn() {
  local part stage app got sig
  app="$(APP_PATH)"
  if addon_installed openwhispr && [ -d "$app" ] && [ "$(cat "$ADDON_DIR/installed")" = "$OPENWHISPR_VERSION" ]; then
    say "OpenWhispr $OPENWHISPR_VERSION is already installed."; return 0
  fi
  if [ -e "$app" ] && ! addon_installed openwhispr; then
    die "There is already an OpenWhispr in $APPS_DIR that ShotLane didn't install. It was left alone. If you want ShotLane to manage it, drag that copy to the Bin and run this again."
  fi
  case "$OPENWHISPR_URL" in
    file://*) [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] || die "Only https downloads are allowed." ;;
    https://*) ;;
    *) die "Only https downloads are allowed." ;;
  esac
  mkdir -p "$SHOTLANE_HOME/tmp" "$APPS_DIR"
  part="$(mktemp "$SHOTLANE_HOME/tmp/openwhispr.XXXXXX")"
  stage="$(mktemp -d "$SHOTLANE_HOME/tmp/openwhispr-app.XXXXXX")"
  # shellcheck disable=SC2064
  trap "rm -rf '$part' '$stage'" EXIT
  say "Installing OpenWhispr $OPENWHISPR_VERSION (about 375 MB, this can take a few minutes)..."
  detail "download $OPENWHISPR_URL"
  curl -fL --proto '=https,file' --tlsv1.2 --retry 3 --silent --show-error -o "$part" "$OPENWHISPR_URL" >> "$ADDON_LOG" 2>&1 \
    || die "The download did not finish. Check your internet connection."
  verify_sha256 "$part" "$OPENWHISPR_SHA256"
  # ditto keeps the app's signature intact (plain unzip can break it).
  ditto -x -k "$part" "$stage" >> "$ADDON_LOG" 2>&1 || die "The download could not be unpacked."
  [ -d "$stage/OpenWhispr.app" ] || die "The download did not contain OpenWhispr.app."
  if [ "${SHOTLANE_ADDON_TEST:-0}" != 1 ]; then
    codesign --verify --deep --strict "$stage/OpenWhispr.app" >> "$ADDON_LOG" 2>&1 \
      || die "The app's signature did not check out, so it was not installed."
    sig="$(codesign -dv "$stage/OpenWhispr.app" 2>&1 || true)"
    [[ "$sig" == *"TeamIdentifier=$OPENWHISPR_TEAM_ID"* ]] \
      || die "The app was signed by someone other than expected, so it was not installed."
  fi
  rm -rf "$app"
  mv "$stage/OpenWhispr.app" "$app"
  addon_mark_installed "$OPENWHISPR_VERSION"
  got="$(app_version)"
  say "Done. OpenWhispr ${got:-$OPENWHISPR_VERSION} is in $APPS_DIR."
  guide_text
}

check_fn() {
  local got
  addon_installed openwhispr && [ -d "$(APP_PATH)" ] || { echo "The OpenWhispr add-on is not installed."; return 1; }
  got="$(app_version)"
  [ -n "$got" ] || { echo "OpenWhispr is installed but its version could not be read."; return 1; }
  echo "OpenWhispr $got (settings such as local-only models are yours to check inside the app)"
}

remove_fn() {
  if addon_installed openwhispr; then rm -rf "$(APP_PATH)"; fi
  rm -f "$ADDON_DIR/installed"
  rmdir "$ADDON_DIR" 2>/dev/null || true
  say "The OpenWhispr add-on was removed. Your videos were not touched."
  say "Its own settings and downloaded models stay in ~/Library/Application Support/OpenWhispr. Delete that folder in Finder if you want them gone."
}

addon_main openwhispr info_fn install_fn check_fn remove_fn "$@"
