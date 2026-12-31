"""All of a game, as the page gets it: its collections and objects, and every asset with the files there are of it."""
import json
import os
import re
from pathlib import Path

import yaml
from PIL import Image

from ..animation.sequence import sequence_pictures
from ..game.export import pattern_of
from ..game.made import labels, logged, made_from_version
from ..project.assets import all_of, versions
from ..scenes.script import objects_in, wrong_in
from ..scenes.states import all_states, states_of
from ..scenes.timeline import alone, played
from ..shared.docs import HEX
from ..shared.files import drafts_in, kept_here
from ..shared.kept import home_of, homes
from .shown import animation_facts, cues_of, guessed, numbers_of, shown, take_of, worn_facts

BY_NAME = ("animation", "overlay", "sequence")  # these are published by their name, and the others by the version's file


def palette_of(root, over):
    """The colors that an object has to keep to: the nearest doc's that says any."""
    said = next((d.data["colors"] for d in reversed(over) if d.data.get("colors")), [])
    said = said if isinstance(said, list) else [said]
    if all(isinstance(c, str) and HEX.fullmatch(c) for c in said):
        return [c.lower() for c in said]
    try:
        colors = Image.open(root / str(said[0])).convert("RGBA").getcolors(1 << 24)
    except OSError:
        return []  # `assetcraft validate` says so
    found = [f"#{r:02x}{g:02x}{b:02x}" for _, (r, g, b, a) in sorted(colors, reverse=True) if a >= 128]
    return found if len(found) <= 256 else []


def finished_moves(root, object):
    """What each of its published animations needs to be played: what a published overlay was made for, whatever is being tried now."""
    return {d.name: animation_facts(d) for d in homes(root, object, "animation", "settings.json")}


def moves_facts(root, object):
    """The same for each as it is now, which an overlay that's being tried goes along with."""
    found = {}
    for path in drafts_in(root).glob(f"{object}/*-sheet.webp"):
        if take := take_of(root, f"{object}/{path.name.removesuffix('-sheet.webp')}"):
            found[path.name.removesuffix("-sheet.webp")] = take
    return finished_moves(root, object) | {move: animation_facts(folder) for move, folder in found.items()}


def worn_on(folder, asset, path, moves):
    """What an overlay's file is on, and what plays it: the animation, or its own sheet when it's on a still picture. `folder` has its settings."""
    on, said = path.stem.removesuffix(f"-{asset.id}"), still_under(folder)
    move = moves.get(on)
    return on, said.get("sheet") if said else move and (lambda w, h: worn_facts(move, w))


def still_under(folder):
    """The settings of an overlay that's on a still picture."""
    path = folder / "settings.json"
    said = json.loads(path.read_text()) if path.is_file() else {}
    return said if said.get("on") else None


def drafts_of(root, asset, log_of, moves):
    """Each version there is to choose from: its name, the file that's shown, what plays it, and the animation that an overlay's is for."""
    for path in versions(root, asset):
        sheet = path.with_name(f"{path.stem}-sheet.webp")
        entry, facts, on = log_of.get(path.name, {}), None, None
        if asset.kind == "animation":
            take = take_of(root, asset.name)
            facts = take and animation_facts(take)
        elif asset.kind == "overlay":
            on, facts = worn_on(kept_here("overlays", root) / asset.object / asset.id, asset, path, moves)
        else:
            facts = entry.get("sheet")
        if asset.kind in (*BY_NAME, "effect") and sheet.is_file():
            yield path.stem, sheet, facts, on
        else:
            yield path.stem, path, facts if path.stem.endswith("-sheet") else None, on  # a shine's sheet, which is the version itself


def published_of(root, asset, moves):
    """The same for the finished files. An overlay can have one for each animation."""
    record, step = asset.published, (asset.published.get("recipe") or [{}])[0]
    moves = finished_moves(root, asset.object) if asset.kind == "overlay" else moves
    for name in asset.files:
        path, facts, on = root / name, record.get("sheet") or step.get("sheet"), None
        if asset.kind == "animation":
            facts = animation_facts(home_of(root, asset.object, asset.kind, asset.id))
        elif asset.kind == "overlay":
            on, facts = worn_on(home_of(root, asset.object, asset.kind, asset.id), asset, path, moves)
        elif asset.kind == "effect" and not facts:
            facts = lambda w, h: guessed(w, h, step.get("fps"))  # noqa: E731
        yield path, facts, on


