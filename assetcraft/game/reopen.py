"""Brings an accepted asset back to .assets/, from what's kept of it, to change it."""
import copy
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from ..animation import overlay, scene
from ..animation.export import finish
from ..animation.takes import home, takes
from ..effects.effect import make_previews
from ..effects.own import copy_codes, kept_in, put_back
from ..shared.files import asset_folder, free_name, log, repo
from .made import KINDS, PICTURES, Item, logged
from .sources import digest, home_of, load_animation, originals, records, same_take, save_scene


def same_file(path, blob):
    """The same bytes, or a picture with the same pixels."""
    if path.read_bytes() == blob:
        return True
    if path.suffix.lower() not in PICTURES:
        return False
    a, b = (Image.open(io.BytesIO(x)).convert("RGBA") for x in (path.read_bytes(), blob))
    return a.size == b.size and a.tobytes() == b.tobytes()


def as_made(path, suffix):
    """The game's file, as the kind of file it was before."""
    if path.suffix == suffix or path.suffix.lower() not in PICTURES:
        return path.read_bytes()
    out = io.BytesIO()
    Image.open(path).save(out, "PNG" if suffix == ".png" else suffix[1:].upper())
    return out.getvalue()


def as_it_was(root, folder, thing, path):
    """Whether a scene's file in .assets/ is the accepted one, with its pictures where they were then."""
    if not path.is_file():
        return False
    with tempfile.TemporaryDirectory() as tmp:
        try:
            save_scene(root, Item(thing, "scene", folder.name), path, Path(tmp))
        except (OSError, KeyError, TypeError, yaml.YAMLError, SystemExit):
            return False
        now, then = ({str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file() and p.name != "source.json"} for d in (Path(tmp), folder))
        return now == then


def put_file(folder, name, blob):
    """Into .assets/, beside whatever has the same name there."""
    path = folder / name
    if not path.exists() or not same_file(path, blob):
        path = free_name(folder, path.stem, path.suffix)
        path.write_bytes(blob)
    return path


