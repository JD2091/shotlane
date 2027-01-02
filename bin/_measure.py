"""Local analysis for word-based reel plans. Media stays in the project."""
import getpass
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
import yaml

import _shorts

BIN = Path(__file__).resolve().parent


def settings(profile):
    data = yaml.safe_load((profile/"profile.yaml").read_text()) or {}
    opts = data.get("reels") or {}
    zoom, camera = float(opts.get("zoom", 1.5)), float(opts.get("camera_size", 1))
    allowed = opts.get("types", [1, 6])
    if not (1 <= zoom <= 4 and .5 <= camera <= 1 and isinstance(allowed, list)
            and allowed and all(t in (1, 6) for t in allowed)):
        raise ValueError("Check reels.types, zoom (1–4) and camera_size (0.5–1) in the profile")
    terms = data.get("compliance", {}).get("banned_on_screen_text", [])
    return zoom, camera, allowed, [getpass.getuser(), *terms]


def probe(tools, path, kind):
    data = json.loads(subprocess.check_output([tools/"ffprobe", "-v", "error",
        "-show_streams", "-show_format", "-of", "json", path]))
    stream = next((s for s in data["streams"] if s["codec_type"] == kind), None)
    if not stream:
        raise ValueError(f"Missing {kind} in {path.name}")
    duration = float(stream.get("duration", data["format"].get("duration", 0)))
    if not 0 < duration < math.inf:
        raise ValueError("Use media with a known duration")
    if kind == "audio":
        return duration
    w, h = stream["width"], stream["height"]
    if any(int(d.get("rotation", 0)) % 180 for d in stream.get("side_data_list", [])):
        w, h = h, w
    return dict(width=w, height=h, duration=duration)


def rectangle(x, y, w, h, width, height):
    w, h = [max(8, int(v)//2*2) for v in (min(width,w), min(height,h))]
    return [int(max(0, min(x, width-w)))//2*2, int(max(0, min(y, height-h)))//2*2, w, h]


def private(text, terms):
    return any(s and s.casefold() in text.casefold() for s in terms) or bool(re.search(
        r"@|/Users/|(?:\d[ -]?){9}|password|api[ _-]?key|secret|token", text, re.I))


def changes(thumbnails, samples):
    """Find local transitions such as a menu opening, ignoring presenter motion."""
    if len(thumbnails) < 2:
        return []
    tiles = np.abs(np.diff(thumbnails,axis=0)).reshape(-1,9,8,16,8).mean(axis=(2,4))
    for i, tile in enumerate(tiles):
        for sample in samples[i:i+2]:
            for face in sample["faces"]:
                x, y, w, h = (face[key] for key in ("x","y","w","h"))
                left, top = max(0,int((x-w)*16)), max(0,int((y-h)*9))
                tile[top:math.ceil((y+2*h)*9),left:math.ceil((x+2*w)*16)] = 0
    return [int(i+1) for i in np.where(tiles.max(axis=(1,2)) >= 10)[0]]


def inspect_video(tools, path, terms, zoom):
    info = probe(tools, path, "video")
    w, h = info["width"], info["height"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Sample at 1 Hz, including the first frame even on short clips.
        subprocess.run([tools/"ffmpeg", "-v", "error", "-i", path, "-vf",
            "fps=1:round=up,scale='min(1600,iw)':-2", "-q:v", "2", root/"f_%05d.jpg"], check=True)
        frames = sorted(root.glob("f_*.jpg"))
        if not frames:
            raise ValueError("No frames to inspect")
        thumbnails = []
        with (root/"gray").open("wb") as raw:
            for path in frames:
                with Image.open(path) as im:
                    gray = im.convert("L")
                    raw.write(gray.resize((64,64)).tobytes())
                    thumbnails.append(np.asarray(gray.resize((128,72)),dtype=float))
        subprocess.run([sys.executable, "-I", BIN/"_faces.py", root, root/"gray", "1",
                        root/"track"], check=True, stdout=subprocess.DEVNULL)
        samples = json.loads((root/"track").read_text())["samples"]
        info["faces"] = [s for s in samples if s["faces"]]
        info["changes"] = changes(thumbnails, samples)
        masks, evidence = [], []
        for i in range(0, len(frames), 15):
            results = json.loads(subprocess.check_output(
                [sys.executable, "-I", BIN/"_sl.py", "ocr", *frames[i:i+15]]))
            for j, result in enumerate(results):
                if result["error"]:
                    raise ValueError("Unable to check the screen for private text")
                for line in result["lines"]:
                    if private(line["text"], terms):
                        box = rectangle(line["x"]*w-10, line["y"]*h-8,
                                        line["w"]*w+20, line["h"]*h+16, w, h)
                        if box not in masks:
                            masks.append(box)
                    elif re.search(r"\d", line["text"]):
                        evidence.append({"second":i+j, "text":line["text"]})
        info["blur"] = masks
        info["evidence"] = evidence
    width = min(w, h*16/9)/zoom
    height = width*9/16
    info["screen"] = rectangle((w-width)/2, (h-height)/2, width, height, w, h)
    if info["faces"]:
        face = max(info["faces"][0]["faces"], key=lambda f: f["w"])
        side = min(w, h, max(face["w"]*w, face["h"]*h)*2.6)
        info["camera"] = rectangle((face["x"]+face["w"]/2)*w-side/2,
                                   (face["y"]+face["h"]*.3)*h-side/2, side, side, w, h)
    return info


def transcript(path):
    words = _shorts.load_words(path)
    raw = json.loads(path.read_text())
    items = raw["words"] if isinstance(raw, dict) else raw
    lines, pauses = [], []
    for i, (word, item) in enumerate(zip(words, (v for v in items if str(v.get("word","")).strip()))):
        speaker = str(item.get("speaker", "speaker-1"))
        word["speaker"] = speaker
        gap = word["s"]-words[i-1]["e"] if i else 0
        if gap >= .35:
            pauses.append({"before_word":i, "seconds":round(gap,3)})
        if not i or gap >= .35 or speaker != words[i-1]["speaker"] or _shorts.ends_sentence(words[i-1]["w"]):
            lines.append({"word":i, "speaker":speaker, "text":""})
        lines[-1]["text"] = (lines[-1]["text"]+" "+word["w"]).strip()
    if not words:
        raise ValueError("Use a transcript with timed words")
    return {"words":words, "lines":lines, "pauses":pauses}
