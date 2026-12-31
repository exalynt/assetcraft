"""Which of an object's small sounds load together, as `packs` in its doc says.

upload.py goes by it for a bucket, and the manifest has what it says of each sound, as `group`, for whatever packs the project's own files, such as
the example's build.mjs. So the two pack the same ones together.
"""
import re
from fnmatch import fnmatchcase

from .docs import ID, TYPES_OF, entry_of
from .files import files_told

PACKED = ("sfx", "voice")  # music is played while it loads, so it's never in a pack
NAMES = re.compile(r"[a-z0-9*-]+")  # an asset's ID, or a pattern that's for several, such as good-*


# docqet:implements capability:pack-small-sounds
def group_of(doc, id, type):
    """The pack that a sound is said to be in, by its ID. None when its doc has no `packs`, so that it goes with all of its object's others, and False
    when it's a file of its own."""
    if type not in PACKED:
        return False
    if not doc or "packs" not in doc.data:
        return None
    return next((p["id"] for p in packs_in(doc) if has(p, id)), False)


def group_for(doc, record):
    """The same for one that's published, by its record."""
    id, type = record["name"].split("/")[1], TYPES_OF[record["kind"]][0]
    entry = entry_of(doc, id, type)
    return group_of(doc, id, entry["type"] if entry else type)


def packs_in(doc):
    """Those that are right enough to go by."""
    said = doc.data.get("packs")
    return [p for p in said if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("sounds"), list)] if isinstance(said, list) else []


def has(pack, id):
    return any(isinstance(name, str) and fnmatchcase(id, name) for name in pack["sounds"])


def sounds_in(doc):
    return [e["id"] for e in doc.assets if e.get("type") in PACKED]


def wrong_packs(doc):
    """What's wrong with `packs`."""
    said = doc.data["packs"]
    if said is False:
        return
    if not isinstance(said, list) or not said:
        yield "`packs` is a list of which sounds load together, each with an `id` and its `sounds`, or false to have none of them packed"
        return
    ids, sounds, first = set(), sounds_in(doc), {}
    for n, p in enumerate(said, 1):
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not ID.fullmatch(p["id"]):
            yield f"pack {n} needs an `id`: lowercase words joined by hyphens, such as up-front"
            continue
        name = f"pack {p['id']}"
        if odd := [str(k) for k in p if k not in ("id", "sounds")]:
            yield f"{name} has {', '.join(odd)}, which isn't one of id, sounds"
        if p["id"] in ids:
            yield f"{name} is in it twice"
        ids.add(p["id"])
        names = p.get("sounds")
        if not isinstance(names, list) or not names or not all(isinstance(s, str) and NAMES.fullmatch(s) for s in names):
            yield f"{name} needs its `sounds`, a list of their IDs, or of patterns such as good-*"
            continue
        if lost := [s for s in names if not any(fnmatchcase(id, s) for id in sounds)]:
            yield f"{name} has {files_told(lost)}, and no sound effect or voice of this object is called that"
        both = {}
        for id in (id for id in sounds if has(p, id)):
            if first.setdefault(id, p["id"]) != p["id"]:
                both.setdefault(first[id], []).append(id)
        yield from (f"{files_told(those)} {'is' if len(those) == 1 else 'are'} in {name} and in {other}. A sound can only be in one"
                    for other, those in both.items())


def packs_without(doc, id):
    """What `packs` says once this sound is gone from the doc: without whatever was only for that one. None when it says the same."""
    sounds, left = [s for s in sounds_in(doc) if s != id], []
    if not isinstance(doc.data.get("packs"), list) or len(packs_in(doc)) != len(doc.data["packs"]):
        return None
    for p in packs_in(doc):
        names = [s for s in p["sounds"] if not isinstance(s, str) or not fnmatchcase(id, s) or any(fnmatchcase(other, s) for other in sounds)]
        if names:
            left.append(p | {"sounds": names})
    return None if left == doc.data["packs"] else left or False  # with none left, the others still aren't packed
