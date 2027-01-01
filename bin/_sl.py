"""Small helpers used by the bin/ scripts. Run with the ShotLane venv: python -I _sl.py <command> ...

Commands:
  yaml-get FILE KEY [DEFAULT]        read a dotted key from a YAML file (lists print one item per line)
  json-get FILE KEY [DEFAULT]        same for JSON
  loudnorm-filter [PREFIX]           read FFmpeg loudnorm pass-1 output on stdin, print the pass-2 filter chain
  transcribe VIDEO OUTDIR ...        speech to .srt plus word-level .json (mlx-whisper)
  silence-plan WORDS_JSON ...        compute the segments to keep
  subs-prepare / subs-apply          translation helpers (see translate-subs)
  stage-template ...                 copy a HyperFrames template and fill in brand, text and sizes (see render-template)
  ocr IMAGE...                       read on-screen text with macOS Vision, print JSON (see critic-checks)
  loudnorm-stats                     read FFmpeg loudnorm output on stdin, print "LUFS TRUEPEAK"
  critic-text ...                    text checks for the critic (captions, banned words, safe areas)
  critic-cut EDGES REMOVED           cut points and cut-out sounds for the critic (files written by cut-plan)
  critic-face TRACK                  is the speaker's face in the picture (file written by face-track)
  critic-heard CAPTIONS HEARD        caption words that aren't in the finished sound (two word-timing files)
  teardown-stats ...                 pacing numbers for a reference video (see teardown-stats)
  analytics-stats ...                numbers for the monthly review (see analytics-stats)
  glossary-words GLOSSARY OUT        one correct spelling per line (see glossary-export)
"""
import json
import re
import sys
from pathlib import Path

DARK_LUMA = 40  # average brightness (0-255) under which faces are missed (dim test clip: 25, well-lit: 150)


def _dig(data, key):
    cur = data
    for part in key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _print_value(val, default):
    if val is None or val == "" or val == []:
        print(default, end="")
    elif isinstance(val, bool):
        print("true" if val else "false", end="")
    elif isinstance(val, list):
        print("\n".join(str(v) for v in val), end="")
    else:
        print(val, end="")


def cmd_yaml_get(args):
    import yaml

    file, key = args[0], args[1]
    default = args[2] if len(args) > 2 else ""
    data = yaml.safe_load(Path(file).read_text(encoding="utf-8")) or {}
    _print_value(_dig(data, key), default)


def cmd_json_get(args):
    file, key = args[0], args[1]
    default = args[2] if len(args) > 2 else ""
    data = json.loads(Path(file).read_text(encoding="utf-8"))
    _print_value(_dig(data, key), default)


