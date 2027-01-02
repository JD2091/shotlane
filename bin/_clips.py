"""Clip picker for bin/pick-clips (6e step 8, part 1). Standard library, plus what _takes.py and _cutplan.py already use.

  _clips.py lines --source V --words W --ffmpeg FF --out-json J --out-txt T
                        the compact transcript: one numbered line per sentence, with its times
  _clips.py plan --lines-json J --source V --projects DIR --name N --lines L012-L019[,L023-L025] --hook TEXT
                 [--cut-words "L014=the words"]... [--long-ok] [--shared-ok] [--replace] [--edited-ok] --plan-out P
                        check the request and write a working edit plan. Prints make, refresh or same
  _clips.py finish --lines-json J --source V --projects DIR --name N --lines ... --hook TEXT --cut-dir D
                   --seconds S [--long-ok]
                        put the finished cut into the clip's project, with clip.plan.json and script.md
  _clips.py frames --lines-json J --source V --lines L012-L019[,...]
                        six times spread over those lines, with the line at each ("12.345<TAB>L014 0:12"),
                        for a contact sheet of the screen

A clip is chosen by line numbers, never by times, so nobody has to work times out. Which moments are worth a clip is
Claude's and the creator's judgement: nothing here scores anything.
Errors are one plain sentence on stderr, starting "clips: ", exit code 1.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cutplan import HOP, Sound, rel  # noqa: E402
from _takes import tokens  # noqa: E402

# [T] = starting points, tried on generated speech only.
LINE_PAUSE = 0.4      # a pause this long starts a new line, also when the speech tool wrote no full stop [T]
BREATH = 0.15         # a quiet moment this long is a place where a line that is too long may be split [T]
LINE_MAX = 8.0        # seconds. Longer lines are split at the longest breath, so a clip can start or stop there [T]
LINE_MIN = 1.5        # ...but not into pieces shorter than this [T]
SHORT = 60.0          # default limit for a Short
LONGEST = 180.0       # YouTube's own limit
HOOK_WORDS = 6
PLAN = "clip.plan.json"
LOOK_FRAMES = 6
SENTENCE_END = re.compile("[.!?\u2026\u0964\u3002\uff01\uff1f][\"'\u201d\u2019)\u300d]*$")


class ClipError(Exception):
    pass


def clock(t):
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def facts(source):
    st = os.stat(source)
    return {"size": st.st_size, "mtime": st.st_mtime_ns}


# --- the list of lines --------------------------------------------------------------------------------------

def fix_pauses(words, sound):
    """The speech tool often stretches the next word back over a pause ("Put" from 8.4 s when it is said at 9.2 s).
    Where the sound is quiet for BREATH or longer, end the word before it and start the word after it there, so a
    line can begin at the pause and a clip starts on the right word."""
    words = [dict(w) for w in words]
    i, k = 0, 0
    while i < sound.n and not sound.silent:
        if not sound.quiet[i]:
            i += 1
            continue
        s, e = sound.run_around(i)
        i = e + 1
        if (e + 1 - s) * HOP < BREATH:
            continue
        a, b = round(s * HOP, 2), round((e + 1) * HOP, 2)
        while k < len(words) and words[k]["end"] <= b:
            if words[k]["end"] > a > words[k]["start"]:
                words[k]["end"] = a
            k += 1
        # k is the first word that goes on after the pause. A word that mostly lies before it is left alone.
        if k < len(words) and words[k]["start"] < b and words[k]["end"] - b > a - words[k]["start"]:
            words[k]["start"] = b
    return words


def split_long(line):
    """The speech tool can write minutes without a full stop. Split a line that is too long at its longest breath,
    again and again, and leave it whole where there is no breath."""
    if line[-1]["end"] - line[0]["start"] <= LINE_MAX:
        return [line]
    gaps = [(line[k]["start"] - line[k - 1]["end"], -k) for k in range(1, len(line))
            if line[k - 1]["end"] - line[0]["start"] >= LINE_MIN and line[-1]["end"] - line[k]["start"] >= LINE_MIN]
    gap, k = max(gaps, default=(0, 0))
    if gap < BREATH - 1e-6:
        return [line]
    return split_long(line[:-k]) + split_long(line[-k:])


def split_lines(words):
    out, cur = [], []
    for w in words:
        if cur and (SENTENCE_END.search(cur[-1]["word"].strip()) or w["start"] - cur[-1]["end"] >= LINE_PAUSE):
            if tokens("".join(x["word"] for x in cur)):
                out += split_long(cur)
                cur = []
        cur.append(w)
    if cur and tokens("".join(x["word"] for x in cur)):
        out += split_long(cur)
    return [{"id": f"L{i:03d}", "start": c[0]["start"], "end": c[-1]["end"],
             "text": " ".join("".join(w["word"] for w in c).split())} for i, c in enumerate(out, 1)]


def cmd_lines(a):
    try:
        heard = json.loads(Path(a.words).read_text(encoding="utf-8"))
        words = fix_pauses(heard["words"], Sound(a.ffmpeg, a.source))
        lines = split_lines(words)
    except (ValueError, KeyError, TypeError):
        raise ClipError("The word timings of this recording can't be read. Transcribe it again.") from None
    if not lines:
        raise ClipError("I heard no speech in this recording, so there is nothing to pick.")
    # "words" makes this file a word-timing file too, which cut-plan reads.
    data = {"recording": facts(a.source), "language": heard.get("language"), "lines": lines, "words": words}
    Path(a.out_json).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    head = f"{Path(a.source).name}, {clock(lines[-1]['end'])} of talking. Line number, start-end, what was said."
    txt = "\n".join([head] + [f"{x['id']} {clock(x['start'])}-{clock(x['end'])} {x['text']}" for x in lines]) + "\n"
    Path(a.out_txt).write_text(txt, encoding="utf-8")
    print(f"{len(lines)} lines, {max(1, round(len(txt.encode()) / 1000))} KB")


# --- checking a request -------------------------------------------------------------------------------------

def load_lines(a, with_words=False):
    try:
        data = json.loads(Path(a.lines_json).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ClipError("There is no list of lines yet. Run pick-clips on this recording without --clip first.") from None
    if data["recording"] != facts(a.source):
        raise ClipError("The recording changed since the list was made. Run pick-clips without --clip again, and choose from the new list.")
    return (data["lines"], data["words"]) if with_words else data["lines"]


def parse_parts(text, lines):
    """[(first, last), ...] as positions in the list, in the order of the recording."""
    where = {x["id"]: i for i, x in enumerate(lines)}
    parts = []
    for chunk in text.replace(" ", "").split(","):
        m = re.fullmatch(r"[Ll](\d+)(?:-[Ll](\d+))?", chunk)
        if not m:
            raise ClipError(f"'{chunk}' isn't line numbers. Use the numbers from the list, like L012-L019.")
        ids = [f"L{int(n):03d}" for n in (m.group(1), m.group(2) or m.group(1))]
        for i in ids:
            if i not in where:
                raise ClipError(f"There is no line {i} in this recording. The last one is {lines[-1]['id']}.")
        first, last = (where[i] for i in ids)
        if last < first:
            raise ClipError(f"{ids[0]}-{ids[1]} ends before it starts.")
        if parts and first <= parts[-1][1]:
            raise ClipError("The parts of a clip must be in the order of the recording and may not overlap.")
        parts.append((first, last))
    # Parts that follow each other directly are one part: no join is needed there.
    merged = [parts[0]]
    for p in parts[1:]:
        if p[0] == merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], p[1])
        else:
            merged.append(p)
    return merged


def find_words(line_words, request, lid):
    """(first, last) positions in line_words of the words to cut, found by their text. Whole words only, and the
    text must be there exactly once. "[the] the cat" cuts only the words in brackets; the rest says which ones."""
    m = re.fullmatch(r"([^\[\]]*)\[([^\[\]]+)\]([^\[\]]*)", request.strip())
    if ("[" in request or "]" in request) and not m:
        raise ClipError("Put brackets around one group of words to cut, like L014=[the] the cat.")
    left, mid, right = m.groups() if m else ("", request, "")
    L, M, R = tokens(left), tokens(mid), tokens(right)
    if not M:
        raise ClipError(f"Say which words of {lid} to cut, like {lid}=the the.")
    flat, owner, starts, ends = [], [], set(), set()
    for i, w in enumerate(line_words):
        t = tokens(w["word"])
        if t:
            starts.add(len(flat))
            flat += t
            owner += [i] * len(t)
            ends.add(len(flat) - 1)
    seq = L + M + R
    hits = [p for p in range(len(flat) - len(seq) + 1)
            if flat[p:p + len(seq)] == seq and p in starts and p + len(seq) - 1 in ends]
    if not hits:
        raise ClipError(f'"{request.strip()}" isn\'t in {lid}. Use the words as they are written in the list.')
    if len(hits) > 1:
        raise ClipError(f'"{" ".join(M)}" is in {lid} more than once. Add a word next to it and put brackets around '
                        f"the words to cut, like {lid}=[the] the cat.")
    p = hits[0] + len(L)
    return owner[p], owner[p + len(M) - 1]


def words_of(words, line):
    return [w for w in words if w["start"] >= line["start"] - 1e-6 and w["end"] <= line["end"] + 1e-6]


def cut_pieces(lines, words, parts, requests):
    """The ranges to cut, one or more per part. Words cut from inside a line (Decision 102) split a part around them.
    An edge next to cut words gets a limit (a_min, b_max), so following the sound can't bring them back."""
    where = {x["id"]: i for i, x in enumerate(lines)}
    drop, cuts = {}, []
    for req in requests or []:
        m = re.fullmatch(r"\s*[Ll](\d+)\s*=(.*)", req, re.S)
        if not m:
            raise ClipError("Give the words to cut as the line number, = and the words as they are in the list, "
                            "like L014=the the.")
        lid = f"L{int(m.group(1)):03d}"
        if lid not in where:
            raise ClipError(f"There is no line {lid} in this recording. The last one is {lines[-1]['id']}.")
        li = where[lid]
        if not any(x <= li <= y for x, y in parts):
            raise ClipError(f"{lid} is not in this clip. Cut words only from the lines in --lines.")
        lw = words_of(words, lines[li])
        i, j = find_words(lw, m.group(2), lid)
        if i == 0 and j == len(lw) - 1:
            raise ClipError(f"That is the whole line {lid}. Leave it out with --lines instead.")
        ids = {id(w) for w in lw[i:j + 1]}
        if ids & set(drop):
            raise ClipError(f"Two --cut-words overlap in {lid}. Give each word once.")
        drop.update({k: lid for k in ids})
        cuts.append({"line": lid, "text": " ".join("".join(w["word"] for w in lw[i:j + 1]).split()), "at": lw[i]["start"]})
    cuts.sort(key=lambda c: c["at"])
    pieces = []
    for n, (x, y) in enumerate(parts):
        label = f"{lines[x]['id']}-{lines[y]['id']}"
        ws = [w for k in range(x, y + 1) for w in words_of(words, lines[k])]
        cur, before = None, None        # before: the last cut word, if the words just before were cut
        for w in ws:
            if id(w) in drop:
                if cur is not None:
                    prev = cur.pop("_last")
                    cur["b"] = round((prev["end"] + max(prev["end"], w["start"])) / 2, 3)
                    cur["b_max"] = round(max(prev["end"], w["start"]), 3)
                    pieces.append(cur)
                    cur = None
                before = w
                continue
            if cur is None:
                cur = {"part": n, "lines": label, "said": []}
                if before is None:
                    cur["a"] = round(w["start"], 3)
                else:
                    edge = min(before["end"], w["start"])
                    cur["a"], cur["a_min"] = round((edge + w["start"]) / 2, 3), round(edge, 3)
            cur["said"].append(w["word"])
            cur["_last"] = w
        if cur is not None:
            cur.pop("_last")
            cur["b"] = round(lines[y]["end"], 3)
            pieces.append(cur)
    return pieces, cuts


