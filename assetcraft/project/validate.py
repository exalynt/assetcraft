"""Finds what's wrong in the docs, and where they and the files don't agree."""
import json
import re
import subprocess
import sys
from pathlib import Path

from ..game.export import EXAMPLE, exports_of, had_back, wrong_pattern
from ..scenes.scene import all_worked_out
from ..scenes.script import KINDS, spot
from ..scenes.states import states_of, wrong_states
from ..shared.destinations import destinations, listed, wrong_destinations
from ..shared.docs import ENTRY, FIELDS, HEX, ID, SOUNDS, STYLE, TYPES, files
from ..shared.docs import a as a_
from ..shared.files import files_told, repo, voices_in
from ..shared.kept import LOCAL, copies
from ..shared.packs import wrong_packs
from ..sound.voices import named, profiles, saved_in, slug, spoken, voice_of, where
from .assets import all_of
from .manifest import checked, without, wrong_place

REF = re.compile(r"(collection|object):([a-z0-9-]+)(#([a-z0-9-]+))?")


# docqet:implements capability:check-descriptions
def validate(a):
    root = repo()
    docs, objects = all_of(root)
    wrong, notes = [*docs.wrong, *wrong_said(root, docs, objects)], []
    for o in objects:
        for x in o.assets:
            path, name = o.doc.path if o.doc else None, f"object:{o.id}#{x.id}"
            if x.published and (gone := [f for f in x.files if not (root / f).exists()]):
                wrong.append((path, f"{name} is published, and {', '.join(gone)} isn't there. {had_back(x.published)}"))
            if x.published:
                out = exports_of(root, docs, x.published)
                if out["wrong"]:
                    wrong.append((path, f"{name} can't be exported: {out['wrong']}"))
                if late := [f for f, how in out["to"].items() if how in ("missing", "older")]:
                    notes.append((path, f"{name} is published, and not yet copied to {', '.join(late)}. Run: assetcraft export {x.name}"))
                if odd := [f for f, how in out["to"].items() if how == "changed"]:
                    notes.append((path, f"{name} isn't what's in {', '.join(odd)}, which was changed there"))
                if out["left"]:
                    notes.append((path, f"{name} is still at {', '.join(out['left'])} too, from before. `assetcraft export {x.name} --yes` deletes that"))
            if not x.entry and o.doc and x.id in [s.id for s in states_of(o.doc)]:
                wrong.append((path, f"{name} is an asset that isn't in its doc, and a state has the same ID, so a scene couldn't tell them apart"))
            if not x.entry and o.doc:
                notes.append((path, f"{name}, {x.type}, isn't in its doc"))
        if not o.doc:
            notes.append((None, f"object:{o.id} has assets and no doc"))
    notes += voice_notes(root, docs)
    notes += place_notes(root, docs, [x.published for o in objects for x in o.assets if x.published])
    stale, late = checked(root, docs, objects)
    for manifest, _ in stale:
        notes.append((manifest, "the manifest isn't what's published anymore, or isn't there yet. Run: assetcraft export"))
    notes += [((docs.object(name.partition("/")[0]) or docs.project).path, said) for name, said in zip(late, without(late))]
    for path in files(root):
        if path not in {d.path for d in docs.all.values()} | {p for p, _ in docs.wrong}:
            notes.append((path, "isn't one of the docs, since it doesn't start with `assetcraft:` and a type in its frontmatter"))
    if not docs.project:
        notes.append((None, "there's no project.md, which says what's true of the whole project. `assetcraft init` starts it"))
    where = [{"file": str(p.relative_to(root)) if p else None, "says": s, "wrong": bad} for bad, found in ((True, wrong), (False, notes)) for p, s in found]
    if a.json:
        print(json.dumps(where, indent=1))
    else:
        for w in where:
            print(("" if w["wrong"] else "note: ") + (f"{w['file']}: " if w["file"] else "") + w["says"])
        n = len(docs.all)
        print(f"{n} doc{'s' if n != 1 else ''}, " + (f"{len(wrong)} thing{'s' if len(wrong) != 1 else ''} wrong" if wrong else "nothing wrong"))
    sys.exit(bool(wrong))


