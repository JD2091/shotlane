#!/usr/bin/env bash
# ShotLane doctor: checks the core install and reports in plain language.
# Read-only. Never installs, changes or deletes anything.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: doctor.sh [--home DIR] [--json] [--help]

Checks the ShotLane core tools, versions, speech model, folders, free disk
space and macOS version.

Options:
  --home DIR   Check somewhere else (also: SHOTLANE_HOME). Default: ~/ShotLane
  --json       Print machine-readable JSON (used by the /doctor skill)
  --help       Show this help

Exit code: 0 = everything fine (warnings allowed), 1 = something needs fixing.
EOF
}

SHOTLANE_HOME="${SHOTLANE_HOME:-$HOME/ShotLane}"
JSON=0
while [ $# -gt 0 ]; do
  case "$1" in
    --home) [ $# -ge 2 ] || { echo "--home needs a folder" >&2; exit 2; }; SHOTLANE_HOME="$2"; shift 2 ;;
    --json) JSON=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=setup/versions.lock
. "$SCRIPT_DIR/versions.lock"
H="$SHOTLANE_HOME"
TOOLS="$H/tools"
FIX_INSTALL="Run /setup again. It reinstalls whatever is missing and keeps your videos and settings."

RESULTS=()   # each entry: id|status|name|detail|fix
FAILS=0
WARNS=0

add() { # id status name detail fix
  RESULTS+=("$1|$2|$3|$4|$5")
  case "$2" in fail) FAILS=$((FAILS + 1)) ;; warn) WARNS=$((WARNS + 1)) ;; esac
}

json_escape() {
  local s="$1"
  s="${s//\\/\\\\}"; s="${s//\"/\\\"}"; s="${s//$'\n'/ }"; s="${s//$'\t'/ }"
  printf '%s' "$s"
}

first_line() { head -n 1 | tr -d '\r'; }

# --- macOS and hardware -----------------------------------------------------
os_ver="$(sw_vers -productVersion 2>/dev/null || echo unknown)"
os_major="${os_ver%%.*}"
if [ "$(uname -m)" != "arm64" ]; then
  add arch fail "Mac type" "This Mac does not have Apple silicon." "ShotLane v1 needs an M1 or newer Mac."
else
  add arch ok "Mac type" "Apple silicon" ""
fi
if [[ "$os_major" =~ ^[0-9]+$ ]] && [ "$os_major" -ge 13 ]; then
  add macos ok "macOS version" "$os_ver" ""
else
  add macos fail "macOS version" "$os_ver is too old." "Update macOS to version 13 or newer in System Settings."
fi

# --- disk space -------------------------------------------------------------
probe="$H"; [ -d "$probe" ] || probe="$HOME"
free_gb=$(( $(df -k "$probe" | awk 'NR==2 {print $4}') / 1024 / 1024 ))
if [ "$free_gb" -lt 8 ]; then
  add disk fail "Free disk space" "${free_gb} GB free" "Free up space. ShotLane needs at least 20 GB to work comfortably."
elif [ "$free_gb" -lt 20 ]; then
  add disk warn "Free disk space" "${free_gb} GB free" "Free up space soon. Video work needs at least 20 GB."
else
  add disk ok "Free disk space" "${free_gb} GB free" ""
fi

# --- folders ----------------------------------------------------------------
for d in tools logs workspace; do
  if [ -d "$H/$d" ]; then add "folder-$d" ok "Folder $d" "$H/$d" ""
  else add "folder-$d" fail "Folder $d" "Missing: $H/$d" "$FIX_INSTALL"; fi
done

