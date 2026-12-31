"""Says what a game has: all of it in a list, or the project, a collection, object, asset or scene in full."""
import json
import sys

from ..animation.since import said_of
from ..canvas.game import assets_in
from ..canvas.shown import REST
from ..game.export import Wrong, exports_of, pattern_of, places
from ..scenes.scene import the_scene, worked_out
from ..scenes.script import objects_in, shown_in
from ..scenes.states import all_states, states_of
from ..shared.bucket import address
from ..shared.destinations import destinations
from ..shared.docs import HEX, STYLE
from ..shared.files import digest, repo
from ..shared.kept import FOLDERS, LOCAL, home_of
from ..sound.voices import named, out_of_date, profiles, slug, spoken, through, voice_of
from ..sound.voices import where as voice_is
from .assets import NOT_PUBLISHED, STATUSES, all_of, details, versions
from .find import Finder, counted, few, room_for

NOWHERE = "not on this computer or in the project"
LINES = 5  # to make again that `show` names, without --all


def line_of(root, docs, asset):
    """One asset, in a line of a list."""
    said = [where(root, docs, asset)] if asset.published else []
    if asset.drafts or asset.status == "draft":
        n = 1 if asset.kind in ("animation", "overlay", "sequence") else len(versions(root, asset))
        if asset.published:
            said.append(f"with {n} newer drafts to choose from" if n > 1 else "with a newer draft")
        else:
            said.append(f"{n} versions to choose from" if n > 1 else "being worked on")
    if not asset.entry:
        said.append("not in its doc")
    return f"  {asset.id:<18} {asset.type:<10} {asset.status:<13} {', '.join(said)}".rstrip()


SAID = {"missing": "not there yet", "older": "not this version yet", "changed": "changed there since"}


def where(root, docs, asset):
    """Where the project has a copy of what's published, or the finished file when it has none."""
    out = exports_of(root, docs, asset.published)
    if out["wrong"]:
        return f"can't be exported: {out['wrong']}"
    if not out["to"]:
        return ", ".join(asset.files)
    return ", ".join(name + (f" ({SAID[how]})" if how in SAID else "") for name, how in out["to"].items())


