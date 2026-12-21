"""Writes where and when the pieces of an object's state come on in its doc, and leaves the rest of the file as it is. The canvas runs it for each change."""
import re
import sys

import yaml

from ..canvas.game import assets_in
from ..project.assets import all_of
from ..shared.docs import entry_of, value_of, with_field, write
from ..shared.files import repo
from .scene import the_state
from .script import named
from .states import TUNED, all_states, piece_of
from .timeline import alone

SETTING = re.compile(r"([a-z0-9-]+(?::\d+)?)\.([a-z]+)(?:\.([a-z0-9-]+))?=(.*)")
PLACE = lambda v: [int(n) for n in v.split(",")]  # noqa: E731
READS = {"at": PLACE, "offset": PLACE, "volume": float, "behind": lambda v: {"true": True, "false": None}[v],
         "after": lambda v: int(v) if v.isdigit() else v}


def read_settings(texts):
    """What's to change of each piece: `spark.at=96,93`, and `kick.cues.hit=9` for a cue. With nothing after the =, a setting is taken out."""
    over = {}
    for text in texts:
        m = SETTING.fullmatch(text)
        if not m or m[2] not in TUNED or bool(m[3]) != (m[2] == "cues"):
            sys.exit(f"{text} isn't <piece>.<setting>=<value>, such as spark.at=96,93, spark.after='kick.hit - 40', step.volume=0.5, spark.behind=true "
                     "or kick.cues.hit=9.")
        try:
            piece = over.setdefault(m[1], {})
            if m[3]:
                piece.setdefault("cues", {})[m[3]] = int(m[4])
            else:
                piece[m[2]] = READS[m[2]](m[4]) if m[4] else None
        except (ValueError, KeyError):
            sys.exit(f"{text}: {m[4] or 'nothing'} can't be its {m[2]}.")
    return over


def written(value):
    """A value as it's written in a doc."""
    if value is None:
        return None
    return f"[{value[0]}, {value[1]}]" if isinstance(value, list) else str(value).lower() if isinstance(value, bool) else f"{value:g}" \
        if isinstance(value, float) else str(value)


def tune(a):
    root, over = repo(), read_settings(a.settings)
    docs, objects = all_of(root)
    state = the_state(docs, a.state)
    if state.wrong:
        sys.exit(f"{state.ref} has to be right first: {state.wrong[0]}")
    states = all_states(docs)
    stock = assets_in(root, objects, docs, state.uses)
    if wrong := alone(root, state, stock, states, draws=False, over=over)["wrong"]:
        sys.exit(f"{wrong[0]}\nNothing was written.")
    cues = {}  # they're in the entry of the asset whose they are, which can be another object's
    for key, what in over.items():
        name = named(state.pieces[piece_of(state, key)]["shows"])
        if what.get("cues"):
            object, id = name.split("/")
            if not entry_of(docs.object(object), id):
                sys.exit(f"object:{object}#{id} isn't in its object's doc, so there's no place for its cues. Put it there first.\nNothing was written.")
            cues.setdefault(object, {}).setdefault(id, {}).update(what["cues"])
    places = {piece_of(state, key): {k: v for k, v in what.items() if k != "cues"} for key, what in over.items()}
    done = write_pieces(docs.object(state.object), state.id, {n: what for n, what in places.items() if what})
    done = all([done, *(write_cues(docs.object(object), id, new) for object, entries in cues.items() for id, new in entries.items())])
    if not done:
        sys.exit(1)  # it said what to write by hand
    print(f"{docs.object(state.object).path.relative_to(root)}: {state.id} has", ", ".join(a.settings))


def item_with(node, key, id):
    """The one with this ID in a list of the frontmatter."""
    return next(e for e in value_of(node, key)[1].value if (own := value_of(e, "id")) and own[1].value == id)


def one_by_one(text, changes):
    """Make each change where it is by then, since the one before it can have moved it."""
    for find, key, value in changes:
        text = with_field(text, find(yaml.compose(text)), key, written(value))
    return text


def write_pieces(doc, id, places):
    if not places:
        return True

    def piece(n):
        return lambda node: value_of(item_with(node, "states", id), "pieces")[1].value[n]

    def same(data):
        pieces = next(s for s in data["states"] if s["id"] == id)["pieces"]
        for n, what in places.items():
            for key, value in what.items():
                pieces[n].pop(key, None)
                pieces[n].update({} if value is None else {key: value})
    # The last goes in first, right after the asset, so that they stand in the order they're given.
    changes = [(piece(n), key, value) for n, what in places.items() for key, value in reversed(what.items())]
    return write(doc, lambda text, _: one_by_one(text, changes), same)


def write_cues(doc, id, new):
    def entry(node):
        return item_with(node, "assets", id)

    def change(text, node):
        if value_of(entry(node), "cues"):
            return one_by_one(text, [(lambda node: value_of(entry(node), "cues")[1], cue, n) for cue, n in new.items()])
        return with_field(text, entry(node), "cues", "{" + ", ".join(f"{cue}: {n}" for cue, n in new.items()) + "}")

    def same(data):
        its = next(e for e in data["assets"] if e["id"] == id)
        its["cues"] = {**(its.get("cues") or {}), **new}
    return write(doc, change, same)
