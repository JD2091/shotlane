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

# What a project needs before a final may be made (6f): a preview, a finished check, the approval and the "Render final" click.
checked_cut() { # checked_cut PROJECT: as if critic-checks and the critic had finished on its preview
  "$PYV" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); from studio import approvals as a; a.mark_checked(sys.argv[2])' "$REPO" "$1"
  echo "Checked." > "$1/qa.md"
}
approve_cut() { # approve_cut PROJECT [render-final]
  "$PYV" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); from studio import approvals as a; a.record(sys.argv[2], "cut", "approve"); [a.note_event(sys.argv[2], e) for e in sys.argv[3:]]' "$REPO" "$@"
}
ready_for_final() { # ready_for_final PROJECT SOURCE
  "$BIN/export" "$2" reel --preview >/dev/null && checked_cut "$1" && approve_cut "$1" render-final
}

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
for s in new-video transcribe clean-audio export thumbnail remove-silence overlay-logo translate-subs fetch-reference clean-up critic-checks mark-published teardown-stats analytics-stats render-short cut-plan face-track find-stills find-takes whats-next prepare-cap; do
  check "$s --help" "$BIN/$s" --help
done

# Skills may run every script they name (otherwise the creator gets a permission prompt, TERMINAL_DEBT 5 and 10)
missing=""
for sd in "$REPO"/skills/*/; do
  [ -f "$sd/SKILL.md" ] || continue
  allowed="$(sed -n 's/^allowed-tools: //p' "$sd/SKILL.md")"
  named="$(cat "$sd/SKILL.md" "$sd"references/*.md 2>/dev/null | grep -oE 'bin/[a-z][a-z-]*' | sort -u || true)"
  for n in $named; do
    [ -f "$REPO/$n" ] || continue
    case "$allowed" in *"/$n\""*) : ;; *) missing="$missing $(basename "$sd"):$n" ;; esac
  done
done
if [ -z "$missing" ]; then ok "every script a skill names is in its allowed-tools"; else bad "skills name scripts they may not run:$missing"; fi
missing=""
setup_allowed="$(sed -n 's/^allowed-tools: //p' "$REPO/skills/setup/SKILL.md")"
for a in "$REPO"/setup/addons/*.sh; do
  n="setup/addons/$(basename "$a")"
  case "$n" in */_*) continue ;; esac
  case "$setup_allowed" in *"/$n\""*) : ;; *) missing="$missing $n" ;; esac
done
if [ -z "$missing" ]; then ok "/setup may run every app add-on installer"; else bad "/setup cannot run:$missing"; fi

# glossary-export (one correct spelling per line, for OpenWhispr's word-list import)
printf '# comment\n\nClaude Code\nhyper frames => HyperFrames\nFFmpeg\nFFM peg => FFmpeg\n  Claude Code  \n' > "$T/ws/profile/glossary.txt"
check "glossary-export --help" "$BIN/glossary-export" --help
check "glossary-export from the profile glossary" "$BIN/glossary-export"
if [ "$(cat "$T/ws/profile/glossary-words.txt" 2>/dev/null)" = "$(printf 'Claude Code\nHyperFrames\nFFmpeg')" ]; then ok "glossary-export keeps correct spellings once each, in order"; else bad "glossary-export output: $(tr '\n' '|' < "$T/ws/profile/glossary-words.txt" 2>/dev/null)"; fi
check "glossary-export is safe to run again" "$BIN/glossary-export"
check "glossary-export --out" "$BIN/glossary-export" --out "$T/gw.txt"
if [ -s "$T/gw.txt" ]; then ok "glossary-export wrote the --out file"; else bad "glossary-export --out file missing"; fi
mkdir -p "$T/ws/projects/gx/raw"
if "$BIN/glossary-export" --out "$T/ws/projects/gx/raw/w.txt" >/dev/null 2>&1; then bad "glossary-export must refuse raw/"; else ok "glossary-export refuses to write into raw/"; fi
if "$BIN/glossary-export" --glossary "$T/no-such-glossary.txt" >/dev/null 2>&1; then bad "glossary-export must fail without a glossary"; else ok "glossary-export fails plainly without a glossary"; fi
cp "$REPO/profiles/tech-demo/glossary.txt" "$T/ws/profile/glossary.txt"

# new-video
cp "$SAMPLE" "$T/ws/inbox/selftest-demo.mp4"
check "new-video moves the recording into raw/" "$BIN/new-video" selftest-demo
RAW="$T/ws/projects/selftest-demo/raw/selftest-demo.mp4"
if [ -f "$RAW" ] && [ ! -e "$T/ws/inbox/selftest-demo.mp4" ]; then ok "inbox is emptied only after the copy is checked"; else bad "inbox/raw state after new-video"; fi
check "new-video is safe to run again" "$BIN/new-video" selftest-demo
# new-video: a recording whose name does not contain the project name (for example a Cap recording) must be reported, not ignored
cp "$SAMPLE" "$T/ws/inbox/Built-in Retina Display (Display) 2026-12-28 04.22 PM.mp4"
"$BIN/new-video" selftest-other >"$T/nv-other.txt" 2>&1 || true
if [ -f "$T/ws/inbox/Built-in Retina Display (Display) 2026-12-28 04.22 PM.mp4" ]; then ok "new-video leaves a non-matching recording in inbox/"; else bad "new-video must not move a non-matching recording"; fi
if grep -q "Built-in Retina Display" "$T/nv-other.txt" && grep -q -e "--all" "$T/nv-other.txt" && ! grep -q "put your recordings in" "$T/nv-other.txt"; then ok "new-video names the non-matching files and says how to bring them in"; else bad "new-video must list non-matching inbox files and mention --all"; fi
"$BIN/new-video" selftest-other --all >/dev/null 2>&1 || true
if [ -f "$T/ws/projects/selftest-other/raw/Built-in Retina Display (Display) 2026-12-28 04.22 PM.mp4" ]; then ok "new-video --all brings a Cap-named recording in"; else bad "new-video --all with a name that has spaces and brackets"; fi
# new-video: Cap's editable project folder (.cap) stays in inbox/; only the exported .mp4 is a recording (Decision 67)
mkdir -p "$T/ws/inbox/selftest-cap.cap/content"; : > "$T/ws/inbox/selftest-cap.cap/project-config.json"
"$BIN/new-video" selftest-cap --all >/dev/null 2>&1 || true
if [ -d "$T/ws/inbox/selftest-cap.cap" ] && [ ! -e "$T/ws/projects/selftest-cap/raw/selftest-cap.cap" ]; then ok "new-video leaves Cap's .cap project folder in inbox/"; else bad "new-video must not move a .cap folder"; fi

# export presets
ready_for_final "$T/ws/projects/selftest-demo" "$RAW"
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
# transcribe --out to a folder that doesn't exist yet: still refused inside raw/, also through a link, and nothing is created there
if "$BIN/transcribe" "$RAW" --out "$T/ws/projects/selftest-demo/raw/caps/new" >/dev/null 2>&1; then bad "transcribe must refuse a new folder inside raw/"; else ok "transcribe refuses a new folder inside raw/"; fi
ln -s "$T/ws/projects/selftest-demo/raw" "$T/rawlink-t"
if "$BIN/transcribe" "$RAW" --out "$T/rawlink-t/new" >/dev/null 2>&1; then bad "transcribe must refuse a new folder through a link into raw/"; else ok "transcribe refuses a new folder through a link into raw/"; fi
if [ ! -e "$T/ws/projects/selftest-demo/raw/caps" ] && [ ! -e "$T/ws/projects/selftest-demo/raw/new" ]; then ok "transcribe creates nothing inside raw/ when it refuses"; else bad "transcribe created a folder inside raw/"; fi

# clean-audio, overlay-logo
check "clean-audio" "$BIN/clean-audio" "$SAMPLE" "$T/clean.mp4"
if near "$(lufs "$T/clean.mp4")" -14 2.5; then ok "clean-audio loudness is close to -14 LUFS ($(lufs "$T/clean.mp4"))"; else bad "clean-audio loudness: $(lufs "$T/clean.mp4")"; fi
check "overlay-logo" "$BIN/overlay-logo" "$SAMPLE" "$T/logo.mp4"
if [ "$(vinfo "$T/logo.mp4" | cut -d, -f1,2)" = "1280,720" ]; then ok "overlay-logo keeps the picture size"; else bad "overlay-logo size"; fi

# motion-graphics templates (each rendered as a still with the tech-demo brand)
TPLIN="$REPO/templates/hyperframes/samples/sample-inputs.json"
# Nothing in a template may load from the web: every script, style, font and picture is a local file
remote="$(grep -rnEi --include='*.html' --include='*.css' --include='*.js' "(src|href)[[:space:]]*=[[:space:]]*[\"']?(https?:)?//|(url\(|@import|import\()[[:space:]]*[\"']?(https?:)?//" "$REPO/templates/hyperframes" || true)"
if [ -z "$remote" ]; then ok "templates load nothing from the web"; else bad "templates load files from the web"; printf '%s\n' "$remote" | cut -c1-200 | sed 's/^/        /'; fi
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

# GSAP really runs: a still taken mid-animation must differ from the finished one. (A still rendered
# without GSAP looks finished at every moment and reports no error.)
check "template still taken mid-animation" "$BIN/render-template" title-card "$T/tpl-early.png" --brand "$T/ws/profile/brand.json" --inputs "$TPLIN" --at 0.2
if [ -s "$T/tpl-early.png" ] && ! cmp -s "$T/tpl-title-card.png" "$T/tpl-early.png"; then ok "template animations run"; else bad "template animations do not run"; fi
# Without the pinned GSAP, render-template must stop with a plain message
mkdir -p "$T/nogsap/tools/hyperframes/node_modules"
ln -s "$SHOTLANE_HOME/.venv" "$T/nogsap/.venv"
ln -s "$SHOTLANE_HOME/tools/node" "$T/nogsap/tools/node"
ln -s "$SHOTLANE_HOME/tools/hyperframes/node_modules/.bin" "$T/nogsap/tools/hyperframes/node_modules/.bin"
if SHOTLANE_HOME="$T/nogsap" "$BIN/render-template" title-card "$T/nogsap.png" >"$T/out.txt" 2>&1; then bad "render-template ran without GSAP"
elif grep -q 'GSAP.*Run /setup' "$T/out.txt"; then ok "render-template says what to do when GSAP is missing"; else bad "missing GSAP message"; fi

# export --preview
"$BIN/export" "$RAW" reel --preview >/dev/null
P="$T/ws/projects/selftest-demo/exports/preview.mp4"
if [ "$(vinfo "$P")" = "540,960,30/1" ]; then ok "export --preview makes a half-size preview.mp4"; else bad "preview size: $(vinfo "$P")"; fi

# a final made from one of the editor's working files is named after the project
mkdir -p "$T/ws/projects/my-clip-reel/work" "$T/ws/projects/my-clip/work"
"$FF" -v error -y -f lavfi -i "testsrc2=s=270x480:r=30:d=1" -f lavfi -i "sine=f=300:d=1" -c:v libx264 -pix_fmt yuv420p -c:a aac "$T/ws/projects/my-clip-reel/work/reel.mp4"
cp "$T/ws/projects/my-clip-reel/work/reel.mp4" "$T/ws/projects/my-clip/work/cut.mp4"
cp "$T/ws/projects/my-clip-reel/work/reel.mp4" "$T/ws/projects/my-clip/work/short-1.mp4"
ready_for_final "$T/ws/projects/my-clip-reel" "$T/ws/projects/my-clip-reel/work/reel.mp4"
ready_for_final "$T/ws/projects/my-clip" "$T/ws/projects/my-clip/work/cut.mp4"
for x in my-clip-reel/work/reel my-clip/work/cut my-clip/work/short-1; do "$BIN/export" "$T/ws/projects/$x.mp4" reel >/dev/null 2>&1 || true; done
if [ -s "$T/ws/projects/my-clip-reel/exports/my-clip-reel.mp4" ] && [ -s "$T/ws/projects/my-clip/exports/my-clip-reel.mp4" ]; then ok "a final from a working file is named after the project"; else bad "final export names: $(find "$T/ws/projects/my-clip-reel/exports" "$T/ws/projects/my-clip/exports" -name '*.mp4' | tr '\n' ' ')"; fi
if [ -s "$T/ws/projects/my-clip/exports/short-1-reel.mp4" ]; then ok "other files keep their own name when exported"; else bad "export renamed a file that has its own name"; fi

# --- safe finish: start (6f items 1 and 2)
G="$T/ws/projects/gate"
mkdir -p "$G/work" "$G/exports" "$T/elsewhere"
"$FF" -v error -y -f lavfi -i "testsrc2=s=270x480:r=30:d=3" -f lavfi -i "sine=f=300:d=3" -c:v libx264 -pix_fmt yuv420p -c:a aac "$G/work/reel.mp4"
"$FF" -v error -y -f lavfi -i "testsrc2=s=270x480:r=30:d=2" -f lavfi -i "sine=f=500:d=2" -c:v libx264 -pix_fmt yuv420p -c:a aac "$T/elsewhere/other.mp4"
cp "$G/work/reel.mp4" "$T/elsewhere/reel.keep.mp4"
ln -s "$G/work/reel.mp4" "$T/elsewhere/link.mp4"
cut_is() { [ "$("$PYV" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); from studio import approvals as a; print(a.status(sys.argv[2], "cut"))' "$REPO" "$G")" = "$1" ]; }
no_final() { # no_final "label" "words in the message" export arguments...: refused, and nothing is written
  local label="$1" want="$2" out="$G/exports/gate-reel.mp4"; shift 2
  rm -f "$out" "$T/elsewhere/final.mp4"
  if "$BIN/export" "$@" >"$T/gate.txt" 2>&1; then bad "$label"
  elif grep -qi -- "$want" "$T/gate.txt" && [ ! -e "$out" ] && [ ! -e "$T/elsewhere/final.mp4" ]; then ok "$label"
  else bad "$label (message or leftovers)"; tail -n 4 "$T/gate.txt" | sed 's/^/        /'; fi
}
no_final "no final before there is a preview" "preview" "$G/work/reel.mp4" reel
check "a preview needs no approval" "$BIN/export" "$G/work/reel.mp4" reel --preview
no_final "no final before the quality check" "quality check" "$G/work/reel.mp4" reel
if cut_is not-ready; then ok "no cut card before the quality check"; else bad "the cut card appeared without a check"; fi
echo "Written too early." > "$G/qa.md"
"$BIN/critic-checks" "$G/exports/preview.mp4" --format demo >"$T/gate-critic.txt" 2>&1 || true
if cut_is not-ready; then ok "a qa.md from before the check doesn't count"; else bad "an old qa.md was accepted"; fi
echo "Checked." > "$G/qa.md"
if cut_is waiting; then ok "the cut card appears after the check and qa.md"; else bad "no cut card after the check"; tail -n 4 "$T/gate-critic.txt" | sed 's/^/        /'; fi
no_final "no final before the cut is approved" "approve" "$G/work/reel.mp4" reel
no_final "saving to another folder doesn't get around the approval" "approve" "$G/work/reel.mp4" reel --out "$T/elsewhere/final.mp4"
no_final "a link from another folder doesn't get around the approval" "approve" "$T/elsewhere/link.mp4" reel --out "$T/elsewhere/final.mp4"
no_final "another video can't be saved into the project as its final" "approve" "$T/elsewhere/other.mp4" reel --out "$G/exports/gate-reel.mp4"
approve_cut "$G"
no_final "no final before Render final is clicked" "Render final" "$G/work/reel.mp4" reel
approve_cut "$G" render-final
no_final "an approval doesn't cover another video" "preview" "$T/elsewhere/other.mp4" reel --out "$G/exports/gate-reel.mp4"
cp "$T/elsewhere/other.mp4" "$G/work/reel.mp4"
no_final "no final when the working file changed after the preview" "changed" "$G/work/reel.mp4" reel
cp "$T/elsewhere/reel.keep.mp4" "$G/work/reel.mp4"
check "the final is made once everything is in order" "$BIN/export" "$G/work/reel.mp4" reel
if [ "$(vinfo "$G/exports/gate-reel.mp4")" = "1080,1920,30/1" ]; then ok "and it is full size"; else bad "approved final missing or wrong size"; fi
for v in gate-reel preview; do "$BIN/critic-checks" "$G/exports/$v.mp4" --format demo >/dev/null 2>&1 || true; done
if cut_is approved; then ok "checking the final, or the same preview again, keeps the approval"; else bad "a second check voided the approval"; fi
echo "Checked twice." > "$G/qa.md"
if cut_is stale; then ok "a changed qa.md still voids the approval"; else bad "a changed qa.md kept the approval"; fi
"$BIN/export" "$T/elsewhere/other.mp4" reel --preview --out "$G/exports/preview.mp4" >/dev/null 2>&1 || true
if cut_is not-ready; then ok "a new preview needs a new check"; else bad "the old check counted for a new preview"; fi
mkdir -p "$T/elsewhere/projects/holiday"
cp "$T/elsewhere/other.mp4" "$T/elsewhere/projects/holiday/clip.mp4"
check "a file outside ShotLane exports as before, also in a folder called projects" "$BIN/export" "$T/elsewhere/projects/holiday/clip.mp4" reel --out "$T/elsewhere/holiday.mp4"

# whats-next (the rules are tested in studio/selftest.py)
WN="$T/wn"; mkdir -p "$WN/inbox" "$WN/projects/one" "$WN/projects/two/raw"
echo "# One" > "$WN/projects/one/script.md"; echo x > "$WN/projects/two/published"
"$BIN/whats-next" one --workspace "$WN" >"$T/wn1.txt" 2>&1 || true
if grep -q "^  Next, for the creator: .*Studio" "$T/wn1.txt" && grep -q "^  Still to do: " "$T/wn1.txt"; then ok "whats-next names the next step and who does it"; else bad "whats-next one project"; sed 's/^/        /' "$T/wn1.txt"; fi
"$BIN/whats-next" --workspace "$WN" >"$T/wn2.txt" 2>&1 || true
if [ "$(grep -c -e "^one: " -e "^two: " "$T/wn2.txt")" = 2 ]; then ok "whats-next without a name gives one line per project"; else bad "whats-next list"; sed 's/^/        /' "$T/wn2.txt"; fi
if "$BIN/whats-next" nope --workspace "$WN" >"$T/wn3.txt" 2>&1; then bad "whats-next with an unknown project"; elif grep -q "can't find" "$T/wn3.txt"; then ok "whats-next says when it can't find a project"; else bad "whats-next unknown-project message"; fi
missing=""
for s in new-video director writer shorts editor critic review publisher publish-pack; do grep -q 'bin/whats-next" <' "$REPO/skills/$s/SKILL.md" || missing="$missing $s"; done
if [ -z "$missing" ]; then ok "every stage skill runs whats-next"; else bad "stage skills without whats-next:$missing"; fi
# --- safe finish: end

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

# render-short (vertical Short: face panel, zoom that follows the action, captions)
"$PYV" -I - "$T" <<'PY'
import json, sys
t = sys.argv[1]
ws = ["Here", "is", "the", "moving", "white", "square", "on", "screen"]
json.dump({"words": [{"word": " " + w, "start": round(0.2 + i * 0.7, 2), "end": round(0.8 + i * 0.7, 2)} for i, w in enumerate(ws)]}, open(f"{t}/assets/screen-words.json", "w"))
PY
SCR="$T/assets/screen.mp4"
check "render-short makes a vertical Short" "$BIN/render-short" "$SCR" --words "$T/assets/screen-words.json" --face-box 1090,20,400,240 --hook "Selftest hook" --brand "$T/ws/profile/brand.json" --plan-out "$T/rs-plan.json" --out "$T/short.mp4"
if [ "$(vinfo "$T/short.mp4")" = "1080,1920,30/1" ]; then ok "render-short output is 1080x1920 at 30 fps"; else bad "render-short size: $(vinfo "$T/short.mp4")"; fi
if grep -q aac <<<"$("$FP" -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$T/short.mp4")" && near "$(secs "$T/short.mp4")" "$(secs "$SCR")" 0.3; then ok "render-short keeps the audio and the length"; else bad "render-short audio or length"; fi
if "$PYV" -I - "$T/rs-plan.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
k = p["crop_keyframes"]
assert k[-1]["x"] - k[0]["x"] > 150, "crop did not move right"
assert p["caption_events"] == 8 and p["hook"] is True, "caption count"
PY
then ok "render-short: the zoom window follows the moving square"; else bad "render-short plan: zoom did not follow / caption count"; fi
# the white square must be visible in the zoomed panel at the end (a fixed crop would have lost it)
white() { "$FF" -nostdin -hide_banner -loglevel error -ss "$1" -i "$T/short.mp4" -frames:v 1 -vf "crop=1080:590:0:800,format=gray" -f rawvideo - | "$PYV" -I -c "import sys; d=sys.stdin.buffer.read(); print(sum(1 for b in d if b>235))"; }
if [ "$(white 5.4)" -gt 400 ] && [ "$(white 0.6)" -gt 400 ]; then ok "render-short keeps the moving square in view (start and end)"; else bad "render-short lost the square: start $(white 0.6), end $(white 5.4)"; fi
if "$BIN/render-short" "$SCR" --words "$T/assets/screen-words.json" --out "$T/ws/projects/selftest-demo/raw/x.mp4" >/dev/null 2>&1; then bad "render-short must not write into raw/"; else ok "render-short refuses to write into raw/"; fi
# a portrait phone clip is stored sideways with a rotation flag: it must look the same as the upright clip
for v in upright rotated; do
  check "render-short on the $v portrait clip" "$BIN/render-short" "$T/assets/$v.mp4" --words "$T/assets/words.json" --layout center --out "$T/rs-$v.mp4"
done
sim="$("$FF" -nostdin -hide_banner -i "$T/rs-rotated.mp4" -i "$T/rs-upright.mp4" -lavfi ssim -f null - 2>&1 | sed -nE 's/.*All:([0-9.]+).*/\1/p' | tail -n 1)"
if awk -v s="${sim:-0}" 'BEGIN { exit !(s > 0.95) }'; then ok "render-short respects the rotation flag of phone video"; else bad "render-short crops rotated phone video wrongly (match ${sim:-none})"; fi
# captions and a long hook must stay inside the critic's safe area in every layout
for l in screen-face screen center; do
  fb=(); [ "$l" != screen-face ] || fb=(--face-box "1090,20,400,240")
  "$BIN/render-short" "$SCR" --words "$T/assets/screen-words.json" --layout "$l" ${fb[@]+"${fb[@]}"} --hook "Three shortcuts that save an hour every day" --out "$T/safe-$l.mp4" >/dev/null 2>&1 || true
  "$BIN/critic-checks" "$T/safe-$l.mp4" --format reel --out "$T/critic-$l" >"$T/critic-$l.txt" 2>&1 || true
  if grep -q "^PASS  safe area" "$T/critic-$l.txt" && grep -qi "shortcuts" "$T/critic-$l/ocr.txt" && grep -q "HERE IS" "$T/critic-$l/ocr.txt"; then ok "render-short $l: captions and hook stay in the safe area"; else bad "render-short $l: text outside the safe area"; grep "safe area" "$T/critic-$l.txt" | sed 's/^/        /' || true; fi
