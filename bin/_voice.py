"""VoiceStudio helper for bin/voiceover. Run with the ShotLane venv: python -I _voice.py ...

Talks only to VoiceStudio's local API on this Mac (127.0.0.1). Sends the script text, gets audio back.
Calls used (VoiceStudio 0.6.3):
  GET  /.well-known/voicestudio-speech   is the app running?
  GET  /profiles                         find the creator's saved voice by name
  POST /v1/audio/speech                  OpenAI-style text to speech, one call per beat
A voice name VoiceStudio doesn't know is silently read as a stock voice, so the voice is looked up first
and must be a clone with VoiceStudio's "own voice" consent recorded.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.teleprompter import parse_beats  # noqa: E402  (same beats the teleprompter shows)

MAX_CHARS = 4096  # VoiceStudio's limit per request
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
FIELDS = ["beat", "title", "file", "text_hash", "model", "voice", "chars"]


class VoiceError(Exception):
    """A problem worded for the creator."""


def _check_url(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in LOOPBACK:
        raise VoiceError("ShotLane only talks to VoiceStudio on this Mac (127.0.0.1).")
    return url.rstrip("/")


def _request(url, data=None, timeout=10):
    headers = {"Accept": "application/json"}
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    # No proxies: this is a local call, and a proxy setting must never route it off the Mac.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise VoiceError("VoiceStudio said: " + _error_text(e)) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        raise VoiceError("I can't reach VoiceStudio. Open the VoiceStudio app, wait until it says it is ready, "
                         "and try again.") from None


def _error_text(e):
    try:
        raw = json.loads(e.read().decode("utf-8", "replace"))
    except Exception:
        return "error %s" % e.code
    err = raw.get("error") if isinstance(raw, dict) else None
    if isinstance(err, dict):
        msg = err.get("message")
        if isinstance(msg, dict):
            msg = msg.get("message")
        if msg:
            return str(msg)
    if isinstance(raw, dict) and raw.get("detail"):
        return str(raw["detail"])
    return "error %s" % e.code


def find_voice(base, name):
    """Return the id of the creator's own cloned voice called NAME, or raise."""
    profiles = json.loads(_request(base + "/profiles"))
    key = name.strip().casefold()
    hits = [p for p in profiles if str(p.get("name", "")).strip().casefold() == key]
    if not hits:
        raise VoiceError("VoiceStudio has no saved voice called '%s'. Check the name under Voice cloning, "
                         "and put the same name in your profile (voice: local_voice)." % name)
    if len(hits) > 1:
        raise VoiceError("VoiceStudio has %d voices called '%s'. Rename them so the name is unique." % (len(hits), name))
    p = hits[0]
    if str(p.get("kind") or "clone") != "clone":
        raise VoiceError("'%s' is a designed voice, not a copy of your own voice. ShotLane only uses your own "
                         "cloned voice." % name)
    if not int(p.get("verified_own_voice") or 0):
        raise VoiceError("'%s' isn't marked as your own voice yet. In VoiceStudio, open that voice and record "
                         "the consent statement (it confirms the voice is yours). Then try again." % name)
    return str(p["id"])


def load_manifest(path):
    rows = {}
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                rows[r.get("beat", "")] = r
    return rows


def main():
    ap = argparse.ArgumentParser(prog="_voice.py")
    ap.add_argument("--script", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--beat", type=int, action="append", default=[])
    ap.add_argument("--url", default=os.environ.get("SHOTLANE_VOICESTUDIO_URL", "http://127.0.0.1:3900"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true", help="only list the beats and what would be read")
    a = ap.parse_args()

    beats = parse_beats(Path(a.script).read_text(encoding="utf-8"))
    if not beats:
        raise VoiceError("The script has nothing to read aloud (no text under its ## beat headings).")
    wanted = a.beat or list(range(1, len(beats) + 1))
    for n in wanted:
        if n < 1 or n > len(beats):
            raise VoiceError("There is no beat %d. The script has %d beat(s)." % (n, len(beats)))
    texts = {n: "\n\n".join(beats[n - 1]["paragraphs"]) for n in wanted}
    for n, t in texts.items():
        if len(t) > MAX_CHARS:
            raise VoiceError("Beat %d is too long for one voiceover (%d characters, the limit is %d). "
                             "Split it into two beats in the script." % (n, len(t), MAX_CHARS))
    if a.list:
        for n in wanted:
            print("beat %d  %s  (%d characters)" % (n, beats[n - 1]["title"], len(texts[n])))
        return 0

    base = _check_url(a.url)
    _request(base + "/.well-known/voicestudio-speech", timeout=5)
    voice_id = find_voice(base, a.voice)

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    mpath = out / "voiceover.tsv"
    manifest = load_manifest(mpath)
    made, kept = [], []
    for n in wanted:
        text = texts[n]
        h = hashlib.sha256(("%s\n%s\n%s" % (a.model, voice_id, text)).encode("utf-8")).hexdigest()[:16]
        name = "beat-%02d.wav" % n
        old = manifest.get(str(n))
        if not a.force and old and old.get("text_hash") == h and (out / name).exists():
            kept.append(name)
            continue
        audio = _request(base + "/v1/audio/speech",
                         {"model": a.model, "input": text, "voice": voice_id, "response_format": "wav"},
                         timeout=900)
        if audio[:4] != b"RIFF":
            raise VoiceError("VoiceStudio sent back something that isn't audio for beat %d." % n)
        tmp = out / (name + ".part")
        tmp.write_bytes(audio)
        tmp.replace(out / name)
        manifest[str(n)] = {"beat": str(n), "title": beats[n - 1]["title"], "file": name, "text_hash": h,
                            "model": a.model, "voice": a.voice, "chars": str(len(text))}
        made.append(name)
    tmp = mpath.with_suffix(".tsv.part")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for k in sorted(manifest, key=lambda s: int(s) if s.isdigit() else 0):
            w.writerow(manifest[k])
    tmp.replace(mpath)
    print(json.dumps({"made": made, "unchanged": kept, "folder": str(out)}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except VoiceError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
