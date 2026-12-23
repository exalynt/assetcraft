"""Links that go right to something on the canvas, for `link`, the last line of `look`, and what a command made.

What a link goes to is after its #, and canvas/src/links.ts reads it: `toad`, `toad/croak`, `toad/croaking`, `toad/croak@croak-s2` for one of its
drafts, `scene:pond`, and `review` or `review:toad` for the review. Several are one after the other, with a comma between.

When it isn't running, `link` and `look` start it, in the background, and that one stops by itself once nobody has had it open for an hour.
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

from ..project.assets import all_of
from ..scenes.scene import the_scene
from ..scenes.states import all_states
from ..shared.files import HOME, drafts_in, game_here, name_here, repo

PORTS = range(4747, 4767)  # the first that's free, unless the user gives another
STARTING = 60  # seconds that it can take to start, at most
STARTED = "The canvas wasn't running, so it was started, and opened in the user's browser at this. It stops by itself an hour after nobody has it open."

# ---------------------------------------------------------------- where it's running

def port_file(root):
    return HOME / "canvas" / f"{name_here(root)}.port"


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


def address(port, *spots):
    """To all of these. Each one's commas are quoted, so that only those between them aren't."""
    spot = ",".join(urllib.parse.quote(s, safe=":/@") for s in spots if s)
    return f"http://127.0.0.1:{port}/" + (f"#{spot}" if spot else "")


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


def shown(root, spots):
    """The port of the canvas, started and opened at these when it wasn't running, and whether it was. None when it can't be had."""
    if port := running_at(root):
        return port, False
    if port := start(root):
        browse(address(port, *spots))
    return port, bool(port)


# ---------------------------------------------------------------- what it goes to

def spot_of(root, what, review=False):
    """What's after the # in a link to this, by any name that `look` takes. "" is the canvas as it is."""
    docs, objects = all_of(root)
    if (path := Path(what)).suffix and path.is_file() and path.resolve().is_relative_to(root):
        spot, asset = spot_of_file(root, objects, path.resolve()), True
    else:
        spot, asset = spot_named(docs, objects, what)
    if not review:
        return spot
    if asset:
        sys.exit(f"{what} is an asset, and a review is of an object, a state, a scene or the whole project.")
    return f"review:{spot}" if spot else "review"


def spot_named(docs, objects, what):
    """That, and whether it's an asset."""
    kind, _, rest = what.rpartition(":")
    if kind == "scene":
        return the_scene(docs, rest).ref, False
    if what == "project":
        return "", False
    if kind == "collection":  # the canvas has nothing that's a whole one
        return "", False if what in docs.all else sys.exit(f"There's no {what}.")
    id, _, name = rest.replace("#", "/").partition("/")
    object = next((o for o in objects if o.id == id), None)
    if not object:
        sys.exit(f"There's no object:{id}. There is: {', '.join(o.id for o in objects) or 'none'}.")
    if not name:
        return id, False
    asset = any(x.id == name for x in object.assets)
    if not asset and f"{id}/{name}" not in all_states(docs):
        sys.exit(f"There's no {id}/{name}. `assetcraft show {id}` has its assets and its states.")
    return f"{id}/{name}", asset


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

def link(a):
    root = repo()
    whats = a.what or ["project"]
    spots = [spot_of(root, what, a.review) for what in whats]
    shows = spots[:1] if a.review else spots  # a review is of one thing
    port, started = shown(root, shows)
    if not port:
        opens = f" --show {shlex.quote(whats[0])}" if a.what and not a.review and spots[0] else ""
        print(f"The canvas isn't running, and wasn't started, so there's no link. The user can open it with: assetcraft canvas{opens}")
        return
    if started:
        print(STARTED)
    if len(shows) > 1:
        print(f"all of them: {address(port, *shows)}")
    for what, spot in zip(whats, spots):
        print(f"{what}: {address(port, spot)}" if a.what else address(port, spot))


def tell(what):
    """The same in a line, for what an agent has just looked at itself."""
    root = repo()
    spot = spot_of(root, what)
    port, started = shown(root, [spot])
    if started:
        print(STARTED)
    if port:
        print("for the user, on the canvas:", address(port, spot))
    else:
        print(f"for the user: the canvas isn't running. They can open it with: assetcraft canvas{f' --show {shlex.quote(what)}' if spot else ''}")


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
    spots = list(dict.fromkeys(filter(None, (asset_of(objects, p) for p in new))))
    if not spots:
        return
    if port := running_at(root):
        print("for the user, on the canvas:", address(port, *spots))
    else:
        print(f"for the user: the canvas isn't running. `assetcraft link {' '.join(spots)}` starts it, and has the link.")
