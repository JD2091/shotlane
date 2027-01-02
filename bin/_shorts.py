"""Planner for bin/render-short. Run with the ShotLane venv: python -I _shorts.py plan ...

It does the thinking and writes small files into a work folder; bin/render-short then runs FFmpeg once:
  cap.ass      captions (word-by-word highlight with a small pop) and the optional hook text
  cmd.txt      FFmpeg "sendcmd" file: where the zoom window sits at every frame
  graph.txt    the FFmpeg filter graph for the chosen layout
  plan.json    what was decided (for tests and for the log)

Where the zoom follows: --cursor FILE if given (a JSON list of {"t","x","y"} in source pixels),
otherwise "activity tracking": the place on screen where small things change between frames
(a cursor moving, text being typed). Large changes (a scroll, a new window) are ignored so the
view does not jump. Needs numpy only.
"""
import argparse
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sl import DARK_LUMA  # noqa: E402

OUT_W, OUT_H, FPS = 1080, 1920, 30
# Phone apps cover the bottom 20% and top 8% of a vertical video with buttons and names, and critic-checks
# warns about text there. Text must stay between y=154 and y=1536.
CAP_MARGIN = 390         # captions end this far above the bottom edge (screen-face and screen layouts)
CAP_STRIP = 510          # free strip under the picture, so those captions never cover the screen
CAP_MARGIN_HIGH = 680    # talking-head layouts: captions end above the bottom 35%, clear of every app's buttons
CAP_MARGIN_LOW = 420     # ...unless that would cover the chin
CAP_LINE_H = 125         # height of one caption line
HOOK_TOP = 165           # highest place the hook text may start
MIN_PANEL_H = 300        # the screen panel needs at least this much height to be readable
FACE_MAX_H = 660         # the face panel is never higher than this (about a third), so the screen stays readable
ZOOM, ZOOM_SMALL_FACE = 1.4, 2.0   # default zoom: with a wide face panel or none, and with a square or round bubble
BAR_H = 10               # progress bar height
MIN_FACE_SHARE = 0.2     # a face must be in this share of the samples, otherwise it is a stray detection
FALLBACK_FONT = ("Arial Black", "/System/Library/Fonts/Supplemental/Arial Black.ttf")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def hex_to_ass(h, default="FFFFFF"):
    h = (h or default).lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        h = default
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


# ---------------------------------------------------------------- fonts
def find_font(name, extra_dirs):
    """Is a font called `name` installed? Looks for a file whose name matches. Returns (family, fontsdir or None)."""
    if name:
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        dirs = [Path(d) for d in extra_dirs] + [
            Path.home() / "Library/Fonts", Path("/Library/Fonts"),
            Path("/System/Library/Fonts"), Path("/System/Library/Fonts/Supplemental")]
        for d in dirs:
            if d.is_dir():
                for f in d.iterdir():
                    if f.suffix.lower() in (".ttf", ".otf", ".ttc") and re.sub(r"[^a-z0-9]", "", f.stem.lower()).startswith(key):
                        return name, (str(d) if d in [Path(x) for x in extra_dirs] else None)
    return None, None


def pick_font(brand, extra_dirs):
    want = ((brand.get("fonts") or {}).get("heading")) or ""
    fam, fdir = find_font(want, extra_dirs)
    if fam:
        return fam, fdir, True, f"brand font {fam}"
    note = f"brand font '{want}' is not installed, using {FALLBACK_FONT[0]}" if want else f"no brand font set, using {FALLBACK_FONT[0]}"
    return FALLBACK_FONT[0], None, False, note


# ---------------------------------------------------------------- captions
def load_words(path):
    data = json.load(open(path))
    raw = data["words"] if isinstance(data, dict) else data
    words = []
    for w in raw:
        t = str(w.get("word", "")).strip()
        if t:
            words.append({"w": t, "s": float(w["start"]), "e": float(w["end"])})
    return words


def ends_sentence(word):
    return bool(re.search(r"[.!?…।。！？][\"'”’)\]]*$", word))


def is_tiny(word):
    return len(re.sub(r"\W", "", word)) <= 2


def pages(words, max_words=3, max_span=1.4, gap=0.5):
    """Group words into caption pages (same idea as Remotion's createTikTokStyleCaptions). A page ends with
    its sentence, and a tiny last word ("to", "a") of a full page moves on to the next one."""
    cur = []
    for w in words:
        paused = cur and (w["s"] - cur[-1]["e"] > gap or ends_sentence(cur[-1]["w"]))
        if cur and (paused or len(cur) >= max_words or w["e"] - cur[0]["s"] > max_span):
            carry = []
            if not paused and len(cur) >= 3 and is_tiny(cur[-1]["w"]) and w["e"] - cur[-1]["s"] <= max_span:
                carry = [cur.pop()]
            yield cur
            cur = carry
        cur.append(w)
    if cur:
        yield cur


