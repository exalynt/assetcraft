"""Says what a game has: all of it in a list, or one collection, group, object, asset or scene in full."""
import json
import sys

from ..game.sources import home_of
from ..scenes.scene import the_scene, worked_out
from ..scenes.script import objects_in, shown_in
from ..scenes.states import all_states, states_of
from ..shared.docs import HEX, STYLE
from ..shared.files import repo
from .assets import all_of, details, versions


def line_of(root, asset):
    """One asset, in a line of a list."""
    said = [", ".join(asset.files)] if asset.accepted else []
    if asset.elsewhere:
        said.append("not on this computer")
    elif asset.drafts or asset.kind and asset.status == "draft":
        n = 1 if asset.kind in ("animation", "overlay", "sequence") else len(versions(root, asset))
        said.append(f"{n} version{'s' if n != 1 else ''} to choose from" if n > 1 else "being worked on")
    if not asset.entry:
        said.append("not in its doc")
    return f"  {asset.id:<18} {asset.type:<10} {asset.status:<9} {', '.join(said)}".rstrip()


def list_all(a):
    root = repo()
    docs, objects = all_of(root)
    for kind, wanted in (("collection", a.collection), ("group", a.group)):
        if wanted and f"{kind}:{wanted.removeprefix(kind + ':')}" not in docs.all:
            sys.exit(f"There's no {kind}:{wanted.removeprefix(kind + ':')}. There is: {', '.join(d.id for d in docs.of(kind)) or 'none'}.")
    found = []
    for o in objects:
        over, groups = docs.collection_of(o.doc), docs.groups_of(o.doc)
        if a.collection and (not over or over.id != a.collection.removeprefix("collection:")):
            continue
        if a.group and a.group.removeprefix("group:") not in [g.id for g in groups]:
            continue
        assets = [x for x in o.assets if a.type in (None, x.type) and a.status in (None, x.status)]
        if assets or not (a.type or a.status):
            found.append((o, over, groups, assets))
    scenes = [d for d in docs.of("scene") if not a.group and not a.status and a.type in (None, "scene")
              and (not a.collection or docs.collection_of(d) is docs.all[f"collection:{a.collection.removeprefix('collection:')}"])]
    if a.json:
        return print(json.dumps({
            "collections": [about(d) for d in docs.of("collection")], "groups": [about(d) for d in docs.of("group")],
            "objects": [{**(about(o.doc) if o.doc else {"id": o.id, "ref": f"object:{o.id}", "name": o.id}), "collection": over and over.ref,
                         "groups": [g.ref for g in groups], "assets": [details(root, x) for x in assets]} for o, over, groups, assets in found],
            "scenes": [about(d) for d in scenes],
        }, indent=1, default=str))
    for o, over, groups, assets in found:
        names = [d.name for d in (over, *groups) if d]
        print(f"object:{o.id}" + (f", {o.doc.name}" if o.doc else ", with no doc") + (f" ({', '.join(names)})" if names else ""))
        for x in assets:
            print(line_of(root, x))
        if o.doc and not a.type and not a.status and (states := states_of(o.doc)):
            print(f"  its states: {', '.join(s.id for s in states)}")
    for d in scenes:
        shows = d.data.get("objects")
        print(f"{d.ref}, {d.name}: {len(shows) if isinstance(shows, list) else 0} in it" + (", with a script" if d.data.get("script") else ""))
    if not found and not scenes:
        print("There's nothing like that here." if a.collection or a.group or a.type or a.status else f"{root.name} has no objects yet.")
    if docs.wrong:
        print(f"\n{len(docs.wrong)} of its docs can't be read. Run: assetcraft validate")


def about(doc):
    return {"ref": doc.ref, **{k: v for k, v in doc.data.items() if k not in ("assetcraft", "assets")}, "file": str(doc.path)}


def text(value):
    return " ".join(str(value).split()) if not isinstance(value, list) else ". ".join(" ".join(str(v).split()).rstrip(".") for v in value)


def palette(value):
    """What `--palette` takes."""
    colors = value if isinstance(value, list) else [value]
    return ",".join(colors) if all(isinstance(c, str) and HEX.fullmatch(c) for c in colors) else str(colors[0])


