"""Finds a scene or an object's state by its name, and works it out for a command, without reading what other objects the game has."""
import sys

from ..canvas.game import assets_in
from ..project.assets import all_of
from .script import ASSET, named, objects_in
from .states import State, all_states, states_of
from .timeline import alone, played


def the_scene(docs, id):
    id = id.removeprefix("scene:")
    return docs.all.get(f"scene:{id}") or sys.exit(f"There's no scene:{id}. There is: {', '.join(d.ref for d in docs.of('scene')) or 'none'}.")


def is_state(text):
    """Whether it's how a state is named, object:toad#croaking or toad/croaking, and not a scene."""
    return text.startswith("object:") or "/" in text


def the_state(docs, text):
    """One by its name. With only its object's, that's its first."""
    name, states = named(text) if ASSET.fullmatch(text) else text, all_states(docs)
    if name in states:
        return states[name]
    doc = docs.object(name.partition("/")[0])
    there = [s.ref for s in states_of(doc)] if doc else [s.ref for name, s in states.items() if "/" in name]
    sys.exit(f"There's no state {text}. There is: {', '.join(there) or 'none'}.")


def worked_out(root, what, mode="newest", draws=True):
    """All of a scene or a state. Without `draws`, it only says what happens when, and nothing is drawn for it."""
    return all_worked_out(root, *all_of(root), [what], mode, draws)[0]


def all_worked_out(root, docs, objects, those, mode="newest", draws=False):
    """The same for several, reading what they show only once."""
    states = all_states(docs)
    uses = set().union(*(uses_of(one, states) for one in those))
    stock = assets_in(root, objects, docs, uses)
    return [(alone if isinstance(one, State) else played)(root, one, stock, states, mode, draws=draws) for one in those]


def uses_of(one, states):
    return one.uses if isinstance(one, State) else objects_in(one, states)
