"""Checks for the Studio. Prints PASS or FAIL per check. Run by setup/selftest.sh with the venv Python.

Usage: python -I studio/selftest.py
"""
import hashlib
import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from studio import approvals, server, teleprompter  # noqa: E402

fails = 0


def check(label, cond):
    global fails
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        fails += 1


def req(port, method, path, body=None, token=None, host=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    h = dict(headers or {})
    h["Host"] = host or "127.0.0.1:%d" % port
    if token:
        h["X-Studio-Token"] = token
    data = None
    if body is not None:
        data = json.dumps(body)
        h["Content-Type"] = "application/json"
    c.request(method, path, body=data, headers=h)
    r = c.getresponse()
    raw = r.read()
    c.close()
    return r.status, raw, r


def jreq(*a, **k):
    st, raw, _ = req(*a, **k)
    try:
        return st, json.loads(raw)
    except ValueError:
        return st, {}


tmp = tempfile.mkdtemp(prefix="studio-selftest-")
try:
    ws = os.path.join(tmp, "ws")
    proj = os.path.join(ws, "projects", "demo")
    os.makedirs(os.path.join(proj, "exports"))
    with open(os.path.join(proj, "script.md"), "w") as f:
        f.write("# Demo\n## Hook (0:00-0:05)\nHello there.\nOn-screen: Hi\n## Build\nSecond beat.\n")
    with open(os.path.join(proj, "exports", "preview.mp4"), "wb") as f:
        f.write(bytes(range(256)) * 40)
    with open(os.path.join(proj, "qa.md"), "w") as f:
        f.write("All good.\n")

    def mark_checked(at_ns=1, of=None):
        """What critic-checks leaves behind (work/checked.json) when it finishes on a preview."""
        sha = of or hashlib.sha256(open(os.path.join(proj, "exports", "preview.mp4"), "rb").read()).hexdigest()
        os.makedirs(os.path.join(proj, "work"), exist_ok=True)
        with open(os.path.join(proj, "work", "checked.json"), "w") as fh:
            json.dump({"version": 1, "preview": sha, "checked_at_ns": at_ns}, fh)

    studio, srv = server.serve(ws, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = studio.port

    check("Studio listens on 127.0.0.1 only", srv.server_address[0] == "127.0.0.1")
    st, _, _ = req(port, "GET", "/api/projects", host="evil.example:%d" % port)
    check("a request with a foreign Host header is refused", st == 403)
    st, d = jreq(port, "GET", "/api/projects")
    check("projects list shows the project waiting on the script", st == 200 and d["projects"][0]["stage"] == "script-approval" and d["projects"][0]["waiting_on_you"] == ["script"])
    token = jreq(port, "GET", "/api/session")[1]["token"]
    st, _ = jreq(port, "POST", "/api/project/demo/approve", {"kind": "script"})
    check("a change without the session token is refused", st == 403)
    st, _ = jreq(port, "POST", "/api/project/demo/approve", {"kind": "script"}, token=token, headers={"Origin": "http://evil.example"})
    check("a change from another web page's origin is refused", st == 403)
    st, _ = jreq(port, "POST", "/api/project/demo/request", {"kind": "script", "comment": ""}, token=token)
    check("request changes needs a note", st == 400)

    st, _ = jreq(port, "POST", "/api/project/demo/approve", {"kind": "script", "comment": "ok"}, token=token)
    st2, d = jreq(port, "GET", "/api/project/demo")
    script_card = [c for c in d["cards"] if c["kind"] == "script"][0]
    check("approve stores the approval with file checksums", st == 200 and script_card["status"] == "approved")
    saved = json.load(open(os.path.join(proj, "approvals.json")))["events"][-1]
    check("approvals.json holds a SHA-256 for the reviewed file", len(saved["files"]["script.md"]) == 64)

    with open(os.path.join(proj, "script.md"), "a") as f:
        f.write("One more line.\n")
    st, d = jreq(port, "GET", "/api/project/demo")
    script_card = [c for c in d["cards"] if c["kind"] == "script"][0]
    check("changing a file after approval voids it (card is stale)", script_card["status"] == "stale")
    st, d = jreq(port, "GET", "/api/projects")
    check("the card is back in 'waiting on you'", "script" in d["projects"][0]["waiting_on_you"])

    st, _ = jreq(port, "POST", "/api/project/demo/script", {"text": "# Demo\n## Hook\nEdited by the creator.\n"}, token=token)
    check("saving an edited script keeps the writer's version", st == 200 and os.path.isfile(os.path.join(proj, "script.original.md")) and "One more line" in open(os.path.join(proj, "script.original.md")).read())
    jreq(port, "POST", "/api/project/demo/script", {"text": "# Demo\n## Hook\nEdited again.\n"}, token=token)
    check("a second edit doesn't overwrite the writer's version", "One more line" in open(os.path.join(proj, "script.original.md")).read())

    st, _ = jreq(port, "POST", "/api/project/demo/render-final", {}, token=token)
    check("render final is refused before the cut is approved", st == 400)
    jreq(port, "POST", "/api/project/demo/approve", {"kind": "script"}, token=token)

    # No cut card without a quality check of this exact preview (6f item 2)
    def demo_info():
        return jreq(port, "GET", "/api/projects")[1]["projects"][0]

    def no_cut_card():
        kinds = [c["kind"] for c in jreq(port, "GET", "/api/project/demo")[1]["cards"]]
        refused = jreq(port, "POST", "/api/project/demo/approve", {"kind": "cut"}, token=token)[0] == 400
        return "cut" not in kinds and refused and demo_info()["waiting_on_you"] == []

    check("a preview nobody checked gives no cut card and can't be approved", no_cut_card())
    p = demo_info()
    check("the Studio says it waits for the quality check", p["stage"] == "quality-check" and "quality check" in p["stage_label"])
    mark_checked(of="0" * 64)
    check("a check of an older preview doesn't count", no_cut_card())
    mark_checked(at_ns=os.stat(os.path.join(proj, "qa.md")).st_mtime_ns + 1)
    check("a qa.md from before the check doesn't count", no_cut_card())
    with open(os.path.join(proj, "work", "checked.json"), "w") as f:
        f.write("[broken")
    check("a damaged check record doesn't count", no_cut_card())
    mark_checked()
    os.rename(os.path.join(proj, "qa.md"), os.path.join(proj, "qa.keep"))
    check("a check without qa.md gives no cut card", no_cut_card())
    os.rename(os.path.join(proj, "qa.keep"), os.path.join(proj, "qa.md"))
    check("a checked preview with its qa.md waits for the creator", demo_info()["cards"]["cut"] == "waiting" and demo_info()["waiting_on_you"] == ["cut"])
    jreq(port, "POST", "/api/project/demo/approve", {"kind": "cut"}, token=token)
    st, _ = jreq(port, "POST", "/api/project/demo/render-final", {}, token=token)
    st2, d = jreq(port, "GET", "/api/projects")
    check("render final is recorded once the cut is approved", st == 200 and d["projects"][0]["final_requested"] and d["projects"][0]["stage"] == "ready-to-publish")
    shutil.rmtree(os.path.join(proj, "work"))
    check("an approved cut stays approved when work/ is emptied", demo_info()["cards"]["cut"] == "approved" and demo_info()["final_requested"])
    mark_checked()
    with open(os.path.join(proj, "qa.md"), "a") as f:
        f.write("Edited.\n")
    st, d = jreq(port, "GET", "/api/projects")
    check("changing qa.md voids the cut approval and clears the final request", d["projects"][0]["stage"] == "cut-approval" and not d["projects"][0]["final_requested"])

    st, raw, r = req(port, "GET", "/file/demo/exports/preview.mp4", headers={"Range": "bytes=10-19"})
    check("video preview supports byte ranges", st == 206 and raw == bytes(range(10, 20)) and r.getheader("Content-Range", "").startswith("bytes 10-19/"))
    for bad in ("/file/demo/../../../etc/passwd", "/file/demo/%2e%2e/%2e%2e/etc/passwd", "/file/demo/approvals.json", "/file/demo/script.original.md.part"):
        st, _, _ = req(port, "GET", bad)
        check("path is blocked: " + bad, st in (403, 404))
    st, _, _ = req(port, "GET", "/api/project/..%2f..")
    check("a bad project name is rejected", st == 404)

    # teleprompter: the Mac-side page on the Studio
    st, body, _ = req(port, "GET", "/teleprompter/demo/")
    check("the Mac teleprompter page loads", st == 200 and b"Teleprompter" in body)
    st, body, _ = req(port, "GET", "/teleprompter/demo/script.json")
    check("the Mac teleprompter serves the script as beats", st == 200 and len(json.loads(body)["beats"]) >= 1 and "On-screen" not in body.decode())
    st, _, _ = req(port, "GET", "/teleprompter/nope/")
    check("the Mac teleprompter 404s for an unknown project", st == 404)

    # teleprompter
    ip = teleprompter.lan_ip()
    if ip is None:
        check("teleprompter (skipped: this Mac has no local network address)", True)
    else:
        st, r = jreq(port, "POST", "/api/project/demo/teleprompter", {}, token=token)
        url = r.get("url", "")
        check("teleprompter gives a local-network link and a QR code", st == 200 and url.startswith("http://%s:" % ip) and "<svg" in r.get("qr", ""))
        base, _, tok = url.partition("/?k=")
        tport = int(base.rsplit(":", 1)[1])

        def treq(path, cookie=None, host=None):
            c = http.client.HTTPConnection(ip, tport, timeout=10)
            h = {"Host": host or "%s:%d" % (ip, tport)}
            if cookie:
                h["Cookie"] = cookie
            c.request("GET", path, headers=h)
            resp = c.getresponse()
            out = (resp.status, resp.read(), resp)
            c.close()
            return out

        check("teleprompter refuses a visit with no token", treq("/")[0] == 403)
        check("teleprompter refuses a wrong token", treq("/?k=wrong")[0] == 403)
        check("teleprompter refuses a foreign Host header", treq("/?k=" + tok, host="evil.example")[0] == 403)
        st, _, resp = treq("/?k=" + tok)
        cookie = (resp.getheader("Set-Cookie") or "").split(";")[0]
        check("the token works once and sets a cookie", st == 302 and cookie.startswith("tp="))
        check("the cookie is SameSite=Lax so it survives the redirect after a QR-scanner link", "SameSite=Lax" in (resp.getheader("Set-Cookie") or ""))
        check("the token can't be used a second time", treq("/?k=" + tok)[0] == 403)
        st, raw, _ = treq("/script.json", cookie=cookie)
        beats = json.loads(raw)["beats"] if st == 200 else []
        check("the phone gets the script split into beats, without editor-only lines", len(beats) >= 1 and "Edited" in json.dumps(beats) and "On-screen" not in json.dumps(beats))
        check("the phone page loads with the cookie", treq("/", cookie=cookie)[0] == 200)
        check("the teleprompter serves nothing else", treq("/approvals.json", cookie=cookie)[0] == 404 and treq("/etc/passwd", cookie=cookie)[0] == 404)
        jreq(port, "POST", "/api/teleprompter/stop", {}, token=token)
        try:
            treq("/", cookie=cookie)
            stopped = False
        except OSError:
            stopped = True
        check("stopping the teleprompter closes its listener", stopped)

    # Keys page (throwaway Keychain service, removed at the end)
    os.environ["SHOTLANE_KEYCHAIN_SERVICE"] = "ShotLane-studio-selftest-%d" % os.getpid()
    SECRET = "studioSelftestKey987-_x"
    st, d = jreq(port, "GET", "/api/keys")
    check("keys page lists the providers, none saved yet", st == 200 and len(d["keys"]) >= 3 and not any(k["saved"] for k in d["keys"]))
    check("saving a key needs the token", jreq(port, "POST", "/api/keys/youtube-api-key", {"value": SECRET})[0] == 403)
    check("an unknown key name is refused", jreq(port, "POST", "/api/keys/not-a-provider", {"value": SECRET}, token=token)[0] == 400)
    check("a value with odd characters is refused", jreq(port, "POST", "/api/keys/youtube-api-key", {"value": 'a b"; x'}, token=token)[0] == 400)
    check("an empty key is refused", jreq(port, "POST", "/api/keys/youtube-api-key", {"value": "  "}, token=token)[0] == 400)
    check("a key is saved", jreq(port, "POST", "/api/keys/youtube-api-key", {"value": SECRET}, token=token)[0] == 200)
    st, raw, _ = req(port, "GET", "/api/keys")
    d = json.loads(raw)
    check("the page then shows it as saved", any(k["key"] == "youtube-api-key" and k["saved"] for k in d["keys"]))
    check("the key value is never sent back to the page", SECRET.encode() not in raw)
    check("a key can be removed", jreq(port, "POST", "/api/keys/youtube-api-key/remove", {}, token=token)[0] == 200
          and not any(k["saved"] for k in jreq(port, "GET", "/api/keys")[1]["keys"]))
    del os.environ["SHOTLANE_KEYCHAIN_SERVICE"]

    with open(os.path.join(proj, "credits.md"), "w") as f:
        f.write("| clip.mp4 | stock |\n")
    check("credits.md is part of the cut card", "credits.md" in (approvals.card_files(proj, "cut") or {}))
    os.remove(os.path.join(proj, "credits.md"))

    # takes.md on the cut card (6e step 7): only while the edit plan it describes is unchanged, and never with an older video
    os.makedirs(os.path.join(proj, "work"), exist_ok=True)
    plan = os.path.join(proj, "work", "cut.plan.json")

    def cut_card():
        cards = [c for c in jreq(port, "GET", "/api/project/demo")[1]["cards"] if c["kind"] == "cut"]
        return cards[0] if cards else None

    def write(name, text, at):
        with open(os.path.join(proj, name), "w") as f:
            f.write(text)
        os.utime(os.path.join(proj, name), (at, at))

    def write_takes(take, at, plan_ref="work/cut.plan.json"):
        write("work/cut.plan.json", '{"version": 1, "ranges": [{"take": "%s"}]}\n' % take, at)
        digest = hashlib.sha256(open(plan, "rb").read()).hexdigest()
        write("takes.md", "Used: take %s\n<!-- plan: %s sha256:%s -->\n" % (take, plan_ref, digest), at)

    def approve_cut():
        return jreq(port, "POST", "/api/project/demo/approve", {"kind": "cut"}, token=token)[0]

    write("exports/preview.mp4", "first cut", 1000)
    mark_checked()
    jreq(port, "POST", "/api/project/demo/approve", {"kind": "script"}, token=token)
    st = approve_cut()
    card = cut_card()
    check("a project without takes.md has the same cut card as before", st == 200 and card["status"] == "approved" and "takes.md" not in card["texts"])
    write_takes("s1-a", 900)
    card = cut_card()
    check("the cut card shows takes.md without its hidden plan line", card["texts"].get("takes.md") == "Used: take s1-a\n" and "takes.md" in [f["path"] for f in card["files"]])
    approve_cut()
    check("a cut with takes.md can be approved", cut_card()["status"] == "approved")
    write_takes("s1-b", 901)
    check("choosing another take voids the cut approval", cut_card()["status"] == "stale")
    write_takes("s1-a", 2000)
    st, st2 = approve_cut(), jreq(port, "POST", "/api/project/demo/render-final", {}, token=token)[0]
    check("after a take changed, the old video can't be approved or rendered", cut_card() is None and st == 400 and st2 == 400)
    p = jreq(port, "GET", "/api/projects")[1]["projects"][0]
    check("the project then waits for a new cut, not for the creator", p["stage"] == "recording-editing" and p["waiting_on_you"] == [])
    write("work/cut.plan.json", '{"version": 1, "ranges": [{"a": 0, "b": 3}]}\n', 2001)
    check("replacing the plan doesn't bring the old video back", cut_card() is None)
    write("exports/preview.mp4", "second cut", 3000)
    check("a new preview needs its own check", cut_card() is None)
    mark_checked()
    card = cut_card() or {"texts": {}, "status": ""}
    check("the new preview brings the card back, and the approval no longer counts", card["status"] == "stale")
    check("takes.md is left off the card once its plan is replaced", card["status"] and "takes.md" not in card["texts"])
    os.remove(plan)
    check("takes.md is left off the card when its plan is gone", "takes.md" not in cut_card()["texts"])
    write_takes("s1-a", 2002)
    check("takes.md is back on the card when it matches its plan", "takes.md" in cut_card()["texts"])
    write_takes("s1-a", 2003, plan_ref="../../outside.json")
    check("takes.md pointing outside the project is left off the card", "takes.md" not in cut_card()["texts"])
    os.remove(os.path.join(proj, "takes.md"))
    shutil.rmtree(os.path.join(proj, "work"))

    srv.shutdown()
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.exit(1 if fails else 0)
