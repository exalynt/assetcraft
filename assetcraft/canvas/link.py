"""Links that go right to a board of the canvas, for `link`, the last line of `look`, and what a command made.

`link` puts things on a board by its name, as boards.py says, and its link is to that board: `#board:<id>`, which canvas/src/links.ts reads.
What's put on one goes by the names that `look` takes: `toad`, `toad/croak`, `toad/croaking`, `toad/croak@croak-s2` for one of its drafts,
and `scene:pond`. `look` and what makes a version link to the board that has it already.

When it isn't running, `link` starts it in the background, and that one stops by itself once nobody has had it open for an hour.
Any canvas starts again by itself once assetcraft's code changes, at the same port, as server.py says.
Nothing here stops it: only the user does. ASSETCRAFT_CANVAS=off has nothing start it, as on a computer with no browser."""
import json
import os
import platform
import shlex
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from ..game.made import by_label, labels
from ..project.assets import all_of
from ..scenes.scene import the_scene
from ..scenes.states import all_states
from ..shared.files import HOME, NAME, drafts_in, game_here, name_here, repo
from . import boards

PORTS = range(4747, 4767)  # the first that's free, unless the user gives another
STARTING = 60  # seconds that it can take to start, at most
STARTED = "The canvas wasn't running, so it was started, and opened in the user's browser at this. It stops by itself an hour after nobody has it open."

# ---------------------------------------------------------------- where it's running

def port_file(root):
    return HOME / "canvas" / f"{name_here(root)}.port"