def show_style(over):
    """What everything has to fit, line by line, from the widest to the nearest."""
    for key in STYLE:
        said = [d for d in over if d.data.get(key)]
        if key == "colors":
            said = said[-1:]  # a palette isn't added to another: the nearest one is used
        for d in said:
            value = f"--palette '{palette(d.data[key])}'" if key == "colors" else text(d.data[key])
            print(f"{key + ':':<7} {value}" + (f"  ({d.ref})" if len(over) > 1 else ""))


def show(a):
    root = repo()
    docs, objects = all_of(root)
    wanted, _, asset = a.what.partition("#")
    kind, colon, id = wanted.rpartition(":")
    if not colon:  # as it's written for --name
        kind, (id, _, also) = "object", wanted.partition("/")
        asset = asset or also
    if kind not in ("collection", "group", "object", "scene") or asset and kind != "object":
        sys.exit(f"{a.what} is collection:<id>, group:<id>, object:<id>, object:<id>#<asset or state> or scene:<id>.")
    if kind == "scene":
        return show_scene(root, the_scene(docs, id), a.json)
    if kind != "object":
        doc = docs.all.get(wanted) or sys.exit(f"There's no {wanted}. There is: {', '.join(d.ref for d in docs.of(kind)) or 'none'}.")
        return show_shared(root, docs, objects, doc, a.json)
    o = next((o for o in objects if o.id == id), None)
    states = states_of(o.doc) if o and o.doc else []
    if asset and asset in [s.id for s in states] and asset not in [x.id for x in o.assets]:
        return show_state(root, docs, o, next(s for s in states if s.id == asset), a.json)
    if asset:
        x = [x for x in (o.assets if o else []) if x.id == asset] or sys.exit(f"There's no object:{id}#{asset}. `assetcraft list` has what there is.")
        return print(json.dumps([details(root, y) for y in x], indent=1, default=str)) if a.json else [show_asset(root, y) for y in x]
    doc = o and o.doc
    over, scenes = docs.over(doc), [d.ref for d in docs.of("scene") if id in objects_in(d, all_states(docs))]
    if a.json:
        return print(json.dumps({**(about(doc) if doc else {"ref": f"object:{id}"}), "over": [about(d) for d in over if d is not doc],
                                 "assets": [details(root, x) for x in o.assets] if o else [], "scenes": scenes}, indent=1, default=str))
    if doc:
        print(f"{doc.ref}, {doc.name}: {text(doc.data.get('description') or 'no description yet')}")
    else:
        print(f"object:{id} has no doc" + ("" if o else " and no assets") + " yet")
    for d in over:
        if d is not doc:
            print(f"in {d.ref}, {d.name}: {text(d.data.get('description') or 'no description yet')}")
    show_style(over)
    if o and o.assets:
        print("assets:")
        for x in o.assets:
            print(line_of(root, x))
            if x.entry and x.entry.get("description"):
                print(f"    {text(x.entry['description'])}")
    if states:
        print("states:")
        for s in states:
            print(f"  {s.id:<18} {len(s.pieces or [])} piece{'s' if len(s.pieces or []) != 1 else ''}" + (f". {text(s.description)}" if s.description else ""))
    if scenes:
        print("seen in:", ", ".join(scenes))
    if doc and doc.body:
        print(f"\n{doc.body}")
    if doc:
        print(f"\n{doc.path.relative_to(root)}")


def show_shared(root, docs, objects, doc, as_json):
    """A collection or a group, with what's in it."""
    inside = [o for o in objects if doc is docs.collection_of(o.doc) or doc in docs.groups_of(o.doc)]
    if as_json:
        return print(json.dumps({**about(doc), "objects": [f"object:{o.id}" for o in inside]}, indent=1, default=str))
    kind = f" ({doc.data['kind']})" if doc.data.get("kind") else ""
    print(f"{doc.ref}, {doc.name}{kind}: {text(doc.data.get('description') or 'no description yet')}")
    show_style([doc])
    for o in inside:
        count = {s: n for s in ("to make", "draft", "accepted") if (n := sum(x.status == s for x in o.assets))}
        print(f"  object:{o.id:<18} {', '.join(f'{n} {s}' for s, n in count.items())}".rstrip())
    if doc.body:
        print(f"\n{doc.body}")
    print(f"\n{doc.path.relative_to(root)}")


