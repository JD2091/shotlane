#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# ShotLane core installer (macOS, Apple silicon).
# Installs everything into ~/ShotLane/ (user space). No sudo, no Homebrew,
# and it never touches PATH or shell config files.
# Safe to run again: finished steps are skipped.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install-core.sh [--home DIR] [--skip-model] [--help]

Installs the ShotLane core tools into DIR (default: ~/ShotLane):
  FFmpeg + ffprobe, uv, Python 3.12 environment (mlx-whisper, MarkItDown),
  Node.js, the HyperFrames CLI, GSAP and the Whisper speech model.

Every download is checked against setup/versions.lock. Anything that does
not match is thrown away and the install stops.

Options:
  --home DIR     Install somewhere else (also: SHOTLANE_HOME). Used for tests.
  --skip-model   Skip the 1.6 GB speech model (used for quick tests).
  --help         Show this help.

Details are written to DIR/logs/install-<date>.log
EOF
}

SHOTLANE_HOME="${SHOTLANE_HOME:-$HOME/ShotLane}"
SKIP_MODEL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --home) [ $# -ge 2 ] || { echo "--home needs a folder" >&2; exit 2; }; SHOTLANE_HOME="$2"; shift 2 ;;
    --skip-model) SKIP_MODEL=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCK="$SCRIPT_DIR/versions.lock"
[ -f "$LOCK" ] || { echo "Cannot find versions.lock next to this script." >&2; exit 1; }
# shellcheck source=setup/versions.lock
. "$LOCK"

H="$SHOTLANE_HOME"
TOOLS="$H/tools"
STAMPS="$TOOLS/.stamps"
LOGS="$H/logs"
TMP="$H/tmp"
mkdir -p "$TOOLS/bin" "$STAMPS" "$LOGS" "$TMP" "$H/models"
LOGFILE="$LOGS/install-$(date +%Y%m%d-%H%M%S).log"
: > "$LOGFILE"

say() { printf '%s\n' "$*"; printf '%s\n' "$*" >> "$LOGFILE"; }
detail() { printf '%s\n' "$*" >> "$LOGFILE"; }
fail() {
  printf '\nSomething went wrong: %s\n' "$*"
  printf 'Nothing on your Mac was changed by the failed step. You can run the installer again.\n'
  printf 'Technical details are in: %s\n' "$LOGFILE"
  printf 'FAILED: %s\n' "$*" >> "$LOGFILE"
  exit 1
}
trap 'rm -rf "$TMP"/dl.* 2>/dev/null || true' EXIT

# --- checks -----------------------------------------------------------------
[ "$(uname -s)" = "Darwin" ] || fail "ShotLane only supports macOS."
[ "$(uname -m)" = "arm64" ] || fail "ShotLane needs a Mac with Apple silicon (M1 or newer)."
free_kb=$(df -k "$H" | awk 'NR==2 {print $4}')
if [ "${free_kb:-0}" -lt $((8 * 1024 * 1024)) ]; then
  fail "Not enough free disk space. About 8 GB is needed, and 20 GB is comfortable."
fi
for c in curl shasum unzip tar; do
  command -v "$c" >/dev/null 2>&1 || fail "A built-in macOS program is missing: $c."
done

sha_of() { shasum -a 256 "$1" | awk '{print $1}'; }

# stamp_ok NAME KEY: true when NAME was already installed with this exact KEY
stamp_ok() { [ -f "$STAMPS/$1" ] && [ "$(cat "$STAMPS/$1")" = "$2" ]; }
stamp_set() { printf '%s' "$2" > "$STAMPS/$1"; }

# fetch URL DEST EXPECTED_SHA256: download, verify, then move into place
fetch() {
  local url="$1" dest="$2" want="$3" part got
  part="$(mktemp "$TMP/dl.XXXXXX")"
  detail "download $url"
  curl -fL --proto '=https' --tlsv1.2 --retry 3 --silent --show-error -o "$part" "$url" >>"$LOGFILE" 2>&1 \
    || { rm -f "$part"; fail "A download did not finish. Check your internet connection."; }
  got="$(sha_of "$part")"
  if [ "$got" != "$want" ]; then
    detail "checksum mismatch for $url: wanted $want, got $got"
    rm -f "$part"
    fail "A downloaded file did not match its expected fingerprint, so it was discarded."
  fi
  mv "$part" "$dest"
}