done
# a face box that can't work gets a plain explanation, not "the file may be damaged"
boxmsg() { # boxmsg "label" BOX "expected words"
  if "$BIN/render-short" "$SCR" --words "$T/assets/screen-words.json" --face-box "$2" --out "$T/box.mp4" >"$T/box.txt" 2>&1; then bad "$1: should have been refused"
  elif grep -qi "$3" "$T/box.txt" && ! grep -qi "damaged" "$T/box.txt"; then ok "$1"; else bad "$1"; tail -n 4 "$T/box.txt" | sed 's/^/        /'; fi
}
boxmsg "render-short explains a face box that is too tall" 1090,20,300,600 "too tall"
boxmsg "render-short explains a face box outside the picture" 1400,20,400,240 "outside the picture"
# A square or round bubble: the face panel stops at about a third of the height, and the screen gets the rest
"$FF" -v error -y -f lavfi -i "color=c=gray:s=1920x1080:r=30:d=2" -vf "drawbox=x=50:y=50:w=380:h=380:color=red:t=fill,drawbox=x=50:y=50:w=380:h=20:color=lime:t=fill,drawbox=x=50:y=410:w=380:h=20:color=blue:t=fill" "$T/bubble.mp4"
check "render-short accepts a square face box" "$BIN/render-short" "$T/bubble.mp4" --words "$T/assets/screen-words.json" --face-box 50,50,380,380 --plan-out "$T/sq-plan.json" --out "$T/box-sq.mp4"
"$BIN/render-short" "$T/bubble.mp4" --words "$T/assets/screen-words.json" --face-box 50,50,380,380 --zoom 1.4 --plan-out "$T/sq14-plan.json" --out "$T/box-sq14.mp4" >/dev/null 2>&1 || true
if "$PYV" -I - "$T/sq-plan.json" "$T/sq14-plan.json" "$T/rs-plan.json" <<'PYEOF' 2>/dev/null
import json, sys
sq, sq14, wide = (json.load(open(f))["panels"] for f in sys.argv[1:])
assert sq["face_height"] == 660 and sq["screen_height"] == 750 and abs(sq["zoom"] - 2) < 0.01, sq
assert sq14["face_height"] == 660 and abs(sq14["zoom"] - 1.4) < 0.01, sq14
assert wide["face_height"] == 648 and abs(wide["zoom"] - 1.4) < 0.01, wide
PYEOF
then ok "render-short: a square bubble leaves most of the picture to the screen, and a wide one is as before"; else bad "render-short: panel sizes for a square and a wide bubble"; fi
rgb() { "$FF" -v error -ss 1 -i "$T/box-sq.mp4" -frames:v 1 -vf "crop=2:2:540:$1,format=rgb24,scale=1:1" -f rawvideo - | od -An -tu1 | awk 'NF { print ($1 > 150 && $2 < 90 && $3 < 90) ? "red" : ($2 > 150 && $1 < 90) ? "green" : ($3 > 150 && $1 < 90) ? "blue" : "other" }'; }
if [ "$(rgb 14) $(rgb 330) $(rgb 644) $(rgb 900)" = "green red blue other" ]; then ok "render-short shows the whole bubble, top to bottom, and the screen under it"; else bad "render-short square bubble: $(rgb 14) $(rgb 330) $(rgb 644) $(rgb 900)"; fi

# face layout: one fixed crop on the speaker, planned from made-up face positions (no real faces in this repo)
"$PYV" -I - "$T" <<'PY'
import json, sys
t = sys.argv[1]
def face(cx, cy=0.35, w=0.12, h=0.22, roll=0.0, conf=0.9):
    return {"x": cx - w / 2, "y": cy - h / 2, "w": w, "h": h, "roll": roll, "conf": conf}
def save(name, samples, luma=150):
    json.dump({"version": 1, "fps": 2, "samples": [{"t": i / 2, "luma": luma, "faces": f} for i, f in enumerate(samples)]},
              open(f"{t}/track-{name}.json", "w"))
save("gaps", [[face(0.3)], [], [face(0.31)], [face(0.95)], [face(0.3)], [face(0.29)], [], [face(0.3)], [face(0.3)], [face(0.3)]])
save("edge", [[face(0.05, w=0.1)]] * 10)
save("two", [[face(0.7, w=0.16, h=0.3), face(0.2)]] * 10)
save("none", [[]] * 10)
save("stray", [[face(0.9)]] + [[]] * 11)
save("moves", [[face(0.3)]] * 8 + [[face(0.8)]] * 4)
save("dark", [[face(0.3, roll=-1.3)]] * 3 + [[]] * 7, luma=25)
save("darknone", [[]] * 10, luma=25)
save("sideways", [[face(0.5, roll=-1.6)]] * 10)
save("chin", [[face(0.5, cy=0.5, w=0.25, h=0.45)]] * 10)
save("portrait", [[face(0.2)]] * 10)
ws = ["I", "want", "to", "show", "you.", "Now", "watch", "this", "part", "closely"]
json.dump({"words": [{"word": " " + w, "start": round(i * 0.3, 2), "end": round(i * 0.3 + 0.28, 2)} for i, w in enumerate(ws)]}, open(f"{t}/breaks.json", "w"))
PY
splan() { # splan NAME SIZE LAYOUT [WORDS]: only the planning step, so no rendering
  rm -f "$T/sp-$1.json"
  "$PYV" -I "$BIN/_shorts.py" plan --video "$SCR" --words "${4:-$T/assets/words.json}" --work "$T/sp-$1" --ffmpeg "$FF" --src-size "$2" --duration 6 \
    --layout "$3" --track "$T/track-$1.json" --plan-out "$T/sp-$1.json" >"$T/sp-$1.txt" 2>&1 || true
}
pcheck() { # pcheck "label" NAME 'python condition on p (the plan) and n (its notes)'
  if "$PYV" -I -c 'import json,sys; p=json.load(open(sys.argv[1])); n=" ".join(p["notes"]).lower(); sys.exit(0 if eval(sys.argv[2]) else 1)' "$T/sp-$2.json" "$3" 2>/dev/null; then ok "$1"
  else bad "$1"; { tail -n 3 "$T/sp-$2.txt"; cut -c1-300 "$T/sp-$2.json"; } 2>/dev/null | sed 's/^/        /' || true; fi
}
for n in gaps edge two none stray moves dark darknone sideways chin; do splan "$n" 1920x1080 face; done
splan portrait 1080x1920 face
# the crop is 606 wide in a 1920x1080 picture; a face at 30% of the width is centred at x = 576
pcheck "face crop: gaps and a stray detection don't move it" gaps 'abs(p["crop"][0] + p["crop"][2]/2 - 576) < 20 and p["crop"][2] == 606'
pcheck "face crop: stays inside the picture near an edge" edge 'p["crop"][0] == 0 and p["crop"][2] == 606'
pcheck "face crop: two faces, stays with the larger one and says so" two 'abs(p["crop"][0] + p["crop"][2]/2 - 1344) < 5 and "more than one face" in n'
pcheck "face crop: no face falls back to the centre and says so" none 'abs(p["crop"][0] - 657) <= 2 and "no face" in n and "dark" not in n'
pcheck "face crop: one stray detection counts as no face" stray 'abs(p["crop"][0] - 657) <= 2 and "no face" in n'
pcheck "face crop: warns with the time when the face leaves the crop" moves 'abs(p["crop"][0] + p["crop"][2]/2 - 576) < 5 and "outside the crop" in n and "0:04" in n'
pcheck "face crop: no such warning when the face stays put" gaps '"outside the crop" not in n'
pcheck "face crop: a dark clip still uses the faces found, says too dark, not sideways" dark 'abs(p["crop"][0] + p["crop"][2]/2 - 576) < 5 and "too dark" in n and "sideways" not in n'
pcheck "face crop: dark with no face says too dark, not no face" darknone '"too dark" in n and "no face" not in n'
pcheck "face crop: a sideways clip gets a warning" sideways '"sideways" in n'
pcheck "face crop: a portrait clip is not cropped" portrait 'p["crop"] == [0, 0, 1080, 1920]'
pcheck "captions sit above the bottom 35% in the face layout" gaps '1920 - p["caption_margin"] <= 1248'
pcheck "captions move back down when they would cover the chin, and say so" chin '1920 - p["caption_margin"] > 1400 and "chin" in n'
cp "$T/track-none.json" "$T/track-breaks.json"; splan breaks 1920x1080 face "$T/breaks.json"
pcheck "captions break after a sentence and don't end on a tiny word" breaks 'p["pages"][:3] == ["I want", "to show you.", "Now watch this"]'
# the real thing: Vision runs on a clip without a face, and the finished picture has the captions in the right place
check "face-track runs on a clip without a face" "$BIN/face-track" "$SCR" --out "$T/scr.faces.json"
if "$PYV" -I -c 'import json,sys; d=json.load(open(sys.argv[1])); s=d["samples"]; assert len(s)>=10 and all(0<=x["luma"]<=255 for x in s) and not any(x["faces"] for x in s)' "$T/scr.faces.json" 2>/dev/null; then ok "face-track lists the samples, their brightness and no faces"; else bad "face-track output"; fi
if "$BIN/face-track" "$SCR" --out "$T/ws/projects/selftest-demo/raw/f.json" >/dev/null 2>&1 || [ ! -x "$BIN/face-track" ]; then bad "face-track must refuse raw/"; else ok "face-track refuses to write into raw/"; fi
"$BIN/render-short" "$SCR" --words "$T/assets/screen-words.json" --layout face --out "$T/face.mp4" >"$T/face.txt" 2>&1 || true
if [ "$(vinfo "$T/face.mp4" 2>/dev/null)" = "1080,1920,30/1" ] && grep -qi "no face" "$T/face.txt"; then ok "render-short --layout face finds the faces itself and explains the centre crop"; else bad "render-short --layout face"; tail -n 4 "$T/face.txt" | sed 's/^/        /' || true; fi
"$FF" -nostdin -loglevel error -y -ss 1.0 -i "$T/face.mp4" -frames:v 1 "$T/face.png" 2>/dev/null || true
if "$PYV" -I "$BIN/_sl.py" ocr "$T/face.png" 2>/dev/null | "$PYV" -I -c 'import json,sys; l=[x for x in json.load(sys.stdin)[0]["lines"] if "HERE" in x["text"]]; assert l and all(x["y"]+x["h"] <= 0.655 for x in l)' 2>/dev/null; then ok "captions in the finished picture end above the bottom 35%"; else bad "caption height in the finished picture"; fi
if "$BIN/render-short" "$SCR" --words "$T/assets/words.json" --layout screen --track "$T/track-none.json" --out "$T/x.mp4" >"$T/x.txt" 2>&1 || ! grep -q -- "--track" "$T/x.txt" || grep -q "Unknown option" "$T/x.txt"; then bad "render-short must refuse --track with another layout"; else ok "render-short refuses --track with another layout"; fi

