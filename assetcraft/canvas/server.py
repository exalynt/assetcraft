"""Serves the canvas to this computer's browser, and nobody else's: only the page itself can ask for anything."""
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..game.made import LOG
from ..project.delete import plan, plan_whole, seen_in, told, told_whole
from ..scenes.pictures import FILE, place_of
from ..scenes.scene import the_scene, the_state
from ..scenes.states import all_states
from ..scenes.timeline import alone, played
from ..shared.docs import read
from ..shared.files import repo
from . import boards
from .game import game_of, stamp_of
from .link import PORTS, STARTING, address, boards_file, browse, is_free, others, remember, remembered, running, running_at, show_on, spot_of
from .shown import keep, recall
from .undo import Undo

APP = Path(__file__).resolve().with_name("app")
CODE = Path(__file__).resolve().parents[1]  # assetcraft's own, which a canvas that's running has as it was when it started
LOOK = 1.0  # seconds between two looks at whether something changed
UNSEEN = 3600  # seconds that nobody has had it open, for one that was started by itself to stop
SETTLED = 3  # seconds that assetcraft's code has stayed the same, once it's changed, for it to be done being changed or installed
MOST = 10_000_000  # bytes that the page can send
REF = re.compile(r"scene:[a-z0-9-]+|object:[a-z0-9-]+(#[a-z0-9-]+)?")
SOUND = re.compile(r"[a-z0-9-]+/[a-z0-9-]+")
BOARD = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
DRAWN = re.compile(re.escape(FILE) + r"[0-9a-f]{20}\.webp")  # what only a scene shows


class Seen:
    """Whether anybody has the page open: one that's seen asks for what changes, and one that's hidden says it's still there each minute."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.lock, self.at, self.watching = clock, threading.Lock(), clock(), 0

    def here(self, by=0):
        with self.lock:
            self.at, self.watching = self.clock(), self.watching + by

    def gone(self):
        """Whether nobody has had it open for UNSEEN seconds, or since it started."""
        with self.lock:
            return not self.watching and self.clock() - self.at > UNSEEN


def code_of(folder):
    """Different whenever assetcraft's code has changed: once it's updated, or in the repository of an editable install."""
    found = []
    for at, _, names in os.walk(folder):
        for name in names:
            if name.endswith(".py"):
                try:
                    found.append((os.path.join(at, name), os.stat(os.path.join(at, name)).st_mtime_ns))
                except OSError:  # it's just being replaced
                    continue
    return hash(tuple(sorted(found)))


class Code:
    """Whether assetcraft's code is another than the canvas runs, so that it starts again with it: what the page gets comes from that code."""

    def __init__(self, folder=CODE, clock=time.monotonic):
        self.folder, self.clock = folder, clock
        self.ran = self.now = code_of(folder)
        self.at = clock()

    def changed(self):
        """Once it has changed, and stayed the same for SETTLED seconds since."""
        now = code_of(self.folder)
        if now != self.now:
            self.now, self.at = now, self.clock()
        return now != self.ran and self.clock() - self.at >= SETTLED

    def works(self):
        """Whether the canvas can start with it. If it can't, it's broken while it's being worked on, and the next change is waited for."""
        if subprocess.run([sys.executable, "-c", "import assetcraft.cli, assetcraft.canvas.server"], capture_output=True).returncode == 0:
            return True
        self.ran = self.now
        return False


