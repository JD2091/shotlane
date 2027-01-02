"""Prepare a private, synchronized Cap excerpt for the ShotLane reel editor."""
import argparse
import io
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

FALLBACK = ("Use a reviewed Cap export instead. In the Shorts editor select the camera "
            "box manually and recheck it at each zoom.")


class InputError(ValueError):
    """Correctable request, independent of whether the Cap project is supported."""


def require(ok, reason, error=ValueError):
    if not ok:
        raise error(reason)


def inside(root, name):
    path = (root / name).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file(), "Invalid project file.")
    return path


def read_project(root):
    meta, config = [json.loads(inside(root, name).read_text())
                    for name in ("recording-meta.json", "project-config.json")]
    timeline = config["timeline"]
    require(meta["status"]["status"] == "Complete" and
            len(meta["segments"]) == len(timeline["segments"]) == len(config["clips"]) == 1,
            "This needs one completed, continuous recording.")
    edit = timeline["segments"][0]
    require(edit["recordingSegment"] == 0 and edit["start"] == 0 and edit["timescale"] == 1
            and config["clips"][0]["offsetsAutoCalculated"] is True,
            "This recording was edited or retimed.")
    require(not any(v for k, v in timeline.items() if k not in ("segments", "zoomSegments"))
            and not config["annotations"] and config["background"]["crop"] is None
            and config["camera"]["hide"] is False and config["audio"]["mute"] is False
            and config["audio"]["micVolumeDb"] == 0,
            "The export must preserve the project's masks, hidden tracks or edits.")
    segment = meta["segments"][0]
    require(not segment.get("system_audio") and all(segment.get(k) for k in ("display","camera","mic")),
            "Expected separate screen, camera and microphone tracks only.")
    paths = {k: inside(root, segment[k]["path"]) for k in ("display", "camera", "mic")}
    require(len(set(paths.values())) == 3, "The tracks must be distinct.")
    clock = json.loads(inside(root, paths["display"].parent / "start-times.json").read_text())
    offsets = {}
    for k in paths:
        require(abs(clock[k] - segment[k]["start_time"]) < .001, "Track clocks disagree.")
        offsets[k] = clock["display"] - clock[k]
    saved = config["clips"][0]["offsets"]
    require(abs(saved["camera"]) < .001 and abs(saved["mic"] - offsets["mic"]) < .001,
            "Custom track alignment needs the export.")
    return paths, offsets, edit["end"], config["camera"]["mirror"]


def probe(tools, path, kind):
    data = json.loads(subprocess.check_output([tools/"ffprobe", "-v", "error", "-show_streams",
                                               "-show_format", "-of", "json", path]))
    stream, = data["streams"]
    require(stream["codec_type"] == kind, "Unexpected media stream.")
    return float(data["format"]["duration"])


def verify_excerpt(tools, path, frames):
    info = json.loads(subprocess.check_output([
        tools/"ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,nb_frames",
        "-of", "json", path]))
    video, audio = info["streams"]
    require(video["codec_type"] == "video" and audio["codec_type"] == "audio"
            and int(video["nb_frames"]) == frames
            and abs(float(video["duration"]) - frames/30) < .001
            and abs(float(audio["duration"]) - frames/30) < 1/30,
            "The excerpt lost frames or sound.")


def person_camera(ff, path, start, frames, mirror, output):
    # No raw camera frames on disk. Replace the room, even when Cap's blur is off.
    import Foundation
    import Quartz as q
    import Vision
    import objc
    request = Vision.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None)
    request.setOutputPixelFormat_(q.kCVPixelFormatType_OneComponent8)
    request.setQualityLevel_(Vision.VNGeneratePersonSegmentationRequestQualityLevelBalanced)
    vf = "fps=30:start_time=0,crop=trunc(min(iw/4\\,ih/3))*4:trunc(min(iw/4\\,ih/3))*3,scale=960:720"
    if mirror:
        vf += ",hflip"
    decode = [ff, "-v","error","-ss",str(start),"-i",path,"-vf",vf,"-frames:v",str(frames),
              "-pix_fmt","rgb24","-f","rawvideo","-"]
    encode = [ff,"-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x720","-r","30",
              "-i","-","-c:v","libx264","-preset","veryfast","-crf","15","-pix_fmt","yuv420p",output]
    with subprocess.Popen(decode, stdout=subprocess.PIPE) as reader, subprocess.Popen(
            encode, stdin=subprocess.PIPE) as writer:
        visible = 0
        for _ in range(frames):
            data = reader.stdout.read(960*720*3)
            require(len(data) == 960*720*3, "Camera ended early.")
            with objc.autorelease_pool():
                frame = Image.frombytes("RGB", (960,720), data)
                buf = io.BytesIO()
                frame.resize((512,384)).save(buf, "JPEG", quality=90)
                raw = Foundation.NSData.dataWithBytes_length_(buf.getvalue(), buf.tell())
                handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(raw, None)
                ok, _err = handler.performRequests_error_([request], None)
                require(ok and request.results(), "Apple Vision could not protect the camera background.")
                pixel = request.results()[0].pixelBuffer()
                require(q.CVPixelBufferLockBaseAddress(pixel, 1) == 0, "Cannot read privacy mask.")
                try:
                    w, h = q.CVPixelBufferGetWidth(pixel), q.CVPixelBufferGetHeight(pixel)
                    stride = q.CVPixelBufferGetBytesPerRow(pixel)
                    data = q.CVPixelBufferGetBaseAddress(pixel).as_buffer(stride*h)
                    mask = Image.frombytes("L", (w,h), bytes(data), "raw", "L", stride)
                finally:
                    q.CVPixelBufferUnlockBaseAddress(pixel, 1)
                mask = mask.point(lambda v: 255 if v >= 210 else 0).filter(ImageFilter.MinFilter(3))
                visible += bool(mask.getbbox())
                safe = Image.new("RGB", frame.size, "#0b1220")
                safe.paste(frame, mask=mask.resize(frame.size, Image.Resampling.BILINEAR))
                writer.stdin.write(safe.crop((120,0,840,720)).tobytes())
        writer.stdin.close()
        require(reader.wait() == writer.wait() == 0 and visible, "No usable camera picture.")