def ass_time(x):
    x = max(x, 0)
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def ass_escape(t):
    return t.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def build_ass(words, hook, duration, font, bold, colors, cap_margin_v, hook_top, fs=92, *, clamp=False, hook_size=84):
    base, hi = hex_to_ass(colors.get("text"), "FFFFFF"), hex_to_ass(colors.get("accent"), "FFE500")
    b = -1 if bold else 0
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {OUT_W}
PlayResY: {OUT_H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,{font},{fs},{base},{base},&H00000000&,&H80000000&,{b},0,0,0,100,100,0,0,1,7,3,2,60,60,{cap_margin_v},1
Style: Hook,{font},{hook_size},{base},{base},&H00000000&,&H80000000&,{b},0,0,0,100,100,0,0,1,7,3,8,60,60,{hook_top},1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev, n = [], 0
    page_start = 0
    for pg in pages(words):
        text_len = sum(len(w["w"]) for w in pg) + len(pg) - 1
        size_tag = ""
        est = text_len * 0.78 * fs                        # rough width of the page in pixels
        if est > OUT_W - 160:
            size_tag = f"\\fs{int(fs * (OUT_W - 160) / est)}"
        for i, cur in enumerate(pg):
            start = cur["s"]
            end = pg[i + 1]["s"] if i + 1 < len(pg) else max(cur["e"], start + 0.2)
            # A minimum display time must not spill into the next page.
            following = page_start + i + 1
            if clamp and following < len(words):
                end = min(end, words[following]["s"])
            end = min(end, duration) if duration else end
            if start >= end:
                continue
            parts = []
            for j, w in enumerate(pg):
                t = ass_escape(w["w"]).upper()
                if j == i:    # the word being said: accent colour, small pop (80% -> 120% -> 100%)
                    parts.append(f"{{\\c{hi}\\fscx80\\fscy80\\t(0,90,\\fscx120\\fscy120)\\t(90,170,\\fscx100\\fscy100)}}{t}{{\\r{size_tag}}}")
                else:
                    parts.append(t)
            ev.append(f"Dialogue: 1,{ass_time(start)},{ass_time(end)},Cap,,0,0,0,,{{{size_tag}}}{' '.join(parts)}")
            n += 1
        page_start += len(pg)
    if hook:
        ev.append(f"Dialogue: 2,{ass_time(0.3)},{ass_time(min(3.5, duration or 3.5))},Hook,,0,0,0,,"
                  f"{{\\q0\\fad(250,400)\\fscx70\\fscy70\\t(0,250,\\fscx100\\fscy100)}}{ass_escape(hook)}")
    return head + "\n".join(ev) + "\n", n


# ---------------------------------------------------------------- tracking
def track_activity(ffmpeg, video, src_w, src_h, exclude, duration, sample_fps=10):
    """Where do small things change? Returns [{"t","x","y"}] in source pixels (None where nothing was found)."""
    import numpy as np
    tw = 480
    th = max(2, round(tw * src_h / src_w / 2) * 2)
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-i", video,
           "-vf", f"fps={sample_fps},scale={tw}:{th}:flags=area,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    mask = np.ones((th, tw), dtype=bool)
    if exclude:
        x, y, w, h = exclude
        sx, sy = tw / src_w, th / src_h
        mask[int(y * sy):int((y + h) * sy) + 2, int(x * sx):int((x + w) * sx) + 2] = False
    prev, i, out = None, 0, []
    fsize = tw * th
    while True:
        buf = p.stdout.read(fsize)
        if len(buf) < fsize:
            break
        cur = np.frombuffer(buf, dtype=np.uint8).reshape(th, tw).astype(np.int16)
        if prev is not None:
            changed = (np.abs(cur - prev) > 25) & mask
            area = changed.sum() / mask.sum()
            if 0.00002 < area < 0.02:
                ys, xs = np.nonzero(changed)
                out.append({"t": i / sample_fps, "x": float(np.median(xs)) * src_w / tw, "y": float(np.median(ys)) * src_h / th})
            else:
                out.append({"t": i / sample_fps, "x": None, "y": None})
        prev = cur
        i += 1
    p.wait()
    return out


def smooth_path(samples, n_frames, src_w, src_h, win_w, win_h, start_center=None):
    """Turn rough positions into one crop-window corner per frame: hold when nothing is happening,
    ignore small movements (dead zone) and glide towards the target instead of jumping."""
    # fill gaps by holding the last known position
    pts, last = [], start_center or (src_w / 2, src_h / 2)
    for s in samples:
        if s["x"] is not None:
            last = (s["x"], s["y"])
        pts.append((s["t"], last[0], last[1]))
    if not pts:
        pts = [(0.0, last[0], last[1])]
    dz_x, dz_y = win_w * 0.18, win_h * 0.18
    cx, cy = pts[0][1], pts[0][2]
    keys, j = [], 0
    for f in range(n_frames):
        t = f / FPS
        while j + 1 < len(pts) and pts[j + 1][0] <= t:
            j += 1
        tx, ty = pts[j][1], pts[j][2]
        if abs(tx - cx) > dz_x:
            cx += (tx - cx - (dz_x if tx > cx else -dz_x)) * 0.06
        if abs(ty - cy) > dz_y:
            cy += (ty - cy - (dz_y if ty > cy else -dz_y)) * 0.06
        x = min(max(cx - win_w / 2, 0), src_w - win_w)
        y = min(max(cy - win_h / 2, 0), src_h - win_h)
        keys.append({"t": round(t, 4), "x": int(round(x)), "y": int(round(y))})
    return keys


# ---------------------------------------------------------------- face crop
def fmt_t(sec):
    return f"{int(sec // 60)}:{int(sec % 60):02d}"


def load_track(path):
    try:
        d = json.load(open(path))
        fps, samples = float(d["fps"]), d["samples"]
        for s in samples:
            float(s["t"]), float(s["luma"])
            for f in s["faces"]:
                [float(f[k]) for k in ("x", "y", "w", "h", "roll")]
        assert fps > 0 and samples
        return fps, samples
    except Exception:
        die(f"{path} is not a file made by face-track")


def face_crop(track, src_w, src_h, cw, ch):
    """One fixed crop for the whole clip, centred on the speaker. Returns (x, y, chin or None, notes);
    chin is a fraction of the picture height. Falls back to the centre when there is no usable face."""
    fps, samples = track
    low = statistics.median_low
    cx0, cy0 = (src_w - cw) // 2, (src_h - ch) // 2
    is_dark = low([s["luma"] for s in samples]) < DARK_LUMA
    dark_note = "the picture is too dark to find the face reliably. More light on your face will help"
    seen = [s for s in samples if s["faces"]]
    if len(seen) < max(2, MIN_FACE_SHARE * len(samples)):
        why = dark_note if is_dark else "no face found"
        return cx0, cy0, None, [f"{why}, so I used the centre of the picture"]

    def mid(f):
        return f["x"] + f["w"] / 2

    # the speaker is the largest face; stay with whoever is nearest to where that face usually is
    home = low([mid(max(s["faces"], key=lambda f: f["w"] * f["h"])) for s in seen])
    mine = [(s["t"], min(s["faces"], key=lambda f: abs(mid(f) - home))) for s in seen]
    centre = low([mid(f) for _, f in mine])
    size = low([f["w"] * f["h"] for _, f in mine])
    x = int(round(min(max(centre * src_w - cw / 2, 0), src_w - cw)))
    chin = low([f["y"] + f["h"] for _, f in mine])
    notes = [f"crop centred on the face (found in {len(seen)} of {len(samples)} pictures checked)" if cw < src_w
             else "the picture is already narrow enough, so nothing is cut off at the sides"]

    others = sum(1 for s in seen if sum(1 for f in s["faces"] if f["w"] * f["h"] > 0.4 * size) > 1)
    if others >= 0.3 * len(samples):
        notes.append("more than one face is in the picture. I kept the largest one, so please check it is the right person")
    if is_dark:
        notes.append(dark_note)
    elif math.radians(60) < abs(statistics.median([f["roll"] for _, f in mine])) < math.radians(120):
        notes.append("the person looks sideways, so this clip may be turned the wrong way. I did not turn it")

    # outside the crop: more than a fifth of the face is cut off, for longer than a second
    away, run = [], []
    for t, f in mine + [(None, None)]:
        out = f and max(x - f["x"] * src_w, (f["x"] + f["w"]) * src_w - (x + cw)) > 0.2 * f["w"] * src_w
        if out and (not run or t - run[-1] <= 1.5 / fps):
            run.append(t)
            continue
        if len(run) / fps > 1:
            away.append(f"{fmt_t(run[0])}-{fmt_t(run[-1] + 1 / fps)}")
        run = [t] if out else []
    if away:
        more = f" and {len(away) - 5} more" if len(away) > 5 else ""
        notes.append(f"the face is partly or fully outside the crop at {', '.join(away[:5])}{more}")
    return x, cy0, chin, notes


# ---------------------------------------------------------------- main
def parse_box(s):
    try:
        v = [int(float(p)) for p in s.split(",")]
        assert len(v) == 4 and v[2] > 0 and v[3] > 0
        return v
    except Exception:
        die(f"'{s}' is not a box. Use x,y,width,height in pixels, for example 2230,70,790,474")


def check_face_box(box, src_w, src_h, layout):
    """Stop with a plain message when the box can't be used, instead of letting FFmpeg fail later."""
    x, y, w, h = box
    if x < 0 or y < 0 or x + w > src_w or y + h > src_h:
        die(f"the face box {x},{y},{w},{h} is partly outside the picture, which is {src_w}x{src_h} pixels")
    if layout == "screen-face" and OUT_H - even(OUT_W * h / w) - CAP_STRIP < MIN_PANEL_H:
        die(f"the face box is too tall ({w} wide, {h} high), so there is no room left for the screen. "
            "Choose a box that is at least as wide as it is high")


def even(n):
    return int(n) // 2 * 2


def plan(a):
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    src_w, src_h = (int(v) for v in a.src_size.lower().split("x"))
    duration = float(a.duration)
    n_frames = int(duration * FPS)
    brand = json.load(open(a.brand)) if a.brand else {}
    colors = brand.get("colors") or {}
    words = load_words(a.words)
    face = parse_box(a.face_box) if a.face_box else None
    layout = a.layout
    if layout == "screen-face" and not face:
        layout = "screen"
    if face and layout in ("screen-face", "screen"):       # the other layouts don't use the box
        check_face_box(face, src_w, src_h, layout)

    font, fontsdir, bold, font_note = pick_font(brand, [a.fonts_dir] if a.fonts_dir else [])
    bg = (colors.get("background") or "#101014").lstrip("#")
    bar = (colors.get("primary") or "#FF3B30").lstrip("#")

    notes = [font_note]
    keys, crop_line, panel_h, face_h, crop, panels = [], "", 0, 0, None, None
    want_zoom = float(a.zoom) if a.zoom else ZOOM
    g = ["[0:v]fps=30" + (",split=2[a][b];" if layout == "screen-face" else "[b];")]
    cap_margin, hook_top = CAP_MARGIN, HOOK_TOP
    if layout in ("screen-face", "screen"):
        if layout == "screen-face":
            fx, fy, fw, fh = face
            face_h = even(OUT_W * fh / fw)
            cut = f"[a]crop={fw}:{fh}:{fx}:{fy}"
            if face_h <= FACE_MAX_H:
                g.append(f"{cut},scale={OUT_W}:{face_h}:flags=lanczos,setsar=1[face];")
            else:      # a square or round bubble: all of it in the middle, a soft dark copy of it at the sides
                face_h, bubble_w = FACE_MAX_H, even(FACE_MAX_H * fw / fh)
                want_zoom = float(a.zoom) if a.zoom else ZOOM_SMALL_FACE
                small_h = even(face_h / 10)                # blurred small, then enlarged: quick and very soft
                g.append(f"{cut},split=2[f1][f2];")
                g.append(f"[f1]scale={OUT_W // 10}:{small_h}:force_original_aspect_ratio=increase,crop={OUT_W // 10}:{small_h},"
                         f"gblur=sigma=6,scale={OUT_W}:{face_h}:flags=bicubic,colorchannelmixer=rr=0.5:gg=0.5:bb=0.5,setsar=1[soft];")
                g.append(f"[f2]scale={bubble_w}:{face_h}:flags=lanczos,setsar=1[bubble];")
                g.append("[soft][bubble]overlay=(W-w)/2:0[face];")
            hook_top = max(HOOK_TOP, face_h + 30)          # just under the face, not over the eyes
        panel_h = OUT_H - face_h - CAP_STRIP
        ratio = panel_h / OUT_W
        zmin = src_w * ratio / src_h                       # the window must fit inside the picture
        zoom = max(want_zoom, zmin)
        panels = {"face_height": face_h, "screen_height": panel_h, "zoom": round(zoom, 3)}
        if zoom > want_zoom + 1e-6:
            notes.append(f"zoom raised to {zoom:.2f} so the window fits the screen")
        win_w = even(src_w / zoom)
        win_h = even(win_w * ratio)
        win_h = min(win_h, even(src_h))
        if a.cursor:
            samples = json.load(open(a.cursor))
            notes.append("zoom follows the cursor file")
        else:
            samples = track_activity(a.ffmpeg, a.video, src_w, src_h, face, duration)
            found = sum(1 for s in samples if s["x"] is not None)
            notes.append(f"zoom follows on-screen activity ({found} of {len(samples)} samples had a clear target)")
        keys = smooth_path(samples, n_frames, src_w, src_h, win_w, win_h)
        cover = f"drawbox=x={face[0]}:y={face[1]}:w={face[2]}:h={face[3]}:color=0x{bg}:t=fill," if face else ""
        g.append(f"[b]{cover}sendcmd=f=cmd.txt,crop@zoom={win_w}:{win_h}:{keys[0]['x']}:{keys[0]['y']},"
                 f"scale={OUT_W}:{panel_h}:flags=lanczos,setsar=1[scr];")
        g.append(f"color=c=0x{bg}:s={OUT_W}x{OUT_H}:r={FPS}[bg];")
        if layout == "screen-face":
            g.append("[bg][face]overlay=0:0[t1];")
            g.append(f"[t1][scr]overlay=0:{face_h}[t2];")
        else:
            g.append("[bg][scr]overlay=0:0[t2];")
        with open(work / "cmd.txt", "w") as f:
            for k in keys:
                f.write(f"{k['t']:.4f} crop@zoom x {k['x']}, crop@zoom y {k['y']};\n")
    else:  # "center": plain centre crop to 9:16. "face": the same size of crop, centred on the speaker
        cap_margin = CAP_MARGIN_HIGH
        cw = even(min(src_w, src_h * OUT_W / OUT_H))
        ch = even(min(src_h, src_w * OUT_H / OUT_W))
        x, y = (src_w - cw) // 2, (src_h - ch) // 2
        if layout == "face":
            x, y, chin, face_notes = face_crop(load_track(a.track), src_w, src_h, cw, ch)
            notes += face_notes
            if chin is not None and (chin * src_h - y) / ch * OUT_H > OUT_H - CAP_MARGIN_HIGH - CAP_LINE_H:
                cap_margin = CAP_MARGIN_LOW
                notes.append("captions sit a little lower than usual, because they would cover the chin")
        crop = [x, y, cw, ch]
        g.append(f"[b]crop={cw}:{ch}:{x}:{y},scale={OUT_W}:{OUT_H}:flags=lanczos,setsar=1[t2];")
    g.append(f"color=c=0x{bar}:s={OUT_W}x{BAR_H}:r={FPS}[bar];")
    g.append(f"[t2][bar]overlay=x='-w+w*t/{duration:.2f}':y={OUT_H - BAR_H}:eval=frame[t3];")
    fd = ":fontsdir=fonts" if fontsdir else ""
    g.append(f"[t3]ass=cap.ass{fd}[out]")
    (work / "graph.txt").write_text("\n".join(g) + "\n")
    if fontsdir:
        link = work / "fonts"
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(fontsdir)

    ass, n_events = build_ass(words, a.hook, duration, font, bold, colors, cap_margin, hook_top)
    (work / "cap.ass").write_text(ass, encoding="utf-8")
    result = {"layout": layout, "font": font, "caption_events": n_events, "hook": bool(a.hook),
              "caption_margin": cap_margin, "crop": crop, "panels": panels, "pages": [" ".join(w["w"] for w in pg) for pg in pages(words)],
              "crop_keyframes": keys[::3] if keys else [], "notes": notes}
    (work / "plan.json").write_text(json.dumps(result))
    if a.plan_out:
        Path(a.plan_out).write_text(json.dumps(result))
    for n in notes:
        print(n)


def main():
    ap = argparse.ArgumentParser(prog="_shorts.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--video", required=True)
    p.add_argument("--words", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--ffmpeg", required=True)
    p.add_argument("--src-size", required=True)
    p.add_argument("--duration", required=True)
    p.add_argument("--layout", default="screen-face", choices=["screen-face", "screen", "center", "face"])
    p.add_argument("--track")
    p.add_argument("--face-box")
    p.add_argument("--zoom", default="")
    p.add_argument("--hook", default="")
    p.add_argument("--cursor")
    p.add_argument("--brand")
    p.add_argument("--fonts-dir")
    p.add_argument("--plan-out")
    a = ap.parse_args()
    if a.layout == "face" and not a.track:
        die("the face layout needs --track FILE (made by face-track)")
    plan(a)


if __name__ == "__main__":
    main()