# remove-silence on a clip whose frame rate changes: sound and picture must stay together
"$PYV" -I - "$T" <<'PY'
import json, sys
json.dump({"words": [{"word": " w", "start": s, "end": s + 0.5} for s in (0.5, 3.0, 9.0, 11.0)]}, open(f"{sys.argv[1]}/assets/vfr-words.json", "w"))
PY
# --keep-ms 150 fixes the cut points, so the timings below stay exact whatever the default margin is
check "remove-silence on a variable-frame-rate clip" "$BIN/remove-silence" "$T/assets/vfr.mp4" "$T/vfr-tight.mp4" --words "$T/assets/vfr-words.json" --keep-ms 150
slen() { "$FP" -v error -select_streams "$2:0" -show_entries stream=duration -of csv=p=0 "$1" | head -n 1; }
if near "$(slen "$T/vfr-tight.mp4" v)" "$(slen "$T/vfr-tight.mp4" a)" 0.15; then ok "remove-silence keeps sound and picture the same length"; else bad "remove-silence: picture $(slen "$T/vfr-tight.mp4" v) s, sound $(slen "$T/vfr-tight.mp4" a) s"; fi
# the picture turns white at 9.0 s, which is 2.1 s after the cuts
luma() { "$FF" -nostdin -hide_banner -ss "$2" -i "$1" -frames:v 1 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG" -f null - 2>&1 | grep -o 'YAVG=[0-9.]*' | head -n 1 | cut -d= -f2; }
if awk -v a="$(luma "$T/vfr-tight.mp4" 1.8)" -v b="$(luma "$T/vfr-tight.mp4" 2.4)" 'BEGIN { exit !(a != "" && a < 60 && b > 200) }'; then ok "remove-silence cuts the picture at the right moments"; else bad "remove-silence: the picture has drifted from the sound"; fi
# remove-silence keeps the whole word and 150 ms after the SOUND ends: on real recordings Whisper puts phrase-final
# word ends a median 115 ms (up to 400 ms) before the sound ends (6e step 0), so the cut edges move to the real
# quiet point (6e step 3; before that, Decision 79 kept a flat 300 ms).
# Tones at 1.0-2.0 s and 4.0-5.0 s, word timings that end 0.3 s early like Whisper's.
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=6" -f lavfi -i "sine=f=440:d=6,volume='if(between(t,1,2)+between(t,4,5),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/tail.mp4"
"$PYV" -I - "$T" <<'PY'
import json, sys
json.dump({"words": [{"word": " one", "start": 1.0, "end": 1.7}, {"word": " two", "start": 4.0, "end": 4.7}]}, open(f"{sys.argv[1]}/assets/tail-words.json", "w"))
PY
check "remove-silence on a clip with early word ends" "$BIN/remove-silence" "$T/assets/tail.mp4" "$T/tail-tight.mp4" --words "$T/assets/tail-words.json"
# kept: 0.85-2.15 and 3.85-5.15 = 2.6 s (by word times alone, 0.85-1.85 and 3.85-4.85 = 2.0 s)
if near "$(secs "$T/tail-tight.mp4" 2>/dev/null || echo 0)" 2.6 0.1; then ok "remove-silence keeps the whole word and 150 ms after the sound ends"; else bad "remove-silence edges: $(secs "$T/tail-tight.mp4" 2>/dev/null) s kept, expected 2.6"; fi
if [ -s "$T/tail-tight.json" ] && [ -s "$T/tail-tight.srt" ] && [ -s "$T/tail-tight.plan.json" ] && [ -s "$T/tail-tight.edges.tsv" ]; then ok "remove-silence writes moved captions, its plan and the edge table next to the video"; else bad "remove-silence side files missing"; fi
check "remove-silence with --min-ms 500 shrinks the default margin to fit" "$BIN/remove-silence" "$T/assets/tail.mp4" "$T/tail-500.mp4" --words "$T/assets/tail-words.json" --min-ms 500
if "$BIN/remove-silence" "$T/assets/tail.mp4" "$T/tail-bad.mp4" --words "$T/assets/tail-words.json" --min-ms 500 --keep-ms 300 >/dev/null 2>&1; then bad "remove-silence must refuse --keep-ms over half of --min-ms"; else ok "remove-silence still refuses --keep-ms over half of --min-ms"; fi

# cut-plan: an edit plan (time ranges of the recording, in play order) is cut and joined, and the words move with it.
# Source: 6 s, the picture gets brighter every second (Y = 20, 60, 100, 140, 180, 220), a tone only in seconds 1 and 3.
"$FF" -v error -y -f lavfi -i "nullsrc=s=320x240:r=30:d=6,geq=lum='20+40*floor(T)':cb=128:cr=128" -f lavfi -i "sine=f=440:d=6,volume='if(between(t,1,2)+between(t,3,4),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/steps.mp4"
"$PYV" -I - "$T" <<'PY'
import json, sys
t = sys.argv[1]
w = [(" dropped", 2.5, 2.8), (" one", 1.2, 1.5), (" three", 3.1, 3.4), (" straddle", 3.7, 4.1), (" five", 5.5, 5.8)]
json.dump({"words": [{"word": a, "start": s, "end": e} for a, s, e in w]}, open(f"{t}/assets/steps-words.json", "w"))
def plan(name, ranges, version=1, src="steps.mp4"):
    json.dump({"version": version, "sources": [src], "words": "steps-words.json", "snap": False,
               "ranges": [{"src": 0, "a": a, "b": b} for a, b in ranges]}, open(f"{t}/assets/{name}.plan.json", "w"))
plan("good", [(3, 4), (1, 2), (5, 6)])
plan("overlap", [(1, 2.5), (2, 3)])
plan("toolong", [(5, 7)])
plan("tiny", [(1, 1.05)])
plan("v2", [(1, 2)], version=2)
plan("nosrc", [(1, 2)], src="missing.mp4")
json.dump({"version": 1, "sources": ["vfr.mp4"], "ranges": [{"src": 0, "a": 9, "b": 10}, {"src": 0, "a": 0.5, "b": 1.5}]}, open(f"{t}/assets/vfr.plan.json", "w"))
PY
SRC_MD5="$(md5 -q "$T/assets/steps.mp4")"
check "cut-plan cuts ranges out of order" "$BIN/cut-plan" --plan "$T/assets/good.plan.json" --out "$T/cp/cut.mp4"
if near "$(secs "$T/cp/cut.mp4" 2>/dev/null || echo 0)" 3.0 0.07; then ok "cut-plan output is as long as the ranges"; else bad "cut-plan length $(secs "$T/cp/cut.mp4" 2>/dev/null)"; fi
# play order 3-4, 1-2, 5-6: brightness 140, 60, 220
if awk -v a="$(luma "$T/cp/cut.mp4" 0.5)" -v b="$(luma "$T/cp/cut.mp4" 1.5)" -v c="$(luma "$T/cp/cut.mp4" 2.5)" 'BEGIN { exit !(a > 125 && a < 155 && b > 45 && b < 75 && c > 205) }'; then ok "cut-plan joins the picture in plan order, not recording order"; else bad "cut-plan picture order: $(luma "$T/cp/cut.mp4" 0.5) $(luma "$T/cp/cut.mp4" 1.5) $(luma "$T/cp/cut.mp4" 2.5)"; fi
vol() { "$FF" -nostdin -hide_banner -ss "$2" -t 0.6 -i "$1" -vn -af volumedetect -f null - 2>&1 | sed -nE 's/.*mean_volume: (-?[0-9.inf]+) dB.*/\1/p' | tail -n 1; }
if awk -v a="$(vol "$T/cp/cut.mp4" 0.2)" -v b="$(vol "$T/cp/cut.mp4" 1.2)" -v c="$(vol "$T/cp/cut.mp4" 2.2)" 'BEGIN { exit !(a > -30 && b > -30 && (c == "-inf" || c < -60)) }'; then ok "cut-plan keeps the sound with its picture"; else bad "cut-plan sound order: $(vol "$T/cp/cut.mp4" 0.2) $(vol "$T/cp/cut.mp4" 1.2) $(vol "$T/cp/cut.mp4" 2.2)"; fi
if "$PYV" -I - "$T/cp/cut.json" <<'PY'
import json, sys
w = [(x["word"].strip(), round(x["start"], 3), round(x["end"], 3)) for x in json.load(open(sys.argv[1]))["words"]]
assert w == [("three", 0.1, 0.4), ("straddle", 0.7, 1.0), ("one", 1.2, 1.5), ("five", 2.5, 2.8)], w
PY
then ok "cut-plan moves the word timings (and trims a word at a cut, drops one outside)"; else bad "cut-plan word timings"; fi
if [ -s "$T/cp/cut.srt" ] && grep -q "three" "$T/cp/cut.srt"; then ok "cut-plan writes captions for the cut"; else bad "cut-plan captions missing"; fi
# the Mac's hardware encoder (7x faster on phone 4K, Open Q #47); the software encoder if it fails
venc() { "$FP" -v error -select_streams v:0 -show_entries stream_tags=encoder -of csv=p=0 "$1" 2>/dev/null; }
if grep -q h264_videotoolbox <<<"$(venc "$T/cp/cut.mp4")"; then ok "cut-plan uses the Mac's hardware encoder"; else bad "cut-plan encoder: $(venc "$T/cp/cut.mp4")"; fi
if SHOTLANE_HW_ENCODER=no_such_encoder "$BIN/cut-plan" --plan "$T/assets/good.plan.json" --out "$T/cp/sw.mp4" >"$T/cp-sw.txt" 2>&1 \
  && grep -q libx264 <<<"$(venc "$T/cp/sw.mp4")" && grep -qi "software encoder" "$T/cp-sw.txt" && near "$(secs "$T/cp/sw.mp4")" 3.0 0.07; then
  ok "cut-plan falls back to the software encoder when the hardware one fails"; else bad "cut-plan fallback: $(venc "$T/cp/sw.mp4") $(tail -n 2 "$T/cp-sw.txt" | tr '\n' ' ')"; fi
if [ "$(md5 -q "$T/assets/steps.mp4")" = "$SRC_MD5" ]; then ok "cut-plan never changes the source"; else bad "cut-plan changed the source"; fi
refuse() { # refuse "label" plan "expected words"
  if "$BIN/cut-plan" --plan "$T/assets/$2.plan.json" --out "$T/cp/$2.mp4" >"$T/cp-msg.txt" 2>&1; then bad "$1: should have been refused"
  elif grep -qi "$3" "$T/cp-msg.txt"; then ok "$1"; else bad "$1 (message: $(tail -n 2 "$T/cp-msg.txt" | tr '\n' ' '))"; fi
}
refuse "cut-plan refuses overlapping ranges" overlap "overlap"
refuse "cut-plan refuses a range past the end of the recording" toolong "past the end"
refuse "cut-plan refuses a range under 0.1 s" tiny "0.1"
refuse "cut-plan refuses an unknown plan version" v2 "version"
refuse "cut-plan explains a missing source" nosrc "can't find"
mkdir -p "$T/ws/projects/cutp/raw" "$T/ws/projects/cutp/captions"
cp "$T/assets/steps.mp4" "$T/ws/projects/cutp/raw/steps.mp4"
cp "$T/assets/steps-words.json" "$T/ws/projects/cutp/captions/steps.json"
if "$BIN/cut-plan" --plan "$T/assets/good.plan.json" --out "$T/ws/projects/cutp/raw/x.mp4" >/dev/null 2>&1; then bad "cut-plan must refuse to write into raw/"; else ok "cut-plan refuses to write into raw/"; fi
ln -s "$T/ws/projects/cutp/raw" "$T/cp-rawlink"
if "$BIN/cut-plan" --plan "$T/assets/good.plan.json" --out "$T/cp-rawlink/x.mp4" >/dev/null 2>&1; then bad "cut-plan must refuse a link into raw/"; else ok "cut-plan refuses a link that leads into raw/"; fi
if "$BIN/cut-plan" --plan "$T/assets/good.plan.json" --out "$T/assets/steps.mp4" >/dev/null 2>&1; then bad "cut-plan must not replace its source"; else ok "cut-plan refuses to replace its source"; fi
# --keep in a project: plan, video, words and captions go to work/, the words come from captions/, raw/ is untouched
check "cut-plan --keep in a project (times as m:ss too)" "$BIN/cut-plan" "$T/ws/projects/cutp/raw/steps.mp4" --keep "0:03-0:04, 1-2,5-6" --no-snap
CPW="$T/ws/projects/cutp/work"
if [ -s "$CPW/cut.mp4" ] && [ -s "$CPW/cut.json" ] && [ -s "$CPW/cut.srt" ] && [ -s "$CPW/cut.plan.json" ]; then ok "cut-plan --keep writes the cut, words, captions and plan into work/"; else bad "cut-plan --keep outputs missing in work/"; fi
if "$PYV" -I - "$CPW/cut.plan.json" "$CPW/cut.json" "$T/cp/cut.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
assert p["version"] == 1 and p["sources"] == ["../raw/steps.mp4"] and p["words"] == "../captions/steps.json" and p["snap"] is False, p
assert [(r["a"], r["b"]) for r in p["ranges"]] == [(3, 4), (1, 2), (5, 6)], p["ranges"]
assert json.load(open(sys.argv[2]))["words"] == json.load(open(sys.argv[3]))["words"]
PY
then ok "cut-plan --keep writes a plan with paths relative to work/, and the same words as --plan"; else bad "cut-plan --keep plan file"; fi
if [ "$(find "$T/ws/projects/cutp/raw" -mindepth 1 | wc -l | tr -d ' ')" = 1 ]; then ok "cut-plan writes nothing into raw/"; else bad "cut-plan wrote into raw/"; fi
check "cut-plan is safe to run again on its own plan" "$BIN/cut-plan" --plan "$CPW/cut.plan.json"
if near "$(secs "$CPW/cut.mp4")" 3.0 0.07; then ok "cut-plan re-run gives the same length"; else bad "cut-plan re-run length $(secs "$CPW/cut.mp4")"; fi
if "$BIN/cut-plan" "$T/assets/steps.mp4" --keep "4-3" --out "$T/cp/k.mp4" >/dev/null 2>&1; then bad "cut-plan must refuse a --keep range that ends before it starts"; else ok "cut-plan refuses a backwards --keep range"; fi
check "cut-plan on a variable-frame-rate clip" "$BIN/cut-plan" --plan "$T/assets/vfr.plan.json" --out "$T/cp/vfr.mp4"
if near "$(slen "$T/cp/vfr.mp4" v)" "$(slen "$T/cp/vfr.mp4" a)" 0.067 && near "$(secs "$T/cp/vfr.mp4")" 2.0 0.1; then ok "cut-plan keeps picture and sound within 2 frames on a variable-frame-rate clip"; else bad "cut-plan vfr: picture $(slen "$T/cp/vfr.mp4" v) s, sound $(slen "$T/cp/vfr.mp4" a) s"; fi
# the vfr picture turns white at 9.0 s, so the first second of the cut is white and the second is dark
if awk -v a="$(luma "$T/cp/vfr.mp4" 0.5)" -v b="$(luma "$T/cp/vfr.mp4" 1.5)" 'BEGIN { exit !(a > 200 && b < 60) }'; then ok "cut-plan cuts a variable-frame-rate picture at the right moments"; else bad "cut-plan vfr picture: $(luma "$T/cp/vfr.mp4" 0.5) $(luma "$T/cp/vfr.mp4" 1.5)"; fi

# Edges from the sound (6e step 3). Quiet is judged against each clip's own background noise.
# snap.mp4: tones at 1.0-2.0 and 4.0-5.0 s over quiet pink noise; word timings end 0.3 s early.
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=6" -f lavfi -i "sine=f=440:d=6,volume='if(between(t,1,2)+between(t,4,5),1,0)':eval=frame" \
  -f lavfi -i "anoisesrc=color=pink:amplitude=0.006:d=6" -filter_complex "[1:a][2:a]amix=inputs=2:normalize=0[a]" -map 0:v -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/snap.mp4"
check "remove-silence with quiet background noise" "$BIN/remove-silence" "$T/assets/snap.mp4" "$T/snap-tight.mp4" --words "$T/assets/tail-words.json"
if near "$(secs "$T/snap-tight.mp4" 2>/dev/null || echo 0)" 2.6 0.1; then ok "background noise doesn't stop the edges finding the real end of the sound"; else bad "snap with noise: $(secs "$T/snap-tight.mp4" 2>/dev/null) s, expected 2.6"; fi
# the word's tail (1.9-2.0 s in the recording) is at about 1.05-1.15 s in the cut; without snapping that is quiet
volw() { "$FF" -nostdin -hide_banner -ss "$2" -t "$3" -i "$1" -vn -af volumedetect -f null - 2>&1 | sed -nE 's/.*mean_volume: (-?[0-9.inf]+) dB.*/\1/p' | tail -n 1; }
if awk -v v="$(volw "$T/snap-tight.mp4" 1.04 0.1 2>/dev/null)" 'BEGIN { exit !(v != "" && v != "-inf" && v > -30) }'; then ok "the end of the word is kept"; else bad "the end of the word was cut (level $(volw "$T/snap-tight.mp4" 1.04 0.1))"; fi
if grep -q "snapped" "$T/snap-tight.edges.tsv" 2>/dev/null; then ok "the edge table says which edges moved"; else bad "edge table missing or has no moved edges"; fi
# cont.mp4: one tone with no break. An edge with no quiet point stays where it was and is flagged.
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=5" -f lavfi -i "sine=f=440:d=5" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/cont.mp4"
check "cut-plan where no quiet point exists" "$BIN/cut-plan" "$T/assets/cont.mp4" --keep "1-2.0333,3-4" --out "$T/cp/cont.mp4"
if near "$(secs "$T/cp/cont.mp4" 2>/dev/null || echo 0)" 2.033 0.05 && [ "$(grep -c "no quiet point" "$T/cp/cont.edges.tsv" 2>/dev/null)" -ge 2 ]; then ok "an edge with no quiet point is left where it was and flagged"; else bad "no-quiet-point edges: $(secs "$T/cp/cont.mp4" 2>/dev/null) s, $(grep -c "no quiet point" "$T/cp/cont.edges.tsv" 2>/dev/null) flagged"; fi
# the join at 1.033 s cuts the tone mid-wave: with 15 ms fades there is no click (no sample jump larger than the tone's own)
"$FF" -v error -y -i "$T/cp/cont.mp4" -vn -ac 1 -ar 48000 -f s16le "$T/cont.pcm"
if "$PYV" -I - "$T/cont.pcm" <<'PY'
import array, sys
a = array.array("h"); a.frombytes(open(sys.argv[1], "rb").read())
def jump(t0, t1):
    s = a[int(t0 * 48000):int(t1 * 48000)]
    return max(abs(s[i + 1] - s[i]) for i in range(len(s) - 1))
assert jump(1.023, 1.044) <= 1.5 * jump(0.4, 0.6), (jump(1.023, 1.044), jump(0.4, 0.6))
PY
then ok "joins fade, so a cut through sound doesn't click"; else bad "the join clicks"; fi
# ovl.mp4: tones at 1.0-2.0 and 2.2-3.0 s, and a plan keeping 150 ms of quiet next to the sound (as remove-silence
# does). Snapping would make the two ranges overlap in the 0.2 s gap; they meet in the middle instead.
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=4" -f lavfi -i "sine=f=440:d=4,volume='if(between(t,1,2)+between(t,2.2,3),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/ovl.mp4"
printf '{"version": 1, "sources": ["ovl.mp4"], "pad": 0.15, "ranges": [{"src": 0, "a": 0.5, "b": 1.95}, {"src": 0, "a": 2.25, "b": 3.0}]}\n' > "$T/assets/ovl.plan.json"
check "cut-plan with ranges that would overlap after snapping" "$BIN/cut-plan" --plan "$T/assets/ovl.plan.json" --out "$T/cp/ovl.mp4"
# met at about 2.1 s: 0.5-2.1 and 2.1-3.15 = 2.65 s (as planned: 1.45 + 0.75 = 2.2 s)
if awk -v d="$(secs "$T/cp/ovl.mp4" 2>/dev/null || echo 0)" 'BEGIN { exit !(d >= 2.55 && d <= 2.72) }' && grep -q "met the next range" "$T/cp/ovl.edges.tsv" 2>/dev/null; then ok "snapped ranges meet instead of overlapping"; else bad "overlap after snapping: $(secs "$T/cp/ovl.mp4" 2>/dev/null) s"; fi
check "cut-plan --no-snap" "$BIN/cut-plan" --plan "$T/assets/ovl.plan.json" --no-snap --out "$T/cp/ovl-ns.mp4"
if near "$(secs "$T/cp/ovl-ns.mp4" 2>/dev/null || echo 0)" 2.2 0.05; then ok "--no-snap keeps the planned edges"; else bad "--no-snap length $(secs "$T/cp/ovl-ns.mp4" 2>/dev/null)"; fi
# a gap inside a word (100 ms of quiet before a final "t") is not a place to cut: tone 1.0-2.0, gap, tone 2.1-2.3
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=4" -f lavfi -i "sine=f=440:d=4,volume='if(between(t,1,2)+between(t,2.1,2.3),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/gap.mp4"
check "cut-plan with a short gap inside a word" "$BIN/cut-plan" "$T/assets/gap.mp4" --keep "0.5-1.9" --out "$T/cp/gap.mp4"
if awk -v d="$(secs "$T/cp/gap.mp4" 2>/dev/null || echo 0)" 'BEGIN { exit !(d >= 1.8) }'; then ok "a short gap inside a word is not taken for the end of it"; else bad "cut inside the word: $(secs "$T/cp/gap.mp4" 2>/dev/null) s kept (the sound ends at 2.3 s)"; fi
# silent sound (a screen recording): no snapping, edges exactly as planned
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=5" -f lavfi -i "anullsrc=r=48000:cl=stereo:d=5" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$T/assets/silent.mp4"
check "cut-plan on a recording with silent sound" "$BIN/cut-plan" "$T/assets/silent.mp4" --keep "1-2,3-4" --out "$T/cp/silent.mp4"
if near "$(secs "$T/cp/silent.mp4" 2>/dev/null || echo 0)" 2.0 0.05 && grep -q "silent" "$T/cp/silent.edges.tsv" 2>/dev/null; then ok "silent recordings are cut exactly as planned"; else bad "silent recording: $(secs "$T/cp/silent.mp4" 2>/dev/null) s"; fi

# Reel checks in critic-checks (6e step 5a): one bad clip per check, and a good clip that passes them all.
Q="$T/crit"; mkdir -p "$Q"
# sounds that are cut out but have no words: tones with words at 1-2 and 4-5 s, and one without at 7.0-7.6 s
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=9" -f lavfi -i "sine=f=440:d=9,volume='if(between(t,1,2)+between(t,4,5)+between(t,7,7.6),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$Q/lost.mp4"
"$BIN/remove-silence" "$Q/lost.mp4" "$Q/lost-cut.mp4" --words "$T/assets/tail-words.json" >"$Q/lost.txt" 2>&1 || true
if grep -q "a sound at 0:07 of your recording that I couldn't match to any words" "$Q/lost.txt"; then ok "remove-silence says when it cuts out a sound with no words"; else bad "remove-silence is silent about a cut-out sound"; tail -n 3 "$Q/lost.txt" | sed 's/^/        /'; fi
if "$PYV" -I -c 'import sys; r=[l.split("\t") for l in open(sys.argv[1]).read().splitlines()[1:]]; assert len(r)==1 and abs(float(r[0][0])-7)<.1 and abs(float(r[0][1])-7.6)<.1, r' "$Q/lost-cut.removed.tsv" 2>/dev/null; then ok "the cut-out sound is listed with its times"; else bad "removed.tsv: $(tr '\n\t' '| ' < "$Q/lost-cut.removed.tsv" 2>/dev/null)"; fi
if [ -f "$T/tail-tight.removed.tsv" ] && [ "$(wc -l < "$T/tail-tight.removed.tsv" | tr -d ' ')" = 1 ]; then ok "a cut that only removes quiet lists nothing"; else bad "tail-tight.removed.tsv should have no rows"; fi
"$BIN/cut-plan" "$Q/lost.mp4" --keep "4-5" --words "$T/assets/tail-words.json" --out "$Q/lost-take.mp4" >"$Q/lost-take.txt" 2>&1 || true
if grep -q "a sound at 0:07" "$Q/lost-take.txt" && ! grep -q "a sound at 0:01" "$Q/lost-take.txt"; then ok "cut-plan lists only sounds without words, not words left out on purpose"; else bad "cut-plan cut-out sounds"; fi
# a sound just after a word (a cleared throat, or a short word the speech tool missed) is listed too (Open Q #53):
# words at 1-2 and 4-5 s, and a sound without a word at 2.2-2.33 s
"$FF" -v error -y -f lavfi -i "color=c=gray:s=320x240:r=30:d=6" -f lavfi -i "sine=f=440:d=6,volume='if(between(t,1,2)+between(t,2.2,2.33)+between(t,4,5),1,0)':eval=frame" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$Q/near.mp4"
printf '{"words": [{"word": " one", "start": 1.0, "end": 1.95}, {"word": " two", "start": 4.0, "end": 4.95}]}' > "$Q/near.json"
"$BIN/remove-silence" "$Q/near.mp4" "$Q/near-cut.mp4" --words "$Q/near.json" >"$Q/near.txt" 2>&1 || true
if grep -q "a sound at 0:02 of your recording" "$Q/near.txt"; then ok "a cut-out sound right after a word is listed too"; else bad "a cut-out sound right after a word is not listed"; fi

# clips for the picture checks: a caption at three heights, and other text low down
cl() { # cl NAME TEXT HEIGHT AUDIO_SECONDS
  "$FF" -v error -y -f lavfi -i "gradients=s=540x960:r=30:d=6:speed=0.05" -f lavfi -i "sine=f=300:d=$4" \
    -vf "drawbox=x=0:y=ih*$3-20:w=iw:h=100:color=black:t=fill,drawtext=text='$2':fontcolor=white:fontsize=48:x=(w-tw)/2:y=h*$3" \
    -af "volume=3" -c:v libx264 -pix_fmt yuv420p -c:a aac "$Q/$1.mp4" 2>/dev/null
  "$PYV" -I - "$Q/$1" <<'PY'
import json, sys
json.dump({"words": [{"word": " Hello", "start": 0.0, "end": 3.0}, {"word": " there", "start": 3.0, "end": 5.9}]}, open(sys.argv[1] + ".json", "w"))
open(sys.argv[1] + ".srt", "w").write("1\n00:00:00,000 --> 00:00:05,900\nHello there\n")
open(sys.argv[1] + ".edges.tsv", "w").write("range\tedge\tplanned\tused\tmoved_ms\tnote\n1\tstart\t0\t0\t+0\tstart of recording\n1\tend\t2\t2\t+0\tsnapped\n2\tstart\t4\t4\t+0\tsnapped\n2\tend\t8\t8\t+0\tend of recording\n")
open(sys.argv[1] + ".removed.tsv", "w").write("start\tend\n")
PY
}
cl good "HELLO THERE" 0.55 6; cl mid "HELLO THERE" 0.70 6; cl low "HELLO THERE" 0.86 6; cl other "ACME CORP" 0.86 6; cl short "HELLO THERE" 0.55 4
crit() { # crit NAME [extra options]: run the checks without the speech step
  local n="$1"; shift
  "$BIN/critic-checks" "$Q/$n.mp4" --format reel --cut "$Q/$n.mp4" --no-listen --out "$Q/out-$n" "$@" >"$Q/$n.txt" 2>&1 || true
}
crit good & crit mid & crit low & crit other & crit short & wait
want() { # want "label" NAME "regular expression"
  if grep -qE "$3" "$Q/$2.txt"; then ok "$1"; else bad "$1"; grep -E '^(PASS|WARN|FAIL)|nknown|wrong' "$Q/$2.txt" | cut -c1-160 | sed 's/^/        /' || true; fi
}
want "critic passes a good reel: length of picture and sound" good "^PASS  picture and sound"
want "critic passes a good reel: caption height" good "^PASS  caption height"
want "critic passes a good reel: cut points" good "^PASS  cut points"
want "critic passes a good reel: cut-out sounds" good "^PASS  cut-out sounds"
want "critic passes a good reel: captions fit the video" good "^PASS  caption timing"
want "critic fails a video whose sound is shorter than the picture" short "^FAIL  picture and sound"
want "critic fails captions in the bottom 20%" low "^FAIL  caption height"
if [ "$(grep -c "^WARN  caption height" "$Q/mid.txt")" = 1 ] && ! grep -q "^FAIL  caption height" "$Q/mid.txt"; then ok "critic warns once about captions between 20% and 35%"; else bad "caption height between 20% and 35%"; fi
if grep -q "^WARN  safe area.*ACME" "$Q/other.txt" && ! grep -q "^FAIL  caption height" "$Q/other.txt"; then ok "other text low on the screen is still only a warning"; else bad "other text low on the screen"; fi
# side files of the cut: a join with no quiet moment (1.5 s into the cut), a cut-out sound, captions of another cut
for n in join sound wrongcap; do for x in mp4 json srt edges.tsv removed.tsv; do cp "$Q/good.$x" "$Q/$n.$x"; done; done
printf 'range\tedge\tplanned\tused\tmoved_ms\tnote\n1\tstart\t0\t0\t+0\tstart of recording\n1\tend\t1.5\t1.5\t+0\tno quiet point\n2\tstart\t4\t4\t+0\tsnapped\n2\tend\t8.5\t8.5\t+0\tend of recording\n' > "$Q/join.edges.tsv"
printf 'start\tend\n31.2\t31.6\n' > "$Q/sound.removed.tsv"
printf '1\n00:00:01,000 --> 00:00:20,000\nHello there\n' > "$Q/wrongcap.srt"
crit join & crit sound & crit wrongcap & wait
want "critic warns about a cut with no quiet moment, with its time in the video" join "^WARN  cut points: .*0:01"
want "critic passes on the cut-out sound in the agreed words" sound "^WARN  cut-out sounds: I cut out a sound at 0:31 of your recording that I couldn't match to any words. Please check it wasn't something you said."
want "critic notices captions that belong to another cut" wrongcap "^WARN  caption timing"
# face missing: made-up tracks, two samples a second
"$PYV" -I - "$Q" <<'PY'
import json, sys
f = [{"x": .4, "y": .2, "w": .2, "h": .2, "roll": 0, "conf": .9}]
def save(n, on, luma=150):
    json.dump({"version": 1, "fps": 2, "samples": [{"t": i / 2, "luma": luma, "faces": f if o else []} for i, o in enumerate(on)]}, open(f"{sys.argv[1]}/f-{n}.json", "w"))
save("ok", [1] * 6 + [0, 0] + [1] * 12); save("gone", [1] * 6 + [0] * 5 + [1] * 9); save("dark", [1] * 6 + [0] * 5 + [1] * 9, 25); save("none", [0] * 20)
def words(n, text):
    json.dump({"words": [{"word": " " + w, "start": i * .5, "end": i * .5 + .4} for i, w in enumerate(text.split())]}, open(f"{sys.argv[1]}/w-{n}.json", "w"))
words("caps", "Hello, this is the clip number 4 and today we look at captions together")
words("same", "hello this is a clip number four and today we looked at captions together")
words("lost", "Hello this is the clip number 4 and captions together")
PY
hcheck() { # hcheck "label" "regular expression" helper arguments...
  local l="$1" r="$2"; shift 2
  if grep -qE "$r" <<<"$("$PYV" -I "$BIN/_sl.py" "$@" 2>&1 | tail -n 3)"; then ok "$l"; else bad "$l"; fi
}
hcheck "face check: a second without a face is fine" "^PASS\|face in picture" critic-face "$Q/f-ok.json"
hcheck "face check: warns with the time when the face is gone for over 1 s" "^WARN\|face in picture\|.*0:03" critic-face "$Q/f-gone.json"
hcheck "face check: in a dark picture it says too dark" "^WARN\|face in picture\|.*too dark" critic-face "$Q/f-dark.json"
hcheck "face check: no face at all" "^WARN\|face in picture\|.*no face" critic-face "$Q/f-none.json"
hcheck "caption words: different wording is not a missing word" "^PASS\|captions heard" critic-heard "$Q/w-caps.json" "$Q/w-same.json"
hcheck "caption words: 3 or more in a row that aren't heard are listed with the time" "^WARN\|captions heard\|.*0:04.*today we look at" critic-heard "$Q/w-caps.json" "$Q/w-lost.json"
crit good --talking-head
want "critic --talking-head looks for the face in the video" good "^WARN  face in picture: .*no face"
# Open Q #45: a refused output folder must not be created
mkdir -p "$T/ws/projects/q45/raw"
if "$BIN/critic-checks" "$Q/good.mp4" --out "$T/ws/projects/q45/raw/critic" >/dev/null 2>&1 || [ -e "$T/ws/projects/q45/raw/critic" ]; then bad "critic-checks leaves a folder in raw/ before refusing"; else ok "critic-checks refuses raw/ without creating a folder there"; fi

# find-takes: matching speech to the script (6e step 6). These use made-up word lists, so no speech tool is needed.
takes_test() { # takes_test "label" <<python; gets W(text, start, gap) -> words, find(), pick()
  local label="$1"
  { cat <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from _takes import find, choose, TakesError, tokens, sentences, takes_md
def W(text, at=0.0, step=0.3):
    return [{"word": " " + w, "start": round(at + i * step, 3), "end": round(at + i * step + step - 0.02, 3)} for i, w in enumerate(text.split())]
def by_id(r):
    return {t["id"]: t for s in r["sentences"] for t in s["takes"]}
PY
    cat; } > "$T/takes-unit.py"
  if "$PYV" -I "$T/takes-unit.py" "$BIN" >"$T/takes-unit.txt" 2>&1; then ok "$label"; else bad "$label"; tail -n 4 "$T/takes-unit.txt" | sed 's/^/        /'; fi
}
takes_test "find-takes reads only the spoken lines of a script, one sentence at a time" <<'PY'
s = sentences("# Title\n\n## Hook (0:00-0:03)\nOne simple idea works. It costs 3.5 dollars today!\nOn-screen: NOPE\n<!-- not\nthis -->\n> nor this\nVisual: no\n\n## CTA\nTry it now. Really.\n")
assert [x["text"] for x in s] == ["One simple idea works.", "It costs 3.5 dollars today!", "Try it now. Really."], s
assert [x["beat"] for x in s] == ["Hook", "Hook", "CTA"], s
PY
takes_test "find-takes picks the last complete take, never a later one that was cut short" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\n"
full = W("Write the plan on a small piece of paper.", 0) + W("Write the plan on a small piece of paper.", 6) + W("Write the plan on a", 12)
r = find(S, full, full)
s = r["sentences"][0]
assert [t["id"] for t in s["takes"]] == ["s1-a", "s1-b", "s1-c"], s
assert [t["complete"] for t in s["takes"]] == [True, True, False], s
assert s["suggested"] == "s1-b", s
PY
takes_test "find-takes shows a restart the full transcript hid, and starts the take after it" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\n"
full = W("Write the plan on a small piece of paper.", 0, 0.6)
parts = W("Write the plan on", 0) + W("Write the plan on a small piece of paper.", 2.4)
r = find(S, full, parts)
s = r["sentences"][0]
assert len(s["takes"]) == 2 and s["suggested"] == "s1-b", s
assert abs(s["takes"][1]["a"] - 2.4) < 0.01 and not s["takes"][0]["complete"], s
PY
takes_test "find-takes never picks a take that only the second listening heard (Decision 80)" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\n"
full = W("Write the plan on a small piece of paper.", 0)
r = find(S, full, full + W("Write the plan on a small piece of paper.", 8))
s = r["sentences"][0]
assert s["suggested"] == "s1-a" and len(s["takes"]) == 2 and not s["takes"][1]["complete"], s
r = find(S, [], full)
assert r["sentences"][0]["suggested"] is None, r
PY
takes_test "find-takes prefers a take without a repeated word over a later stumble" <<'PY'
S = "## A\nCaptions are checked against your glossary before you see the cut.\n"
full = W("Captions are checked against your glossary before you see the cut", 0) + W("Captions are checked against against your glossary before you see the cut", 8)
s = find(S, full, full)["sentences"][0]
assert s["suggested"] == "s1-a" and s["takes"][1]["complete"] and "against" in s["takes"][1]["note"], s
PY
takes_test "find-takes reports a missing sentence and speech that isn't in the script" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\nSend it to your friend tomorrow morning.\n"
full = W("Write the plan on a small piece of paper.", 0) + W("Sorry, let me start over", 6)
r = find(S, full, full)
assert r["missing"] == ["s2"] and r["sentences"][1]["takes"] == [], r
assert len(r["unmatched"]) == 1 and "Sorry" in r["unmatched"][0]["text"], r
PY
takes_test "find-takes matches Hindi, accented and Japanese text" <<'PY'
S = "## A\nहर वीडियो एक छोटे विचार से शुरू होता है।\nEl café está más allá del jardín.\n毎日動画を作ります。\n"
full = W("हर वीडियो एक छोटे विचार से शुरू होता है।", 0) + W("El cafe esta mas alla del jardín", 5) + W("毎日 動画 を 作り ます。", 10)
r = find(S, full, full)
assert [s["suggested"] for s in r["sentences"]] == ["s1-a", "s2-a", "s3-a"], r
assert tokens("वीडियो") == ["वीडियो"] and tokens("विचार") != tokens("वचर"), tokens("वीडियो")
cut = find(S, W("हर वीडियो एक छोटे विचार", 0), [])
assert cut["sentences"][0]["takes"] and cut["sentences"][0]["suggested"] is None, cut
PY
takes_test "find-takes: chosen IDs give ranges in script order, and an unfinished take is refused" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\nRecord everything in a quiet room.\n"
full = W("Record everything in a quiet room.", 0) + W("Write the plan on a small piece of paper.", 5) + W("Write the plan on a small piece of paper.", 10) + W("Record everything in a", 15)
r = find(S, full, full)
rs, gone = choose(r, [], [])
assert [x["take"] for x in rs] == ["s1-b", "s2-a"] and rs[0]["a"] > rs[1]["a"] and gone == [], rs
assert [x["take"] for x in choose(r, ["s1-a"], [])[0]] == ["s1-a", "s2-a"]
assert [x["take"] for x in choose(r, [], ["s2"])[0]] == ["s1-b"]
for bad_ids in (["s2-b"], ["s9-a"], ["s1-a", "s1-b"]):
    try:
        choose(r, bad_ids, [])
    except TakesError:
        continue
    raise AssertionError(bad_ids)
assert choose(r, ["s2-b"], [], unfinished_ok=True)[0][1]["take"] == "s2-b"
PY
takes_test "takes.md lists the takes in the cut, the others, what is left out, and its plan" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\nSend it to your friend tomorrow morning.\nRecord everything in a quiet room.\n"
full = W("Write the plan on a small piece of paper.", 0) + W("Write the plan on a small piece of paper.", 5) + W("Sorry, let me start over", 10) + W("Record everything in a quiet room.", 14)
r = find(S, full, full)
md = takes_md(r, ["s1-a"], [], "raw/clip.mp4", "work/cut.plan.json", "ab" * 32)
top, out = md.split("NOT IN THE CUT")
out, rest = out.split("THE REST")
assert "Sentence 1" in top and "Used: take A" in top and "Other takes: B" in top, md
assert "Sentence 3" in rest and "Used: take A" in rest, md
assert "Sentence 2" in out and "tomorrow" in out and "Never heard" in out, md
assert "Sorry" in md.split("NOT IN THE SCRIPT")[1], md
assert "raw/clip.mp4" in md and "Request changes" in md, md
assert md.rstrip().splitlines()[-1] == "<!-- plan: work/cut.plan.json sha256:" + "ab" * 32 + " -->", md
md2 = takes_md(r, [], ["s3"], "raw/clip.mp4", "work/cut.plan.json", "cd" * 32)
assert "Used: take B" in md2.split("Sentence 1")[1] and "Left out on purpose" in md2.split("Sentence 3")[1], md2
PY
takes_test "find-takes joins sentences said in one breath into one range" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\nRecord everything in a quiet room.\n"
full = W("Write the plan on a small piece of paper. Record everything in a quiet room.", 0)
rs, _ = choose(find(S, full, full), [], [])
assert len(rs) == 1 and rs[0]["take"] == "s1-a+s2-a" and rs[0]["a"] == 0 and rs[0]["b"] > 4.3, rs
PY

takes_test "takes.md puts what needs a look first, then what is not in the cut, then the rest" <<'PY'
S = "## A\nWrite the plan on a small piece of paper.\nRecord everything in a quiet room.\nCaptions are checked against your glossary before you see it.\nSend it to your friend tomorrow morning.\n"
full = (W("Write the plan on a small piece of paper.", 0) + W("Write the plan on a small piece of paper.", 6) + W("Record everything in a quiet room.", 12)
        + W("Record everything in a", 18) + W("Captions are checked against against your glossary before you see it.", 24) + W("Sorry let me start over", 65))
r = find(S, full, full)
md = takes_md(r, [], [], "work/clean.mp4", "work/cut.plan.json", "ab" * 32)
order = [md.index(x) for x in ("PLEASE CHECK", 'Sentence 3: "Captions', "NOT IN THE CUT", 'Sentence 4: "Send', "THE REST", 'Sentence 1: "Write', 'Sentence 2: "Record', "NOT IN THE SCRIPT", "Sorry let me start over")]
assert order == sorted(order), md
assert "work/clean.mp4" in md and "against" in md.split("Why:")[1].split("\n")[0], md
one = md[md.index("Sentence 1:"):md.index("Sentence 2:")]
assert "Used: take B, 0:06.0 to 0:08.7" in one and "A, 0:00.0 to 0:02.7, complete" in one, md
assert "unfinished" in md[md.index("Sentence 2:"):], md
assert "1:05.0" in md and "never heard" in md.lower(), md
assert md == takes_md(r, ["s1-b"], [], "work/clean.mp4", "work/cut.plan.json", "ab" * 32), "naming the suggested take is not a change"
swap = takes_md(r, ["s1-a"], ["s2"], "work/clean.mp4", "work/cut.plan.json", "ab" * 32)
top = swap[:swap.index("NOT IN THE CUT")]
assert "Used: take A" in top and "instead of the suggested take B" in top, swap
assert "on purpose" in swap[swap.index("Sentence 2:"):].split("Sentence")[1], swap
half = takes_md(r, ["s2-b"], [], "work/clean.mp4", "work/cut.plan.json", "ab" * 32)
assert "Used: take B" in half[:half.index("NOT IN THE CUT")] and "unfinished" in half[:half.index("NOT IN THE CUT")], half
PY
takes_test "find-takes --pick says when an earlier swap or left-out sentence is undone" <<'PY'
import json, pathlib, subprocess, tempfile
from _takes import facts
S = "## A\nWrite the plan on a small piece of paper.\nRecord everything in a quiet room.\n"
full = sum((W(t, at) for t, at in (("Write the plan on a small piece of paper.", 0), ("Write the plan on a small piece of paper.", 6),
                                   ("Record everything in a quiet room.", 12), ("Record everything in a quiet room.", 18))), [])
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); (d / "work").mkdir()
    (d / "work/v.mp4").write_bytes(b"x"); (d / "script.md").write_text(S)
    r = find(S, full, full)
    r["source"], r["words"] = "v.mp4", "v.json"
    r["source_file"], r["script_sha256"] = facts(d / "work/v.mp4", d / "script.md")
    (d / "work/takes.json").write_text(json.dumps(r))
    def pick(*a):
        p = subprocess.run([sys.executable, "-I", sys.argv[1] + "/_takes.py", "pick", "--takes", d / "work/takes.json", "--source", d / "work/v.mp4",
                            "--script", d / "script.md", "--plan-out", d / "work/cut.plan.json", "--md-out", d / "takes.md", *a], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        return p.stdout, [x["take"] for x in json.loads((d / "work/cut.plan.json").read_text())["ranges"]]
    out, took = pick("--pick", "s1-a")
    assert took == ["s1-a", "s2-b"] and "UNDONE" not in out, out
    stamp = (d / "takes.md").stat().st_mtime_ns
    pick("--pick", "s1-a")
    assert (d / "takes.md").stat().st_mtime_ns == stamp, "the same picks must leave takes.md alone"
    out, took = pick("--pick", "s2-a")
    assert took == ["s1-b", "s2-a"] and "UNDONE" in out and "s1-a" in out and "s2" not in out.split("UNDONE")[1].split("\n")[0], out
    out, took = pick("--pick", "s1-a,s2-a")
    assert took == ["s1-a", "s2-a"] and "UNDONE" not in out, out
    pick("--pick", "suggested", "--leave-out", "s1")
    out, took = pick("--pick", "s2-a")
    assert took == ["s1-b", "s2-a"] and "UNDONE" in out and "s1 " in out.split("UNDONE")[1], out
PY
takes_test "find-takes keeps a misheard first word in the take, and shows a misheard last one" <<'PY'
S = "## A\nZyntrel keeps your raw files safe.\n"
full = W("Let me start", 0) + W("sin trell keeps your raw files safe", 5) + W("then stop", 12)
t = find(S, full, full)["sentences"][0]["takes"][0]
assert t["complete"] and t["doubt"] and t["a"] == 5 and "sin trell" in t["note"], t
t = find(S, W("Okay so Zyntrel keeps your raw files safe", 0), [])["sentences"][0]["takes"][0]
assert abs(t["a"] - 0.6) < 0.01 and not t["doubt"], t
S = "## A\nThis is the take for clip five.\n"
t = find(S, W("This is the take for clip 5.", 0), [])["sentences"][0]["takes"][0]
assert not t["complete"] and t["b"] > 2.0 and "5" in t["note"], t
PY
takes_test "find-takes ignores a few common words that happen to match" <<'PY'
S = "## A\nCaptions are checked against your glossary before you see the cut.\n"
r = find(S, W("when you approve the cut we go on", 0), [])
assert r["missing"] == ["s1"] and r["unmatched"], r
assert find(S, W("captions are checked", 0), [])["sentences"][0]["takes"], "a short start must be listed"
PY

# find-stills: dead time in silent screen recordings (Decision 83). type.mp4: a small square moves 0-2 s, nothing 2-6 s,
# "typing" 6-10 s (a letter-sized mark every half second), nothing 10-14 s. Typing must never count as dead time.
marks=""; for i in 0 1 2 3 4 5 6 7; do marks="$marks,drawbox=x=$((200 + i * 12)):y=300:w=8:h=16:color=white:t=fill:enable='gte(t,$(awk -v i="$i" 'BEGIN { print 6 + i / 2 }'))'"; done
"$FF" -v error -y -f lavfi -i "color=c=0x20242c:s=1512x982:r=30:d=14" -f lavfi -i "color=c=white:s=16x16:r=30:d=14" -filter_complex "[0:v][1:v]overlay=x='100+200*min(t,2)':y=700:eval=frame${marks}[v]" -map "[v]" -c:v libx264 -pix_fmt yuv420p "$T/assets/type.mp4"
check "find-stills on a silent recording" "$BIN/find-stills" "$T/assets/type.mp4"
cp "$T/out.txt" "$T/stills.txt"
if [ "$(grep -cE '^ *[0-9]+ +0:' "$T/stills.txt")" = 2 ] && grep -qE '^ *1 +0:02\.[0-3] +0:0(5\.[89]|6\.0)' "$T/stills.txt" && grep -qE '^ *2 +0:(09\.[4-7]|10\.0) +0:1[34]\.' "$T/stills.txt"; then ok "find-stills finds the still stretches, and typing or a moving cursor isn't one"; else bad "find-stills stretches"; sed 's/^/        /' "$T/stills.txt"; fi
keep="$(sed -nE 's/^Suggested cut: --keep "(.*)"$/\1/p' "$T/stills.txt")"
check "cut-plan accepts the suggested cut" "$BIN/cut-plan" "$T/assets/type.mp4" --keep "${keep:-none}" --out "$T/type-cut.mp4"
if awk -v d="$(secs "$T/type-cut.mp4" 2>/dev/null || echo 0)" 'BEGIN { exit !(d > 7 && d < 8.6) }'; then ok "the suggested cut leaves a short still on each side"; else bad "suggested cut: $(secs "$T/type-cut.mp4" 2>/dev/null) s"; fi
"$BIN/find-stills" "$T/assets/type.mp4" --leave-in 1 >"$T/stills-in.txt" 2>&1 || true
if grep -qE '^Suggested cut: --keep "0-10' "$T/stills-in.txt"; then ok "find-stills --leave-in keeps a still the script needs"; else bad "find-stills --leave-in"; fi
"$BIN/find-stills" "$T/assets/snap.mp4" >"$T/stills-snd.txt" 2>&1 || true
if grep -q "has sound" "$T/stills-snd.txt" && ! grep -q "Suggested cut" "$T/stills-snd.txt"; then ok "find-stills suggests no cut when the recording has sound"; else bad "find-stills on a recording with sound"; fi
"$BIN/find-stills" "$SCR" >"$T/stills-none.txt" 2>&1 || true
if grep -q "No still stretch" "$T/stills-none.txt"; then ok "find-stills says when there is nothing to cut"; else bad "find-stills with nothing to cut"; fi
# the reel route is wired into the skills
if grep -q 'references/talking-head.md' "$REPO/skills/editor/SKILL.md" && [ -s "$REPO/skills/editor/references/talking-head.md" ] && ! grep -rqE 'word-captions.*(default for reels|by default for reels)' "$REPO/skills"; then ok "the editor skill has the talking-head route, with render-short captions as the reel default"; else bad "the editor skill's talking-head route"; fi

# script-timer: how long a script takes to say (R1). Text only, so no speech tool is needed.
timer_test() { # timer_test "label" <<python; gets count(), check(), measure(), speed_from()
  local label="$1"
  { printf 'import sys\nsys.path.insert(0, sys.argv[1])\nfrom _timer import count, check, measure, speed_from, TimerError\n'; cat; } > "$T/timer-unit.py"
  if "$PYV" -I "$T/timer-unit.py" "$BIN" >"$T/timer-unit.txt" 2>&1; then ok "$label"; else bad "$label"; tail -n 4 "$T/timer-unit.txt" | sed 's/^/        /'; fi
}
timer_test "script-timer counts words in English, Hindi, accented, Japanese, Chinese and Thai text" <<'PY'
assert count("Don't press record yet, please.") == 5
assert count("आज हम रोटी बनाना सीखेंगे।") == 5, count("आज हम रोटी बनाना सीखेंगे।")
assert count("Él corrió más rápido") == 4
assert count("今日は寿司を作る") == 4, "two characters count as one word"
assert count("今天我们做饭") == 3
assert count("今日は iPhone") == 2.5, "mixed text"
assert 3 <= count("วันนี้เราจะทำอาหาร") <= 5, count("วันนี้เราจะทำอาหาร")
assert count("... !!") == 0
PY
timer_test "script-timer counts a number as the words it is said with" <<'PY'
assert count("5 eggs") == 2
assert count("45 eggs") == 3
assert count("₹45,000") == 4, count("₹45,000")          # forty five thousand rupees
assert count("4,50,000") == count("450000")
assert count("3.5 cups") == 4, count("3.5 cups")          # three point five cups
assert count("20%") == 2, count("20%")
assert count("०") == 1 and count("५ अंडे") == 2, "Hindi digits"
PY
timer_test "script-timer times each beat, and leaves out lines that are not spoken" <<'PY'
ten = "one two three four five six seven eight nine ten"
r = check(f"# Title words\n\n## Hook (0:00-0:05)\n{ten}.\nOn-screen: not said at all\nVisual: nor this\n<!-- nor this -->\n\n## Build (0:05\u20130:20)\n{ten}.\n{ten}.\n", 150)
assert [b["beat"] for b in r["beats"]] == ["Hook", "Build"], r
assert [round(b["seconds"], 1) for b in r["beats"]] == [4.0, 8.0], r
assert [b["planned"] for b in r["beats"]] == [5, 15], r
assert round(r["seconds"], 1) == 12 and not r["flags"], r
assert round(check(f"## Hook\n{ten}.\n", 100)["seconds"], 1) == 6
# two beats with the same name stay two beats
assert len(check("## Tip\nSay one two three.\n\n## Tip\nSay four five six.\n", 150)["beats"]) == 2
PY
timer_test "script-timer flags a long hook, a long line and a beat that runs over" <<'PY'
w = lambda n: " ".join(["word"] * n)
kinds = lambda md, speed=150: [f["kind"] for f in check(md, speed)["flags"]]
assert kinds(f"## Hook (0:00-0:12)\n{w(10)}.\n{w(10)}.\n") == ["long hook"], "the heading must not excuse a long hook"
assert kinds(f"## Hook\n{w(5)}.\n\n## Build\n{w(30)}.\n") == ["long line"]
assert kinds(f"## Hook\n{w(7)}.\n{w(6)}.\n") == [] and kinds(f"## Hook\n{w(7)}.\n{w(7)}.\n") == ["long hook"], "5.2 s is close enough, 5.6 s is not"
assert kinds(f"## Hook (0:00-0:03)\n{w(5)}.\n\n## Build (0:03-0:06)\n{w(10)}.\n{w(10)}.\n") == ["runs over"]
assert kinds(f"## Hook (0:00-0:08)\n{w(10)}.\n{w(8)}.\n\n## Build (0:08-3:00)\n{w(10)}.\n") == [], "a demo hook may take 10 s"
assert kinds("## Hook\n" + "字" * 50 + "。\n") == ["long hook", "long line"], "Chinese"
PY
timer_test "script-timer finds every blank, also in on-screen lines, and words to avoid" <<'PY'
r = check("## Hook\nI saved {{your number}} hours.\nOn-screen: {{ your number }} HOURS\n\n## CTA\nThat is a real Game-Changer, folks.\nVisual: game changer\n", 150, avoid=["game changer", "real gem", ""])
assert [b["text"] for b in r["blanks"]] == ["your number", "your number"] and [b["line"] for b in r["blanks"]] == [2, 3], r
assert [f["word"] for f in r["flags"] if f["kind"] == "word to avoid"] == ["game changer"], r
hi = lambda text, word: any(f["kind"] == "word to avoid" for f in check(f"## A\n{text}\n", 150, avoid=[word])["flags"])
assert hi("यह वीडियो धमाकेदार है।", "धमाकेदार") and hi("これは絶対に見てください。", "絶対") and hi("นี่คือสุดยอดมาก", "สุดยอด")
assert not hi("The classic way.", "class"), "whole words only"
PY
timer_test "script-timer measures speaking speed, without the long pauses" <<'PY'
def W(n, step, at=0.0, word=" word"):
    return [{"word": word, "start": at + i * step, "end": at + i * step + step - 0.01} for i in range(n)]
assert abs(measure(W(60, 0.4)) - 150) <= 1
assert abs(measure(W(60, 0.4) + W(60, 0.4, at=60)) - 150) <= 3, "a 36 s pause is not speech"
assert abs(measure(W(120, 0.2, word="字")) - 150) <= 1, "Chinese: two characters count as one word"
try: measure(W(10, 0.4)); raise SystemExit("10 words is too little to measure")
except TimerError: pass
assert speed_from("") == (150, "default") and speed_from("170") == (170, "profile")
for x in ("fast", "0", "9000", "-5", "nan"): assert speed_from(x) == (150, "bad"), x
PY
TW="$T/timer-ws"; mkdir -p "$TW/profile" "$TW/projects/demo/raw"
printf '# My video\n\n## Hook (0:00-0:05)\nOne two three four five.\nSix seven eight nine ten.\n\n## CTA (0:05-0:08)\nFollow for more.\n' > "$TW/projects/demo/script.draft.md"
timer() { SHOTLANE_WORKSPACE="$TW" "$BIN/script-timer" "$@"; }
check "script-timer --help" "$BIN/script-timer" --help
printf 'creator:\n  name: ""\nvoice_and_tone:\n  adjectives: []\n' > "$TW/profile/profile.yaml"
if timer "$TW/projects/demo/script.draft.md" >"$T/timer.txt" 2>&1 && grep -q "150 words a minute" "$T/timer.txt" && grep -qE '^ *Hook .* 4\.0 s' "$T/timer.txt"; then ok "script-timer works with a profile from before the new fields"; else bad "script-timer with an old profile"; sed 's/^/        /' "$T/timer.txt"; fi
printf 'creator:\n  speaking_speed: 100\nvoice_and_tone:\n  words_to_avoid:\n    - follow for more\n' > "$TW/profile/profile.yaml"
if timer "$TW/projects/demo/script.draft.md" >"$T/timer.txt" 2>&1 && grep -q "100 words a minute" "$T/timer.txt" && grep -qE '^ *Hook .* 6\.0 s' "$T/timer.txt" && grep -qi 'avoid.*follow for more' "$T/timer.txt"; then ok "script-timer uses the profile's speaking speed and words to avoid"; else bad "script-timer with the new fields"; sed 's/^/        /' "$T/timer.txt"; fi
printf 'creator:\n  speaking_speed: quick\n' > "$TW/profile/profile.yaml"
if timer "$TW/projects/demo/script.draft.md" >"$T/timer.txt" 2>&1 && grep -q "150 words a minute" "$T/timer.txt" && grep -q "speaking_speed" "$T/timer.txt"; then ok "script-timer says so when the speaking speed makes no sense"; else bad "script-timer with a bad speed"; sed 's/^/        /' "$T/timer.txt"; fi
printf '## Hook\nI baked {{your number}} loaves.\n' > "$TW/projects/demo/blank.md"
rc=0; timer "$TW/projects/demo/blank.md" >"$T/timer.txt" 2>&1 || rc=$?
if [ "$rc" = 3 ] && grep -q "NOT READY" "$T/timer.txt" && grep -q "your number" "$T/timer.txt"; then ok "script-timer: a script with a blank is not ready (exit code 3)"; else bad "script-timer with a blank: exit $rc"; sed 's/^/        /' "$T/timer.txt"; fi
printf '# Only a title\n' > "$TW/projects/demo/empty.md"
if timer "$TW/projects/demo/empty.md" >"$T/timer.txt" 2>&1; then bad "script-timer must refuse a script with nothing to say"; elif grep -q "nothing to say" "$T/timer.txt"; then ok "script-timer refuses a script with nothing to say"; else bad "script-timer on an empty script"; sed 's/^/        /' "$T/timer.txt"; fi
"$PYV" -I -c 'import json,sys; json.dump({"words": [{"word": " word", "start": i * 0.4, "end": i * 0.4 + 0.39} for i in range(80)]}, open(sys.argv[1], "w"))' "$TW/speech.json"
if timer --measure "$TW/speech.json" >"$T/timer.txt" 2>&1 && grep -q "150 words a minute" "$T/timer.txt"; then ok "script-timer --measure gives the speaking speed"; else bad "script-timer --measure"; sed 's/^/        /' "$T/timer.txt"; fi
if grep -q 'quick' "$TW/profile/profile.yaml" && [ -z "$(find "$TW/projects/demo/raw" -mindepth 1)" ] && [ "$(find "$TW" -type f | wc -l | tr -d ' ')" = 5 ]; then ok "script-timer only reads: no file made or changed"; else bad "script-timer wrote something"; find "$TW" -type f | sed 's/^/        /'; fi
# the new profile fields and the writer's route
if "$PYV" -I - "$REPO/profiles/_template/profile.yaml" <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1]))
v = p["voice_and_tone"]
assert v["proof"] == [] and v["opinions"] == [] and v["words_to_avoid"] == [] and p["creator"]["speaking_speed"] == ""
assert p["compliance"]["banned_on_screen_text"] == []
PY
then ok "the profile template has proof, opinions, words to avoid and speaking speed"; else bad "the new profile fields"; fi
HP="$REPO/skills/writer/references/hooks.md"
if [ "$(grep -cE '^### [0-9]+\. ' "$HP" 2>/dev/null)" = 12 ] && [ "$(grep -c '^\*\*Use it when:\*\*' "$HP")" = 12 ] && [ "$(grep -c '^\*\*Trap:\*\*' "$HP")" = 12 ] && [ "$(grep -c '^| .* | .* | .* |$' "$HP")" -ge 36 ]; then ok "all 12 hook patterns have a use, a trap and examples"; else bad "skills/writer/references/hooks.md"; fi
if grep -q 'references/hooks.md' "$REPO/skills/writer/SKILL.md" && grep -q 'script.draft.md' "$REPO/skills/writer/SKILL.md" && grep -q 'bin/script-timer' "$REPO/skills/writer/SKILL.md"; then ok "the writer skill offers hooks, keeps a draft and times it"; else bad "the writer skill's R1 route"; fi

