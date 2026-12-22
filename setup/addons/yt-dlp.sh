#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# Add-on: yt-dlp (download a reference video from a web link). Optional, off by default.
# Installs into ~/ShotLane/addons/yt-dlp/. No sudo, no PATH changes. Safe to run again.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/addons/_common.sh
. "$SCRIPT_DIR/_common.sh"

# Tests may swap in a local file (never in normal use: it needs SHOTLANE_ADDON_TEST=1).
t_ver="${YTDLP_VERSION:-}" t_url="${YTDLP_URL:-}" t_sha="${YTDLP_SHA256:-}"
# shellcheck source=setup/versions.lock
. "$SCRIPT_DIR/../versions.lock"
if [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] && [ -n "$t_url" ]; then YTDLP_VERSION="$t_ver" YTDLP_URL="$t_url" YTDLP_SHA256="$t_sha"; fi

BIN_PATH() { printf '%s/yt-dlp' "$ADDON_DIR"; }

info_fn() {
  cat <<TXT
yt-dlp (download a reference video from a web link)
  What it does: lets /teardown study a video from a link instead of a file on your Mac.
  Size: about 40 MB, installed under ~/ShotLane/addons/yt-dlp/
  Licence: the program is Unlicense (public domain). The ready-made Mac file also contains
           open-source parts under other licences, including GPLv3+. ShotLane does not bundle it.
  What leaves your Mac: your request for the video goes to the site that hosts it.
  Risk: downloading a video can break the terms of the site that hosts it, and the site may
        block the download. A video file from your Mac always works without this add-on.
  Version: $YTDLP_VERSION (checked against a pinned fingerprint)
TXT
}

install_fn() {
  local dest part got proto=https
  dest="$(BIN_PATH)"
  if addon_installed yt-dlp && [ -x "$dest" ] && [ "$(cat "$ADDON_DIR/installed")" = "$YTDLP_VERSION" ]; then
    say "yt-dlp $YTDLP_VERSION is already installed."; return 0
  fi
  case "$YTDLP_URL" in file://*) [ "${SHOTLANE_ADDON_TEST:-0}" = 1 ] || die "Only https downloads are allowed." ; proto="file" ;; esac
  mkdir -p "$SHOTLANE_HOME/tmp"
  part="$(mktemp "$SHOTLANE_HOME/tmp/yt-dlp.XXXXXX")"
  say "Installing yt-dlp $YTDLP_VERSION (about 40 MB)..."
  detail "download $YTDLP_URL"
  curl -fL --proto "=$proto" --tlsv1.2 --retry 3 --silent --show-error -o "$part" "$YTDLP_URL" >> "$ADDON_LOG" 2>&1 \
    || { rm -f "$part"; die "The download did not finish. Check your internet connection."; }
  verify_sha256 "$part" "$YTDLP_SHA256"
  chmod +x "$part"
  mv "$part" "$dest"
  addon_mark_installed "$YTDLP_VERSION"
  got="$("$dest" --version 2>/dev/null | head -n 1 || true)"
  say "Done. yt-dlp ${got:-$YTDLP_VERSION} is installed."
}

check_fn() {
  local dest out; dest="$(BIN_PATH)"
  addon_installed yt-dlp && [ -x "$dest" ] || { echo "The yt-dlp add-on is not installed."; return 1; }
  out="$("$dest" --version 2>/dev/null | head -n 1 || true)"
  [ -n "$out" ] || { echo "yt-dlp is installed but would not start."; return 1; }
  echo "yt-dlp $out"
}

remove_fn() {
  rm -f "$(BIN_PATH)" "$ADDON_DIR/installed"
  rmdir "$ADDON_DIR" 2>/dev/null || true
  say "The yt-dlp add-on was removed. Your videos were not touched."
}

addon_main yt-dlp info_fn install_fn check_fn remove_fn "$@"