def cmd_loudnorm_filter(args):
    prefix = args[0] if args else ""
    text = sys.stdin.read()
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.S)
    if not m:
        # Silent or unreadable audio: fall back to a single-pass filter.
        chain = "loudnorm=I=-14:TP=-1.5:LRA=11"
    else:
        s = json.loads(m.group(0))
        try:
            vals = {k: float(s[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
            if any(v != v or abs(v) == float("inf") for v in vals.values()):
                raise ValueError
            chain = (
                "loudnorm=I=-14:TP=-1.5:LRA=11:"
                f"measured_I={vals['input_i']}:measured_TP={vals['input_tp']}:"
                f"measured_LRA={vals['input_lra']}:measured_thresh={vals['input_thresh']}:"
                f"offset={vals['target_offset']}:linear=true"
            )
        except (KeyError, ValueError):
            chain = "loudnorm=I=-14:TP=-1.5:LRA=11"
    print(f"{prefix},{chain}" if prefix else chain, end="")


# --- captions -----------------------------------------------------------------


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_srt(text):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r\n", "\n")):
        lines = block.split("\n")
        if len(lines) < 3 and not (len(lines) >= 2 and "-->" in lines[0]):
            continue
        if "-->" in lines[0]:
            idx, tline, body = len(cues) + 1, lines[0], lines[1:]
        else:
            idx, tline, body = lines[0].strip(), lines[1], lines[2:]
        m = re.match(r"\s*(\S+)\s*-->\s*(\S+)", tline)
        if not m:
            continue
        cues.append({"index": int(idx) if str(idx).isdigit() else len(cues) + 1,
                     "start": m.group(1), "end": m.group(2), "text": "\n".join(body).strip()})
    return cues


def write_srt(cues, path):
    out = []
    for i, c in enumerate(cues, 1):
        out.append(f"{i}\n{c['start']} --> {c['end']}\n{c['text']}\n")
    Path(path).write_text("\n".join(out), encoding="utf-8")


def load_glossary(path):
    """Lines are either `Term` or `wrong => Right`. Blank lines and # comments are ignored."""
    terms, fixes = [], {}
    if not path or not Path(path).is_file():
        return terms, fixes
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=>" in line:
            wrong, right = (p.strip() for p in line.split("=>", 1))
            if wrong and right:
                fixes[_squash(wrong)] = right
                terms.append(right)
        else:
            terms.append(line)
            fixes[_squash(line)] = line
    return terms, fixes


def cmd_glossary_words(args):
    """glossary-words GLOSSARY OUT: write each correct spelling once, in file order, one per line."""
    glossary, out = args
    terms, _ = load_glossary(glossary)
    seen, words = set(), []
    for t in terms:
        t = t.strip()
        if t and t not in seen:
            seen.add(t)
            words.append(t)
    Path(out).write_text("".join(w + "\n" for w in words), encoding="utf-8")
    print(len(words))


def _squash(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def apply_glossary(words, fixes):
    """words: list of {word,start,end}. Merge up to 4 neighbouring words when together they
    spell a glossary term (for example 'hyper frames' -> 'HyperFrames'). Keeps punctuation."""
    if not fixes:
        return words, 0
    out, i, changed = [], 0, 0
    while i < len(words):
        matched = False
        for span in (4, 3, 2, 1):
            if i + span > len(words):
                continue
            chunk = words[i:i + span]
            joined = "".join(w["word"] for w in chunk)
            core = _squash(joined)
            if core and core in fixes:
                lead = re.match(r"^\s*", chunk[0]["word"]).group(0)
                trail_m = re.search(r"[^\w\s]+$", chunk[-1]["word"])
                trail = trail_m.group(0) if trail_m else ""
                new = lead + fixes[core] + trail
                if new != "".join(w["word"] for w in chunk):
                    changed += 1
                merged = {"word": new, "start": chunk[0]["start"], "end": chunk[-1]["end"]}
                if all("probability" in w for w in chunk):
                    merged["probability"] = min(w["probability"] for w in chunk)
                if "segment" in chunk[0]:
                    merged["segment"] = chunk[0]["segment"]
                out.append(merged)
                i += span
                matched = True
                break
        if not matched:
            out.append(words[i])
            i += 1
    return out, changed


def make_cues(words, max_chars=42, max_secs=5.0, max_gap=0.8):
    cues, cur = [], []

    def flush():
        if cur:
            text = "".join(w["word"] for w in cur).strip()
            cues.append({"start": srt_time(cur[0]["start"]), "end": srt_time(cur[-1]["end"]), "text": text})
            cur.clear()

    for w in words:
        if cur:
            length = len("".join(x["word"] for x in cur)) + len(w["word"])
            gap = w["start"] - cur[-1]["end"]
            ends_sentence = re.search(r"[.!?]$", cur[-1]["word"].strip())
            if length > max_chars or (w["end"] - cur[0]["start"]) > max_secs or gap > max_gap or (ends_sentence and length > 18):
                flush()
        cur.append(w)
    flush()
    return cues


def cmd_transcribe(args):
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("outdir")
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--glossary", default="")
    ap.add_argument("--language", default="")
    a = ap.parse_args(args)

    import mlx_whisper

    terms, fixes = load_glossary(a.glossary)
    prompt = ", ".join(terms)[:400] if terms else None
    kw = dict(path_or_hf_repo=a.model, word_timestamps=True, condition_on_previous_text=False)
    if prompt:
        kw["initial_prompt"] = prompt
    if a.language:
        kw["language"] = a.language
    res = mlx_whisper.transcribe(a.audio, **kw)

    words = []
    for si, seg in enumerate(res.get("segments", [])):
        for w in seg.get("words", []):
            # probability (Whisper's confidence) and segment are kept for the take finder (phase 6e)
            words.append({"word": w["word"], "start": float(w["start"]), "end": float(w["end"]),
                          "probability": round(float(w.get("probability", 0.0)), 3), "segment": si})
    words, changed = apply_glossary(words, fixes)

    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.name}.json").write_text(
        json.dumps({"language": res.get("language"), "text": "".join(w["word"] for w in words).strip(), "words": words},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    cues = make_cues(words)
    write_srt(cues, out / f"{a.name}.srt")
    print(json.dumps({"words": len(words), "cues": len(cues), "glossary_fixes": changed, "language": res.get("language")}))


# --- silence ------------------------------------------------------------------


def cmd_silence_plan(args):
    """silence-plan WORDS_JSON TOTAL_SECS MIN_MS KEEP_MS -> prints 'start end' lines to keep, then a summary on stderr."""
    words_json, total, min_ms, keep_ms = args[0], float(args[1]), float(args[2]), float(args[3])
    words = json.loads(Path(words_json).read_text(encoding="utf-8"))["words"]
    if not words:
        print("0 %.3f" % total)
        return
    min_gap = min_ms / 1000.0
    keep = keep_ms / 1000.0
    segs = []
    start = max(0.0, words[0]["start"] - keep)
    prev_end = words[0]["end"]
    for w in words[1:]:
        gap = w["start"] - prev_end
        if gap > min_gap:
            segs.append([start, min(total, prev_end + keep)])
            start = max(segs[-1][1], w["start"] - keep)
        prev_end = max(prev_end, w["end"])
    segs.append([start, min(total, prev_end + keep)])
    # Keep the natural lead-in and the tail of the clip as they are.
    segs[0][0] = 0.0 if words[0]["start"] < 1.0 else segs[0][0]
    for s, e in segs:
        if e - s > 0.02:
            print("%.3f %.3f" % (s, e))


# --- translation --------------------------------------------------------------


def cmd_subs_prepare(args):
    srt, lang, glossary, out = args
    cues = parse_srt(Path(srt).read_text(encoding="utf-8"))
    terms, _ = load_glossary(glossary)
    payload = {
        "target_language": lang,
        "instructions": ("Translate each cue's 'text' into the target language. Keep the same number of cues, "
                         "in the same order. Do not change index, start or end. Keep these terms exactly as written: "
                         + (", ".join(terms) or "(none)") + ". Keep each cue short enough to read on screen."),
        "keep_terms": terms,
        "cues": [{"index": i, "start": c["start"], "end": c["end"], "text": c["text"], "translation": ""}
                 for i, c in enumerate(cues, 1)],
    }
    Path(out).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(cues))


def cmd_subs_apply(args):
    srt, work_json, out = args
    cues = parse_srt(Path(srt).read_text(encoding="utf-8"))
    data = json.loads(Path(work_json).read_text(encoding="utf-8"))
    tr = data["cues"]
    problems = []
    if len(tr) != len(cues):
        problems.append(f"cue count differs: original {len(cues)}, translated {len(tr)}")
    else:
        for i, (c, t) in enumerate(zip(cues, tr), 1):
            if c["start"] != t["start"] or c["end"] != t["end"]:
                problems.append(f"cue {i}: timing changed")
            if not str(t.get("translation", "")).strip():
                problems.append(f"cue {i}: empty translation")
            for term in data.get("keep_terms", []):
                if term.lower() in c["text"].lower() and term not in t.get("translation", ""):
                    problems.append(f"cue {i}: glossary term '{term}' was changed")
    if problems:
        print("\n".join(problems[:20]))
        sys.exit(1)
    write_srt([{"start": c["start"], "end": c["end"], "text": t["translation"].strip()} for c, t in zip(cues, tr)], out)
    print(len(tr))

# --- templates ----------------------------------------------------------------


def cmd_stage_template(args):
    """stage-template TEMPLATE_DIR OUT_DIR BRAND_JSON VARS_JSON WIDTH HEIGHT DURATION
    Copies the template and its _shared folder to OUT_DIR, copies the logo and any pictures next to it,
    and fills in the size, duration, brand and text. VARS_JSON is a file of text inputs, or '-' for none."""
    import shutil

    tpl, out = Path(args[0]), Path(args[1])
    brand_file, vars_file = args[2], args[3]
    width, height, duration = int(args[4]), int(args[5]), args[6]
    brand = json.loads(Path(brand_file).read_text(encoding="utf-8")) if brand_file != "-" else {}
    given = json.loads(Path(vars_file).read_text(encoding="utf-8")) if vars_file != "-" else {}
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(tpl, out)
    shutil.copytree(tpl.parent / "_shared", out / "_shared")

    values = dict(given.get(tpl.name)) if isinstance(given.get(tpl.name), dict) else dict(given)
    logo = brand.get("logo_path") or ""
    if logo:
        lp = Path(logo).expanduser()
        if not lp.is_absolute():
            lp = Path(brand_file).parent / lp
        if lp.is_file():
            shutil.copy(lp, out / ("logo" + lp.suffix.lower()))
            values["logo"] = "logo" + lp.suffix.lower()
    css = {}
    for key, slot in (("before_image", "BEFORE_IMG"), ("after_image", "AFTER_IMG"), ("background_image", "BG_IMG")):
        src = values.pop(key, "")
        css[slot] = ""
        if src and Path(src).expanduser().is_file():
            sp = Path(src).expanduser()
            shutil.copy(sp, out / (key + sp.suffix.lower()))
            css[slot] = "background-image:url(%s%s)" % (key, sp.suffix.lower())
    values["brand"] = brand

    html = (out / "index.html").read_text(encoding="utf-8")
    blob = json.dumps(values, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("/*VARS*/", "window.__hfVariables = " + blob + ";")
    html = html.replace("{{ORIENT}}", "portrait" if height > width else "landscape")
    html = html.replace("{{W}}", str(width)).replace("{{H}}", str(height)).replace("{{D}}", duration)
    for slot, val in css.items():
        html = html.replace("{{%s}}" % slot, val)
    (out / "index.html").write_text(html, encoding="utf-8")


def cmd_ocr(args):
    """Print JSON: [{"file": path, "lines": [{"text", "x", "y", "w", "h"}]}].
    Boxes are fractions of the picture, measured from the top-left corner."""
    import Foundation
    import Vision

    out = []
    for path in args:
        url = Foundation.NSURL.fileURLWithPath_(str(Path(path).resolve()))
        handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None)
        req = Vision.VNRecognizeTextRequest.alloc().init()
        req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        req.setUsesLanguageCorrection_(True)
        ok, err = handler.performRequests_error_([req], None)
        lines = []
        if ok:
            for obs in req.results() or []:
                cands = obs.topCandidates_(1)
                if not cands:
                    continue
                b = obs.boundingBox()
                lines.append({
                    "text": str(cands[0].string()),
                    "x": round(b.origin.x, 4),
                    "y": round(1 - (b.origin.y + b.size.height), 4),
                    "w": round(b.size.width, 4),
                    "h": round(b.size.height, 4),
                })
        out.append({"file": str(path), "lines": lines, "error": None if ok else str(err)})
    print(json.dumps(out, ensure_ascii=False))


def cmd_loudnorm_stats(args):
    text = sys.stdin.read()
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.S)
    if not m:
        print("none none")
        return
    d = json.loads(m.group(0))
    print(d.get("input_i", "none"), d.get("input_tp", "none"))


def _mmss(t):
    return "%d:%02d" % (int(t) // 60, int(t) % 60)


def _caption_findings(srt_path, glossary_path):
    """Each caption must spell glossary terms exactly. Different spelling = FAIL, wrong capitals = WARN."""
    terms, fixes = load_glossary(glossary_path)
    out = []
    if not fixes:
        return out
    # fixes maps squashed wrong spelling -> right spelling
    for cue in parse_srt(Path(srt_path).read_text(encoding="utf-8")):
        tokens = cue["text"].replace("\n", " ").split()
        i = 0
        while i < len(tokens):
            hit = False
            for span in (4, 3, 2, 1):
                if i + span > len(tokens):
                    continue
                chunk = " ".join(tokens[i:i + span])
                core = re.sub(r"^[^\w]+|[^\w]+$", "", chunk)
                key = _squash(core)
                if key in fixes:
                    right = fixes[key]
                    if core != right:
                        level = "WARN" if core.lower() == right.lower() else "FAIL"
                        out.append((level, "caption at %s reads '%s', glossary says '%s'" % (cue["start"][:8], core, right)))
                    i += span
                    hit = True
                    break
            if not hit:
                i += 1
    return out


def _emit(lvl, label, detail):
    print("%s|%s|%s" % (lvl, label, detail))


def _tokens(text):
    return re.findall(r"\w+", text.lower().replace("'", "").replace("’", ""))


def _some(items, n=5):
    return ", ".join(items[:n]) + (" and %d more" % (len(items) - n) if len(items) > n else "")


def _srt_secs(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def cmd_critic_cut(args):
    """critic-cut EDGES_TSV REMOVED_TSV (written by cut-plan). A missing file is skipped."""
    edges, removed = Path(args[0]), Path(args[1])
    if edges.is_file():
        done, start, at = 0.0, 0.0, []
        for row in edges.read_text(encoding="utf-8").splitlines()[1:]:
            _, edge, _, used, _, note = row.split("\t")
            used = float(used)
            if edge == "start":
                start, t = used, done
            else:
                done += used - start
                t = done
            if note == "no quiet point" and _mmss(t) not in at:
                at.append(_mmss(t))
        if at:
            _emit("WARN", "cut points", "no quiet moment near the cut at %s, so a word may be cut off. Listen there." % _some(at))
        else:
            _emit("PASS", "cut points", "every cut lands in a quiet moment")
    if removed.is_file():
        rows = removed.read_text(encoding="utf-8").splitlines()[1:]
        for row in rows[:10]:
            _emit("WARN", "cut-out sounds", "I cut out a sound at %s of your recording that I couldn't match to any words. "
                  "Please check it wasn't something you said." % _mmss(float(row.split("\t")[0])))
        if len(rows) > 10:
            _emit("WARN", "cut-out sounds", "%d more like this are listed in %s" % (len(rows) - 10, removed.name))
        if not rows:
            _emit("PASS", "cut-out sounds", "nothing as loud as speech was cut out without matching words")


def cmd_critic_face(args):
    """critic-face TRACK.json (written by face-track): warns when the face is gone for over a second."""
    d = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    fps, samples = float(d["fps"]), d["samples"]
    gone, dark, run = [], 0, []
    for s in samples + [None]:
        if s and not s["faces"]:
            run.append(s)
            continue
        if len(run) / fps > 1:
            if sum(1 for r in run if r["luma"] < DARK_LUMA) * 2 > len(run):
                dark += 1
            else:
                gone.append("%s-%s" % (_mmss(run[0]["t"]), _mmss(run[-1]["t"] + 1 / fps)))
        run = []
    if dark:
        _emit("WARN", "face in picture", "the picture is too dark to see the face reliably. More light on the face would help")
    if gone and not any(s["faces"] for s in samples):
        _emit("WARN", "face in picture", "no face found in the video. Fine if none should be there")
    elif gone:
        _emit("WARN", "face in picture", "no face for over a second at %s. Fine if something else is shown there" % _some(gone))
    if not dark and not gone:
        _emit("PASS", "face in picture", "the face is never gone for more than a second")


def cmd_critic_heard(args):
    """critic-heard CAPTION_WORDS.json HEARD_WORDS.json: runs of 3 or more caption words missing from the finished
    sound. Other wording for the same words is normal between two transcriptions and is not reported."""
    import difflib

    def load(p):
        return [(t, w["start"]) for w in json.loads(Path(p).read_text(encoding="utf-8"))["words"] for t in _tokens(w["word"])]

    want, got = load(args[0]), load(args[1])
    sm = difflib.SequenceMatcher(None, [w for w, _ in want], [w for w, _ in got], autojunk=False)
    lost = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal" and (i2 - i1) - (j2 - j1) >= 3:
            text = " ".join(w for w, _ in want[i1:i2][:8])
            lost.append("%s '%s'" % (_mmss(want[i1][1]), text))
    if lost:
        _emit("WARN", "captions heard", "these caption words weren't heard in the finished sound: %s. Listen there." % _some(lost))
    else:
        _emit("PASS", "captions heard", "the captions match what is said in the finished sound")


def cmd_critic_text(args):
    """critic-text --ocr OCR.json --frames-per-sec F [--captions SRT --glossary FILE] [--duration S] [--ban TERM]... --portrait 0|1
    Prints lines LEVEL|label|detail. LEVEL is PASS, WARN or FAIL."""
    opts = {"ban": []}
    it = iter(args)
    for a in it:
        if a == "--ban":
            opts["ban"].append(next(it))
        elif a.startswith("--"):
            opts[a[2:]] = next(it)
    emit = lambda lvl, label, detail: print("%s|%s|%s" % (lvl, label, detail))

    if opts.get("captions") and Path(opts["captions"]).is_file():
        found = _caption_findings(opts["captions"], opts.get("glossary", ""))
        fails = [f for f in found if f[0] == "FAIL"]
        warns = [f for f in found if f[0] == "WARN"]
        for lvl, msg in fails + warns:
            emit(lvl, "caption spelling", msg)
        if not found:
            emit("PASS", "caption spelling", "every glossary term is spelled correctly in the captions")
    else:
        emit("WARN", "caption spelling", "no caption file found, so spelling was not checked")

    cues = []
    if opts.get("captions") and Path(opts["captions"]).is_file():
        cues = [(_srt_secs(c["start"]), _srt_secs(c["end"]), set(_tokens(c["text"])))
                for c in parse_srt(Path(opts["captions"]).read_text(encoding="utf-8"))]
    if cues and opts.get("duration"):
        last, dur = max(c[1] for c in cues), float(opts["duration"])
        if last > dur + 1:
            emit("WARN", "caption timing", "the captions run to %s but the video ends at %s, so they probably belong to another cut (%s)"
                 % (_mmss(last), _mmss(dur), Path(opts["captions"]).name))
        else:
            emit("PASS", "caption timing", "the captions fit the length of the video")

    frames = json.loads(Path(opts["ocr"]).read_text(encoding="utf-8")) if opts.get("ocr") else []
    fps = float(opts.get("frames-per-sec", "0.5") or 0.5)
    portrait = opts.get("portrait", "0") == "1"
    x0, x1 = 0.05, 0.95
    y0, y1 = (0.08, 0.80) if portrait else (0.05, 0.95)
    bans = [b.strip().lower() for b in opts["ban"] if b.strip()]
    bad_ban, bad_area, cap_low, cap_mid, cap_seen = [], [], [], [], False
    for idx, fr in enumerate(frames):
        t = idx / fps if fps else 0
        for ln in fr["lines"]:
            low = ln["text"].lower()
            for b in bans:
                if b in low:
                    bad_ban.append("'%s' on screen at about %s" % (b, _mmss(t)))
            # our own burned-in captions: the words spoken around this moment (samples can be a second off)
            said = set().union(*[c[2] for c in cues if c[0] - 2 <= t <= c[1] + 2]) if portrait else set()
            toks = _tokens(ln["text"])
            if toks and said.issuperset(toks) and ln["y"] > 0.3:
                cap_seen = True
                foot = ln["y"] + ln["h"]
                # the text reader's boxes reach up to 1.5% below the letters (a comma does it), so allow for that
                if foot > y1 + 0.015:
                    cap_low.append(_mmss(t))
                    continue
                if foot > 0.68:
                    cap_mid.append(_mmss(t))
            if ln["x"] < x0 or ln["x"] + ln["w"] > x1 or ln["y"] < y0 or ln["y"] + ln["h"] > y1:
                bad_area.append("'%s' at about %s" % (ln["text"][:40], _mmss(t)))
    if bans:
        if bad_ban:
            for m in sorted(set(bad_ban)):
                emit("FAIL", "banned on-screen text", m)
        else:
            emit("PASS", "banned on-screen text", "none of %d banned terms found in %d sampled frames" % (len(bans), len(frames)))
    else:
        emit("WARN", "banned on-screen text", "the profile lists no exact words to look for, so only the OCR text dump was made for review")
    if cap_low:
        emit("FAIL", "caption height", "captions sit in the bottom 20%%, where the apps put their buttons, at %s. Render the reel again with render-short" % _some(cap_low))
    elif cap_mid:
        emit("WARN", "caption height", "some captions sit between 20% and 35% from the bottom. Most apps keep that clear, but Instagram can cover it")
    elif cap_seen:
        emit("PASS", "caption height", "captions stay above the bottom 35%")
    if bad_area:
        for m in sorted(set(bad_area))[:6]:
            emit("WARN", "safe area", "text outside the safe area: " + m)
    else:
        emit("PASS", "safe area", "all text found stays inside the safe area (%s)" % ("portrait: bottom 20% and top 8% kept clear" if portrait else "5% margins"))


# ---------------------------------------------------------------- teardown-stats
def _fmt_t(sec):
    sec = max(0.0, float(sec))
    return "%d:%02d" % (int(sec // 60), int(sec % 60))


def cmd_teardown_stats(args):
    """teardown-stats --words WORDS_JSON --duration SECS [--cuts FILE] [--window 30]
    Reads the word timings from `transcribe` and (optionally) a file with one scene-cut time per line.
    Prints JSON: pacing numbers only. Nothing here is guessed."""
    import argparse
    import statistics

    ap = argparse.ArgumentParser(prog="teardown-stats")
    ap.add_argument("--words", required=True)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--cuts")
    ap.add_argument("--window", type=float, default=30.0)
    a = ap.parse_args(args)

    words = json.loads(Path(a.words).read_text(encoding="utf-8")).get("words", [])
    dur = a.duration
    text = lambda lo, hi: "".join(w["word"] for w in words if lo <= float(w["start"]) < hi).strip()
    n = len(words)
    spoken = sum(max(0.0, float(w["end"]) - float(w["start"])) for w in words)
    out = {
        "duration_s": round(dur, 1),
        "duration": _fmt_t(dur),
        "word_count": n,
        "words_per_minute": round(n / (dur / 60.0), 1) if dur > 0 else 0,
        "words_per_minute_while_speaking": round(n / (spoken / 60.0), 1) if spoken > 0 else 0,
        "first_3s": text(0, 3),
        "first_10s": text(0, 10),
    }
    # pace per window
    windows = []
    t = 0.0
    while t < dur:
        hi = min(dur, t + a.window)
        cnt = sum(1 for w in words if t <= float(w["start"]) < hi)
        span = hi - t
        windows.append({"from": _fmt_t(t), "to": _fmt_t(hi), "words": cnt,
                        "wpm": round(cnt / (span / 60.0), 1) if span > 0 else 0})
        t = hi
    out["pace_by_window"] = windows
    # pauses longer than 1.0 s between words
    pauses = []
    for prev, nxt in zip(words, words[1:]):
        gap = float(nxt["start"]) - float(prev["end"])
        if gap >= 1.0:
            pauses.append({"at": _fmt_t(prev["end"]), "seconds": round(gap, 1)})
    out["long_pauses"] = pauses[:20]
    out["first_word_at_s"] = round(float(words[0]["start"]), 1) if words else None
    # cuts
    if a.cuts and Path(a.cuts).is_file():
        cuts = sorted(float(x) for x in Path(a.cuts).read_text().split() if x.replace(".", "", 1).isdigit())
        out["scene_cuts"] = len(cuts)
        out["cuts_per_minute"] = round(len(cuts) / (dur / 60.0), 1) if dur > 0 else 0
        out["cuts_in_first_10s"] = sum(1 for c in cuts if c < 10)
        if len(cuts) >= 2:
            out["median_seconds_between_cuts"] = round(statistics.median(b - a_ for a_, b in zip(cuts, cuts[1:])), 1)
        out["cut_times"] = [_fmt_t(c) for c in cuts[:60]]
        out["cuts_note"] = "Scene-change detection, so it is approximate. Screen recordings with little change show few cuts."
    else:
        out["scene_cuts"] = None
    print(json.dumps(out, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- analytics-stats
_COLS = {
    "title": ["video title", "title", "content"],
    "id": ["video id", "content id", "content"],
    "published": ["video publish time", "publish time", "published", "date"],
    "duration": ["duration"],
    "views": ["views"],
    "impressions": ["impressions", "thumbnail impressions"],
    "ctr": ["impressions click-through rate", "thumbnail click-through rate", "click-through rate", "ctr"],
    "avd": ["average view duration"],
    "avp": ["average percentage viewed", "average view percentage"],
    "watch_hours": ["watch time (hours)", "watch time"],
    "subs": ["subscribers"],
    "likes": ["likes"],
}


def _norm(h):
    return re.sub(r"\s+", " ", h.strip().lower())


def _find_cols(headers):
    norm = {_norm(h): h for h in headers}
    found = {}
    for key, names in _COLS.items():
        for nm in names:
            hit = norm.get(nm)
            if hit is None:
                hit = next((orig for n2, orig in norm.items() if n2.startswith(nm)), None)
            if hit is not None:
                found[key] = hit
                break
    return found


def _num(v):
    if v is None:
        return None
    v = str(v).strip().replace(",", "").replace("%", "")
    if v in ("", "-", "--"):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def _secs(v):
    """Duration as seconds from '123', '2:03' or '1:02:03'."""
    if v is None:
        return None
    v = str(v).strip()
    if ":" in v:
        try:
            parts = [float(x) for x in v.split(":")]
        except ValueError:
            return None
        sec = 0.0
        for x in parts:
            sec = sec * 60 + x
        return sec
    return _num(v)


def studio_rows(path):
    """The dated videos in a YouTube Studio export: (columns found, videos, how many had no date)."""
    import csv

    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        print(json.dumps({"error": "The file has no rows."}))
        sys.exit(1)
    cols = _find_cols(rows[0].keys())
    if "views" not in cols or ("title" not in cols and "id" not in cols):
        print(json.dumps({"error": "I couldn't find the Views and title columns.", "columns_seen": list(rows[0].keys())}))
        sys.exit(1)

    allv = []
    undated = 0
    for r in rows:
        video_id = (r.get(cols.get("id", ""), "") or "").strip()
        title = (r.get(cols.get("title", ""), "") or r.get(cols.get("id", ""), "") or "").strip()
        if not title or _norm(title) == "total":
            continue
        v = {"title": title, "id": video_id}
        for k in ("views", "impressions", "ctr", "avd", "avp", "watch_hours", "subs", "likes"):
            v[k] = _num(r.get(cols[k])) if k in cols else None
        if "avd" in cols:
            v["avd"] = _secs(r.get(cols["avd"]))
        v["duration"] = _secs(r.get(cols["duration"])) if "duration" in cols else None
        if v["avp"] is None and v["avd"] and v["duration"]:
            v["avp"] = round(100.0 * v["avd"] / v["duration"], 1)
        v["published"] = (r.get(cols.get("published", ""), "") or "").strip()
        if "published" in cols and not v["published"]:
            undated += 1  # draft, private or unlisted: no public numbers to learn from
            continue
        allv.append(v)
    return cols, allv, undated


def cmd_analytics_stats(args):
    """analytics-stats --csv FILE [--published-count N] [--min N] [--demo]
    Reads a YouTube Studio export (CSV). Prints JSON with the numbers for the monthly review.
    All figures are calculated here, never by the model."""
    import argparse
    import csv
    import statistics

    ap = argparse.ArgumentParser(prog="analytics-stats")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--min", type=int, default=8, help="fewest videos needed (default 8)")
    ap.add_argument("--demo", action="store_true", help="test data: skip the minimum-videos check")
    # Same rule as bin/_yt.py (Decision 70): YouTube counts vertical or square videos up to 3 minutes as Shorts.
    ap.add_argument("--short-seconds", type=float, default=180, help="videos this long or shorter are Shorts (default 180)")
    ap.add_argument("--min-impressions", type=float, default=1000,
                    help="videos with fewer impressions are left out of the CTR and percent-viewed rankings (default 1000)")
    ap.add_argument("--retention", help="CSV with columns position (seconds or percent) and retention percent")
    ap.add_argument("--beats", help="script.md, to map the retention curve onto its beats")
    ap.add_argument("--video-seconds", type=float, help="length of the video the retention file belongs to")
    a = ap.parse_args(args)

    cols, allv, undated = studio_rows(a.csv)
    vids = [v for v in allv if not (v["duration"] is not None and v["duration"] <= a.short_seconds)]
    shorts = [v for v in allv if v not in vids]

    n = len(vids)
    shorts_only = n < a.min <= len(shorts) and not a.demo
    if n < a.min and not shorts_only and not a.demo:
        print(json.dumps({"error": "Only %d long videos and %d Shorts in the file. The review needs at least %d of one kind, "
                                   "so patterns don't mislead." % (n, len(shorts), a.min),
                          "videos": n, "needed": a.min}))
        sys.exit(3)
    if shorts_only:
        vids = []  # too few long videos to say anything about them (Decision 97)

    def med(key):
        xs = [v[key] for v in vids if v[key] is not None]
        return round(statistics.median(xs), 2) if xs else None

    def ranked(key, rev=True, k=3, pool=None, floor=False):
        xs = [v for v in (vids if pool is None else pool) if v[key] is not None]
        if floor and "impressions" in cols:
            xs = [v for v in xs if (v["impressions"] or 0) >= a.min_impressions]
        xs.sort(key=lambda v: v[key], reverse=rev)
        return [{"title": v["title"], key: v[key], "views": v["views"]} for v in xs[:k]]

    out = {"videos": n, "demo_data": bool(a.demo), "columns_found": cols,
           "columns_missing": [k for k in ("ctr", "avp", "avd", "impressions", "duration")
                               if k not in cols and not (k == "avp" and "avd" in cols and "duration" in cols)],
           "medians": {k: med(k) for k in ("views", "impressions", "ctr", "avp", "avd", "duration")}}
    out["top_by_ctr"] = ranked("ctr", floor=True)
    out["bottom_by_ctr"] = ranked("ctr", rev=False, floor=True)
    out["top_by_avg_percent_viewed"] = ranked("avp", floor=True)
    out["bottom_by_avg_percent_viewed"] = ranked("avp", rev=False, floor=True)
    out["top_by_views"] = ranked("views")
    out["bottom_by_views"] = ranked("views", rev=False)
    mv = out["medians"]["views"]
    out["views_outliers"] = [{"title": v["title"], "views": v["views"], "times_median": round(v["views"] / mv, 1)}
                             for v in vids if mv and v["views"] and v["views"] >= 2 * mv][:5]
    # length vs retention: simple, with a small-sample warning
    pairs = [(v["duration"], v["avp"]) for v in vids if v["duration"] and v["avp"] is not None]
    if len(pairs) >= 4:
        xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]
        mx, my = statistics.mean(xs), statistics.mean(ys)
        sx = sum((x - mx) ** 2 for x in xs) ** 0.5
        sy = sum((y - my) ** 2 for y in ys) ** 0.5
        if sx and sy:
            out["length_vs_percent_viewed_correlation"] = round(sum((x - mx) * (y - my) for x, y in pairs) / (sx * sy), 2)
    out["notes"] = {"counted_as": "long-form videos only (Shorts are reported separately)",
                    "skipped_no_publish_date": undated,
                    "ranking_floor": "CTR and percent-viewed rankings ignore videos under %d impressions" % a.min_impressions}
    if shorts:
        def smed(key):
            xs = [v[key] for v in shorts if v[key] is not None]
            return round(statistics.median(xs), 2) if xs else None
        out["shorts"] = {"videos": len(shorts), "max_seconds": a.short_seconds,
                         "medians": {k: smed(k) for k in ("views", "impressions", "ctr", "avd", "avp")},
                         "top_by_avg_percent_viewed": ranked("avp", pool=shorts),
                         "bottom_by_avg_percent_viewed": ranked("avp", rev=False, pool=shorts),
                         "top_by_views": ranked("views", pool=shorts),
                         "bottom_by_views": ranked("views", rev=False, pool=shorts),
                         "top_by_ctr": ranked("ctr", pool=shorts, floor=True)}
    out["caveat"] = "With %d %s, treat patterns as hints, not proof." % ((len(shorts), "Shorts") if shorts_only else (n, "videos"))
    if shorts_only:
        out["notes"]["long_videos_left_out"] = n
        out["notes"]["counted_as"] = "Shorts only: %d long videos are too few for a review" % n

    if a.retention:
        ret = []
        with open(a.retention, newline="", encoding="utf-8-sig") as fh:
            rd = csv.reader(fh)
            next(rd, None)
            for row in rd:
                if len(row) >= 2 and _num(row[0]) is not None and _num(row[1]) is not None:
                    ret.append((_num(row[0]), _num(row[1])))
        beats = []
        if a.beats and Path(a.beats).is_file():
            for line in Path(a.beats).read_text(encoding="utf-8").splitlines():
                m = re.match(r"##\s+(.*?)\s*\((\d+):(\d+)\s*[-–]\s*(\d+):(\d+)\)", line)
                if m:
                    beats.append((m.group(1), int(m.group(2)) * 60 + int(m.group(3)), int(m.group(4)) * 60 + int(m.group(5))))
        total = a.video_seconds or (max(r[0] for r in ret) if ret else 0)
        if ret and max(r[0] for r in ret) <= 100.5 and (not a.video_seconds or a.video_seconds > 100):
            ret = [(p / 100.0 * total, v) for p, v in ret]  # positions given as percent of the video

        def at(t):
            return min(ret, key=lambda r: abs(r[0] - t))[1]

        out["retention_by_beat"] = [
            {"beat": nm, "starts_at": _fmt_t(lo), "retention_at_start_percent": at(lo),
             "retention_at_end_percent": at(min(hi, total)), "lost_points": round(at(lo) - at(min(hi, total)), 1)}
            for nm, lo, hi in beats] if beats and ret else None
        if ret:
            out["retention_at_30s_percent"] = at(30) if total >= 30 else None
    print(json.dumps(out, indent=2, ensure_ascii=False))


COMMANDS = {
    "yaml-get": cmd_yaml_get,
    "json-get": cmd_json_get,
    "loudnorm-filter": cmd_loudnorm_filter,
    "transcribe": cmd_transcribe,
    "silence-plan": cmd_silence_plan,
    "subs-prepare": cmd_subs_prepare,
    "subs-apply": cmd_subs_apply,
    "stage-template": cmd_stage_template,
    "ocr": cmd_ocr,
    "loudnorm-stats": cmd_loudnorm_stats,
    "critic-text": cmd_critic_text,
    "critic-cut": cmd_critic_cut,
    "critic-face": cmd_critic_face,
    "critic-heard": cmd_critic_heard,
    "teardown-stats": cmd_teardown_stats,
    "analytics-stats": cmd_analytics_stats,
    "glossary-words": cmd_glossary_words,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2:])
