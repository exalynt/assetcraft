"""Works out a scene: which picture is where at each moment, and when each sound starts. The page and preview.py only show what's here.

Everything comes out as tracks, back to front. A track is one picture or sheet, with
- `at` and `until`: when it's there, in ms. Without `until`, it stays.
- `from`: when its first frame was, `steps`: each frame and its ms, and `every`: after how many ms it starts over. Without `every`, it plays once,
  and then holds its last frame if it's to `hold`, or is gone.
- `points`: where its left top corner is, each from one moment to the next. A thing only ever moves by whole pixels. With `round`, they
  start over after that many ms, as they do for what follows a spot on an animation that goes on and on.
- `flip`: whether it's mirrored in its own place.
- `state`: the ID of the state whose first piece it is, and `piece` the key of one of the others.
- `part`: for what a step adds, which step that is, and which of what it adds. Both are from 0.
- `light`: it's added to what's behind it, as light is.
- `repeats`: the picture is there again after every so many pixels to both sides, for as wide as the second number says.
- `moves`: what goes on beside that, for what sways, turns or scrolls. It's a list, since a piece can do so in an object that does too: its own comes
  first, and then its object's. Each has `sway`, `turns` around the place that `around` says at each moment, just as `points` do, and `view`, which is
  how far the view has it moved. `place_at` in moving.py puts all of them together. What sways goes by the scene's time, so it doesn't start over when
  the object does something else.

It knows nothing about what a scene is for. A thing does what the script says when it says so, and nothing in it reacts to anything.
"""
import copy
import math

from ..canvas.shown import REST, take_of
from ..shared.kept import home_of
from .moving import reach, value_at
from .pictures import at_size, effects_on, or_why, origin_of, own_of
from .script import ADD, ASSET, EASES, VIEW, WAIT, as_list, id_of, named, waited_for, wrong_in
from .states import keys_of_pieces, tuned, with_cues

MODES = ("newest", "published")  # with the drafts that are being tried, or only with what's published
NOTHING = "isn't published, and there are no drafts of it on this computer"
UNMADE = 600  # ms that something takes when there's nothing of it here
BLANK = (48, 64)  # and how big it's shown
PAUSE = 600  # ms that a state holds its end, by itself, before it starts over
LEAST = 3000  # ms that one that goes on and on is played by itself
MOST_ROUNDS = 20_000  # ms that it's played at most, so that all that sways in it comes out even too


class Wrong(Exception):
    """Something a script asks for that can't be."""


# docqet:implements capability:play-scene capability:stage-scene
def played(root, doc, stock, states, mode="newest", over=None, draws=True):
    """A scene as it stands, and as it plays. `stock` is every asset it could use, as the page has them, and `states` every state, by its name.
    `over` is what's tried in place of what its doc says of an object: {"toad": {"at": [140, 226], "shows": "hop", "wears": {"mud": 1}, "flip": True}}.
    Without `draws`, nothing is drawn that it needs and the game has no file of, for when it's only asked what happens."""
    if wrong := list(wrong_in(doc.data)):
        return {"wrong": wrong, "notes": []}
    play = Play(root, doc.data, stock, states, mode, over or {}, draws)
    out = {"size": doc.data["size"], "repeat": bool(doc.data.get("repeat")), "objects": play.about(), "wrong": play.wrong, "notes": play.notes}
    out["still"] = play.still()
    if doc.data.get("script") and len(play.placed) == len(doc.data["objects"]):  # or it would name what isn't there
        out["script"] = play.script()
    elif any(a.plays[0][1].sound and a.plays[0][1].item for a in play.placed.values()):  # a sound among them goes on and on, so there's something to play
        out |= {"script": play.script(), "repeat": True}
    out["notes"], out["spots"] = list(dict.fromkeys(play.notes)), sorted(play.followed)
    return out


# docqet:implements capability:line-up-state
def alone(root, state, stock, states, mode="newest", draws=True, over=None):
    """One state by itself, as if it were a scene: as large as all of it takes, and over and over. `over` is what's tried in place of what
    its doc says of a piece, by its key: {"spark": {"at": [96, 93], "after": "kick.hit - 40"}, "kick": {"cues": {"hit": 9}}}."""
    if over:
        try:
            state, stock = tuned(state, over), with_cues(state, stock, over)
        except ValueError as e:
            return {"wrong": [str(e)], "notes": []}
        states = states | {state.name: state}
    if state.wrong:
        return {"wrong": state.wrong, "notes": []}
    if any((a["object"], a["name"]) == (state.object, state.id) for a in stock):
        return {"wrong": [f"{state.ref} has the ID of one of its object's assets, so a scene couldn't tell them apart"], "notes": []}
    act = {"play": state.id, "stay": True}
    data = {"size": [1, 1], "objects": [{"shows": state.ref, "at": [0, 0]}], "script": [{state.object: act}, {"wait": PAUSE}]}
    play = Play(root, data, stock, states, mode, {}, draws)
    out = {"repeat": True, "wrong": play.wrong, "notes": play.notes}
    if play.placed:
        shown = play.placed[state.object].plays[0][1]
        if shown.length is None or shown.loop:  # whole rounds, so that it starts over without a jump
            act["ms"] = rounds_for(shown)
            del data["script"][1]
        out |= {"objects": play.about(), "still": play.still(), "script": play.script(), "pieces": play.told_of(state, shown)}
        framed(out)
    out["notes"], out["spots"] = list(dict.fromkeys(play.notes)), sorted(play.followed)
    return out


def rounds_for(shown):
    """How long a state that goes on and on is played: a few seconds, and until everything in it was heard once."""
    longest = max([LEAST, *(p.length for _, p, _ in shown.pieces if p.length)])
    one = sum(ms for _, ms in shown.steps)
    sways = [round(s["ms"]) for s in (shown.sways, *(spec.get("sways") for spec, _, _ in shown.pieces)) if s]
    if sways:
        even = math.lcm(*filter(None, [one, *sways]))
        one = even if even <= MOST_ROUNDS else one or sways[0]
    return math.ceil(longest / one) * one if one else longest


