"""An object's states, which are the ways its assets are put together: what a doc can say of one, and whether that has the right shape.
What comes of it is in timeline.py.

The first piece leads. It's where the object is, and says how long the state lasts and whether it goes on and on. The others go along with it.
"""
import copy
from dataclasses import dataclass

from ..canvas.shown import cue_at
from ..shared.docs import ID
from .script import ASSET, KINDS, LONGEST, named, number, objects_shown, settings

STATE = {"id", "description", "pieces"}
LEADS = {"shows", "size", "turn", "sways"}  # what it says of the first is true of all that goes along with it
PIECE = {"shows", "at", "follows", "offset", "behind", "after", "ms", "flip", "turn", "sways", "volume", "size"}
SWAYS = {"by": KINDS["at"][0], "turn": KINDS["turn"][0], "ms": KINDS["ms"][0], "after": lambda v: number(v) and 0 <= v <= LONGEST}
# What can be changed of a piece without rewriting its state. The cues are its asset's.
TUNED = ("at", "follows", "offset", "after", "ms", "volume", "flip", "turn", "sways", "behind", "cues")


def swaying(value):
    return isinstance(value, dict) and all(k in SWAYS and SWAYS[k](v) for k, v in value.items()) and "ms" in value and bool({"by", "turn"} & set(value))


OWN = {**KINDS,  # those that say something else here than in a scene
       "follows": (lambda v: isinstance(v, str) and ID.fullmatch(v), "is a spot on the first piece, such as belly"),
       "offset": (KINDS["at"][0], "is how far to the right of that spot and how far down, such as [4, -2]"),
       "behind": (lambda v: isinstance(v, bool), "is true or false"),
       "sways": (swaying, "is how far it goes to and fro, and in how many ms: {by: [0, 2], ms: 2600} for 2 pixels up and down, {turn: 4, ms: 2600} for "
                          "4 degrees to each side, or both, and `after` to start later than others")}


@dataclass
class State:
    object: str
    id: str
    description: str
    pieces: list
    wrong: list

    @property
    def name(self):
        return f"{self.object}/{self.id}"

    @property
    def ref(self):
        return f"object:{self.object}#{self.id}"

    @property
    def uses(self):
        """The objects that its pieces are of."""
        return {self.object} | objects_shown(self.pieces)

    @property
    def assets(self):
        """The names of those it needs, when nothing's wrong in it: what its pieces are, and the spots on the first that they follow."""
        lead = named(self.pieces[0]["shows"]).partition("/")[0]
        return {named(p["shows"]) for p in self.pieces} | {f"{lead}/{p['follows']}" for p in self.pieces if "follows" in p}


def states_of(doc):
    """An object's, in the order its doc has them. The first is how it is when nothing else is said."""
    listed = doc.data.get("states")
    return [State(doc.id, s["id"], str(s.get("description") or ""), s.get("pieces"), list(wrong_state(s)))
            for s in (listed if isinstance(listed, list) else []) if isinstance(s, dict) and isinstance(s.get("id"), str)]


def all_states(docs):
    """Those of every object, by their name, such as toad/croaking, and the first of each by its object's ID too."""
    found = {}
    for doc in docs.of("object"):
        for state in states_of(doc):
            found.setdefault(doc.id, state)
            found.setdefault(state.name, state)
    return found


def keys_of_pieces(pieces):
    """What each piece is called when it's changed: its asset's ID, with a number from the second on that has it, such as step-sound:2."""
    ids = [ASSET.fullmatch(p["shows"])[2] for p in pieces]
    return [f"{id}:{n + 1}" if (n := ids[:i].count(id)) else id for i, id in enumerate(ids)]


def piece_of(state, key):
    keys = keys_of_pieces(state.pieces)
    if key not in keys:
        raise ValueError(f"{state.ref} has no piece {key}. It has {', '.join(keys)}")
    return keys.index(key)