# --- tools ------------------------------------------------------------------
check_tool() { # id name path expected-substring version-command...
  local id="$1" name="$2" path="$3" want="$4"; shift 4
  if [ ! -x "$path" ]; then
    add "$id" fail "$name" "Not installed." "$FIX_INSTALL"; return
  fi
  local out
  out="$("$@" 2>/dev/null | first_line || true)"
  if [ -z "$out" ]; then
    add "$id" fail "$name" "Installed but would not start." "$FIX_INSTALL"
  elif [[ "$out" != *"$want"* ]]; then
    add "$id" warn "$name" "Version is \"$out\", expected $want." "$FIX_INSTALL"
  else
    add "$id" ok "$name" "$out" ""
  fi
}

check_tool ffmpeg  "FFmpeg"  "$TOOLS/bin/ffmpeg"  "version $FFMPEG_VERSION" "$TOOLS/bin/ffmpeg" -version
check_tool ffprobe "ffprobe" "$TOOLS/bin/ffprobe" "version $FFMPEG_VERSION" "$TOOLS/bin/ffprobe" -version
check_tool uv      "uv"      "$TOOLS/uv/uv"       "$UV_VERSION"            "$TOOLS/uv/uv" --version
check_tool node    "Node.js" "$TOOLS/node/bin/node" "v$NODE_VERSION"       "$TOOLS/node/bin/node" --version
check_tool python  "Python"  "$H/.venv/bin/python" "Python $PYTHON_VERSION" "$H/.venv/bin/python" --version
check_tool hyperframes "HyperFrames" "$TOOLS/hyperframes/node_modules/.bin/hyperframes" "$HYPERFRAMES_VERSION" \
  env PATH="$TOOLS/node/bin:/usr/bin:/bin" "$TOOLS/hyperframes/node_modules/.bin/hyperframes" --version

