#!/usr/bin/env bash
# shellcheck shell=bash
# Shared helpers for the ShotLane scripts in bin/. Source this, don't run it.
# Tools are called by absolute path from ~/ShotLane/tools. PATH is never touched.

BIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC2034
REPO_DIR="$(cd "$BIN_DIR/.." && pwd)"

SHOTLANE_HOME="${SHOTLANE_HOME:-$HOME/ShotLane}"
SHOTLANE_WORKSPACE="${SHOTLANE_WORKSPACE:-$SHOTLANE_HOME/workspace}"
TOOLS="$SHOTLANE_HOME/tools"
FFMPEG="$TOOLS/bin/ffmpeg"
FFPROBE="$TOOLS/bin/ffprobe"
NODE="$TOOLS/node/bin/node"
# yt-dlp is an optional add-on (setup/addons/yt-dlp.sh), not part of the core install.
YTDLP="$SHOTLANE_HOME/addons/yt-dlp/yt-dlp"
PY="$SHOTLANE_HOME/.venv/bin/python"
HELPER="$BIN_DIR/_sl.py"
LOGDIR="$SHOTLANE_HOME/logs"

# HyperFrames settings for every script that calls it.
# - No telemetry: the pipeline never sends usage data (HyperFrames reports usage by default).
# - HF_STATIC_DEDUP=0: HyperFrames' frame-reuse speed-up left the bottom ~88 px of every video frame
#   uncaptured when using the system Chrome (found in Phase 4, Decision 36). Costs about a second per clip.
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HF_STATIC_DEDUP=0

# Call once at the top of each script: sl_init <script-name>
sl_init() {
  SL_NAME="$1"
  mkdir -p "$LOGDIR"
  SL_LOG="$LOGDIR/$SL_NAME-$(date +%Y%m%d).log"
  printf '\n=== %s %s ===\n' "$SL_NAME" "$(date '+%Y-%m-%d %H:%M:%S')" >> "$SL_LOG"
}

say() { printf '%s\n' "$*"; printf '%s\n' "$*" >> "${SL_LOG:-/dev/null}"; }
detail() { printf '%s\n' "$*" >> "${SL_LOG:-/dev/null}"; }
die() {
  printf '\nSomething went wrong: %s\n' "$*" >&2
  printf 'Technical details are in: %s\n' "${SL_LOG:-the logs folder}" >&2
  printf 'FAILED: %s\n' "$*" >> "${SL_LOG:-/dev/null}"
  exit 1
}
usage_error() { printf '%s\n' "$*" >&2; exit 2; }

need_tools() { # need_tools ffmpeg python ...
  local t
  for t in "$@"; do
    case "$t" in
      ffmpeg) [ -x "$FFMPEG" ] && [ -x "$FFPROBE" ] || die "FFmpeg is not installed. Run /setup first." ;;
      python) [ -x "$PY" ] || die "The Python environment is missing. Run /setup first." ;;
      node) [ -x "$NODE" ] || die "Node.js is not installed. Run /setup first." ;;
      yt-dlp) [ -x "$YTDLP" ] || die "Downloading from a link needs the optional yt-dlp add-on, and it is not installed. Use a video file from your Mac instead, or ask /teardown to install the add-on." ;;
    esac
  done
}

