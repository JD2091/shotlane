#!/usr/bin/env bash
# shellcheck shell=bash
# Shared helpers for add-on installers (setup/addons/<name>.sh). Source this, don't run it.
# See README.md in this folder for the contract every add-on follows.

SHOTLANE_HOME="${SHOTLANE_HOME:-$HOME/ShotLane}"
ADDONS_DIR="$SHOTLANE_HOME/addons"
LOGDIR="$SHOTLANE_HOME/logs"

addon_init() { # addon_init <name>: sets ADDON, ADDON_DIR and the log file
  ADDON="$1"; ADDON_DIR="$ADDONS_DIR/$1"
  mkdir -p "$LOGDIR" "$ADDON_DIR"
  ADDON_LOG="$LOGDIR/addon-$ADDON-$(date +%Y%m%d).log"
  printf '\n=== %s %s ===\n' "$ADDON" "$(date '+%Y-%m-%d %H:%M:%S')" >> "$ADDON_LOG"
}
say() { printf '%s\n' "$*"; printf '%s\n' "$*" >> "${ADDON_LOG:-/dev/null}"; }
detail() { printf '%s\n' "$*" >> "${ADDON_LOG:-/dev/null}"; }
die() { printf '\nSomething went wrong: %s\nDetails: %s\n' "$*" "${ADDON_LOG:-the logs folder}" >&2; exit 1; }

addon_installed() { [ -f "$ADDONS_DIR/$1/installed" ]; }
# The marker records the pinned version, so doctor and a re-run can tell what is there.
addon_mark_installed() { printf '%s\n' "${1:-unknown}" > "$ADDON_DIR/installed"; }
addon_unmark() { rm -f "$ADDON_DIR/installed"; }

# Verify a downloaded file against a pinned SHA-256. Deletes the file and stops on a mismatch.
verify_sha256() { # verify_sha256 FILE EXPECTED
  local got; got="$(shasum -a 256 "$1" | awk '{print $1}')"
  if [ "$got" != "$2" ]; then rm -f "$1"; die "The download didn't match its checksum, so it was thrown away: $(basename "$1")"; fi
}

# Add-ons run with the creator's permissions, so each is pinned and its files are read before first use.
# Standard subcommands: info | install | check | remove.
addon_main() { # addon_main <name> <info-fn> <install-fn> <check-fn> <remove-fn> "$@"
  local name="$1" f_info="$2" f_install="$3" f_check="$4" f_remove="$5"; shift 5
  addon_init "$name"
  case "${1:-}" in
    info) "$f_info" ;;
    install) "$f_install" ;;
    check) "$f_check" ;;
    remove) "$f_remove" ;;
    -h|--help|"") printf 'Usage: %s.sh info|install|check|remove\n' "$name" ;;
    *) printf 'Unknown command: %s\n' "$1" >&2; exit 2 ;;
  esac
}
