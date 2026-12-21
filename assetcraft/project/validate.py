"""Finds what's wrong in the docs, and where they and the files don't agree."""
import json
import re
import sys

from ..game.sources import home_of
from ..scenes.scene import all_worked_out
from ..scenes.states import states_of, wrong_states
from ..shared.docs import ENTRY, FIELDS, HEX, ID, STATUSES, STYLE, TYPES, files
from ..shared.docs import a as a_
from ..shared.files import older, repo
from .assets import all_of

REF = re.compile(r"(collection|group|object):([a-z0-9-]+)(#([a-z0-9-]+))?")


def validate(a):
    root = repo()
    docs, objects = all_of(root)
    wrong, notes = list(docs.wrong), []
    for doc in docs.all.values():
        wrong += [(doc.path, w) for w in wrong_in(root, docs, doc)]
    wrong += wrong_shown(root, docs, objects)
    for o in objects:
        for x in o.assets:
            path, name = o.doc.path if o.doc else None, f"object:{o.id}#{x.id}"
            if x.entry and x.status == "accepted" and not x.accepted:
                wrong.append((path, f"{name} says it's accepted, and nothing was. `assetcraft accept` puts one in the project, and writes that itself"))
            if x.accepted and (gone := [f for f in x.files if not (root / f).exists()]):
                wrong.append((path, f"{name} is accepted, and {', '.join(gone)} isn't there. If it has moved, say where in `to` and `game` in "
                                    f"{home_of(root, o.id, x.kind, x.id).relative_to(root)}/source.json"))
            if not x.entry and o.doc and x.id in [s.id for s in states_of(o.doc)]:
                wrong.append((path, f"{name} is an asset that isn't in its doc, and a state has the same ID, so a scene couldn't tell them apart"))
            if not x.entry and o.doc:
                notes.append((path, f"{name}, {x.type}, isn't in its doc"))
        if away := [x.id for x in o.assets if x.elsewhere]:
            some = f"{', '.join(away[:5])}{f' and {len(away) - 5} more' if len(away) > 5 else ''}"
            notes.append((o.doc.path, f"{some} {'is a draft that isn' if len(away) == 1 else 'are drafts that aren'}'t on this computer. Git leaves "
                                      "drafts out, so `assetcraft accept` what others need where it was made, and commit that"))
        if not o.doc:
            notes.append((None, f"object:{o.id} has assets and no doc"))
    for path in files(root):
        if path not in {d.path for d in docs.all.values()} | {p for p, _ in docs.wrong}:
            notes.append((path, "isn't one of the docs, since it doesn't start with `assetcraft:` and a type in its frontmatter"))
    if old := older(root):
        notes.append((None, f"{' and '.join(str(d.relative_to(root)) for d in old)} is from an older assetcraft. `assetcraft init` moves it"))
    where = [{"file": str(p.relative_to(root)) if p else None, "says": s, "wrong": bad} for bad, found in ((True, wrong), (False, notes)) for p, s in found]
    if a.json:
        print(json.dumps(where, indent=1))
    else:
        for w in where:
            print(("" if w["wrong"] else "note: ") + (f"{w['file']}: " if w["file"] else "") + w["says"])
        n = len(docs.all)
        print(f"{n} doc{'s' if n != 1 else ''}, " + (f"{len(wrong)} thing{'s' if len(wrong) != 1 else ''} wrong" if wrong else "nothing wrong"))
    sys.exit(bool(wrong))