need_file() { [ -f "$1" ] || die "I can't find this file: $1"; }
need_value() { [ $# -ge 2 ] && [ -n "$2" ] || usage_error "Option $1 needs a value."; }

# Run FFmpeg quietly. Output goes to the log; a failure stops with a plain message.
run_ff() {
  detail "ffmpeg $*"
  if ! "$FFMPEG" -nostdin -hide_banner -loglevel error -y "$@" >> "$SL_LOG" 2>&1; then
    die "FFmpeg could not process this video. The file may be damaged or in an unusual format."
  fi
}

# Like run_ff, but returns 1 instead of stopping, so the caller can try another way.
try_ff() {
  detail "ffmpeg $*"
  "$FFMPEG" -nostdin -hide_banner -loglevel error -y "$@" >> "$SL_LOG" 2>&1
}

# The Mac's hardware H.264 encoder: about 7 times faster than libx264 on phone 4K at the same quality
# (Open Q #47). SHOTLANE_HW_ENCODER can name another encoder (the selftest uses it to test the fallback).
# shellcheck disable=SC2034
HW_VIDEO=(-c:v "${SHOTLANE_HW_ENCODER:-h264_videotoolbox}" -q:v 75 -pix_fmt yuv420p)
# shellcheck disable=SC2034
SW_VIDEO=(-c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p)

# HDR video (HLG, as phones record by default, or PQ/HDR10) is turned into normal colours (SDR, BT.709)
# whenever a script re-encodes it (Decision 84). Without this the output kept HDR tags on 8-bit video and
# looked washed out. Hable tone mapping at 180 nits matched Apple's own rendering best on a real iPhone clip.
# Call once per source: hdr_setup FILE. It sets HDR_VF (a filter chain ending in a comma, to put first on the
# picture; empty for normal video) and HDR_TAGS (the colour tags for the output), and tells the creator.
hdr_setup() {
  HDR_VF="" HDR_TAGS=()
  local tin
  case "$("$FFPROBE" -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$1" 2>/dev/null | head -n 1)" in
    arib-std-b67) tin=arib-std-b67
      say "This video is in HDR (the colour format phones use). I'm converting it to normal colours so it looks right everywhere." ;;
    smpte2084) tin=smpte2084
      say "This video is in HDR10. I'm converting it to normal colours. This kind of HDR is less tested: please check the colours in the result." ;;
    *) return 0 ;;
  esac
  # shellcheck disable=SC2034
  HDR_VF="zscale=tin=$tin:pin=bt2020:min=bt2020nc:rin=tv:t=linear:npl=180,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
  # shellcheck disable=SC2034
  HDR_TAGS=(-color_primaries bt709 -color_trc bt709 -colorspace bt709)
}

has_stream() { # has_stream FILE video|audio
  [ -n "$("$FFPROBE" -v error -select_streams "${2:0:1}" -show_entries stream=index -of csv=p=0 "$1" 2>/dev/null)" ]
}
duration_of() { "$FFPROBE" -v error -show_entries format=duration -of csv=p=0 "$1" 2>/dev/null | head -n 1; }
# Picture size as WIDTHxHEIGHT the way it is shown. Phones store portrait video sideways with a rotation
# flag, and FFmpeg turns it upright when it reads it, so the stored size would be the wrong way round.
display_size() {
  "$FFPROBE" -v error -select_streams v:0 -show_entries stream=width,height:stream_side_data=rotation -of default=nw=1 "$1" 2>/dev/null \
    | awk -F= '$1=="width" && !w { w=$2 } $1=="height" && !h { h=$2 } $1=="rotation" && r=="" { r=$2 }
        END { if (!w || !h) exit; if (r<0) r=-r; if (r%180==90) print h "x" w; else print w "x" h }'
}
# A steady frame rate for this video. Steady files keep their own rate. When the rate changes part-way
# (phone and screen recordings), pick the nearest common rate that doesn't drop below the average.
steady_fps() {
  "$FFPROBE" -v error -select_streams v:0 -show_entries stream=r_frame_rate,avg_frame_rate -of default=nw=1 "$1" 2>/dev/null \
    | awk -F= 'function val(x, p) { split(x, p, "/"); return p[2]+0 ? p[1]/p[2] : p[1]+0 }
        $1=="r_frame_rate" && r=="" { r=$2 } $1=="avg_frame_rate" && a=="" { a=$2 }
        END { rv=val(r); av=val(a); d=rv-av; if (d<0) d=-d
          if (rv>0 && av>0 && d<0.01) { print r; exit }
          if (av<=0) av=30
          n=split("24 25 30 50 60 120 240", c, " ")
          for (i=1; i<=n; i++) if (c[i] >= av-0.5) { print c[i]; exit }
          print 240 }'
}
fmt_secs() { awk -v s="${1:-0}" 'BEGIN { m=int(s/60); printf "%d:%04.1f", m, s-m*60 }'; }