class Canvas:
    """One game, as it was when somebody last looked."""

    def __init__(self, root):
        self.root, self.lock, self.stamp, self.game, self.files = root, threading.Lock(), None, None, set()
        self.since = str(time.time_ns())  # so that a page that was open reads the game again once it has started again
        self.seen = Seen()
        self.undo = Undo(root)
        self.layout = boards_file(root)
        if not self.layout.exists() and (before := self.layout.with_name(f"{root.name}.json")).is_file():  # from before 0.4.0
            shutil.copyfile(before, self.layout)
        self.boards = boards.Boards(self.layout)

    def now(self):
        """The game, read again only if something changed."""
        with self.lock:
            stamp = stamp_of(self.root)
            if stamp != self.stamp:
                if self.game is None:
                    recall(self.root)
                self.game = game_of(self.root)
                self.files = {i["file"] for a in self.game["assets"] for i in a["items"]}
                self.stamp = stamp
                keep(self.root, self.files)
            return self.game, self.stamped(stamp)

    def stamped(self, stamp):
        """The stamp that the page gets."""
        return f"{stamp}.{self.since}"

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

        # docqet:implements rule:only-this-computer-uses-the-canvas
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
            if path == "/api/boards":
                return self.answer(canvas.boards.all())
            if path == "/api/changes":
                return self.changes()
            if path == "/api/here":
                canvas.seen.here()
                return self.answer({"ok": True})
            if path.startswith("/file/"):
                name = path.removeprefix("/file/")
                if name not in canvas.files and not DRAWN.fullmatch(name):  # one the page knows of needs no look at every file, so a scene's come at once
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
            last, version = None, canvas.boards.version
            canvas.seen.here(1)
            try:
                while True:
                    stamp = canvas.stamped(stamp_of(canvas.root))
                    # A line that says nothing finds out whether the page is still there.
                    said = f"data: {stamp}\n\n" if stamp != last else ": still here\n\n"
                    if canvas.boards.version != version:  # what's on them, from a command or another tab
                        version = canvas.boards.version
                        said += f"event: boards\ndata: {version}\n\n"
                    self.wfile.write(said.encode())
                    self.wfile.flush()
                    last = stamp
                    time.sleep(LOOK)
            finally:
                canvas.seen.here(-1)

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
            if self.path in ("/api/board", "/api/close-board", "/api/order-boards", "/api/show"):
                return self.board(body)
            if self.path in ("/api/scene", "/api/place"):
                return self.scene(body)
            if self.path in ("/api/state", "/api/tune"):
                return self.state(body)
            if self.path == "/api/edit":
                return self.edit(body)
            if self.path == "/api/undo":
                return self.answer(canvas.undo.back(body.get("undo")))
            if self.path == "/api/stop":
                self.answer({"ok": True})
                return threading.Thread(target=self.server.shutdown, daemon=True).start()
            if self.path in ("/api/would-delete", "/api/delete") and "what" in body:
                return self.delete(body["what"])
            game, _ = canvas.now()
            asset = next((a for a in game["assets"] if a["id"] == body.get("asset")), None)
            if not asset:
                return self.refuse(404, "That asset isn't there anymore.")
            if self.path == "/api/throw-away" and asset["hasDrafts"] and body.get("item"):
                item = next((i for i in asset["items"] if i["id"] == body["item"] and i["draft"]), None)
                if not item or item["pick"] == f"{asset['object']}/{asset['name']}":
                    return self.refuse(404, "That version isn't there anymore.")
                return self.answer(canvas.run("clean", item["pick"], "--yes"))
            if self.path == "/api/throw-away" and asset["hasDrafts"]:
                return self.answer(canvas.run("clean", f"{asset['object']}/{asset['name']}", "--kind", asset["kind"], "--yes"))
            if self.path in ("/api/would-delete", "/api/delete"):
                name, kind = f"{asset['object']}/{asset['name']}", asset["kind"]
                if self.path == "/api/delete":
                    return self.answer(canvas.run("delete", name, *(["--kind", kind] if kind else []), "--yes"))
                try:
                    found = plan(canvas.root, name, kind)
                except SystemExit as e:
                    return self.answer({"ok": False, "said": str(e.code)})
                return self.answer({"ok": True, "uses": found["uses"], "goes": list(told(canvas.root, found))})
            self.refuse(404, "There's nothing like that to do.")

        def board(self, body):
            """Saves a board as the page has it, closes one, or puts what a command shows on one, by its name."""
            if self.path == "/api/show":
                name, wants = body.get("board"), body.get("wants")
                if not isinstance(name, str) or not name.strip() or not isinstance(wants, list) or not all(isinstance(w, str) for w in wants):
                    return self.refuse(400, "It needs the board's name, and what's shown on it.")
                named = body.get("named") is not False
                board = canvas.boards.change(lambda saved: boards.board_of(saved, boards.show(saved, name.strip(), wants, named)))
                return self.answer({"ok": True, "id": board["id"], "name": board["name"]})
            if self.path == "/api/order-boards":
                if not isinstance(ids := body.get("ids"), list) or not all(isinstance(id, str) for id in ids):
                    return self.refuse(400, "It needs the boards in their order.")
                canvas.boards.change(lambda saved: boards.order(saved, ids))
                return self.answer({"ok": True})
            if not isinstance(body.get("id"), str) or not BOARD.fullmatch(body["id"]):
                return self.refuse(400, "It needs which board.")
            if self.path == "/api/close-board":
                canvas.boards.change(lambda saved: boards.close(saved, body["id"]))
                return self.answer({"ok": True})
            if "name" in body and not (isinstance(body["name"], str) and body["name"].strip()) or not all(
                    isinstance(body.get(key, []), list) for key in ("took", "wants", "shown")) or not isinstance(body.get("at", 0), int):
                return self.refuse(400, "That isn't a board.")
            there = canvas.boards.change(lambda saved: boards.saved_by_page(saved, body))
            self.answer({"ok": True, "there": there})

        def edit(self, body):
            """Starts, changes, renames or takes out what's only written in the docs, which can all be undone."""
            if body.get("do") == "balance":
                if not all_volumes(sounds := body.get("volumes")):
                    return self.refuse(400, "It needs how loud each sound is.")
                return self.answer(canvas.undo.of(lambda: canvas.run("balance", "--", *(f"{name}={volume:g}" for name, volume in sounds.items()))))
            if body.get("do") == "label":
                return self.label(body)
            what, says, at = body.get("what"), body.get("says"), body.get("at")
            if not isinstance(what, str) or not REF.fullmatch(what):
                return self.refuse(400, "It needs what's changed.")
            if body.get("do") in ("new", "change") and isinstance(says, dict) and (at is None or type(at) is int):
                args = [body["do"], *(["--at", str(at)] if at else []), "--", what, json.dumps(says)]
            elif body.get("do") == "rename" and isinstance(body.get("to"), str):
                args = ["rename", "--", what, body["to"]]
            elif body.get("do") == "delete" and (what.startswith("scene:") or "#" in what):  # an object has files, so that's asked first
                args = ["delete", "--yes", "--", what]
            else:
                return self.refuse(400, "It needs what's changed in it.")
            self.answer(canvas.undo.of(lambda: canvas.run(*args)))

        def label(self, body):
            """Calls one version of an asset something else. It's only in the drafts' log, beside it."""
            game, _ = canvas.now()
            asset = next((a for a in game["assets"] if a["id"] == body.get("asset")), None)
            item = next((i for i in asset["items"] if i["id"] == body.get("item") and "label" in i), None) if asset else None
            if not item:
                return self.refuse(404, "That version isn't there anymore.")
            if not isinstance(to := body.get("to"), str):
                return self.refuse(400, "It needs what it's called.")
            log = canvas.root / Path(item["pick"]).parent / LOG
            self.answer(canvas.undo.of(lambda: canvas.run("label", "--", item["pick"], to), also=[log]))

        def delete(self, what):
            """Says what would go with an object, a state or a scene and what uses it, or deletes an object with all of its assets."""
            docs, whole = read(canvas.root), isinstance(what, str) and REF.fullmatch(what)
            if not whole:
                return self.refuse(400, "It needs what's deleted.")
            object, _, state = what.removeprefix("object:").partition("#")
            scenes = list(seen_in(docs, object, state or None)) if what.startswith("object:") else []
            if state:
                return self.answer({"ok": True, "scenes": scenes, "uses": [], "goes": []}) if self.path == "/api/would-delete" else self.refuse(400, "")
            if self.path == "/api/delete":
                return self.answer(canvas.run("delete", "--yes", "--", what))
            try:
                found = plan_whole(canvas.root, what)
            except SystemExit as e:
                return self.answer({"ok": False, "said": str(e.code)})
            self.answer({"ok": True, "scenes": scenes, "uses": [u for u in found["uses"] if not u.startswith("scene:")],
                         "goes": list(told_whole(canvas.root, found)), "lost": found["lost"]})

        def state(self, body):
            """Plays a state with what's being tried in it, or writes that in its object's doc."""
            ref, over, game = body.get("state"), body.get("over"), canvas.now()[0]
            if ref not in [s["ref"] for s in game["states"]]:
                return self.refuse(404, "That state isn't there anymore.")
            if not isinstance(over, dict) or not all(isinstance(what, dict) for what in over.values()):
                return self.refuse(400, "It needs what's tried in it.")
            if self.path == "/api/tune":
                return self.answer(canvas.run("scene", "tune", "--", ref, *settings_of(over)))
            docs = read(canvas.root)
            self.answer(alone(canvas.root, the_state(docs, ref), game["assets"], all_states(docs), over=over))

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
            if not isinstance(body.get("over"), dict):
                return self.refuse(400, "It needs what's tried in it.")
            docs = read(canvas.root)
            self.answer(played(canvas.root, the_scene(docs, id), game["assets"], all_states(docs), over=body["over"]))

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


