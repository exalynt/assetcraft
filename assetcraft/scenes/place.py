"""Writes where a scene's objects start in its doc, and leaves the rest of the file as it is. It's what the canvas runs when one is moved."""
import re
import sys

from ..shared.docs import read, value_of, with_field, write
from ..shared.files import repo
from .scene import the_scene
from .script import LARGEST, wrong_in
from .timeline import keys_of

PLACE = re.compile(r"([a-z0-9-]+(?::\d+)?)=(-?\d+),(-?\d+)")


def place(a):
    root = repo()
    doc = the_scene(read(root), a.scene)
    if wrong := list(wrong_in(doc.data)):
        sys.exit("\n".join([f"{doc.ref} has to be right first:", *(f"  {w}" for w in wrong)]))
    keys, to = keys_of(doc.data), {}
    for text in a.places:
        m = PLACE.fullmatch(text) or sys.exit(f"{text} isn't <object>=<x>,<y>, such as toad=140,226.")
        if m[1] not in keys:
            sys.exit(f"{doc.ref} has no {m[1]}. It has {', '.join(keys)}.")
        to[keys.index(m[1])] = at = [int(m[2]), int(m[3])]
        if max(map(abs, at)) > LARGEST:
            sys.exit(f"{text} is far outside of any scene.")

    def change(text, node):
        items = value_of(node, "objects")[1].value
        for n in sorted(to, reverse=True):  # from the end, so that the places before it stay where they were
            text = placed(text, items[n], to[n])
        return text

    def same(data):
        for n, at in to.items():
            data["objects"][n]["at"] = at
    if not write(doc, change, same):
        sys.exit(1)  # it said what to write by hand
    print(f"{doc.path.relative_to(root)}:", ", ".join(f"{keys[n]} at {x},{y}" for n, (x, y) in to.items()))


# docqet:implements capability:stage-scene rule:doc-change-keeps-the-rest
def placed(text, item, at):
    """One object's settings with another `at`, in the way they're written."""
    return with_field(text, item, "at", f"[{at[0]}, {at[1]}]")