def place_for(root, docs, asset):
    """Where the project's copy of it goes once it's published, but for its ending. None when nothing says where."""
    pattern, _ = pattern_of(docs, {"name": asset.name, **(asset.published or {})})
    folders = (kept_here("overlays", root) / asset.object / asset.id, home_of(root, asset.object, "overlay", asset.id))
    still = next((s for f in folders if (s := still_under(f))), None) if asset.kind == "overlay" else None
    move = still["on"] if still else "<animation>"  # an overlay has a file for each of those
    return pattern and pattern.replace("{object}", asset.object).replace("{asset}", f"{move}-{asset.id}" if asset.kind == "overlay" else asset.id) \
        .replace("{move}", move)


def asset_of(root, docs, asset, log_of, moves, palette, names=None):
    """`names` are what each version is called, by its file's name."""
    key = f"{asset.object}/{asset.id}/{asset.type}"
    items = []

    def add(id, name, path, facts, on, **more):
        try:
            look = shown(path, facts)
        except (OSError, ValueError, KeyError, SystemExit):  # it's just being written, or it's gone
            return
        if look:
            if on:
                more["on"] = on
            said, steps = facts if isinstance(facts, dict) else {}, look.get("picture", {}).get("steps", [])
            if steps:
                more["numbers"] = numbers_of(said, steps)
            if cues := cues_of((asset.entry or {}).get("cues"), said, steps):
                more["cues"] = cues
            items.append({"id": f"{key}@{id}", "name": name, "file": path.relative_to(root).as_posix(), "stamp": str(path.stat().st_mtime_ns), **look, **more,
                          "off": [c for c in look["colors"] if c not in palette] if palette else []})

    if asset.published:
        files = list(published_of(root, asset, moves))
        for n, (path, facts, on) in enumerate(files):
            add(f"published-{n}" if n else "published", path.stem if len(files) > 1 else asset.id, path, facts, on, draft=False)
    for name, path, facts, on in drafts_of(root, asset, log_of, moves) if asset.drafts else ():
        pick = asset.name if asset.kind in BY_NAME else next(
            str(p.relative_to(root)) for p in asset.drafts if p.stem == name)
        file, called = Path(pick).name, {}
        if asset.kind not in BY_NAME and (names or {}).get(file):  # there's only one draft of those at a time
            called["label"] = names[file]
            if source := made_from_version(drafts_in(root) / asset.object, file, log_of, names):
                called["from"] = source
        add(path.name, asset.id if asset.kind in ("animation", "sequence") else name, path, facts, on, draft=True, pick=pick, **called)
    cues = (asset.entry or {}).get("cues")
    return {"id": key, "object": asset.object, "name": asset.id, "type": asset.type, "kind": asset.kind, "status": asset.status, "listed": bool(asset.entry),
            "hasDrafts": bool(asset.drafts), "cues": sorted(map(str, cues)) if isinstance(cues, dict) else [],
            "moments": cues if isinstance(cues, dict) else {}, "volume": asset.volume, **asset.shown,
            "description": str((asset.entry or {}).get("description") or ""), "items": items,
            **related(root, asset, log_of), "to": place_for(root, docs, asset)}


def related(root, asset, log_of):
    """The assets its doc says it goes with, those it's made from, and where an overlay without art of its own is, for what follows it."""
    said = (asset.entry or {}).get("with") or []
    said = [ref.removeprefix("object:").replace("#", "/") for ref in (said if isinstance(said, list) else [said]) if isinstance(ref, str)]
    out = {"with": said, "from": sorted(made_from(root, asset, log_of))}
    if asset.kind == "overlay":
        places = [("draft", p) for p in asset.drafts] + [("published", root / name) for name in asset.files]
        points = {state: json.loads(p.read_text()) for state, p in places if p.suffix == ".json" and p.is_file()}
        out |= {"points": points} if points else {}
    return out