def all_volumes(sounds):
    """Whether it's the names of sounds, each with how loud it is. assetcraft balance says what else is wrong with them."""
    return isinstance(sounds, dict) and bool(sounds) and all(SOUND.fullmatch(k) and type(v) in (int, float) for k, v in sounds.items())


def settings_of(over):
    """What's tried in a state, as `assetcraft scene tune` takes it."""
    for key, what in over.items():
        for field, value in what.items():
            for name, one in {f".{part}": v for part, v in value.items()}.items() if isinstance(value, dict) else [("", value)]:
                said = "" if one is None else ",".join(map(str, one)) if isinstance(one, list) else str(one)
                yield f"{key}.{field}{name}={said.lower() if isinstance(one, bool) else said}"


# docqet:implements rule:board-links-keep-working
def ports_for(root):
    """The one it had the last time comes first, so that links to it still work, and those that links to other projects have come last."""
    theirs = others(root)
    return list(dict.fromkeys([*filter(None, [remembered(root)]), *(p for p in PORTS if p not in theirs), *PORTS]))


# docqet:implements rule:only-this-computer-uses-the-canvas
def served(canvas, port):
    """The server, at the port that's asked for, or at the first of ours that's free. Or the port where this game's canvas is open already."""
    if port is None and (at := running_at(canvas.root)):
        return None, at
    for at in [port] if port is not None else ports_for(canvas.root):
        hosts = set()
        try:
            server = Server(("127.0.0.1", at), handler(canvas, hosts))
        except OSError:
            if port is None and running(canvas.root, at):
                return None, at
            continue
        hosts |= {f"{name}:{server.server_port}" for name in ("127.0.0.1", "localhost")}
        return server, server.server_port
    taken = f"Port {port} is" if port is not None else f"Ports {PORTS[0]} to {PORTS[-1]} are all"
    sys.exit(f"{taken} taken. Give another with --port.")


