"""Approvals for the Studio.

An approval records the SHA-256 of every file the creator reviewed. If any of those files
changes afterwards (or a new one joins the card), the approval no longer counts and the
card comes back. Everything is stored in <project>/approvals.json.
"""
import hashlib
import json
import os
import re
import threading
import time

# What each card shows. The first file must exist for the card to appear.
# Other files are included when they exist. The cut card also needs a finished quality check (see card_files).
CARDS = {
    "script": {"title": "Script", "files": ["script.md", "shotlist.md"]},
    "storyboard": {"title": "Storyboard", "files": ["work/storyboard.json"]},
    "cut": {"title": "Cut", "files": ["exports/preview.mp4", "takes.md", "qa.md", "script.md", "credits.md"]},
}

# takes.md (written by find-takes --pick) ends with the edit plan it describes. It belongs on the
# card only while that plan is unchanged: a later cut (cut-plan --keep, a new project route) makes it old.
PLAN_LINE = re.compile(r"<!-- plan: (\S+) sha256:([0-9a-f]{64}) -->\s*$")

# Written by the scripts, in work/: what the preview was made from (export --preview), and which preview
# the quality check finished on (critic-checks).
PREVIEW_RECORD = "work/preview.json"
CHECK_RECORD = "work/checked.json"

_lock = threading.Lock()
_hash_cache = {}


def sha256_file(path):
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size)
    if key in _hash_cache:
        return _hash_cache[key]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    _hash_cache[key] = h.hexdigest()
    return _hash_cache[key]