# docqet:implements capability:find-asset
def list_all(a):
    root = repo()
    docs, objects = all_of(root)
    wanted = a.collection and docs.all.get(f"collection:{a.collection.removeprefix('collection:')}")
    if a.collection and not wanted:
        sys.exit(f"There's no collection:{a.collection.removeprefix('collection:')}. There is: {', '.join(d.id for d in docs.of('collection')) or 'none'}.")
    one = a.object and a.object.removeprefix("object:")
    if one and one not in {o.id for o in objects}:
        sys.exit(f"There's no object:{one}. `assetcraft list` has what there is, and `assetcraft list --find` looks for an asset by any words.")
    finder, found, parts = Finder(root, a.find) if a.find else None, [], {}
    for o in objects:
        inside = docs.collections_of(o.doc)
        if wanted and wanted not in inside or one not in (None, o.id):
            continue
        assets = [x for x in o.assets if a.type in (None, x.type) and x.has(a.status)]
        name = o.doc.name if o.doc else ""
        if finder:
            hits = finder.found(assets, name)
            assets, parts = [x for x, _ in hits], parts | {x.name + x.type: part for x, part in hits}
        if assets or not (a.type or a.status) and (not finder or finder.has(o.id, name, o.doc and text(o.doc.data.get("description") or ""))):
            found.append((o, inside, assets))
    states = all_states(docs)
    those = {o.id for o in objects if one in (None, o.id) and (not wanted or wanted in docs.collections_of(o.doc))}
    scenes = [d for d in docs.of("scene") if not a.status and a.type in (None, "scene") and (not (wanted or one) or those & set(objects_in(d, states)))
              and (not finder or finder.has(d.id, d.name, text(d.data.get("description") or "")))]
    if a.json:
        return print(json.dumps({
            "project": about(docs.project) if docs.project else None, "collections": [about(d) for d in docs.of("collection")],
            "objects": [{**(about(o.doc) if o.doc else {"id": o.id, "ref": f"object:{o.id}", "name": o.id}), "collections": [c.ref for c in inside],
                         "assets": [details(root, docs, x) for x in assets]} for o, inside, assets in found],
            "scenes": [about(d) for d in scenes],
        }, indent=1, default=str))
    most, left = room_for([assets for _, _, assets in found if assets], a.all), 0
    for o, inside, assets in found:
        names = [d.name for d in inside]
        print(f"object:{o.id}" + (f", {o.doc.name}" if o.doc else ", with no doc") + (f" ({', '.join(names)})" if names else ""))
        shown = few(assets, most)
        for x in shown:
            print(line_of(root, docs, x))
            if part := parts.get(x.name + x.type):
                print(f"    {part}")
        if len(shown) < len(assets):
            left += len(assets) - len(shown)
            print(f"  and {len(assets) - len(shown)} more, of {counted(assets)}")
        if o.doc and not (a.type or a.status or a.find) and (states := states_of(o.doc)):
            print(f"  its states: {', '.join(s.id for s in states)}")
    for d in scenes:
        shows = d.data.get("objects")
        print(f"{d.ref}, {d.name}: {len(shows) if isinstance(shows, list) else 0} in it" + (", with a script" if d.data.get("script") else ""))
    if not found and not scenes:
        name = docs.project.name if docs.project else root.name
        print("There's nothing like that here." if a.object or a.collection or a.type or a.status or a.find else f"{name} has no objects yet.")
    if left:
        print(f"\n{left} more aren't shown. {how_to_find(one)}")
    if docs.wrong:
        print(f"\n{len(docs.wrong)} of its docs can't be read. Run: assetcraft validate")


# docqet:implements rule:short-list-says-so
def how_to_find(object=None):
    """What to run when a list was too long to print."""
    of = f" {object}" if object else ""
    return f'To find one: assetcraft list{of} --find "<words>". It also takes {"" if of else "an object, "}--type and --status. All of them: --all'


def about(doc):
    return {"ref": doc.ref, **{k: v for k, v in doc.data.items() if k not in ("assetcraft", "assets")}, "file": str(doc.path)}


def notes(docs):
    """What's written under the frontmatter of an object and of all it belongs to, such as sizes and facing, which its assets have to fit too."""
    for d in docs:
        if d.body:
            print(f"\n{d.ref} also says:\n{d.body}")


def text(value):
    return " ".join(str(value).split()) if not isinstance(value, list) else ". ".join(" ".join(str(v).split()).rstrip(".") for v in value)


def palette(value):
    """What `--palette` takes."""
    colors = value if isinstance(value, list) else [value]
    return ",".join(colors) if all(isinstance(c, str) and HEX.fullmatch(c) for c in colors) else str(colors[0])


# docqet:implements capability:learn-what-fits rule:nearer-adds-to-wider
# docqet:gap gap:fit-is-not-checked
def show_style(over):
    """What everything has to fit, line by line, from the widest to the nearest."""
    for key in STYLE:
        said = [d for d in over if d.data.get(key)]
        if key == "colors":
            said = said[-1:]  # a palette isn't added to another: the nearest one is used
        for d in said:
            value = f"--palette '{palette(d.data[key])}'" if key == "colors" else text(d.data[key])
            print(f"{key + ':':<7} {value}" + (f"  ({d.ref})" if len(over) > 1 else ""))