def tuned(state, over):
    """The same state with other settings for some of its pieces. One that's None is taken out."""
    pieces = copy.deepcopy(state.pieces)
    for key, what in over.items():
        piece = pieces[piece_of(state, key)]
        for field, value in what.items():
            if field not in TUNED:
                raise ValueError(f"{field} isn't one of {', '.join(TUNED)}")
            if field == "sways" and value is not None:
                value = {k: v for k, v in (piece.get(field, {}) | value).items() if v is not None} or None
            if field != "cues":
                piece.pop(field, None)
                piece.update({} if value is None else {field: value})
    wrong = list(wrong_state({"id": state.id, "pieces": pieces}))
    if wrong:
        raise ValueError(wrong[0])
    return State(state.object, state.id, state.description, pieces, [])


def with_cues(state, stock, over):
    """Every asset, with the cues that are tried in place of its doc's. A cue is the number of a frame, as in the doc."""
    new = {}
    for key, what in over.items():
        cues = what.get("cues", {})
        if not isinstance(cues, dict) or not all(isinstance(c, str) and ID.fullmatch(c) and type(n) is int and n >= 0 for c, n in cues.items()):
            raise ValueError("`cues` has a name for each moment, and the number of the frame it comes with, such as {hit: 13}")
        new.setdefault(named(state.pieces[piece_of(state, key)]["shows"]), {}).update(cues)

    def tried(asset):
        cues = new.get(f"{asset['object']}/{asset['name']}")
        return {**asset, "items": [{**i, "cues": i.get("cues", {}) | {c: cue_at(i, n) for c, n in cues.items()}} for i in asset["items"]]} if cues else asset
    return [tried(a) for a in stock]


def wrong_state(state):
    """What's wrong in one, as far as that can be told without the assets."""
    if odd := [str(k) for k in state if k not in STATE]:
        yield f"it has {', '.join(odd)}, which isn't one of {', '.join(sorted(STATE))}"
    pieces = state.get("pieces")
    if not isinstance(pieces, list) or not pieces:
        yield "it needs `pieces`: a list of the assets it's put together from, such as {shows: object:toad#idle}, with the one that leads first"
        return
    for n, piece in enumerate(pieces, 1):
        where = f"piece {n}"
        if n == 1 and isinstance(piece, dict) and (odd := sorted(set(piece) & PIECE - LEADS)):
            yield f"{where} has {', '.join(odd)}, and the first piece is what the others go by, so it only takes {', '.join(sorted(LEADS))}"
            continue
        yield from settings(where, piece, PIECE, OWN)
        if isinstance(piece, dict):
            shows = piece.get("shows")
            if "shows" not in piece:
                yield f"{where} needs `shows`: an asset, such as object:toad#croak"
            elif isinstance(shows, str) and not (ASSET.fullmatch(shows) or [None] * 3)[2]:
                yield f"{where} shows {shows}, and a piece is one asset, such as object:toad#croak"
            if "at" in piece and "follows" in piece:
                yield f"{where}: `at` is a place on the first piece, and `follows` a spot that moves. Give it one"
            if "offset" in piece and "follows" not in piece:
                yield f"{where}: `offset` is how far it is from the spot it `follows`, and it follows none. Give it an `at`"


# docqet:implements capability:put-together-state
def wrong_states(doc):
    """What's wrong in the shape of an object's states."""
    listed, seen = doc.data.get("states"), set()
    if listed is not None and not isinstance(listed, list):
        yield "`states` is a list"
    for n, s in enumerate(listed if isinstance(listed, list) else [], 1):
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not ID.fullmatch(s["id"]):
            yield f"state {n} needs an `id`: lowercase words joined by hyphens, such as croaking"
            continue
        yield from (f"state {s['id']}: {w}" for w in wrong_state(s))
        if s["id"] in seen:
            yield f"state {s['id']} is in it twice"
        if s["id"] in [e["id"] for e in doc.assets]:
            yield f"state {s['id']} has the ID of one of its assets, so a scene couldn't tell them apart. Call the state something else, such as {s['id']}ing"
        seen.add(s["id"])
