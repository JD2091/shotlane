#!/usr/bin/env bash
# ShotLane self-test: runs every pipeline script in bin/ on generated sample files.
# Uses a throwaway workspace, so your own videos and settings are never touched.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: selftest.sh [--home DIR] [--quick] [--help]

Runs each script in bin/ on a short generated sample video and checks the results
(sizes, frame rates, loudness, captions, cuts). Prints one line per check.

Options:
  --home DIR   ShotLane tools folder (also: SHOTLANE_HOME). Default: ~/ShotLane
  --quick      Skip the speech steps (transcribe, remove-silence, translate-subs)
  --help       Show this help

Exit code: 0 = everything passed, 1 = something failed.
USAGE
}

SHOTLANE_HOME="${SHOTLANE_HOME:-$HOME/ShotLane}"
QUICK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --home) [ $# -ge 2 ] || { echo "--home needs a folder" >&2; exit 2; }; SHOTLANE_HOME="$2"; shift 2 ;;
    --quick) QUICK=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done
export SHOTLANE_HOME
PYV="$SHOTLANE_HOME/.venv/bin/python"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/.." && pwd)"
BIN="$REPO/bin"
FF="$SHOTLANE_HOME/tools/bin/ffmpeg"
FP="$SHOTLANE_HOME/tools/bin/ffprobe"
[ -x "$FF" ] || { echo "ShotLane isn't installed yet. Run /setup first." >&2; exit 1; }

mkdir -p "$SHOTLANE_HOME/tmp"
T="$(mktemp -d "$SHOTLANE_HOME/tmp/selftest.XXXXXX")"
trap 'rm -rf "$T"' EXIT
export SHOTLANE_WORKSPACE="$T/ws"
PASS=0 FAIL=0