# HDR phone video (HLG, BT.2020, 10-bit, like an iPhone in its default settings) gets normal colours from every
# script that re-encodes it (Decision 84). Before, the output kept HDR tags on 8-bit video and the colours washed out.
"$FF" -v error -y -f lavfi -i "smptehdbars=s=1080x1920:r=30:d=3" -f lavfi -i "sine=f=300:d=3" -vf "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p,zscale=tin=bt709:pin=bt709:min=bt709:rin=tv:t=arib-std-b67:p=bt2020:m=bt2020nc:r=tv,format=yuv420p10le" \
  -c:v libx265 -x265-params "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc" -tag:v hvc1 -c:a aac -shortest "$T/assets/hlg.mov"
"$PYV" -I - "$T" <<'PY'
import json, sys
json.dump({"words": [{"word": " one", "start": 0.2, "end": 0.8}, {"word": " two", "start": 2.0, "end": 2.6}]}, open(f"{sys.argv[1]}/assets/hlg-words.json", "w"))
PY
# The red bar of the colour bars (x 720, y 200 in a 1080x1920 picture) must stay a pure red: at least 5 times
# stronger than green or blue. Unconverted HDR gives about 104,42,23 (2.5 times), converted about 99,4,0.
# Brightness is not checked here: this generated clip sits low in the HDR range, unlike real footage, whose
# brightness was matched against Apple's own rendering (Open Q #50).
redbar() { "$FF" -nostdin -v error -ss 1 -i "$1" -frames:v 1 -vf "crop=40:200:720:200,scale=1:1:flags=area,format=rgb24" -f rawvideo - 2>/dev/null | od -An -tu1 | awk 'NF >= 3 { m = ($2 > $3 ? $2 : $3); print ($1 >= 50 && $1 >= 5 * m) ? "pure" : $1 "," $2 "," $3 }'; }
trc() { "$FP" -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$1" 2>/dev/null | head -n 1; }
sdr_ok() { # sdr_ok "label" FILE MESSAGES
  local d t; d="$(redbar "$2")"; t="$(trc "$2")"
  if [ "$t" = bt709 ] && [ "$d" = pure ] && grep -q "HDR" "$3"; then ok "$1"; else bad "$1 (colour tag ${t:-none}, red bar ${d:-none}, HDR note $(grep -c HDR "$3" 2>/dev/null))"; fi
}
"$BIN/export" "$T/assets/hlg.mov" reel --out "$T/hdr-reel.mp4" >"$T/hdr-export.txt" 2>&1 || true
sdr_ok "export turns HDR video into normal colours" "$T/hdr-reel.mp4" "$T/hdr-export.txt"
"$BIN/render-short" "$T/assets/hlg.mov" --words "$T/assets/words.json" --layout center --out "$T/hdr-short.mp4" >"$T/hdr-short.txt" 2>&1 || true
sdr_ok "render-short turns HDR video into normal colours" "$T/hdr-short.mp4" "$T/hdr-short.txt"
"$BIN/remove-silence" "$T/assets/hlg.mov" "$T/hdr-tight.mp4" --words "$T/assets/hlg-words.json" >"$T/hdr-tight.txt" 2>&1 || true
sdr_ok "remove-silence turns HDR video into normal colours" "$T/hdr-tight.mp4" "$T/hdr-tight.txt"
"$BIN/cut-plan" "$T/assets/hlg.mov" --keep "0-1.5,2-3" --out "$T/hdr-cut.mp4" >"$T/hdr-cut.txt" 2>&1 || true
sdr_ok "cut-plan turns HDR video into normal colours" "$T/hdr-cut.mp4" "$T/hdr-cut.txt"
"$BIN/overlay-logo" "$T/assets/hlg.mov" "$T/hdr-logo.mp4" >"$T/hdr-logo.txt" 2>&1 || true
sdr_ok "overlay-logo turns HDR video into normal colours" "$T/hdr-logo.mp4" "$T/hdr-logo.txt"
"$BIN/export" "$SAMPLE" demo --out "$T/sdr-demo.mp4" >"$T/sdr-demo.txt" 2>&1 || true
if [ -s "$T/sdr-demo.mp4" ] && ! grep -q "HDR" "$T/sdr-demo.txt"; then ok "a normal video is not converted"; else bad "a normal video got the HDR conversion or failed"; fi

# spend-check (monthly cap) and keychain (throwaway service name, removed at the end)
SPEND="$T/spend.csv"
if SHOTLANE_SPEND_LEDGER="$SPEND" "$BIN/spend-check" check 0.10 --cap 0 >/dev/null 2>&1; then bad "spend-check must refuse anything when the cap is 0"; else ok "spend-check refuses paid calls when the cap is \$0"; fi
check "spend-check records a call under the cap" env SHOTLANE_SPEND_LEDGER="$SPEND" "$BIN/spend-check" record 0.40 --provider selftest --cap 1
if SHOTLANE_SPEND_LEDGER="$SPEND" "$BIN/spend-check" check 0.70 --cap 1 >/dev/null 2>&1; then bad "spend-check must refuse a call that goes over the cap"; else ok "spend-check refuses a call that would go over the cap"; fi
if grep -qF "Left: \$0.60" <<<"$(SHOTLANE_SPEND_LEDGER="$SPEND" "$BIN/spend-check" status --cap 1)"; then ok "spend-check counts what is left this month"; else bad "spend-check status"; fi
export SHOTLANE_KEYCHAIN_SERVICE="ShotLane-selftest-$$"
KEYVAL="selftestKey123-_x"
if printf '%s\n' "$KEYVAL" | "$BIN/keychain" set selftest-key >/dev/null 2>&1 && [ "$("$BIN/keychain" get selftest-key)" = "$KEYVAL" ]; then ok "keychain saves and reads back a key"; else bad "keychain round trip"; fi
if "$BIN/keychain" has selftest-key >/dev/null 2>&1; then ok "keychain has reports a saved key"; else bad "keychain has"; fi
if printf 'bad key"; x\n' | "$BIN/keychain" set selftest-key >/dev/null 2>&1; then bad "keychain must refuse odd characters"; else ok "keychain refuses a value with odd characters"; fi
if grep -rqF "$KEYVAL" "$SHOTLANE_HOME/logs" 2>/dev/null; then bad "the key leaked into a log"; else ok "keychain never writes the key to the logs"; fi
"$BIN/keychain" remove selftest-key >/dev/null 2>&1 || true
if "$BIN/keychain" has selftest-key >/dev/null 2>&1; then bad "keychain remove"; else ok "keychain remove deletes the key"; fi
unset SHOTLANE_KEYCHAIN_SERVICE

# yt-signals (demo answers shaped like the real API: no network, no key)
check "yt-signals --demo" "$BIN/yt-signals" --channel @alpha --channel @beta --own @gamma --demo --out "$T/yt.csv"
if "$PYV" -I - "$T/yt.csv" <<'PY3'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
assert len(rows) == 36, len(rows)
out = [r for r in rows if r["outlier"] == "yes"]
assert len(out) == 3 and all(float(r["multiple"]) > 20 for r in out), out
assert all(r["is_own"] == "yes" for r in rows if r["handle"] == "@gamma")
assert [r["is_short"] for r in rows if r["title"] == "Demo video 11"] == ["yes"] * 3
assert all(r["outlier"] == "no" for r in rows if r["views"] == "40")
PY3
then ok "yt-signals flags the one outlier per channel, marks Shorts and your own channel"; else bad "yt-signals outliers"; fi
if "$PYV" -I - "$BIN" <<'PYLEN'
import datetime as dt, sys
sys.path.insert(0, sys.argv[1])
import _yt
vids = [{"video_id": str(s), "title": "t", "published": "2026-11-01T00:00:00Z", "duration_s": s, "views": 100}
        for s in (61, 180, 181)]
rows = _yt.build_rows([("c", "@c", False, vids)], dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc), 3.0, 3)
got = {r["duration_s"]: r["is_short"] for r in rows}
assert got == {61: "yes", 180: "yes", 181: "no"}, got
PYLEN
then ok "yt-signals counts videos up to 3 minutes as Shorts"; else bad "yt-signals Shorts length"; fi
if "$PYV" -I - "$BIN" <<'PY5'
import datetime as dt, sys
sys.path.insert(0, sys.argv[1])
import _yt
now = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
mk = lambda i, d, v: {"video_id": "v%d" % i, "title": "t", "published": "2026-10-%02dT00:00:00Z" % (i % 28 + 1), "duration_s": d, "views": v}
vids = [mk(i, 30, 100000) for i in range(6)] + [mk(10 + i, 600, 1000) for i in range(6)] + [mk(30, 600, 9000)]
rows = {r["video_id"]: r for r in _yt.build_rows([("c", "@c", False, vids)], now, 3.0, 3)}
assert rows["v0"]["outlier"] == "no" and rows["v0"]["channel_median_views"] == 100000, rows["v0"]
assert rows["v30"]["outlier"] == "yes" and rows["v30"]["multiple"] == 9.0, rows["v30"]
PY5
then ok "yt-signals compares Shorts with Shorts and long videos with long videos"; else bad "yt-signals Shorts vs long grouping"; fi
if "$BIN/yt-signals" --channel '@bad;name' --demo --out "$T/yt2.csv" >/dev/null 2>&1; then bad "yt-signals must refuse a bad handle"; else ok "yt-signals refuses a bad channel handle"; fi
if "$BIN/yt-signals" --channel @nosuchchannel --demo --out "$T/yt3.csv" >/dev/null 2>&1; then bad "yt-signals must stop on an unknown channel"; else ok "yt-signals stops with a clear message on an unknown channel"; fi
if SHOTLANE_KEYCHAIN_SERVICE="ShotLane-selftest-none-$$" "$BIN/yt-signals" --channel @alpha --out "$T/yt4.csv" >/dev/null 2>&1; then bad "yt-signals must need the provider switched on"; else ok "yt-signals refuses to run while the provider is off or has no key"; fi

