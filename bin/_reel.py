"""Compile a word-indexed scene plan into a vertical working cut."""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _shorts as shorts
import _reel_assets
from _reel_cards import FPS, H, W, font, movie


def check_box(box, width, height):
    x, y, w, h = box
    if (not all(type(n) is int for n in box) or min(x, y) < 0 or min(w, h) < 8
            or w % 2 or h % 2 or x+w > width or y+h > height):
        raise ValueError(f"Invalid source rectangle {box}")


def compile_shots(plan, words, duration, width, height, videos=None):
    if plan["version"] not in (1,2) or not words or not plan["shots"]:
        raise ValueError("Expected a version 1 plan with shots and timed words")
    previous = -1
    for word in words:
        if not (0 <= word["s"] < word["e"] <= duration + .2 and word["s"] >= previous):
            raise ValueError("Use timed words in order from this cut")
        previous = word["s"]
    starts = []
    for shot in plan["shots"]:
        index = shot["word"]
        if type(index) is not int or not 0 <= index < len(words):
            raise ValueError("Shot word index outside transcript")
        # Keep any silence before the first spoken word in the opening shot.
        anchor = 0.0 if index == 0 and not starts else words[index]["s"]
        start = round(anchor + shot.get("offset_ms", 0)/1000, 3)
        starts.append(start)
    if starts[0] != 0:
        raise ValueError("First shot must start at zero")
    result = []
    for shot, start, end in zip(plan["shots"], starts, starts[1:] + [duration]):
        view = plan["views"][shot["view"]]
        kind = view["kind"]
        minimum = {"screen": .5, "bubble": .5, "count": 2.5, "compare": 2, "list": 3, "steps": 3, "big-number": 2, "number": 2, "title": 2, "end": 2}[kind]
        if not math.isfinite(end-start) or end-start < minimum:
            raise ValueError(f"Out of order or too short at {start}s")
        if kind in ("screen", "bubble"):
            if videos:
                src = videos[view.get("track","main")]
                width, height = src["width"], src["height"]
                if end > src["duration"] + .2:
                    raise ValueError("Video ends before the shot")
            check_box(view["crop"], width, height)
            if kind == "bubble" and view["crop"][2] != view["crop"][3]:
                raise ValueError("Camera crop must be square")
            if kind == "screen":
                for box in view["blur"]:
                    check_box(box, width, height)
        else:
            if not view["source"].strip():
                raise ValueError("Cite the recording evidence for this card")
            if kind == "count":
                if type(view["total"]) is not int or not 1 <= view["total"] <= 100:
                    raise ValueError("Count must be between 1 and 100")
            elif kind == "compare" and (len(view["values"]) != 2 or len(view["labels"]) != 2
                  or not all(math.isfinite(n) and n > 0 and round(n, 1) == n for n in view["values"])):
                raise ValueError("Expected two positive values with at most one decimal")
        result.append((start, end, view))
    return result


def captions(plan, words, duration, colors):
    title = plan["title"]
    accent = plan.get("accent", "")
    if not isinstance(title,list) or not all(isinstance(t,str) and t.strip() and t.isprintable() for t in title):
        raise ValueError("Use readable title text")
    if not 1 <= len(title) <= 2 or any(
            font(80, True).getlength(line) > 1920 or "\n" in line
            for line in title[:-1] + [title[-1] + accent]):
        raise ValueError("Use one or two shorter title lines")
    data, _ = shorts.build_ass(words, "", duration, "Arial Black", False, colors,
                               535, 430, clamp=True, hook_size=80)
    heading = r"\N".join(shorts.ass_escape(line) for line in title)
    heading += r"{\c" + shorts.hex_to_ass(colors["accent"]) + "}" + shorts.ass_escape(accent)
    return data + f"Dialogue: 2,0:00:00.00,{shorts.ass_time(duration)},Hook,,0,0,0,,{heading}\n"


def crop(box):
    x, y, w, h = box
    return f"crop={w}:{h}:{x}:{y}"


