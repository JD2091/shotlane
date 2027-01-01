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
    "quality-check": "Waiting for the quality check",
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


def project_of(path, ws):
    """The ShotLane project folder this file is in (it doesn't have to exist yet), or None.

    Looks at the place the file is listed in and, for a link, at the place it points to. A folder that is only
    called "projects" doesn't count: it has to be the workspace's, or sit next to an inbox/.
    """
    folder, name = os.path.split(os.path.abspath(path))
    for p in (os.path.join(os.path.realpath(folder), name), os.path.realpath(path)):
        proj = os.path.dirname(p)
        while proj != os.path.dirname(proj):
            base = os.path.dirname(proj)
            root = os.path.dirname(base)
            if os.path.basename(base) == "projects" and SLUG_RE.match(os.path.basename(proj)) and (
                    root == os.path.realpath(ws) or os.path.isdir(os.path.join(root, "inbox"))):
                return proj
            proj = base
    return None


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


def final_problem(proj, source):
    """Why a final may not be made from this file yet, in plain words, or None if it may."""
    name = os.path.basename(proj)
    st = approvals.status(proj, "cut")
    if st == "not-ready":
        if approvals.waiting_for_check(proj):
            return "the preview of '%s' hasn't been through the quality check yet. After that, approve it in the Studio." % name
        return "'%s' has no up-to-date preview yet. Make the preview first, then check it and approve it in the Studio." % name
    if st == "stale":
        return "something in '%s' changed after the cut was approved. Look at it in the Studio and approve it again." % name
    if st == "changes-requested":
        return "changes were asked for on the cut of '%s'. Make them, then approve the new cut in the Studio." % name
    if st != "approved":
        return "the cut of '%s' isn't approved yet. Look at it in the Studio and approve it there first." % name
    if not final_requested(proj, st):
        return "the cut of '%s' is approved, but \"Render final\" hasn't been clicked in the Studio yet." % name
    made_from = approvals.preview_source(proj)
    if made_from is None:
        return "I don't know which file the approved preview of '%s' was made from. Make the preview again, then check it and approve it in the Studio." % name
    if made_from != approvals.sha256_file(source):
        return "this isn't the video the approved preview of '%s' was made from, or it changed since. Make a new preview from it, then check it and approve it in the Studio." % name
    return None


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
        elif cards["cut"] == "not-ready":
            stage = "quality-check" if approvals.waiting_for_check(proj) else "recording-editing"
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
