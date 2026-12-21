"""Reads project folders in the workspace and works out where each one is."""
import os
import re

from . import approvals

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

STAGE_LABELS = {
    "planning": "Planning (no brief yet)",
    "writing": "Brief done, script being written",
    "script-approval": "Waiting for your OK on the script",
    "recording-editing": "Script approved: record and edit",
    "cut-approval": "Waiting for your OK on the cut",
    "ready-to-publish": "Cut approved: ready to publish",
    "published": "Published",
}


def projects_dir(ws):
    return os.path.join(ws, "projects")


def project_path(ws, slug):
    """Folder for a project, or None if the name isn't a valid slug or doesn't exist."""
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        return None
    p = os.path.join(projects_dir(ws), slug)
    return p if os.path.isdir(p) else None


def safe_file(proj, rel):
    """Absolute path of a file inside the project folder, or None. Blocks .. and symlink escapes."""
    if not rel or rel.startswith("/") or "\x00" in rel:
        return None
    full = os.path.realpath(os.path.join(proj, rel))
    root = os.path.realpath(proj)
    if os.path.commonpath([root, full]) != root or not os.path.isfile(full):
        return None
    return full


def final_requested(proj, cut_status):
    """True if the creator asked for the final render after the latest cut approval (and it still stands)."""
    if cut_status != "approved":
        return False
    asked = False
    for e in approvals.load(proj)["events"]:
        if e.get("type") == "render-final":
            asked = True
        elif e.get("type") == "approve" and e.get("kind") == "cut":
            asked = False
    return asked


def info(ws, slug):
    proj = project_path(ws, slug)
    if proj is None:
        return None
    has = lambda n: os.path.isfile(os.path.join(proj, n))  # noqa: E731
    cards = {k: approvals.status(proj, k) for k in approvals.CARDS}
    if has("published"):
        stage = "published"
    elif has("script.md"):
        if cards["script"] != "approved":
            stage = "script-approval"
        elif not has("exports/preview.mp4"):
            stage = "recording-editing"
        elif cards["cut"] != "approved":
            stage = "cut-approval"
        else:
            stage = "ready-to-publish"
    else:
        stage = "writing" if has("brief.md") else "planning"
    waiting = []
    if stage != "published":
        if cards["script"] in ("waiting", "stale"):
            waiting.append("script")
        if cards["script"] == "approved" and cards["cut"] in ("waiting", "stale"):
            waiting.append("cut")
    return {
        "slug": slug, "stage": stage, "stage_label": STAGE_LABELS[stage],
        "cards": cards, "waiting_on_you": waiting,
        "final_requested": final_requested(proj, cards["cut"]),
    }


def list_all(ws):
    base = projects_dir(ws)
    if not os.path.isdir(base):
        return []
    out = []
    for name in sorted(os.listdir(base)):
        i = info(ws, name) if SLUG_RE.match(name) else None
        if i:
            out.append(i)
    return out
