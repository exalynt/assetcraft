"""What's between how things are now and a finished set: of the whole project, an object, a state or a scene.

It only reads. All of it is worked out from the docs and the files each time, so nothing has to be kept up to date, and it says how each thing is done."""
import contextlib
import io
import json
import sys

from ..animation import overlays
from ..animation.overlay import moves_of
from ..game.export import exports_of
from ..scenes.scene import the_scene
from ..scenes.script import shown_in
from ..scenes.states import all_states, states_of
from ..shared.destinations import destinations
from ..shared.files import kept_here, repo
from ..shared.kept import home_of
from .assets import all_of, versions
from .manifest import checked
from .ready import BY_NAME, wanted_of
from .validate import wrong_said

HOW = {"missing": "published, and not where the project loads it from yet", "older": "published, and the project still has the one from before",
       "changed": "changed in the project since it was copied there, so it stays as it is"}


# docqet:implements capability:see-what-is-left
def left(a):
    root = repo()
    docs, objects = all_of(root)
    what = "project" if a.what in (None, "project") else a.what if a.what.startswith("scene:") else "object:" + a.what.removeprefix("object:").replace("/", "#")
    found = left_of(root, docs, objects, what)
    if a.json:
        return print(json.dumps({"of": what, "done": not any(found.values()), **found}, indent=1))
    lines = list(told(what, found))
    whole = docs.project.name if docs.project else root.name
    print("\n".join(lines) if lines else f"Nothing is left to do for {whole if what == 'project' else what}: all of it is published" +
          (", and the project has it." if exported(root, docs, objects) else "."))


def exported(root, docs, objects):
    return any(exports_of(root, docs, x.published, d)["to"] for o in objects for x in o.assets if x.published for d in destinations(docs))


def left_of(root, docs, objects, what):
    """Each kind of thing that's left, with nothing in those that are done."""
    states = all_states(docs)
    wanted, loose, those, files = scope(root, docs, objects, states, what)
    assets = [x for o in objects for x in o.assets if x.name in wanted]
    nothing = [{"name": x.name, "type": x.type, "description": str((x.entry or {}).get("description", ""))} for x in assets if not x.kind]
    pick, ready = [], []
    for x in (x for x in assets if x.drafts):
        found = [str(p.relative_to(root)) for p in versions(root, x)]
        if x.kind in BY_NAME or len(found) == 1:
            ready.append({"name": x.name, "newer": bool(x.published)})
        elif found:
            pick.append({"name": x.name, "versions": found, "newer": bool(x.published)})
    out = {"wrong": wrong(root, docs, objects, files), "nothing": nothing, "pick": pick, "outdated": outdated(root, objects, wanted), "ready": ready}
    out["loose"] = [x.name for x in loose]
    local, *others = destinations(docs)
    out["copies"] = [{"name": x.name, "file": f"{dest.id}: {file}" if dest.bucket else file, "how": how} for dest in (local, *others)
                     for x in assets if x.published for file, how in exports_of(root, docs, x.published, dest)["to"].items() if how != "same"]
    stale, late = checked(root, docs, objects)
    out["states"] = [{"name": name, "why": why} for name, (why, _) in late.items() if name in those]
    out["manifest"] = str(stale[0][0].relative_to(root)) if stale and what == "project" else None
    return out


# docqet:gap gap:no-left-for-a-group
def scope(root, docs, objects, states, what):
    """What it's about: the names of its assets, the drafts that no doc has, the names of its states, and the docs that say so. `files` is None for all."""
    if what == "project":
        loose = [x for o in objects if o.doc for x in o.assets if x.drafts and not x.entry]
        return {x.name for o in objects for x in o.assets if x.entry or not o.doc}, loose, set(states), None
    if what.startswith("scene:"):
        scene = the_scene(docs, what)
        shown = shown_in(scene)
        those = {name for name in shown if name in states}
        try:
            wanted = wanted_of(root, docs, objects, what)[0]
        except SystemExit:  # it can't be played, which is among what's wrong, and its doc still says most of what's in it
            wanted = {name for one in shown for name in (states[one].assets if one in states else {one})}
        whose = {name.partition("/")[0] for name in wanted | those}
        return wanted, [], those, {scene.path, *(d.path for d in docs.of("object") if d.id in whose)}
    id, _, state = what.removeprefix("object:").partition("#")
    if state and f"{id}/{state}" not in states:
        sys.exit(f"There's no state {id}/{state}. `assetcraft show {id}/{state}` has what there is to say of one asset.")
    wanted, loose = wanted_of(root, docs, objects, what)
    doc = docs.object(id)
    those = {f"{id}/{state}"} if state else {s.name for s in states_of(doc)} if doc else set()
    return set(wanted), loose, those, {doc.path} if doc else set()