def wrong_in(root, docs, doc):
    """What's wrong in one doc."""
    style = () if doc.type == "scene" else STYLE  # a scene only shows things, so nothing is made to fit it
    data, known = doc.data, ("assetcraft", "id", "name", "description", *style, *FIELDS[doc.type])
    for key in data:
        if key not in known:
            yield f"`{key}` isn't a field of {a_(doc.type)}. It has {', '.join(known)}. Anything more to say goes under the frontmatter"
    for key in ("name", "description"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            yield f"it needs a `{key}`, in words"
    if doc.type == "group" and not (isinstance(data.get("kind"), str) and ID.fullmatch(data["kind"])):
        yield "it needs a `kind`: what groups like it are called, in one word of your own, such as level or enemies"
    for key in style:
        value = data.get(key)
        if key in data and (not value or not all(isinstance(v, str) for v in (value if isinstance(value, list) else [value]))):
            yield f"`{key}` is empty or isn't text" + (". A color goes in quotes, or YAML takes it for a comment: '#aabbcc'" if key == "colors" else "")
        elif value and key == "colors":
            yield from wrong_colors(root, value if isinstance(value, list) else [value])
    if data.get("within") is not None:
        yield from wrong_ref(docs, "within", data["within"], "collection")
    if doc.type == "object":
        groups = data.get("groups")
        if groups is not None and not isinstance(groups, list):
            yield "`groups` is a list, such as [group:swamp]"
        for ref in groups if isinstance(groups, list) else []:
            yield from wrong_ref(docs, "groups", ref, "group")
        yield from wrong_assets(root, docs, doc)
        yield from wrong_states(doc)


def wrong_shown(root, docs, objects):
    """What's wrong in what the scenes and the states show. One of the wrong shape is told already."""
    those = [(d, d.path, "") for d in docs.of("scene")]
    those += [(s, d.path, "state " + s.id + ": ") for d in docs.of("object") for s in states_of(d) if not s.wrong]
    found = all_worked_out(root, docs, objects, [one for one, _, _ in those]) if those else []
    return [(path, start + w) for (_, path, start), out in zip(those, found) for w in out["wrong"]]


def wrong_colors(root, colors):
    if all(HEX.fullmatch(c) for c in colors):
        return
    if len(colors) > 1:
        yield "`colors` is one picture, or a list of hex colors such as '#aabbcc'"
    elif not (root / colors[0]).is_file():
        yield f"`colors` names {colors[0]}, which isn't there. It's a path from the top of the repository"


def wrong_ref(docs, key, ref, kind):
    """A reference that isn't one, is to the wrong thing, or to nothing."""
    asset = kind == "asset"
    wanted = "object:<id>#<asset>" if asset else f"{kind}:<id>"
    m = REF.fullmatch(ref) if isinstance(ref, str) else None
    if not m or m[1] != ("object" if asset else kind) or bool(m[4]) != asset:
        yield f"`{key}` takes {wanted}, and it has {ref!r}"
    elif not (doc := docs.all.get(f"{m[1]}:{m[2]}")) or asset and not any(e["id"] == m[4] for e in doc.assets):
        yield f"`{key}` names {ref}, which there's no {'entry' if doc else 'doc'} for"


def wrong_assets(root, docs, doc):
    listed, seen = doc.data.get("assets"), set()
    if listed is not None and not isinstance(listed, list):
        yield "`assets` is a list"
    for n, e in enumerate(listed if isinstance(listed, list) else [], 1):
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not ID.fullmatch(e["id"]):
            yield f"asset {n} needs an `id`: lowercase words joined by hyphens, such as tongue-grab"
            continue
        name = f"#{e['id']}"
        if odd := [k for k in e if k not in ENTRY]:
            yield f"{name} has {', '.join(map(str, odd))}, which isn't one of {', '.join(ENTRY)}"
        if e.get("type") not in TYPES:
            yield f"{name} needs a `type`, one of {', '.join(TYPES)}"
        if "status" in e and e["status"] not in STATUSES:
            yield f"{name} has the status {e['status']}, which isn't one of {', '.join(STATUSES)}. With none, it's still to be made"
        if e["id"] in seen:
            yield f"{name} is in it twice. Each asset of an object needs an ID of its own"
        seen.add(e["id"])
        cues = e.get("cues", {})
        if not isinstance(cues, dict) or not all(isinstance(k, str) and ID.fullmatch(k) and type(v) is int and v >= 0 for k, v in cues.items()):
            yield f"{name}: `cues` has a name for each moment, and the number of the frame it comes with, such as {{hit: 13}}"
        for ref in e["with"] if isinstance(e.get("with"), list) else [e["with"]] if "with" in e else []:
            yield from wrong_ref(docs, f"with` of `{name}", ref, "asset")