abspath() { # abspath PATH (the parent folder must exist)
  local d b
  d="$(cd "$(dirname "$1")" 2>/dev/null && pwd -P)" || return 1
  b="$(basename "$1")"
  printf '%s/%s' "$d" "$b"
}

# The raw/ and inbox/ folders belong to the creator. Never write into them.
refuse_protected_output() {
  local p
  p="$(abspath "$1")" || die "The folder for $1 does not exist."
  case "$p" in
    */raw/*|*/inbox/*) die "I won't write into a raw/ or inbox/ folder (your original recordings live there). Choose another output location." ;;
  esac
}

# The same check for an output folder the script will create itself (it may not exist yet).
# Resolves the nearest folder that does exist, links included, then adds the rest of the path.
# Creates nothing.
refuse_protected_dir() {
  local d="$1" rest="" p
  while [ ! -d "$d" ]; do rest="/$(basename "$d")$rest"; d="$(dirname "$d")"; done
  p="$(cd "$d" && pwd -P)$rest/"
  case "$p" in
    */raw/*|*/inbox/*) die "I won't write into a raw/ or inbox/ folder (your original recordings live there). Choose another output location." ;;
  esac
}

# Where the profile lives: <workspace>/profile, else the repo's tech-demo example
# is NOT used (nothing creator-specific may be assumed).
profile_dir() {
  if [ -d "$SHOTLANE_WORKSPACE/profile" ]; then printf '%s' "$SHOTLANE_WORKSPACE/profile"; else printf ''; fi
}
profile_get() { # profile_get dotted.key [default]
  local d; d="$(profile_dir)"
  if [ -z "$d" ] || [ ! -f "$d/profile.yaml" ]; then printf '%s' "${2:-}"; return 0; fi
  "$PY" -I "$HELPER" yaml-get "$d/profile.yaml" "$1" "${2:-}"
}
brand_get() { # brand_get dotted.key [default]
  local d; d="$(profile_dir)"
  if [ -z "$d" ] || [ ! -f "$d/brand.json" ]; then printf '%s' "${2:-}"; return 0; fi
  "$PY" -I "$HELPER" json-get "$d/brand.json" "$1" "${2:-}"
}

# Two-pass loudness: prints an audio filter chain that lands on -14 LUFS.
# loudness_filter FILE PREFIX_FILTERS   (PREFIX_FILTERS may be empty)
loudness_filter() {
  local f="$1" pre="${2:-}" chain stats
  chain="${pre:+$pre,}loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json"
  detail "loudness pass 1 on $f"
  stats="$("$FFMPEG" -nostdin -hide_banner -i "$f" -vn -af "$chain" -f null - 2>&1 || true)"
  printf '%s\n' "$stats" >> "$SL_LOG"
  "$PY" -I "$HELPER" loudnorm-filter "${pre}" <<<"$stats"
}

# Add one line to <project>/credits.md (stock clips and music). Safe to repeat: a file is listed once.
# credit_row PROJECT_DIR FILE KIND SOURCE AUTHOR URL LICENCE ATTRIBUTION
credit_row() {
  local proj="$1" f c a v
  c="$proj/credits.md"
  f="$(printf '%s' "$2" | tr '|\n' '//')"
  if [ ! -f "$c" ]; then
    printf '# Credits\n\nStock clips and music used in this video. Show the attribution where one is asked for.\n\n| File | Kind | Source | Author | Link | Licence | Attribution to show |\n|---|---|---|---|---|---|---|\n' > "$c"
  fi
  if grep -qF "| $f |" "$c"; then return 0; fi
  a=()
  for v in "$3" "$4" "$5" "$6" "$7" "$8"; do a+=("$(printf '%s' "$v" | tr '|\n' '//')"); done
  printf '| %s | %s | %s | %s | %s | %s | %s |\n' "$f" "${a[@]}" >> "$c"
}