def place_notes(root, docs, published):
    """What isn't at the destinations beside the project's own, and the published files that could be lost with this computer or one bucket."""
    where = docs.project.path if docs.project else None
    others, found = destinations(docs)[1:], []
    for dest in others:
        out = [(r["name"], exports_of(root, docs, r, dest)) for r in published]  # an animation and its sound can share a name
        found += [(where, f"{name} can't go to {dest.id}: {e['wrong']}") for name, e in out if e["wrong"]]
        if late := list(dict.fromkeys(name for name, e in out if set(e["to"].values()) & {"missing", "older"})):
            found.append((where, f"{files_told(late)} {'is' if len(late) == 1 else 'are'} published, and not yet in {dest.id}. Run: assetcraft export"))
        if odd := [f for _, e in out for f, how in e["to"].items() if how == "changed"]:
            found.append((where, f"{files_told(odd)} was changed since it was put there"))
    # Git keeps what's published, unless the project has it left out.
    folders, alone = [d.id for d in others if not d.bucket] + [LOCAL], {}
    copied = {f: [name for id in folders for name, sha1 in copies(r, id).items() if sha1 == its] for r in published for f, its in r["finished"].items()}
    out = ignored(root, [name for f, names in copied.items() for name in (f, *names)])
    for record in published:
        for f, sha1 in record["finished"].items():
            if f in out and all(name in out for name in copied[f]):
                there = [d.id for d in others if d.bucket and sha1 in copies(record, d.id).values()]
                if len(there) < 2:
                    alone.setdefault(there[0] if there else None, []).append(f)
    for id, files_ in alone.items():
        found.append((None, f"git leaves out {files_told(files_)}, so there's no other copy than " + (f"the one in {id}" if id else "on this computer")))
    return found


def ignored(root, names):
    """Those that git leaves out. One that it has already isn't, whatever .gitignore says."""
    r = subprocess.run(["git", "-C", str(root), "check-ignore", "-z", "--stdin"], input="\0".join(names), capture_output=True, text=True)
    return {name for name in r.stdout.split("\0") if name}


def voice_notes(root, docs):
    """What keeps an object from having its next line in the voice of the last one."""
    said, used = spoken(root), set()
    for doc in docs.of("object"):
        own, names = voice_of(doc), said.get(doc.id, [])
        used |= {slug(n) for n in [*names, *([own] if own else [])]}
        if own and not where(own, root):
            yield doc.path, f"its `voice`, {own}, isn't on this computer or in the project, so no line can be made in it here"
        if names and "voice" not in doc.data:
            yield doc.path, f"its published lines are in {' and '.join(names)}, and it has no `voice` that says so"
        for name in names:
            if where(name, root) == "only on this computer" and not named(name, profiles()).get("consented"):
                yield doc.path, f"its lines are in {name}, which is only on this computer. For git to have it: assetcraft voice-profile keep {slug(name)}"
    for p in saved_in(voices_in(root)):
        if slug(p["name"]) not in used | {slug(n) for names in said.values() for n in names}:
            yield Path(p["audio"]), f"nothing speaks in this voice. If it isn't wanted: assetcraft voice-profile delete {slug(p['name'])}"


def wrong_said(root, docs, objects):
    """Everything wrong in what the docs say, with the file it's in."""
    return [(doc.path, w) for doc in docs.all.values() for w in wrong_in(root, docs, doc)] + wrong_shown(root, docs, objects)


