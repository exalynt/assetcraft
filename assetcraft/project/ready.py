"""Publishes all that's ready of an object or a state at once: what there's one draft of. Where there are more, it's for the user to pick one."""
import sys
from types import SimpleNamespace

from ..game.publish import publish
from ..scenes.script import named
from ..scenes.states import all_states, states_of
from ..shared.files import KINDS, repo
from .assets import all_of, versions

BY_NAME = ("animation", "overlay", "sequence")  # there's only one draft of each, and they're published by their name
ORDER = [k for k in KINDS if k not in BY_NAME] + list(BY_NAME)  # an animation before the overlays on it, and before what plays it


def what_is_ready(root, what):
    """The assets of it that have drafts: those with one, each with how it's published, and those to choose a version of."""
    docs, objects = all_of(root)
    name = what.removeprefix("object:").replace("#", "/")
    states = all_states(docs)
    if "/" in name:
        if name not in states or states[name].wrong:
            sys.exit(f"There's no state {name}, or it isn't right in its doc. One asset is published without --ready.")
        wanted = {named(p["shows"]) for p in states[name].pieces}
        left = []
    else:
        o = next((o for o in objects if o.id == name), None) or sys.exit(f"There's no object:{name}. There is: {', '.join(o.id for o in objects) or 'none'}.")
        mine = {named(p["shows"]) for s in (states_of(o.doc) if o.doc else []) if not s.wrong for p in s.pieces}
        # What nobody has written down can be only what another was drawn from.
        wanted = {x.name for x in o.assets if x.entry or x.name in mine and x.object == o.id}
        left = [x for x in o.assets if x.drafts and x.name not in wanted]
    ready, choose = [], []
    for x in sorted((x for o in objects for x in o.assets if x.name in wanted and x.drafts), key=lambda x: ORDER.index(x.kind)):
        found = versions(root, x)
        if x.kind in BY_NAME:
            ready.append((x, x.name))
        elif len(found) == 1:
            ready.append((x, str(found[0].relative_to(root))))
        elif found:
            choose.append((x, len(found)))
    return ready, choose, left


def publish_ready(a):
    root = repo()
    ready, choose, left = what_is_ready(root, a.what)
    failed = []
    for x, what in ready:
        print(f"{x.name}:")
        try:
            publish(root, SimpleNamespace(what=what, to=None, no_export=a.no_export, name=None, kind=x.kind, size=None, big=a.big))
        except SystemExit as e:  # the others don't have to wait for it
            print(e.code)
            failed.append(x.name)
    if choose:
        print("still to choose from:", ", ".join(f"{x.name}, {n} versions" for x, n in choose))
    if left:
        print("not in its doc, so left as they are:", ", ".join(x.name for x in left))
    if failed:
        sys.exit(f"Not published, for what's said above: {', '.join(failed)}")
    if not ready:
        print("There's nothing to publish without choosing first." if choose else "There are no drafts of it to publish.")
