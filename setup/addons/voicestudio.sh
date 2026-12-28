#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# Add-on: VoiceStudio (local voiceover in the creator's own cloned voice). Optional, off by default.
# Puts VoiceStudio.app in ~/Applications (no admin password) and a marker in ~/ShotLane/addons/voicestudio/.
# No sudo, no PATH changes. Safe to run again. Before the first launch it records VoiceStudio's own
# "terminal command already set up" note, so the app never adds lines to ~/.zshrc or ~/.profile (Decision 74).
# The app still links a `voicestudio` command into ~/.local/bin each time it starts; `remove` deletes that link.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/addons/_common.sh
. "$SCRIPT_DIR/_common.sh"

# Tests may swap in a local file (never in normal use: it needs SHOTLANE_ADDON_TEST=1).
t_ver="${VOICESTUDIO_VERSION:-}" t_url="${VOICESTUDIO_URL:-}" t_sha="${VOICESTUDIO_SHA256:-}"
# shellcheck source=setup/versions.lock
. "$SCRIPT_DIR/../versions.lock"
if [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] && [ -n "$t_url" ]; then
  VOICESTUDIO_VERSION="$t_ver" VOICESTUDIO_URL="$t_url" VOICESTUDIO_SHA256="$t_sha"
fi

APPS_DIR="${SHOTLANE_APPS_DIR:-$HOME/Applications}"
# VoiceStudio's own data folder (Electron's userData for the product name "VoiceStudio").
VS_DATA="${SHOTLANE_VS_DATA_DIR:-$HOME/Library/Application Support/VoiceStudio}"
VS_STATE="$VS_DATA/terminal-command.json"
VS_LINK="$HOME/.local/bin/voicestudio"
MIN_FREE_GB="${SHOTLANE_VS_MIN_FREE_GB:-15}"
APP_PATH() { printf '%s/VoiceStudio.app' "$APPS_DIR"; }
app_version() { /usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$(APP_PATH)/Contents/Info.plist" 2>/dev/null || true; }
free_gb() { df -Pk "$HOME" | awk 'NR==2 { printf "%d", $4 / 1048576 }'; }

guide_text() {
  cat <<TXT

Set it up (this is done inside VoiceStudio, ShotLane can't click for you):
  1. Open VoiceStudio from your Applications folder (the one in your home folder).
     The first start downloads its own tools (a few GB). Leave it running until it says it is ready.
  2. When it asks "Help improve VoiceStudio?" or about automatic error reports, choose No.
     Do not sign in: everything ShotLane needs works without an account.
  3. Pick a voice model. If you earn money from your videos, do NOT use the default (OmniVoice): its licence
     forbids commercial use. The guide (docs/addons/voicestudio.md) lists models with commercial licences.
     Read the licence shown in the Model Manager before each download.
  4. Voice cloning: add a clean recording of YOUR OWN voice (about 10 to 30 seconds, quiet room) and give
     the voice a name. Never clone anyone else's voice.
  5. Put the model name, your voice's name and the licence you checked in your profile (ShotLane can do
     this for you after you tell it). Then the editor can make voiceovers with bin/voiceover.
  Keep VoiceStudio open while a voiceover is being made. It only listens on this Mac (127.0.0.1).
TXT
}

info_fn() {
  cat <<TXT
VoiceStudio (local voiceover)
  What it does: reads your approved script aloud in a copy of your own voice, on your Mac. Handy for screen
        recordings without talking, or to fix one line without recording again.
  Size: about 195 MB to download, about 465 MB installed. On first start it downloads its own Python and
        tools, and each voice model you choose is 1 to 5 GB. Plan for about 10 GB in all.
        ShotLane checks for at least $MIN_FREE_GB GB free before installing.
  Licence: the app is AGPL-3.0 (a separate program, ShotLane does not bundle it). Each voice model has its
        own licence. The default model (OmniVoice) is NON-COMMERCIAL: if you earn money, pick another one.
        Signed and notarized by YUPCHA SOFTWARES PRIVATE LIMITED.
  What leaves your Mac: no voice or text. It downloads its tools and the models you choose. Usage analytics
        and error reports are off unless you say yes, so say no. Sign-in and its Cloud service are optional;
        don't use them.
  Not pinned: ShotLane checks the app download, but not the tools and models the app downloads itself.
  Where it goes: ~/Applications/VoiceStudio.app (no admin password). Its data goes to
        ~/Library/Application Support/VoiceStudio and its voice models to ~/.cache/huggingface.
        It also adds a 'voicestudio' shortcut to ~/.local/bin.
        ShotLane stops it from changing your shell settings files.
  Version: $VOICESTUDIO_VERSION (checked against a pinned fingerprint)
TXT
}

# Write VoiceStudio's own "terminal command already set up" note if it is missing, so the app skips the step
# that adds lines to ~/.zshrc and ~/.profile. Never overwrites an existing note.
record_terminal_choice() {
  [ -e "$VS_STATE" ] && return 0
  mkdir -p "$VS_DATA"
  printf '{"schema":1,"configured":true}\n' > "$VS_STATE"
  detail "wrote $VS_STATE (shell profile setup skipped)"
}

install_fn() {
  local part stage app got sig free
  app="$(APP_PATH)"
  if addon_installed voicestudio && [ -d "$app" ] && [ "$(cat "$ADDON_DIR/installed")" = "$VOICESTUDIO_VERSION" ]; then
    record_terminal_choice
    say "VoiceStudio $VOICESTUDIO_VERSION is already installed."; return 0
  fi
  if [ -e "$app" ] && ! addon_installed voicestudio; then
    die "There is already a VoiceStudio in $APPS_DIR that ShotLane didn't install. It was left alone. If you want ShotLane to manage it, drag that copy to the Bin and run this again."
  fi
  free="$(free_gb)"
  [ "${free:-0}" -ge "$MIN_FREE_GB" ] \
    || die "VoiceStudio needs about $MIN_FREE_GB GB of free space (it downloads its tools and voice models), and this Mac has ${free:-0} GB free. Free up some space and try again."
  case "$VOICESTUDIO_URL" in
    file://*) [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] || die "Only https downloads are allowed." ;;
    https://*) ;;
    *) die "Only https downloads are allowed." ;;
  esac
  mkdir -p "$SHOTLANE_HOME/tmp" "$APPS_DIR"
  part="$(mktemp "$SHOTLANE_HOME/tmp/voicestudio.XXXXXX")"
  stage="$(mktemp -d "$SHOTLANE_HOME/tmp/voicestudio-app.XXXXXX")"
  # shellcheck disable=SC2064
  trap "rm -rf '$part' '$stage'" EXIT
  say "Installing VoiceStudio $VOICESTUDIO_VERSION (about 195 MB, this can take a few minutes)..."
  detail "download $VOICESTUDIO_URL"
  curl -fL --proto '=https,file' --tlsv1.2 --retry 3 --silent --show-error -o "$part" "$VOICESTUDIO_URL" >> "$ADDON_LOG" 2>&1 \
    || die "The download did not finish. Check your internet connection."
  verify_sha256 "$part" "$VOICESTUDIO_SHA256"
  # ditto keeps the app's signature intact (plain unzip can break it).
  ditto -x -k "$part" "$stage" >> "$ADDON_LOG" 2>&1 || die "The download could not be unpacked."
  [ -d "$stage/VoiceStudio.app" ] || die "The download did not contain VoiceStudio.app."
  if [ "${SHOTLANE_ADDON_TEST:-0}" != 1 ]; then
    codesign --verify --deep --strict "$stage/VoiceStudio.app" >> "$ADDON_LOG" 2>&1 \
      || die "The app's signature did not check out, so it was not installed."
    sig="$(codesign -dv "$stage/VoiceStudio.app" 2>&1 || true)"
    [[ "$sig" == *"TeamIdentifier=$VOICESTUDIO_TEAM_ID"* ]] \
      || die "The app was signed by someone other than expected, so it was not installed."
  fi
  # Before the app can ever start: keep it out of the shell settings files.
  record_terminal_choice
  rm -rf "$app"
  mv "$stage/VoiceStudio.app" "$app"
  addon_mark_installed "$VOICESTUDIO_VERSION"
  got="$(app_version)"
  say "Done. VoiceStudio ${got:-$VOICESTUDIO_VERSION} is in $APPS_DIR."
  guide_text
}