ok() { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$1"; }
bad() { FAIL=$((FAIL + 1)); printf 'FAIL  %s\n' "$1"; }
check() { # check "label" command...
  local label="$1"; shift
  if "$@" >"$T/out.txt" 2>&1; then ok "$label"; else bad "$label"; sed 's/^/        /' "$T/out.txt" | tail -n 5; fi
}
vinfo() { "$FP" -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$1" | head -n 1; }
lufs() { "$FF" -nostdin -hide_banner -i "$1" -af ebur128 -f null - 2>&1 | awk '/Integrated loudness/ { f=1 } f && /I:/ { print $2; exit }'; }
secs() { "$FP" -v error -show_entries format=duration -of csv=p=0 "$1" | head -n 1; }
near() { awk -v a="$1" -v b="$2" -v t="$3" 'BEGIN { d=a-b; if (d<0) d=-d; exit !(d <= t) }'; }

echo "ShotLane self-test (temporary files in $T)"
"$REPO/examples/sample-assets/make-samples.sh" "$T/assets" >/dev/null
SAMPLE="$T/assets/sample.mp4"
"$BIN/new-workspace" --profile tech-demo --target "$T/ws" >/dev/null
"$PYV" -I - "$T" <<'PY'
import json, sys
t = sys.argv[1]
p = f"{t}/ws/profile/brand.json"
d = json.load(open(p))
d["logo_path"] = f"{t}/assets/logo.png"
d["logo"] = {"corner": "top-right", "size_percent": 10, "opacity": 0.8}
json.dump(d, open(p, "w"))
PY
sed -i '' 's/^languages: .*/languages: [en, es]/' "$T/ws/profile/profile.yaml"
"$PYV" -I - "$T" <<'PY'
import json, sys
t = sys.argv[1]
json.dump({"words": [{"word": " Hello", "start": 0.2, "end": 0.6}, {"word": " there", "start": 0.6, "end": 1.0}]}, open(f"{t}/assets/words.json", "w"))
json.dump({"before_image": f"{t}/assets/logo.png", "after_image": f"{t}/assets/logo.png", "before_label": "Old", "after_label": "New"}, open(f"{t}/assets/ba-inputs.json", "w"))
PY

# Every script answers --help
for s in new-video transcribe clean-audio export thumbnail remove-silence overlay-logo translate-subs fetch-reference clean-up critic-checks mark-published; do
  check "$s --help" "$BIN/$s" --help
done

# new-video
cp "$SAMPLE" "$T/ws/inbox/selftest-demo.mp4"
check "new-video moves the recording into raw/" "$BIN/new-video" selftest-demo
RAW="$T/ws/projects/selftest-demo/raw/selftest-demo.mp4"
if [ -f "$RAW" ] && [ ! -e "$T/ws/inbox/selftest-demo.mp4" ]; then ok "inbox is emptied only after the copy is checked"; else bad "inbox/raw state after new-video"; fi
check "new-video is safe to run again" "$BIN/new-video" selftest-demo

# export presets
"$BIN/export" "$RAW" reel >/dev/null && R="$T/ws/projects/selftest-demo/exports/selftest-demo-reel.mp4"
if [ "$(vinfo "$R")" = "1080,1920,30/1" ]; then ok "reel is 1080x1920 at 30 fps"; else bad "reel size/fps: $(vinfo "$R")"; fi
"$BIN/export" "$RAW" demo --out "$T/demo.mp4" >/dev/null
if [ "$(vinfo "$T/demo.mp4")" = "1920,1080,30/1" ]; then ok "demo is 1920x1080 at 30 fps"; else bad "demo size/fps"; fi
"$BIN/export" "$RAW" square --out "$T/sq.mp4" >/dev/null
if [ "$(vinfo "$T/sq.mp4")" = "1080,1080,30/1" ]; then ok "square is 1080x1080"; else bad "square size"; fi
if near "$(lufs "$R")" -14 2.5; then ok "export loudness is close to -14 LUFS ($(lufs "$R"))"; else bad "export loudness: $(lufs "$R")"; fi
"$BIN/export" "$RAW" gif --out "$T/s.gif" >/dev/null
gb="$(wc -c < "$T/s.gif" | tr -d ' ')"
gw="$("$FP" -v error -show_entries stream=width -of csv=p=0 "$T/s.gif" | head -n 1)"
if [ "$gb" -lt 8000000 ] && [ "$gw" -le 800 ] && [ -f "$T/s.mp4" ]; then ok "gif is under 8 MB and 800 px wide, with an MP4 version"; else bad "gif: $gb bytes, ${gw}px"; fi
if "$BIN/export" "$RAW" demo --out "$T/ws/projects/selftest-demo/raw/nope.mp4" >/dev/null 2>&1; then bad "export refused to write into raw/"; else ok "export refuses to write into raw/"; fi

# clean-audio, overlay-logo
check "clean-audio" "$BIN/clean-audio" "$SAMPLE" "$T/clean.mp4"
if near "$(lufs "$T/clean.mp4")" -14 2.5; then ok "clean-audio loudness is close to -14 LUFS ($(lufs "$T/clean.mp4"))"; else bad "clean-audio loudness: $(lufs "$T/clean.mp4")"; fi
check "overlay-logo" "$BIN/overlay-logo" "$SAMPLE" "$T/logo.mp4"
if [ "$(vinfo "$T/logo.mp4" | cut -d, -f1,2)" = "1280,720" ]; then ok "overlay-logo keeps the picture size"; else bad "overlay-logo size"; fi

# motion-graphics templates (each rendered as a still with the tech-demo brand)
TPLIN="$REPO/templates/hyperframes/samples/sample-inputs.json"
for t in title-card lower-third step-callout before-after outro-cta word-captions; do
  check "template $t (16:9 still)" "$BIN/render-template" "$t" "$T/tpl-$t.png" --brand "$T/ws/profile/brand.json" --inputs "$TPLIN"
done
check "template word-captions (9:16 still)" "$BIN/render-template" word-captions "$T/tpl-cap-p.png" --portrait --brand "$T/ws/profile/brand.json" --inputs "$TPLIN"
check "template word-captions from a transcribe words file" "$BIN/render-template" word-captions "$T/tpl-cap-w.png" --words "$T/assets/words.json" --brand "$T/ws/profile/brand.json"
check "template before-after with pictures" "$BIN/render-template" before-after "$T/tpl-ba.png" --brand "$T/ws/profile/brand.json" --inputs "$T/assets/ba-inputs.json"
check "thumbnail" "$BIN/thumbnail" "$T/ws/projects/selftest-demo" --title "Selftest title" --tag TUTORIAL
if [ -s "$T/ws/projects/selftest-demo/thumbnails/thumbnail-16x9.png" ] && [ -s "$T/ws/projects/selftest-demo/thumbnails/thumbnail-9x16.png" ]; then ok "thumbnail made both sizes"; else bad "thumbnail files missing"; fi
check "template lower-third video (see-through)" "$BIN/render-template" lower-third "$T/tpl-lt.mov"
pf="$("$FP" -v error -show_entries stream=pix_fmt -of csv=p=0 "$T/tpl-lt.mov")"
if [[ "$pf" == *yuva* ]]; then ok "template video keeps a see-through background"; else bad "template video has no alpha"; fi
# Full-frame check: every row of an opaque video must be painted (a bug once left the bottom ~88 px blank)
check "template title-card video" "$BIN/render-template" title-card "$T/tpl-tc.mp4"
"$FF" -nostdin -loglevel error -y -ss 2 -i "$T/tpl-tc.mp4" -frames:v 1 "$T/tc-frame.png"
rowluma() { "$FF" -nostdin -hide_banner -i "$1" -vf "crop=iw:1:0:$2,signalstats,metadata=print:key=lavfi.signalstats.YAVG" -f null - 2>&1 | grep -o 'YAVG=[0-9.]*' | head -n 1 | cut -d= -f2; }
if awk -v a="$(rowluma "$T/tc-frame.png" 1075)" 'BEGIN { exit !(a < 100) }'; then ok "video frame is painted to the bottom edge"; else bad "video frame bottom rows are blank"; fi
# Captions must show text at a smaller size too (the same bug hid them)
check "word-captions video at 1280x720" "$BIN/render-template" word-captions "$T/tpl-cap720.mov" --size 1280x720 --inputs "$TPLIN" --brand "$T/ws/profile/brand.json"
"$FF" -nostdin -loglevel error -y -ss 4.4 -i "$T/tpl-cap720.mov" -vf "format=rgba,alphaextract" -frames:v 1 "$T/cap-alpha.png"
if [ "$(wc -c < "$T/cap-alpha.png")" -gt 8000 ]; then ok "captions are visible in a 1280x720 video"; else bad "captions missing in the 1280x720 video"; fi
# the brand really changes the colours: the same template with an empty brand must differ
check "template with the neutral brand" "$BIN/render-template" title-card "$T/tpl-neutral.png"
if ! cmp -s "$T/tpl-title-card.png" "$T/tpl-neutral.png"; then ok "brand colours change the result"; else bad "brand had no effect"; fi

# export --preview
"$BIN/export" "$RAW" reel --preview >/dev/null
P="$T/ws/projects/selftest-demo/exports/preview.mp4"
if [ "$(vinfo "$P")" = "540,960,30/1" ]; then ok "export --preview makes a half-size preview.mp4"; else bad "preview size: $(vinfo "$P")"; fi

# critic-checks
if "$BIN/critic-checks" "$T/assets/bad.mp4" --format reel --ban "Acme" --out "$T/critic-bad" >"$T/critic-bad.txt" 2>&1; then bad "critic fails a faulty clip"; else ok "critic fails a faulty clip (exit code 1)"; fi
for want in "FAIL  loudness" "FAIL  clipping" "FAIL  black frames" "FAIL  banned on-screen text" "WARN  safe area"; do
  if grep -q "^$want" "$T/critic-bad.txt"; then ok "critic reports: $want"; else bad "critic missed: $want"; sed 's/^/        /' "$T/critic-bad.txt" | tail -n 12; fi
done
if grep -qi "acme" "$T/critic-bad/ocr.txt"; then ok "critic reads on-screen text (macOS Vision)"; else bad "OCR did not find the test words"; fi
if "$BIN/critic-checks" "$T/clean.mp4" --format demo --out "$T/critic-ok" >"$T/critic-ok.txt" 2>&1; then ok "critic passes a clean clip (no FAIL lines)"; else bad "critic failed a clean clip"; sed 's/^/        /' "$T/critic-ok.txt" | tail -n 12; fi
"$BIN/critic-checks" "$T/logo.mp4" --format demo --expect-logo --out "$T/critic-logo" >"$T/critic-logo.txt" 2>&1 || true
if grep -q "^PASS  logo" "$T/critic-logo.txt"; then ok "critic sees the logo that overlay-logo added"; else bad "critic did not find the logo"; fi
"$BIN/critic-checks" "$T/clean.mp4" --format demo --expect-logo --out "$T/critic-nologo" >"$T/critic-nologo.txt" 2>&1 || true
if grep -q "^FAIL  logo" "$T/critic-nologo.txt"; then ok "critic notices a missing logo"; else bad "critic missed a missing logo"; fi
printf '1\n00:00:01,000 --> 00:00:03,000\nToday we use hyper frames and Hyperframes.\n' > "$T/c.srt"
"$PYV" -I "$BIN/_sl.py" critic-text --captions "$T/c.srt" --glossary "$T/ws/profile/glossary.txt" > "$T/ct.txt" 2>&1 || true
if grep -q "^FAIL|caption spelling" "$T/ct.txt" && grep -q "^WARN|caption spelling" "$T/ct.txt"; then ok "critic flags a wrong caption spelling (FAIL) and wrong capitals (WARN)"; else bad "caption spelling check"; cat "$T/ct.txt"; fi

# fetch-reference
check "fetch-reference copies a file" "$BIN/fetch-reference" "$SAMPLE"
if "$BIN/fetch-reference" https://example.com/video >/dev/null 2>&1; then bad "fetch-reference link needs --yes"; else ok "fetch-reference won't download a link without --yes"; fi

if [ "$QUICK" = 0 ]; then
  # transcribe + glossary
  check "transcribe" "$BIN/transcribe" "$RAW"
  CAP="$T/ws/projects/selftest-demo/captions/selftest-demo"
  if [ -s "$CAP.srt" ] && grep -q 'HyperFrames' "$CAP.srt"; then ok "captions written, and the glossary spelling HyperFrames is used"; else bad "captions or glossary spelling"; fi
  if "$PYV" -I - "$CAP.json" <<'PY'
import json, sys
w = json.load(open(sys.argv[1]))["words"]
assert len(w) >= 8 and all("start" in x and "end" in x for x in w)
PY
  then ok "word timings are in the .json"; else bad "word timings missing"; fi
  # glossary 'wrong => Right' rule and word merging
  if "$PYV" -I - "$BIN" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import _sl
fixes = {_sl._squash("HyperFrames"): "HyperFrames", _sl._squash("cloud code"): "Claude Code"}
w = [{"word": " hyper", "start": 0, "end": .3}, {"word": " frames,", "start": .3, "end": .6}, {"word": " cloud", "start": .6, "end": .9}, {"word": " code.", "start": .9, "end": 1.2}]
out, n = _sl.apply_glossary(w, fixes)
assert "".join(x["word"] for x in out) == " HyperFrames, Claude Code.", out
PY
  then ok "glossary merges split words (hyper frames -> HyperFrames)"; else bad "glossary merge"; fi
  # remove-silence
  check "remove-silence" "$BIN/remove-silence" "$RAW" "$T/tight.mp4"
  before="$(secs "$RAW")"; after="$(secs "$T/tight.mp4")"
  if awk -v b="$before" -v a="$after" 'BEGIN { exit !(a < b - 2.5 && a > 4) }'; then ok "remove-silence cut the long pauses ($(printf "%.1f" "$before") s to $(printf "%.1f" "$after") s)"; else bad "remove-silence length: $before -> $after"; fi
  # translate-subs
  check "translate-subs prepare" "$BIN/translate-subs" prepare "$CAP.srt" es
  if "$BIN/translate-subs" apply "$CAP.srt" es >/dev/null 2>&1; then bad "translate-subs rejects an untranslated file"; else ok "translate-subs rejects an untranslated file"; fi
  "$PYV" -I - "$CAP.es.work.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
for c in d["cues"]:
    c["translation"] = c["text"] + " (es)"
json.dump(d, open(p, "w"))
PY
  check "translate-subs apply" "$BIN/translate-subs" apply "$CAP.srt" es
fi

# Studio (local review page): checks live in studio/selftest.py and print PASS/FAIL lines
while IFS= read -r line; do
  case "$line" in
    PASS*) PASS=$((PASS + 1)); printf '%s\n' "$line" ;;
    FAIL*) FAIL=$((FAIL + 1)); printf '%s\n' "$line" ;;
  esac