def check_hook(text):
    text = " ".join(text.split())
    if not tokens(text) or "{{" in text:
        raise ClipError("Give the on-screen text for the start of the clip with --hook.")
    if len(text.split()) > HOOK_WORDS:
        raise ClipError(f"The on-screen hook must be {HOOK_WORDS} words or fewer.")
    return text


def check_length(seconds, long_ok):
    if seconds > LONGEST:
        raise ClipError(f"This clip is {clock(seconds)} long. A YouTube Short can't be longer than 3 minutes.")
    if seconds > SHORT and not long_ok:
        raise ClipError(f"This clip is {clock(seconds)} long, over the 60 s limit. Choose fewer lines, "
                        "or use --long-ok if the creator wants it this long.")


def read_plan(path):
    """(recording, ranges) of a clip, or None if the file isn't one."""
    try:
        p = json.loads(Path(path).read_text(encoding="utf-8"))
        src = os.path.realpath(Path(path).parent / p["sources"][0])
        return src, [(float(r["a"]), float(r["b"])) for r in p["ranges"]], p
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return None


def look(a):
    """Everything known about a request: what to cut, and whether it is new, the same or a change."""
    lines, words = load_lines(a, with_words=True)
    parts = parse_parts(a.lines, lines)
    pieces, cuts = cut_pieces(lines, words, parts, a.cut_words)
    ranges = [(p["a"], p["b"]) for p in pieces]
    source = os.path.realpath(a.source)
    proj = Path(a.projects) / a.name
    action = "make"
    if proj.exists() and any(f.is_file() and f.name != ".DS_Store" for f in proj.rglob("*")):
        old = read_plan(proj / PLAN)
        if old is None:
            raise ClipError(f"There already is a project called {a.name}, and it isn't a clip. Choose another name.")
        if (proj / "published").exists():
            raise ClipError(f"{a.name} is already published. Make a new clip with another name.")
        if old[0] == source and old[1] == ranges:
            whole = (proj / "work/source.mp4").is_file() and (proj / "script.md").is_file()
            action = "same" if whole else "refresh"
        else:
            action = "replace"
    return lines, parts, pieces, cuts, source, proj, action