def framed(out):
    """Give it the size of all that's ever shown in it, with its left top corner at 0,0."""
    tracks = [*out["still"], *out["script"]["tracks"]]
    left, top, right, bottom = (f(edge) for f, edge in zip((min, min, max, max), zip(*map(reach, tracks)))) if tracks else (0, 0, 1, 1)
    for t in tracks:
        t["points"] = [[at, x - left, y - top] for at, x, y in t["points"]]
        for move in t.get("moves", []):
            if "around" in move:
                move["around"] = [[at, x - left, y - top] for at, x, y in move["around"]]
    for o in out["objects"]:
        o["at"] = [o["at"][0] - left, o["at"][1] - top]
    out["size"] = [right - left, bottom - top]


def keys_of(data):
    ids = [id_of(p) for p in data["objects"]]
    return [f"{id}:{n + 1}" if (n := ids[:i].count(id)) else id for i, id in enumerate(ids)]


def going(start, end, at, ms, ease=None):
    """Each pixel on the way from one place to another, and when it's there."""
    when = EASES[ease][1] if ease else lambda p: p
    (x, y), dx, dy = start, end[0] - start[0], end[1] - start[1]
    count = max(abs(dx), abs(dy), 1)
    return [(at + ms * when(i / count), x + round(dx * i / count), y + round(dy * i / count)) for i in range(1, count + 1)]


