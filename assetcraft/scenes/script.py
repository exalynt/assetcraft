"""What a scene's doc can say, and whether what it says has the right shape. What comes of it is in timeline.py."""
import re

from ..shared.docs import ID

ASSET = re.compile(r"object:([a-z0-9-]+)#([a-z0-9-]+)")
CUE = re.compile(r"([a-z0-9-]+)\.([a-z0-9-]+)")
LARGEST = 1920  # pixels of the game's own, across or down
LONGEST = 120_000  # ms that one thing in a script can take
ADD, WAIT = "add", "wait"  # what a step has beside the objects in it

PLACED = {"shows", "id", "at", "flip", "wears", "size", "volume"}
DOES = {"play", "to", "at", "ms", "after", "flip", "wears", "stay"}
ADDED = {"shows", "at", "to", "follows", "behind", "ms", "after", "flip", "stay", "volume"}


def id_of(placed):
    """What the script calls it: an ID of its own, or its object's."""
    return placed.get("id") or ASSET.fullmatch(placed["shows"])[1]


def as_list(value):
    return value if isinstance(value, list) else [value]


def objects_in(doc):
    """The objects it shows anything of, also while what's written of it isn't right yet."""
    objects, script = doc.data.get("objects"), doc.data.get("script")
    shows = [p.get("shows") for p in (objects if isinstance(objects, list) else []) if isinstance(p, dict)]
    for step in script if isinstance(script, list) else []:
        shows += [a.get("shows") for a in as_list(step.get("add") or []) if isinstance(a, dict)] if isinstance(step, dict) else []
    return {m[1] for s in shows if isinstance(s, str) and (m := ASSET.fullmatch(s))}


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def pair(value):
    return isinstance(value, list) and len(value) == 2 and all(map(whole, value))


def versions(value):
    return isinstance(value, dict) and all(isinstance(k, str) and whole(v) and v >= 0 for k, v in value.items())


# Each setting: whether a value is one, and what to say when it isn't.
KINDS = {
    "shows": (lambda v: isinstance(v, str) and ASSET.fullmatch(v), "is an asset, such as object:toad#idle"),
    "id": (lambda v: isinstance(v, str) and ID.fullmatch(v) and v not in (ADD, WAIT), f"is lowercase words joined by hyphens, and not {ADD} or {WAIT}"),
    "play": (lambda v: isinstance(v, str) and ID.fullmatch(v), "is the ID of another of its object's assets, such as walk"),
    "at": (pair, "is a place, such as [140, 226]"),
    "to": (pair, "is a place, such as [140, 226]"),
    "size": (lambda v: pair(v) and all(0 < n <= LARGEST for n in v), f"is how wide and how high, such as [427, 240], and at most {LARGEST}"),
    "flip": (lambda v: isinstance(v, bool), "is true or false"),
    "stay": (lambda v: isinstance(v, bool), "is true or false"),
    "repeat": (lambda v: isinstance(v, bool), "is true or false"),
    "ms": (lambda v: number(v) and 0 < v <= LONGEST, f"is how many milliseconds, up to {LONGEST}"),
    "wait": (lambda v: number(v) and 0 < v <= LONGEST, f"is how many milliseconds, up to {LONGEST}"),
    "after": (lambda v: number(v) and 0 <= v <= LONGEST or isinstance(v, str) and CUE.fullmatch(v),
              "is milliseconds, or an object's cue, such as toad.hit"),
    "wears": (versions, "has an overlay's ID and which version of it, from 1, or 0 for none, such as {damage: 2}"),
    "follows": (lambda v: isinstance(v, str) and (ID.fullmatch(v) or CUE.fullmatch(v)),
                "is an object in the scene, or a spot on it, such as toad or toad.belly"),
    "behind": (lambda v: isinstance(v, str) and ID.fullmatch(v), "is the object in the scene that it goes behind, such as toad"),
    "volume": (lambda v: number(v) and 0 <= v <= 1, "is from 0 to 1"),
}


def settings(where, given, known):
    """What's wrong with one thing's settings."""
    if not isinstance(given, dict):
        yield f"{where} has to be settings, such as {{{sorted(known)[0]}: ...}}"
        return
    if odd := [str(k) for k in given if k not in known]:
        yield f"{where} has {', '.join(odd)}, which isn't one of {', '.join(sorted(known))}"
    for key, value in given.items():
        if key in known and not KINDS[key][0](value):
            yield f"{where}: `{key}` {KINDS[key][1]}, and it has {value!r}"


def wrong_in(data):
    """What's wrong in a scene's doc, as far as that can be told without the assets."""
    if "size" not in data or not KINDS["size"][0](data["size"]):
        yield f"it needs a `size`, which {KINDS['size'][1]}"
    if "repeat" in data and not KINDS["repeat"][0](data["repeat"]):
        yield f"`repeat` {KINDS['repeat'][1]}"
    objects, ids = data.get("objects"), set()
    if not isinstance(objects, list) or not objects:
        yield "it needs `objects`: a list of what's in it, from back to front, such as {shows: object:toad#idle, at: [140, 226]}"
        return
    for n, placed in enumerate(objects, 1):
        where = f"object {n}"
        bad = list(settings(where, placed, PLACED))
        if isinstance(placed, dict) and "shows" not in placed:
            bad.append(f"{where} needs `shows`: the asset it starts with, such as object:toad#idle")
        yield from bad
        if not bad:
            ids.add(id_of(placed))
    steps = data.get("script")
    if steps is not None and not isinstance(steps, list):
        yield "`script` is a list of steps, one after the other"
    for n, step in enumerate(steps if isinstance(steps, list) else [], 1):
        yield from wrong_step(f"step {n}", step, ids)


def wrong_step(where, step, ids):
    if not isinstance(step, dict) or not step:
        yield f"{where} has to say what each object does, such as {{toad: {{play: hop}}}}, or {{wait: 500}}"
        return
    for who, does in step.items():
        if who == WAIT:
            yield from settings(where, {WAIT: does}, {WAIT})
        elif who == ADD:
            for added in as_list(does):
                yield from settings(f"{where}, what's added", added, ADDED)
                if isinstance(added, dict) and "shows" not in added:
                    yield f"{where}: what's added needs `shows`, such as object:toad#splash"
                if isinstance(added, dict) and "to" in added and ("follows" in added or "at" not in added):
                    yield f"{where}: what's added goes from `at` to `to`, and not along with an object"
                for key in ("follows", "behind"):
                    if isinstance(added, dict) and isinstance(added.get(key), str) and added[key].partition(".")[0] not in ids:
                        yield f"{where}: `{key}` names {added[key]}, and the scene has {', '.join(sorted(ids)) or 'nothing'}"
        elif who not in ids:
            yield f"{where} names {who}, and the scene has {', '.join(sorted(ids)) or 'nothing'}"
        else:
            for act in as_list(does):
                yield from settings(f"{where}, {who}", act, DOES)
                if isinstance(act, dict) and not set(act) & {"play", "to", "at", "flip", "wears"}:
                    yield f"{where}, {who}: it has to do something: play, to, at, flip or wears"
                if isinstance(act, dict) and "to" in act and "at" in act:
                    yield f"{where}, {who}: `at` puts it somewhere at once, and `to` takes it there over time. Give it one"