# doctor: optional services and add-ons (a temporary home that borrows the real Python environment)
DH="$T/doctor-home"; mkdir -p "$DH/workspace/profile" "$DH/addons"; ln -s "$SHOTLANE_HOME/.venv" "$DH/.venv"
printf 'providers: [youtube]\naddons: [cap]\n' > "$DH/workspace/profile/profile.yaml"
SHOTLANE_KEYCHAIN_SERVICE="ShotLane-selftest-none-$$" "$SCRIPT_DIR/doctor.sh" --home "$DH" --json > "$T/doctor.json" 2>/dev/null || true
if "$PYV" -I - "$T/doctor.json" <<'PY4'
import json, sys
c = {x["id"]: x for x in json.load(open(sys.argv[1]))["checks"]}
assert c["provider-youtube"]["status"] == "warn" and "no key" in c["provider-youtube"]["detail"]
assert c["provider-pexels"]["status"] == "ok" and c["provider-pexels"]["detail"] == "Off"
assert c["addon-cap"]["status"] == "warn"
PY4
then ok "doctor warns about a service switched on with no key, and an add-on that isn't installed"; else bad "doctor provider and add-on checks"; fi
mkdir -p "$DH/addons/cap"; : > "$DH/addons/cap/installed"
SHOTLANE_KEYCHAIN_SERVICE="ShotLane-selftest-none-$$" "$SCRIPT_DIR/doctor.sh" --home "$DH" --json > "$T/doctor.json" 2>/dev/null || true
if grep -q '"id":"addon-cap","status":"ok"' "$T/doctor.json"; then ok "doctor reports an installed add-on as on"; else bad "doctor installed add-on"; fi

# stock-credit, music and duck-music (generated tones: speech = 1000 Hz for 1 to 4 s, music = 220 Hz)
MW="$T/mws"; mkdir -p "$MW/profile" "$MW/projects/demo"; printf 'music: library\n' > "$MW/profile/profile.yaml"
"$FF" -nostdin -v error -y -f lavfi -i "testsrc=size=320x240:rate=25:duration=8" -f lavfi -i "sine=f=1000:duration=8" \
  -af "volume=0.5:enable='between(t,1,4)',volume=0:enable='not(between(t,1,4))'" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$MW/projects/demo/talk.mp4"
"$FF" -nostdin -v error -y -f lavfi -i "sine=f=220:duration=3" "$T/tone.mp3"
cp "$T/tone.mp3" "$T/unlisted.mp3"
if "$BIN/music" add "$T/tone.mp3" --title "Tone" --source Test --workspace "$MW" >/dev/null 2>&1; then bad "music add must need a licence and link"; else ok "music add refuses a track with no licence record"; fi
check "music add" "$BIN/music" add "$T/tone.mp3" --title "Tone" --source Test --url https://example.com --licence "Public domain (test)" --workspace "$MW"
if grep -q "Public domain" <<<"$("$BIN/music" list --workspace "$MW")"; then ok "music list shows the licence"; else bad "music list"; fi
if "$BIN/duck-music" "$MW/projects/demo/talk.mp4" --track unlisted.mp3 --workspace "$MW" >/dev/null 2>&1; then bad "duck-music must refuse an unlisted track"; else ok "duck-music refuses a track that is not on the music list"; fi
mkdir -p "$T/nomusic/profile"; printf 'music: none\n' > "$T/nomusic/profile/profile.yaml"
if "$BIN/duck-music" "$MW/projects/demo/talk.mp4" --track tone.mp3 --workspace "$T/nomusic" >/dev/null 2>&1; then bad "duck-music must refuse when music is off"; else ok "duck-music refuses while music is off in the profile"; fi
check "duck-music mixes the track under the speech" "$BIN/duck-music" "$MW/projects/demo/talk.mp4" --track tone.mp3 --workspace "$MW"
DM="$MW/projects/demo/talk-music.mp4"
if [ "$(vinfo "$DM" | cut -d, -f1,2)" = "320,240" ] && near "$(secs "$DM")" 8 0.3; then ok "duck-music keeps the picture and the length"; else bad "duck-music size or length"; fi
band() { "$FF" -nostdin -hide_banner -ss "$1" -t 0.8 -i "$DM" -af "bandpass=f=220:width_type=h:w=60,volumedetect" -vn -f null - 2>&1 | awk '/mean_volume/ {print $5}'; }
speech_db="$(band 2.2)"; quiet_db="$(band 5.0)"
if awk -v a="$speech_db" -v b="$quiet_db" 'BEGIN { exit !(b - a > 5) }'; then ok "the music dips at least 5 dB under speech ($speech_db dB vs $quiet_db dB in the pause)"; else bad "music did not dip: speech $speech_db dB, pause $quiet_db dB"; fi
if grep -q "tone.mp3 | music |" "$MW/projects/demo/credits.md"; then ok "duck-music writes the track's credit into credits.md"; else bad "duck-music credit"; fi
cp "$MW/projects/demo/talk.mp4" "$MW/projects/demo/clip.mp4"
check "stock-credit add" "$BIN/stock-credit" add demo "$MW/projects/demo/clip.mp4" --source Test --url https://example.com/clip --licence "Free licence (test)" --workspace "$MW"
if "$BIN/stock-credit" add demo "$MW/projects/demo/clip.mp4" --source Test --workspace "$MW" >/dev/null 2>&1; then bad "stock-credit must need url and licence"; else ok "stock-credit refuses a credit with no link or licence"; fi
check "stock-credit check passes when every clip is credited" "$BIN/stock-credit" check demo --workspace "$MW"
cp "$MW/projects/demo/clip.mp4" "$MW/projects/demo/stock/uncredited.mp4"
if "$BIN/stock-credit" check demo --workspace "$MW" >/dev/null 2>&1; then bad "stock-credit check must catch an uncredited clip"; else ok "stock-credit check catches a clip with no credit line"; fi
rm -f "$MW/projects/demo/stock/uncredited.mp4"

# fetch-reference
check "fetch-reference copies a file" "$BIN/fetch-reference" "$SAMPLE"
if "$BIN/fetch-reference" https://example.com/video >/dev/null 2>&1; then bad "fetch-reference link needs --yes"; else ok "fetch-reference won't download a link without --yes"; fi

# yt-dlp add-on: a fake yt-dlp and a fake home, so nothing goes online.
FH="$T/fakehome"; mkdir -p "$FH/addons"; ln -s "$SHOTLANE_HOME/tools" "$FH/tools"
if SHOTLANE_HOME="$FH" "$BIN/fetch-reference" https://example.com/video --yes >"$T/out.txt" 2>&1; then bad "fetch-reference link must stop without the yt-dlp add-on"
elif grep -qi "add-on" "$T/out.txt"; then ok "fetch-reference link without the add-on stops with a plain message"
else bad "fetch-reference link without the add-on needs a plain message"; fi
mkdir -p "$FH/addons/yt-dlp"
printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$@" > "%s/ytdlp-args.txt"\n' "$T" > "$FH/addons/yt-dlp/yt-dlp"
chmod +x "$FH/addons/yt-dlp/yt-dlp"; : > "$FH/addons/yt-dlp/installed"
check "fetch-reference runs the add-on yt-dlp" env SHOTLANE_HOME="$FH" "$BIN/fetch-reference" https://example.com/video --yes
if grep -qx "node:$FH/tools/node/bin/node" "$T/ytdlp-args.txt" 2>/dev/null; then ok "fetch-reference gives yt-dlp our Node"; else bad "fetch-reference must pass --js-runtimes node:<our node>"; fi
# add-on install/remove, run twice, from a local test file (SHOTLANE_ADDON_TEST=1 allows file:// only for tests)
printf '#!/usr/bin/env bash\necho 9999.01.01\n' > "$T/yt-dlp_macos"; chmod +x "$T/yt-dlp_macos"
AH="$T/addonhome"; mkdir -p "$AH"
ADDON_ENV=(env SHOTLANE_HOME="$AH" SHOTLANE_ADDON_TEST=1 YTDLP_VERSION=9999.01.01 YTDLP_URL="file://$T/yt-dlp_macos" YTDLP_SHA256="$(shasum -a 256 "$T/yt-dlp_macos" | awk '{print $1}')")
check "yt-dlp add-on info" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" info
check "yt-dlp add-on install" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" install
check "yt-dlp add-on install again (safe to re-run)" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" install
check "yt-dlp add-on check" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" check
check "yt-dlp add-on remove" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" remove
check "yt-dlp add-on remove again (safe to re-run)" "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" remove
if "${ADDON_ENV[@]}" "$REPO/setup/addons/yt-dlp.sh" check >/dev/null 2>&1; then bad "yt-dlp add-on check must fail after remove"; else ok "yt-dlp add-on check fails after remove"; fi

# OpenWhispr add-on: a fake app zip and a fake home and Applications folder, so nothing goes online.
OWSRC="$T/ow-src/OpenWhispr.app/Contents"; mkdir -p "$OWSRC"
printf '<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleShortVersionString</key><string>9999.1.1</string></dict></plist>\n' > "$OWSRC/Info.plist"
ditto -c -k --keepParent "$T/ow-src/OpenWhispr.app" "$T/OpenWhispr-test.zip"
OWH="$T/owhome"; OWA="$T/owapps"; mkdir -p "$OWH"
OW_ENV=(env SHOTLANE_HOME="$OWH" SHOTLANE_APPS_DIR="$OWA" SHOTLANE_ADDON_TEST=1 OPENWHISPR_VERSION=9999.1.1 OPENWHISPR_URL="file://$T/OpenWhispr-test.zip" OPENWHISPR_SHA256="$(shasum -a 256 "$T/OpenWhispr-test.zip" | awk '{print $1}')")
check "openwhispr add-on info" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" info
check "openwhispr add-on install" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" install
check "openwhispr add-on install again (safe to re-run)" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" install
check "openwhispr add-on check" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" check
if [ -d "$OWA/OpenWhispr.app" ]; then ok "openwhispr app lands in the Applications folder in the home folder"; else bad "openwhispr app missing after install"; fi
check "openwhispr add-on remove before the checksum test" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" remove
if "${OW_ENV[@]}" OPENWHISPR_SHA256=0000000000000000000000000000000000000000000000000000000000000000 "$REPO/setup/addons/openwhispr.sh" install >/dev/null 2>&1; then bad "openwhispr add-on must reject a wrong checksum"; else ok "openwhispr add-on rejects a wrong checksum"; fi
if [ -d "$OWA/OpenWhispr.app" ]; then bad "openwhispr app must not be installed after a checksum failure"; else ok "openwhispr leaves nothing behind after a checksum failure"; fi
mkdir -p "$OWA/OpenWhispr.app"
if "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" install >/dev/null 2>&1; then bad "openwhispr must not overwrite an app it did not install"; else ok "openwhispr will not overwrite an app it did not install"; fi
rm -rf "$OWA/OpenWhispr.app"
check "openwhispr add-on install after clean-up" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" install
check "openwhispr add-on remove" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" remove
check "openwhispr add-on remove again (safe to re-run)" "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" remove
if "${OW_ENV[@]}" "$REPO/setup/addons/openwhispr.sh" check >/dev/null 2>&1; then bad "openwhispr add-on check must fail after remove"; else ok "openwhispr add-on check fails after remove"; fi

# Cap add-on: a fake disk image with a fake app, a fake home and Applications folder, so nothing goes online.
CAPSRC="$T/cap-src/Cap.app/Contents"; mkdir -p "$CAPSRC"
printf '<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleShortVersionString</key><string>9999.2.2</string></dict></plist>\n' > "$CAPSRC/Info.plist"
hdiutil create -quiet -fs HFS+ -volname CapTest -srcfolder "$T/cap-src" -format UDZO "$T/Cap-test.dmg" >/dev/null 2>&1 || true
if [ -f "$T/Cap-test.dmg" ]; then
  CAPH="$T/caphome"; CAPA="$T/capapps"; mkdir -p "$CAPH"
  CAP_ENV=(env SHOTLANE_HOME="$CAPH" SHOTLANE_APPS_DIR="$CAPA" SHOTLANE_ADDON_TEST=1 CAP_VERSION=9999.2.2 CAP_URL="file://$T/Cap-test.dmg" CAP_SHA256="$(shasum -a 256 "$T/Cap-test.dmg" | awk '{print $1}')")
  check "cap add-on info" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" info
  check "cap add-on install" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" install
  check "cap add-on install again (safe to re-run)" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" install
  check "cap add-on check" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" check
  if [ -d "$CAPA/Cap.app" ]; then ok "cap app lands in the Applications folder in the home folder"; else bad "cap app missing after install"; fi
  MOUNTS="$(mount)"
  if [[ "$MOUNTS" == *"$CAPH/tmp/cap-mnt"* ]]; then bad "cap install must unmount the disk image"; else ok "cap install unmounts the disk image"; fi
  check "cap add-on remove before the checksum test" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" remove
  if "${CAP_ENV[@]}" CAP_SHA256=0000000000000000000000000000000000000000000000000000000000000000 "$REPO/setup/addons/cap.sh" install >/dev/null 2>&1; then bad "cap add-on must reject a wrong checksum"; else ok "cap add-on rejects a wrong checksum"; fi
  if [ -d "$CAPA/Cap.app" ]; then bad "cap app must not be installed after a checksum failure"; else ok "cap leaves nothing behind after a checksum failure"; fi
  mkdir -p "$CAPA/Cap.app"
  if "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" install >/dev/null 2>&1; then bad "cap must not overwrite an app it did not install"; else ok "cap will not overwrite an app it did not install"; fi
  rm -rf "$CAPA/Cap.app"
  check "cap add-on install after clean-up" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" install
  check "cap add-on remove" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" remove
  check "cap add-on remove again (safe to re-run)" "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" remove
  if "${CAP_ENV[@]}" "$REPO/setup/addons/cap.sh" check >/dev/null 2>&1; then bad "cap add-on check must fail after remove"; else ok "cap add-on check fails after remove"; fi
else
  bad "could not make a test disk image for the cap add-on"
fi

# VoiceStudio add-on: a fake app zip, a fake home (so ~/.local/bin and shell files are fake too), nothing goes online.
VSSRC="$T/vs-src/VoiceStudio.app/Contents"; mkdir -p "$VSSRC/Resources/cli"
printf '<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleShortVersionString</key><string>9999.3.3</string></dict></plist>\n' > "$VSSRC/Info.plist"
ditto -c -k --keepParent "$T/vs-src/VoiceStudio.app" "$T/VoiceStudio-test.zip"
VSH="$T/vshome"; VSA="$VSH/Applications"; VSD="$VSH/Library/Application Support/VoiceStudio"; mkdir -p "$VSH"
VS_ENV=(env HOME="$VSH" SHOTLANE_HOME="$VSH/ShotLane" SHOTLANE_APPS_DIR="$VSA" SHOTLANE_VS_DATA_DIR="$VSD" SHOTLANE_VS_MIN_FREE_GB=0 SHOTLANE_ADDON_TEST=1 VOICESTUDIO_VERSION=9999.3.3 VOICESTUDIO_URL="file://$T/VoiceStudio-test.zip" VOICESTUDIO_SHA256="$(shasum -a 256 "$T/VoiceStudio-test.zip" | awk '{print $1}')")
VS="$REPO/setup/addons/voicestudio.sh"
check "voicestudio add-on info" "${VS_ENV[@]}" "$VS" info
if "${VS_ENV[@]}" SHOTLANE_VS_MIN_FREE_GB=999999 "$VS" install >/dev/null 2>&1; then bad "voicestudio must refuse to install without enough free space"; else ok "voicestudio refuses to install without enough free space"; fi
if [ -d "$VSA/VoiceStudio.app" ]; then bad "voicestudio app must not be installed when space is short"; else ok "voicestudio installs nothing when space is short"; fi
check "voicestudio add-on install" "${VS_ENV[@]}" "$VS" install
if [ -d "$VSA/VoiceStudio.app" ]; then ok "voicestudio app lands in the Applications folder in the home folder"; else bad "voicestudio app missing after install"; fi
if grep -q '"configured":true' "$VSD/terminal-command.json" 2>/dev/null; then ok "voicestudio install records the terminal-command note, so the app leaves shell files alone"; else bad "voicestudio terminal-command note missing"; fi
if [ ! -e "$VSH/.zshrc" ] && [ ! -e "$VSH/.profile" ]; then ok "voicestudio install writes no shell settings files"; else bad "voicestudio install touched shell settings files"; fi
check "voicestudio add-on install again (safe to re-run)" "${VS_ENV[@]}" "$VS" install
check "voicestudio add-on check" "${VS_ENV[@]}" "$VS" check
# shellcheck disable=SC2016  # the PATH line is written literally, as VoiceStudio writes it
printf '\n# VoiceStudio terminal command\nexport PATH="$HOME/.local/bin:$PATH"\n' > "$VSH/.zshrc"
if grep -q '.zshrc' <<<"$("${VS_ENV[@]}" "$VS" check 2>&1)"; then ok "voicestudio check reports PATH lines the app added"; else bad "voicestudio check should report the app's .zshrc lines"; fi
rm -f "$VSH/.zshrc"
mkdir -p "$VSH/.local/bin"
ln -s "$VSA/VoiceStudio.app/Contents/Resources/cli/voicestudio" "$VSH/.local/bin/voicestudio"
check "voicestudio add-on remove before the checksum test" "${VS_ENV[@]}" "$VS" remove
if [ ! -e "$VSH/.local/bin/voicestudio" ] && [ ! -L "$VSH/.local/bin/voicestudio" ]; then ok "voicestudio remove deletes the app's own ~/.local/bin link"; else bad "voicestudio remove left its ~/.local/bin link"; fi
if [ -f "$VSD/terminal-command.json" ]; then ok "voicestudio remove keeps the app's data folder"; else bad "voicestudio remove must not delete the app's data"; fi
ln -s /usr/bin/true "$VSH/.local/bin/voicestudio"
if "${VS_ENV[@]}" VOICESTUDIO_SHA256=0000000000000000000000000000000000000000000000000000000000000000 "$VS" install >/dev/null 2>&1; then bad "voicestudio add-on must reject a wrong checksum"; else ok "voicestudio add-on rejects a wrong checksum"; fi
if [ -d "$VSA/VoiceStudio.app" ]; then bad "voicestudio app must not be installed after a checksum failure"; else ok "voicestudio leaves nothing behind after a checksum failure"; fi
mkdir -p "$VSA/VoiceStudio.app"
if "${VS_ENV[@]}" "$VS" install >/dev/null 2>&1; then bad "voicestudio must not overwrite an app it did not install"; else ok "voicestudio will not overwrite an app it did not install"; fi
rm -rf "$VSA/VoiceStudio.app"
check "voicestudio add-on install after clean-up" "${VS_ENV[@]}" "$VS" install
check "voicestudio add-on remove" "${VS_ENV[@]}" "$VS" remove
if [ "$(readlink "$VSH/.local/bin/voicestudio")" = /usr/bin/true ]; then ok "voicestudio remove leaves a voicestudio command it did not make"; else bad "voicestudio remove deleted someone else's command"; fi
check "voicestudio add-on remove again (safe to re-run)" "${VS_ENV[@]}" "$VS" remove
if "${VS_ENV[@]}" "$VS" check >/dev/null 2>&1; then bad "voicestudio add-on check must fail after remove"; else ok "voicestudio add-on check fails after remove"; fi