say "ShotLane core install"
say "Installing into: $H"
say ""

# --- FFmpeg + ffprobe -------------------------------------------------------
KEY="$FFMPEG_SHA256+$FFPROBE_SHA256"
if stamp_ok ffmpeg "$KEY" && [ -x "$TOOLS/bin/ffmpeg" ] && [ -x "$TOOLS/bin/ffprobe" ]; then
  say "[1/7] FFmpeg $FFMPEG_VERSION: already installed"
else
  say "[1/7] Installing FFmpeg $FFMPEG_VERSION (video and audio engine, about 60 MB)..."
  fetch "$FFMPEG_URL" "$TMP/ffmpeg.zip" "$FFMPEG_SHA256"
  fetch "$FFPROBE_URL" "$TMP/ffprobe.zip" "$FFPROBE_SHA256"
  unzip -o -q "$TMP/ffmpeg.zip" -d "$TOOLS/bin" >>"$LOGFILE" 2>&1
  unzip -o -q "$TMP/ffprobe.zip" -d "$TOOLS/bin" >>"$LOGFILE" 2>&1
  chmod +x "$TOOLS/bin/ffmpeg" "$TOOLS/bin/ffprobe"
  rm -f "$TMP/ffmpeg.zip" "$TMP/ffprobe.zip"
  stamp_set ffmpeg "$KEY"
fi

# --- uv ---------------------------------------------------------------------
if stamp_ok uv "$UV_SHA256" && [ -x "$TOOLS/uv/uv" ]; then
  say "[2/7] uv $UV_VERSION: already installed"
else
  say "[2/7] Installing uv $UV_VERSION (Python manager, about 15 MB)..."
  fetch "$UV_URL" "$TMP/uv.tar.gz" "$UV_SHA256"
  rm -rf "$TOOLS/uv"; mkdir -p "$TOOLS/uv"
  tar -xzf "$TMP/uv.tar.gz" -C "$TOOLS/uv" --strip-components=1 >>"$LOGFILE" 2>&1
  rm -f "$TMP/uv.tar.gz"
  [ -x "$TOOLS/uv/uv" ] || fail "uv did not unpack as expected."
  stamp_set uv "$UV_SHA256"
fi
UV="$TOOLS/uv/uv"
# Keep uv entirely inside our folder and away from any user uv settings.
export UV_CACHE_DIR="$H/cache/uv"
export UV_PYTHON_INSTALL_DIR="$TOOLS/python"
export UV_PYTHON_PREFERENCE=only-managed
export UV_NO_CONFIG=1
export UV_NO_PROGRESS=1

# --- Python environment -----------------------------------------------------
REQ="$SCRIPT_DIR/requirements.lock"
KEY="py$PYTHON_VERSION+$(sha_of "$REQ")"
if stamp_ok venv "$KEY" && [ -x "$H/.venv/bin/python" ]; then
  say "[3/7] Python $PYTHON_VERSION environment: already installed"
else
  say "[3/7] Setting up Python $PYTHON_VERSION and speech and document tools (about 1 GB, a few minutes)..."
  "$UV" python install "$PYTHON_VERSION" >>"$LOGFILE" 2>&1 || fail "Python could not be installed."
  "$UV" venv --python "$PYTHON_VERSION" --clear "$H/.venv" >>"$LOGFILE" 2>&1 || fail "The Python environment could not be created."
  "$UV" pip install --python "$H/.venv/bin/python" --require-hashes --no-deps -r "$REQ" >>"$LOGFILE" 2>&1 \
    || fail "The Python packages could not be installed (or did not match their fingerprints)."
  stamp_set venv "$KEY"
fi

# --- Node.js ----------------------------------------------------------------
if stamp_ok node "$NODE_SHA256" && [ -x "$TOOLS/node/bin/node" ]; then
  say "[4/7] Node.js $NODE_VERSION: already installed"
