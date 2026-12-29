"""Work out where each voiceover beat starts in the cut (used by bin/lay-voice).

Reads work/voice/voiceover.tsv (written by bin/voiceover). A beat starts at:
  1. --at N=SECONDS, if given
  2. the planned start in its script heading, e.g. "Hook (0:05-0:15)" starts at 5 s
  3. straight after the previous beat, plus --gap
A beat never starts before the previous one ends: it is pushed to the previous end plus --gap.
Writes placement.tsv and prints a table. Standard library only.
"""
import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path

FIELDS = ["beat", "title", "file", "start", "end", "pushed_by", "from"]
# The time range at the end of a heading: (0:05-0:15), (1:02:03 - 1:02:30), (0:05–0:15)
HEADING_TIME = re.compile(r"\(\s*((?:\d+:)?\d+:\d{2}(?:\.\d+)?)\s*[-\u2013]")


class LayError(Exception):
    pass


def planned_start(title):
    m = HEADING_TIME.search(title or "")
    if not m:
        return None
    secs = 0.0
    for part in m.group(1).split(":"):
        secs = secs * 60 + float(part)
    return secs


def audio_length(ffprobe, path):
    out = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip().splitlines()[0])
    except (IndexError, ValueError):
        raise LayError("I couldn't read the voiceover file %s. Make it again with voiceover --force." % path.name)


def parse_at(values):
    at = {}
    for v in values:
        m = re.fullmatch(r"(\d+)=(\d+(?:\.\d+)?)", v.strip())
        if not m:
            raise LayError("--at needs a beat number and seconds, like --at 2=12.5 (you gave '%s')." % v)
        at[int(m.group(1))] = float(m.group(2))
    return at


def main():
    ap = argparse.ArgumentParser(prog="_layvoice.py")
    ap.add_argument("--voice-dir", required=True)
    ap.add_argument("--ffprobe", required=True)
    ap.add_argument("--gap", type=float, default=0.4)
    ap.add_argument("--at", action="append", default=[])
    a = ap.parse_args()

    vdir = Path(a.voice_dir)
    with (vdir / "voiceover.tsv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if (r.get("beat") or "").isdigit()]
    if not rows:
        raise LayError("voiceover.tsv lists no beats. Make the voiceover again with voiceover.")
    rows.sort(key=lambda r: int(r["beat"]))
    at = parse_at(a.at)
    known = {int(r["beat"]) for r in rows}
    for n in sorted(at):
        if n not in known:
            raise LayError("There is no beat %d in the voiceover (it has beat %s)." % (n, ", ".join(str(k) for k in sorted(known))))

    placed, prev_end = [], None
    for r in rows:
        n = int(r["beat"])
        wav = vdir / r["file"]
        if not wav.is_file():
            raise LayError("The voiceover file %s is missing. Make it again with voiceover --beat %d." % (r["file"], n))
        length = audio_length(a.ffprobe, wav)
        if n in at:
            start, source = at[n], "--at"
        elif planned_start(r.get("title")) is not None:
            start, source = planned_start(r["title"]), "script"
        else:
            start, source = (prev_end + a.gap if prev_end is not None else 0.0), "after previous"
        pushed = 0.0
        if prev_end is not None and start < prev_end:
            pushed = prev_end + a.gap - start
            start = prev_end + a.gap
        end = start + length
        placed.append({"beat": n, "title": r.get("title", ""), "file": r["file"], "start": "%.3f" % start,
                       "end": "%.3f" % end, "pushed_by": "%.3f" % pushed, "from": source})
        prev_end = end

    out = vdir / "placement.tsv"
    tmp = out.with_suffix(".tsv.part")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        w.writeheader()
        w.writerows(placed)
    tmp.replace(out)

    print("beat  start    end      pushed by  from")
    for p in placed:
        pushed = float(p["pushed_by"])
        print("%-5s %-8s %-8s %-10s %s" % (p["beat"], "%.1f s" % float(p["start"]), "%.1f s" % float(p["end"]),
                                          ("%.1f s" % pushed) if pushed else "-", p["from"]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except LayError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