# voiceover: a fake VoiceStudio API on 127.0.0.1 and a separate workspace and home (the real install is never touched).
VOH="$T/vohome"; VOW="$T/vows"; mkdir -p "$VOH/addons" "$VOW/profile" "$VOW/projects/vo/raw"
ln -s "$SHOTLANE_HOME/.venv" "$VOH/.venv"; ln -s "$SHOTLANE_HOME/tools" "$VOH/tools"
printf '# Demo\n## Hook\nHello from the first beat.\nOn-screen: not read\n## Close\nThanks for watching.\n<!-- a note -->\n' > "$VOW/projects/vo/script.md"
printf 'voice:\n  source: own\n' > "$VOW/profile/profile.yaml"
cat > "$T/fake-vs.py" <<'PY'
import http.server, json, sys, wave, io
port_file, count_file = sys.argv[1], sys.argv[2]
PROFILES = [{"id": "p-own", "name": "My Voice", "kind": "clone", "verified_own_voice": 1},
            {"id": "p-unverified", "name": "Unchecked", "kind": "clone", "verified_own_voice": 0},
            {"id": "p-design", "name": "Robot", "kind": "design", "verified_own_voice": 0}]
def wav():
    b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
    w.writeframes(b"\0\0" * 2400); w.close(); return b.getvalue()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype="application/json"):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/.well-known/voicestudio-speech": self.send(200, b'{"protocol":"voicestudio.speech.v1"}')
        elif self.path == "/profiles": self.send(200, json.dumps(PROFILES).encode())
        else: self.send(404, b"{}")
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/v1/audio/speech" or req.get("voice") != "p-own" or req.get("response_format") != "wav":
            return self.send(400, b'{"error":{"message":"bad request"}}')
        with open(count_file, "a") as f: f.write(req["input"].replace("\n", " ") + "\n")
        self.send(200, wav(), "audio/wav")
s = http.server.HTTPServer(("127.0.0.1", 0), H)
open(port_file, "w").write(str(s.server_port))
s.serve_forever()
PY
VO_ENV=(env SHOTLANE_HOME="$VOH" SHOTLANE_WORKSPACE="$VOW")
check "voiceover --help" "$BIN/voiceover" --help
if grep -q "beat 2  Close" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo --list 2>/dev/null)"; then ok "voiceover --list shows the script's beats"; else bad "voiceover --list"; fi
if "${VO_ENV[@]}" "$BIN/voiceover" vo >/dev/null 2>&1; then bad "voiceover must refuse when the profile uses the creator's own recorded voice"; else ok "voiceover refuses unless the profile says local-model"; fi
printf 'voice:\n  source: local-model\n  local_model: voxcpm2\n  local_voice: My Voice\n' > "$VOW/profile/profile.yaml"
if grep -q "licence" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo 2>&1)"; then ok "voiceover refuses until the model licence is recorded"; else bad "voiceover must ask for the model licence"; fi
printf '  model_licence: Apache-2.0\n' >> "$VOW/profile/profile.yaml"
if grep -q "not installed" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo 2>&1)"; then ok "voiceover refuses without the VoiceStudio add-on"; else bad "voiceover must need the add-on"; fi
mkdir -p "$VOH/addons/voicestudio"; echo 9999.3.3 > "$VOH/addons/voicestudio/installed"
if grep -q "Open the VoiceStudio app" <<<"$("${VO_ENV[@]}" SHOTLANE_VOICESTUDIO_URL=http://127.0.0.1:9 "$BIN/voiceover" vo 2>&1)"; then ok "voiceover says plainly when VoiceStudio isn't open"; else bad "voiceover message when VoiceStudio is closed"; fi
if grep -q "only talks to VoiceStudio on this Mac" <<<"$("${VO_ENV[@]}" SHOTLANE_VOICESTUDIO_URL=http://192.0.2.1:3900 "$BIN/voiceover" vo 2>&1)"; then ok "voiceover refuses a VoiceStudio address off this Mac"; else bad "voiceover must stay on 127.0.0.1"; fi
"$PYV" -I "$T/fake-vs.py" "$T/vs-port" "$T/vs-calls" & VS_PID=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do [ -s "$T/vs-port" ] && break; sleep 0.3; done
VO_ENV+=(SHOTLANE_VOICESTUDIO_URL="http://127.0.0.1:$(cat "$T/vs-port" 2>/dev/null)")
check "voiceover makes one file per beat" "${VO_ENV[@]}" "$BIN/voiceover" vo
if [ "$(head -c 4 "$VOW/projects/vo/work/voice/beat-01.wav" 2>/dev/null)" = RIFF ] && [ -f "$VOW/projects/vo/work/voice/beat-02.wav" ]; then ok "voiceover writes beat-01.wav and beat-02.wav into work/voice/"; else bad "voiceover files missing"; fi
if [ "$(grep -c . "$VOW/projects/vo/work/voice/voiceover.tsv" 2>/dev/null)" = 3 ]; then ok "voiceover lists each beat in voiceover.tsv"; else bad "voiceover.tsv rows"; fi
if grep -q "not read" "$T/vs-calls" || grep -q "a note" "$T/vs-calls"; then bad "voiceover must not read editor-only lines"; else ok "voiceover skips On-screen lines and comments, like the teleprompter"; fi
check "voiceover is safe to run again" "${VO_ENV[@]}" "$BIN/voiceover" vo
if [ "$(wc -l < "$T/vs-calls" | tr -d ' ')" = 2 ]; then ok "voiceover keeps unchanged beats instead of making them again"; else bad "voiceover remade unchanged beats ($(wc -l < "$T/vs-calls") calls)"; fi
check "voiceover --force --beat 2" "${VO_ENV[@]}" "$BIN/voiceover" vo --force --beat 2
if [ "$(wc -l < "$T/vs-calls" | tr -d ' ')" = 3 ]; then ok "voiceover --force --beat remakes only that beat"; else bad "voiceover --force --beat call count"; fi
sed -i '' 's/local_voice: My Voice/local_voice: Somebody/' "$VOW/profile/profile.yaml"
if grep -q "no saved voice" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo --force 2>&1)"; then ok "voiceover refuses a voice name VoiceStudio doesn't know (no silent stock voice)"; else bad "voiceover unknown voice"; fi
sed -i '' 's/local_voice: Somebody/local_voice: Unchecked/' "$VOW/profile/profile.yaml"
if grep -q "consent" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo --force 2>&1)"; then ok "voiceover refuses a voice without VoiceStudio's own-voice consent"; else bad "voiceover unverified voice"; fi
sed -i '' 's/local_voice: Unchecked/local_voice: Robot/' "$VOW/profile/profile.yaml"
if grep -q "designed voice" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo --force 2>&1)"; then ok "voiceover refuses a designed (not cloned) voice"; else bad "voiceover designed voice"; fi
sed -i '' -e 's/local_voice: Robot/local_voice: my voice/' -e 's/model_licence: Apache-2.0/model_licence: CC-BY-NC/' "$VOW/profile/profile.yaml"
if grep -q "does not allow commercial use" <<<"$("${VO_ENV[@]}" "$BIN/voiceover" vo --force 2>&1)"; then ok "voiceover warns when the model licence is non-commercial"; else bad "voiceover NC warning"; fi
if [ -z "$(ls -A "$VOW/projects/vo/raw")" ]; then ok "voiceover writes nothing into raw/"; else bad "voiceover wrote into raw/"; fi
kill "$VS_PID" 2>/dev/null || true; wait "$VS_PID" 2>/dev/null || true

# lay-voice: generated media only. A silent 6 s video, two 1 s tone "beats" planned at 0:01 and 0:03.
LW="$T/lws"; LP="$LW/projects/lv"; mkdir -p "$LP/raw" "$LP/work/voice"
LV=("$BIN/lay-voice" --workspace "$LW")
onsets() { "$FF" -nostdin -hide_banner -i "$1" -vn -af silencedetect=n=-45dB:d=0.3 -f null - 2>&1 | sed -nE 's/.*silence_end: ([0-9.]+).*/\1/p' | tr '\n' ' '; }
nth() { awk -v n="$2" '{ print $n }' <<<"$1"; }
meanvol() { "$FF" -nostdin -hide_banner -ss "$2" -t "$3" -i "$1" -vn -af volumedetect -f null - 2>&1 | sed -nE 's/.*mean_volume: (-?[0-9.]+) dB.*/\1/p'; }
lv_tsv() { # lv_tsv TITLE1 TITLE2
  printf 'beat\ttitle\tfile\ttext_hash\tmodel\tvoice\tchars\n1\t%s\tbeat-01.wav\th1\tm\tv\t10\n2\t%s\tbeat-02.wav\th2\tm\tv\t10\n' "$1" "$2" > "$LP/work/voice/voiceover.tsv"
}
"$FF" -nostdin -v error -y -f lavfi -i "testsrc=size=320x240:rate=25:duration=6" -c:v libx264 -pix_fmt yuv420p "$LP/work/cut.mp4"
"$FF" -nostdin -v error -y -f lavfi -i "testsrc=size=320x240:rate=25:duration=6" -f lavfi -i "sine=f=220:duration=6" \
  -af volume=0.5 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$LP/work/talk.mp4"
"$FF" -nostdin -v error -y -f lavfi -i "testsrc=size=320x240:rate=25:duration=6" -f lavfi -i "anullsrc=r=48000:cl=stereo" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$LP/work/hush.mp4"
"$FF" -nostdin -v error -y -f lavfi -i "sine=f=1000:duration=1" -ar 48000 -ac 1 "$LP/work/voice/beat-01.wav"
"$FF" -nostdin -v error -y -f lavfi -i "sine=f=1000:duration=1" -ar 48000 -ac 1 "$LP/work/voice/beat-02.wav"
cut_sum="$(shasum -a 256 < "$LP/work/cut.mp4")"
check "lay-voice --help" "$BIN/lay-voice" --help
if grep -q "no voiceover" <<<"$("${LV[@]}" lv "$LP/work/cut.mp4" 2>&1)"; then ok "lay-voice says plainly when there is no voiceover yet"; else bad "lay-voice message without voiceover.tsv"; fi
lv_tsv "Hook (0:01-0:02)" "Close (0:03-0:05)"
"${LV[@]}" lv "$LP/work/cut.mp4" > "$T/lv-out.txt" 2>&1 || true
on="$(onsets "$LP/work/voiced.mp4" 2>/dev/null || true)"
if near "$(nth "$on" 1)" 1.0 0.15 && near "$(nth "$on" 2)" 3.0 0.15; then ok "lay-voice starts each beat at the script heading's time"; else bad "lay-voice placement (voice starts at: ${on:-none})"; sed 's/^/        /' "$T/lv-out.txt" | tail -n 5; fi
if grep -q "replace" "$T/lv-out.txt"; then ok "lay-voice uses replace for a video with no sound"; else bad "lay-voice mode for a silent video"; fi
if [ "$(grep -c . "$LP/work/voice/placement.tsv" 2>/dev/null)" = 3 ]; then ok "lay-voice writes placement.tsv with one row per beat"; else bad "lay-voice placement.tsv rows"; fi
if near "$(secs "$LP/work/voiced.mp4" 2>/dev/null || echo 0)" 6.0 0.15; then ok "lay-voice keeps the video's length when the voice fits"; else bad "lay-voice output length"; fi
if near "$(lufs "$LP/work/voiced.mp4" 2>/dev/null || echo 0)" -14 1.5; then ok "lay-voice sets the loudness to -14 LUFS"; else bad "lay-voice loudness ($(lufs "$LP/work/voiced.mp4" 2>/dev/null))"; fi
first="$(shasum -a 256 < "$LP/work/voice/placement.tsv" 2>/dev/null || true)"
check "lay-voice is safe to run again" "${LV[@]}" lv "$LP/work/cut.mp4"
if [ -n "$first" ] && [ "$first" = "$(shasum -a 256 < "$LP/work/voice/placement.tsv" 2>/dev/null)" ]; then ok "lay-voice gives the same placement the second time"; else bad "lay-voice placement changed on a re-run"; fi
if [ "$cut_sum" = "$(shasum -a 256 < "$LP/work/cut.mp4")" ]; then ok "lay-voice never changes the input video"; else bad "lay-voice changed the input video"; fi
check "lay-voice --at" "${LV[@]}" lv "$LP/work/cut.mp4" --at 2=4.5 --out "$LP/work/at.mp4"
on="$(onsets "$LP/work/at.mp4" 2>/dev/null || true)"
if near "$(nth "$on" 2)" 4.5 0.15; then ok "lay-voice --at overrides the planned start"; else bad "lay-voice --at (voice starts at: ${on:-none})"; fi
"${LV[@]}" lv "$LP/work/cut.mp4" --at 2=1.5 --out "$LP/work/push.mp4" > "$T/lv-out.txt" 2>&1 || true
on="$(onsets "$LP/work/push.mp4" 2>/dev/null || true)"
if near "$(nth "$on" 2)" 2.4 0.15 && grep -qi "pushed" "$T/lv-out.txt"; then ok "lay-voice pushes an overlapping beat after the one before and says so"; else bad "lay-voice overlap (voice starts at: ${on:-none})"; fi
"${LV[@]}" lv "$LP/work/cut.mp4" --at 2=5.5 --out "$LP/work/long.mp4" > "$T/lv-out.txt" 2>&1 || true
if near "$(secs "$LP/work/long.mp4" 2>/dev/null || echo 0)" 6.5 0.15 && grep -qi "last frame" "$T/lv-out.txt"; then ok "lay-voice holds the last frame when the voice runs past the end"; else bad "lay-voice voice longer than the video"; fi
lv_tsv "Hook (0:01-0:02)" "Close"
check "lay-voice with a beat that has no planned time" "${LV[@]}" lv "$LP/work/cut.mp4" --gap 1 --out "$LP/work/gap.mp4"
on="$(onsets "$LP/work/gap.mp4" 2>/dev/null || true)"
if near "$(nth "$on" 2)" 3.0 0.15; then ok "lay-voice puts a beat with no planned time straight after the one before, plus --gap"; else bad "lay-voice --gap (voice starts at: ${on:-none})"; fi
lv_tsv "Hook (0:01-0:02)" "Close (0:03-0:05)"
"${LV[@]}" lv "$LP/work/talk.mp4" --out "$LP/work/talk-voiced.mp4" > "$T/lv-out.txt" 2>&1 || true
under="$(meanvol "$LP/work/talk-voiced.mp4" 0.1 0.7 2>/dev/null || true)"; voice="$(meanvol "$LP/work/talk-voiced.mp4" 1.2 0.6 2>/dev/null || true)"
if grep -q "mix" "$T/lv-out.txt" && [ -n "$under" ] && [ -n "$voice" ] && awk -v u="$under" -v v="$voice" 'BEGIN { exit !(u > -50 && v - u >= 12) }'; then ok "lay-voice mixes a video's own sound well under the voice by default"; else bad "lay-voice mix (under ${under:-?} dB, voice ${voice:-?} dB)"; fi
if grep -q "replace" <<<"$("${LV[@]}" lv "$LP/work/hush.mp4" --out "$LP/work/hush-voiced.mp4" 2>&1)"; then ok "lay-voice uses replace for a near-silent sound track"; else bad "lay-voice mode for a near-silent track"; fi
if "${LV[@]}" lv "$LP/work/cut.mp4" --out "$LP/raw/x.mp4" >/dev/null 2>&1; then bad "lay-voice must refuse to write into raw/"; else ok "lay-voice refuses to write into raw/"; fi
ln -s "$LP/raw" "$LP/work/rawlink"
if "${LV[@]}" lv "$LP/work/cut.mp4" --out "$LP/work/rawlink/x.mp4" >/dev/null 2>&1; then bad "lay-voice must refuse a link into raw/"; else ok "lay-voice refuses a link that leads into raw/"; fi
if [ -z "$(ls -A "$LP/raw")" ]; then ok "lay-voice writes nothing into raw/"; else bad "lay-voice wrote into raw/"; fi
if grep -q "no beat 9" <<<"$("${LV[@]}" lv "$LP/work/cut.mp4" --at 9=1 2>&1)"; then ok "lay-voice refuses --at for a beat that doesn't exist"; else bad "lay-voice --at unknown beat"; fi
mv "$LP/work/voice/beat-02.wav" "$T/beat-02.wav"
if grep -q "beat-02.wav" <<<"$("${LV[@]}" lv "$LP/work/cut.mp4" 2>&1)"; then ok "lay-voice names a missing beat file"; else bad "lay-voice missing beat file"; fi
mv "$T/beat-02.wav" "$LP/work/voice/beat-02.wav"

# analytics-stats (fixture export with the columns YouTube Studio uses)
cat > "$T/studio-export.csv" <<'CSV'
Content,Video title,Video publish time,Duration,Views,Watch time (hours),Subscribers,Impressions,Impressions click-through rate (%),Average view duration,Average percentage viewed (%)
Total,,,,1350,38,4,17500,4.9,0:48,
a1,Video A,"Dec 1, 2026",380,100,5,0,2000,3.5,1:10,38
a2,Video B,"Dec 2, 2026",200,150,6,1,2500,5.2,1:30,45
a3,Video C,"Dec 3, 2026",290,900,20,3,9000,8.1,0:45,75
a4,Video D,"Dec 4, 2026",300,80,3,0,1800,2.9,0:50,17
a5,Video E,"Dec 5, 2026",240,120,4,0,2200,4.4,1:20,33
CSV
if "$BIN/analytics-stats" "$T/studio-export.csv" >/dev/null 2>&1; then bad "analytics-stats refuses fewer than 8 videos"; else ok "analytics-stats refuses fewer than 8 videos"; fi
check "analytics-stats --demo" "$BIN/analytics-stats" "$T/studio-export.csv" --demo --out "$T/stats.json"
if "$PYV" -I - "$T/stats.json" <<'PY2'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["videos"] == 5 and d["medians"]["views"] == 120 and d["medians"]["ctr"] == 4.4, d["medians"]
assert d["top_by_ctr"][0]["title"] == "Video C" and d["bottom_by_ctr"][0]["title"] == "Video D"
assert d["views_outliers"][0]["title"] == "Video C" and d["columns_missing"] == []
assert "hints" in d["caveat"]
PY2
then ok "analytics-stats gets medians, top and bottom videos and outliers right"; else bad "analytics-stats numbers"; fi
# analytics-stats with the real YouTube Studio headers (made-up numbers): Shorts split out, undated and low-impression rows left out
cat > "$T/studio-real.csv" <<'CSV'
Content,Video title,Video publish time,Duration,Views,Watch time (hours),Subscribers,Average view duration,Thumbnail impressions,Thumbnail click-through rate (%)
Total,,,,9000,100,5,0:02:00,60000,5.0
 r1,Long A,"Jan 1, 2026",300,500,10,1,0:02:00,5000,6.0
r2,Long B,"Jan 2, 2026",400,700,12,-2,0:02:30,6000,4.0
r3,Long C,"Jan 3, 2026",500,900,14,0,0:03:00,7000,8.0
r4,Long D,"Jan 4, 2026",600,300,6,0,0:01:30,4000,2.0
r5,Tiny D,"Jan 5, 2026",350,5,0,0,0:00:10,20,100
r6,Long E,"Jan 6, 2026",420,400,8,0,0:02:00,4500,5.0
r7,Long F,"Jan 7, 2026",380,450,9,0,0:02:10,4800,5.5
r8,Long G,"Jan 8, 2026",360,350,7,0,0:01:50,3900,4.5
r9,Long H,"Jan 9, 2026",330,600,11,0,0:02:20,5500,6.5
s1,Short A,"Jan 10, 2026",30,5000,3,1,0:00:20,9000,1.0
s2,Short B,"Jan 11, 2026",45,3000,2,0,0:00:25,8000,2.0
s3,Short C,"Jan 12, 2026",150,2000,1,0,0:01:00,7000,1.5
d1,Draft,,320,0,0,0,0:00:00,0,
CSV
check "analytics-stats real headers" "$BIN/analytics-stats" "$T/studio-real.csv" --out "$T/stats-real.json"
if "$PYV" -I - "$T/stats-real.json" <<'PY3'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["columns_missing"] == [], d["columns_missing"]
assert d["videos"] == 9, d["videos"]
assert d["top_by_ctr"][0]["title"] == "Long C" and d["bottom_by_ctr"][0]["title"] == "Long D", (d["top_by_ctr"], d["bottom_by_ctr"])
assert all(v["title"] != "Tiny D" for v in d["top_by_ctr"] + d["bottom_by_ctr"])
assert d["shorts"]["videos"] == 3 and d["shorts"]["top_by_views"][0]["title"] == "Short A"  # Short C is 150 s: Shorts go up to 3 minutes (Decision 70)
assert d["shorts"]["max_seconds"] == 180
assert d["notes"]["skipped_no_publish_date"] == 1
assert d["medians"]["views"] == 450, d["medians"]
PY3
then ok "analytics-stats handles the real Studio layout (Shorts split, undated and tiny rows left out)"; else bad "analytics-stats real layout"; fi
cat > "$T/ret.csv" <<'CSV'
position,percent
0,100
5,80
15,60
35,40
42,30
45,25
CSV
printf '# T\n\n## Hook (0:00-0:05)\nx\n\n## Problem (0:05-0:15)\nx\n' > "$T/ret-script.md"
"$BIN/analytics-stats" "$T/studio-export.csv" --demo --retention "$T/ret.csv" --script "$T/ret-script.md" --video-seconds 45 --out "$T/stats-ret.json" >/dev/null
if "$PYV" -I - "$T/stats-ret.json" <<'PY2'
import json, sys
d = json.load(open(sys.argv[1]))["retention_by_beat"]
assert d[0]["beat"] == "Hook" and d[0]["lost_points"] == 20.0 and d[1]["lost_points"] == 20.0, d
PY2
then ok "analytics-stats maps retention onto the script beats"; else bad "retention by beat"; fi
printf 'Content,Foo\nx,1\n' > "$T/bad.csv"
if "$BIN/analytics-stats" "$T/bad.csv" --demo >/dev/null 2>&1; then bad "analytics-stats rejects an unknown export layout"; else ok "analytics-stats rejects an unknown export layout"; fi

