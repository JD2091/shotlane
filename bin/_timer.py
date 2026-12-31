"""Script timer for bin/script-timer (R1). Counts and compares only: it never judges how good a script is.

  _timer.py check SCRIPT [--speed N] [--avoid FILE]
                                    seconds per beat, and what to look at. Exit code 3 = blanks left to fill in
  _timer.py measure WORDS.json      speaking speed from the word timings that transcribe writes

A "word" is whatever is written between spaces. Japanese and Chinese have none, so two characters count as one
word. Thai, Lao, Khmer and Burmese have none either, so four letters count as one word, which is rougher.
Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _takes import ONE_BY_ONE, sentences, tokens  # noqa: E402  (the same words and sentences find-takes uses)

# [T] = starting points, not measured on many creators.
DEFAULT_SPEED = 150       # words a minute [T]
SPEED_RANGE = (60, 300)   # anything outside this is a typing mistake
HOOK_MAX = 5.0            # seconds for a hook [T]
HOOK_MAX_LONG = 10.0      # the same, for a video longer than LONG_VIDEO [T]
LONG_VIDEO = 90.0
HOOK_SLACK = 1.1          # the time is an estimate, so a hook just over the limit is fine [T]
LINE_MAX = 8.0            # one sentence longer than this is hard to say and to follow [T]
OVER = (1.2, 1.0)         # a beat runs over when it takes 20% and 1 s more than its heading says [T]
PAUSE_KEPT = 0.5          # longer pauses are cut from most videos, so they don't slow the measured speed [T]
MEASURE_MIN = 40          # words needed to measure a speed

CHARACTER = re.compile(f"[{ONE_BY_ONE}\u3005]")
NO_SPACES = re.compile("[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff]")   # Thai, Lao, Burmese, Khmer
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
GROUPED = re.compile(r"\d{1,3}(?:[.,]\d{2,3})*[.,]\d{3}")              # 45,000 or 4,50,000 or 45.000
BLANK = re.compile(r"\{\{\s*(.*?)\s*\}\}")
RANGE = re.compile(r"(\d+):(\d\d)\s*[-\u2013\u2014]\s*(\d+):(\d\d)")


class TimerError(Exception):
    pass


# --- counting -----------------------------------------------------------------------------------------------

def number_words(m):
    """Roughly how many words a number is said with: 45 = 2, 45,000 = 3, 3.5 = 3."""
    text = m.group(0)
    if GROUPED.fullmatch(text):
        whole, rest = re.sub("[.,]", "", text), []
    else:
        whole, *rest = re.split("[.,]", text)
    n, parts = int(whole), []
    while n:
        n, part = divmod(n, 1000)
        parts.append(part)
    words = sum(sum(d != "0" for d in str(p)) + (p >= 100) + (i > 0) for i, p in enumerate(parts) if p)
    return " " + "n " * (max(1, words) + sum(1 + len(r) for r in rest))


def count(text):
    """How many words this takes to say. Numbers and signs like % and $ count as the words they stand for."""
    text = BLANK.sub(" n n ", text)
    text = NUMBER.sub(number_words, text)
    text = "".join(" n " if c == "%" or unicodedata.category(c) == "Sc" else c for c in text)
    total = 0.0
    for t in tokens(text):
        if CHARACTER.fullmatch(t):
            total += 0.5
        elif NO_SPACES.search(t):
            total += max(1.0, sum(unicodedata.category(c)[0] == "L" for c in t) / 4)
        else:
            total += 1
    return total


def says(text, phrase):
    """Whether the text has these exact words. Languages without spaces: these exact characters."""
    want, have = tokens(phrase), tokens(text)
    if not want:
        return False
    if NO_SPACES.search(phrase):
        return "".join(want) in "".join(have)
    return any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1))


# --- checking -----------------------------------------------------------------------------------------------

def check(script, speed, avoid=()):
    plain = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), script, flags=re.S)
    beats, flags = [], []
    end = 0
    for chunk in re.split(r"(?m)^(?=[ \t]*## )", plain):   # one beat at a time, so two beats may share a name
        found = sentences(chunk)
        head = re.match(r"\s*## .*", chunk)
        times = RANGE.search(head.group(0)) if head else None
        planned = None
        if times:
            a, b, c, d = map(int, times.groups())
            planned, end = c * 60 + d - a * 60 - b, max(end, c * 60 + d)
        if found:
            lines = [{"text": s["text"], "seconds": count(s["text"]) * 60 / speed} for s in found]
            beats.append({"beat": found[0]["beat"], "planned": planned, "lines": lines,
                          "words": sum(count(s["text"]) for s in found), "seconds": sum(x["seconds"] for x in lines)})
    if not beats:
        raise TimerError("This script has nothing to say aloud yet.")
    total = sum(b["seconds"] for b in beats)
    hook_max = HOOK_MAX_LONG if max(end, total) > LONG_VIDEO else HOOK_MAX
    for i, b in enumerate(beats):
        if i == 0 and b["seconds"] > hook_max * HOOK_SLACK:
            flags.append({"kind": "long hook", "beat": b["beat"], "seconds": b["seconds"], "max": hook_max})
        elif b["planned"] is not None and b["seconds"] > b["planned"] * OVER[0] and b["seconds"] > b["planned"] + OVER[1]:
            flags.append({"kind": "runs over", "beat": b["beat"], "seconds": b["seconds"], "max": b["planned"]})
        flags += [{"kind": "long line", "beat": b["beat"], "seconds": x["seconds"], "text": x["text"]}
                  for x in b["lines"] if x["seconds"] > LINE_MAX]
    said = [x["text"] for b in beats for x in b["lines"]]
    said += re.findall(r"(?im)^[ \t]*on-screen:(.*)$", plain)
    flags += [{"kind": "word to avoid", "word": w} for w in avoid if any(says(t, w) for t in said)]
    blanks = [{"line": n, "text": m} for n, line in enumerate(plain.splitlines(), 1) for m in BLANK.findall(line)]
    return {"beats": beats, "seconds": total, "planned": end or None, "flags": flags, "blanks": blanks,
            "rough": bool(NO_SPACES.search(" ".join(said)))}


def speed_from(text):
    """The speed to use, and where it came from: profile, default, or bad (the profile's value makes no sense)."""
    if not text.strip():
        return DEFAULT_SPEED, "default"
    try:
        n = float(text)
    except ValueError:
        return DEFAULT_SPEED, "bad"
    return (n, "profile") if SPEED_RANGE[0] <= n <= SPEED_RANGE[1] else (DEFAULT_SPEED, "bad")


def measure(words):
    """Words a minute from word timings. Pauses count up to PAUSE_KEPT, because a finished video keeps short ones."""
    n = count("".join(w["word"] for w in words))
    if n < MEASURE_MIN:
        raise TimerError(f"There are too few words in this recording to measure a speaking speed (at least {MEASURE_MIN} are needed).")
    spoken = float(words[-1]["end"]) - float(words[0]["start"])
    for a, b in zip(words, words[1:]):
        spoken -= max(0.0, float(b["start"]) - float(a["end"]) - PAUSE_KEPT)
    speed = n * 60 / spoken if spoken > 0 else 0
    if not SPEED_RANGE[0] <= speed <= SPEED_RANGE[1]:
        raise TimerError("The speaking speed I measured makes no sense, so I won't use it. Try a recording where you talk normally.")
    return speed


# --- printing -----------------------------------------------------------------------------------------------

def clock(s):
    return f"{int(s + 0.5) // 60}:{int(s + 0.5) % 60:02d}"


def cmd_check(a):
    speed, source = speed_from(a.speed)
    avoid = Path(a.avoid).read_text(encoding="utf-8").splitlines() if a.avoid else []
    r = check(Path(a.script).read_text(encoding="utf-8"), speed, avoid)
    print(f"Timed at {speed:g} words a minute " + {
        "profile": "(your speaking speed).",
        "default": "(a general default: your own speed isn't in the profile yet).",
        "bad": f"(a general default: speaking_speed in the profile should be a number from {SPEED_RANGE[0]} to {SPEED_RANGE[1]}).",
    }[source])
    print()
    for b in r["beats"]:
        planned = "" if b["planned"] is None else f"   heading says {b['planned']} s"
        print(f"  {b['beat']:<12} {b['words']:>6g} words  {b['seconds']:>6.1f} s{planned}")
    print(f"  {'Total':<12} {sum(b['words'] for b in r['beats']):>6g} words  {r['seconds']:>6.1f} s   ({clock(r['seconds'])} of talking)")
    if r["rough"]:
        print("\nThis language is written without spaces, so these times are rougher than usual.")
    if r["flags"]:
        print("\nLook at:")
    for f in r["flags"]:
        if f["kind"] == "long hook":
            print(f"  - The hook takes about {f['seconds']:.1f} s. Aim for {f['max']:g} s or less.")
        elif f["kind"] == "runs over":
            print(f"  - {f['beat']} takes about {f['seconds']:.1f} s, but its heading allows {f['max']} s.")
        elif f["kind"] == "long line":
            print(f"  - One line in {f['beat']} takes about {f['seconds']:.1f} s. Split it: \"{f['text']}\"")
        else:
            print(f"  - A word the creator avoids: \"{f['word'].strip()}\"")
    if r["blanks"]:
        print("\nNOT READY. Fill these in with the creator before the script goes for approval:")
        for b in r["blanks"]:
            print(f"  - line {b['line']}: {b['text'] or '(empty blank)'}")
        return 3
    return 0


def cmd_measure(a):
    try:
        words = json.loads(Path(a.words).read_text(encoding="utf-8"))["words"]
        speed = measure(words)
    except (ValueError, KeyError, TypeError):
        raise TimerError("This isn't a word-timing file from transcribe.") from None
    print(f"Speaking speed: {speed:.0f} words a minute.")
    return 0


def main():
    ap = argparse.ArgumentParser(prog="script-timer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("script")
    p.add_argument("--speed", default="")
    p.add_argument("--avoid", help="file with one word or phrase per line")
    p = sub.add_parser("measure")
    p.add_argument("words")
    a = ap.parse_args()
    try:
        return cmd_check(a) if a.cmd == "check" else cmd_measure(a)
    except TimerError as e:
        print(f"timer: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
