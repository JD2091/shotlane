"""Edit plans for bin/cut-plan (format: docs/dev/edit-plan.md). Standard library plus numpy (already in the venv).

  _cutplan.py make --video V --keep "A-B,C-D" [--words W] [--pad S] [--no-snap] --plan-out P
                                                         write a plan from time ranges
  _cutplan.py source --plan P                            print the source's full path
  _cutplan.py prepare --plan P --duration D --fps F --audio 0|1 --ffmpeg FF [--words W] [--no-snap]
                      [--pre-filter F] --filter-out F --words-out J --srt-out S --edges-out E --removed-out R
                                                         check the plan, move edges to quiet points in the
                                                         sound, write the FFmpeg filter, the moved words,
                                                         captions and the edge table
Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sl import make_cues, write_srt  # noqa: E402

MIN_RANGE = 0.1
END_SLACK = 0.05
# Edges from the sound (6e step 3). Values from the step-0 test on real clips: Whisper puts word ends a median
# 115 ms (up to 400 ms) early and starts a median 80 ms early. [T] = starting points, to be tuned.
HOP = 0.01             # loudness is measured every 10 ms
QUIET_DB = 10.0        # quiet = less than 10 dB over the clip's own background noise [T]
QUIET_FLOOR_DB = -70.0  # ...but never stricter than -70 dBFS (digital silence would make breaths count as sound)
MIN_QUIET = 15         # a quiet point lasts at least 150 ms: gaps inside a word (before a "t" or "k") can last
                       # about 100 ms, and cut there the end of the word is lost (seen on "test." in clip 5) [T]
SILENT_DB = -50.0      # sound that never gets louder than this is treated as silent (screen recordings)
END_AHEAD, END_BACK = 0.5, 0.4      # how far an end edge may move later / look back
START_BACK, START_AHEAD = 0.4, 0.4  # how far a start edge may move earlier / look ahead
PAD = 0.05             # default quiet kept next to the speech (a plan's "pad" overrides it)
LOUD_DB = 12.0         # a cut-out sound counts when it is within 12 dB of the clip's loud parts (speech level) [T]
MIN_LOUD = 10          # ...for at least 100 ms in all [T]
FADE = 0.015           # fade at each join, so a cut through sound doesn't click


class PlanError(Exception):
    pass


def parse_time(text):
    t = text.strip()
    if not t:
        raise PlanError("A --keep range is missing a time.")
    try:
        parts = [float(p) for p in t.split(":")]
    except ValueError:
        raise PlanError(f"'{t}' is not a time. Use seconds (12.5) or minutes:seconds (1:05).")
    if len(parts) > 3 or any(p < 0 for p in parts):
        raise PlanError(f"'{t}' is not a time. Use seconds (12.5) or minutes:seconds (1:05).")
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


def parse_keep(text):
    ranges = []
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.count("-") != 1:
            raise PlanError(f"'{chunk}' should be START-END, like 3-7.5 or 0:12-0:31.")
        a, b = (parse_time(x) for x in chunk.split("-"))
        if b <= a:
            raise PlanError(f"The range '{chunk}' ends before it starts.")
        ranges.append((a, b))
    if not ranges:
        raise PlanError("--keep needs at least one range, like 3-7.5.")
    return ranges


def rel(path, base):
    return os.path.relpath(os.path.abspath(path), os.path.abspath(base))


def load_plan(path):
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PlanError(f"I can't find the plan: {path}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise PlanError(f"The plan is not valid JSON: {path}")
    if not isinstance(plan, dict) or plan.get("version") != 1:
        raise PlanError("This plan has an unknown version (only version 1 is understood).")
    srcs = plan.get("sources")
    if not isinstance(srcs, list) or len(srcs) != 1 or not isinstance(srcs[0], str):
        raise PlanError("The plan must name exactly one recording in 'sources'.")
    ranges = plan.get("ranges")
    if not isinstance(ranges, list) or not ranges:
        raise PlanError("The plan has no ranges to keep.")
    return plan


def resolve(plan_path, p):
    q = Path(p)
    return q if q.is_absolute() else (Path(plan_path).resolve().parent / q)


def cmd_make(a):
    ranges = parse_keep(a.keep)
    out_dir = Path(a.plan_out).resolve().parent
    plan = {"version": 1, "sources": [rel(a.video, out_dir)],
            "ranges": [{"src": 0, "a": x, "b": y} for x, y in ranges]}
    if a.words:
        plan["words"] = rel(a.words, out_dir)
    if a.pad is not None:
        plan["pad"] = a.pad
    if a.no_snap:
        plan["snap"] = False
    Path(a.plan_out).write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")


def cmd_source(a):
    plan = load_plan(a.plan)
    src = resolve(a.plan, plan["sources"][0])
    if not src.is_file():
        raise PlanError(f"I can't find the recording this plan uses: {src}")
    print(src.resolve())


def frames(t, fps):
    return int(math.floor(t * fps + 0.5))


# --- edges from the sound -----------------------------------------------------------------------------------

class Sound:
    """Loudness every 10 ms, and which moments count as quiet for this clip."""

    def __init__(self, ffmpeg, src):
        import numpy as np
        raw = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-i", str(src), "-map", "0:a:0", "-ac", "1",
                              "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=False).stdout
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        hop = int(16000 * HOP)
        n = len(x) // hop
        if n == 0:
            self.silent, self.quiet, self.loud, self.n = True, [], [], 0
            return
        db = 20 * np.log10(np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9)
        self.silent = bool(db.max() < SILENT_DB)
        floor, loud = float(np.percentile(db, 10)), float(np.percentile(db, 95))
        # Quiet is judged against the clip's own background noise. A clip with no real quiet parts (sound that
        # never stops) has its "background" at the level of the sound itself, so then quiet means 20 dB under
        # the loud parts instead.
        thr = floor + QUIET_DB if loud - floor >= 2 * QUIET_DB else loud - 2 * QUIET_DB
        thr = max(thr, QUIET_FLOOR_DB)
        self.quiet = (db < thr).tolist()
        self.loud = (db > loud - LOUD_DB).tolist()
        self.n = n

    def q(self, i):
        return self.quiet[i] if 0 <= i < self.n else True

    def run_around(self, i):
        """First and last frame of the quiet run that holds frame i."""
        s = e = i
        while s - 1 >= 0 and self.q(s - 1):
            s -= 1
        while e + 1 < self.n and self.q(e + 1):
            e += 1
        return s, e


def idx(t):
    return int(math.floor(t / HOP + 1e-6))


def long_quiet(sd, i):
    s, e = sd.run_around(i)
    return sd.q(i) and e - s + 1 >= MIN_QUIET


def snap_end(sd, b, pad):
    """Move an end edge to just after the sound really stops. Returns (time, note)."""
    i = idx(b)
    if long_quiet(sd, i):
        s, e = sd.run_around(i)
        if s * HOP < b - END_BACK:
            return b, "in a long quiet stretch"
        return min(s * HOP + pad, (e + 1) * HOP), "snapped"
    for j in range(i + 1, idx(b + END_AHEAD) + 1):
        if all(sd.q(j + k) for k in range(MIN_QUIET)):
            s, e = sd.run_around(j)
            return min(j * HOP + pad, (e + 1) * HOP), "snapped"
    return b, "no quiet point"


def snap_start(sd, a, pad):
    """Move a start edge to just before the sound really starts. Returns (time, note)."""
    i = idx(a)
    if long_quiet(sd, i):
        s, e = sd.run_around(i)
        if (e + 1) * HOP > a + START_AHEAD:
            return a, "in a long quiet stretch"
        return max((e + 1) * HOP - pad, s * HOP), "snapped"
    for j in range(i - 1, idx(a - START_BACK) - 1, -1):
        if all(sd.q(j - k) for k in range(MIN_QUIET)):
            s, e = sd.run_around(j)
            return max((e + 1) * HOP - pad, s * HOP), "snapped"
    return a, "no quiet point"


def lost_sounds(sd, kept, words):
    """Sounds as loud as speech in the parts that are cut out, with no word in the transcript near them (Open Q #52).
    It can be noise or something the speech tool missed, so the creator is told. Returns [(start, end)] in the recording."""
    known = [False] * sd.n
    # Words left out on purpose explain the sound around them (they end up to 0.4 s later than the timings say).
    # Words that were kept don't: the edges already moved to where they really end, so sound past the edge isn't them.
    for w in words:
        if any(x <= (w["start"] + w["end"]) / 2 < y for x, y in kept):
            continue
        for i in range(max(0, idx(w["start"] - 0.15)), min(sd.n, idx(w["end"] + END_BACK))):
            known[i] = True
    for x, y in kept:
        for i in range(max(0, idx(x)), min(sd.n, idx(y) + 1)):
            known[i] = True
    out, run = [], []
    for i in [i for i in range(sd.n) if sd.loud[i] and not known[i]] + [None]:
        if run and (i is None or i - run[-1] > 50):      # half a second without sound starts a new entry
            if len(run) >= MIN_LOUD:
                out.append((run[0] * HOP, (run[-1] + 1) * HOP))
            run = []
        if i is not None:
            run.append(i)
    return out


def cmd_prepare(a):
    plan = load_plan(a.plan)
    fps = Fraction(a.fps).limit_denominator(1001)
    dur = float(a.duration)
    checked = []
    for i, r in enumerate(plan["ranges"], 1):
        if not isinstance(r, dict) or r.get("src", 0) != 0:
            raise PlanError(f"Range {i} must use source 0.")
        try:
            x, y = float(r["a"]), float(r["b"])
        except (KeyError, TypeError, ValueError):
            raise PlanError(f"Range {i} needs a start 'a' and an end 'b' in seconds.")
        if x < 0 or y <= x:
            raise PlanError(f"Range {i} ({x:g}-{y:g} s) ends before it starts.")
        if y > dur + END_SLACK:
            raise PlanError(f"Range {i} ({x:g}-{y:g} s) goes past the end of the recording ({dur:.2f} s).")
        y = min(y, dur)
        if y - x < MIN_RANGE:
            raise PlanError(f"Range {i} ({x:g}-{y:g} s) is shorter than 0.1 s.")
        lim = {}
        for k in ("a_min", "b_max"):
            if k in r:
                try:
                    lim[k] = float(r[k])
                except (TypeError, ValueError):
                    raise PlanError(f"Range {i}: '{k}' must be a time in seconds.")
        if lim.get("a_min", x) > x + 1e-6 or lim.get("b_max", y) < y - 1e-6:
            raise PlanError(f"Range {i}: 'a_min' may not be after its start and 'b_max' not before its end.")
        checked.append({"i": i, "a": x, "b": y, "sa": x, "sb": y, "na": "", "nb": "", **lim})
    order = sorted(checked, key=lambda c: c["a"])
    for p, q in zip(order, order[1:]):
        if q["a"] < p["b"] - 1e-6:
            raise PlanError(f"Ranges {p['i']} and {q['i']} overlap ({p['a']:g}-{p['b']:g} s and {q['a']:g}-{q['b']:g} s).")

    # Edges from the sound.
    pad = float(plan.get("pad", PAD))
    snap = a.audio == "1" and not a.no_snap and plan.get("snap", True) is not False
    sd = Sound(a.ffmpeg, resolve(a.plan, plan["sources"][0])) if snap else None
    for c in checked:
        if not snap:
            c["na"] = c["nb"] = "not snapped" if a.audio == "1" else "no sound"
        elif sd.silent:
            c["na"] = c["nb"] = "silent"
        else:
            if c["a"] <= 1e-3:
                c["na"] = "start of recording"
            else:
                c["sa"], c["na"] = snap_start(sd, c["a"], pad)
            if c["b"] >= dur - 1e-3:
                c["nb"] = "end of recording"
            else:
                c["sb"], c["nb"] = snap_end(sd, c["b"], pad)
            c["sa"], c["sb"] = max(0.0, c["sa"]), min(dur, c["sb"])
            # Limits (words cut from inside a line): an edge may follow the sound, but never back over those words.
            if c["sa"] < c.get("a_min", c["sa"]):
                c["sa"], c["na"] = c["a_min"], "held at its limit"
            if c["sb"] > c.get("b_max", c["sb"]):
                c["sb"], c["nb"] = c["b_max"], "held at its limit"
            if c["sb"] - c["sa"] < MIN_RANGE:
                c["sa"], c["sb"], c["na"], c["nb"] = c["a"], c["b"], "kept (too short after moving)", "kept (too short after moving)"
    order = sorted(checked, key=lambda c: c["sa"])
    for p, q in zip(order, order[1:]):
        if q["sa"] < p["sb"]:
            m = (p["sb"] + q["sa"]) / 2
            p["sb"], q["sa"] = m, m
            p["nb"], q["na"] = "met the next range", "met the next range"
    for c in checked:
        c["fa"], c["fb"] = frames(c["sa"], fps), frames(c["sb"], fps)
        c["ta"], c["tb"] = float(c["fa"] / fps), float(c["fb"] / fps)

    # FFmpeg filter: steady frame rate first (cut points are whole frames), then one trim per range, joined in
    # plan order. The sound of each piece fades in and out over 15 ms, so a join through sound doesn't click.
    n = len(checked)
    lines = [f"[0:v]{a.pre_filter}fps={fps.numerator}/{fps.denominator}:start_time=0,split={n}" + "".join(f"[v{k}]" for k in range(n)) + ";"]
    if a.audio == "1":
        lines.append("[0:a]asplit=" + str(n) + "".join(f"[a{k}]" for k in range(n)) + ";")
    pieces = ""
    for k, c in enumerate(checked):
        lines.append(f"[v{k}]trim=start={c['ta']:.6f}:end={c['tb']:.6f},setpts=PTS-STARTPTS[pv{k}];")
        if a.audio == "1":
            ln = c["tb"] - c["ta"]
            d = min(FADE, ln / 4)
            lines.append(f"[a{k}]atrim=start={c['ta']:.6f}:end={c['tb']:.6f},asetpts=PTS-STARTPTS,"
                         f"afade=t=in:st=0:d={d:.4f},afade=t=out:st={ln - d:.6f}:d={d:.4f}[pa{k}];")
            pieces += f"[pv{k}][pa{k}]"
        else:
            pieces += f"[pv{k}]"
    lines.append(f"{pieces}concat=n={n}:v=1:a={1 if a.audio == '1' else 0}" + ("[v][a]" if a.audio == "1" else "[v]"))
    Path(a.filter_out).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Edge table: where each edge was planned, where it went, and why.
    rows = ["range\tedge\tplanned\tused\tmoved_ms\tnote"]
    for c in checked:
        for edge, planned, used, note in (("start", c["a"], c["ta"], c["na"]), ("end", c["b"], c["tb"], c["nb"])):
            rows.append(f"{c['i']}\t{edge}\t{planned:.3f}\t{used:.3f}\t{round((used - planned) * 1000):+d}\t{note}")
    Path(a.edges_out).write_text("\n".join(rows) + "\n", encoding="utf-8")
    flagged = sum(1 for c in checked for note in (c["na"], c["nb"]) if note == "no quiet point")

    # Words: each goes with the range that holds its midpoint, trimmed to the range edges.
    words_path = a.words or (str(resolve(a.plan, plan["words"])) if plan.get("words") else "")
    kept, lost = 0, []
    total = sum(c["tb"] - c["ta"] for c in checked)
    if words_path:
        if not Path(words_path).is_file():
            raise PlanError(f"I can't find the word timings this plan uses: {words_path}")
        if Path(words_path).resolve() == Path(a.words_out).resolve():
            raise PlanError("The moved word timings would replace the originals. Choose another name with --out.")
        src = json.loads(Path(words_path).read_text(encoding="utf-8"))
        if a.audio == "1":
            sd = sd or Sound(a.ffmpeg, resolve(a.plan, plan["sources"][0]))
            lost = [] if sd.silent else lost_sounds(sd, [(c["ta"], c["tb"]) for c in checked], src.get("words", []))
        moved, offset = [], 0.0
        for c in checked:
            for w in src.get("words", []):
                mid = (w["start"] + w["end"]) / 2
                if c["ta"] <= mid < c["tb"]:
                    nw = dict(w)
                    nw["start"] = round(max(w["start"], c["ta"]) - c["ta"] + offset, 3)
                    nw["end"] = round(min(w["end"], c["tb"]) - c["ta"] + offset, 3)
                    moved.append(nw)
            offset += c["tb"] - c["ta"]
        kept = len(moved)
        Path(a.words_out).write_text(json.dumps(
            {"language": src.get("language"), "text": "".join(w["word"] for w in moved).strip(), "words": moved},
            ensure_ascii=False, indent=1), encoding="utf-8")
        write_srt(make_cues(moved), Path(a.srt_out))
    Path(a.removed_out).write_text("start\tend\n" + "".join(f"{x:.2f}\t{y:.2f}\n" for x, y in lost), encoding="utf-8")
    print(json.dumps({"ranges": n, "seconds": round(total, 3), "words": kept if words_path else None,
                      "flagged": flagged, "snapped": bool(snap and not sd.silent)}))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--video", required=True)
    m.add_argument("--keep", required=True)
    m.add_argument("--words", default="")
    m.add_argument("--pad", type=float, default=None)
    m.add_argument("--no-snap", action="store_true")
    m.add_argument("--plan-out", required=True)
    s = sub.add_parser("source")
    s.add_argument("--plan", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--plan", required=True)
    p.add_argument("--duration", required=True)
    p.add_argument("--fps", required=True)
    p.add_argument("--audio", choices=["0", "1"], required=True)
    p.add_argument("--ffmpeg", required=True)
    p.add_argument("--words", default="")
    p.add_argument("--no-snap", action="store_true")
    p.add_argument("--pre-filter", default="", help="filters to put first on the picture, ending in a comma (HDR conversion)")
    p.add_argument("--filter-out", required=True)
    p.add_argument("--words-out", required=True)
    p.add_argument("--srt-out", required=True)
    p.add_argument("--edges-out", required=True)
    p.add_argument("--removed-out", required=True)
    a = ap.parse_args()
    try:
        {"make": cmd_make, "source": cmd_source, "prepare": cmd_prepare}[a.cmd](a)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
