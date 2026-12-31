"""The canvas's boards, which are kept on this computer and never in the project: each has its name, what's on it and where, and what's waiting
to be put on it.

The page puts things on a board and saves it. A command only says what's to go on one, as `link` does, by the names that `look` takes, such as
`toad/croak` or `scene:pond`, and canvas/src/links.ts puts those on once the board is open, since only the page knows where there's room.
Whatever is shown on a board is in its `shown` too, so that what's made of it later is linked to that board."""
import json
import re
import threading
import unicodedata

FIRST = "Main"  # the board that's always there, first, and has what a canvas from before there were boards had on it
MAIN = "main"


def id_of(name):
    """The same name is the same board. A character that an address can't have is in it by its number, so that two names in Japanese differ."""
    plain = re.sub(r"[^\x00-\x7f]", lambda c: f"-{ord(c[0]):x}-", unicodedata.normalize("NFC", name).lower())
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "board"


def read(path):
    """The boards, in their order. A layout from before there were boards is the first."""
    try:
        saved = json.loads(path.read_text())
    except (OSError, ValueError):
        saved = {}
    if not isinstance(saved.get("boards"), list):
        saved = {"boards": [{"id": MAIN, **{k: saved[k] for k in ("layout", "view") if k in saved}}], "shown": 0}
    return first(saved)


def first(saved):
    """Main is always there, first, and called Main, so that there's always a board, and the same one."""
    main = board_of(saved, MAIN) or {"id": MAIN}
    main["name"] = FIRST
    saved["boards"] = [main, *(b for b in saved["boards"] if b["id"] != MAIN)]
    return saved


def write(path, saved):
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(saved))
    new.replace(path)


def board_of(saved, id):
    return next((b for b in saved["boards"] if b["id"] == id), None)


# docqet:implements rule:board-links-keep-working
def called(saved, name):
    """The board by that name, also as the user renamed it."""
    id = id_of(name)
    return board_of(saved, id) or next((b for b in saved["boards"] if id_of(b.get("name", "")) == id), None)


# docqet:implements capability:show-work-on-board rule:agent-leaves-own-boards-alone
def show(saved, name, wants, named=True):
    """Puts these on the board by that name, which is started when there's none, and marks it for the user to see. Returns its ID.
    When nobody `named` it, and it's only called after what's on it, the user's own board by that name is left alone, for the first of
    "<name> 2", "<name> 3" and on that isn't theirs. What a command has shown something on has `shown`."""
    base, n = name, 1
    while (board := called(saved, name)) and not named and "shown" not in board:
        n += 1
        name = f"{base} {n}"
    if not board:
        board = {"id": id_of(name), "name": name}
        saved["boards"].append(board)
    board["wants"] = list(dict.fromkeys([*board.get("wants", []), *wants]))
    board["shown"] = list(dict.fromkeys([*board.get("shown", []), *wants]))
    saved["shown"] = board["at"] = saved.get("shown", 0) + 1
    board["fresh"] = True
    return board["id"]


# docqet:implements capability:compare-assets-on-boards
def saved_by_page(saved, body):
    """What the page says of one board: its name, layout and view, what it has taken of what was waiting, and that it's been seen. A board
    that's gone since, as when another tab closed it, only comes back when the page starts it, with what the page still knows was shown on it.
    Returns whether it's there."""
    board = board_of(saved, body["id"])
    if not board:
        if not body.get("start"):
            return False
        board = {"id": body["id"], **{key: body[key] for key in ("wants", "shown", "at") if key in body}}
        at = body.get("after")
        place = next((n + 1 for n, b in enumerate(saved["boards"]) if b["id"] == at), len(saved["boards"]))
        saved["boards"].insert(place, board)
    for key in ("name", "layout", "view"):
        if key in body:
            board[key] = body[key]
    if body.get("seen"):
        board["fresh"] = False
    took = set(body.get("took") or [])
    board["wants"] = [w for w in board.get("wants", []) if w not in took]
    return True


def order(saved, ids):
    """In the order the page has them. One it doesn't know of yet, as one that a command just started, stays after those."""
    at = {id: n for n, id in enumerate(ids)}
    saved["boards"].sort(key=lambda b: at.get(b["id"], len(ids)))


def close(saved, id):
    saved["boards"] = [b for b in saved["boards"] if b["id"] != id or id == MAIN]


def with_it(saved, spot):
    """The board that this was last shown on, by a link to it, to its asset or to its object. None when it's on none."""
    asset = spot.partition("@")[0]
    object = asset.partition("/")[0]
    has = [b for b in saved["boards"] if any(s.partition("@")[0] in (asset, object) for s in b.get("shown", []))]
    return max(has, key=lambda b: b.get("at", 0), default=None)


class Boards:
    """A project's boards, which the page and the commands change one at a time. `version` is another number after each change."""

    def __init__(self, path):
        self.path, self.lock, self.version = path, threading.Lock(), 0

    def all(self):
        with self.lock:
            return read(self.path)

    def change(self, how):
        with self.lock:
            saved = read(self.path)
            done = how(saved)
            write(self.path, first(saved))
            self.version += 1
            return done