def show_voices(root, object, doc, everything=False):
    """The saved voice that it speaks in, and any other that a published line of it is in."""
    own, others = voice_of(doc), spoken(root).get(object, [])
    if own:
        said = through(prof) if (prof := named(own, profiles(root))) else ""
        print(f"voice:  {own}  ({doc.ref}), {voice_is(own, root) or NOWHERE}" + (f", {said}" if said else ""))
    for name in others:
        if not own or slug(name) != slug(own):
            why = "its doc names another" if own else "its doc names no `voice`"
            print(f"voice:  {name}, {voice_is(name, root) or NOWHERE}. Published lines are in it, and {why}")
    for name in {slug(n): n for n in [*([own] if own else []), *others]}.values():
        prof = named(name, profiles(root))
        old = [(line, command) for line, command in (out_of_date(root, prof) if prof else ()) if line.startswith(f"{object}/")]
        for n, (line, command) in enumerate(old):
            if n == LINES and not everything:
                print(f"  and {len(old) - n} more like that. `assetcraft show {object} --all` has them all")
                break
            print(f"  {line} was made through other filters than {name} has now, or what they layer was published again. To make it again: {command}")


def show(a):
    root = repo()
    docs, objects = all_of(root)
    wanted, _, asset = a.what.partition("#")
    kind, colon, id = wanted.rpartition(":")
    if not colon:  # as it's written for --name
        kind, (id, _, also) = "object", wanted.partition("/")
        asset = asset or also
    if a.what == "project":
        doc = docs.project or sys.exit("There's no project.md yet. `assetcraft init` starts it.")
        return show_shared(docs, objects, doc, a.json)
    if kind not in ("collection", "object", "scene") or asset and kind != "object":
        sys.exit(f"{a.what} is project, collection:<id>, object:<id>, object:<id>#<asset or state> or scene:<id>.")
    if kind == "scene":
        return show_scene(root, the_scene(docs, id), a.json)
    if kind != "object":
        doc = docs.all.get(wanted) or sys.exit(f"There's no {wanted}. There is: {', '.join(d.ref for d in docs.of(kind)) or 'none'}.")
        return show_shared(docs, objects, doc, a.json)
    o = next((o for o in objects if o.id == id), None)
    states = states_of(o.doc) if o and o.doc else []
    if asset and asset in [s.id for s in states] and asset not in [x.id for x in o.assets]:
        return show_state(root, docs, objects, o, next(s for s in states if s.id == asset), a)
    if asset:
        x = [x for x in (o.assets if o else []) if x.id == asset] or sys.exit(f"There's no object:{id}#{asset}. `assetcraft list` has what there is.")
        files = files_of(root, docs, objects, {x[0].name})
        found = [with_damage(y, files.get(f"{y.object}/{y.id}/{y.type}", [])) for y in x]
        if a.json:
            return print(json.dumps([{**details(root, docs, y), "files": f, **({"since": since} if (since := since_of(y)) else {})}
                                     for y, f in zip(x, found)], indent=1, default=str))
        return [show_asset(root, docs, y, f) for y, f in zip(x, found)]
    doc = o and o.doc
    over, scenes = docs.over(doc), [d.ref for d in docs.of("scene") if id in objects_in(d, all_states(docs))]
    if a.json:
        return print(json.dumps({**(about(doc) if doc else {"ref": f"object:{id}"}), "over": [about(d) | {"notes": d.body} for d in over if d is not doc],
                                 "assets": [details(root, docs, x) for x in o.assets] if o else [], "scenes": scenes}, indent=1, default=str))
    if doc:
        print(f"{doc.ref}, {doc.name}: {text(doc.data.get('description') or 'no description yet')}")
    else:
        print(f"object:{id} has no doc" + ("" if o else " and no assets") + " yet")
    for d in over:
        if d is not doc:
            print(f"in {d.ref}, {d.name}: {text(d.data.get('description') or 'no description yet')}")
    show_style(over)
    show_voices(root, id, doc, a.all)
    if o and o.assets:
        print("assets:")
        shown = few(o.assets, room_for([o.assets], a.all))
        for x in shown:
            print(line_of(root, docs, x))
            if x.entry and x.entry.get("description"):
                print(f"    {text(x.entry['description'])}")
        if len(shown) < len(o.assets):
            print(f"  and {len(o.assets) - len(shown)} more, of {counted(o.assets)}. {how_to_find(id)}")
    if states:
        print("states:")
        for s in states:
            print(f"  {s.id:<18} {len(s.pieces or [])} piece{'s' if len(s.pieces or []) != 1 else ''}" + (f". {text(s.description)}" if s.description else ""))
    if scenes:
        print("seen in:", ", ".join(scenes))
    notes(over)
    if doc:
        print(f"\n{doc.path.relative_to(root)}")


