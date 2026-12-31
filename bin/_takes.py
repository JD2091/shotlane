"""Take finder for bin/find-takes (6e step 6). Standard library, plus numpy and mlx-whisper (already in the venv).

  _takes.py find --source V --script S --words W --model M --ffmpeg FF [--glossary G] --out takes.json
                                    list every take of each script sentence, and suggest one
  _takes.py pick --takes J --source V --script S --pick suggested|IDS [--leave-out IDS] [--unfinished-ok] --plan-out P --md-out M
                                    write the edit plan (docs/dev/edit-plan.md) for the chosen takes, and the
                                    list for the creator (takes.md), which the Studio shows on the cut card

Two listenings are compared. The transcript of the whole recording decides whether a take is complete, because the
speech tool finishes sentences that were never finished when it hears a short part alone (Decision 80). The second
listening, part by part, shows restarts that the first one hid. Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import difflib
import functools
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
from _cutplan import HOP, Sound, idx, rel  # noqa: E402
from _sl import apply_glossary, load_glossary  # noqa: E402
from studio.teleprompter import parse_beats  # noqa: E402  (the same spoken lines the teleprompter shows)

# [T] = starting points, tried on clip 5 only.
PART_GAP = 35       # a pause of 350 ms or more splits the recording into parts [T]
PART_PAD = 15       # 150 ms of quiet kept around each part
PART_LOUD = 10      # a part needs 100 ms as loud as speech; on less, the speech tool makes words up [T]
LONG_PAUSE = 4.0    # a take never runs across a pause longer than this [T]
MIN_MATCH = 3       # words in common before something counts as a take of a sentence
NO_START = 0.4      # without the first words, 2 of 5 words must match [T]
NEAR = 0.75         # "file" counts as "files", "delete" as "deletes"
MISSES = 0.2        # a complete take may differ from the script in 1 of 5 words
FIRST_SOUND = 12    # under 120 ms of sound under the first word: it may never have been said [T]
ONE_BREATH = 0.3    # sentences closer than this stay together in one range


class TakesError(Exception):
    pass


# --- text ---------------------------------------------------------------------------------------------------

ONE_BY_ONE = "\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff"   # Japanese and Chinese have no spaces: compare by character


def tokens(text):
    """Words in lower case without accents or punctuation. Vowel signs (Hindi and others) are part of a word."""
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", text.casefold()))
    text = unicodedata.normalize("NFC", text).replace("'", "").replace("\u2019", "")
    chars = "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text)
    return re.sub(f"([{ONE_BY_ONE}])", r" \1 ", chars).split()


def sentences(script):
    """The spoken sentences, with the beat each belongs to. A very short one ("Really.") joins its neighbour."""
    # A new line starts a new sentence, unless it goes on in lower case (a wrapped line).
    md = re.sub(r"(?m)(?<=\S)[ \t]*$(?=\n[ \t]*(?:[-*][ \t]+)?[^\s#a-z])", " \ue000", script)
    out = []
    for beat in parse_beats(md):
        found = []
        for para in beat["paragraphs"]:
            for s in re.split(r"\ue000|(?<=[.!?\u0964\u2026])\s+|(?<=[\u3002\uff01\uff1f])", para):
                s = s.strip()
                if not tokens(s):
                    continue
                if found and min(len(tokens(s)), len(tokens(found[-1]))) < MIN_MATCH:
                    found[-1] += " " + s
                else:
                    found.append(s)
        title = re.sub(r"\s*\(.*\)\s*$", "", beat["title"].replace("\ue000", "")).strip()
        out += [{"id": "", "beat": title, "text": s} for s in found]
    for i, s in enumerate(out, 1):
        s["id"] = f"s{i}"
    return out


@functools.lru_cache(maxsize=None)
def same(a, b):
    """1 = same word, 0.75 = nearly (another ending), 0 = different."""
    if a == b:
        return 1.0
    if min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= NEAR:
        return 0.75
    return 0.0


# --- matching -----------------------------------------------------------------------------------------------

def stream(words):
    return [{"t": t, "word": w["word"].strip(), "a": float(w["start"]), "b": float(w["end"])}
            for w in words for t in tokens(w["word"])]


def best_match(sent, st, lo, hi):
    """The stretch of speech st[lo:hi] most like the sentence, as pairs (sentence word, spoken word)."""
    n, m = len(sent), hi - lo
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    top, at = 0.0, None
    for i in range(1, n + 1):
        row, up = score[i], score[i - 1]
        for j in range(1, m + 1):
            k = same(sent[i - 1], st[lo + j - 1]["t"])
            row[j] = max(0.0, up[j - 1] + (2 * k if k else -1), up[j] - 1, row[j - 1] - 1)
            if row[j] > top:
                top, at = row[j], (i, j)
    pairs = []
    while at and score[at[0]][at[1]] > 0:
        i, j = at
        k = same(sent[i - 1], st[lo + j - 1]["t"])
        if score[i][j] == score[i - 1][j - 1] + (2 * k if k else -1):
            if k:
                pairs.append((i - 1, lo + j - 1))
            at = (i - 1, j - 1)
        elif score[i][j] == score[i][j - 1] - 1:
            at = (i, j - 1)
        else:
            at = (i - 1, j)
    return top, pairs[::-1]


def attempts(sent, st, lo, hi):
    """Every separate attempt at the sentence in st[lo:hi], in the order spoken."""
    need = min(MIN_MATCH, len(sent))
    if hi - lo < need:
        return []
    top, pairs = best_match(sent, st, lo, hi)
    # An attempt that stops early still has the start of the sentence. Without it, a few common words aren't enough.
    if len(pairs) < need or top < need + 1 or (pairs[0][0] > 1 and len(pairs) < NO_START * len(sent)):
        return []
    return attempts(sent, st, lo, pairs[0][1]) + [pairs] + attempts(sent, st, pairs[-1][1] + 1, hi)


def blocks(st):
    start = 0
    for i in range(1, len(st) + 1):
        if i == len(st) or st[i]["a"] - st[i - 1]["b"] > LONG_PAUSE:
            yield start, i
            start = i


def misheard(st, j, step, mine):
    """The one to three words right before (step -1) or after (+1) a take, up to a pause or another take: a name the
    speech tool spelled another way. Longer runs are other speech. Returns the index of the outermost word, or None."""
    n, i = 0, j
    while 0 <= i + step < len(st) and i + step not in mine:
        gap = st[i]["a"] - st[i + step]["b"] if step < 0 else st[i + step]["a"] - st[i]["b"]
        if gap >= PART_GAP * HOP:
            break
        i, n = i + step, n + 1
        if n > 3:
            return None
    return i if n else None


def describe(sent, st, pairs, mine):
    """One attempt: where it is, whether it is complete, and what is odd about it. mine: words of all attempts."""
    said = {i for i, _ in pairs}
    first, last = pairs[0][1], pairs[-1][1]
    used = {j for _, j in pairs}
    extra = [j for j in range(first, last + 1) if j not in used]
    again = [st[j]["t"] for j in extra
             if any(first <= q <= last and st[q]["t"] == st[j]["t"] for d in range(1, 5) for q in (j - d, j + d))]
    miss = [w for i, w in enumerate(sent) if i not in said]
    notes, end = [], len(sent) - 1
    if end not in said:
        notes.append("stops before the end: '%s' not heard" % " ".join(sent[max(said) + 1:]))
    elif len(miss) > max(1, MISSES * len(sent)) or min(said) > 1:
        notes.append("words missing or different: %s" % ", ".join(miss[:6]))
    complete = not notes
    if complete and miss:
        notes.append("not heard as written: %s" % ", ".join(miss))
    if again:
        notes.append("repeated: %s" % ", ".join(dict.fromkeys(again)))
    other = [st[j]["t"] for j in extra if st[j]["t"] not in again]
    if other:
        notes.append("extra: %s" % ", ".join(other[:6]))
    if min(said) == 1:
        k = misheard(st, first, -1, mine)
        if k is not None:
            notes.append("starts with '%s' where the script says '%s'" % (heard(st, k, first - 1), sent[0]))
            first = k
    if max(said) == end - 1:
        k = misheard(st, last, 1, mine)
        if k is not None:
            notes.append("ends with '%s' where the script says '%s'" % (heard(st, last + 1, k), sent[-1]))
            last = k
    return {"a": st[first]["a"], "b": st[last]["b"], "complete": complete, "matched": len(pairs),
            "repeat": bool(again), "doubt": complete and 0 not in said, "notes": notes,
            "heard": heard(st, first, last)}


def heard(st, first, last):
    out, seen = [], None
    for j in range(first, last + 1):
        key = (st[j]["a"], st[j]["word"])      # one written word can give several tokens
        if key != seen:
            out.append(st[j]["word"])
        seen = key
    return " ".join(out)


def overlap(p, q):
    """How much of the shorter one the two share, 0 to 1."""
    shared = min(p["b"], q["b"]) - max(p["a"], q["a"])
    return shared / max(0.01, min(p["b"] - p["a"], q["b"] - q["a"]))


def combine(full, parts, any_parts):
    """Takes from the whole-recording transcript, corrected by what the second listening heard."""
    out = []
    for f in full:
        near = [p for p in parts if overlap(f, p) > 0.3]
        done = [p for p in near if p["complete"]]
        if f["complete"] and len(near) > 1 and done:
            keep = done[-1]
            for p in near:
                if p is keep:
                    p["notes"].append("a restart just before it")
                elif p["complete"]:
                    p["complete"] = False
                    p["notes"].append("only the second listening heard this one")
                out.append(p)
            continue
        if f["complete"] and any_parts and not done:
            f["doubt"] = True
            f["notes"].append("the second listening didn't hear all of it")
        elif not f["complete"] and done:
            f["notes"].append("the second listening heard a whole sentence, which can be made up")
        f["repeat"] = f["repeat"] or any(p["repeat"] for p in near)
        out.append(f)
    for p in parts:
        if not any(overlap(f, p) > 0.3 for f in full):
            p["complete"] = p["doubt"] = False
            p["notes"].append("only the second listening heard this, so it is probably unfinished")
            out.append(p)
    return sorted(out, key=lambda t: t["a"])


def letters(i):
    return (letters(i // 26 - 1) if i >= 26 else "") + chr(97 + i % 26)


def find(script, full_words, part_words, sound=None):
    """Compare a script with the two listenings. Returns the content of takes.json (without the file facts)."""
    sents = sentences(script)
    if not sents:
        raise TakesError("I found no spoken sentences in this script.")
    fs, ps = stream(full_words), stream(part_words)
    tried = [[[p for lo, hi in blocks(st) for p in attempts(tokens(s["text"]), st, lo, hi)] for s in sents] for st in (fs, ps)]
    mine = [{j for found in t for p in found for j in range(p[0][1], p[-1][1] + 1)} for t in tried]
    for i, s in enumerate(sents):
        sent = tokens(s["text"])
        both = [[describe(sent, st, p, m) for p in t[i]] for st, t, m in zip((fs, ps), tried, mine)]
        s["takes"] = combine(both[0], both[1], bool(ps))
        for t in s["takes"]:
            if sound and t["complete"]:
                end = next((w["b"] for st in (fs, ps) for w in st if w["a"] == t["a"]), t["a"])
                if sum(not sound.q(i) for i in range(idx(t["a"]), idx(end) + 1)) < FIRST_SOUND:
                    t["doubt"] = True
                    t["notes"].append("hardly any sound under the first word, so it may be missing")

    # The same words can look a little like two sentences: they belong to the one they match best.
    every = [(s, t) for s in sents for t in s["takes"]]
    for s in sents:
        s["takes"] = [t for t in s["takes"]
                      if not any(o is not s and u["matched"] > t["matched"] and overlap(t, u) > 0.5 for o, u in every)]

    chosen = []
    for s in sents:
        for i, t in enumerate(s["takes"]):
            t["id"] = f"{s['id']}-{letters(i)}"
        free = [t for t in s["takes"] if t["complete"] and not any(overlap(t, c) > 0.05 for c in chosen)]
        best = max(free, key=lambda t: (not t["doubt"] and not t["repeat"], t["a"]), default=None)
        s["suggested"] = best["id"] if best else None
        chosen += [best] if best else []

    loose, run = [], []
    taken = [t for s in sents for t in s["takes"]]
    for i, w in enumerate(fs + [None]):
        if run and (w is None or w["a"] - fs[run[-1]]["b"] > 1.5 or i - run[-1] > 1):
            if len(run) > 1:
                loose.append({"a": fs[run[0]]["a"], "b": fs[run[-1]]["b"], "text": heard(fs, run[0], run[-1])})
            run = []
        if w and not any(t["a"] <= (w["a"] + w["b"]) / 2 <= t["b"] for t in taken):
            run.append(i)
    for t in taken:
        t["note"] = "; ".join(dict.fromkeys(t.pop("notes")))
        t.pop("matched")
    return {"version": 1, "sentences": sents, "missing": [s["id"] for s in sents if not s["takes"]], "unmatched": loose}


def choose(found, ids, leave_out, unfinished_ok=False):
    """Ranges for the edit plan, in script order, and the sentences that have no take in it."""
    sents = {s["id"]: s for s in found["sentences"]}
    takes = {t["id"]: (s["id"], t) for s in found["sentences"] for t in s["takes"]}
    for x in leave_out:
        if x not in sents:
            raise TakesError(f"There is no sentence {x} in the list.")
    want = {}
    for x in ids:
        if x not in takes:
            raise TakesError(f"There is no take {x} in the list.")
        sid, t = takes[x]
        if sid in want:
            raise TakesError(f"{want[sid]['id']} and {x} are takes of the same sentence. Choose one.")
        if sid in leave_out:
            raise TakesError(f"{sid} is both chosen and left out.")
        if not t["complete"] and not unfinished_ok:
            raise TakesError(f"{x} is not a complete take ({t['note']}). Choose another one, or record the sentence again.")
        want[sid] = t
    ranges, gone, last = [], [], None
    for sid, s in sents.items():
        if sid in leave_out:
            continue
        t = want.get(sid) or next((t for t in s["takes"] if t["id"] == s["suggested"]), None)
        if not t:
            gone.append(sid)
            continue
        if last and 0 <= t["a"] - last["b"] < ONE_BREATH:      # said in one breath: no cut in between
            last.update(b=t["b"], sentence=f"{last['sentence']}+{sid}", take=f"{last['take']}+{t['id']}")
        else:
            last = {"src": 0, "a": t["a"], "b": t["b"], "sentence": sid, "take": t["id"]}
            ranges.append(last)
        if t["note"]:
            last["reason"] = "; ".join(filter(None, [last.get("reason"), t["note"]]))
    if not ranges:
        raise TakesError("No sentence has a complete take, so there is nothing to put in the cut.")
    order = sorted(ranges, key=lambda r: r["a"])
    for p, q in zip(order, order[1:]):
        if q["a"] < p["b"] - 1e-6:
            raise TakesError(f"{p['take']} and {q['take']} use the same part of the recording. Choose another take for one of them.")
    return ranges, gone


# --- the recording ------------------------------------------------------------------------------------------

def listen_in_parts(ffmpeg, src, sound, model, language, fixes):
    """Transcribe each part between pauses on its own. No glossary hint here: on short parts the speech tool
    repeats the hint or drops the first word. Glossary spellings are put in afterwards."""
    import numpy as np
    import mlx_whisper

    raw = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-i", str(src), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    parts, start, end = [], None, 0
    for i in range(sound.n + 1):
        if i < sound.n and not sound.q(i):
            start, end = (i if start is None else start), i + 1
        elif start is not None and (i == sound.n or i - end + 1 >= PART_GAP):
            parts.append((start, end))
            start = None
    words, hop = [], int(16000 * HOP)
    for s, e in parts:
        if sum(sound.loud[s:e]) < PART_LOUD:
            continue
        a, b = max(0, s - PART_PAD), min(sound.n, e + PART_PAD)
        kw = {"language": language} if language else {}
        res = mlx_whisper.transcribe(x[a * hop:b * hop], path_or_hf_repo=model, word_timestamps=True,
                                     condition_on_previous_text=False, **kw)
        words += [{"word": w["word"], "start": a * HOP + float(w["start"]), "end": a * HOP + float(w["end"])}
                  for seg in res.get("segments", []) for w in seg.get("words", [])]
    return apply_glossary(words, fixes)[0]


def facts(source, script):
    st = Path(source).stat()
    return {"size": st.st_size, "mtime": st.st_mtime_ns}, hashlib.sha256(Path(script).read_bytes()).hexdigest()


def clock(t):
    return "%d:%04.1f" % (t // 60, t % 60)


def table(found):
    """The list for Claude and the creator: sentences that need attention first, then the rest in script order."""
    lines = []

    def show(s):
        lines.append(f"{s['id']} ({s['beat']}) {s['text']}")
        for t in s["takes"]:
            mark = ">" if t["id"] == s["suggested"] else " "
            state = ("complete, doubtful" if t["doubt"] else "complete") if t["complete"] else "UNFINISHED"
            lines.append(f"  {mark} {t['id']}  {clock(t['a'])}-{clock(t['b'])}  {state}" + (f"  ({t['note']})" if t["note"] else ""))
            if t["note"]:
                lines.append(f"        heard: {t['heard']}")
        if not s["takes"]:
            lines.append("    never heard in this recording")

    def unsure(s):
        t = next((t for t in s["takes"] if t["id"] == s["suggested"]), None)
        return t and (t["doubt"] or t["repeat"])

    none = [s for s in found["sentences"] if not s["suggested"]]
    check = [s for s in found["sentences"] if unsure(s)]
    rest = [s for s in found["sentences"] if s["suggested"] and s not in check]
    for title, group in (("NO COMPLETE TAKE of these sentences. Record them again, or leave them out:", none),
                         ("Please check these, the suggested take is doubtful:", check),
                         ("Takes found (> = suggested):", rest)):
        if group:
            lines += ["", title]
            for s in group:
                show(s)
    if found["unmatched"]:
        lines += ["", "Speech that isn't in the script (left out of the cut):"]
        lines += [f"    {clock(u['a'])}-{clock(u['b'])}  {u['text']}" for u in found["unmatched"]]
    return "\n".join(lines)


def cmd_find(a):
    script = Path(a.script).read_text(encoding="utf-8")
    src = json.loads(Path(a.words).read_text(encoding="utf-8"))
    if not sentences(script):
        raise TakesError("I found no spoken sentences in this script.")
    sound = Sound(a.ffmpeg, a.source)
    if sound.silent or not src.get("words"):
        raise TakesError("I heard no speech in this recording.")
    _, fixes = load_glossary(a.glossary)
    parts = listen_in_parts(a.ffmpeg, a.source, sound, a.model, src.get("language"), fixes)
    # The glossary may have grown since the recording was transcribed.
    found = find(script, apply_glossary(src["words"], fixes)[0], parts, sound)
    base = Path(a.out).resolve().parent
    found["source"], found["words"] = rel(a.source, base), rel(a.words, base)
    found["source_file"], found["script_sha256"] = facts(a.source, a.script)
    Path(a.out).write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(table(found))
    print(f"\nList saved: {a.out}")


def takes_md(found, picks, leave_out, source, plan_ref, plan_sha):
    """takes.md: which take is in the cut for each sentence and why, for the creator. What needs a look comes first.
    Its last line ties it to the plan, so the Studio can tell when it is old and hide that line."""
    def times(t):
        return f"{clock(t['a'])} to {clock(t['b'])}"

    def letter(t):
        return t["id"].split("-")[1].upper()

    def state(t):
        return ("complete" if t["complete"] else "unfinished") + (f" ({t['note']})" if t["note"] else "")

    check, gone, rest = [], [], []
    for s in found["sentences"]:
        best = next((t for t in s["takes"] if t["id"] == s["suggested"]), None)
        used = None if s["id"] in leave_out else next((t for t in s["takes"] if t["id"] in picks), best)
        lines = [f"Sentence {s['id'][1:]}: \"{s['text']}\""]
        others = [t for t in s["takes"] if t is not used]
        if used:
            swapped = used is not best
            if swapped:
                why = f"picked instead of the suggested take {letter(best)}" if best else "picked, no complete take was found"
            elif sum(t["complete"] for t in s["takes"]) == 1:
                why = "the only complete take"
            elif used["doubt"] or used["repeat"]:
                why = "the best complete take"
            else:
                why = "the last complete take without a repeated or doubtful word"
            if not used["complete"]:
                why += "; it is unfinished"
            lines += [f"  Used: take {letter(used)}, {times(used)}", "  Why: " + "; ".join(filter(None, [why, used["note"]]))]
            (check if swapped or used["doubt"] or used["repeat"] or not used["complete"] else rest).append(lines)
        else:
            lines.append("  Left out on purpose." if s["id"] in leave_out else
                         "  No complete take was found." if s["takes"] else "  Never heard in this recording.")
            gone.append(lines)
        for i, t in enumerate(others):
            label = "Other takes: " if used else "Takes: "
            lines.append("  " + (label if i == 0 else " " * len(label)) + f"{letter(t)}, {times(t)}, {state(t)}")
    out = [f"The times are in your recording, {source}, not in the finished video.",
           "To use another take, choose \"Request changes\" and write, for example: sentence 2, take B."]
    for title, group in (("PLEASE CHECK", check), ("NOT IN THE CUT", gone), ("THE REST", rest)):
        if group:
            out += ["", title]
            for lines in group:
                out += ["", *lines]
    if found["unmatched"]:
        out += ["", "NOT IN THE SCRIPT", "", "You also said this. It is left out of the cut."]
        out += [f"  {times(u)}: {u['text']}" for u in found["unmatched"]]
    out += ["", f"<!-- plan: {plan_ref} sha256:{plan_sha} -->"]
    return "\n".join(out) + "\n"


def undone(old_plan, takes_file, ranges, named):
    """Earlier choices this pick drops: --pick puts every sentence it doesn't name back to the suggested take."""
    try:
        if old_plan.stat().st_mtime_ns < takes_file.stat().st_mtime_ns:      # made from an older list of takes
            return []
        old = json.loads(old_plan.read_text(encoding="utf-8"))["ranges"]
        was, now = ({t.split("-")[0]: t for r in rs for t in r["take"].split("+")} for rs in (old, ranges))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):       # no plan yet, or not one of ours
        return []
    return [f"{sid} (was {was.get(sid, 'left out')}, now {t})" for sid, t in now.items() if sid not in named and was.get(sid) != t]