class Shown:
    """One asset as a scene shows it: the version, and how it lies around the place it's put."""

    def __init__(self, play, asset, size=None):
        self.asset, self.item = asset, None
        self.state, self.pieces = None, []  # of a state, whose first piece this is: its others, each with when it comes on in it
        self.turn, self.sways = 0, None  # and what it says of all of them
        items = asset["items"]
        newest = max((i for i in items if i["draft"]), key=lambda i: int(i["stamp"]), default=None) or next(iter(items), None)
        self.item = newest if play.mode == "newest" else next((i for i in items if not i["draft"]), None)
        self.timed = self.item or newest  # what isn't published yet still takes its time
        self.sound = asset["type"] in ("sfx", "music", "voice")
        self.picture, self.file = None, None
        self.steps, self.loop = [], False
        if self.timed and "picture" in self.timed:
            p = self.timed["picture"]
            self.steps, self.loop = [list(s) for s in p["steps"]], p.get("loop", False)
            if self.steps and not self.loop:
                self.steps[-1][1] -= REST  # a pause that the canvas puts there
        self.length = sum(ms for _, ms in self.steps) if self.steps else None if self.timed else UNMADE
        if self.sound and self.timed:
            self.length = round(self.timed["sound"]["seconds"] * 1000)
        self.origin = None  # an effect's
        if self.item and "picture" in self.item:
            p = self.item["picture"]
            self.picture = {"w": p["w"], "h": p["h"], "cols": p["cols"]}
            self.file = {"file": self.item["file"], "stamp": self.item["stamp"]}
            self.own = self.item.get("own") or [0, 0, p["w"], p["h"]]
            if asset["type"] == "effect":
                found, why = or_why(lambda: origin_of(play.root, asset, self.item)) if play.draws or "origin" in self.item else (None, None)
                if why:
                    play.note(f"{play.name(asset)} may be a little out of place, since where its origin is isn't known: {why}")
                self.origin, self.own = found or ([p["w"] // 2, p["h"] // 2], self.own)
            elif asset["kind"] == "sequence" and "own" not in self.item and play.draws:
                found, why = or_why(lambda: own_of(play.root, asset, self.item))
                self.own = found or self.own
                if why:
                    play.note(f"{play.name(asset)} may be a little out of place, since where its sprite is in it isn't known: {why}")
            elif asset["type"] == "ui":
                made = at_size(play.root, asset, self.item, size)
                if made:
                    self.picture = {"w": made["w"], "h": made["h"], "cols": 1}
                    self.file, self.own = {"file": made["file"], "stamp": made["stamp"]}, [0, 0, made["w"], made["h"]]
                elif size:
                    play.note(f"{play.name(asset)} doesn't stretch, so it's at its own size. `assetcraft ui` makes what does")
        elif not self.sound:
            w, h = size or BLANK
            self.picture, self.own = {"w": w, "h": h, "cols": 1}, [0, 0, w, h]
        if not self.sound:
            x, y, w, h = self.own
            # It stands on the middle of its own frame's bottom, and an effect is where its origin is.
            self.corner = (-self.origin[0], -self.origin[1]) if self.origin else (-(x + w // 2), -(y + h))
            self.odd = 0 if self.origin else w % 2
            # From the place it's put to the one it turns around, which is the same one when its doc says nothing.
            px, py = asset.get("pivot") or (None, None)
            self.pivot = (0, 0) if px is None else (self.corner[0] + x + px, self.corner[1] + y + py)

    def place(self, size):
        """Where it goes when nobody says: standing on the bottom of the scene, or filling it, for an effect that does."""
        if not self.origin:
            return size[0] // 2, size[1]
        x, y, w, h = self.own
        return (size[0] - w) // 2 - x + self.origin[0], (size[1] - h) // 2 - y + self.origin[1]

    def track(self, steps=None, **more):
        """What's the same for it wherever it's shown."""
        picture = {"steps": self.steps if steps is None else steps, **self.picture, **(self.file or {"todo": self.asset["name"]})}
        light = {"light": True} if self.asset.get("light") else {}
        return {"object": self.asset["object"], "asset": self.asset["id"], **picture, **light, **more}

    @property
    def goes_on(self):
        """Whether it has no end of its own."""
        return self.loop or self.length is None

    def filling(self, ms):
        """Its steps for so long, over and over if it goes on."""
        if not self.steps:
            return [[0, ms]]
        if not self.loop:
            return self.steps
        out, left = [], ms
        while left > 0:
            for cell, lasts in self.steps:
                if left > 0:
                    out.append([cell, min(lasts, left)])
                left -= lasts
        return out

    def heard(self):
        return {**{k: self.asset[k] for k in ("object", "name")}, "asset": self.asset["id"], **{k: self.item[k] for k in ("file", "stamp")}}


def off(spots, spec):
    """Those places, as far off as a state's piece says it is from the spot it follows."""
    dx, dy = spec.get("offset", (0, 0))
    return [(t, x + dx, y + dy) for t, x, y in spots]


def mirrored(corner, width, odd):
    """Where something is when what it belongs to is mirrored: as far on the other side."""
    return -corner[0] - width + odd, corner[1]


def moved(sway, turns, around, mirrored):
    """One of a track's `moves`, or nothing when it doesn't. A mirrored one sways the other way."""
    out = {}
    if sway:
        (x, y), side = sway.get("by", (0, 0)), -1 if mirrored else 1
        out["sway"] = {"by": [side * x, y], "turn": side * sway.get("turn", 0), "ms": sway["ms"], "after": sway.get("after", 0)}
    if turns:
        out["turns"] = [[round(at), *more] for at, *more in turns]
    if turns or sway and sway.get("turn"):
        out["around"] = around
    return out


class Actor:
    """One object in the scene, and what becomes of it."""

    def __init__(self, play, placed, over):
        self.id = id_of(placed)
        self.object = ASSET.fullmatch(placed["shows"])[1]
        self.size, self.volume = placed.get("size"), placed.get("volume", 1)
        shown = play.find(f"{self.object}/{over['shows']}" if over.get("shows") else named(placed["shows"]), self.size)
        self.shows = shown.asset
        at = over.get("at") or placed.get("at")
        self.at = (0, 0) if shown.sound else tuple(at or shown.place(play.size))
        self.points = [(0, *self.at)]  # where it is from each moment on
        self.flips = [(0, bool(over.get("flip", placed.get("flip", False))))]
        self.turns = [(0, 0, placed.get("turn", 0), placed.get("turn", 0), None)]  # when it starts to turn, for how long, from where to where, and how
        self.scroll, self.repeats = placed.get("scroll", 1), placed.get("repeats", False)
        self.wears = [(0, over.get("wears", placed.get("wears", {})))]
        self.plays = [(0, shown, "idle")]  # what it shows from each moment on: as it stands, once, or held at its end

    @staticmethod
    def now(what, t):
        """What one of those lists says at this moment."""
        return next((e for e in reversed(what) if e[0] <= t), what[0])


class Play:
    def __init__(self, root, data, stock, states, mode, over, draws):
        self.root, self.data, self.mode, self.draws = root, data, mode, draws
        self.size, self.wrong, self.notes, self.seen, self.worn_on = data["size"], [], [], {}, {}
        self.views = []  # where the view goes, once the script is worked out: when, for how long, from where to where, and how
        self.followed = set()  # the spots that something goes along with, by their assets' IDs
        self.states = states
        self.stock = {}
        for asset in stock:  # two of a name can only be told apart by their doc, so what's seen comes first
            name = f"{asset['object']}/{asset['name']}"
            if name not in self.stock or self.stock[name]["type"] in ("sfx", "music", "voice"):
                self.stock[name] = asset
        self.placed = {}  # by what the page and `scene place` call each: its ID, with a number from the second on that has it
        told = {who for step in data.get("script") or [] for who in step}
        for key, placed in zip(keys_of(data), data["objects"]):
            try:
                if key != id_of(placed) and id_of(placed) in told:
                    raise Wrong(f"there's more than one {id_of(placed)}, and the script names it. Give the others an `id` of their own")
                self.placed[key] = Actor(self, placed, over.get(key, {}))
            except Wrong as e:
                self.fail(e)

    def fail(self, why):
        if str(why) not in self.wrong:
            self.wrong.append(str(why))

    def note(self, text):
        self.notes.append(text)

    @staticmethod
    def name(asset):
        return f"object:{asset['object']}#{asset['name']}"

    def asset(self, name):
        if name not in self.stock:
            raise Wrong(f"there's no object:{name.replace('/', '#')}. `assetcraft list` has what there is" if "/" in name else
                        f"object:{name} has no states, so say which of its assets, such as object:{name}#idle")
        return self.stock[name]

    def find(self, name, size=None):
        """An asset or a state, by its name."""
        return self.put_together(self.states[name], size) if name in self.states and name not in self.stock else self.shown(self.asset(name), size)

    # docqet:implements capability:put-together-state
    def put_together(self, state, size=None):
        """A state: its first piece, which knows the others."""
        key = state.ref, tuple(size or ())
        if key not in self.seen:
            if state.wrong:
                raise Wrong(f"{state.ref} isn't right in its object's doc: {state.wrong[0]}")
            leads, *others = state.pieces
            lead = copy.copy(self.shown(self.asset(named(leads["shows"])), size or leads.get("size")))
            if lead.sound:
                raise Wrong(f"{state.ref} starts with {leads['shows']}, which is a sound. The first piece is one that's seen, and the sounds come after it")
            lead.state, lead.turn, lead.sways = state.id, leads.get("turn", 0), leads.get("sways")
            shown = [(p, self.shown(self.asset(named(p["shows"])), p.get("size"))) for p in others]
            all = [(leads, lead), *shown]
            lead.pieces = [({**p, "key": key}, one, self.comes(state, p, all, ())) for (p, one), key in zip(shown, keys_of_pieces(state.pieces)[1:])]
            self.seen[key] = lead
        return self.seen[key]

    # docqet:implements rule:waiting-moves-with-its-moment rule:unmade-asset-is-no-mistake
    def comes(self, state, piece, pieces, going):
        """When a piece comes on, in ms from the state's start: `after` so many, or at a cue of another, or so long from that. Never before the start."""
        after = piece.get("after", 0)
        if not isinstance(after, str):
            return after
        what, cue, more = waited_for(after)
        if what in going:
            raise Wrong(f"{state.ref}: {what} waits for something that waits for {what}")
        found = [(p, shown) for p, shown in pieces if named(p["shows"]).partition("/")[2] == what and p is not piece]
        if not found:
            raise Wrong(f"{state.ref}: `after: {after}` waits for {what}, which isn't one of its other pieces")
        p, shown = found[0]
        begins = self.comes(state, p, pieces, (*going, what))
        if cue in (shown.timed or {}).get("cues", {}):
            return max(0, begins + shown.timed["cues"][cue] + more)
        cues = shown.asset.get("cues") or ()
        if shown.timed or cues and cue not in cues:
            raise Wrong(f"{state.ref}: `after: {after}`: {what} has no cue `{cue}`, or one past its last frame. "
                        f"Its object's doc has them, such as `cues: {{{cue}: 13}}`")
        return begins  # there's nothing of it here to say when, as in a scene

    def shown(self, asset, size=None):
        key = asset["id"], tuple(size or ())
        if key not in self.seen:
            self.seen[key] = Shown(self, asset, size)
            if not self.seen[key].item:
                self.note(f"{self.name(asset)} " + ("isn't published yet" if asset["items"] else NOTHING))
        return self.seen[key]

    def about(self):
        """What's in it, for the panel and for `show`."""
        return [{"key": key, "object": a.object, "shows": a.shows["id"], "state": a.plays[0][1].state, "at": list(a.at), "flip": a.flips[0][1],
                 "wears": a.wears[0][1], "sound": self.shown(a.shows).sound, "turn": a.turns[0][2], "scroll": a.scroll, "repeats": a.repeats}
                for key, a in self.placed.items()]

    def told_of(self, state, lead):
        """Each of a state's pieces, for whoever changes it or builds it: when it comes on, for how long, and where it is in the first one's own frame."""
        def told(key, spec, shown, comes):
            return {"key": key, "shows": spec["shows"], "asset": shown.asset["id"], "sound": shown.sound, "comes": round(comes),
                    "ms": spec.get("ms", None if shown.goes_on else shown.length),
                    **{k: spec[k] for k in ("after", "follows", "offset", "volume", "behind", "flip", "turn", "sways") if k in spec},
                    **({"cut": True} if "ms" in spec else {}),
                    **({"file": shown.item["file"], "draft": shown.item["draft"]} if shown.item else {})}
        starts = [sum(ms for _, ms in lead.steps[:n]) for n in range(len(lead.steps))]
        timed = lead.timed or {}
        # `by` is from the corner of its picture to the pixel that its place is of, and for the first, to where the others' places are counted from.
        first = told(keys_of_pieces(state.pieces)[0], state.pieces[0], lead, 0) | {"by": list(lead.own[:2])}
        out = [first | {"starts": starts, "numbers": timed.get("numbers", []), "cues": timed.get("cues", {}), "loop": lead.goes_on}]
        for spec, shown, comes in lead.pieces:
            piece = told(spec["key"], spec, shown, comes)
            if not shown.sound:
                (x, y), (left, top) = self.on_body(lead, spec.get("at")), lead.own[:2]
                if spot := spec.get("follows"):
                    actor = self.placed[state.object]
                    [(_, x, y), *_] = off(self.spots(actor, lead, spot, 0, comes, comes + 1, "once"), spec) or [(0, None, None)]
                piece["by"] = [-shown.corner[0], -shown.corner[1]]
                piece["place"] = [x - left, y - top] if x is not None else None
            out.append(piece)
        return out

    # ---------------------------------------------------------------- as it stands, and as it plays

    def still(self):
        """Everything where it starts, each thing over and over."""
        return [t for key, a in self.placed.items() for t in self.with_pieces(a, key, None)[0]]

    def with_pieces(self, actor, key, length):
        """One object's pictures, with those of its states' other pieces, and their sounds."""
        behind, front, sounds = [], [], []
        for added, back in self.pieces_of(actor, length):
            (behind if back else front).extend(self.added({**added, "actor": actor, "owner": key}, {}, length))
            if length is not None and (sound := self.heard(added, length)):
                sounds.append(sound)
        return [*behind, *self.tracks_of(actor, key, length), *front], sounds

    def script(self):
        """The script from start to end: its tracks, its sounds, when each step starts, and what happens when."""
        by_id, t, starts, says, adds, parts, end = {a.id: a for a in reversed(self.placed.values())}, 0, [], [], [], [], 0
        for n, step in enumerate(self.data.get("script") or [], 1):
            starts.append(round(t))
            try:
                lasts, tail, acts, on = self.step(step, t, by_id, adds, says)
            except Wrong as e:
                self.fail(f"step {n}: {e}")
                break
            for i, added in enumerate(on):
                added["part"] = [n - 1, i]
            parts.append({"at": round(t), "ends": round(lasts), "acts": acts,
                          "adds": [{"at": round(a["at"]), "ms": None if a["until"] is None else round(a["ms"])} for a in on]})
            t, end = lasts, max(end, lasts, tail)
        if not starts:  # nothing happens, so it's until every sound that's there was heard once
            end = max([LEAST, *(shown.length for a in self.placed.values() if (shown := a.plays[0][1]).sound)])
        length = max(1, round(end))
        tracks, sounds = {}, [s for a in self.placed.values() if (s := self.ambience(a, length))]
        for key, a in self.placed.items():
            tracks[key], heard = self.with_pieces(a, key, length)
            sounds += heard
        front, around = [], {key: ([], []) for key in self.placed}  # an ID is also the key of the first that has it
        for added in adds:
            behind = added["spec"].get("behind")
            on = behind or added["spec"].get("follows", "").partition(".")[0]
            made = list(self.added(added, by_id, length))
            (around[on][0 if behind else 1] if on else front).extend(made)
        sounds += [s for a in adds if (s := self.heard(a, length))]
        return {"length": length, "steps": starts, "parts": parts, "says": sorted(says, key=lambda s: s[0]), "sounds": sounds, **self.view_move(1),
                "tracks": [t for key in self.placed for t in (*around[key][0], *tracks[key], *around[key][1])] + front}

    def step(self, step, start, by_id, adds, says):
        """What one step does, which all starts together. Returns when the next one can start, when the last of what's added is over, and for
        whoever changes it, when each thing in it comes on."""
        queues, acts, on = {who: as_list(does) for who, does in step.items() if who not in (ADD, WAIT)}, [], []
        begun, going = {}, set()

        def shown_in(who, act):
            return self.find(f"{by_id[who].object}/{act['play']}") if "play" in act else None

        def lasts(who, act):
            shown = shown_in(who, act)
            if shown and shown.sound:
                raise Wrong(f"{who} can't play {act['play']}, which is a sound. Put it under `{ADD}`")
            if "ms" in act:
                return act["ms"]
            if shown and shown.length is not None and not shown.loop:
                return shown.length
            if shown:
                raise Wrong(f"{who} plays {act['play']}, which {'goes on and on' if shown.loop else 'is a still picture'}, so say for how many `ms`")
            if "to" in act:
                raise Wrong(f"{'the view' if who == VIEW else who} goes to {act['to']}, so say in how many `ms`")
            return 0

        def begins(who, k):
            """When this one of its queue starts."""
            if (who, k) not in begun:
                if (who, k) in going:
                    raise Wrong(f"{who} waits for something that waits for {who}")
                going.add((who, k))
                before = begins(who, k - 1) + lasts(who, queues[who][k - 1]) if k else start
                begun[who, k] = waits(queues[who][k].get("after", 0), before)
            return begun[who, k]

        # docqet:implements rule:waiting-moves-with-its-moment rule:unmade-asset-is-no-mistake
        def waits(after, before):
            if not isinstance(after, str):
                return before + after
            who, name, more = waited_for(after)
            if who not in queues:
                raise Wrong(f"`after: {after}` needs {who} to play something in the same step")
            unsaid = []  # what isn't here, and may have it: its doc names that cue, or none yet, since it's still to be made
            for k, act in enumerate(queues[who]):
                shown = shown_in(who, act)
                if shown and name in (shown.timed or {}).get("cues", {}):
                    return max(before, begins(who, k) + shown.timed["cues"][name] + more)
                if shown and not shown.timed:
                    cues = shown.asset.get("cues")
                    if name in (cues or ()) or not cues:
                        unsaid.append((name not in (cues or ()), k, act["play"]))
            if unsaid:  # only its frames say when
                _, k, play = min(unsaid)
                self.note(f"`after: {after}` is when {play} starts, since there's nothing of that here to say when its cue comes")
                return max(before, begins(who, k))
            names = " and ".join(act["play"] for act in queues[who] if "play" in act) or "nothing"
            raise Wrong(f"`after: {after}`: {who} plays {names} here, with no cue `{name}`, "
                        f"or one past its last frame. Its object's doc has them, such as `cues: {{{name}: 13}}`")

        over, tail = start + step.get(WAIT, 0), start
        for who, queue in queues.items():
            for k, act in enumerate(queue):
                at, ms, shown = begins(who, k), lasts(who, act), shown_in(who, act)
                if who == VIEW:
                    self.look(act, at, ms)
                else:
                    self.act(by_id[who], act, at, ms, shown)
                acts.append({"who": who, "n": k, "at": round(at), "ms": round(ms), "cues": (shown and shown.timed or {}).get("cues", {})})
                over = max(over, at + ms)
                says.append([round(at), ("the view " if who == VIEW else f"{who} ") + ", ".join(self.told(act))])
                for spec, piece, comes in shown.pieces if shown and not shown.goes_on else ():
                    if comes < ms or ms >= shown.length and not (piece.goes_on and "ms" not in spec):
                        says.append([round(at + comes), f"{spec['shows']} on {who}"])
                        tail = max(tail, at + comes + spec.get("ms", 0 if piece.goes_on else piece.length))
        tail = max(tail, over)
        for spec in as_list(step.get(ADD) or []):
            if (name := named(spec["shows"])) in self.states and name not in self.stock:
                raise Wrong(f"{spec['shows']} is a state, and `{ADD}` takes one asset. An object in a state is one of the scene's `objects`")
            shown, at = self.shown(self.asset(name)), waits(spec.get("after", 0), start)
            if not spec.get("stay") and "ms" not in spec and (shown.length is None or shown.loop):
                raise Wrong(f"{spec['shows']} {'goes on and on' if shown.loop else 'is a still picture'}, so say for how many `ms`, or `stay: true`")
            if "to" in spec and "ms" not in spec and (shown.length is None or shown.loop):
                raise Wrong(f"{spec['shows']} goes to {spec['to']}, so say in how many `ms`")
            ms = spec.get("ms", shown.length)
            ends = None if spec.get("stay") else at + ms
            on.append({"spec": spec, "shown": shown, "at": at, "until": ends, "ms": ms})
            tail = max(tail, ends or at)
            says.append([round(at), f"{spec['shows']}" + (f" on {spec['follows']}" if "follows" in spec else "")])
        adds += on
        # What's added goes on by itself. When there's nothing else, the next step waits for it.
        return over if queues or WAIT in step else tail, tail, acts, on

    @staticmethod
    def told(act):
        if "play" in act:
            yield f"plays {act['play']}"
        if "at" in act or "to" in act:
            yield f"{'is at' if 'at' in act else 'goes to'} {','.join(map(str, act.get('at') or act['to']))}"
        if "flip" in act:
            yield "turns around" if act["flip"] else "turns back"
        if "turn" in act:
            yield f"{'turns' if 'ms' in act or 'play' in act else 'is turned'} to {act['turn']:g}°"
        for what, version in act.get("wears", {}).items():
            yield f"wears {what} {version}" if version else f"takes {what} off"

    def act(self, actor, act, at, ms, shown):
        if "flip" in act:
            actor.flips.append((at, act["flip"]))
        if "wears" in act:
            actor.wears.append((at, actor.now(actor.wears, at)[1] | act["wears"]))
        if shown:
            actor.plays.append((at, shown, "once"))
            if not act.get("stay"):
                actor.plays.append((at + ms, actor.plays[0][1], "idle"))
        if "at" in act:
            actor.points.append((at, *act["at"]))
        if "to" in act:
            actor.points += going(actor.now(actor.points, at)[1:], act["to"], at, ms, act.get("ease"))
        if "turn" in act:
            actor.turns.append((at, ms, value_at(actor.turns, at)[0], act["turn"], act.get("ease")))

    def look(self, act, at, ms):
        """Move the view."""
        since = value_at(self.views, at) if self.views else (0, 0)
        to = act.get("to") or act["at"]
        self.views.append((at, ms if "to" in act else 0, *since, *to, act.get("ease")))

    # ---------------------------------------------------------------- the other pieces of a state

    def pieces_of(self, actor, length):
        """Each time that one of them comes on, as if it were added then, and whether it goes behind the object."""
        for n, (begun, shown, how) in enumerate(actor.plays):
            ends = min((t for t in (length, *(e[0] for e in actor.plays[n + 1:n + 2])) if t is not None), default=None)
            if ends is not None and ends <= begun:
                continue
            for spec, piece, comes in shown.pieces:
                for time in self.times_of(shown, how, spec, piece, begun, comes, ends):
                    yield {"spec": spec, "shown": piece, **time}, spec.get("behind", False)

    @staticmethod
    def times_of(shown, how, spec, piece, begun, comes, ends):
        """When a piece is there, while the first one is from `begun` until it `ends`. With no end, that's over and over.

        When the first piece plays once, so do the others, also one that comes after it's over, unless it's cut short before that. When it goes on
        and on, one with an `after` or an `ms` comes in each of its rounds, and any other goes on and on by itself."""
        at, own = begun + comes, sum(ms for _, ms in piece.steps)
        total = sum(ms for _, ms in shown.steps)
        if not shown.goes_on and how == "once":
            ms = spec.get("ms", ends - at if piece.goes_on else piece.length)
            if ms > 0 and (at < ends or ends >= begun + shown.length):
                yield {"at": at, "until": at + ms, "ms": ms}
            return
        every = total + (0 if shown.loop else REST)
        if total and ("after" in spec or "ms" in spec):
            ms = spec.get("ms", every - comes if piece.goes_on else piece.length)
            if ms <= 0 or comes >= every:
                return
            if ends is None:  # one that's longer than a round is there more than once at a time
                rounds = math.ceil(ms / every)
                for n in range(rounds):
                    yield {"at": at + n * every, "until": None, "ms": ms, "steps": piece.filling(ms), "every": rounds * every, "hold": False}
            else:
                for n in range(math.ceil((ends - at) / every)):
                    since = at + n * every
                    yield {"at": since, "until": min(since + ms, ends) if piece.goes_on else since + ms, "ms": ms}
            return
        until = at + spec["ms"] if "ms" in spec else ends
        if until is None or until > at:
            yield {"at": at, "until": until, "ms": until and until - at, "every": own or None, "loop": True}

    # ---------------------------------------------------------------- tracks

    def tracks_of(self, actor, key, length):
        """One object's pictures: what it shows, what it wears, and the effects on its animations, in each stretch where none of that changes."""
        breaks = sorted({e[0] for what in (actor.plays, actor.flips, actor.wears) for e in what if length is None or e[0] < length})
        behind, body, front = [], [], []
        for start, until in zip(breaks, [*breaks[1:], length]):
            begun, shown, how = actor.now(actor.plays, start)
            if shown.sound:
                continue
            flip, wears = actor.now(actor.flips, start)[1], actor.now(actor.wears, start)[1]
            time = {"at": round(start), "until": until and round(until), "from": round(begun), "flip": flip}
            total = sum(ms for _, ms in shown.steps)
            rest = how == "idle" and not shown.loop and total
            steps = [*shown.steps[:-1], [shown.steps[-1][0], shown.steps[-1][1] + REST]] if rest else shown.steps
            every = (total + (REST if rest else 0)) if shown.steps and (how == "idle" or shown.loop) else None
            points = self.along(actor, shown, shown.corner, shown.picture["w"], flip, start, until)
            time |= self.taken(actor, shown, flip, start, until)
            body.append(shown.track(steps, owner=key, every=every, hold=True, points=points, **time, **({"state": shown.state} if shown.state else {})))
            for what, version in wears.items():
                if version and (over := self.worn(actor, shown, what, version, steps)):
                    x, y = shown.corner[0] + (shown.picture["w"] - over["w"]) // 2, shown.corner[1] + (shown.picture["h"] - over["h"]) // 2
                    body.append({**over, "owner": key, "every": every, "hold": True, **time,
                                 "points": self.along(actor, shown, (x, y), over["w"], flip, start, until)})
            for e in self.effects(shown):
                total = sum(ms for _, ms in e["steps"])
                corner = shown.corner[0] + e["corner"][0], shown.corner[1] + e["corner"][1]
                around = {"every": total} if e["loop"] else {"every": every} if every else {"every": None}
                more = {"from": round(begun + e["at"]), "at": max(round(start), round(begun + e["at"])), "flip": flip, "hold": False, **around}
                # One that ends by itself goes on when its animation is over, as it would in a game, unless it's turned around first.
                last = until if e["loop"] or every or until is None or until in [f[0] for f in actor.flips] else max(until, begun + e["at"] + total)
                more["until"] = last and round(min(last, length or last))
                if more["until"] is not None and more["until"] <= more["at"]:
                    continue
                (behind if e["behind"] else front).append({
                    **{k: e[k] for k in ("file", "stamp", "w", "h", "cols", "steps")}, "object": actor.object, "asset": shown.asset["id"], "owner": key, **more,
                    **self.taken(actor, shown, flip, more["at"], more["until"]),
                    "points": self.along(actor, shown, corner, e["w"], flip, more["at"], more["until"])})
        return [*behind, *body, *front]

    def along(self, actor, shown, corner, width, flip, start, until):
        """Where something of an object's is, as the object goes about."""
        x, y = mirrored(corner, width, shown.odd) if flip else corner
        first = actor.now(actor.points, start)
        later = [p for p in actor.points if p[0] > start and (until is None or p[0] < until)]
        return [[round(t), px + x, py + y] for t, px, py in [(start, *first[1:]), *later]]

    def worn(self, actor, shown, what, version, steps):
        """An overlay's sheet for the animation or the still picture that's shown, or None when it has none for it."""
        asset = self.stock.get(f"{actor.object}/{what}")
        if not asset:
            return self.fail(f"{actor.id} wears {what}, and there's no object:{actor.object}#{what}")
        if asset["kind"] not in ("overlay", None):
            return self.fail(f"{actor.id} can't wear {what}, which isn't an overlay. `assetcraft overlay` makes one")
        if asset.get("points"):
            return self.fail(f"{actor.id} can't wear {what}, which is a spot without art. Something that's added can follow it: `follows: {actor.id}.{what}`")
        mine = shown.asset["object"] == actor.object  # a state can start with another object's animation
        items = [i for i in asset["items"] if mine and i.get("on") == shown.asset["name"] and "picture" in i]
        drafts = [i for i in items if i["draft"]]
        item = next((i for i in (drafts if self.mode == "newest" and drafts else items) if self.mode == "newest" or not i["draft"]), None)
        if not item or not shown.item:
            return self.note(f"{self.name(asset)} isn't on {shown.asset['name']}, so it isn't shown with that")
        p = item["picture"]
        cells = [c for c, _ in steps]
        if shown.asset["kind"] == "animation" and len(set(cells)) != len({c for c, _ in p["steps"]}):
            return self.note(f"{self.name(asset)} was made for {shown.asset['name']} with other drawings, so it isn't shown with that. "
                             f"Run: assetcraft overlay {actor.object}")
        rows = -(-(max(cells, default=0) + 1) // p["cols"])
        if version * rows > p["rows"]:
            return self.fail(f"{actor.id} wears {what} {version}, and there are {p['rows'] // rows} versions of it")
        first = (version - 1) * rows * p["cols"]
        light = {"light": True} if asset.get("light") else {}
        return {"object": actor.object, "asset": asset["id"], **light, "file": item["file"], "stamp": item["stamp"], "w": p["w"], "h": p["h"],
                "cols": p["cols"], "steps": [[c + first, ms] for c, ms in steps or [[0, 1000]]]}

    def effects(self, shown):
        """Those that are on the animation itself."""
        asset = shown.asset
        if asset["kind"] != "animation" or not shown.item or not self.draws:
            return []
        if asset["id"] not in self.worn_on:
            name = f"{asset['object']}/{asset['name']}"
            folder = take_of(self.root, name) if shown.item["draft"] else home_of(self.root, asset["object"], "animation", asset["name"])
            found, why = or_why(lambda: [{**e, "steps": [[i, e["ms"]] for i in range(e["frames"])], "cols": min(e["frames"], 2048 // e["w"])}
                                         for e in effects_on(folder)]) if folder else ([], None)
            if why:
                self.note(f"the effects on {self.name(asset)} aren't shown: {why}")
            self.worn_on[asset["id"]] = found or []
        return self.worn_on[asset["id"]]

    def added(self, added, by_id, length):
        """Something that comes on for a while, at a place of its own or on an object, wherever that goes."""
        spec, shown = added["spec"], added["shown"]
        if shown.sound:
            return
        at, until = added["at"], min((t for t in (length, added["until"]) if t is not None), default=None)
        if until is not None and until <= at:
            return
        every = added.get("every") or (sum(ms for _, ms in shown.steps) if shown.loop else None)
        hold = added.get("hold", bool(spec.get("stay")) or shown.asset["type"] != "effect")
        time = {"steps": added.get("steps"), "owner": added.get("owner"), "from": round(at), "every": every, "hold": hold}
        if "actor" in added:  # a piece of one of its states
            actor, spot = added["actor"], spec.get("follows")
            time |= {"object": actor.object, "piece": spec["key"]}
        elif "part" in added:
            time["part"] = added["part"]
        if "follows" in spec and "actor" not in added:
            who, _, spot = spec["follows"].partition(".")
            actor = by_id[who]
        elif "actor" not in added:
            flip, (x, y) = spec.get("flip", False), spec.get("at") or shown.place(self.size)
            cx, cy = mirrored(shown.corner, shown.picture["w"], shown.odd) if flip else shown.corner
            way = [(at, x, y), *(going((x, y), spec["to"], at, added["ms"], spec.get("ease")) if "to" in spec else [])]
            points = [[round(t), px + cx, py + cy] for t, px, py in way]
            moves = [move for move in (self.own_move(shown, spec, points, flip), self.view_move(spec.get("scroll", 1))) if move]
            yield shown.track(**time, at=round(at), until=round(until), flip=flip, points=points, **({"moves": moves} if moves else {}))
            return
        changes = sorted({at, *(e[0] for what in (actor.plays, actor.flips) for e in what if until is not None and at < e[0] < until)})
        for start, end in zip(changes, [*changes[1:], until]):
            begun, body, how = actor.now(actor.plays, start)
            flip, around = actor.now(actor.flips, start)[1], {}
            if spot and end is None:  # as it stands, a spot goes the same way in every round
                total = sum(ms for _, ms in body.steps)
                around = {"round": total + (0 if body.loop else REST)} if total else {}
                spots = self.spots(actor, body, spot, 0, 0, around.get("round", 1), how)
            else:
                spots = self.spots(actor, body, spot, begun, start, end, how) if spot else [(start, *self.on_body(body, spec.get("at")))]
            spots = off(spots, spec)
            if not spots:
                continue
            points = []
            for (since, px, py), ends in zip(spots, [*(s[0] for s in spots[1:]), end]):
                corner = body.corner[0] + px + shown.corner[0], body.corner[1] + py + shown.corner[1]
                points += self.along(actor, body, corner, shown.picture["w"], flip, since, ends)
            around |= self.taken(actor, body, flip, start, end, self.own_move(shown, spec, points, flip != spec.get("flip", False), flip))
            yield shown.track(**time, at=round(start), until=end and round(end), flip=flip != spec.get("flip", False), points=points, **around)

    # ---------------------------------------------------------------- what sways, turns and scrolls

    def own_move(self, shown, spec, points, flip, mirrored=False):
        """What one piece of a state or something that's added does by itself, around its own pivot. It's `mirrored` when its object is."""
        x, y = shown.pivot[0] - shown.corner[0], shown.pivot[1] - shown.corner[1]
        x, turn = shown.picture["w"] - x if flip else x, -spec.get("turn", 0) if mirrored else spec.get("turn", 0)
        return moved(spec.get("sways"), [(0, 0, turn, turn, None)] if turn else [], [[t, px + x, py + y] for t, px, py in points], mirrored)

    def view_move(self, scroll):
        """How far the view has something moved that goes along with so much of it."""
        return {"view": [[round(at), ms, *(0 - v * scroll for v in where), ease] for at, ms, *where, ease in self.views]} if scroll and self.views else {}

    def taken(self, actor, shown, flip, start, until, own=None):
        """What an object does with all that goes along with it: how its state sways and is turned, how the script turns it, and how it scrolls."""
        side = -1 if flip else 1
        turns = actor.turns if len(actor.turns) > 1 or actor.turns[0][2] or shown.turn else []
        turns = [(at, ms, a + side * shown.turn, b + side * shown.turn, ease) for at, ms, a, b, ease in turns]
        whole = moved(shown.sways, turns, self.along(actor, shown, shown.pivot, 0, flip, start, until), flip) | self.view_move(actor.scroll)
        moves = [move for move in (own, whole) if move]
        return ({"moves": moves} if moves else {}) | ({"repeats": [shown.own[2], self.size[0]]} if actor.repeats else {})

    @staticmethod
    def on_body(body, at):
        """A place in its own frame. Without one, it's where the object stands."""
        if not at and body.origin:
            return body.origin
        x, y, w, h = body.own
        return (x + at[0], y + at[1]) if at else (x + w // 2, y + h)

    def spots(self, actor, body, spot, begun, start, end, how):
        """Where a spot on the body is from each moment on, or nothing when that isn't known for what it's doing."""
        asset = self.stock.get(f"{body.asset['object']}/{spot}", {})
        points = asset.get("points") or {}
        if asset and not asset["items"] and not points:
            self.note(f"{self.name(asset)} {NOTHING}, so nothing that follows it is shown")
            return []
        if not points:
            self.fail(f"nothing can follow {actor.id}.{spot}: that isn't a spot. `assetcraft overlay {actor.object}/{spot} --point x,y` makes one")
            return []
        self.followed.add(asset["id"])
        found = ((points.get("draft") if self.mode == "newest" else None) or points.get("published") or {}).get(body.asset["name"])
        if found and body.item and not body.steps:  # a still picture
            return [(start, found[0]["x"], found[0]["y"])]
        if not found or not body.steps:
            self.note(f"where {actor.id}.{spot} is during {body.asset['name']} isn't known, so nothing is shown there then")
            return []
        out, t, total = [], begun, sum(ms for _, ms in body.steps)
        again = body.loop or how == "idle"
        while t < end:
            for n, (cell, ms) in enumerate(body.steps):
                last = n == len(body.steps) - 1
                lasts = ms if again or not last else end - t
                if t + lasts > start and t < end:
                    out.append((max(t, start), found[cell]["x"], found[cell]["y"]))
                t += lasts
            if how == "idle" and not body.loop:
                t += REST
            if not again or not total:
                break
        return out

    # ---------------------------------------------------------------- sounds

    def ambience(self, actor, length):
        """A sound that's one of the scene's objects is there all the time."""
        shown = actor.plays[0][1]
        return shown.item and shown.sound and {**shown.heard(), "at": 0, "until": length, "loop": True, "volume": actor.volume}

    def heard(self, added, length):
        spec, shown = added["spec"], added["shown"]
        if not shown.sound or not shown.item:
            return None
        until = min(length, added["until"] or length)
        if until <= added["at"]:
            return None
        loop = added.get("loop") or bool(spec.get("stay") or spec.get("ms", 0) > shown.length)
        return {**shown.heard(), "at": round(added["at"]), "until": round(until), "loop": loop, "volume": spec.get("volume", 1)}