def show_shared(docs, objects, doc, as_json):
    """The project or a collection, with what's in it."""
    inside = [o for o in objects if doc is docs.project or doc in docs.collections_of(o.doc)]
    if as_json:
        return print(json.dumps({**about(doc), "objects": [f"object:{o.id}" for o in inside]}, indent=1, default=str))
    print(f"{doc.ref}, {doc.name}: {text(doc.data.get('description') or 'no description yet')}")
    show_style([doc])
    if doc.data.get("export"):
        print(f"exported to {doc.data['export']}")
    if doc.data.get("manifest"):
        print(f"its manifest, for the project's code: {doc.data['manifest']}")
    for dest in destinations(docs) if doc is docs.project else ():
        if dest.id != LOCAL or not doc.data.get("export") and dest.path:
            print(f"its destination {dest.id}: {f'{dest.path} in the bucket {dest.bucket}' if dest.bucket else dest.path}" +
                  (f", with the manifest {dest.manifest}" if dest.manifest else ""))
    for o in inside:
        count = {s: n for s in STATUSES if (n := sum(x.status == s for x in o.assets))}
        print(f"  object:{o.id:<18} {', '.join(f'{n} {s}' for s, n in count.items())}".rstrip())
    if doc.body:
        print(f"\n{doc.body}")
    print(f"\n{doc.path.relative_to(docs.root)}")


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
        said = [] if o["sound"] else [f"at {o['at'][0]},{o['at'][1]}", *(["mirrored"] if o["flip"] else []), *([f"turned {o['turn']:g}°"] if o["turn"] else []),
                                        *(["wears " + ", ".join(wears)] if wears else []), *(["repeats sideways"] if o["repeats"] else [])]
        if o["scroll"] != 1 and not o["sound"]:
            said.append(f"scrolls {o['scroll']:g} as far as the view" if o["scroll"] else "stays in the picture")
        shows = f"{o['object']}/{o['state']}" if o["state"] else o["shows"].rpartition("/")[0]
        print(f"  {o['key']:<18} {shows:<28} {', '.join(said) or 'a sound, all the time'}")
    if script.get("steps"):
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


# docqet:implements rule:code-told-only-what-project-has
def copies_of(root, docs, assets):
    """The project's copy of each finished file that has one, which is what its code loads. One that's from another version isn't it: the frames and
    times that are said beside it are those of what's published."""
    out = {}
    for x in assets:
        if x.published and (pattern := pattern_of(docs, x.published)[0]):
            try:
                out |= {finished: to for to, finished in places(root, x.published, pattern).items()
                        if (root / to).is_file() and digest(root / to) == x.published["finished"][finished]}
            except Wrong:
                pass  # `where` says so
    return out


def built(item, copies):
    """What code needs to show one file of an asset: the project's copy, how its sheet is cut, which of its frames each cue is, and where the
    object's own frame is in a larger one."""
    out = {"file": copies.get(item["file"], item["file"]), "draft": item["draft"], **{k: item[k] for k in ("label", "from", "on", "own") if k in item}}
    if not (p := item.get("picture")) or not p["steps"]:
        return out
    frames = [list(s) for s in p["steps"]]
    if not p["loop"]:
        frames[-1][1] -= REST  # a pause that the canvas puts there
    cues, starts = {}, [sum(ms for _, ms in frames[:n]) for n in range(len(frames))]
    for cue, at in item.get("cues", {}).items():
        cues[cue] = {"frame": frame_at(frames, starts, at), "ms": at}
    return out | {"sheet": {"width": p["w"], "height": p["h"], "columns": p["cols"], "loop": p["loop"], "frames": frames,
                            **({"origin": item["origin"]} if "origin" in item else {})}, "cues": cues}


