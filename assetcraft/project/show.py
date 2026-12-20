"""Says what a game has: all of it in a list, or one collection, group, object or asset in full."""
import json
import sys

from ..game.sources import home_of
from ..shared.docs import HEX, STYLE
from ..shared.files import repo
from .assets import all_of, details, versions


def line_of(root, asset):
    """One asset, in a line of a list."""
    said = [", ".join(asset.files)] if asset.accepted else []
    if asset.drafts or asset.kind and asset.status == "draft":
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
    if a.json:
        return print(json.dumps({
            "collections": [about(d) for d in docs.of("collection")], "groups": [about(d) for d in docs.of("group")],
            "objects": [{**(about(o.doc) if o.doc else {"id": o.id, "ref": f"object:{o.id}", "name": o.id}), "collection": over and over.ref,
                         "groups": [g.ref for g in groups], "assets": [details(root, x) for x in assets]} for o, over, groups, assets in found],
        }, indent=1, default=str))
    for o, over, groups, assets in found:
        names = [d.name for d in (over, *groups) if d]
        print(f"object:{o.id}" + (f", {o.doc.name}" if o.doc else ", with no doc") + (f" ({', '.join(names)})" if names else ""))
        for x in assets:
            print(line_of(root, x))
    if not found:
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
    if kind not in ("collection", "group", "object") or asset and kind != "object":
        sys.exit(f"{a.what} is collection:<id>, group:<id>, object:<id> or object:<id>#<asset>.")
    if kind != "object":
        doc = docs.all.get(wanted) or sys.exit(f"There's no {wanted}. There is: {', '.join(d.ref for d in docs.of(kind)) or 'none'}.")
        return show_shared(root, docs, objects, doc, a.json)
    o = next((o for o in objects if o.id == id), None)
    if asset:
        x = [x for x in (o.assets if o else []) if x.id == asset] or sys.exit(f"There's no object:{id}#{asset}. `assetcraft list` has what there is.")
        return print(json.dumps([details(root, y) for y in x], indent=1, default=str)) if a.json else [show_asset(root, y) for y in x]
    doc = o and o.doc
    over = docs.over(doc)
    if a.json:
        return print(json.dumps({**(about(doc) if doc else {"ref": f"object:{id}"}), "over": [about(d) for d in over if d is not doc],
                                 "assets": [details(root, x) for x in o.assets] if o else []}, indent=1, default=str))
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


def show_asset(root, x):
    print(f"object:{x.object}#{x.id}, {x.type}, {x.status}" + (f": {text(x.entry['description'])}" if x.entry and x.entry.get("description") else ""))
    d = details(root, x)
    for path in d.get("drafts", []):
        print("  draft:", path)
    if x.accepted:
        print("  in the game:", ", ".join(d["game"]))
        for step in d["made"]:
            print("  made with:", json.dumps(step))
        if x.kind in ("animation", "overlay", "sequence"):
            change = {"animation": f"assetcraft animate retime, again, touchup or fx {x.name}", "overlay": f"assetcraft overlay {x.name} --at, --paint ...",
                      "sequence": f"assetcraft sequence {x.name}, which puts its file back to change"}[x.kind]
            print("  to change it:", change)
        else:
            print("  what's kept of it:", home_of(root, x.object, x.kind, x.id).relative_to(root))