def show_scene(root, doc, as_json):
    """What's in it, from back to front, and what happens when."""
    scene = worked_out(root, doc, draws=False)
    script = scene.get("script") or {}
    if as_json:
        return print(json.dumps({**about(doc), "shown": scene.get("objects", []), "wrong": scene["wrong"], "notes": scene["notes"],
                                 "ms": script.get("length"), "steps": script.get("steps", []), "happens": script.get("says", [])}, indent=1, default=str))
    print(f"{doc.ref}, {doc.name}: {text(doc.data.get('description') or 'no description yet')}")
    for o in scene.get("objects", []):
        wears = [f"{what} {version}" for what, version in o["wears"].items() if version]
        said = [] if o["sound"] else [f"at {o['at'][0]},{o['at'][1]}", *(["mirrored"] if o["flip"] else []), *(["wears " + ", ".join(wears)] if wears else [])]
        shows = f"{o['object']}/{o['state']}" if o["state"] else o["shows"].rpartition("/")[0]
        print(f"  {o['key']:<18} {shows:<28} {', '.join(said) or 'a sound, all the time'}")
    if script:
        print(f"its script, {script['length']} ms, " + ("over and over:" if scene["repeat"] else "once:"))
        for n, (start, end) in enumerate(zip(script["steps"], [*script["steps"][1:], float("inf")]), 1):
            print(f"  step {n}, at {start}")
            for t, said in script["says"]:
                if start <= t < end:
                    print(f"    {t:>6}  {said}")
    for said in scene["wrong"]:
        print("wrong:", said)
    for note in scene["notes"]:
        print("note:", note)
    if doc.body:
        print(f"\n{doc.body}")
    print(f"\n{doc.path.relative_to(root)}")


def show_state(root, docs, o, state, as_json):
    """What it's put together from, and what comes when."""
    out = worked_out(root, state, draws=False)
    script, states = out.get("script") or {}, all_states(docs)
    # A scene has it by its name, or as its object's first state, by only the object's.
    names = {state.name, *([o.id] if states.get(o.id) == state else [])}
    scenes = [d.ref for d in docs.of("scene") if names & shown_in(d)]
    if as_json:
        return print(json.dumps({"ref": state.ref, "id": state.id, "description": state.description, "pieces": state.pieces, "ms": script.get("length"),
                                 "happens": script.get("says", []), "scenes": scenes, "wrong": out["wrong"], "notes": out["notes"]}, indent=1, default=str))
    print(f"{state.ref}, a state of {o.doc.name}" + (f": {text(state.description)}" if state.description else ""))
    for p in state.pieces if isinstance(state.pieces, list) else []:
        shows, how = (p.get("shows"), [f"{k} {v}" for k, v in p.items() if k != "shows"]) if isinstance(p, dict) else (p, [])
        print(f"  {shows!s:<32} {', '.join(how)}".rstrip())
    if script:
        print(f"by itself, {script['length']} ms:")
        for t, said in script["says"]:
            print(f"  {t:>6}  {said}")
    for said in out["wrong"]:
        print("wrong:", said)
    for note in out["notes"]:
        print("note:", note)
    if scenes:
        print("seen in:", ", ".join(scenes))
    print(f"\n{o.doc.path.relative_to(root)}")


def show_asset(root, x):
    print(f"object:{x.object}#{x.id}, {x.type}, {x.status}" + (f": {text(x.entry['description'])}" if x.entry and x.entry.get("description") else ""))
    d = details(root, x)
    for path in d.get("drafts", []):
        print("  draft:", path)
    if x.elsewhere:
        print("  its draft isn't on this computer, since git leaves drafts out. Accept it where it was made, and commit that, to have it here")
    if x.accepted:
        print("  in the project:", ", ".join(d["game"]))
        for step in d["made"]:
            print("  made with:", json.dumps(step))
        if x.kind in ("animation", "overlay", "sequence"):
            change = {"animation": f"assetcraft animate retime, again, touchup or fx {x.name}", "overlay": f"assetcraft overlay {x.name} --at, --paint ...",
                      "sequence": f"assetcraft sequence {x.name}, which puts its file back to change"}[x.kind]
            print("  to change it:", change)
        else:
            print("  what's kept of it:", home_of(root, x.object, x.kind, x.id).relative_to(root))