# GSAP is a script file, not a program, so read its version from its package file.
gsap_dir="$TOOLS/hyperframes/node_modules/gsap"
gsap_ver="$(sed -n 's/^ *"version": *"\([^"]*\)".*/\1/p' "$gsap_dir/package.json" 2>/dev/null | head -n 1 || true)"
if [ ! -s "$gsap_dir/dist/gsap.min.js" ]; then
  add gsap fail "GSAP (animations)" "Not installed." "$FIX_INSTALL"
elif [ "$gsap_ver" != "$GSAP_VERSION" ]; then
  add gsap warn "GSAP (animations)" "Version is \"$gsap_ver\", expected $GSAP_VERSION." "$FIX_INSTALL"
else
  add gsap ok "GSAP (animations)" "$gsap_ver" ""
fi

# --- browser for motion graphics ---------------------------------------------
# HyperFrames draws templates in a Chrome-type browser. We use one already on the Mac.
br=""
for b in "Google Chrome" "Chromium" "Microsoft Edge" "Brave Browser"; do
  if [ -x "/Applications/$b.app/Contents/MacOS/$b" ]; then br="$b"; break; fi
done
if [ -n "$br" ]; then
  add browser ok "Browser for motion graphics" "$br (already on this Mac, nothing to download)" ""
else
  add browser warn "Browser for motion graphics" "No Chrome-type browser found. HyperFrames will download one the first time you make a title or caption." "Install Google Chrome, or allow the one-time download."
fi

# --- Python packages --------------------------------------------------------
if [ -x "$H/.venv/bin/python" ]; then
  for mod in mlx_whisper markitdown segno Vision; do
    if "$H/.venv/bin/python" -I -c "import $mod" >/dev/null 2>&1; then
      add "py-$mod" ok "Python package $mod" "Loads correctly" ""
    else
      add "py-$mod" fail "Python package $mod" "Could not be loaded." "$FIX_INSTALL"
    fi
  done
fi

# --- speech model -----------------------------------------------------------
w="$H/models/$WHISPER_MODEL_NAME/weights.safetensors"
if [ ! -f "$w" ]; then
  add model fail "Speech model" "Not downloaded." "$FIX_INSTALL"
else
  size="$(wc -c < "$w" | tr -d ' ')"
  if [ "$size" -ne "$WHISPER_WEIGHTS_BYTES" ]; then
    add model fail "Speech model" "File is the wrong size, so the download may be damaged." "$FIX_INSTALL"
  else
    add model ok "Speech model" "$WHISPER_MODEL_NAME" ""
  fi
fi

# --- optional add-ons and services (off unless the profile turns them on) --------
# The profile lists what is on: `addons:` (apps) and `providers:` (online services). Keys live in the Keychain.
PROFILE="$H/workspace/profile/profile.yaml"
prof_list() { # prof_list key -> one item per line (empty if no profile)
  [ -x "$H/.venv/bin/python" ] && [ -f "$PROFILE" ] || return 0
  "$H/.venv/bin/python" -I "$SCRIPT_DIR/../bin/_sl.py" yaml-get "$PROFILE" "$1" "" 2>/dev/null || true
}
if [ -x "$H/.venv/bin/python" ] && [ -f "$SCRIPT_DIR/providers.json" ]; then
  on_providers="$(prof_list providers)"
  while IFS='|' read -r pid plabel pkey; do
    [ -n "$pid" ] || continue
    has_key=0
    SHOTLANE_HOME="$H" "$SCRIPT_DIR/../bin/keychain" has "$pkey" >/dev/null 2>&1 && has_key=1
    if grep -qx "$pid" <<<"$on_providers"; then
      if [ "$has_key" = 1 ]; then add "provider-$pid" ok "$plabel" "On, key saved" ""
      else add "provider-$pid" warn "$plabel" "Turned on in your profile, but no key is saved." "Open the Studio, go to Keys, and add the key. Or remove '$pid' from providers in your profile."; fi
    elif [ "$has_key" = 1 ]; then add "provider-$pid" ok "$plabel" "Off (a key is saved, but your profile has it switched off)" ""
    else add "provider-$pid" ok "$plabel" "Off" ""; fi
  done < <("$H/.venv/bin/python" -I -c "
import json, sys
for p in json.load(open(sys.argv[1]))['providers']:
    print('|'.join((p['id'], p['label'], p['key'])))
" "$SCRIPT_DIR/providers.json")
  while read -r an; do
    [ -n "$an" ] || continue
    if [ -f "$H/addons/$an/installed" ]; then add "addon-$an" ok "Add-on $an" "On and installed" ""
    else add "addon-$an" warn "Add-on $an" "Turned on in your profile but not installed." "Run /setup and choose this add-on, or remove it from addons in your profile."; fi
  done <<<"$(prof_list addons)"
fi

# --- output -----------------------------------------------------------------
if [ "$JSON" = 1 ]; then
  overall=ok; [ "$WARNS" -gt 0 ] && overall=warn; [ "$FAILS" -gt 0 ] && overall=fail
  printf '{"home":"%s","status":"%s","failures":%d,"warnings":%d,"checks":[' "$(json_escape "$H")" "$overall" "$FAILS" "$WARNS"
  sep=""
  for r in "${RESULTS[@]}"; do
    IFS='|' read -r id st nm dt fx <<<"$r"
    printf '%s{"id":"%s","status":"%s","name":"%s","detail":"%s","fix":"%s"}' "$sep" \
      "$(json_escape "$id")" "$st" "$(json_escape "$nm")" "$(json_escape "$dt")" "$(json_escape "$fx")"
    sep=","
  done
  printf ']}\n'
else
  for r in "${RESULTS[@]}"; do
    IFS='|' read -r id st nm dt fx <<<"$r"
    case "$st" in ok) mark="OK  " ;; warn) mark="WARN" ;; *) mark="FAIL" ;; esac
    printf '%s  %s: %s\n' "$mark" "$nm" "$dt"
    [ -n "$fx" ] && printf '      Fix: %s\n' "$fx"
  done
  echo
  if [ "$FAILS" -gt 0 ]; then echo "$FAILS thing(s) need fixing."
  elif [ "$WARNS" -gt 0 ]; then echo "Everything works, with $WARNS warning(s)."
  else echo "Everything is working."; fi
fi

[ "$FAILS" -eq 0 ]