def prepare(args):
    root = args.project.resolve()
    require(root.is_dir() and root.suffix == ".cap", "No Cap project found.")
    work = args.work.resolve()
    require(work.name == "work" and not work.is_relative_to(root)
            and not set(work.parts).intersection(("raw","inbox","exports")), "Choose a project work folder.", InputError)
    dest = work/"cap"
    require(not dest.exists(), "Use a fresh work folder to keep the previous review.", InputError)
    paths, offsets, end, mirror = read_project(root)
    duration = {k: probe(args.tools,p,"audio" if k == "mic" else "video") for k,p in paths.items()}
    require(abs(duration["display"]-end) < .05 and all(
        abs(duration[k]-offsets[k]-end) < .2 for k in paths), "Trimmed or mismatched tracks.")
    frames = round(args.seconds*30)
    starts = {k: args.start + offsets[k] for k in paths}
    require(0 < frames <= 5400 and all(0 <= starts[k] <= duration[k]-frames/30 for k in paths),
            "Choose up to 180 seconds inside the overlapping tracks.", InputError)
    screen = "fps=30:start_time=0,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1"
    for box in args.hide:
        try:
            x, y, w, h = map(int, box.split(","))
        except ValueError as exc:
            raise InputError("Supply a screen mask as X,Y,W,H in pixels.") from exc
        require(min(x,y)>=0 and min(w,h)>0 and x+w<=1920 and y+h<=1080, "Invalid screen mask.", InputError)
        screen += f",drawbox=x={x}:y={y}:w={w}:h={h}:color=black:t=fill"
    work.mkdir(parents=True, exist_ok=True)
    ff = args.tools/"ffmpeg"
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        stage = Path(tmp)
        camera = stage/"camera.mp4"
        person_camera(ff, paths["camera"], starts["camera"], frames, mirror, camera)
        graph = (f"[0:v]{screen}[screen];[1:v]pad=720:1080:0:180[face];"
                 "[screen][face]hstack=shortest=1[out]")
        subprocess.run([ff,"-v","error","-ss",str(starts["display"]),"-i",paths["display"],
                        "-i",camera,"-ss",str(starts["mic"]),"-i",paths["mic"],"-filter_complex",graph,
                        "-map","[out]","-map","2:a:0","-map_metadata","-1","-t",str(frames/30),
                        "-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",
                        "-c:a","aac","-b:a","160k","-movflags","+faststart",stage/"paired.mp4"],check=True)
        camera.unlink()
        # A phone-sized review of the framing, not a publishable export.
        preview = ("[0:v]split[face][screen];"
                   "[face]crop=720:720:1920:180,scale=420:420,pad=540:420:60:0:color=0x0b1220[top];"
                   "[screen]crop=1080:1080:420:0,scale=540:540[bottom];"
                   "[top][bottom]vstack[out]")
        subprocess.run([ff, "-v", "error", "-i", stage/"paired.mp4", "-filter_complex", preview,
                        "-map", "[out]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "17", "-c:a", "copy", "-movflags", "+faststart", stage/"review.mp4"],
                       check=True)
        for name in ("paired.mp4", "review.mp4"):
            verify_excerpt(args.tools, stage/name, frames)
        views = {"presenter":{"kind":"bubble","crop":[1920,180,720,720]},
                 "display":{"kind":"screen","crop":[0,0,1920,1080],"blur":[]}}
        (stage/"tracks.json").write_text(json.dumps(dict(views=views, start=args.start, seconds=frames/30,
            offsets=offsets, masks=args.hide, review_required=True), indent=2))
        stage.rename(dest)
    print(f"Private working source: {dest/'paired.mp4'}")
    print("Check review.mp4 for phone framing and paired.mp4 for the full display. ")
    print("Review the whole screen and camera before use. Background replaced. Cap zoom, cursor effects "
          "and audio enhancement omitted. Check sync and cover newly visible details.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="prepare-cap", description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--tools", type=Path, required=True, help=argparse.SUPPRESS)
    parser.add_argument("--start", type=float, default=0, help="seconds on the display clock")
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--hide", action="append", default=[], help="cover X,Y,W,H on the 1920x1080 panel")
    try:
        prepare(parser.parse_args())
    except InputError as exc:
        parser.error(str(exc))
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError,
            ImportError, OverflowError, subprocess.SubprocessError) as exc:
        parser.error(f"{exc} {FALLBACK}")
