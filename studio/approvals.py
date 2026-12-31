"""Approvals for the Studio.

An approval records the SHA-256 of every file the creator reviewed. If any of those files
changes afterwards (or a new one joins the card), the approval no longer counts and the
card comes back. Everything is stored in <project>/approvals.json.
"""
import hashlib
import json
import os
import threading
import time

# What each card shows. The first file must exist for the card to appear.
# Other files are included when they exist.
CARDS = {
    "script": {"title": "Script", "files": ["script.md", "shotlist.md"]},
    "cut": {"title": "Cut", "files": ["exports/preview.mp4", "takes.md", "qa.md", "script.md", "credits.md"]},
}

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


def card_files(proj, kind):
    """Files for this card as {relative path: sha256}, or None if the card isn't ready."""
    names = CARDS[kind]["files"]
    first = os.path.join(proj, names[0])
    if not os.path.isfile(first):
        return None
    # Another take was chosen, but the preview still shows the old one: no card until the new preview is there.
    takes = os.path.join(proj, "takes.md")
    if kind == "cut" and os.path.isfile(takes) and os.stat(takes).st_mtime_ns > os.stat(first).st_mtime_ns:
        return None
    return {n: sha256_file(os.path.join(proj, n)) for n in names if os.path.isfile(os.path.join(proj, n))}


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
    last = None
    for ev in load(proj)["events"]:
        if ev.get("kind") == kind and ev.get("type") in ("approve", "request"):
            last = ev
    if last is None:
        return "waiting"
    same = last.get("files") == files
    if last["type"] == "approve":
        return "approved" if same else "stale"
    return "changes-requested" if same else "waiting"


def record(proj, kind, etype, comment=""):
    """Store an approval or a change request against the files as they are right now."""
    if kind not in CARDS or etype not in ("approve", "request"):
        raise ValueError("Unknown card or action.")
    with _lock:
        files = card_files(proj, kind)
        if files is None:
            raise ValueError("This card isn't ready yet.")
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
