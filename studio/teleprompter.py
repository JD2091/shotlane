"""Phone teleprompter.

The Studio itself only listens on 127.0.0.1. For the phone we open a SECOND listener on the Mac's
local-network address, only while the creator has the teleprompter switched on. It can serve
nothing except the script text:
  - the link in the QR code carries a one-time token. The first phone to open it gets a cookie and
    the token is used up. Any other device is refused;
  - the Host header must match, and every other path is a 404;
  - it shuts down after 4 hours, or when the creator stops it, or when the Studio stops.
The connection is plain HTTP on the home network (a certificate can't be issued for a local address).
"""
import http.server
import ipaddress
import json
import re
import secrets
import socket
import threading
import time

LIFETIME_SECONDS = 4 * 3600
SKIP_PREFIXES = ("on-screen:", "visual:", "note:", "notes:", ">")


def lan_ip():
    """This Mac's private network address, or None. A UDP 'connect' sends no data."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # reserved test address: nothing is ever sent
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None
    return ip if addr.is_private and not addr.is_loopback and not addr.is_link_local else None


def parse_beats(md):
    """Split script.md into beats. Lines meant for the editor (On-screen:, Visual:, Note:, quotes,
    HTML comments) are not read aloud, so they don't appear."""
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    beats, cur = [], None
    for raw in md.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            cur = {"title": re.sub(r"[*_`]", "", line[3:]).strip(), "paragraphs": []}
            beats.append(cur)
            continue
        if line.startswith("# ") or not line:
            if cur is not None and not line:
                cur["paragraphs"].append("")
            continue
        if line.lower().startswith(SKIP_PREFIXES) or line.startswith(("---", "|")):
            continue
        if cur is None:
            cur = {"title": "Script", "paragraphs": []}
            beats.append(cur)
        line = re.sub(r"^[-*]\s+", "", line)
        line = re.sub(r"[*_`]", "", line)
        cur["paragraphs"].append(line)
    out = []
    for b in beats:
        text, buf = [], []
        for p in b["paragraphs"] + [""]:
            if p:
                buf.append(p)
            elif buf:
                text.append(" ".join(buf))
                buf = []
        if text:
            out.append({"title": b["title"], "paragraphs": text})
    return out


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Teleprompter</title><style>
html,body{margin:0;height:100%;background:#000;color:#fff;font-family:-apple-system,system-ui,sans-serif}
#view{position:fixed;inset:0 0 64px 0;overflow-y:scroll;-webkit-overflow-scrolling:touch;padding:40vh 7vw 60vh}
.tip{margin:0 0 1.4em;color:#9ca3af;font-size:.4em;line-height:1.4}
.beat{margin:0 0 .9em;color:#38bdf8;font-size:.45em;letter-spacing:.06em;text-transform:uppercase;border-top:1px solid #333;padding-top:.8em}
p{margin:0 0 .9em;line-height:1.35}
#bar{position:fixed;left:0;right:0;bottom:0;height:64px;background:#111;display:flex;gap:8px;align-items:center;padding:0 10px;box-sizing:border-box}
button{background:#222;color:#fff;border:1px solid #444;border-radius:10px;font-size:18px;height:46px;min-width:46px}
button.on{background:#2563eb}
input[type=range]{flex:1;min-width:0}
#line{position:fixed;left:0;right:0;top:40vh;border-top:2px solid rgba(37,99,235,.7);pointer-events:none}
</style></head><body><div id="line"></div><div id="view"></div>
<div id="bar"><button id="play">Play</button><button id="smaller">A-</button><button id="bigger">A+</button>
<input id="speed" type="range" min="0" max="100" value="30" aria-label="Speed"><button id="jump">Beats</button></div>
<script>
const view=document.getElementById('view');let size=42,playing=false,pos=0,last=0;
function render(beats){view.textContent='';const tip=document.createElement('div');tip.className='tip';tip.textContent='Tip: so the screen stays on, set Auto-Lock to Never (iPhone: Settings > Display & Brightness) or use the longest screen timeout (Android). Touch the text to pause.';view.appendChild(tip);beats.forEach((b,i)=>{const h=document.createElement('div');h.className='beat';h.textContent=b.title;h.id='b'+i;view.appendChild(h);
b.paragraphs.forEach(t=>{const p=document.createElement('p');p.textContent=t;view.appendChild(p)})});view.style.fontSize=size+'px'}
fetch('script.json').then(r=>r.json()).then(d=>{window.beats=d.beats;render(d.beats)}).catch(()=>{view.textContent='Could not load the script.'});
function tick(t){if(playing){const dt=(t-last)/1000;pos=view.scrollTop;pos+=(document.getElementById('speed').value/100)*140*dt;view.scrollTop=pos;}last=t;requestAnimationFrame(tick)}
requestAnimationFrame(tick);
document.getElementById('play').onclick=e=>{playing=!playing;pos=view.scrollTop;e.target.textContent=playing?'Pause':'Play';e.target.classList.toggle('on',playing)};
document.getElementById('bigger').onclick=()=>{size=Math.min(90,size+4);view.style.fontSize=size+'px'};
document.getElementById('smaller').onclick=()=>{size=Math.max(24,size-4);view.style.fontSize=size+'px'};
let ji=0;document.getElementById('jump').onclick=()=>{if(!window.beats)return;ji=(ji+1)%window.beats.length;const el=document.getElementById('b'+ji);view.scrollTop=el.offsetTop-view.clientHeight*0.4+10};
view.addEventListener('touchstart',()=>{playing=false;document.getElementById('play').textContent='Play';document.getElementById('play').classList.remove('on')});
</script></body></html>"""


def page_html():
    """The teleprompter page. Also served by the Studio on this Mac (127.0.0.1) for recording on the Mac."""
    return PAGE.encode("utf-8")


def script_json(script_text):
    return json.dumps({"beats": parse_beats(script_text)}).encode("utf-8")


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        # The standard version calls socket.getfqdn(), a reverse-DNS lookup of the local address that
        # can stall about 5 seconds on the first run (Open Q #28). We never use the name it finds.
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[0], self.server_address[1]


class Teleprompter:
    """At most one running at a time."""

    def __init__(self):
        self._lock = threading.Lock()
        self._server = None
        self._timer = None
        self.state = {}

    def running(self):
        return self._server is not None

    def info(self):
        s = self.state
        if not self.running():
            return {"running": False}
        return {"running": True, "slug": s["slug"], "claimed": s["claimed"], "expires_at": s["expires"]}

    def start(self, slug, script_text):
        ip = lan_ip()
        if ip is None:
            raise RuntimeError("This Mac doesn't seem to be on a Wi-Fi or home network. Connect to the same Wi-Fi as your phone and try again.")
        self.stop()
        with self._lock:
            token = secrets.token_urlsafe(24)
            session = secrets.token_urlsafe(24)
            state = {"slug": slug, "token": token, "session": session, "claimed": False,
                     "expires": time.time() + LIFETIME_SECONDS,
                     "payload": script_json(script_text),
                     "ip": ip, "port": 0}
            handler = _make_handler(state)
            server = _Server((ip, 0), handler)
            state["port"] = server.server_address[1]
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self._server, self.state = server, state
            self._timer = threading.Timer(LIFETIME_SECONDS, self.stop)
            self._timer.daemon = True
            self._timer.start()
            return "http://%s:%d/?k=%s" % (ip, state["port"], token)

    def stop(self):
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            if self._server:
                self._server.shutdown()
                self._server.server_close()
                self._server = None
            self.state = {}


def _make_handler(state):
    class H(http.server.BaseHTTPRequestHandler):
        server_version = "ShotLaneTeleprompter"
        sys_version = ""

        def log_message(self, *a):  # never log: the URL holds the token
            pass

        def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=()):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _cookie_ok(self):
            for part in (self.headers.get("Cookie") or "").split(";"):
                k, _, v = part.strip().partition("=")
                if k == "tp" and secrets.compare_digest(v, state["session"]):
                    return True
            return False

        def do_GET(self):
            host = self.headers.get("Host", "")
            if host != "%s:%d" % (state["ip"], state["port"]) or time.time() > state["expires"]:
                return self._send(403, b"Not allowed.")
            path, _, query = self.path.partition("?")
            if path == "/" and query.startswith("k="):
                if state["claimed"] or not secrets.compare_digest(query[2:], state["token"]):
                    return self._send(403, b"This link has already been used. Ask for a new QR code in the Studio.")
                state["claimed"] = True
                return self._send(302, b"", extra=[("Location", "/"), ("Set-Cookie", "tp=%s; HttpOnly; SameSite=Lax; Path=/" % state["session"])])
            if not self._cookie_ok():
                return self._send(403, b"Scan the QR code in the Studio to open the teleprompter.")
            if path == "/":
                return self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            if path == "/script.json":
                return self._send(200, state["payload"], "application/json")
            return self._send(404, b"Not found.")

        do_POST = do_PUT = do_DELETE = lambda self: self._send(405, b"Not allowed.")

    return H