def stop(root):
    """Stops this project's canvas, whoever started it."""
    if not (port := running_at(root)):
        return print(f"{root.name}'s canvas isn't running.")
    ask = urllib.request.Request(address(port) + "api/stop", b"{}", {"Content-Type": "application/json"})
    urllib.request.urlopen(ask, timeout=STARTING).close()
    until = time.monotonic() + STARTING
    while not is_free(port) and time.monotonic() < until:
        time.sleep(0.1)
    print(f"{root.name}'s canvas has stopped.")


def stops_unseen(game, server):
    """Once nobody has had it open for an hour."""
    while not game.seen.gone():
        time.sleep(60)
    server.shutdown()


def stops_for_new_code(server, again):
    """Once assetcraft's code has changed, to start again with it at the same port, so that its links and a page that's open go on working."""
    code = Code()
    while not (code.changed() and code.works()):
        time.sleep(LOOK * 5)
    again.set()
    server.shutdown()


def canvas(a):
    if a.project:
        if not a.project.is_dir():
            sys.exit(f"{a.project} isn't a folder.")
        os.chdir(a.project)
    if a.stop:
        return stop(repo())
    if not (APP / "index.html").is_file():
        sys.exit("The canvas isn't built. In assetcraft's repository, run: npm ci && npm run build, in canvas/")
    root = repo()
    spot = the_scene(read(root), a.scene).ref if a.scene else the_state(read(root), a.state).name if a.state else spot_of(root, a.show) if a.show else ""
    game = Canvas(root)
    server, port = served(game, a.port)
    remember(root, port)  # before anybody knows the address
    name = a.scene or a.state or a.show
    if not spot:
        board = ""
    elif server:
        board = game.boards.change(lambda saved: boards.show(saved, name, [spot], named=False))
    else:
        board = show_on(port, name, [spot], named=False)["id"]
    url = address(port, board)
    print(f"{root.name}'s canvas{'' if server else ', which is open already'}: {url}", flush=True)
    if server:  # the first time takes the longest, so it's begun before the page asks
        threading.Thread(target=game.now, daemon=True).start()
    if not a.no_open:
        browse(url)
    if not server:
        return
    again = threading.Event()
    threading.Thread(target=stops_for_new_code, args=(server, again), daemon=True).start()
    if a.by_itself:
        threading.Thread(target=stops_unseen, args=(game, server), daemon=True).start()
    else:
        print("It shows each change as it's made. Ctrl+C stops it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    if again.is_set():  # in this process, so that it's still the one that was started, in the terminal or in the background
        print("assetcraft has changed, so the canvas starts again with it.", flush=True)
        os.execv(sys.executable, [sys.executable, "-m", "assetcraft", "canvas", "--no-open", "--port", str(port), *(["--by-itself"] if a.by_itself else [])])