def made_from(root, asset, log_of):
    """The other assets that a sequence plays, or that an animation starts from."""
    what = asset.id
    if asset.kind == "animation":
        take = take_of(root, asset.name) if asset.drafts else home_of(root, asset.object, asset.kind, what)
        settings = take / "settings.json" if take else None
        named = [json.loads(settings.read_text()).get("sprite") or ""] if settings and settings.is_file() else []
    elif asset.kind == "sequence":
        folders = (drafts_in(root) / asset.object, home_of(root, asset.object, "sequence", what))
        file = next((p for d in folders if (p := d / f"{what}.yaml").is_file()), None)
        try:
            spec = yaml.safe_load(file.read_text()) if file else {}
            named = [t[key] for t, key in sequence_pictures(spec)] + [t["animation"] for t in spec.get("things", []) if "animation" in t]
        except (yaml.YAMLError, AttributeError, TypeError):  # it's just being written
            named = []
    else:
        named = []
    for text in named:
        if re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+(\.js|@\d+)?", text):  # an animation, one frame of it, or an effect of the game's own
            yield re.sub(r"(\.js|@\d+)$", "", text)
        elif (entry := log_of.get(Path(text).name)) and entry.get("what"):
            yield f"{asset.object}/{entry['what']}"


def assets_in(root, objects, docs, only=None):
    """Every asset of these objects, or of those that are named, as the page gets them."""
    out = []
    for o in objects:
        if only is None or o.id in only:
            folder = drafts_in(root) / o.id
            log_of, moves, palette, names = logged(folder), moves_facts(root, o.id), palette_of(root, docs.over(o.doc)), labels(folder)
            out += [asset_of(root, docs, x, log_of, moves, palette, names) for x in o.assets]
    return out


def state_of(root, object, state, stock, states):
    """One of an object's states, with all that's needed to play it by itself, with the newest drafts."""
    said = state.id.replace("-", " ")
    return {"ref": state.ref, "id": state.id, "object": state.object, "name": f"{object['name']} {said}", "short": said, "description": state.description,
            "uses": sorted(state.uses), "pieces": state.pieces if not state.wrong else [], "newest": alone(root, state, stock, states)}


def scene_of(root, doc, stock, states):
    """A scene with all that's needed to play it, with the newest drafts."""
    said = None if any(wrong_in(doc.data)) else {k: doc.data[k] for k in ("size", "repeat", "objects", "script") if k in doc.data}
    return {"ref": doc.ref, "id": doc.id, "name": doc.name, "description": str(doc.data.get("description") or ""), "doc": said,
            "uses": sorted(objects_in(doc, states)), "newest": played(root, doc, stock, states)}


# docqet:implements capability:compare-assets-on-boards
# docqet:tradeoff tradeoff:nothing-published-on-canvas
def game_of(root):
    docs, objects = all_of(root)
    out = {"name": docs.project.name if docs.project else root.name,
           "collections": [{"id": d.id, "name": d.name} for d in docs.of("collection")],
           "objects": [], "assets": [], "wrong": len(docs.wrong)}
    for o in objects:
        out["objects"].append({"id": o.id, "name": o.doc.name if o.doc else o.id.replace("-", " ").capitalize(),
                               "description": str(o.doc.data.get("description") or "") if o.doc else "", "doc": bool(o.doc),
                               "collections": [c.id for c in docs.collections_of(o.doc)], "palette": palette_of(root, docs.over(o.doc))})
    out["assets"] = assets_in(root, objects, docs)
    states, said = all_states(docs), {o["id"]: o for o in out["objects"]}
    out["states"] = [state_of(root, said[o.id], s, out["assets"], states) for o in objects if o.doc for s in states_of(o.doc)]
    out["scenes"] = [scene_of(root, d, out["assets"], states) for d in docs.of("scene")]
    return out


def stamp_of(root):
    """Different whenever something the page shows has changed."""
    home, found = root / ".assetcraft", []
    for folder, _, names in os.walk(home):
        for name in names:
            path = os.path.join(folder, name)
            try:
                at = os.stat(path)
            except OSError:
                continue
            found.append((path, at.st_mtime_ns, at.st_size))
    return hash(tuple(sorted(found)))
