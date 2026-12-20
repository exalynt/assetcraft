"""Finds a scene by its name, and works it out for a command, without reading what other objects the game has."""
import sys

from ..canvas.game import assets_in
from ..project.assets import all_of
from .script import objects_in
from .timeline import played


def the_scene(docs, id):
    id = id.removeprefix("scene:")
    return docs.all.get(f"scene:{id}") or sys.exit(f"There's no scene:{id}. There is: {', '.join(d.ref for d in docs.of('scene')) or 'none'}.")


def worked_out(root, doc, mode="newest", draws=True):
    """All of it. Without `draws`, it only says what happens when, and nothing is drawn for it."""
    docs, objects = all_of(root)
    return played(root, doc, assets_in(root, objects, docs, objects_in(doc)), mode, draws=draws)
