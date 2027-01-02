"""ShotLane Studio: the local review page. Listens on 127.0.0.1 only. No accounts, no internet calls.

Run through bin/studio, which starts and stops it. Python standard library plus segno (QR codes).
"""
import argparse
import http.server
import json
import mimetypes
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import approvals, keys, projects, storyboard, teleprompter  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
SERVED_EXT = {".mp4", ".mov", ".png", ".jpg", ".jpeg", ".gif", ".md", ".srt", ".vtt", ".txt"}
MAX_BODY = 400_000
DEFAULT_PORT = 47820


class Studio:
    """Everything the request handler needs."""

    def __init__(self, workspace):
        self.workspace = workspace
        self.token = secrets.token_urlsafe(24)  # sent with every change; blocks other web pages
        self.tele = teleprompter.Teleprompter()
        self.port = 0

    def read_text(self, proj, rel):
        full = projects.safe_file(proj, rel)
        if not full:
            return None
        with open(full, encoding="utf-8", errors="replace") as f:
            return f.read(MAX_BODY)

    def project_detail(self, slug):
        proj = projects.project_path(self.workspace, slug)
        if not proj:
            return None
        d = projects.info(self.workspace, slug)
        cards = []
        for kind, meta in approvals.CARDS.items():
            st = d["cards"][kind]
            files = approvals.card_files(proj, kind)
            if files is None:
                continue
            comment, ctype, cat = approvals.last_comment(proj, kind)
            card = {"kind": kind, "title": meta["title"], "status": st,
                    "files": [{"path": p, "sha": s[:12]} for p, s in files.items()],
                    "last_comment": comment, "last_action": ctype, "last_at": cat, "texts": {}}
            for p in files:
                if p.endswith(".md"):
                    card["texts"][p] = self.read_text(proj, p) or ""
            if "takes.md" in card["texts"]:   # the plan line is for the Studio, not the creator
                card["texts"]["takes.md"] = approvals.PLAN_LINE.sub("", card["texts"]["takes.md"]).rstrip() + "\n"
            if "exports/preview.mp4" in files:
                card["video"] = "/file/%s/exports/preview.mp4?v=%s" % (slug, files["exports/preview.mp4"][:8])
            if kind == "storyboard":
                board = storyboard.details(proj)
                if not board:
                    continue
                card["revision"] = files[storyboard.MANIFEST]
                card["shots"] = [{**s, "image": f"/file/{slug}/{s['image']}"} for s in board["shots"]]
            cards.append(card)
        d["cards"] = cards
        d["has_script"] = os.path.isfile(os.path.join(proj, "script.md"))
        return d

    def start_teleprompter(self, slug):
        import segno
        proj = projects.project_path(self.workspace, slug)
        text = self.read_text(proj, "script.md") if proj else None
        if text is None:
            raise ValueError("This project has no script yet.")
        url = self.tele.start(slug, text)
        qr = segno.make(url, error="m").svg_inline(scale=5, border=2)
        return {"url": url, "qr": qr}

    def save_script(self, slug, text):
        proj = projects.project_path(self.workspace, slug)
        if not proj:
            raise ValueError("Unknown project.")
        if not isinstance(text, str) or len(text) > MAX_BODY or not text.strip():
            raise ValueError("The script is empty or too long.")
        target = os.path.join(proj, "script.md")
        original = os.path.join(proj, "script.original.md")
        # Keep the writer's version the first time the creator edits it (the voice-learning loop compares them).
        if os.path.isfile(target) and not os.path.exists(original):
            with open(target, "rb") as src, open(original + ".part", "wb") as dst:
                dst.write(src.read())
            os.replace(original + ".part", original)
        with open(target + ".part", "w", encoding="utf-8") as f:
            f.write(text if text.endswith("\n") else text + "\n")
        os.replace(target + ".part", target)

    def render_final(self, slug):
        proj = projects.project_path(self.workspace, slug)
        if not proj or approvals.status(proj, "cut") != "approved":
            raise ValueError("Approve the cut first.")
        approvals.note_event(proj, "render-final")

    def open_folder(self, slug):
        proj = projects.project_path(self.workspace, slug)
        if not proj:
            raise ValueError("Unknown project.")
        subprocess.Popen(["/usr/bin/open", proj], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def make_handler(studio):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "ShotLaneStudio"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # path only, never the query string
            sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), (fmt % args).split("?")[0]))

        # ---- helpers
        def _host_ok(self):
            allowed = {"127.0.0.1:%d" % studio.port, "localhost:%d" % studio.port}
            return self.headers.get("Host", "") in allowed

        def _json(self, code, obj):
            body = json.dumps(obj).encode("utf-8")
            self._send(code, body, "application/json")

        def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=(), csp=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", csp or "default-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        # ---- GET
        def do_GET(self):
            if not self._host_ok():
                return self._send(403, b"Not allowed.")
            u = urlparse(self.path)
            path = unquote(u.path)
            if path == "/api/session":
                return self._json(200, {"token": studio.token})
            if path == "/api/projects":
                return self._json(200, {"projects": projects.list_all(studio.workspace), "teleprompter": studio.tele.info()})
            if path == "/api/keys":  # which keys are saved. Never the values.
                return self._json(200, {"keys": keys.status()})
            m = re.fullmatch(r"/teleprompter/([a-z0-9-]+)/(script\.json)?", path)
            if m:  # the same page as on the phone, for recording on this Mac. Script text only.
                proj = projects.project_path(studio.workspace, m.group(1))
                text = studio.read_text(proj, "script.md") if proj else None
                if text is None:
                    return self._send(404, b"No script yet.")
                if m.group(2):
                    return self._send(200, teleprompter.script_json(text), "application/json")
                # The page has its own inline script and style, so it needs a looser (but still closed) policy.
                return self._send(200, teleprompter.page_html(), "text/html; charset=utf-8",
                                  csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            m = re.fullmatch(r"/api/project/([a-z0-9-]+)", path)
            if m:
                d = studio.project_detail(m.group(1))
                return self._json(200, d) if d else self._json(404, {"error": "No such project."})
            m = re.fullmatch(r"/file/([a-z0-9-]+)/(.+)", path)
            if m:
                return self._file(m.group(1), m.group(2))
            if path in ("/", "/index.html"):
                return self._static("index.html")
            if path in ("/app.js", "/style.css"):
                return self._static(path[1:])
            return self._send(404, b"Not found.")

        do_HEAD = do_GET

        def _static(self, name):
            with open(os.path.join(STATIC, name), "rb") as f:
                body = f.read()
            ctype = {"html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8", "css": "text/css; charset=utf-8"}[name.rsplit(".", 1)[1]]
            self._send(200, body, ctype)

        def _file(self, slug, rel):
            proj = projects.project_path(studio.workspace, slug)
            full = projects.safe_file(proj, rel) if proj else None
            if not full or os.path.splitext(full)[1].lower() not in SERVED_EXT:
                return self._send(404, b"Not found.")
            size = os.path.getsize(full)
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            start, end, code = 0, size - 1, 200
            rng = self.headers.get("Range", "")
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip()) if rng else None
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                if start > end or start >= size:
                    return self._send(416, b"", extra=[("Content-Range", "bytes */%d" % size)])
                code = 206
            length = end - start + 1
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if code == 206:
                self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                with open(full, "rb") as f:
                    f.seek(start)
                    left = length
                    while left > 0:
                        chunk = f.read(min(1 << 20, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the browser skipped ahead in the video

        # ---- POST
        def do_POST(self):
            self.close_connection = True  # we may refuse before reading the body, so never reuse the connection
            if not self._host_ok():
                return self._send(403, b"Not allowed.")
            origin = self.headers.get("Origin")
            if origin and origin not in ("http://127.0.0.1:%d" % studio.port, "http://localhost:%d" % studio.port):
                return self._json(403, {"error": "Not allowed."})
            if not secrets.compare_digest(self.headers.get("X-Studio-Token", ""), studio.token):
                return self._json(403, {"error": "Please reload the page and try again."})
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                return self._json(413, {"error": "Too large."})
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self._json(400, {"error": "Bad request."})
            path = unquote(urlparse(self.path).path)
            try:
                self._post(path, body)
            except ValueError as e:
                self._json(400, {"error": str(e)})
            except RuntimeError as e:
                self._json(409, {"error": str(e)})

        def _post(self, path, body):
            if path == "/api/teleprompter/stop":
                studio.tele.stop()
                return self._json(200, {"ok": True})
            m = re.fullmatch(r"/api/keys/([a-z0-9-]+)(/remove)?", path)
            if m:
                if m.group(2):
                    keys.remove(m.group(1))
                else:
                    keys.save(m.group(1), body.get("value"))
                return self._json(200, {"ok": True})
            m = re.fullmatch(r"/api/project/([a-z0-9-]+)/([a-z-]+)", path)
            if not m:
                return self._json(404, {"error": "Not found."})
            slug, action = m.groups()
            proj = projects.project_path(studio.workspace, slug)
            if not proj:
                return self._json(404, {"error": "No such project."})
            if action in ("approve", "request"):
                kind = body.get("kind")
                if kind not in approvals.CARDS:
                    raise ValueError("Unknown card.")
                comment = body.get("comment", "")
                if action == "request" and not str(comment).strip():
                    raise ValueError("Say what you'd like changed, so Claude knows what to fix.")
                approvals.record(proj, kind, action, str(comment), body.get("revision"))
                return self._json(200, {"ok": True})
            if action == "script":
                studio.save_script(slug, body.get("text"))
                return self._json(200, {"ok": True})
            if action == "render-final":
                studio.render_final(slug)
                return self._json(200, {"ok": True})
            if action == "open-folder":
                studio.open_folder(slug)
                return self._json(200, {"ok": True})
            if action == "teleprompter":
                return self._json(200, studio.start_teleprompter(slug))
            return self._json(404, {"error": "Not found."})

    return Handler


def serve(workspace, port, state_file=None):
    studio = Studio(workspace)
    server = None
    for p in ([port] if port == 0 else range(port, port + 20)):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", p), make_handler(studio))
            break
        except OSError:
            continue
    if server is None:
        raise SystemExit("Could not find a free port for the Studio.")
    server.daemon_threads = True
    studio.port = server.server_address[1]
    if state_file:
        tmp = state_file + ".part"
        with open(tmp, "w") as f:
            json.dump({"pid": os.getpid(), "port": studio.port, "url": "http://127.0.0.1:%d/" % studio.port}, f)
        os.replace(tmp, state_file)
    return studio, server


def main():
    ap = argparse.ArgumentParser(description="ShotLane Studio (use bin/studio to start and stop it)")
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--state-file")
    ap.add_argument("--daemon", action="store_true", help="run in the background")
    ap.add_argument("--log")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.workspace, "projects"), exist_ok=True)
    if a.daemon:
        if os.fork() > 0:
            os._exit(0)
        os.setsid()
        if os.fork() > 0:
            os._exit(0)
        devnull = os.open(os.devnull, os.O_RDWR)
        os.dup2(devnull, 0)
        log = os.open(a.log or os.devnull, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        os.dup2(log, 1)
        os.dup2(log, 2)
    studio, server = serve(a.workspace, a.port, a.state_file)
    print("Studio listening on 127.0.0.1:%d" % studio.port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        studio.tele.stop()
        if a.state_file:
            try:
                os.remove(a.state_file)
            except OSError:
                pass


if __name__ == "__main__":
    main()
