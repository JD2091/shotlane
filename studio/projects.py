"""Reads project folders in the workspace and works out where each one is."""
import json
import os
import re
from datetime import datetime

from . import approvals

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

STAGE_LABELS = {
    "planning": "Planning (no brief yet)",
    "writing": "Brief done, script being written",
    "script-approval": "Waiting for your OK on the script",
    "recording-editing": "Script approved: record and edit",
    "quality-check": "Waiting for the quality check",
    "storyboard": "Review your storyboard",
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
        elif cards["storyboard"] in ("waiting","stale","changes-requested"):
            stage = "storyboard"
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
        if cards["storyboard"] in ("waiting", "stale"):
            waiting.append("storyboard")
        if cards["script"] == "approved" and cards["cut"] in ("waiting", "stale"):
            waiting.append("cut")
    return {
        "slug": slug, "stage": stage, "stage_label": STAGE_LABELS[stage],
        "cards": cards, "waiting_on_you": waiting,
        "final_requested": final_requested(proj, cards["cut"]),
    }


def _files_in(folder):
    """Names of the normal files in a folder, without hidden ones like .DS_Store."""
    try:
        return sorted(n for n in os.listdir(folder) if not n.startswith(".") and os.path.isfile(os.path.join(folder, n)))
    except OSError:
        return []


def _finals(proj):
    """Final videos as {name: time made}. The preview and the video version of a GIF are not finals."""
    folder = os.path.join(proj, "exports")
    names = _files_in(folder)
    return {n: os.stat(os.path.join(folder, n)).st_mtime for n in names
            if n.lower().endswith((".mp4", ".mov")) and n != "preview.mp4" and os.path.splitext(n)[0] + ".gif" not in names}


def _render_clicked_at(proj):
    at = 0.0
    for e in approvals.load(proj)["events"]:
        if e.get("type") == "render-final":
            try:
                at = datetime.strptime(str(e.get("at")), "%Y-%m-%dT%H:%M:%S%z").timestamp()
            except ValueError:
                at = 0.0
    return at


def clips_of(ws, slug):
    """Projects that pick-clips made from a recording of this project."""
    root = os.path.realpath(os.path.join(projects_dir(ws), slug))
    found = []
    for name in sorted(os.listdir(projects_dir(ws))):
        clip = project_path(ws, name)
        if clip is None or name == slug:
            continue
        try:
            with open(os.path.join(clip, "clip.plan.json"), encoding="utf-8") as f:
                sources = json.load(f).get("sources", [])
            if any(os.path.realpath(os.path.join(clip, x)).startswith(root + os.sep) for x in sources):
                found.append(name)
        except (OSError, ValueError, AttributeError, TypeError):
            continue
    return found


def next_step(ws, slug):
    """What is done, what is missing and the one next step. Only reads. None if there is no such project.

    who is "creator", "Claude" or "nobody". It sees which files exist, not how good they are.
    """
    proj = project_path(ws, slug)
    if proj is None:
        return None
    d = info(ws, slug)
    cut, script = d["cards"]["cut"], d["cards"]["script"]
    has = lambda n: os.path.isfile(os.path.join(proj, n))  # noqa: E731
    notes = []

    def answer(step, who, text, skill="", done=(), missing=()):
        return {"slug": slug, "step": step, "who": who, "next": text, "skill": skill,
                "done": list(done), "missing": list(missing), "notes": notes}

    if has("published"):
        return answer("nothing", "nobody", "Nothing. This video is published.", done=["everything"])

    # A long recording that pick-clips has listed, with no video of its own
    if has("work/lines.txt") and not has("script.md") and not has("brief.md"):
        clips = clips_of(ws, slug)
        open_clips = [c for c in clips if not os.path.isfile(os.path.join(project_path(ws, c), "published"))]
        if clips:
            notes.append("Shorts made from this recording: %s." % ", ".join(clips))
        if open_clips:
            return answer("finish-shorts", "Claude", "Finish the Shorts made from this recording (look at each one by name), or pick more moments.", "shorts", ["list of what is said"], ["Shorts"])
        return answer("pick-shorts", "creator", "Choose %smoments for Shorts. Claude suggests them from the recording." % ("more " if clips else "the "), "shorts", ["list of what is said"], ["choice of moments"])

    if script == "approved" and has("scenes.json"):
        board = d["cards"]["storyboard"]
        if board in ("waiting","stale"):
            return answer("storyboard","creator","Check each shot in Studio and approve or request changes.","review",["approved script","shot stills"],["storyboard approval"])
        if board != "approved":
            note = approvals.last_comment(proj,"storyboard")[0]
            return answer("storyboard","Claude","Prepare the storyboard for review. " + note,"reel",["approved script"],["storyboard"])
        from . import storyboard
        if not storyboard.current_cut(proj):
            return answer("reel","Claude","Render the approved storyboard and prepare its preview.","reel",["approved script","approved storyboard"],["preview"])

    raw = _files_in(os.path.join(proj, "raw")) or _files_in(os.path.join(ws, "archive", slug, "raw"))
    clip, preview = has("clip.plan.json"), approvals.has_preview(proj)
    finals, clicked = _finals(proj), d["final_requested"]
    final_ok = clicked and any(t >= _render_clicked_at(proj) for t in finals.values())

    steps = []   # (name, label, is it done)
    if not clip and (has("brief.md") or not has("script.md")):
        steps.append(("brief", "brief", has("brief.md")))
    steps += [("script", "script", has("script.md")), ("script-ok", "the creator's OK on the script", script == "approved")]
    if not clip and not preview:
        steps.append(("recording", "recording", bool(raw)))
    steps += [("preview", "preview", preview), ("check", "quality check", preview and cut != "not-ready"),
              ("cut-ok", "the creator's OK on the cut", cut == "approved"), ("render-click", "the creator's click on Render final", clicked),
              ("final", "final video", final_ok), ("publish-text", "post text", has("publish.md")),
              ("thumbnails", "thumbnails", bool(_files_in(os.path.join(proj, "thumbnails")))), ("post", "posted", False)]
    step = next(name for name, _, ok in steps if not ok)

    if approvals.damaged(proj):
        notes.append("approvals.json can't be read, so earlier approvals don't count. Don't repair it by hand: the creator approves again.")
    if finals and not final_ok:
        notes.append("exports/ already has %s, but it isn't the final of an approved cut (made without one, or before the last change). Don't post it." % ", ".join(finals))

    who, skill = "Claude", ""
    if step in ("script-ok", "cut-ok"):
        kind = "script" if step == "script-ok" else "cut"
        state = d["cards"][kind]
        if state == "changes-requested":
            skill = ("shorts" if clip else "writer") if kind == "script" else "editor"
            text = "Make the changes the creator asked for on the %s. Then they look at it again." % kind
            notes.append("The creator's note: " + " ".join(approvals.last_comment(proj, kind)[0].split()))
        else:
            who, skill = "creator", "review"
            text = "Look at the %s in the Studio and approve it, or ask for changes." % kind
            if state == "stale":
                text = "Something changed after the %s was approved. Look at it in the Studio and approve it again." % kind
    elif step == "brief":
        skill, text = "director", "Write the brief. If this is one long recording to make Shorts from, use the shorts skill instead."
    elif step == "script":
        skill, text = "writer", "Finish the draft: pick the hook and fill the blanks, then save it as the script." if has("script.draft.md") else "Write the script."
    elif step == "recording":
        who, skill, text = "creator", "new-video", "Record the video and put the file in the inbox folder. The Studio has a teleprompter for the script."
        if _files_in(os.path.join(ws, "inbox")):
            notes.append("There are files in the inbox. If they are for this video, bring them in with the new-video skill.")
    elif step == "preview":
        skill, text = "editor", "Edit the video and make the preview."
        if has("exports/preview.mp4"):
            notes.append("There is an older preview. takes.md was changed after it, so the cut has to be made again.")
        if any(n.lower().endswith(".gif") for n in _files_in(os.path.join(proj, "exports"))):
            notes.append("exports/ has a GIF. A GIF gets no preview or approval, so if the GIF is the whole project, go on with the publisher skill.")
    elif step == "check":
        skill, text = "critic", "Check the preview and write qa.md. The cut card appears after that."
    elif step == "render-click":
        who, skill, text = "creator", "review", "Click Render final in the Studio."
    elif step == "final":
        skill, text = "review", "Make the final with export, from the same file as the preview."
    elif step == "publish-text":
        skill, text = "publisher", "Write the post text (publish.md)."
    elif step == "thumbnails":
        skill, text = "publisher", "Make the thumbnails."
    else:
        who, skill, text = "creator", "publisher", "Post the video yourself, then tell Claude it is posted."
    return answer(step, who, text, skill, [lb for _, lb, ok in steps if ok], [lb for _, lb, ok in steps if not ok])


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
