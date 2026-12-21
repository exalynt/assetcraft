"""Links that go right to something on the canvas, when it's running. Nothing here starts or stops it: only the user does.

What a link goes to is after its #, and canvas/src/links.ts reads it: `toad`, `toad/croak`, `toad/croaking`, `toad/croak@croak-s2` for one of its
drafts, `scene:pond`, and `review` or `review:toad` for the review."""
import json
import os
import shlex
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from ..project.assets import all_of
from ..scenes.scene import the_scene
from ..scenes.states import all_states
from ..shared.files import HOME, name_here, repo

PORTS = range(4747, 4767)  # the first that's free, unless the user gives another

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


def address(port, spot=""):
    return f"http://127.0.0.1:{port}/" + (f"#{urllib.parse.quote(spot, safe=':/@')}" if spot else "")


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


# ---------------------------------------------------------------- saying it

def link(a):
    root = repo()
    whats = a.what or ["project"]
    spots = [spot_of(root, what, a.review) for what in whats]
    port = running_at(root)
    if not port:
        opens = f" --show {shlex.quote(whats[0])}" if a.what and not a.review and spots[0] else ""
        print(f"The canvas isn't running, so there's no link. Only the user opens it, and can with: assetcraft canvas{opens}")
        return
    for what, spot in zip(whats, spots):
        print(f"{what}: {address(port, spot)}" if a.what else address(port, spot))


def tell(what):
    """The same in a line, for what an agent has just looked at itself."""
    root = repo()
    spot, port = spot_of(root, what), running_at(root)
    if port:
        print("for the user, on the canvas:", address(port, spot))
    else:
        print(f"for the user: the canvas isn't running. They can open it with: assetcraft canvas{f' --show {shlex.quote(what)}' if spot else ''}")
