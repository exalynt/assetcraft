"""Serves the canvas to this computer's browser, and nobody else's: only the page itself can ask for anything."""
import json
import mimetypes
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..scenes.pictures import FILE, place_of
from ..scenes.scene import the_scene, the_state
from ..scenes.states import all_states
from ..scenes.timeline import MODES, played
from ..shared.docs import read
from ..shared.files import HOME, repo
from .game import game_of, stamp_of

APP = Path(__file__).resolve().with_name("app")
PORT = 4747  # or the next that's free
TRIES = 20
LOOK = 1.0  # seconds between two looks at whether something changed
MOST = 10_000_000  # bytes that the page can send
DRAWN = re.compile(re.escape(FILE) + r"[0-9a-f]{20}\.webp")  # what only a scene shows


class Canvas:
    """One game, as it was when somebody last looked."""

    def __init__(self, root):
        self.root, self.lock, self.stamp, self.game, self.files = root, threading.Lock(), None, None, set()
        self.layout = HOME / "canvas" / f"{root.name}.json"

    def now(self):
        """The game, read again only if something changed."""
        with self.lock:
            stamp = stamp_of(self.root)
            if stamp != self.stamp:
                self.game = game_of(self.root)
                self.files = {i["file"] for a in self.game["assets"] for i in a["items"]}
                self.stamp = stamp
            return self.game, str(stamp)

    def run(self, *args):
        """An assetcraft command of its own, so that it does exactly what it does in a terminal."""
        r = subprocess.run([sys.executable, "-m", "assetcraft", *args], cwd=self.root, capture_output=True, text=True)
        return {"ok": r.returncode == 0, "said": (r.stdout if r.returncode == 0 else r.stderr or r.stdout).strip()}