def render(args, folder, colors, shots, duration, still=None):
    ff = args.tools / "ffmpeg"
    tracks = getattr(args,"tracks",{"main":args.video.resolve()})
    inputs = []
    streams = {}
    for key, path in tracks.items():
        streams[key] = len(inputs)//2
        inputs += ["-i",path]
    audio = getattr(args, "audio", args.video)
    if audio == args.video:
        audio_index = streams["main"]
    else:
        audio_index = len(inputs)//2
        inputs += ["-i",audio]
    bg = colors["background"][1:]
    graph = [f"color=c=0x{bg}:s=1080x1920:r={FPS}[base0]"]
    scale = f"scale={W}:{H}:flags=lanczos,setsar=1"
    for i, (start, end, view) in enumerate(shots):
        kind = view["kind"]
        name = f"shot{i}"
        stream = len(inputs)//2
        if kind not in ("screen","bubble") and hasattr(args, "tracks"):
            path = _reel_assets.template(folder, name, view, end-start, args.brand, still is not None)
            inputs += ["-i", path]
            graph.append(f"[{stream}:v]fps={FPS},setpts=PTS-STARTPTS+{start}/TB[{name}]")
        elif kind in ("count", "compare"):
            path = folder / f"{name}.mp4"
            movie(ff, path, view, end-start, colors)
            inputs += ["-i", path]
            graph.append(f"[{stream}:v]setpts=PTS-STARTPTS+{start}/TB[{name}]")
        else:
            source_index = streams[view.get("track","main")]
            source = f"[{source_index}:v]fps={FPS},trim=start={start}:end={end},"
            if kind == "bubble":
                size = int(H * view.get("camera_size",1))//2*2
                mask = Image.new("L", (H*4, H*4))
                ImageDraw.Draw(mask).ellipse((8, 8, H*4-9, H*4-9), fill=255)
                mask.resize((size, size), Image.Resampling.LANCZOS).save(folder/"mask.png")
                inputs += ["-i", "mask.png"]
                graph.extend([
                    source + crop(view["crop"]) + f",split[soft{i}][cam{i}]",
                    f"[soft{i}]crop=trunc(iw*.535/2)*2:trunc(ih*.30/2)*2:(iw-ow)/2:ih*.16,"
                    f"gblur=sigma=14,{scale},colorchannelmixer=rr=.35:gg=.35:bb=.35[bg{i}]",
                    f"[cam{i}]scale={size}:{size}:flags=lanczos,setsar=1,format=yuva420p[fg{i}]",
                    f"[fg{i}][{stream}:v]alphamerge[circle{i}]",
                    f"[bg{i}][circle{i}]overlay=(W-w)/2:(H-h)/2[{name}]"])
            else:
                for j, box in enumerate(view["blur"]):
                    tag = f"{i}_{j}"
                    graph.extend([source + f"split[full{tag}][patch{tag}]",
                                  f"[patch{tag}]{crop(box)},gblur=sigma=9[blur{tag}]",
                                  f"[full{tag}][blur{tag}]overlay={box[0]}:{box[1]}[safe{tag}]"])
                    source = f"[safe{tag}]"
                if view.get("marks"):
                    inputs += ["-i", _reel_assets.marks(folder,name,view["marks"],colors["accent"])]
                    graph.append(source + crop(view["crop"]) + f",{scale}[clean{i}]")
                    graph.append(f"[clean{i}][{stream}:v]overlay[{name}]")
                else:
                    graph.append(source + crop(view["crop"]) + f",{scale}[{name}]")
        graph.append(f"[base{i}][{name}]overlay=0:656:enable='gte(t,{start})*lt(t,{end})'[base{i+1}]")
    graph.extend([f"color=c=0x{colors['primary'][1:]}:s=1080x10:r={FPS}[bar]",
                  f"[base{len(shots)}][bar]overlay=x='-w+w*t/{duration}':y=1910:eval=frame,ass=cap.ass[out]"])
    (folder/"graph.txt").write_text(";\n".join(graph))
    if still is not None:
        subprocess.run([ff, "-v", "error", "-n", *inputs, "-/filter_complex", "graph.txt",
                        "-map","[out]","-ss",str(still),"-frames:v","1","-update","1","still.png"],
                       check=True,cwd=folder)
        return
    subprocess.run([ff, "-v", "error", "-n", *inputs, "-/filter_complex", "graph.txt",
                    "-map", "[out]", "-map", f"{audio_index}:a:0", "-c:a", "aac", "-b:a", "160k",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt",
                    "yuv420p", "-movflags", "+faststart", "-t", str(duration), "cut.mp4"],
                   check=True, cwd=folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("video", "words", "plan", "work"):
        parser.add_argument(key, type=Path)
    for key in ("tools", "brand"):
        parser.add_argument("--"+key, type=Path, required=True, help=argparse.SUPPRESS)
    args = parser.parse_args()
    work = args.work.resolve()
    if work.name != "work" or {"raw", "inbox", "exports"}.intersection(work.parts):
        parser.error("Choose a work directory for this intermediate cut")
    if work.parent.parent.name == "projects" or (work.parent/"scenes.json").exists():
        parser.error("Project reels require a Studio storyboard. Use reel-plan board and render-reel SLUG.")
    output = work/"reel.mp4"
    if output.exists():
        parser.error("Use a fresh work directory to preserve the existing cut")
    plan = json.loads(args.plan.read_text())
    if args.video.is_dir():
        # The paired working source has fixed panels. Never reuse a flattened bubble box.
        tracks = json.loads((args.video / "tracks.json").read_text())
        args.video = args.video / "paired.mp4"
        for view in plan["views"].values():
            if view["kind"] == "bubble":
                view["crop"] = tracks["views"]["presenter"]["crop"]
            elif view["kind"] == "screen":
                view.setdefault("crop", tracks["views"]["display"]["crop"])
                check_box(view["crop"], 1920, 1080)
        print("Check the paired camera and newly visible screen areas before cut approval.")
    colors = json.loads(args.brand.read_text())["colors"]
    for key in ("accent", "primary", "background", "text"):
        if not re.fullmatch("#[0-9a-fA-F]{6}", colors[key]):
            raise ValueError("Invalid brand color")
    words = shorts.load_words(args.words)
    probe = json.loads(subprocess.check_output([args.tools/"ffprobe", "-v", "error",
        "-show_entries", "stream=width,height,codec_type,duration", "-of", "json", args.video]))
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    duration = float(next(s for s in probe["streams"] if s["codec_type"] == "audio")["duration"])
    if abs(float(video["duration"])-duration) > .2:
        raise ValueError("Use a synchronized input")
    if plan.get("version") != 1:
        parser.error("Use the storyboard workflow for version 2 plans")
    shots = compile_shots(plan, words, duration, video["width"], video["height"])
    ass = captions(plan, words, duration, colors)
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        folder = Path(tmp)
        (folder/"cap.ass").write_text(ass)
        render(args, folder, colors, shots, duration)
        output.hardlink_to(folder/"cut.mp4")
    print(f"Working cut ready for review at {output}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, IndexError, StopIteration, TypeError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Check the scene plan, timed words and input media. {exc}")