def cmd_plan(a):
    lines, parts, pieces, cuts, source, proj, action = look(a)
    ranges = [(p["a"], p["b"]) for p in pieces]
    if action in ("same", "refresh"):
        write_plan(a.plan_out, source, pieces, cuts)
        print(action)
        return
    check_hook(a.hook)
    check_length(sum(b - x for x, b in ranges), a.long_ok)
    if action == "replace":
        old = read_plan(proj / PLAN)
        if not a.replace:
            raise ClipError(f"The clip {a.name} already exists with other lines ({times(old[1])}). To change it, use --replace. "
                            "The creator then has to approve it again.")
        script = proj / "script.md"
        if script.is_file() and sha(script) != old[2].get("script_sha256") and not a.edited_ok:
            raise ClipError(f"The script of {a.name} was edited after the clip was made. Ask the creator first, then use --edited-ok. "
                            "A copy of the edited script is kept.")
    if not a.shared_ok:
        for other in sorted(Path(a.projects).glob(f"*/{PLAN}")):
            if other.parent.name == a.name:
                continue
            o = read_plan(other)
            if o and o[0] == source and any(x < d - 0.05 and c < y - 0.05 for x, y in ranges for c, d in o[1]):
                raise ClipError(f"The clip {other.parent.name} already uses part of this moment ({times(o[1])}). "
                                "Use --shared-ok if the creator wants both.")
    write_plan(a.plan_out, source, pieces, cuts)
    print("make")