def with_damage(asset, files):
    """For a sheet of damage, how damaged each frame is, and the spots that code can put smoke or sparks on."""
    facts = asset.published and (asset.published.get("recipe") or [{}])[0].get("damage")
    return [f if f["draft"] or not facts else f | {"damage": facts} for f in files]


def frame_at(frames, starts, at):
    """Which frame of the sheet is shown then, counted from 0, as code counts them."""
    return next((cell for (cell, _), start in reversed(list(zip(frames, starts))) if start <= at), 0)


def files_of(root, docs, objects, names):
    """What there is of each of these assets, by its page's ID."""
    ids = {name.split("/")[0] for name in names}
    copies = copies_of(root, docs, [x for o in objects if o.id in ids for x in o.assets])
    return {a["id"]: [built(i, copies) for i in a["items"]] for a in assets_in(root, objects, docs, ids) if f"{a['object']}/{a['name']}" in names}


def how_it_goes(state, n, told, frames, balance=1):
    """How one of a state's pieces goes with the first, for `show --json` and the manifest. `frames` are the first one's, as code has them, and `told`
    is what's worked out of each. `balance` is how loud its sound is in the sound balance, so the volume that's said is what it plays at."""
    p, spec = told[n], state.pieces[n]
    out = {k: spec[k] for k in ("size", "follows", "offset", "volume", "behind", "flip", "turn", "sways") if k in spec}
    out |= {"place": p["place"]} if "place" in p else {}
    if balance != 1:
        out["volume"] = round(spec.get("volume", 1) * balance, 3)
    if n == 0:
        return out
    out |= {"starts": p["comes"], "lasts": p["ms"]}
    if frames:
        out["on_frame"] = frame_at(frames, [sum(ms for _, ms in frames[:i]) for i in range(len(frames))], p["comes"])
        if told[0]["loop"] and ("after" in spec or "ms" in spec):  # any other goes on and on by itself
            out["each_round"] = True
    return out


# docqet:implements capability:describe-assets-for-code
def pieces_told(root, docs, objects, state, out):
    """A state's pieces, each with what code needs for it. All frames are counted from 0 in the sheet, and places are in the first piece's own frame."""
    told = out.get("pieces", [])
    names = {p["shows"].removeprefix("object:").replace("#", "/") for p in told}
    assets = [x for o in objects for x in o.assets if x.name in names]
    copies, found, balance, how = copies_of(root, docs, assets), {}, {}, {f"object:{x.object}#{x.id}": x.shown for x in assets}
    for a in assets_in(root, objects, docs, {n.split("/")[0] for n in names}):
        found |= {i["file"]: built(i, copies) for i in a["items"]}
        balance[a["id"]] = a["volume"]
    frames, pieces = None, []
    for n, p in enumerate(told):
        one = {k: v for k, v in p.items() if k not in ("asset", "starts", "numbers", "cues", "draft", "comes", "ms", "loop", "file", "by")}
        one |= {"starts": p["comes"], "lasts": p["ms"], **found.get(p.get("file"), {}), **how.get(p["shows"], {})}
        frames = one.get("sheet", {}).get("frames") if n == 0 else frames
        one |= how_it_goes(state, n, told, frames, balance.get(p["asset"], 1))
        if spot := p.get("follows"):
            object = told[0]["shows"].removeprefix("object:").split("#")[0]
            asset = next((x for o in objects for x in o.assets if x.name == f"{object}/{spot}" and x.published), None)
            one["points"] = asset and next(iter(copies_of(root, docs, [asset]).values()), asset.files[0])
        pieces.append(one)
    return pieces