def wrong(root, docs, objects, files):
    found = [*docs.wrong, *((p, w) for p, w in wrong_said(root, docs, objects) if files is None or p in files)]
    return [{"file": str(p.relative_to(root)), "says": w} for p, w in found]


def outdated(root, objects, wanted):
    """The overlays that were made for other animations than there are now, by their object. In what's shown of those they're missing, or in the wrong place."""
    out = []
    for o in objects:
        mine = [x for x in o.assets if x.kind == "overlay" and x.name in wanted]
        old = [x.name for x in mine if (made := made_of(root, x)) and made != as_now(root, x)] if mine else []
        if old:
            out.append({"object": o.id, "names": old})
    return out


def made_of(root, x):
    """What the newest of it was made for, and nothing when that isn't known."""
    places = ([kept_here("overlays", root) / x.object / x.id] if x.drafts else []) + [home_of(root, x.object, "overlay", x.id)]
    path = next((p for d in places if (p := d / "made.json").is_file()), None)
    return path and json.loads(path.read_text(encoding="utf-8"))


def as_now(root, x):
    places = (kept_here("overlays", root) / x.object / x.id, home_of(root, x.object, "overlay", x.id))
    settings = json.loads(next(p for d in places if (p := d / "settings.json").is_file()).read_text(encoding="utf-8"))
    with contextlib.redirect_stdout(io.StringIO()):  # taking up a published one says so, which is only for who asked for that
        try:
            return overlays.still.look(x.object, settings["on"]) if settings.get("on") else overlays.looks(moves_of(x.object))
        except SystemExit:  # what it was on is gone
            return None


# ---------------------------------------------------------------- how it's told

def few(names, most=12):
    names = list(names)
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def told(what, found):
    """Each kind with what to do about it, in the order to do it in."""
    if found["wrong"]:
        yield "wrong in the docs:"
        yield from (f"  {w['file']}: {w['says']}" for w in found["wrong"])
    if found["nothing"]:
        yield "not published, and nothing of it on this computer:"
        yield from (f"  {x['name']}, {x['type']}" + (f": {x['description']}" if x["description"] else "") for x in found["nothing"])
    if found["pick"]:
        yield "for the user to pick a version of:"
        yield from (f"  {x['name']}, {len(x['versions'])}{' newer' if x['newer'] else ''} versions: assetcraft look {x['name']}" for x in found["pick"])
    if found["outdated"]:
        yield "made for an animation or a picture as it was before:"
        yield from (f"  {few(x['names'])}: assetcraft overlay {x['object']}" for x in found["outdated"])
    if found["ready"]:
        yield "ready to publish, once the user likes it:"
        if what == "project":
            for object in dict.fromkeys(x["name"].partition("/")[0] for x in found["ready"]):
                yield f"  {few(x['name'] for x in found['ready'] if x['name'].startswith(object + '/'))}: assetcraft publish {object} --ready"
        else:
            yield f"  {few(x['name'] for x in found['ready'])}: assetcraft publish {what.removeprefix('object:').replace('#', '/')} --ready"
    if found["loose"]:
        yield f"drafts that aren't in the doc of their object: {few(found['loose'])}"
    for how, says in HOW.items():
        if those := [c for c in found["copies"] if c["how"] == how]:
            names = {c["name"] for c in those}
            yield says + (": assetcraft export" + (f" {names.pop()}" if len(names) == 1 else "") if how != "changed" else ":")
            yield f"  {few(c['file'] for c in those)}"
    if found["manifest"]:
        yield f"{found['manifest']} isn't what's published: assetcraft export"
    if found["states"]:
        yield "not in the manifest as the docs have it:"
        yield from (f"  {s['name']}: {s['why']}" for s in found["states"])