def reopen(root, folder, record):
    thing, what = record["name"].split("/")
    kind, to = record["kind"], asset_folder(thing)
    if (folder.parents[1] / "plan.md").is_file() and not (to / "plan.md").exists():
        shutil.copyfile(folder.parents[1] / "plan.md", to / "plan.md")
    print(f"\n{kind} {record['name']}, accepted {record['accepted']}" + (f", in the game as {record['to']}" if "to" in record else ""))

    if kind == "animation":
        s, frames = load_animation(folder)
        name = record["name"]
        have = takes(name)
        number = next((n for n in reversed(have) if same_take(root, name, n, folder)), None)
        d = home(name) / str(number or (have[-1] + 1 if have else 1))
        if number is None:
            d.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / "sprite.png", d / "sprite.png")
            np.save(d / "drawings.npy", frames)
            copy_codes(s["effects"], folder, d)
        for effect, code in kept_in(folder, s["effects"]).items():
            if not (root / ".assets" / effect).exists():
                put_back(effect, code)
        return finish(d, s, frames)

    if kind == "overlay":
        work = overlay.WORK / root.name / thing / what
        o = json.loads((folder / "settings.json").read_text())
        arts = [(folder / a).read_bytes() for a in o["art"]]
        o["art"] = [str(work / a) for a in o["art"]]
        if (work / "settings.json").exists():
            now = json.loads((work / "settings.json").read_text())
            mine = [work / f"art-{n}.png" for n, _ in enumerate(now["art"])]
            if {**now, "art": 0} == {**o, "art": 0} and [p.read_bytes() for p in mine if p.exists()] == arts:
                o["art"] = [str(p) for p in mine]
            else:
                sys.exit(f"{record['name']} has been changed here since, and this would lose that. To drop it: assetcraft overlay {record['name']} --remove")
        if not (moves := overlay.moves_of(thing)):
            sys.exit(f"An overlay needs the animations it goes on. `assetcraft reopen {thing}` brings back those that are accepted, and then this.")
        work.mkdir(parents=True, exist_ok=True)
        for path, blob in zip(o["art"], arts):
            Path(path).write_bytes(blob)
        Image.fromarray(moves[0][3]).save(work.parent / "start.png")
        overlay.make(thing, what, o, moves, overlay.origins(moves))
        return print("its art, to change: " + ", ".join(o["art"])) if o["art"] else None

    if kind == "scene":
        file = to / f"{folder.name}.yaml"
        files = [] if as_it_was(root, folder, thing, file) else [p for p in folder.rglob("*") if p.is_file() and p.name != "source.json"]
        if taken := [p for f in files if (p := to / f.relative_to(folder)).exists() and p.read_bytes() != f.read_bytes()]:
            sys.exit(f"{', '.join(str(p.relative_to(root)) for p in taken)} has been changed here since, and this would lose that. Move it away first.")
        if missing := [n for n in record.get("animations", []) if not takes(n)]:
            sys.exit(f"It plays {', '.join(missing)}. Reopen {'that' if len(missing) == 1 else 'those'} first.")
        for f in files:
            path = to / f.relative_to(folder)
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, path)
        for n in record.get("animations", []):
            other, move = n.split("/")
            if (kept := home_of(root, other, "animation", move)).exists() and not same_take(root, n, None, kept):
                print(f"note: {n} isn't as it was accepted, so the scene isn't either")
        print("the scene's file:", file)
        return scene.make(file)

    steps = record.get("recipe", [])
    if kind == "effect":
        e, on = steps[0], str(folder / "sprite.png") if steps[0].get("on") else None
        same = ("effect", "opts", "fps", "start", "seconds", "fade")
        effect = e["effect"]
        if e.get("code"):  # it can have another name here, if the code under its own has changed
            effect, same = put_back(effect, folder / e["code"]), same[1:]

        def code(place, entry):
            return digest(place / entry["code"]) if entry.get("code") else None

        for name, made in logged(to).items():
            if (made.get("what") == what and (to / name).exists() and all(made.get(k) == e.get(k) for k in same)
                    and made["kind"] == "effect" and code(to, made) == code(folder, e)):
                return print(to / name, "is here already")
        return make_previews([effect], record["name"], **{k: e.get(k) for k in ("opts", "fps", "start", "seconds", "fade")}, on=on)

    blobs = {}
    for name in record.get("files", {}):
        path = next((p for p in (folder / name, originals(root, thing, what) / name) if p.is_file()), None)
        if path:
            blobs[name] = path.read_bytes()
        else:
            print(f"note: {name}, which it was made from, isn't on this computer. Its prompt and seed below make it again")
    (game, sha1), = record["game"].items()
    if not (root / game).is_file():
        sys.exit(f"{game} is gone from the game, and it was the only copy. Get it back from git, or make it again: {json.dumps(steps)}")
    if digest(root / game) != sha1:
        print(f"note: {game} has changed since it was accepted")
    blobs[record["file"]] = as_made(root / game, Path(record["file"]).suffix)
    placed = {name: put_file(to, name, blob) for name, blob in blobs.items()}
    known = logged(to)
    for e in reversed(steps):
        e = copy.deepcopy(e)
        for key in ("from", "refs", "keep_mask", "palette"):
            def now(text):
                return str(placed[text].relative_to(root)) if text in placed else text
            if e.get(key):
                e[key] = [now(t) for t in e[key]] if isinstance(e[key], list) else now(e[key])
        e["file"] = placed[e["file"]].name if e["file"] in placed else e["file"]
        if e["file"] not in known:
            log(to, e)
        print("made with:", json.dumps({k: v for k, v in e.items() if v is not None and k not in ("time", "what")}))
    print(placed[record["file"]])


def reopen_all(a):
    root = repo()
    thing, _, what = a.what.partition("/")
    found = [(f, r) for f, r in records(root, thing) if what in ("", f.name) and a.kind in (None, r["kind"])]
    if not found:
        sys.exit(f"No {a.what} is accepted here. `assetcraft accept` lists what is.")
    if what and len(found) > 1:
        sys.exit(f"{a.what} is {' and '.join(r['kind'] for _, r in found)}. Say which with --kind.")
    # The animations first, since overlays and scenes need them. One that starts from a frame of another needs nothing: it has its own sprite.
    failed = False
    for folder, record in sorted(found, key=lambda f: KINDS.index(f[1]["kind"])):
        try:
            reopen(root, folder, record)
        except SystemExit as e:  # the others can still come back
            print(e)
            failed = True
    sys.exit(failed)