def ids(text):
    return [x.strip().lower() for x in text.split(",") if x.strip()]


def cmd_pick(a):
    try:
        found = json.loads(Path(a.takes).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise TakesError("The list of takes is damaged. Run find-takes again without --pick.")
    size, digest = facts(a.source, a.script)
    base = Path(a.takes).resolve().parent
    if (base / found["source"]).resolve() != Path(a.source).resolve() or found["source_file"] != size:
        raise TakesError("The list of takes was made from another recording. Run find-takes again without --pick.")
    if found["script_sha256"] != digest:
        raise TakesError("The script changed since the list of takes was made. Run find-takes again without --pick.")
    picks = [x for x in ids(a.pick) if x != "suggested"]
    leave = ids(a.leave_out)
    ranges, gone = choose(found, picks, leave, a.unfinished_ok)
    out = Path(a.plan_out).resolve().parent
    back = undone(Path(a.plan_out), Path(a.takes), ranges, {x.split("-")[0] for x in picks})
    plan = {"version": 1, "sources": [rel(a.source, out)], "words": rel(base / found["words"], out), "ranges": ranges}
    Path(a.plan_out).write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = Path(a.md_out)
    here, shown = md.resolve().parent, rel(a.source, md.resolve().parent)
    sha = hashlib.sha256(Path(a.plan_out).read_bytes()).hexdigest()
    text = takes_md(found, picks, leave, Path(shown).name if shown.startswith("..") else shown, rel(a.plan_out, here), sha)
    # The same choices leave the file alone, so the Studio keeps the approval and the card.
    if not md.is_file() or md.read_text(encoding="utf-8") != text:
        md.write_text(text, encoding="utf-8")
    print("Takes in the cut: " + ", ".join(r["take"].replace("+", ", ") for r in ranges))
    text = {s["id"]: s["text"] for s in found["sentences"]}
    for x in gone:
        print(f"NOT in the cut, because it has no complete take: {x} \"{text[x]}\"")
    if back:
        print("UNDONE, because this run didn't name them: " + ", ".join(back))
        print("To keep those choices, run it again and name every change, old and new, in --pick and --leave-out.")
    print(f"Plan saved: {a.plan_out}")
    print(f"List for the cut card saved: {a.md_out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    for x in ("source", "script", "words", "model", "ffmpeg", "out"):
        f.add_argument(f"--{x}", required=True)
    f.add_argument("--glossary", default="")
    p = sub.add_parser("pick")
    for x in ("takes", "source", "script", "pick", "plan-out", "md-out"):
        p.add_argument(f"--{x}", required=True)
    p.add_argument("--leave-out", default="")
    p.add_argument("--unfinished-ok", action="store_true")
    a = ap.parse_args()
    try:
        {"find": cmd_find, "pick": cmd_pick}[a.cmd](a)
    except TakesError as e:
        print(("takes: " if a.cmd == "find" else "") + str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
