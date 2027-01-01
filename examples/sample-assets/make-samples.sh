#!/usr/bin/env bash
# Generate the sample files used by setup/selftest.sh. Nothing here is third-party:
# the picture is a test pattern from FFmpeg and the voice is macOS's built-in speech.
# Media files are never committed (see .gitignore), so they are made fresh each time.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: make-samples.sh <output-folder> [--ffmpeg PATH]

Creates in <output-folder>:
  sample.mp4   10 s test pattern with a spoken sentence, two long pauses and a little hiss
  logo.png     a simple placeholder logo (not a real brand)
  bad.mp4      a deliberately faulty 8 s vertical clip for testing the critic: black start,
               a loud clipping tone, and the made-up words "Call Acme Corp now" near the bottom
  screen.mp4   6 s fake screen recording (1512x982): a white square "cursor" that moves left to right,
               and a grey "camera bubble" box in the top-right corner, with a quiet tone
  upright.mp4  2 s portrait test pattern (540x960)
  rotated.mp4  the same picture stored sideways with a rotation flag, the way phones save portrait video
  vfr.mp4      12 s clip whose frame rate changes part-way (like a phone or screen recording). The
               picture is black and turns white at 9 s, so a test can see if sound and picture drift
  takes.mp4    a spoken recording with retakes: sentence 1 once, sentence 2 three times (the last one stops
               halfway), an aside, then sentence 3. Goes with takes-script.md, whose sentence 4 is never said
  long.mp4     a spoken recording with small talk around three moments that could be Shorts, for pick-clips
USAGE
}

out="" ffmpeg="${SHOTLANE_HOME:-$HOME/ShotLane}/tools/bin/ffmpeg"
while [ $# -gt 0 ]; do
  case "$1" in
    --ffmpeg) [ $# -ge 2 ] || { echo "--ffmpeg needs a path" >&2; exit 2; }; ffmpeg="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) out="$1"; shift ;;
  esac
done
[ -n "$out" ] || { usage >&2; exit 2; }
[ -x "$ffmpeg" ] || { echo "FFmpeg not found at $ffmpeg. Run /setup first." >&2; exit 1; }
command -v say >/dev/null 2>&1 || { echo "The macOS 'say' command is missing." >&2; exit 1; }
mkdir -p "$out"

say -o "$out/voice.aiff" "Today we are building with hyper frames. [[slnc 2500]] It is simple, and it works. [[slnc 2500]] That is all for now."
dur="$("$(dirname "$ffmpeg")/ffprobe" -v error -show_entries format=duration -of csv=p=0 "$out/voice.aiff")"

"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=1280x720:rate=30:duration=$dur" \
  -i "$out/voice.aiff" \
  -f lavfi -i "anoisesrc=color=pink:amplitude=0.004:duration=$dur" \
  -filter_complex "[1:a]aformat=sample_rates=48000:channel_layouts=mono[v];[2:a]aformat=sample_rates=48000:channel_layouts=mono[n];[v][n]amix=inputs=2:duration=first:normalize=0[a]" \
  -map 0:v -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 160k "$out/sample.mp4"

"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x2b6cb0:s=320x320,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(hypot(X-160,Y-160),150),255,0)'" \
  -frames:v 1 "$out/logo.png"

"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=720x1280:rate=30:duration=8" \
  -f lavfi -i "sine=frequency=440:duration=8" \
  -vf "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='lt(t,3)',drawtext=text='Call Acme Corp now':fontcolor=white:fontsize=56:x=(w-tw)/2:y=h*0.9:enable='gte(t,3)'" \
  -af "volume=8" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest "$out/bad.mp4" 2>/dev/null
"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x20242c:s=1512x982:r=30:d=6" \
  -f lavfi -i "color=c=white:s=28x28:r=30:d=6" \
  -f lavfi -i "sine=frequency=330:duration=6" \
  -filter_complex "[0:v]drawbox=x=1090:y=20:w=400:h=240:color=0x888888:t=fill[bg];[bg][1:v]overlay=x='100+200*t':y=700:eval=frame[v];[2:a]volume=0.2[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest "$out/screen.mp4"

"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=540x960:rate=30:duration=2" -c:v libx264 -crf 12 -pix_fmt yuv420p "$out/upright.mp4"
"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -i "$out/upright.mp4" -vf "transpose=clock" -c:v libx264 -crf 12 -pix_fmt yuv420p "$out/sideways.mp4"
"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -display_rotation 90 -i "$out/sideways.mp4" -c copy "$out/rotated.mp4"

"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=black:s=640x360:r=30:d=12" \
  -f lavfi -i "sine=frequency=330:duration=12" \
  -vf "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='gte(t,9)',select='lt(t,4)+not(mod(n,6))'" -fps_mode vfr \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k "$out/vfr.mp4"

say -o "$out/takes.aiff" "Every good video starts with one simple idea. [[slnc 1500]] Write the plan on a small piece of paper. [[slnc 1500]] Write the plan on a small piece of paper. [[slnc 1500]] Write the plan on a [[slnc 1800]] Sorry, let me try that again later. [[slnc 1500]] Record everything in a quiet room."
"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=640x360:rate=30" -i "$out/takes.aiff" \
  -af "aformat=sample_rates=48000:channel_layouts=mono" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest "$out/takes.mp4"
cat > "$out/takes-script.md" <<'SCRIPT'
# A test script

## Hook (0:00-0:04)
Every good video starts with one simple idea.
On-screen: One simple idea

## Build (0:04-0:12)
Write the plan on a small piece of paper. Record everything in a quiet room.
Visual: a desk

## CTA (0:12-0:15)
Send the finished version to your best friend tomorrow.
SCRIPT
say -o "$out/long.aiff" "Hello and welcome back. [[slnc 900]] Let me just move this window a little. [[slnc 1200]] Never put the word final in a file name. [[slnc 500]] Put the date in front instead, and the newest file is always easy to find. [[slnc 1300]] Right, where was I. [[slnc 1200]] I renamed twenty four photos in one single step. [[slnc 500]] And if you get it wrong, you can always undo it. [[slnc 1300]] Give me a second here. [[slnc 1200]] Five minutes every week is better than one big cleanup every year. [[slnc 1100]] That is all, goodbye."
"$ffmpeg" -nostdin -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=640x360:rate=30" -i "$out/long.aiff" \
  -af "aformat=sample_rates=48000:channel_layouts=mono" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest "$out/long.mp4"
rm -f "$out/voice.aiff" "$out/takes.aiff" "$out/long.aiff" "$out/sideways.mp4"
echo "Sample files are in: $out"