# --- R2: post text, hook patterns, Instagram numbers (Decision 97) ---
RW="$T/r2-ws"; mkdir -p "$RW/profile" "$RW/projects"
printf 'voice_and_tone:\n  language: en\ncta_options:\n  - "Follow for more bread"\n  - "मुझे फॉलो करें"\n' > "$RW/profile/profile.yaml"
r2_test() { # r2_test "label" <<python; gets the functions of _post.py and _review.py
  local label="$1"
  { printf 'import sys\nsys.path.insert(0, sys.argv[1])\nT = sys.argv[2]\nfrom _post import *\nfrom _review import *\n'; cat; } > "$T/r2-unit.py"
  if "$PYV" -I "$T/r2-unit.py" "$BIN" "$T" >"$T/r2-unit.txt" 2>&1; then ok "$label"; else bad "$label"; tail -n 4 "$T/r2-unit.txt" | sed 's/^/        /'; fi
}
post() { SHOTLANE_WORKSPACE="$RW" "$BIN/check-post" "$@"; }
post_case() { # post_case "label" <expected exit code> <text expected in the output> < publish.md
  local label="$1" want="$2" text="$3" rc=0
  cat > "$RW/publish.md"
  post "$RW/publish.md" >"$T/post.txt" 2>&1 || rc=$?
  if [ "$rc" = "$want" ] && grep -qF -- "$text" "$T/post.txt"; then ok "$label"; else bad "$label (exit $rc)"; sed 's/^/        /' "$T/post.txt"; fi
}
check "check-post --help" "$BIN/check-post" --help
r2_test "check-post counts emoji the cautious way, and Hindi and Japanese character by character" <<'PY'
assert characters("abc") == 3 and characters("नमस्ते") == 6 and characters("日本語") == 3
assert characters("👍") == 2 and characters("👨‍👩‍👧") == 8 and characters("🇮🇳") == 4
assert characters("a\r\nb") == 3, "a line break is one character"
PY
r2_test "check-post counts hashtags in any script, and not links" <<'PY'
assert hashtags("#bread #रोटी ＃パン #2026 #a_b") == 5
assert hashtags("https://example.com/#top example.com/page#part C# is a language, # alone") == 0
assert hashtags("#one#two") == 2
PY
r2_test "check-post finds each call to action once" <<'PY'
own = ["Follow for more bread", "मुझे फॉलो करें"]
def n(t): return len(calls(t, own))
assert n("Cold kitchens make flat bread. Follow for more bread.") == 1, "the profile's own words are one, not two"
assert n("Follow for more bread. Link in bio.") == 2
assert n("Follow for more bread!\nFOLLOW FOR MORE BREAD") == 2
assert n("Like, comment and subscribe!") == 3
assert n("Save this for later and share it with a friend.") == 2
assert n("यह रोटी देखिए। मुझे फॉलो करें। मुझे फॉलो करें।") == 2
assert n("I follow this recipe every week. The comments were kind. People like the crust.") == 0
assert n("Don't follow this advice blindly.") == 0
assert n("Use a pan like this. Turn it like, a quarter turn. I show how to follow along.") == 0
assert n("Double tap if you agree. Check the link below.") == 2
PY
r2_test "check-post knows when it can't read the language" <<'PY'
assert not english("Mi cocina estaba fría y el pan no subía. Sígueme para más recetas de pan.")
assert not english("आज मैं रोटी बना रही हूँ। कृपया चैनल को सब्सक्राइब करें।")
assert english("My kitchen was cold and the bread did not rise. Here is what I changed.")
PY
r2_test "check-post checks chapters the way YouTube describes them" <<'PY'
assert chapter_problems("Hi\n0:00 Start\n0:10 Mix\n1:05 Bake") == []
assert chapter_problems("no chapters here, only 5:30 in the text") == []
assert any("10 seconds" in p for p in chapter_problems("0:00 Hook\n0:05 Problem\n0:15 Build"))
assert any("0:00" in p for p in chapter_problems("0:03 Hook\n0:20 Mix\n0:50 Bake"))
assert any("three" in p for p in chapter_problems("0:00 Hook\n0:20 Mix"))
assert any("order" in p for p in chapter_problems("0:00 A\n0:40 B\n0:20 C"))
PY
r2_test "check-post counts YouTube tags with their separators and quotes" <<'PY'
assert tag_characters("bread, sourdough bread") == 5 + 1 + 15 + 2
PY
post_case "check-post passes a good post" 0 "Ready to paste" <<'MD'
## LinkedIn
```text
My kitchen was cold and the bread stayed flat. #bread
```
53 characters
MD
post_case "check-post catches a wrong character count" 3 "says 60 characters, but it is 53" <<'MD'
## LinkedIn
```text
My kitchen was cold and the bread stayed flat. #bread
```
60 characters
MD
post_case "check-post warns about a second call to action, without blocking" 0 "2 calls to action" <<'MD'
## Instagram
```text
My kitchen was cold and the bread stayed flat. Follow for more bread. Save this for later.
```
90 characters
MD
post_case "check-post stops six hashtags on Instagram" 3 "6 hashtags" <<'MD'
## Instagram
```text
Flat bread? #a #b #c #d #e #f
```
29 characters
MD
post_case "check-post says when it can't look for a call to action" 0 "Read this one yourself" <<'MD'
## Instagram (Spanish)
```text
Mi cocina estaba fría y el pan no subía. Sígueme para más recetas de pan.
```
73 characters
MD
post_case "check-post gives a count for a platform it has no rules for" 0 "no limit known" <<'MD'
## Mastodon
```text
Flat bread is a cold kitchen.
```
29 characters
MD
post_case "check-post doesn't count calls to action on YouTube" 0 "Ready to paste" <<'MD'
## YouTube
### Title
```text
Why your bread is flat
```
22 characters
### Description
```text
Subscribe for more. Download the recipe.
```
40 characters
### Tags
```text
bread, sourdough bread
```
23 characters

