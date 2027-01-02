"""Measure local footage, check a scene plan, prepare stills or render an approved board."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BIN = Path(__file__).resolve().parent
sys.path[:0] = [str(BIN),str(BIN.parent)]
from studio import approvals, projects, storyboard
import _measure
import _reel
import _scene_rules


def measure(args, root, profile):
    zoom, camera_size, allowed, terms = _measure.settings(profile)
    if (root/args.video).is_dir():
        args.video = str(Path(args.video)/"paired.mp4")
    tracks = {"main":args.video}
    for item in args.track:
        name, path = item.split("=",1)
        if name in tracks or not re.fullmatch("[a-z][a-z0-9_-]*", name):
            raise ValueError("Give each track a unique name")
        tracks[name] = path
    analysis = dict(tracks=tracks, audio=args.voice or args.video, transcript=args.words)
    analysis["fingerprints"] = storyboard.inputs(root,analysis)
    analysis.update(_measure.transcript(root/args.words))
    analysis["duration"] = _measure.probe(args.tools, root/analysis["audio"], "audio")
    analysis["videos"] = {k:_measure.inspect_video(args.tools, root/n, terms, zoom)
                          for k,n in tracks.items()}
    if analysis["fingerprints"] != storyboard.inputs(root,analysis):
        raise ValueError("The source changed during measurement. Please try again.")
    for key, name in tracks.items():
        file = Path(name)
        if file.name == "paired.mp4" and (root/file.parent/"tracks.json").exists():
            layout = str(file.parent/"tracks.json")
            panels = json.loads(storyboard.inside(root,layout).read_text())["views"]
            video = analysis["videos"][key]
            if (video["width"],video["height"]) != (2640,1080):
                raise ValueError("Check the paired source dimensions")
            if (panels["presenter"]["crop"] != [1920,180,720,720] or
                    panels["display"]["crop"] != [0,0,1920,1080]):
                raise ValueError("Check the paired source panels")
            video.update(camera=panels["presenter"]["crop"],screen=panels["display"]["crop"],paired=True)
    main = analysis["videos"]["main"]
    kind = args.type or (1 if main["faces"] and 1 in allowed else 6 if 6 in allowed else 1)
    if kind not in allowed:
        raise ValueError("This type is disabled by the profile")
    approvals._write_record(root,storyboard.MEASURES,analysis)
    views = {"screen":{"kind":"screen","crop":main["screen"],"blur":main["blur"]}}
    if kind == 1 and "camera" in main:
        views["camera"] = {"kind":"bubble","crop":main["camera"]}
    shots = [{"view":"camera" if "camera" in views else "screen","word":0}]
    # Suggest transitions on a pause or visible change, always anchored to speech.
    previous = 0
    for line in analysis["lines"][1:]:
        t = analysis["words"][line["word"]]["s"]
        if 2 <= t-previous and t <= analysis["duration"]-2 and "camera" in views:
            if len(shots) == 1 or any(abs(change-t)<1 for change in main["changes"]):
                shots.append({"word":line["word"], "view":"screen" if shots[-1]["view"]=="camera" else "camera"})
                previous = t
    plan = dict(version=2,type=kind,title=[args.title],views=views,shots=shots)
    draft = root/"scenes.json"
    if draft.exists():
        draft = root/"work/scenes.suggested.json"
    approvals._write_record(root,str(draft.relative_to(root)),plan)
    print(f"Review {draft.name} and work/measurements.json. Check masks, camera bounds and text size.")
    for key, data in analysis["videos"].items():
        print(f"{key}: {len(data['changes'])} screen changes, {len(data['blur'])} suggested masks.")


def prepare(args, root, profile):
    files = storyboard.revision(root)
    plan = json.loads((root/"scenes.json").read_text())
    analysis = json.loads((root/storyboard.MEASURES).read_text())
    args.tracks = {k:storyboard.inside(root,n) for k,n in analysis["tracks"].items()}
    args.audio = storyboard.inside(root,analysis["audio"])
    args.video = args.tracks["main"]
    args.brand = profile/"brand.json"
    colors = json.loads(args.brand.read_text())["colors"]
    defaults = dict(accent="#94a3b8",primary="#475569",background="#111827",text="#f9fafb")
    for key, default in defaults.items():
        colors[key] = colors.get(key) or default
        if not re.fullmatch("#[0-9a-fA-F]{6}",colors[key]):
            raise ValueError("Check the brand colors")
    _,size,allowed,_ = _measure.settings(profile)
    if plan["type"] not in allowed:
        raise ValueError("Choose a type allowed by your profile")
    _scene_rules.resolve(plan,analysis,size)
    words, seconds = analysis["words"], analysis["duration"]
    shots = _reel.compile_shots(plan,words,seconds,0,0,analysis["videos"])
    subtitles = _reel.captions(plan,words,seconds,colors)
    return files, colors, seconds, shots, subtitles, words


def board(args, root, prepared):
    files, colors, seconds, shots, subtitles, words = prepared
    if approvals.status(root,"script") != "approved":
        raise ValueError("Approve the script before reviewing the storyboard.")
    entries = []
    with tempfile.TemporaryDirectory(dir=root/"work") as tmp:
        staging = Path(tmp)
        for i, (start,end,view) in enumerate(shots):
            folder = staging/str(i)
            folder.mkdir()
            (folder/"cap.ass").write_text(subtitles)
            _reel.render(args,folder,colors,[(start,end,view)],seconds,still=start+.75*(end-start))
            image = staging/f"{i}.png"
            (folder/"still.png").rename(image)
            line = " ".join(w["w"] for w in words if start <= w["s"] < end)
            entries.append(dict(kind=view["kind"],seconds=round(end-start,2),
                sha=approvals.sha256_file(image),description=line,source=view.get("source",""),
                working=view.get("working",""),warning=(
                    f"Review {len(view['blur'])} privacy masks and check small text." if view.get("blur")
                    else "Check the screen for private details and small text." if view["kind"]=="screen" else "")))
        if files != storyboard.revision(root) or approvals.status(root,"script") != "approved":
            raise ValueError("Inputs changed. Rebuild the storyboard.")
        dest = Path(tempfile.mkdtemp(prefix="board-",dir=root/"work"))
        for i,item in enumerate(entries):
            image = dest/f"{i}.png"
            (staging/image.name).rename(image)
            item["image"] = str(image.relative_to(root))
        approvals._write_record(root,storyboard.MANIFEST,dict(inputs=files,shots=entries))
    print(f"Review all {len(entries)} shots in Studio before rendering.")


def render(args,root,prepared):
    files, colors, seconds, shots, subtitles, _ = prepared
    manifest = root/storyboard.MANIFEST
    if approvals.status(root,"storyboard") != "approved":
        raise ValueError("Approve the current storyboard in Studio before rendering.")
    digest = approvals.sha256_file(manifest)
    with tempfile.TemporaryDirectory(dir=root/"work") as tmp:
        folder = Path(tmp)
        (folder/"cap.ass").write_text(subtitles)
        _reel.render(args,folder,colors,shots,seconds)
        if (files != storyboard.revision(root) or digest != approvals.sha256_file(manifest)
                or approvals.status(root,"storyboard") != "approved"):
            raise ValueError("Approval changed while rendering. Review the shots again.")
        cut = folder/"cut.mp4"
        sha = approvals.sha256_file(cut)
        out = root/"work"/f"reel-{sha[:16]}.mp4"
        if not out.exists():
            out.hardlink_to(cut)
        if out.is_symlink() or sha != approvals.sha256_file(out):
            raise ValueError("The destination changed. Keep the previous cut safe.")
        approvals._write_record(root,"work/reel-render.json",dict(board=digest,video=sha,file=out.name))
        print(f"Working cut ready at {out}. Make a preview for the quality check.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("workspace","tools"):
        parser.add_argument("--"+name, type=Path, required=True, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command",required=True)
    for action in ("measure","check","board","render"):
        cmd = sub.add_parser(action)
        cmd.add_argument("slug")
        if action == "measure":
            cmd.add_argument("video",help="Project-relative synchronized video")
            cmd.add_argument("words",help="Project-relative timed words JSON")
            cmd.add_argument("--title",required=True)
            cmd.add_argument("--type",type=int,choices=[1,6])
            cmd.add_argument("--track",action="append",default=[],help="name=path, synchronized video")
            cmd.add_argument("--voice",help="Project-relative replacement audio")
    args = parser.parse_args()
    ws = args.workspace.resolve()
    project = projects.project_path(ws,args.slug)
    if not project or Path(project).resolve() != ws/"projects"/args.slug:
        raise ValueError("Choose an existing project")
    root = Path(project).resolve()
    if (root/"work").is_symlink():
        raise ValueError("Use a project with its own work folder")
    if args.command == "measure":
        measure(args,root,ws/"profile")
        return
    prepared = prepare(args,root,ws/"profile")
    if args.command == "check":
        print(f"{len(prepared[3])} shots checked. Review privacy and readability in Studio.")
    elif args.command == "board":
        board(args,root,prepared)
    else:
        render(args,root,prepared)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, LookupError, TypeError, AttributeError, ArithmeticError,
            subprocess.CalledProcessError) as exc:
        sys.exit(f"Could not prepare the reel. {exc}")