# Lines VoiceStudio adds when it sets up its terminal command (read only, for check).
shell_files_touched() {
  local f hit=""
  for f in .zshrc .profile .bash_profile .bash_login .bashrc; do
    if [ -f "$HOME/$f" ] && grep -q '^# VoiceStudio terminal command' "$HOME/$f" 2>/dev/null; then hit="$hit ~/$f"; fi
  done
  printf '%s' "$hit"
}

check_fn() {
  local got touched
  addon_installed voicestudio && [ -d "$(APP_PATH)" ] || { echo "The VoiceStudio add-on is not installed."; return 1; }
  got="$(app_version)"
  [ -n "$got" ] || { echo "VoiceStudio is installed but its version could not be read."; return 1; }
  touched="$(shell_files_touched)"
  if [ -n "$touched" ]; then
    echo "VoiceStudio $got. Note: VoiceStudio added a PATH line to:$touched (marked '# VoiceStudio terminal command'). It is harmless; delete those lines if you want."
  else
    echo "VoiceStudio $got (model licences and privacy choices are yours to check inside the app)"
  fi
}

remove_fn() {
  local target
  if addon_installed voicestudio; then
    rm -rf "$(APP_PATH)"
    # Remove the app's ~/.local/bin link only if it points into the app ShotLane installed.
    if [ -L "$VS_LINK" ]; then
      target="$(readlink "$VS_LINK")"
      case "$target" in "$(APP_PATH)"/*) rm -f "$VS_LINK" ;; esac
    fi
  fi
  rm -f "$ADDON_DIR/installed"
  rmdir "$ADDON_DIR" 2>/dev/null || true
  say "The VoiceStudio add-on was removed. Your videos and voiceovers were not touched."
  say "Its tools and saved voices stay in ~/Library/Application Support/VoiceStudio."
  say "Its voice models stay in ~/.cache/huggingface (shared with other AI apps, so check before deleting it). Together often 5 to 10 GB."
  say "To free that space, delete those folders in Finder (the first one also deletes your saved voice)."
}

addon_main voicestudio info_fn install_fn check_fn remove_fn "$@"
