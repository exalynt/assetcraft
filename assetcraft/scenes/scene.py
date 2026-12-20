"""Finds a scene by its name, and works it out for a command, without reading what other objects the game has."""
import sys

from ..canvas.game import assets_in
from ..project.assets import all_of
from .script import ASSET, as_list
from .timeline import played


def the_scene(docs, id):
    id = id.removeprefix("scene:")
    return docs.all.get(f"scene:{id}") or sys.exit(f"There's no scene:{id}. There is: {', '.join(d.ref for d in docs.of('scene')) or 'none'}.")


def objects_in(doc):
    """The objects it shows anything of, also while what's written of it isn't right yet."""
    objects, script = doc.data.get("objects"), doc.data.get("script")
    shows = [p.get("shows") for p in (objects if isinstance(objects, list) else []) if isinstance(p, dict)]
    for step in script if isinstance(script, list) else []:
        shows += [a.get("shows") for a in as_list(step.get("add") or []) if isinstance(a, dict)] if isinstance(step, dict) else []
    return {m[1] for s in shows if isinstance(s, str) and (m := ASSET.fullmatch(s))}


def worked_out(root, doc, mode="newest", draws=True):
    """All of it. Without `draws`, it only says what happens when, and nothing is drawn for it."""
    docs, objects = all_of(root)
    return played(root, doc, assets_in(root, objects, docs, objects_in(doc)), mode, draws=draws)