else
  say "[4/7] Installing Node.js $NODE_VERSION (about 50 MB)..."
  fetch "$NODE_URL" "$TMP/node.tar.gz" "$NODE_SHA256"
  rm -rf "$TOOLS/node"; mkdir -p "$TOOLS/node"
  tar -xzf "$TMP/node.tar.gz" -C "$TOOLS/node" --strip-components=1 >>"$LOGFILE" 2>&1
  rm -f "$TMP/node.tar.gz"
  [ -x "$TOOLS/node/bin/node" ] || fail "Node.js did not unpack as expected."
  stamp_set node "$NODE_SHA256"
fi

# --- HyperFrames CLI --------------------------------------------------------
HF_DIR="$TOOLS/hyperframes"
KEY="hf$HYPERFRAMES_VERSION+$(sha_of "$SCRIPT_DIR/hyperframes/package-lock.json")"
if stamp_ok hyperframes "$KEY" && [ -e "$HF_DIR/node_modules/.bin/hyperframes" ] && [ -s "$HF_DIR/node_modules/gsap/dist/gsap.min.js" ]; then
  say "[5/7] HyperFrames $HYPERFRAMES_VERSION and GSAP $GSAP_VERSION: already installed"
else
  say "[5/7] Installing HyperFrames $HYPERFRAMES_VERSION and GSAP $GSAP_VERSION (motion graphics, about 100 MB)..."
  rm -rf "$HF_DIR"; mkdir -p "$HF_DIR"
  cp "$SCRIPT_DIR/hyperframes/package.json" "$SCRIPT_DIR/hyperframes/package-lock.json" "$HF_DIR/"
  (
    cd "$HF_DIR"
    PATH="$TOOLS/node/bin:/usr/bin:/bin" npm_config_cache="$H/cache/npm" npm_config_update_notifier=false \
      npm ci --ignore-scripts --no-audit --no-fund
  ) >>"$LOGFILE" 2>&1 || fail "HyperFrames could not be installed."
  [ -s "$HF_DIR/node_modules/gsap/dist/gsap.min.js" ] || fail "GSAP (the animation library) did not install as expected."
  stamp_set hyperframes "$KEY"
fi

# --- Whisper model ----------------------------------------------------------
MODEL_DIR="$H/models/$WHISPER_MODEL_NAME"
KEY="$WHISPER_MODEL_COMMIT+$WHISPER_WEIGHTS_SHA256"
if [ "$SKIP_MODEL" = 1 ]; then
  say "[6/7] Speech model: skipped (--skip-model)"
elif stamp_ok model "$KEY" && [ -f "$MODEL_DIR/weights.safetensors" ]; then
  say "[6/7] Speech model ($WHISPER_MODEL_NAME): already installed"
else
  say "[6/7] Downloading the speech model (1.6 GB, the longest step; safe to stop and run again)..."
  mkdir -p "$MODEL_DIR"
  base="https://huggingface.co/$WHISPER_MODEL_REPO/resolve/$WHISPER_MODEL_COMMIT"
  fetch "$base/config.json" "$MODEL_DIR/config.json" "$WHISPER_CONFIG_SHA256"
  part="$MODEL_DIR/weights.safetensors.part"
  have="$( [ -f "$part" ] && wc -c < "$part" | tr -d ' ' || echo 0 )"
  if [ "$have" -gt "$WHISPER_WEIGHTS_BYTES" ]; then rm -f "$part"; fi
  curl -fL --proto '=https' --tlsv1.2 --retry 3 --silent --show-error -C - -o "$part" "$base/weights.safetensors" >>"$LOGFILE" 2>&1 \
    || fail "The speech model download did not finish. Run the installer again to resume."
  if [ "$(sha_of "$part")" != "$WHISPER_WEIGHTS_SHA256" ]; then
    rm -f "$part"
    fail "The speech model did not match its expected fingerprint, so it was discarded."
  fi
  mv "$part" "$MODEL_DIR/weights.safetensors"
  stamp_set model "$KEY"
fi

# --- Folders ----------------------------------------------------------------
say "[7/7] Creating folders..."
mkdir -p "$H/workspace" "$H/logs"

say ""
say "Core install finished. Run the doctor to confirm everything works."
