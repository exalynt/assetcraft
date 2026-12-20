"""All of a game, as the page gets it: its collections, groups and objects, and every asset with the files there are of it."""
import json
import os
import re
from collections import Counter
from pathlib import Path

from PIL import Image

from ..game.made import logged
from ..game.sources import home_of
from ..project.assets import all_of, versions
from ..shared.docs import HEX
from ..shared.files import assets
from .shown import animation_facts, guessed, shown, take_of, worn_facts

SOUNDS = ("sfx", "music", "voice")
BY_NAME = ("animation", "overlay", "sequence")  # these are accepted by their name, and the others by the version's file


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


def moves_facts(root, object):
    """What each of its animations needs to be played, as it is now: what an overlay goes along with."""
    found = {p.parent.name: p.parent for p in (assets(root) / object / "animation").glob("*/settings.json")}
    for path in assets(root).glob(f"{object}/*-sheet.webp"):
        if take := take_of(root, f"{object}/{path.name.removesuffix('-sheet.webp')}"):
            found[path.name.removesuffix("-sheet.webp")] = take
    return {move: animation_facts(folder) for move, folder in found.items()}


def drafts_of(root, asset, log_of, moves):
    """Each version there is to choose from: its name, the file that's shown, what plays it, and the file or name to accept it by."""
    for path in versions(root, asset):
        sheet = path.with_name(f"{path.stem}-sheet.webp")
        entry, facts = log_of.get(path.name, {}), None
        if asset.kind == "animation":
            take = take_of(root, asset.name)
            facts = take and animation_facts(take)
        elif asset.kind == "overlay":
            move = moves.get(path.stem.removesuffix(f"-{asset.id}"))
            facts = move and (lambda w, h, move=move: worn_facts(move, w))
        else:
            facts = entry.get("sheet")
        if asset.kind in (*BY_NAME, "effect") and sheet.is_file():
            yield path.stem, sheet, facts
        else:
            yield path.stem, path, facts if path.stem.endswith("-sheet") else None  # a shine's sheet, which is the version itself


def accepted_of(root, asset, moves):
    """The same for the game's own files. An overlay can have one for each animation."""
    record, step = asset.accepted, (asset.accepted.get("recipe") or [{}])[0]
    for name in asset.files:
        path, facts = root / name, record.get("sheet") or step.get("sheet")
        if asset.kind == "animation":
            facts = animation_facts(home_of(root, asset.object, asset.kind, asset.id))
        elif asset.kind == "overlay":
            before, _, after = record["to"].partition("{move}")
            move = moves.get(name[len(before):len(name) - len(after)]) if after else next(iter(moves.values()), None)
            facts = move and (lambda w, h, move=move: worn_facts(move, w))
        elif asset.kind == "effect" and not facts:
            facts = lambda w, h: guessed(w, h, step.get("fps"))  # noqa: E731
        yield path, facts


def place_for(asset, used):
    """Where the game could load it from, named as most of its other files are."""
    ways = Counter(way for object, id, type, to in used if (type in SOUNDS) == (asset.type in SOUNDS) and (way := way_of(object, id, to)))
    way = ways.most_common(1)[0][0] if ways else "art/{object}-{asset}"
    ending = next((p.suffix for p in asset.drafts if p.suffix != ".js"), ".webp") if asset.kind not in (*BY_NAME, "effect") else ".webp"
    move = "-{move}" if asset.kind == "overlay" and len([p for p in asset.drafts if p.name.endswith("-sheet.webp")]) > 1 else ""
    if asset.id.startswith(asset.object):  # no toad-toad
        way = way.replace("{object}-{asset}", "{asset}")
    return way.replace("{object}", asset.object).replace("{asset}", asset.id) + move + ending


def way_of(object, id, to):
    """How a file is named, such as art/{object}/{asset}. None when it isn't after its asset."""
    path = Path(to)
    if id not in path.stem:
        return None
    name = path.stem.replace(id, "{asset}", 1).replace(object, "{object}", 1)
    return Path(*("{object}" if part == object else part for part in path.parent.parts), name).as_posix()


def asset_of(root, asset, log_of, moves, palette, used):
    key = f"{asset.object}/{asset.id}/{asset.type}"
    items = []

    def add(id, name, path, facts, **more):
        try:
            look = shown(path, facts)
        except (OSError, ValueError, KeyError, SystemExit):  # it's just being written, or it's gone
            return
        if look:
            items.append({"id": f"{key}@{id}", "name": name, "file": path.relative_to(root).as_posix(), "stamp": str(path.stat().st_mtime_ns), **look, **more,
                          "off": [c for c in look["colors"] if c not in palette] if palette else []})

    if asset.accepted:
        files = list(accepted_of(root, asset, moves))
        for n, (path, facts) in enumerate(files):
            add(f"accepted-{n}" if n else "accepted", path.stem if len(files) > 1 else asset.id, path, facts, draft=False)
    for name, path, facts in drafts_of(root, asset, log_of, moves) if asset.drafts else ():
        pick = asset.name if asset.kind in BY_NAME else next(
            str(p.relative_to(root)) for p in asset.drafts if p.stem == name)
        add(path.name, asset.id if asset.kind in ("animation", "sequence") else name, path, facts, draft=True, pick=pick)
    to = asset.accepted["to"] if asset.accepted else None
    return {"id": key, "object": asset.object, "name": asset.id, "type": asset.type, "kind": asset.kind, "status": asset.status,
            "working": bool(asset.drafts), "description": str((asset.entry or {}).get("description") or ""), "items": items,
            "to": to or (place_for(asset, used) if asset.drafts else None), "inGame": bool(to)}


def game_of(root):
    docs, objects = all_of(root)
    used = [(o.id, x.id, x.type, x.accepted["to"]) for o in objects for x in o.assets if x.accepted]
    out = {"name": root.name, "collections": [{"id": d.id, "name": d.name} for d in docs.of("collection")],
           "groups": [{"id": d.id, "name": d.name, "kind": str(d.data.get("kind") or "group")} for d in docs.of("group")],
           "objects": [], "assets": [], "wrong": len(docs.wrong)}
    for o in objects:
        over, palette = docs.collection_of(o.doc), palette_of(root, docs.over(o.doc))
        out["objects"].append({"id": o.id, "name": o.doc.name if o.doc else o.id.replace("-", " ").capitalize(), "collection": over and over.id,
                               "groups": [g.id for g in docs.groups_of(o.doc)], "palette": palette})
        log_of, moves = logged(assets(root) / o.id), moves_facts(root, o.id)
        out["assets"] += [asset_of(root, x, log_of, moves, palette, used) for x in o.assets]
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
            if name == "source.json":  # and the game's own files that it names
                for text in json.loads(re.sub(r"^\s*$", "{}", Path(path).read_text())).get("game", {}):
                    if (file := root / text).is_file():
                        found.append((text, file.stat().st_mtime_ns, 0))
    return hash(tuple(sorted(found)))
