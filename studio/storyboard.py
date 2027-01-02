"""The exact inputs and review frames covered by a storyboard decision."""
import json
from pathlib import Path
import re

from . import approvals

MANIFEST = "work/storyboard.json"
MEASURES = "work/measurements.json"


def inside(root, name):
    path = (root/name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Choose a file inside the reel project")
    return path


def inputs(root, analysis):
    paths = [*analysis["tracks"].values(), analysis["audio"], analysis["transcript"]]
    files = {n: approvals.sha256_file(inside(root,n)) for n in paths}
    for key in ("profile.yaml","brand.json"):
        files["profile/"+key] = approvals.sha256_file(root.parent.parent/"profile"/key)
    return files


def revision(root):
    analysis = json.loads(inside(root, MEASURES).read_text())
    files = inputs(root,analysis)
    if files != analysis["fingerprints"]:
        raise ValueError("Inputs changed. Measure again before preparing shots.")
    for rel in (MEASURES,"scenes.json","script.md"):
        files[rel] = approvals.sha256_file(inside(root,rel))
    return files


def details(proj):
    root = Path(proj).resolve()
    try:
        data = json.loads(inside(root,MANIFEST).read_text())
        if not 1 <= len(data["shots"]) <= 120 or data["inputs"] != revision(root):
            return None
        for shot in data["shots"]:
            if not re.fullmatch(r"work/board-[a-zA-Z0-9_-]+/\d+\.png", shot["image"]):
                return None
            if approvals.sha256_file(inside(root,shot["image"])) != shot["sha"]:
                return None
        return data
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        return None


def ready(proj):
    return approvals.status(proj, "script") == "approved" and details(proj) is not None


def current_cut(proj):
    if not (Path(proj)/MANIFEST).exists():
        return not (Path(proj)/"scenes.json").exists()
    rec = approvals._read_record(proj,"work/reel-render.json")
    return (approvals.status(proj,"storyboard") == "approved"
            and rec.get("board") == approvals.sha256_file(Path(proj)/MANIFEST)
            and rec.get("video") is not None and rec["video"] == approvals.preview_source(proj))