def wrong_in(root, docs, doc):
    """What's wrong in one doc."""
    style = () if doc.type == "scene" else STYLE  # a scene only shows things, so nothing is made to fit it
    data, known = doc.data, ("assetcraft", *(("id",) if doc.type != "project" else ()), "name", "description", *style, *FIELDS[doc.type])
    for key in data:
        if key not in known:
            whose = a_(doc.type) if doc.type != "project" else "the project"
            yield f"`{key}` isn't a field of {whose}. It has {', '.join(known)}. Anything more to say goes under the frontmatter"
    for key in ("name", "description"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            yield f"it needs a `{key}`, in words"
    for key in style:
        value = data.get(key)
        if key in data and (not value or not all(isinstance(v, str) for v in (value if isinstance(value, list) else [value]))):
            yield f"`{key}` is empty or isn't text" + (". A color goes in quotes, or YAML takes it for a comment: '#aabbcc'" if key == "colors" else "")
        elif value and key == "colors":
            yield from wrong_colors(root, value if isinstance(value, list) else [value])
    if "export" in data and "export" in known:
        text = data["export"]
        if not isinstance(text, str) or not text.strip():
            yield f"`export` is where the project loads things from, such as {EXAMPLE}"
        elif said := wrong_pattern(text, ("asset",) if doc.type == "object" else ("object", "asset")):
            yield f"`export` {said}"
    if "manifest" in data and "manifest" in known and (said := wrong_place(root, data["manifest"])):
        yield f"`manifest` {said}"
    if "destinations" in data and "destinations" in known:
        yield from wrong_destinations(docs)
        yield from (f"destination {e['id']}: `manifest` {said}" for e in listed(docs)
                    if isinstance(e, dict) and "id" in e and isinstance(e.get("manifest"), str) and (said := wrong_place(root, e["manifest"])))
    if doc.type == "object":
        inside = data.get("collections")
        if inside is not None and not isinstance(inside, list):
            yield "`collections` is a list, such as [collection:swamp]"
        for ref in inside if isinstance(inside, list) else []:
            yield from wrong_ref(docs, "collections", ref, "collection")
        if "voice" in data and not voice_of(doc):
            yield f"`voice` is the name of the saved voice it speaks in, as `assetcraft voice-profile list` has it, and it's {data['voice']!r}"
        yield from wrong_assets(root, docs, doc)
        if "packs" in data:
            yield from wrong_packs(doc)
        yield from wrong_states(doc)


def wrong_shown(root, docs, objects):
    """What's wrong in what the scenes and the states show. One of the wrong shape is told already."""
    those = [(d, d.path, "") for d in docs.of("scene")]
    those += [(s, d.path, "state " + s.id + ": ") for d in docs.of("object") for s in states_of(d)
              if not s.wrong and s.id not in [e["id"] for e in d.assets]]
    found = all_worked_out(root, docs, objects, [one for one, _, _ in those]) if those else []
    return [(path, start + w) for (_, path, start), out in zip(those, found) for w in out["wrong"]]


def wrong_colors(root, colors):
    if all(HEX.fullmatch(c) for c in colors):
        return
    if len(colors) > 1:
        yield "`colors` is one picture, or a list of hex colors such as '#aabbcc'"
    elif not (root / colors[0]).is_file():
        yield f"`colors` names {colors[0]}, which isn't there. It's a path from the project's folder"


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
        if e["id"] in seen:
            yield f"{name} is in it twice. Each asset of an object needs an ID of its own"
        seen.add(e["id"])
        cues = e.get("cues", {})
        if not isinstance(cues, dict) or not all(isinstance(k, str) and ID.fullmatch(k) and type(v) is int and v >= 0 for k, v in cues.items()):
            yield f"{name}: `cues` has a name for each moment, and the number of the frame it comes with, such as {{hit: 13}}"
        if "volume" in e and e.get("type") not in SOUNDS:
            yield f"{name} has a `volume`, which is only for sounds: {', '.join(SOUNDS)}"
        elif "volume" in e and not KINDS["volume"][0](e["volume"]):
            yield f"{name}: `volume`, how loud it is in the sound balance, {KINDS['volume'][1]}, and it has {e['volume']!r}"
        for key in ("light", "pivot"):
            if key in e and e.get("type") in SOUNDS:
                yield f"{name} has a `{key}`, which is only for what's seen"
        if "light" in e and not isinstance(e["light"], bool):
            yield f"{name}: `light`, whether it lights up what's behind it, is true or false, and it has {e['light']!r}"
        if "pivot" in e and not spot(e["pivot"]):
            yield f"{name}: `pivot` is the place in its own frame that it turns around, such as [32, 40], and it has {e['pivot']!r}"
        for ref in e["with"] if isinstance(e.get("with"), list) else [e["with"]] if "with" in e else []:
            yield from wrong_ref(docs, f"with` of `{name}", ref, "asset")
