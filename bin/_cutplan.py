"""Edit plans for bin/cut-plan (format: docs/dev/edit-plan.md). Standard library only.

  _cutplan.py make --video V --keep "A-B,C-D" [--words W] --plan-out P   write a plan from time ranges
  _cutplan.py source --plan P                                            print the source's full path
  _cutplan.py prepare --plan P --duration D --fps F --audio 0|1 [--words W]
                      --filter-out F --words-out J --srt-out S          check the plan, write the FFmpeg
                                                                         filter, the moved words and captions
Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import json
import math
import os
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sl import make_cues, write_srt  # noqa: E402

MIN_RANGE = 0.1
END_SLACK = 0.05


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
    Path(a.plan_out).write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")


def cmd_source(a):
    plan = load_plan(a.plan)
    src = resolve(a.plan, plan["sources"][0])
    if not src.is_file():
        raise PlanError(f"I can't find the recording this plan uses: {src}")
    print(src.resolve())


def frames(t, fps):
    return int(math.floor(t * fps + 0.5))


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
        fa, fb = frames(x, fps), frames(y, fps)
        checked.append({"i": i, "a": x, "b": y, "fa": fa, "fb": fb,
                        "ta": float(fa / fps), "tb": float(fb / fps)})
    order = sorted(checked, key=lambda c: c["fa"])
    for p, q in zip(order, order[1:]):
        if q["fa"] < p["fb"]:
            raise PlanError(f"Ranges {p['i']} and {q['i']} overlap ({p['a']:g}-{p['b']:g} s and {q['a']:g}-{q['b']:g} s).")

    # FFmpeg filter: steady frame rate first (cut points are whole frames), then one trim per range, joined in plan order.
    n = len(checked)
    lines = [f"[0:v]{a.pre_filter}fps={fps.numerator}/{fps.denominator}:start_time=0,split={n}" + "".join(f"[v{k}]" for k in range(n)) + ";"]
    if a.audio == "1":
        lines.append("[0:a]asplit=" + str(n) + "".join(f"[a{k}]" for k in range(n)) + ";")
    pieces = ""
    for k, c in enumerate(checked):
        lines.append(f"[v{k}]trim=start={c['ta']:.6f}:end={c['tb']:.6f},setpts=PTS-STARTPTS[pv{k}];")
        if a.audio == "1":
            lines.append(f"[a{k}]atrim=start={c['ta']:.6f}:end={c['tb']:.6f},asetpts=PTS-STARTPTS[pa{k}];")
            pieces += f"[pv{k}][pa{k}]"
        else:
            pieces += f"[pv{k}]"
    lines.append(f"{pieces}concat=n={n}:v=1:a={1 if a.audio == '1' else 0}" + ("[v][a]" if a.audio == "1" else "[v]"))
    Path(a.filter_out).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Words: each goes with the range that holds its midpoint, trimmed to the range edges.
    words_path = a.words or (str(resolve(a.plan, plan["words"])) if plan.get("words") else "")
    kept = 0
    total = sum(c["tb"] - c["ta"] for c in checked)
    if words_path:
        if not Path(words_path).is_file():
            raise PlanError(f"I can't find the word timings this plan uses: {words_path}")
        if Path(words_path).resolve() == Path(a.words_out).resolve():
            raise PlanError("The moved word timings would replace the originals. Choose another name with --out.")
        src = json.loads(Path(words_path).read_text(encoding="utf-8"))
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
    print(json.dumps({"ranges": n, "seconds": round(total, 3), "words": kept if words_path else None}))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--video", required=True)
    m.add_argument("--keep", required=True)
    m.add_argument("--words", default="")
    m.add_argument("--plan-out", required=True)
    s = sub.add_parser("source")
    s.add_argument("--plan", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--plan", required=True)
    p.add_argument("--duration", required=True)
    p.add_argument("--fps", required=True)
    p.add_argument("--audio", choices=["0", "1"], required=True)
    p.add_argument("--words", default="")
    p.add_argument("--pre-filter", default="", help="filters to put first on the picture, ending in a comma (HDR conversion)")
    p.add_argument("--filter-out", required=True)
    p.add_argument("--words-out", required=True)
    p.add_argument("--srt-out", required=True)
    a = ap.parse_args()
    try:
        {"make": cmd_make, "source": cmd_source, "prepare": cmd_prepare}[a.cmd](a)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
