"""One file with all that a project's code needs to load what's published: where each file is, how its sheet is cut, and when each frame is shown.

`manifest` in project.md says where it goes, and a destination can have one of its own, with where its files are. It has only what git has, so it's the
same on every computer: what's in a bucket goes by the records, and no bucket is asked.
"""
import json
import os
import re
from dataclasses import replace
from pathlib import Path

from ..canvas.game import asset_of
from ..canvas.shown import animation_facts
from ..game.export import exports_of, keys_in, may_go, pattern_of, places
from ..game.made import AUDIO
from ..scenes.scene import all_worked_out
from ..scenes.script import named
from ..scenes.states import all_states
from ..shared.bucket import address
from ..shared.destinations import destinations
from ..shared.files import repo
from ..shared.kept import LOCAL, homes, packed_in
from ..shared.packs import PACKED, group_of
from .assets import all_of
from .show import built, how_it_goes, with_damage

EXAMPLE = "src/assets.json"
MOST = 5  # states that it says something of, after a command that was for something else
FIRST = '{\n "assetcraft": "manifest"'
OURS = re.compile(r'\s*\{\s*"assetcraft"\s*:\s*"manifest"')  # it's not the project's own, also laid out by a formatter, or with a conflict of git's further on


# docqet:implements rule:hand-changes-not-lost
def wrong_place(root, text):
    """What's wrong with a `manifest`."""
    if not isinstance(text, str) or not text.strip():
        return f"is a file for the project's code to read, such as {EXAMPLE}"
    path = root / text
    if path.suffix != ".json":
        return f"is {text}, and it has to be a .json file"
    if path.is_dir() or not may_go(root, path):
        return f"is {text}, which isn't a place in the project's repository, or it's in assetcraft's or git's own folder there"
    if path.is_file() and not OURS.match(path.read_text(encoding="utf-8", errors="replace")):
        return f"is {text}, and there's a file there that isn't assetcraft's. Give it another place"
    return None


def told(root, docs, objects, dest):
    """What it should say, and why of each state that isn't in it as its doc has it now, and of each asset that another's name keeps out."""
    path = root / dest.manifest
    try:
        before = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        before = {}
    before = {key: before.get(key) or {} for key in ("assets", "states")}
    assets, newest, hidden = assets_told(root, docs, objects, dest, before["assets"])
    states, late = states_told(root, docs, objects, assets, newest, before, dest)
    return {"assets": dict(sorted(assets.items())), "states": dict(sorted(states.items()))}, late | hidden


# docqet:implements rule:code-told-only-what-project-has
def assets_told(root, docs, objects, dest, before):
    """Each asset that there's a copy of, by its name, the names of those whose copy is the version that's published, and those that have the name of
    one that's in it."""
    out, newest, hidden = {}, set(), {}
    for o in objects:
        moves = {d.name: animation_facts(d) for d in homes(root, o.id, "animation", "settings.json")}
        for x in sorted((x for x in o.assets if x.published), key=lambda x: not x.entry):  # when two have one name, it's the one in the doc
            copies = exports_of(root, docs, x.published, dest)["to"]
            if not copies:
                continue
            if x.name in out:
                hidden[f"{x.name}, the {x.type},"] = f"{out[x.name]['type']} {x.name} is in it by that name. Give one of them another"
                continue
            # What it says of a file is worked out from the finished one, which git may leave out.
            if all(how == "same" for how in copies.values()) and all((root / f).is_file() for f in x.files):
                out[x.name] = facts_of(root, docs, x, moves, dest)
                newest.add(x.name)
            elif x.name in before:  # the project still has the one from before
                out[x.name] = with_group(with_volume(before[x.name], x.volume), docs, x)
    return out, newest, hidden