def times(ranges):
    return " and ".join(f"{clock(x)}-{clock(y)}" for x, y in ranges)


def write_plan(path, source, pieces, cuts, base=None, **more):
    keys = ("a", "b", "lines", "a_min", "b_max")
    plan = {"version": 1, "sources": [rel(source, base) if base else source],
            "ranges": [{"src": 0, **{k: p[k] for k in keys if k in p}} for p in pieces], **more}
    if cuts:
        plan["cut_words"] = [f"{c['line']}={c['text']}" for c in cuts]
    Path(path).write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def cmd_frames(a):
    lines = load_lines(a)
    parts = parse_parts(a.lines, lines)
    spans = [(lines[x]["start"], lines[y]["end"]) for x, y in parts]
    total = sum(y - x for x, y in spans)
    for k in range(LOOK_FRAMES):
        pos = (k + 0.5) * total / LOOK_FRAMES
        for x, y in spans:
            if pos <= y - x:
                t = x + pos
                break
            pos -= y - x
        at = [ln for ln in lines if ln["start"] <= t + 1e-6] or lines[:1]
        print(f"{t:.3f}\t{at[-1]['id']} {clock(t)}")


# --- the project --------------------------------------------------------------------------------------------

def part_notes(lines, parts, pieces, used):
    """{time in the clip: note} where each part after the first starts, with what it skips of the recording."""
    notes, t = {}, 0.0
    for p, (x, y) in zip(pieces, used):
        n = p["part"]
        if n and n not in [k for k, _ in notes.values()]:
            prev_end, start = lines[parts[n - 1][1]]["end"], lines[parts[n][0]]["start"]
            said = lines[parts[n - 1][1] + 1]["text"].split()
            first = " ".join(said[:8]) + ("..." if len(said) > 8 else "")
            notes[t] = (n, f"Note: Part {n + 1} of {len(parts)} starts here. It skips {clock(prev_end)}-{clock(start)} "
                           f'of the recording ({round(start - prev_end)} s), which starts "{first}".')
        t += y - x
    return notes


