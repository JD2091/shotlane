#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# Add-on: Cap (screen recorder). Optional, off by default.
# Puts Cap.app in ~/Applications (no admin password) and a marker in ~/ShotLane/addons/cap/.
# No sudo, no PATH changes. Safe to run again. It never changes Cap's own settings: the creator does that
# (the steps are printed at the end of install and in docs/addons/cap.md).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/addons/_common.sh
. "$SCRIPT_DIR/_common.sh"

# Tests may swap in a local file (never in normal use: it needs SHOTLANE_ADDON_TEST=1).
t_ver="${CAP_VERSION:-}" t_url="${CAP_URL:-}" t_sha="${CAP_SHA256:-}"
# shellcheck source=setup/versions.lock
. "$SCRIPT_DIR/../versions.lock"
if [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] && [ -n "$t_url" ]; then
  CAP_VERSION="$t_ver" CAP_URL="$t_url" CAP_SHA256="$t_sha"
fi

APPS_DIR="${SHOTLANE_APPS_DIR:-$HOME/Applications}"
APP_PATH() { printf '%s/Cap.app' "$APPS_DIR"; }
app_version() { /usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$(APP_PATH)/Contents/Info.plist" 2>/dev/null || true; }

guide_text() {
  cat <<TXT

Set it up (this is done inside Cap, ShotLane can't click for you):
  1. Open Cap from your Applications folder (the one in your home folder).
  2. Allow Screen Recording and Microphone when macOS asks (Camera only if you want your face on screen).
     macOS may ask you to quit and reopen Cap after you allow Screen Recording.
  3. Do not sign in. Choose Studio Mode (it records on your Mac). Do not use Instant Mode: it uploads while you record.
  4. In Cap's settings: set the recordings location to ~/ShotLane/workspace/inbox/, switch off automatic
     updates (ShotLane pins version $CAP_VERSION) and switch off telemetry in the privacy settings.
  5. After a recording, export it from Cap (the Save box should open in inbox). Tell Claude the .mp4 is there.
     Cap also keeps its own editable project, a folder ending in .cap, next to it. Leave that folder alone.
TXT
}

info_fn() {
  cat <<TXT
Cap (screen recorder)
  What it does: records your screen, microphone and optionally your camera, for tutorials and demos.
  Size: about 110 MB to download, about 230 MB installed.
  Licence: AGPL-3.0 (some parts MIT). Fine to use as a separate app. ShotLane never copies or bundles its code.
  Signed and notarized by Apple's check. The signing name is an individual's name, not a company name.
  What leaves your Mac: nothing in Studio Mode when you are not signed in. Instant Mode and Cap Cloud upload your
        recording, so do not use them. Its settings have switches for
        automatic updates and telemetry. Switch both off (see docs/addons/cap.md).
  Where it goes: ~/Applications/Cap.app (no admin password). Remove it with the remove command.
  Version: $CAP_VERSION. Cap publishes no checksum, so ShotLane checks the download against a fingerprint it
        computed itself. That catches a changed file, not a bad release.
TXT
}

install_fn() {
  local part mnt app got sig stage
  app="$(APP_PATH)"
  if addon_installed cap && [ -d "$app" ] && [ "$(cat "$ADDON_DIR/installed")" = "$CAP_VERSION" ]; then
    say "Cap $CAP_VERSION is already installed."; return 0
  fi
  if [ -e "$app" ] && ! addon_installed cap; then
    die "There is already a Cap in $APPS_DIR that ShotLane didn't install. It was left alone. If you want ShotLane to manage it, drag that copy to the Bin and run this again."
  fi
  case "$CAP_URL" in
    file://*) [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] || die "Only https downloads are allowed." ;;
    https://*) ;;
    *) die "Only https downloads are allowed." ;;
  esac
  mkdir -p "$SHOTLANE_HOME/tmp" "$APPS_DIR"
  part="$(mktemp "$SHOTLANE_HOME/tmp/cap.XXXXXX")"
  stage="$(mktemp -d "$SHOTLANE_HOME/tmp/cap-app.XXXXXX")"
  mnt="$(mktemp -d "$SHOTLANE_HOME/tmp/cap-mnt.XXXXXX")"
  # shellcheck disable=SC2064
  trap "hdiutil detach '$mnt' >/dev/null 2>&1 || true; rm -rf '$part' '$stage'; rmdir '$mnt' 2>/dev/null || true" EXIT
  say "Installing Cap $CAP_VERSION (about 110 MB)..."
  detail "download $CAP_URL"
  curl -fL --proto '=https,file' --tlsv1.2 --retry 3 --silent --show-error -o "$part" "$CAP_URL" >> "$ADDON_LOG" 2>&1 \
    || die "The download did not finish. Check your internet connection."
  verify_sha256 "$part" "$CAP_SHA256"
  # Open the disk image read-only, hidden from the Finder, at a private folder.
  hdiutil attach -readonly -nobrowse -noautoopen -mountpoint "$mnt" "$part" >> "$ADDON_LOG" 2>&1 \
    || die "The download could not be opened."
  [ -d "$mnt/Cap.app" ] || die "The download did not contain Cap.app."
  # ditto keeps the app's signature intact.
  ditto "$mnt/Cap.app" "$stage/Cap.app" >> "$ADDON_LOG" 2>&1 || die "Cap could not be copied."
  if [ "${SHOTLANE_ADDON_TEST:-0}" != 1 ]; then
    codesign --verify --deep --strict "$stage/Cap.app" >> "$ADDON_LOG" 2>&1 \
      || die "The app's signature did not check out, so it was not installed."
    sig="$(codesign -dv "$stage/Cap.app" 2>&1 || true)"
    [[ "$sig" == *"TeamIdentifier=$CAP_TEAM_ID"* ]] \
      || die "The app was signed by someone other than expected, so it was not installed."
  fi
  rm -rf "$app"
  mv "$stage/Cap.app" "$app"
  addon_mark_installed "$CAP_VERSION"
  got="$(app_version)"
  say "Done. Cap ${got:-$CAP_VERSION} is in $APPS_DIR."
  guide_text
}

check_fn() {
  local got
  addon_installed cap && [ -d "$(APP_PATH)" ] || { echo "The Cap add-on is not installed."; return 1; }
  got="$(app_version)"
  [ -n "$got" ] || { echo "Cap is installed but its version could not be read."; return 1; }
  echo "Cap $got (settings such as Studio Mode and signed-out are yours to check inside the app)"
}

remove_fn() {
  if addon_installed cap; then rm -rf "$(APP_PATH)"; fi
  rm -f "$ADDON_DIR/installed"
  rmdir "$ADDON_DIR" 2>/dev/null || true
  say "The Cap add-on was removed. Your videos were not touched."
  say "Cap's own settings and recordings stay on your Mac (look in ~/Library/Application Support/so.cap.desktop and in your Movies folder). Delete them in Finder if you want them gone."
}

addon_main cap info_fn install_fn check_fn remove_fn "$@"