# docqet:implements rule:state-given-whole
def states_told(root, docs, objects, assets, newest, before, dest):
    """Each state, by its name, with what `show --json --published` says of how its pieces go together. It's all of one or nothing of it: when a piece
    isn't there as it's published, the state is as it was before, as long as the project still has all of that."""
    states, late, ready = {s.name: s for s in all_states(docs).values()}, {}, []
    published = {x.name for o in objects for x in o.assets if x.published}
    for name, state in states.items():
        if state.wrong:
            late[name] = "it isn't right in its doc"
        elif gone := sorted(state.assets - published):
            late[name] = f"{' and '.join(gone)} {'is' if len(gone) == 1 else 'are'}n't published"
        elif old := sorted(state.assets - newest):
            late[name] = f"{'the project' if dest.id == LOCAL else dest.id} doesn't have {' and '.join(old)} as published. Run: assetcraft export"
        else:
            ready.append(state)
    # Without the drafts, which are only on this computer.
    finished = [replace(o, assets=[replace(x, drafts=[]) for x in o.assets if x.published]) for o in objects]
    found = {}
    for state, out in zip(ready, all_worked_out(root, docs, finished, ready, "published") if ready else []):
        lost = [p["follows"] for p in out.get("pieces", []) if "follows" in p and not p.get("place") and not p["sound"]]
        if out["wrong"] or lost:
            late[state.name] = out["wrong"][0] if out["wrong"] else f"where {lost[0]} is on its first piece isn't known"
        else:
            found[state.name] = state_facts(state, out["pieces"], assets)
    for name in late:
        if (old := before["states"].get(name)) and all(
                a in assets and but_said(assets[a]) == but_said(before["assets"].get(a)) for a in assets_of_state(old)):
            found[name] = old | {"pieces": [as_loud(p, before["assets"].get(p["asset"]) or {}, assets[p["asset"]]) for p in old["pieces"]]}
    return found, late


def with_volume(said, volume):
    return {k: v for k, v in said.items() if k != "volume"} | ({"volume": volume} if volume != 1 else {})


def with_group(said, docs, x):
    """With the pack that a sound is meant for, or false when it's meant for none. Without `packs` in its doc, nothing is said of it."""
    group = group_of(docs.object(x.object), x.id, x.type)
    return {k: v for k, v in said.items() if k != "group"} | ({"group": group} if x.type in PACKED and group is not None else {})


def as_loud(piece, before, now):
    """A piece of a state that's as it was before, with its sound as loud as the balance has it now. At 0, what the state said of it is lost."""
    was, volume = before.get("volume", 1), now.get("volume", 1)
    return piece if was == volume else with_volume(piece, round((piece.get("volume", 1) / was if was else 1) * volume, 3))


def state_facts(state, told, assets):
    """Its pieces by the names of their assets, whose files and frames are in `assets`."""
    names = [named(p["shows"]) for p in state.pieces]
    frames = assets[names[0]].get("sheet", {}).get("frames")
    pieces = [{"asset": name} | {k: v for k, v in how_it_goes(state, n, told, frames, assets[name].get("volume", 1)).items() if v is not None}
              for n, name in enumerate(names)]
    for p in pieces:
        if "follows" in p:  # its `points` have where it is all the time, and not only when it comes on
            p["follows"] = f"{names[0].partition('/')[0]}/{p['follows']}"
            p.pop("place", None)
    return {"loop": told[0]["loop"], **({"ms": sum(ms for _, ms in frames)} if frames else {}), "pieces": pieces}


def but_said(facts):
    """All of an asset but what its doc alone says, such as how loud it is, which says nothing of whether the project still has the same file."""
    return facts and {k: v for k, v in facts.items() if k not in ("volume", "group", "light", "pivot")}


def assets_of_state(said):
    return {p[k] for p in said["pieces"] for k in ("asset", "follows") if k in p}


def files_at(root, docs, record, dest):
    """How code finds each finished file: by its path from the manifest's folder, or by its address."""
    if dest.bucket:
        return {finished: address(dest, key) for key, finished in keys_in(dest, record).items()}
    folder = (root / dest.manifest).parent
    return {finished: os.path.relpath(root / name, folder).replace(os.sep, "/")
            for name, finished in places(root, record, pattern_of(docs, record, dest)[0]).items()}