def show_state(root, docs, objects, o, state, a):
    """What it's put together from, and what comes when."""
    as_json, mode = a.json, "published" if a.published else "newest"
    out = worked_out(root, state, mode, draws=False)
    script, states = out.get("script") or {}, all_states(docs)
    # A scene has it by its name, or as its object's first state, by only the object's.
    names = {state.name, *([o.id] if states.get(o.id) == state else [])}
    scenes = [d.ref for d in docs.of("scene") if names & shown_in(d)]
    if as_json:
        loop = bool(out.get("pieces") and out["pieces"][0]["loop"])
        return print(json.dumps({"ref": state.ref, "id": state.id, "description": state.description, "shown": mode, "loop": loop,
                                 "pieces": pieces_told(root, docs, objects, state, out) or state.pieces, "ms": script.get("length"),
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


def how_to_change(x, made):
    """A picture's own way back, which is the large one that it was made from when there is one."""
    by_hand = f"assetcraft touchup {x.name} for a few pixels"
    return f"assetcraft remake {x.name} brings back the large picture to draw a part of again, or {by_hand}" if any(
        s["kind"] == "pixelate" for s in made) else by_hand


def since_of(x):
    """What has changed about its character since an animation was made."""
    return said_of(x.name) if x.kind == "animation" and (x.published or x.drafts) else []


def show_asset(root, docs, x, files):
    print(f"object:{x.object}#{x.id}, {x.type}, {x.status}" + (f": {text(x.entry['description'])}" if x.entry and x.entry.get("description") else ""))
    d = details(root, docs, x)
    if x.volume != 1:
        print(f"  in the sound balance: {x.volume:g}")
    if x.light:
        print("  light: it's added to what's behind it")
    if x.pivot:
        print(f"  turns around: {x.pivot[0]:g},{x.pivot[1]:g} in its own frame")
    for path in d.get("drafts", []):
        print(f"  draft {d['labels'][path]}:" if path in d.get("labels", {}) else "  draft:", path)
    for said in since_of(x):
        print("  note:", said)
    if x.status == NOT_PUBLISHED:
        print("  there are no drafts of it on this computer. Someone else may have some")
    if x.published:
        print("  published:", ", ".join(d["finished"]))
        if d["exported"]:
            print("  in the project:", where(root, docs, x))
        for dest in destinations(docs)[1:]:
            print(f"  in {dest.id}:", ", ".join((address(dest, to) if dest.url else to) + ("" if how == "same" else f" ({SAID.get(how, how)})")
                                               for to, how in exports_of(root, docs, x.published, dest)["to"].items()))
        for f in [f for f in files if not f["draft"] and "sheet" in f]:
            s = f["sheet"]
            print(f"  its sheet: {s['width']}x{s['height']} a frame, {s['columns']} across, {'over and over' if s['loop'] else 'once'}, "
                  f"for {', '.join(str(ms) for _, ms in s['frames'])} ms")
            for cue, at in f["cues"].items():
                print(f"  its {cue}: frame {at['frame']} of the sheet, counted from 0, at {at['ms']} ms")
        for step in d["made"]:
            print("  made with:", json.dumps(step))
        if x.kind in ("animation", "overlay", "sequence"):
            change = {"animation": f"assetcraft animate retime, again, touchup or fx {x.name}", "overlay": f"assetcraft overlay {x.name} --at, --paint ...",
                      "sequence": f"assetcraft sequence {x.name}, which puts its file back to change"}[x.kind]
            print("  to change it:", change)
        else:
            if x.kind == "picture":
                print("  to change it: " + how_to_change(x, d["made"]))
            if x.kind in FOLDERS:
                print("  what's kept of it:", home_of(root, x.object, x.kind, x.id).relative_to(root))