def handler(canvas, hosts):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def answer(self, body, type="application/json", code=200, keep=False):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=31536000, immutable" if keep else "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def refuse(self, code, why):
            self.close_connection = True
            self.answer({"ok": False, "said": why}, code=code)

        def ours(self):
            """Another site's page can reach this computer too, so only this one's is answered."""
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (not origin or origin.removeprefix("http://") in hosts)

        def do_GET(self):
            if not self.ours():
                return self.refuse(403, "This is only for the canvas's own page.")
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            if path == "/api/game":
                game, stamp = canvas.now()
                return self.answer({**game, "stamp": stamp})
            if path == "/api/who":
                return self.answer({"assetcraft": str(canvas.root)})
            if path == "/api/layout":
                return self.answer(canvas.layout.read_bytes() if canvas.layout.is_file() else {})
            if path == "/api/changes":
                return self.changes()
            if path.startswith("/file/"):
                name = path.removeprefix("/file/")
                canvas.now()
                if name not in canvas.files and not DRAWN.fullmatch(name) or not (file := place_of(canvas.root, name)).is_file():
                    return self.refuse(404, "There's no such file on the canvas.")
                return self.answer(file.read_bytes(), mimetypes.guess_type(name)[0] or "application/octet-stream", keep="?" in self.path)
            file = (APP / (path.lstrip("/") or "index.html")).resolve()
            if not file.is_relative_to(APP) or not file.is_file():
                return self.refuse(404, "There's nothing here.")
            self.answer(file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

        def changes(self):
            """Tells the page each time something changed, for as long as it's open."""
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.close_connection = True
            last = None
            while True:
                stamp = str(stamp_of(canvas.root))
                # A line that says nothing finds out whether the page is still there.
                self.wfile.write(f"data: {stamp}\n\n".encode() if stamp != last else b": still here\n\n")
                self.wfile.flush()
                last = stamp
                time.sleep(LOOK)

        def do_POST(self):
            if not self.ours() or self.headers.get("Content-Type") != "application/json":
                return self.refuse(403, "This is only for the canvas's own page.")
            length = int(self.headers.get("Content-Length") or 0)
            if length > MOST:
                return self.refuse(413, "That's too much.")
            try:
                body = json.loads(self.rfile.read(length))
            except ValueError:
                return self.refuse(400, "That isn't JSON.")
            if self.path == "/api/layout":
                canvas.layout.parent.mkdir(parents=True, exist_ok=True)
                new = canvas.layout.with_suffix(".new")
                new.write_text(json.dumps(body))
                new.replace(canvas.layout)
                return self.answer({"ok": True})
            if self.path in ("/api/scene", "/api/place"):
                return self.scene(body)
            game, _ = canvas.now()
            asset = next((a for a in game["assets"] if a["id"] == body.get("asset")), None)
            if not asset:
                return self.refuse(404, "That asset isn't there anymore.")
            if self.path == "/api/publish":
                item = next((i for i in asset["items"] if i["id"] == body.get("item") and i["draft"]), None)
                if not item:
                    return self.refuse(404, "That version isn't there anymore.")
                return self.answer(canvas.run("publish", item["pick"], "--kind", asset["kind"], "--to", str(body.get("to") or asset["to"])))
            if self.path == "/api/throw-away" and asset["hasDrafts"]:
                return self.answer(canvas.run("clean", f"{asset['object']}/{asset['name']}", "--kind", asset["kind"], "--yes"))
            self.refuse(404, "There's nothing like that to do.")

        def scene(self, body):
            """Plays a scene with what's being tried in it, or writes where things stand in it."""
            id, game = str(body.get("scene")).removeprefix("scene:"), canvas.now()[0]
            if id not in [s["id"] for s in game["scenes"]]:
                return self.refuse(404, "That scene isn't there anymore.")
            if self.path == "/api/place":
                try:
                    places = [f"{key}={int(x)},{int(y)}" for key, (x, y) in body["at"].items()]
                except (KeyError, TypeError, ValueError, AttributeError):
                    return self.refuse(400, "It needs where each one stands.")
                return self.answer(canvas.run("scene", "place", "--", id, *places))
            if body.get("mode") not in MODES or not isinstance(body.get("over"), dict):
                return self.refuse(400, "It needs what's tried in it.")
            docs = read(canvas.root)
            self.answer(played(canvas.root, the_scene(docs, id), game["assets"], all_states(docs), body["mode"], body["over"]))

        def handle_one_request(self):
            try:
                super().handle_one_request()
            except ConnectionError:  # the page was closed
                self.close_connection = True

        def log_message(self, *args):
            pass

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows that would share a port that's taken


def running(root, port):
    """Whether what's at that port is this game's canvas."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/who", timeout=2) as r:
            return json.loads(r.read()).get("assetcraft") == str(root)
    except (OSError, ValueError, AttributeError, urllib.error.URLError):
        return False


def served(canvas, port):
    """The server, at the port that's asked for, or at the first of ours that's free. Or the port where this game's canvas is open already."""
    for at in [port] if port is not None else range(PORT, PORT + TRIES):
        hosts = set()
        try:
            server = Server(("127.0.0.1", at), handler(canvas, hosts))
        except OSError:
            if port is None and running(canvas.root, at):
                return None, at
            continue
        hosts |= {f"{name}:{server.server_port}" for name in ("127.0.0.1", "localhost")}
        return server, server.server_port
    taken = f"Port {port} is" if port is not None else f"Ports {PORT} to {PORT + TRIES - 1} are all"
    sys.exit(f"{taken} taken. Give another with --port.")


def browse(url):
    """Open it in the user's browser, which on WSL is the one in Windows."""
    if "microsoft" in platform.release().lower():
        try:
            return subprocess.Popen(["explorer.exe", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass
    webbrowser.open(url)


def canvas(a):
    if a.project:
        if not a.project.is_dir():
            sys.exit(f"{a.project} isn't a folder.")
        os.chdir(a.project)
    if not (APP / "index.html").is_file():
        sys.exit("The canvas isn't built. In assetcraft's repository, run: npm ci && npm run build, in canvas/")
    root = repo()
    at = f"/#{the_scene(read(root), a.scene).ref}" if a.scene else f"/#{the_state(read(root), a.state).ref}" if a.state else ""
    server, port = served(Canvas(root), a.port)
    url = f"http://127.0.0.1:{port}{at}"
    print(f"{root.name}'s canvas: {url}" + ("" if server else ", which is open already"), flush=True)
    if not a.no_open:
        browse(url)
    if not server:
        return
    print("It shows each change as it's made. Ctrl+C stops it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