## Thumbnail text
Cold kitchen
MD
post_case "check-post stops chapters that are too short" 3 "10 seconds" <<'MD'
## YouTube
### Description
```text
0:00 Hook
0:05 Problem
0:15 Build
```
33 characters
MD
post_case "check-post won't pass a section with no text block" 3 "text block" <<'MD'
## LinkedIn
My kitchen was cold.
MD
post_case "check-post won't pass a block that never ends" 3 "never ends" <<'MD'
## LinkedIn
```text
My kitchen was cold.
MD
post_case "check-post shows the opening text a reader sees" 0 "before \"more\"" <<'MD'
## Instagram
```text
My kitchen was cold and the bread stayed flat.
```
46 characters
MD
"$PYV" -I - "$RW" <<'PY'
import sys
t = "a" * 2201
open(sys.argv[1] + "/long.md", "w").write(f"## Instagram\n```text\n{t}\n```\n2201 characters\n")
t = "a " * 700
open(sys.argv[1] + "/advice.md", "w").write(f"## LinkedIn\n```text\n{t}b\n```\n1401 characters\n")
PY
rc=0; post "$RW/long.md" >"$T/post.txt" 2>&1 || rc=$?
if [ "$rc" = 3 ] && grep -q "2,200" "$T/post.txt"; then ok "check-post stops a caption over the platform's limit"; else bad "check-post over the limit (exit $rc)"; fi
if post "$RW/advice.md" >"$T/post.txt" 2>&1 && grep -q "1,300" "$T/post.txt"; then ok "check-post only warns over ShotLane's own shorter length"; else bad "check-post advice length"; fi
printf '# publish\n' > "$RW/none.md"
if post "$RW/none.md" >/dev/null 2>&1; then bad "check-post must refuse a file with no platforms"; else ok "check-post refuses a file with no platforms"; fi

# hook patterns: from hook-options.md, and older projects without one still work
r2_test "the picked hook pattern is read from hook-options.md" <<'PY'
import os
def hook(text):
    d = f"{T}/hook-p"; os.makedirs(d, exist_ok=True)
    open(d + "/hook-options.md", "w").write(text)
    return hook_pattern(d)
assert hook("x\n\nPicked: 3. The mistake I made\n") == "The mistake I made"
assert hook("- **Picked:** 3\n") == "The mistake I made"
assert hook("Picked: the mistake i made\n") == "The mistake I made"
assert hook("Picked: 1. The wrong suspect\nPicked: 4. Side by side\n") == "Side by side", "the last pick counts"
assert hook("Picked: 1. The wrong suspect + 4. Side by side\n") == MIXED
assert hook("Picked: own words\n") == OWN
assert hook("Picked: 40. Something else\n") == NOT_RECORDED
assert hook("Three hooks, no pick line\n") == NOT_RECORDED
assert hook_pattern(f"{T}/no-such-project") == NOT_RECORDED
PY
"$PYV" -I - "$RW" <<'PY'
import os, sys
ws = sys.argv[1]
rows = ["Content,Video title,Video publish time,Duration,Views,Average percentage viewed (%)"]
hooks = ["3. The mistake I made"] * 3 + ["4. Side by side"] * 3 + ["9. I tried it", None]
for i, h in enumerate(hooks, 1):
    d = f"{ws}/projects/p{i}"; os.makedirs(d, exist_ok=True)
    open(d + "/publish.md", "w").write(f"## YouTube\n### Title\n```text\nVideo {i}\n```\n7 characters\n")
    if h: open(d + "/hook-options.md", "w").write(f"Picked: {h}\n")
    rows.append(f'v{i},Video {i},"Dec {i}, 2026",30,{i}00,{i}0')
open(f"{ws}/shorts.csv", "w").write("\n".join(rows + ['v9,Renamed later,"Dec 9, 2026",40,900,90']) + "\n")
open(f"{ws}/few.csv", "w").write("\n".join(rows[:5]) + "\n")
open(f"{ws}/video-projects.csv", "w").write("video,project\nv9,p7\n")
r = ["reel,project,viewers,shares,follows,skip_rate"]
for i in range(1, 9):
    r.append(f"Reel {i},p{i},{i}000,{i * 10},{0 if i == 8 else i * 2},{20 + i}")
open(f"{ws}/reels.csv", "w").write("\n".join(r) + "\n")
r[1] = "Reel 1,p1,1000,,abc,"
open(f"{ws}/gaps.csv", "w").write("\n".join(r) + "\n")
PY
stats() { SHOTLANE_WORKSPACE="$RW" "$BIN/analytics-stats" "$@"; }
check "analytics-stats: 8 Shorts are enough for a review" stats "$RW/shorts.csv" --out "$T/r2-plain.json"
if stats "$RW/few.csv" >/dev/null 2>&1; then bad "analytics-stats must refuse 4 Shorts"; else ok "analytics-stats refuses 4 Shorts"; fi
stats "$RW/shorts.csv" --projects "$RW/projects" --out "$T/r2-hooks.json" >/dev/null 2>&1 || true
stats "$RW/shorts.csv" --projects "$RW/projects" --matches "$RW/video-projects.csv" --out "$T/r2-matched.json" >/dev/null 2>&1 || true
r2_test "a review groups the creator's videos by hook pattern, and never ranks them" <<'PY'
import json
d = json.load(open(f"{T}/r2-plain.json"))
assert "hooks" not in d and d["videos"] == 0 and d["shorts"]["videos"] == 9 and "Shorts" in d["caveat"], d
assert d["shorts"]["top_by_avg_percent_viewed"][0]["title"] == "Renamed later"
h = json.load(open(f"{T}/r2-hooks.json"))["hooks"]
assert h["unmatched_videos"] == [{"video": "Renamed later", "id": "v9"}], h
s = h["shorts"]
g = {x["pattern"]: x for x in s["patterns"]}
assert g["The mistake I made"]["videos"] == 3 and g["The mistake I made"]["medians"]["avp"] == 20, g
assert g["Side by side"]["medians"]["avp"] == 50 and s["can_compare"] is True
assert g["I tried it"]["videos"] == 1 and g["I tried it"]["medians"] is None, "one video is not a pattern"
assert g[NOT_RECORDED]["videos"] == 1 and g[NOT_RECORDED]["medians"] is None
assert "score" not in json.dumps(h) and "best" not in json.dumps(h)
m = json.load(open(f"{T}/r2-matched.json"))["hooks"]
assert m["unmatched_videos"] == [] and {x["pattern"]: x["videos"] for x in m["shorts"]["patterns"]}["I tried it"] == 2
PY
r2_test "a review says when there are too few videos to compare hook patterns" <<'PY'
rows = [{"pattern": "Side by side", "title": str(i), "avp": 50} for i in range(5)] + [{"pattern": "I tried it", "title": "x", "avp": 10}]
g = group(rows, ("avp",))
assert g["can_compare"] is False and "Too few" in g["note"] and all(p["medians"] is None for p in g["patterns"])
PY
check "analytics-stats --instagram" stats --instagram "$RW/reels.csv" --projects "$RW/projects" --out "$T/r2-ig.json"
check "analytics-stats --instagram with missing numbers" stats --instagram "$RW/gaps.csv" --out "$T/r2-gaps.json"
r2_test "Instagram: shares and follows per person reached, and who is left at 3 seconds" <<'PY'
import json
d = json.load(open(f"{T}/r2-ig.json"))
r = {x["reel"]: x for x in d["reels"]}
assert r["Reel 2"]["shares_per_100_viewers"] == 1.0 and r["Reel 2"]["follows_per_100_viewers"] == 0.2, r["Reel 2"]
assert r["Reel 2"]["still_watching_at_3s_percent"] == 78
assert d["views_without_follows"]["reels"] == ["Reel 8"] and "could" in d["views_without_follows"]["note"]
assert d["hooks"]["instagram"]["can_compare"] is True
g = json.load(open(f"{T}/r2-gaps.json"))
a = g["reels"][0]
assert a["shares_per_100_viewers"] is None and a["follows_per_100_viewers"] is None and a["still_watching_at_3s_percent"] is None
assert g["numbers_missing"] == [{"reel": "Reel 1", "missing": ["shares", "skip_rate"], "unreadable": ["follows"]}], g["numbers_missing"]
assert "hooks" not in g
PY
r2_test "Instagram numbers are read as the app shows them, and nonsense is refused" <<'PY'
assert number("1,234") == 1234 and number("12.5K") == 12500 and number("1.2M") == 1200000 and number("35%") == 35
assert number("") is None and number("-") is None
for x in ("abc", "nan", "-5", "1.234.5"): assert number(x) == "unreadable", x
PY
printf 'reel,viewers,shares,follows,skip_rate\nA,1.234,5,1,130\n' > "$RW/typo.csv"
stats --instagram "$RW/typo.csv" --demo --out "$T/r2-typo.json" >/dev/null 2>&1 || true
r2_test "Instagram: 1.234 people and a skip rate of 130% are pointed out, not used" <<'PY'
import json
d = json.load(open(f"{T}/r2-typo.json"))
assert d["numbers_missing"] == [{"reel": "A", "missing": [], "unreadable": ["viewers", "skip_rate"]}], d["numbers_missing"]
assert d["reels"][0]["shares_per_100_viewers"] is None
PY
head -4 "$RW/reels.csv" > "$RW/three.csv"
if stats --instagram "$RW/three.csv" >/dev/null 2>&1; then bad "analytics-stats must refuse 3 reels"; else ok "analytics-stats refuses fewer than 8 reels"; fi
if grep -q '^Picked: ' "$REPO/skills/writer/references/hooks.md" && grep -q 'Picked:' "$REPO/skills/writer/SKILL.md"; then ok "the writer skill saves the picked pattern in a fixed line"; else bad "the writer skill's Picked line"; fi
if grep -q 'script ready' "$REPO/skills/idea-discovery/references/backlog-format.md" && grep -q 'script ready' "$REPO/skills/idea-discovery/SKILL.md" && grep -q 'backlog' "$REPO/skills/writer/SKILL.md"; then ok "the backlog has a script ready state"; else bad "the backlog's script ready state"; fi
if grep -q 'bin/check-post' "$REPO/skills/publisher/SKILL.md"; then ok "the publisher skill checks the post text with code"; else bad "the publisher skill doesn't run check-post"; fi
# --- end of R2 ---

# teardown-stats numbers (from a words file, no speech step)
"$PYV" -I - "$T" <<'PY2'
import json, sys
t = sys.argv[1]
w = [{"word": " Stop", "start": 1.0, "end": 1.3}, {"word": " doing", "start": 1.3, "end": 1.6}, {"word": " this.", "start": 1.6, "end": 2.0}, {"word": " Here", "start": 4.0, "end": 4.3}, {"word": " is", "start": 4.3, "end": 4.5}, {"word": " why.", "start": 4.5, "end": 5.0}]
json.dump({"words": w}, open(f"{t}/tw.json", "w"))
open(f"{t}/tw.cuts", "w").write("2.0\n8.0\n")
PY2
"$PYV" -I "$BIN/_sl.py" teardown-stats --words "$T/tw.json" --duration 12 --cuts "$T/tw.cuts" > "$T/tw-out.json"
if "$PYV" -I - "$T/tw-out.json" <<'PY2'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["word_count"] == 6 and d["words_per_minute"] == 30.0, d
assert d["first_3s"] == "Stop doing this." and d["first_word_at_s"] == 1.0
assert d["cuts_per_minute"] == 10.0 and d["cuts_in_first_10s"] == 2
assert d["long_pauses"][0]["seconds"] == 2.0
PY2
then ok "teardown-stats works out pace, hook text, pauses and cuts"; else bad "teardown-stats numbers"; fi

if [ "$QUICK" = 0 ]; then
  # find-takes on a spoken recording: one sentence three times, the last one cut short, one never said
  FT="$T/ws/projects/takes"; mkdir -p "$FT/raw" "$FT/work"
  cp "$T/assets/takes.mp4" "$FT/raw/takes.mp4"; cp "$T/assets/takes-script.md" "$FT/script.md"
  TAKES_MD5="$(md5 -q "$FT/raw/takes.mp4")"
  if "$BIN/find-takes" "$FT/raw/takes.mp4" >"$T/takes.txt" 2>&1; then ok "find-takes on a recording with retakes"; else bad "find-takes"; tail -n 4 "$T/takes.txt" | sed 's/^/        /'; fi
  if "$PYV" -I - "$FT/work/takes.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
s = {x["id"]: x for x in r["sentences"]}
t = s["s2"]["takes"]
assert len(t) == 3 and [x["complete"] for x in t] == [True, True, False], t
assert s["s2"]["suggested"] == "s2-b" and s["s1"]["suggested"] == "s1-a" and s["s3"]["suggested"] == "s3-a", s
assert r["missing"] == ["s4"], r["missing"]
PY
  then ok "find-takes groups three takes and never picks the short one"; else bad "find-takes grouping"; sed 's/^/        /' "$T/takes.txt"; fi
  if grep -q "tomorrow" "$T/takes.txt" && grep -qi "no complete take" "$T/takes.txt" && grep -qi "sorry" "$T/takes.txt"; then ok "find-takes reports the sentence that was never said, and the aside"; else bad "find-takes missing sentence report"; fi
  if "$BIN/find-takes" "$FT/raw/takes.mp4" --pick s2-c >"$T/takes-no.txt" 2>&1; then bad "find-takes must refuse an unfinished take"; elif grep -q "s2-c" "$T/takes-no.txt"; then ok "find-takes refuses an unfinished take"; else bad "find-takes refusal message"; fi
  check "find-takes --pick writes the edit plan" "$BIN/find-takes" "$FT/raw/takes.mp4" --pick s2-a
  if grep -q "Used: take A" "$FT/takes.md" && grep -q "NOT IN THE CUT" "$FT/takes.md" && grep -q "raw/takes.mp4" "$FT/takes.md"; then ok "find-takes --pick writes takes.md in the project"; else bad "find-takes takes.md"; fi
  check "cut-plan cuts the chosen takes" "$BIN/cut-plan" --plan "$FT/work/cut.plan.json"
  if "$PYV" -I - "$FT/work/cut.json" "$BIN" <<'PY'
import json, sys
sys.path.insert(0, sys.argv[2])
from _takes import tokens
w = tokens(json.load(open(sys.argv[1]))["text"])
assert w.count("plan") == 1 and w.count("paper") == 1 and "sorry" not in w, w
assert w.index("idea") < w.index("plan") < w.index("room"), w
PY
  then ok "the cut has each sentence once, in script order"; else bad "find-takes cut words"; fi
  if "$PYV" -I - "$FT" <<'PY'
import hashlib, os, re, sys
d = sys.argv[1]
md = open(os.path.join(d, "takes.md"), encoding="utf-8").read()
m = re.search(r"<!-- plan: (\S+) sha256:([0-9a-f]{64}) -->\s*$", md)
assert m and m.group(1) == "work/cut.plan.json", md
assert m.group(2) == hashlib.sha256(open(os.path.join(d, m.group(1)), "rb").read()).hexdigest()
assert "Used: take A" in md.split("NOT IN THE CUT")[0] and "Sentence 4" in md.split("NOT IN THE CUT")[1], md
PY
  then ok "find-takes --pick writes takes.md in the project, tied to its plan"; else bad "find-takes takes.md"; fi
  OLD_TAKES_MD="$(md5 -q "$FT/takes.md")"
  check "find-takes --pick with another take" "$BIN/find-takes" "$FT/raw/takes.mp4" --pick suggested
  if [ "$(md5 -q "$FT/takes.md")" != "$OLD_TAKES_MD" ] && grep -q "Used: take B" "$FT/takes.md"; then ok "another take rewrites takes.md"; else bad "takes.md after a new pick"; fi
  printf '\nOne more line was added here.\n' >> "$FT/script.md"
  if "$BIN/find-takes" "$FT/raw/takes.mp4" --pick suggested >"$T/takes-old.txt" 2>&1; then bad "find-takes must notice a changed script"; elif grep -q "script" "$T/takes-old.txt"; then ok "find-takes asks for a new look when the script changed"; else bad "find-takes changed-script message"; fi
  if [ "$(md5 -q "$FT/raw/takes.mp4")" = "$TAKES_MD5" ] && [ "$(find "$FT/raw" -mindepth 1 | wc -l | tr -d ' ')" = 1 ]; then ok "find-takes leaves raw/ alone"; else bad "find-takes changed raw/"; fi

  # transcribe + glossary
  check "transcribe" "$BIN/transcribe" "$RAW"
  CAP="$T/ws/projects/selftest-demo/captions/selftest-demo"
  if [ -s "$CAP.srt" ] && grep -q 'HyperFrames' "$CAP.srt"; then ok "captions written, and the glossary spelling HyperFrames is used"; else bad "captions or glossary spelling"; fi
  if "$PYV" -I - "$CAP.json" <<'PY'
import json, sys
w = json.load(open(sys.argv[1]))["words"]
assert len(w) >= 8 and all("start" in x and "end" in x for x in w)
# confidence and segment are kept for the take finder (6e step 2)
assert all(0 <= x["probability"] <= 1 and isinstance(x["segment"], int) for x in w), w[:2]
PY
  then ok "word timings are in the .json"; else bad "word timings missing"; fi
  check "transcribe --out into a folder that doesn't exist yet" "$BIN/transcribe" "$RAW" --out "$T/newcaps/deeper"
  if [ -s "$T/newcaps/deeper/selftest-demo.json" ]; then ok "transcribe creates the new --out folder and writes there"; else bad "transcribe --out new folder: no word timings written"; fi
  # the critic finds the project's captions when it checks preview.mp4
  "$BIN/critic-checks" "$P" --format reel --out "$T/critic-caps" >"$T/critic-caps.txt" 2>&1 || true
  if grep -q "caption spelling" "$T/critic-caps.txt" && ! grep -q "no caption file found" "$T/critic-caps.txt"; then ok "critic finds the project's captions for preview.mp4"; else bad "critic did not find the project's captions"; fi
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
  # teardown-stats on a whole video (speech + scene detection)
  cp "$SAMPLE" "$T/ref-sample.mp4"
  check "teardown-stats on a video" "$BIN/teardown-stats" "$T/ref-sample.mp4"
  if [ -s "$T/ref-sample.stats.json" ] && grep -q '"words_per_minute"' "$T/ref-sample.stats.json" && [ -s "$T/ref-sample.srt" ]; then ok "teardown-stats wrote the numbers and a transcript"; else bad "teardown-stats output"; fi
  # remove-silence
  check "remove-silence" "$BIN/remove-silence" "$RAW" "$T/tight.mp4"
  # every word survives the cut: transcribe the result again and find each word of the original
  check "transcribe the tightened video" "$BIN/transcribe" "$T/tight.mp4" --out "$T/tight-tx"
  if "$PYV" -I - "$CAP.json" "$T/tight-tx/tight.json" <<'PY'
import json, re, sys
words = lambda p: [re.sub(r"[^a-z]", "", w["word"].lower()) for w in json.load(open(p))["words"]]
before, after = words(sys.argv[1]), words(sys.argv[2])
missing = [w for w in before if w and w not in after]
assert not missing, missing
PY
  then ok "remove-silence keeps every spoken word"; else bad "remove-silence lost words"; fi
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

# pick-clips (long video to Shorts, 6e step 8 part 1). First with a made-up recording: each "line" is 4 s of tone and 1 s of quiet.
check "pick-clips --help" "$BIN/pick-clips" --help
LONGV="$T/ws/projects/long-talk"; mkdir -p "$LONGV/raw" "$LONGV/captions"
"$FF" -nostdin -loglevel error -y -f lavfi -i "testsrc2=size=320x180:rate=30:duration=100" \
  -f lavfi -i "aevalsrc='0.3*sin(2*PI*330*t)*lt(mod(t,5),4)':d=100" -c:v libx264 -preset ultrafast -pix_fmt yuv420p -c:a aac -shortest "$LONGV/raw/my long talk.mp4"
cp "$LONGV/raw/my long talk.mp4" "$LONGV/raw/hindi.mp4"; cp "$LONGV/raw/my long talk.mp4" "$LONGV/raw/japanese.mp4"
LONG_MD5="$(md5 -q "$LONGV/raw/my long talk.mp4")"
"$PYV" -I - "$LONGV/captions" <<'PY'
import json, sys
def save(name, lines, sep):
    words = []
    for i, line in enumerate(lines):
        parts = line.split(" ")
        for k, p in enumerate(parts):
            words.append({"word": sep + p, "start": round(i * 5 + k * 4 / len(parts), 3), "end": round(i * 5 + (k + 1) * 4 / len(parts), 3)})
    json.dump({"language": name, "text": "", "words": words}, open(f"{sys.argv[1]}/{name}.json", "w"), ensure_ascii=False)
save("my long talk", [f"This is number {n} of twenty." for n in "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()], " ")
save("hindi", ["यह पहली बात है।", "फ़ाइल के नाम में तारीख लिखो।", "बस इतना ही।"], " ")
save("japanese", ["これ は 最初 の 話 です。", "名前 に 日付 を 入れ ます。", "終わり です。"], "")
PY
PC() { "$BIN/pick-clips" "$LONGV/raw/my long talk.mp4" "$@"; }
if PC --clip too-early --lines L001 --hook "Too early" >"$T/pc.txt" 2>&1; then bad "pick-clips needs the list first"; elif grep -q "without --clip first" "$T/pc.txt"; then ok "pick-clips asks for the list of lines first"; else bad "pick-clips message without a list"; fi
check "pick-clips lists the lines of a long recording" PC
if grep -q "^L002 0:05-0:09 This is number two of twenty\.$" "$LONGV/work/lines.txt" && [ "$(grep -c '^L0' "$LONGV/work/lines.txt")" = 20 ] && [ "$(wc -c < "$LONGV/work/lines.txt")" -lt "$(($(wc -c < "$LONGV/captions/my long talk.json") / 3))" ]; then ok "the list is compact, with a number and times for each line"; else bad "pick-clips list"; fi

cp "$SAMPLE" "$T/ws/inbox/clip-two-raw.mp4"
check "pick-clips makes a project for a clip" PC --clip clip-two --lines L002-L004 --hook "Two to four"
CL="$T/ws/projects/clip-two"
if [ -f "$T/ws/inbox/clip-two-raw.mp4" ] && [ -z "$(ls -A "$CL/raw")" ]; then ok "a clip project takes nothing from inbox/"; else bad "pick-clips touched inbox/"; fi
rm -f "$T/ws/inbox/clip-two-raw.mp4"
if near "$(secs "$CL/work/source.mp4")" 14.1 0.15; then ok "the clip runs from the first line to the last, with its edges on the sound"; else bad "clip length: $(secs "$CL/work/source.mp4")"; fi
if "$PYV" -I - "$CL" "$REPO" <<'PY'
import json, os, sys
d = sys.argv[1]; sys.path.insert(0, sys.argv[2])
from studio.teleprompter import parse_beats
from studio import approvals
md = open(f"{d}/script.md", encoding="utf-8").read()
said = " ".join(" ".join(b["paragraphs"]) for b in parse_beats(md))
assert said == "This is number two of twenty. This is number three of twenty. This is number four of twenty.", said
assert "On-screen: Two to four" in md and "0:05" in md and "my long talk.mp4" in md, md
p = json.load(open(f"{d}/clip.plan.json"))
assert p["version"] == 1 and os.path.realpath(os.path.join(d, p["sources"][0])).endswith("long-talk/raw/my long talk.mp4")
assert [(r["a"], r["b"]) for r in p["ranges"]] == [(5, 19)], p["ranges"]
assert approvals.status(d, "script") == "waiting" and approvals.status(d, "cut") == "not-ready"
assert not os.path.exists(f"{d}/approvals.json") and os.path.isfile(f"{d}/work/frame.png")
PY
then ok "the clip has its own script card, with only the words that were said"; else bad "clip project contents"; fi

if "$PYV" -I - "$BIN" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from _clips import split_lines
# 20 s of talking without a full stop: short breaths after "w5" and "w12", a shorter one after "w9"
words, t = [], 0.0
for i in range(20):
    words.append({"word": f" w{i}", "start": t, "end": t + 1.0})
    t += 1.0 + {5: 0.3, 9: 0.1, 12: 0.25}.get(i, 0.0)
got = [x["text"].split()[-1] for x in split_lines(words)]
assert got == ["w5", "w12", "w19"], got
PY
then ok "a long line without full stops is split at the breaths, not in the middle of a sentence"; else bad "splitting long lines"; fi

# Requests that must be refused, with nothing left behind
refused() { # refused "label" "words in the message" options...
  local label="$1" want="$2"; shift 2
  if PC "$@" >"$T/pc.txt" 2>&1; then bad "$label"; elif grep -qi -- "$want" "$T/pc.txt" && [ ! -e "$T/ws/projects/no-clip" ]; then ok "$label"; else bad "$label (message or leftovers)"; sed 's/^/        /' "$T/pc.txt" | tail -n 3; fi
}
refused "pick-clips refuses a line that doesn't exist" "L021" --clip no-clip --lines L020-L021 --hook "No"
refused "pick-clips refuses a backwards range" "before" --clip no-clip --lines L009-L007 --hook "No"
refused "pick-clips refuses parts out of order" "order" --clip no-clip --lines L009,L007 --hook "No"
refused "pick-clips refuses parts that overlap" "order" --clip no-clip --lines L007-L009,L009-L010 --hook "No"
refused "pick-clips refuses times instead of line numbers" "line numbers" --clip no-clip --lines 0:10-0:20 --hook "No"
refused "pick-clips refuses more than 60 s" "60 s" --clip no-clip --lines L005-L020 --hook "No"
refused "pick-clips refuses a moment another clip uses" "clip-two" --clip no-clip --lines L004-L006 --hook "No"
refused "pick-clips refuses a long on-screen hook" "6 words" --clip no-clip --lines L006 --hook "This one is much too long really"
refused "pick-clips refuses a name that isn't a project name" "lowercase" --clip "No Clip" --lines L006 --hook "No"
refused "pick-clips never writes over another project" "long-talk" --clip long-talk --lines L006 --hook "No"
check "pick-clips --long-ok allows more than 60 s" PC --clip clip-long --lines L005-L018 --hook "The long one" --long-ok
check "pick-clips --shared-ok allows a shared moment, in two parts" PC --clip clip-parts --lines L002,L010-L011 --hook "Two parts" --shared-ok
if near "$(secs "$T/ws/projects/clip-parts/work/source.mp4")" 13.2 0.2 && grep -q "2 parts" "$T/ws/projects/clip-parts/script.md"; then ok "a clip in two parts says so on its script card"; else bad "clip in two parts"; fi
# 6e step 8 gaps: where a part starts, what it skips (the teleprompter ignores Note: lines)
if grep -q '^Note: Part 2 of 2 starts here\. It skips 0:09-0:45 of the recording (36 s), which starts "This is number three of twenty' "$T/ws/projects/clip-parts/script.md" \
  && [ "$(grep -n '^Note: Part 2 of 2' "$T/ws/projects/clip-parts/script.md" | cut -d: -f1)" -lt "$(grep -n '^This is number ten' "$T/ws/projects/clip-parts/script.md" | cut -d: -f1)" ]; then ok "the script card marks where part 2 starts and what it skips"; else bad "part marker on the script card"; fi

# Words cut from inside a line (Decision 102), chosen by their text
check "pick-clips --cut-words cuts words inside a line" PC --clip clip-cut --lines L019 --cut-words "L019=number nineteen" --hook "Cut inside"
if "$PYV" -I - "$T/ws/projects/clip-cut" "$REPO" <<'PY'
import json, sys
d = sys.argv[1]; sys.path.insert(0, sys.argv[2])
from studio.teleprompter import parse_beats
md = open(f"{d}/script.md", encoding="utf-8").read()
said = " ".join(" ".join(b["paragraphs"]) for b in parse_beats(md))
assert said == "This is of twenty.", said
assert 'Note: Words cut from inside a line: "number nineteen" (L019) at 0:01. Listen there in the preview.' in md, md
r = json.load(open(f"{d}/clip.plan.json"))["ranges"]
assert len(r) == 2 and r[0]["b"] == r[0]["b_max"] == 91.333 and r[1]["a"] == r[1]["a_min"] == 92.667, r
assert "a_min" not in r[0] and "b_max" not in r[1], r
PY
then ok "the cut words are gone from the plan and the script card, which says they were cut"; else bad "--cut-words plan and script"; fi
if near "$(secs "$T/ws/projects/clip-cut/work/source.mp4")" 2.77 0.15; then ok "the clip is shorter by the cut words"; else bad "--cut-words length: $(secs "$T/ws/projects/clip-cut/work/source.mp4")"; fi
check "pick-clips --cut-words with [brackets] cuts only the words inside them" PC --clip clip-cut --lines L019 --cut-words "L019=[This] is number" --hook "Cut inside" --replace
if "$PYV" -I -c 'import json, sys; r = json.load(open(sys.argv[1]))["ranges"]; assert len(r) == 1 and r[0]["a"] == r[0]["a_min"] == 90.667 and "b_max" not in r[0], r' "$T/ws/projects/clip-cut/clip.plan.json"; then ok "cutting the first word moves the start, and keeps the rest of the line"; else bad "--cut-words at the start of a clip"; fi
refused "pick-clips refuses cut words that aren't in the line" "isn't in L019" --clip no-clip --lines L019 --cut-words "L019=banana" --hook "No" --shared-ok
refused "pick-clips refuses cut words from a line outside the clip" "not in this clip" --clip no-clip --lines L019 --cut-words "L010=number ten" --hook "No" --shared-ok
refused "pick-clips refuses cutting a whole line with --cut-words" "whole line" --clip no-clip --lines L019-L020 --cut-words "L019=This is number nineteen of twenty" --hook "No" --shared-ok
refused "pick-clips refuses --cut-words in another form" "L014=" --clip no-clip --lines L019 --cut-words "number nineteen" --hook "No" --shared-ok
if PC --cut-words "L019=number" >/dev/null 2>&1; then bad "--cut-words without --clip"; else ok "--cut-words goes with --clip"; fi
if "$PYV" -I - "$BIN" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from _clips import ClipError, find_words
def w(text, sep=" "):
    return [{"word": sep + x} for x in text.split()]
line = w("the the cat sat on the mat")
for ask in ("the", "[the]"):
    try:
        find_words(line, ask, "L001")
        raise AssertionError(ask)
    except ClipError as e:
        assert "more than once" in str(e), e
assert find_words(line, "[the] the cat", "L001") == (0, 0)
assert find_words(line, "the [the] cat", "L001") == (1, 1)
assert find_words(line, "the the cat", "L001") == (0, 2)
assert find_words(line, "Cat, sat!", "L001") == (2, 3)
try:
    find_words(line, "ca", "L001"); raise AssertionError("part of a word")
except ClipError as e:
    assert "isn't in L001" in str(e), e
assert find_words(w("名前 に 日付 を 入れ ます。", ""), "日付", "L002") == (2, 2)
PY
then ok "cut words are found by their text, whole words only, and must be clear"; else bad "finding the words to cut"; fi

# Edge limits in the edit plan: an edge may follow the sound, but not past a_min or b_max
cat > "$T/cp-limit.json" <<JSON
{"version": 1, "sources": ["$LONGV/raw/my long talk.mp4"], "ranges": [{"src": 0, "a": 80.2, "b": 83.8, "a_min": 80.1, "b_max": 83.9}]}
JSON
cat > "$T/cp-free.json" <<JSON
{"version": 1, "sources": ["$LONGV/raw/my long talk.mp4"], "ranges": [{"src": 0, "a": 80.2, "b": 83.8}]}
JSON
"$BIN/cut-plan" --plan "$T/cp-limit.json" --out "$T/cp-limit.mp4" >/dev/null 2>&1 || true
"$BIN/cut-plan" --plan "$T/cp-free.json" --out "$T/cp-free.mp4" >/dev/null 2>&1 || true
if awk -F'\t' 'NR==2 && $4=="80.100" && $6 ~ /limit/ {a=1} NR==3 && $4=="83.900" && $6 ~ /limit/ {b=1} END {exit !(a && b)}' "$T/cp-limit.edges.tsv" 2>/dev/null \
  && awk -F'\t' 'NR==2 && $4 < 80.0 {a=1} NR==3 && $4 > 84.0 {b=1} END {exit !(a && b)}' "$T/cp-free.edges.tsv" 2>/dev/null; then ok "cut-plan keeps an edge inside its limit, and moves it freely without one"; else bad "cut-plan edge limits"; fi
printf '{"version": 1, "sources": ["%s"], "ranges": [{"src": 0, "a": 80.2, "b": 83.8, "a_min": 80.5}]}\n' "$LONGV/raw/my long talk.mp4" > "$T/cp-wrong.json"
if "$BIN/cut-plan" --plan "$T/cp-wrong.json" --out "$T/cp-wrong.mp4" >"$T/pc.txt" 2>&1; then bad "cut-plan must refuse a limit on the wrong side"; elif grep -q "a_min" "$T/pc.txt"; then ok "cut-plan refuses a limit on the wrong side of its edge"; else bad "cut-plan wrong limit message"; fi

# Look at the screen before suggesting a moment: a contact sheet of the chosen lines
check "pick-clips --look makes a contact sheet of the chosen lines" PC --look L002,L010-L011
if [ -s "$LONGV/work/look/L002_L010-L011.png" ] && [[ "$("$FF" -hide_banner -i "$LONGV/work/look/L002_L010-L011.png" 2>&1 || true)" == *1280x1080* ]]; then ok "the contact sheet has 6 frames, 2 across and 3 down"; else bad "contact sheet size"; fi
if PC --look L021 >"$T/pc.txt" 2>&1; then bad "--look must refuse a line that doesn't exist"; elif grep -q "L021" "$T/pc.txt"; then ok "--look refuses a line that doesn't exist"; else bad "--look message"; fi
if PC --look L002 --clip no-clip --lines L002 --hook "No" >/dev/null 2>&1; then bad "--look with --clip"; else ok "--look doesn't go with --clip"; fi
if grep -q -- "--look" "$REPO/skills/shorts/SKILL.md" && grep -q -- "--cut-words" "$REPO/skills/shorts/SKILL.md" && grep -q "^Check:\|Check:" "$REPO/skills/shorts/references/what-to-look-for.md"; then ok "the shorts skill uses --look and --cut-words, and flags claims to check"; else bad "shorts skill text for the step 8 gaps"; fi

# Again with the same lines, then with other lines
CLIP_SCRIPT="$(md5 -q "$CL/script.md")"
check "pick-clips is safe to run again" PC --clip clip-two --lines L002-L004 --hook "Something else"
if [ "$(md5 -q "$CL/script.md")" = "$CLIP_SCRIPT" ]; then ok "running it again leaves the script alone"; else bad "pick-clips rewrote the script"; fi
cp "$CL/work/source.mp4" "$CL/exports/preview.mp4"
checked_cut "$CL"
"$PYV" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); from studio import approvals as a; a.record(sys.argv[2], "script", "approve"); a.record(sys.argv[2], "cut", "approve")' "$REPO" "$CL"
if PC --clip clip-two --lines L003-L004 --hook "Three" >"$T/pc.txt" 2>&1; then bad "pick-clips must not change a clip without --replace"; elif grep -q -- "--replace" "$T/pc.txt"; then ok "other lines need --replace"; else bad "pick-clips --replace message"; fi
APPROVALS_MD5="$(md5 -q "$CL/approvals.json")"
check "pick-clips --replace changes the clip" PC --clip clip-two --lines L003-L004 --hook "Three" --replace
if "$PYV" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); from studio import approvals as a; assert a.status(sys.argv[2], "script") == "stale" and a.status(sys.argv[2], "cut") == "not-ready"' "$REPO" "$CL" && [ "$(md5 -q "$CL/approvals.json")" = "$APPROVALS_MD5" ] && near "$(secs "$CL/work/source.mp4")" 9.1 0.15 && [ -n "$(find "$CL/work/old" -name preview.mp4)" ]; then ok "a changed clip needs a new approval, and its old preview can't be approved"; else bad "state after --replace"; fi
printf '\nNote: my own change\n' >> "$CL/script.md"
if PC --clip clip-two --lines L002-L003 --hook "Two" --shared-ok --replace >"$T/pc.txt" 2>&1; then bad "pick-clips must not lose an edited script"; elif grep -q -- "--edited-ok" "$T/pc.txt" && grep -q "my own change" "$CL/script.md"; then ok "pick-clips refuses to replace a script the creator edited"; else bad "pick-clips edited-script message"; fi
check "pick-clips --edited-ok" PC --clip clip-two --lines L002-L003 --hook "Two" --shared-ok --replace --edited-ok
if grep -rq "my own change" "$CL/work/old" && ! grep -q "my own change" "$CL/script.md"; then ok "--edited-ok keeps a copy of the edited script"; else bad "copy of the edited script"; fi

# Hindi and Japanese (made-up word lists)
for l in hindi japanese; do
  "$BIN/pick-clips" "$LONGV/raw/$l.mp4" >/dev/null 2>&1 || true
  "$BIN/pick-clips" "$LONGV/raw/$l.mp4" --clip "clip-$l" --lines L002 --hook "नाम 日付" >/dev/null 2>&1 || true
done
if grep -q "^फ़ाइल के नाम में तारीख लिखो।$" "$T/ws/projects/clip-hindi/script.md" && grep -q "^名前に日付を入れます。$" "$T/ws/projects/clip-japanese/script.md"; then ok "pick-clips works on Hindi and Japanese text"; else bad "pick-clips on other languages"; fi

touch "$LONGV/raw/my long talk.mp4"
if PC --clip no-clip --lines L012 --hook "No" >"$T/pc.txt" 2>&1; then bad "pick-clips must notice a changed recording"; elif grep -q "changed" "$T/pc.txt"; then ok "pick-clips asks for a new list when the recording changed"; else bad "pick-clips changed-recording message"; fi
if [ "$(md5 -q "$LONGV/raw/my long talk.mp4")" = "$LONG_MD5" ] && [ "$(find "$LONGV/raw" -mindepth 1 | wc -l | tr -d ' ')" = 3 ]; then ok "pick-clips never changes the long recording"; else bad "pick-clips changed raw/"; fi
check "new-video --no-files makes an empty project" "$BIN/new-video" selftest-empty --no-files
if "$BIN/new-video" selftest-empty --no-files --all >/dev/null 2>&1; then bad "new-video --no-files with --all"; else ok "new-video refuses --no-files together with --all"; fi
if grep -q 'clip.plan.json' "$REPO/skills/editor/SKILL.md" && grep -q 'shorts' "$REPO/skills/new-video/SKILL.md" && [ -s "$REPO/skills/shorts/SKILL.md" ]; then ok "the editor and new-video skills lead to the shorts skill"; else bad "routing to the shorts skill"; fi

if [ "$QUICK" = 0 ]; then
  # A spoken recording with small talk around three moments, through to a preview for each clip
  SV="$T/ws/projects/spoken"; mkdir -p "$SV/raw"; cp "$T/assets/long.mp4" "$SV/raw/long.mp4"
  check "pick-clips transcribes a long recording" "$BIN/pick-clips" "$SV/raw/long.mp4"
  line_of() { grep -i -m1 -- "$1" "$SV/work/lines.txt" | cut -d' ' -f1; }
  if [ "$(line_of "never put")" != "$(line_of "easy to find")" ]; then ok "a pause starts a new line, also without a full stop"; else bad "two sentences in one line"; fi
  n=0
  for want in "never put|easy to find" "renamed|undo it" "five minutes\|5 minutes|every year"; do
    n=$((n + 1)); a="$(line_of "${want%|*}")"; b="$(line_of "${want##*|}")"
    check "pick-clips cuts spoken moment $n ($a-$b)" "$BIN/pick-clips" "$SV/raw/long.mp4" --clip "spoken-$n" --lines "$a-$b" --hook "Moment $n"
    P="$T/ws/projects/spoken-$n"
    "$BIN/transcribe" "$P/work/source.mp4" --out "$T/heard" >/dev/null 2>&1 || true
    cp "$T/heard/source.json" "$T/heard/$n.json" 2>/dev/null || true
    "$BIN/render-short" "$P/work/source.mp4" --words "$P/captions/source.json" --layout center --hook "Moment $n" --out "$P/work/reel.mp4" >/dev/null 2>&1 || true
    "$BIN/export" "$P/work/reel.mp4" reel --preview >/dev/null 2>&1 || true
  done
  if "$PYV" -I - "$T" "$BIN" <<'PY'
import json, sys
t = sys.argv[1]; sys.path.insert(0, sys.argv[2])
from _takes import tokens
for n, first, last in ((1, "never", "find"), (2, "i", "it"), (3, ("five", "5"), "year")):
    w = tokens(json.load(open(f"{t}/heard/{n}.json"))["text"])
    assert w[0] in first and w[-1] == last, (n, w)
    assert not {"goodbye", "welcome", "second", "window"} & set(w), (n, w)
PY
  then ok "each clip is heard from its first word to its last, without the small talk"; else bad "words in the spoken clips"; fi
  if [ -s "$T/ws/projects/spoken-1/exports/preview.mp4" ] && [ -s "$T/ws/projects/spoken-2/exports/preview.mp4" ] && [ -s "$T/ws/projects/spoken-3/exports/preview.mp4" ] && [ "$(md5 -q "$T/ws/projects/spoken-1/script.md")" != "$(md5 -q "$T/ws/projects/spoken-2/script.md")" ]; then ok "each clip has its own source, script and preview"; else bad "previews of the spoken clips"; fi
  # A real spoken word cut from inside a line stays out: the edges may not move back over it
  a="$(line_of "easy to find")"
  check "pick-clips cuts a spoken word inside a line" "$BIN/pick-clips" "$SV/raw/long.mp4" --clip spoken-cut --lines "$a" --cut-words "$a=always" --hook "No always" --shared-ok
  "$BIN/transcribe" "$T/ws/projects/spoken-cut/work/source.mp4" --out "$T/heard-cut" >/dev/null 2>&1 || true
  if "$PYV" -I -c 'import json, sys; sys.path.insert(0, sys.argv[2]); from _takes import tokens; w = tokens(json.load(open(sys.argv[1]))["text"]); assert "always" not in w and {"newest", "file", "easy", "find"} <= set(w), w' "$T/heard-cut/source.json" "$BIN"; then ok "the cut word is not heard, and the words around it are"; else bad "spoken word cut inside a line"; fi
  if [ "$(md5 -q "$SV/raw/long.mp4")" = "$(md5 -q "$T/assets/long.mp4")" ]; then ok "the spoken recording is unchanged"; else bad "the spoken recording changed"; fi
fi

# Reel workflow (isolated fixtures, including a separate narration track).
check "Cap track alignment and fallback" "$PYV" -I "$REPO/setup/test_cap.py"
check "reel-plan --help" "$BIN/reel-plan" --help
check "render-reel --help" "$BIN/render-reel" --help
check "reel scenes and caption boundaries" "$PYV" -I "$REPO/setup/test_reel.py"
if [ "$QUICK" = 0 ]; then
  check "storyboard approvals and repeatable scene rendering" "$PYV" -I "$REPO/setup/test_storyboard.py"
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
