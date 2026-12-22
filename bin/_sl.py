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
"""
import json
import re
import sys
from pathlib import Path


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
                out.append({"word": new, "start": chunk[0]["start"], "end": chunk[-1]["end"]})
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
    for seg in res.get("segments", []):
        for w in seg.get("words", []):
            words.append({"word": w["word"], "start": float(w["start"]), "end": float(w["end"])})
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


def cmd_critic_text(args):
    """critic-text --ocr OCR.json --frames-per-sec F [--captions SRT --glossary FILE] [--ban TERM]... --portrait 0|1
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

    frames = json.loads(Path(opts["ocr"]).read_text(encoding="utf-8")) if opts.get("ocr") else []
    fps = float(opts.get("frames-per-sec", "0.5") or 0.5)
    portrait = opts.get("portrait", "0") == "1"
    x0, x1 = 0.05, 0.95
    y0, y1 = (0.08, 0.80) if portrait else (0.05, 0.95)
    bans = [b.strip().lower() for b in opts["ban"] if b.strip()]
    bad_ban, bad_area = [], []
    for idx, fr in enumerate(frames):
        t = idx / fps if fps else 0
        for ln in fr["lines"]:
            low = ln["text"].lower()
            for b in bans:
                if b in low:
                    bad_ban.append("'%s' on screen at about %s" % (b, _mmss(t)))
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
    if bad_area:
        for m in sorted(set(bad_area))[:6]:
            emit("WARN", "safe area", "text outside the safe area: " + m)
    else:
        emit("PASS", "safe area", "all text found stays inside the safe area (%s)" % ("portrait: bottom 20%% and top 8%% kept clear" if portrait else "5% margins"))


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
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2:])