def takes_current(proj):
    """True if takes.md still describes the edit plan it names (inside the project, same checksum)."""
    try:
        with open(os.path.join(proj, "takes.md"), "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 1024))
            tail = f.read().decode("utf-8", "replace")
    except OSError:
        return False
    m = PLAN_LINE.search(tail)
    if not m:
        return False
    root = os.path.realpath(proj)
    plan = os.path.realpath(os.path.join(root, m.group(1)))
    if not plan.startswith(root + os.sep) or not os.path.isfile(plan):
        return False
    return sha256_file(plan) == m.group(2)


def _read_record(proj, rel):
    try:
        with open(os.path.join(proj, rel), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_record(proj, rel, data):
    path = os.path.join(proj, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(path + ".part", path)


def mark_preview(proj, source, source_sha):
    """Remember which file exports/preview.mp4 was made from. source_sha is from before the export started."""
    _write_record(proj, PREVIEW_RECORD, {
        "version": 1, "preview": sha256_file(os.path.join(proj, CARDS["cut"]["files"][0])),
        "source": os.path.realpath(source), "source_sha256": source_sha})


def preview_source(proj):
    """SHA-256 of the file the current preview was made from, or None if that isn't known."""
    rec = _read_record(proj, PREVIEW_RECORD)
    try:
        same = rec.get("preview") == sha256_file(os.path.join(proj, CARDS["cut"]["files"][0]))
    except OSError:
        return None
    return rec.get("source_sha256") if same else None


def mark_checked(proj, checked_sha=None):
    """Remember that the quality check finished on this preview. False if the preview is another one by now.

    Checking the same preview again keeps the first record, so the qa.md written after it still counts.
    """
    sha = sha256_file(os.path.join(proj, CARDS["cut"]["files"][0]))
    if checked_sha and checked_sha != sha:
        return False
    rec = _read_record(proj, CHECK_RECORD)
    if rec.get("preview") != sha or not isinstance(rec.get("checked_at_ns"), int):
        _write_record(proj, CHECK_RECORD, {"version": 1, "preview": sha, "checked_at_ns": time.time_ns()})
    return True


def _checked(proj, files):
    """True if the quality check finished on this exact preview and qa.md was written after it."""
    rec = _read_record(proj, CHECK_RECORD)
    at = rec.get("checked_at_ns")
    return ("qa.md" in files and rec.get("preview") == files[CARDS["cut"]["files"][0]]
            and isinstance(at, int) and os.stat(os.path.join(proj, "qa.md")).st_mtime_ns >= at)


def _last_decision(proj, kind):
    last = None
    for ev in load(proj)["events"]:
        if ev.get("kind") == kind and ev.get("type") in ("approve", "request"):
            last = ev
    return last


def card_files(proj, kind):
    """Files for this card as {relative path: sha256}, or None if the card isn't ready."""
    from . import storyboard
    if kind == "storyboard" and not storyboard.ready(proj):
        return None
    if kind == "cut" and not storyboard.current_cut(proj):
        return None
    files = _present_files(proj, kind)
    if kind != "cut" or files is None or _checked(proj, files):
        return files
    # An approval of exactly these files stands without a record: it is from before there were records,
    # or clean-up has emptied work/.
    last = _last_decision(proj, kind)
    return files if last and last["type"] == "approve" and last.get("files") == files else None


def waiting_for_check(proj):
    """True if there is a current preview, but no finished quality check (with its qa.md) for it."""
    return has_preview(proj) and card_files(proj, "cut") is None


def has_preview(proj):
    """True if there is a preview, and it was made after the takes were chosen."""
    return _present_files(proj, "cut") is not None


def _present_files(proj, kind):
    names = CARDS[kind]["files"]
    first = os.path.join(proj, names[0])
    if not os.path.isfile(first):
        return None
    # Takes were chosen after this preview was made, so it may show the old ones: no card until there is a new preview.
    # This looks at dates on purpose, also for a takes.md that is itself old by now: any new preview clears it.
    takes = os.path.join(proj, "takes.md")
    if kind == "cut" and os.path.isfile(takes) and os.stat(takes).st_mtime_ns > os.stat(first).st_mtime_ns:
        return None
    return {n: sha256_file(os.path.join(proj, n)) for n in names
            if os.path.isfile(os.path.join(proj, n)) and (n != "takes.md" or takes_current(proj))}


def _path(proj):
    return os.path.join(proj, "approvals.json")


def load(proj):
    try:
        with open(_path(proj), encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"events": []}


def damaged(proj):
    """True if there is an approvals.json that can't be read. Its approvals then count as not given."""
    try:
        with open(_path(proj), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
    return not (isinstance(data, dict) and isinstance(data.get("events"), list))


def _save(proj, data):
    tmp = _path(proj) + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, _path(proj))


def status(proj, kind):
    """One of: not-ready, waiting, changes-requested, approved, stale."""
    files = card_files(proj, kind)
    if files is None:
        return "not-ready"
    last = _last_decision(proj, kind)
    if last is None:
        return "waiting"
    same = last.get("files") == files
    if last["type"] == "approve":
        return "approved" if same else "stale"
    return "changes-requested" if same else "waiting"


def record(proj, kind, etype, comment="", revision=None):
    """Store an approval or a change request against the files as they are right now."""
    if kind not in CARDS or etype not in ("approve", "request"):
        raise ValueError("Unknown card or action.")
    with _lock:
        files = card_files(proj, kind)
        if files is None:
            raise ValueError("This card isn't ready yet.")
        if kind == "storyboard" and revision != files["work/storyboard.json"]:
            raise ValueError("The storyboard changed. Refresh and review the new shots.")
        data = load(proj)
        data["events"].append({
            "type": etype, "kind": kind, "files": files,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "comment": (comment or "")[:4000],
        })
        _save(proj, data)


def note_event(proj, etype):
    """Other events with no files (for example: the creator asked for the final render)."""
    with _lock:
        data = load(proj)
        data["events"].append({"type": etype, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        _save(proj, data)


def last_comment(proj, kind):
    for ev in reversed(load(proj)["events"]):
        if ev.get("kind") == kind and ev.get("type") in ("approve", "request"):
            return ev.get("comment", ""), ev["type"], ev.get("at", "")
    return "", "", ""