# docqet:gap gap:larger-sequence-not-placed-for-code
def facts_of(root, docs, x, moves, dest):
    """All that code needs of one asset, as `show --json` says it, with its files as `files_at` has them."""
    to = files_at(root, docs, x.published, dest)
    out, step = {"type": x.type, **x.shown}, (x.published.get("recipe") or [{}])[0]
    if all(Path(f).suffix.lower() in AUDIO for f in to):
        pack = packed_in(x.published, dest.id, group_of(docs.object(x.object), x.id, x.type)) if dest.packs else None
        file = {"pack": address(dest, pack["pack"]), "at": pack["at"], "bytes": pack["bytes"]} if pack else {"file": next(iter(to.values()))}
        return with_group(with_volume(out | file, x.volume), docs, x)
    if all(f.endswith(".json") for f in to):  # where a spot is in each frame, and no picture
        return out | {"points": next(iter(to.values()))}
    items = asset_of(root, docs, replace(x, drafts=[]), {}, moves, [])["items"]
    found = {item["file"]: said for item, said in zip(items, with_damage(x, [built(item, to) for item in items]))}
    files = {f: {"file": name} | {k: v for k, v in found.get(f, {}).items() if k in ("sheet", "cues", "damage") and v} for f, name in to.items()}
    if x.kind == "overlay":
        on = {item["file"]: item.get("on") for item in items}
        for item in items:
            if starts := versions_in(item):
                files[item["file"]]["versions"] = starts
        return out | {"on": {on.get(f) or Path(f).stem.removesuffix(f"-{x.id}"): said for f, said in files.items()}}
    under = step.get("over") or x.published.get("over")
    over = {"over": f"{x.object}/{under}"} if under else {}  # a layer that goes over that animation, frame for frame
    over |= {"spots": step["spots"]} if step.get("spots") else {}  # where each of a rig's spots is, frame by frame
    return out | next(iter(files.values())) | ({"slices": step["slices"]} if step.get("slices") else {}) | over


def versions_in(item):
    """The first frame of each version of an overlay, which are one under the other in its sheet."""
    if not (p := item.get("picture")) or not p["steps"]:
        return None
    rows = -(-(max(cell for cell, _ in p["steps"]) + 1) // p["cols"])
    return [n * rows * p["cols"] for n in range(p["rows"] // rows)] if p["rows"] > rows else None


def text_of(said):
    """A line for each asset and each state, so that git shows which ones changed."""
    parts = []
    for key, each in said.items():
        lines = ",\n".join(f"  {json.dumps(name)}: {json.dumps(one, ensure_ascii=False)}" for name, one in each.items())
        parts.append(f' "{key}": {{\n{lines}\n }}' if lines else f' "{key}": {{}}')
    return ",\n".join([FIRST, *parts]) + "\n}\n"


def checked(root, docs, objects):
    """Each manifest that doesn't say what it should: its path and what that is. And why each state isn't in one as its doc has it, or an asset
    isn't at all."""
    stale, why = [], {}
    for dest in destinations(docs):
        if not dest.manifest or wrong_place(root, dest.manifest):
            continue
        path = root / dest.manifest
        said, late = told(root, docs, objects, dest)
        now = text_of(said)
        if not says(path, now) if path.is_file() else any(said.values()):
            stale.append((path, now))
        for name, reason in late.items():
            why.setdefault(name, (reason, name in said["states"]))
    return stale, why


def says(path, now):
    """Whether it says that already, however a formatter laid it out."""
    try:
        return json.loads(path.read_text(encoding="utf-8")) == json.loads(now)
    except ValueError:
        return False


def without(late):
    """What to say of those."""
    return [f"{name} is as it was before in the manifest: {why}" if there else f"{name} isn't in the manifest: {why}" for name, (why, there) in late.items()]


# docqet:implements capability:describe-assets-for-code
def write_manifest(asked=False):
    """After anything that changes what they say. A project that has none is left alone. When it's `asked` for, it also says what's
    missing when there's nothing to write."""
    root = repo()
    docs, objects = all_of(root)
    if not (those := [d for d in destinations(docs) if d.manifest]):
        return
    for dest in those:
        if said := wrong_place(root, dest.manifest):
            print(f"the manifest{'' if dest.id == LOCAL else f' of {dest.id}'} isn't written: `manifest` in {docs.project.path.relative_to(root)} {said}")
    stale, late = checked(root, docs, objects)
    for path, now in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(now, encoding="utf-8")
        print("the manifest:", path.relative_to(root))
    if stale or asked:
        for said in without(late)[:MOST]:
            print("  " + said)
        if len(late) > MOST:
            print(f"  and {len(late) - MOST} more, which `assetcraft validate` says")