def script_md(hook, cut_lines, used, recording, marks=None, cuts=None, parts=1):
    first, rest = cut_lines[0], cut_lines[1:]
    split = max(1, round(rest[0]["start"] if rest else first["end"]))
    end = max(split + 1, round(cut_lines[-1]["end"]))
    out = [f"# {hook}", "", f"## Hook (0:00-{clock(split)})", first["text"], f"On-screen: {hook}", ""]
    marks = sorted((marks or {}).items())
    if rest:
        out += [f"## Clip ({clock(split)}-{clock(end)})"]
        for x in rest:
            while marks and x["start"] >= marks[0][0] - 0.05:
                out += [marks.pop(0)[1][1], ""]
            out += [x["text"], ""]
    out += [m[1][1] for m in marks]
    joined = f" Joined from {parts} parts of the recording." if parts > 1 else ""
    if cuts:
        out += ["Note: Words cut from inside a line: " + ", ".join(f'"{c["text"]}" ({c["line"]}) at {clock(c["clip_at"])}' for c in cuts)
                + ". Listen there in the preview. If it sounds wrong, ask for the cut to be undone."]
    out += [f"Note: These are your own words from {recording}, {times(used)}.{joined}",
            "Note: Changing them here doesn't change the video. To start or stop somewhere else, or to skip a part, ask for it with Request changes.",
            "Note: You can change the On-screen line here."]
    return "\n".join(out) + "\n"


def put_away(proj):
    """Move everything made from the old lines into work/old/, so nothing old can be approved or used by mistake."""
    base = proj / "work/old" / time.strftime("%Y%m%d-%H%M%S")
    old, n = base, 1
    while old.exists():
        n += 1
        old = base.with_name(f"{base.name}-{n}")
    old.mkdir(parents=True)
    items = [f for f in (proj / "work").iterdir() if f.name != "old"] + list((proj / "captions").glob("*"))
    items += [proj / n for n in ("exports/preview.mp4", "qa.md", "takes.md", "script.md", "script.original.md")]
    for f in items:
        if f.exists():
            to = old / f.relative_to(proj)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(to))