done < <("$PYV" -I "$REPO/studio/selftest.py" 2>/dev/null || true)

# mark-published (needs a final export and publish.md)
if "$BIN/mark-published" selftest-demo >/dev/null 2>&1; then bad "mark-published refuses a project with no publish.md"; else ok "mark-published refuses a project with no publish.md"; fi
echo "# publish" > "$T/ws/projects/selftest-demo/publish.md"
check "mark-published" "$BIN/mark-published" selftest-demo
if [ -f "$T/ws/projects/selftest-demo/published" ]; then ok "mark-published wrote the published marker"; else bad "published marker missing"; fi
check "mark-published is safe to run again" "$BIN/mark-published" selftest-demo
rm -f "$T/ws/projects/selftest-demo/published"

# clean-up
touch "$T/ws/projects/selftest-demo/published"
echo x > "$T/ws/projects/selftest-demo/work/junk.txt"
touch -t 202501010000 "$RAW"
check "clean-up (preview)" "$BIN/clean-up"
if [ -f "$RAW" ] && [ -f "$T/ws/projects/selftest-demo/work/junk.txt" ]; then ok "clean-up preview changes nothing"; else bad "clean-up preview changed files"; fi
check "clean-up --apply" "$BIN/clean-up" --apply
if [ -f "$T/ws/archive/selftest-demo/raw/selftest-demo.mp4" ] && [ ! -e "$T/ws/projects/selftest-demo/work/junk.txt" ]; then ok "clean-up archived old raw/ (moved, not deleted) and emptied work/"; else bad "clean-up result"; fi

echo
echo "$PASS passed, $FAIL failed."
[ "$FAIL" = 0 ] && echo "Everything works." || echo "Something needs attention. Details are in $SHOTLANE_HOME/logs/."
[ "$FAIL" = 0 ]
