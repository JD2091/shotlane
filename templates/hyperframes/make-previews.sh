#!/usr/bin/env bash
# Make a small preview GIF of every template, with the brand you choose.
# The GIFs are made on your own Mac and are not part of the repo (they are gitignored).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HERE/../../bin"
usage() {
  cat <<'USAGE'
Usage: make-previews.sh [--brand FILE] [--out DIR]
Renders a 640-pixel-wide preview GIF for each of the seven templates.
  --brand FILE   brand.json to use (default: profiles/tech-demo/brand.json)
  --out DIR      where to put the GIFs (default: templates/hyperframes/previews)
USAGE
}
brand="$HERE/../../profiles/tech-demo/brand.json" out="$HERE/previews"
while [ $# -gt 0 ]; do
  case "$1" in
    --brand) [ $# -ge 2 ] || { usage >&2; exit 2; }; brand="$2"; shift 2 ;;
    --out) [ $# -ge 2 ] || { usage >&2; exit 2; }; out="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
mkdir -p "$out"
FF="${SHOTLANE_HOME:-$HOME/ShotLane}/tools/bin/ffmpeg"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
IN="$HERE/samples/sample-inputs.json"
# Render at 1920x1080, then shrink to a 640-wide GIF.
for t in title-card before-after outro-cta; do
  "$BIN/render-template" "$t" "$tmp/$t.mp4" --brand "$brand" --inputs "$IN" --size 1920x1080
  "$FF" -nostdin -loglevel error -y -i "$tmp/$t.mp4" \
    -vf "fps=12,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" "$out/$t.gif"
done
# See-through templates are shown over a plain backdrop so you can see them.
for t in lower-third step-callout word-captions; do
  "$BIN/render-template" "$t" "$tmp/$t.mov" --brand "$brand" --inputs "$IN" --size 1920x1080
  "$FF" -nostdin -loglevel error -y -f lavfi -i "color=c=0x3b4a63:s=1920x1080:r=30" -i "$tmp/$t.mov" \
    -filter_complex "[0][1]overlay=shortest=1,fps=12,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" "$out/$t.gif"
done
# The thumbnail is a still, so its preview is a PNG.
"$BIN/render-template" thumbnail "$out/thumbnail.png" --brand "$brand" --inputs "$HERE/samples/sample-inputs.json" --size 1280x720
echo "Previews are in: $out"