def cmd_finish(a):
    lines, parts, pieces, cuts, source, proj, action = look(a)
    cut = Path(a.cut_dir)
    if action != "refresh":
        check_length(float(a.seconds), a.long_ok)
    words = json.loads((cut / "source.json").read_text(encoding="utf-8"))["words"]
    edges = [r.split("\t") for r in (cut / "source.edges.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    used = list(zip([float(r[3]) for r in edges if r[1] == "start"], [float(r[3]) for r in edges if r[1] == "end"]))
    if not words:
        raise ClipError("There are no words in this cut. Choose other lines.")
    planned = tokens(" ".join("".join(p["said"]) for p in pieces))
    got = tokens(" ".join(x["text"] for x in split_lines(words)))
    if action == "replace":
        put_away(proj)
    for d in ("work", "captions"):
        (proj / d).mkdir(parents=True, exist_ok=True)
    script = proj / "script.md"
    for c in cuts:            # where each cut is in the clip: after the pieces that end before it
        c["clip_at"] = sum(y - x for p, (x, y) in zip(pieces, used) if p["b"] <= c["at"] + 1e-3)
    if script.is_file():      # refresh: the creator's script stays
        keep = read_plan(proj / PLAN)
        mark = keep[2].get("script_sha256", "") if keep else ""
        text = None
    else:
        text = script_md(check_hook(a.hook), split_lines(words), used, Path(source).name,
                         part_notes(lines, parts, pieces, used), cuts, len(parts))
        mark = hashlib.sha256(text.encode("utf-8")).hexdigest()
    # The plan first and the script last: the script card appears only when everything else is there, and a run that
    # was interrupted can simply be repeated.
    write_plan(proj / PLAN, source, pieces, cuts, base=proj, script_sha256=mark)
    for name, to in (("source.json", "captions/source.json"), ("source.srt", "captions/source.srt"),
                     ("frame.png", "work/frame.png"), ("source.mp4", "work/source.mp4")):
        if (cut / name).is_file():
            shutil.move(str(cut / name), str(proj / to))
    if text is not None:
        tmp = script.with_suffix(".md.part")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, script)
    print(f"Clip: {a.name}, {float(a.seconds):.1f} s, from {times(used)} of {Path(source).name}.")
    if got != planned:
        print("The words at an edge are not exactly the lines you chose. The script card shows what is really in the clip. "
              f"It starts \"{' '.join(got[:4])}\" and ends \"{' '.join(got[-4:])}\".")


def main():
    ap = argparse.ArgumentParser(prog="pick-clips")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lines")
    for n in ("source", "words", "ffmpeg", "out-json", "out-txt"):
        p.add_argument(f"--{n}", required=True)
    for cmd in ("plan", "finish"):
        p = sub.add_parser(cmd)
        for n in ("lines-json", "source", "projects", "name", "lines"):
            p.add_argument(f"--{n}", required=True)
        p.add_argument("--hook", default="")
        p.add_argument("--cut-words", action="append", default=[])
        for n in ("long-ok", "shared-ok", "replace", "edited-ok"):
            p.add_argument(f"--{n}", action="store_true")
        if cmd == "plan":
            p.add_argument("--plan-out", required=True)
        else:
            p.add_argument("--cut-dir", required=True)
            p.add_argument("--seconds", required=True)
    p = sub.add_parser("frames")
    for n in ("lines-json", "source", "lines"):
        p.add_argument(f"--{n}", required=True)
    a = ap.parse_args()
    try:
        {"lines": cmd_lines, "plan": cmd_plan, "finish": cmd_finish, "frames": cmd_frames}[a.cmd](a)
    except ClipError as e:
        print(f"clips: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