# docqet:implements rule:board-links-keep-working
def remember(root, port):
    """So that a link from before still works when it's started again, and is never another project's."""
    path = port_file(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{port}\n")


def port_in(path):
    try:
        return int(path.read_text())
    except (OSError, ValueError):
        return None


def remembered(root):
    return port_in(port_file(root))


def others(root):
    """The ports that links to other projects have."""
    mine = port_file(root)
    return {port_in(p) for p in mine.parent.glob("*.port") if p != mine} - {None}


def running(root, port):
    """Whether what's at that port is this project's canvas."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/who", timeout=2) as r:
            return json.loads(r.read()).get("assetcraft") == str(root)
    except (OSError, ValueError, AttributeError, urllib.error.URLError):
        return False


def is_free(port):
    """Nothing has it. Asking what's there would say so too, but in WSL2 a closed port can take long to answer."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if os.name != "nt":  # on Windows that would share a port that's taken
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
        except (OSError, OverflowError):
            return False
    return True


def running_at(root):
    """The port of this project's canvas, or None when it isn't running."""
    ports = dict.fromkeys([*filter(None, [remembered(root)]), *PORTS])  # it can be at another one than was last written down
    return next((p for p in ports if not is_free(p) and running(root, p)), None)


def address(port, board=""):
    return f"http://127.0.0.1:{port}/" + (f"#board:{board}" if board else "")


def boards_file(root):
    return HOME / "canvas" / f"{name_here(root)}.json"


def browse(url):
    """Open it in the user's browser, which on WSL is the one in Windows, unless BROWSER says which."""
    if not os.environ.get("BROWSER") and "microsoft" in platform.release().lower():
        try:
            return subprocess.Popen(["explorer.exe", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass
    webbrowser.open(url)


def start(root):
    """This project's canvas, started in the background, which stops by itself. Its port, or None when it can't be."""
    if os.environ.get("ASSETCRAFT_CANVAS") == "off":
        return None
    away = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    process = subprocess.Popen([sys.executable, "-m", "assetcraft", "canvas", "--no-open", "--by-itself"], cwd=root,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **away)
    until = time.monotonic() + STARTING
    while process.poll() is None and time.monotonic() < until:  # it stops at once when it can't, as when it isn't built
        if port := running_at(root):
            return port
        time.sleep(0.2)
    return None


def show_on(port, name, wants, named):
    """Has the canvas put these on the board by that name, as `show` in boards.py does. Returns its ID and its name."""
    what = json.dumps({"board": name, "wants": wants, "named": named}).encode()
    ask = urllib.request.Request(address(port) + "api/show", what, {"Content-Type": "application/json"})
    with urllib.request.urlopen(ask, timeout=STARTING) as r:
        return json.loads(r.read())


def put_on(root, name, wants, named):
    """The address of the board by that name, with these on it, the name it has, and whether the canvas was started for it, and opened at it
    then. Without a name it's the canvas as it is. The address is None when it isn't running and can't be."""
    port, started = running_at(root), False
    if not port:
        port = start(root)
        started = bool(port)
    if not port:
        return None, name, False
    board = show_on(port, name, wants, named) if name else {"id": "", "name": ""}
    url = address(port, board["id"])
    if started:
        browse(url)
    return url, board["name"], started


# ---------------------------------------------------------------- what it goes to

def spot_of(root, what):
    """What's after the # in a link to this, by any name that `look` takes. "" is the canvas as it is."""
    docs, objects = all_of(root)
    if "@" in what and NAME.fullmatch(what.partition("@")[0]):  # a version by its label
        return spot_of_file(root, objects, by_label(root, *what.partition("@")[::2]).path.resolve())
    if (path := Path(what)).suffix and path.is_file() and path.resolve().is_relative_to(root):
        return spot_of_file(root, objects, path.resolve())
    return spot_named(docs, objects, what)


def spot_named(docs, objects, what):
    kind, _, rest = what.rpartition(":")
    if kind == "scene":
        return the_scene(docs, rest).ref
    if what == "project":
        return ""
    if kind == "collection":  # the canvas has nothing that's a whole one
        return "" if what in docs.all else sys.exit(f"There's no {what}.")
    id, _, name = rest.replace("#", "/").partition("/")
    object = next((o for o in objects if o.id == id), None)
    if not object:
        sys.exit(f"There's no object:{id}. There is: {', '.join(o.id for o in objects) or 'none'}.")
    if not name:
        return id
    if not any(x.id == name for x in object.assets) and f"{id}/{name}" not in all_states(docs):
        sys.exit(f"There's no {id}/{name}. `assetcraft show {id}` has its assets and its states.")
    return f"{id}/{name}"


def spot_of_file(root, objects, file):
    """The version that this file is of, or its asset when that's the published one."""
    for asset in (x for o in objects for x in o.assets):
        if file in asset.drafts:
            return f"{asset.name}@{file.stem}"
        if file.relative_to(root).as_posix() in asset.files:
            return asset.name
    sys.exit(f"{file.relative_to(root)} isn't a version of an asset. `assetcraft list` has what there is.")


def asset_of(objects, file):
    """The asset that a draft is a version of, or None for one that only shows something, such as a preview."""
    return next((x.name for o in objects for x in o.assets if file in x.drafts), None)


# ---------------------------------------------------------------- saying it

# docqet:implements capability:show-work-on-board
def link(a):
    root = repo()
    spots = [s for s in (spot_of(root, what) for what in a.what or ["project"]) if s]
    url, name, started = put_on(root, a.board or (", ".join(a.what) if spots else ""), spots, named=bool(a.board))
    if not url:
        print("The canvas isn't running, and wasn't started, so there's no link. The user can open it with: assetcraft canvas")
        return
    if started:
        print(STARTED)
    print(f"on the board {name}: {url}" if name else f"the canvas as it is: {url}")


def tell(what):
    """The same in a line, for what an agent has just looked at itself."""
    root = repo()
    if spot := spot_of(root, what):
        told(root, [spot])


def told(root, spots):
    """The link to the board that has these, or how to put them on one."""
    names = " ".join(shlex.quote(s) for s in spots)
    saved = boards.read(boards_file(root))
    board = boards.with_it(saved, *spots)
    if not board:
        some = next(filter(None, (boards.with_it(saved, s) for s in spots)), None)  # where some of them are, to go on with
        name = shlex.quote(some["name"]) if some else "<name>"
        print(f"for the user: `assetcraft link {names} --board {name}` puts {'them' if len(spots) > 1 else 'it'} on a board for them, "
              "named for what you're working on with them.")
    elif port := running_at(root):
        print(f"for the user, on the board {board['name']}: {address(port, board['id'])}")
    else:
        print(f"for the user: the canvas isn't running. `assetcraft link {names} --board {shlex.quote(board['name'])}` starts it, at that board.")


# ---------------------------------------------------------------- what a command made

def drafts_now():
    """The project, with when each draft last changed, to tell what a command makes. None outside of a project."""
    root = game_here()
    if not root or not (root / ".assetcraft").is_dir():
        return None
    return root, {p: p.stat().st_mtime_ns for p in drafts_in(root).glob("*/*") if p.is_file()}


def tell_made(before):
    """The link to the assets that have a version that's new since, for the user, or how to have one. Nothing when there's none."""
    if not before or not (after := drafts_now()) or after[0] != before[0]:
        return
    root, was = before
    new = [p.resolve() for p, changed in after[1].items() if was.get(p) != changed]
    if not new:
        return
    try:
        objects = all_of(root)[1]
    except SystemExit:  # what can't be read is the command's own to say
        return
    for name in called(objects, new):
        print("a new version:", name)
    if spots := list(dict.fromkeys(filter(None, (asset_of(objects, p) for p in new)))):
        told(root, spots)


def called(objects, new):
    """Each of these that's one of several versions to choose from, by the name that the commands take it by."""
    for x in (x for o in objects for x in o.assets if x.kind not in ("animation", "overlay", "sequence")):
        for p in (p for p in new if p in x.drafts):
            if label := labels(p.parent).get(p.name):
                yield shlex.quote(f"{x.name}@{label}")
