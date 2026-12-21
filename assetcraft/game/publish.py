"""Puts a finished asset in the game, keeps what it's made from in the repository, and deletes its other versions."""
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from PIL import Image

from ..animation import overlay, sequence
from ..animation import takes as clips
from ..animation.export import game_sheet
from ..animation.takes import same_take, save_animation, sprite_of
from ..effects.effect import write_sheet
from ..effects.own import is_own
from ..shared.docs import list_in_doc, read
from ..shared.files import HOME, assets, digest, portable, size
from .clean import files_of, remove, show
from .made import SOUNDS, find, items, logged, type_of
from .sources import Keeper, home_of, originals, save_sequence

MOST = 1_000_000  # bytes of sources for one asset, without --big


def game_path(root, text, suffixes):
    path = Path(text).resolve()
    if not path.is_relative_to(root) or path.relative_to(root).parts[0] in (".git", ".assetcraft"):
        sys.exit(f"{text} isn't a place in the project. --to is the file it loads, such as art/troll-club.webp.")
    if path.suffix.lower() not in suffixes or path.is_dir():
        sys.exit(f"--to has to be a {' or '.join(suffixes)} file.")
    return path


def replaceable(root, path, new, before):
    """Never write over something that can't be had back: it's new, it's the version published before, or git has it."""
    if not path.exists() or digest(path) in (digest(new), before.get(str(path.relative_to(root)))):
        return
    name = str(path.relative_to(root))
    git = ["git", "-C", str(root)]
    tracked = subprocess.run([*git, "ls-files", "--error-unmatch", "--", name], capture_output=True).returncode == 0
    if not tracked or subprocess.run([*git, "status", "--porcelain", "--", name], capture_output=True, text=True, check=True).stdout:
        sys.exit(f"{name} is in the project already, and git doesn't have it as it is now, so replacing it would lose it. "
                 "Commit it first, or give another --to.")


def stage(root, item, to, a, here, large, made, before):
    """Make the game's files in `made`, and the sources in `here` and `large`. Returns what to record, and each file's place in the game."""
    folder = assets(root) / item.object
    if item.kind == "animation":
        path = game_path(root, to, [".webp"])
        game_sheet(f"{item.object}/{item.what}", made / path.name, path.relative_to(root))
        save_animation(root, f"{item.object}/{item.what}", here)
        return {}, {path: made / path.name}

    if item.kind == "overlay":
        work = overlay.WORK / root.name / item.object / item.what
        o = json.loads((work / "settings.json").read_text())
        moves = overlay.moves_of(item.object)
        if not (work / "made.json").is_file() or json.loads((work / "made.json").read_text()) != overlay.looks(moves):
            sys.exit(f"{item} was made before its animations last changed. Run `assetcraft overlay {item.object}`, and look at it again.")
        here.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "made.json", here / "made.json")
        for n, _ in enumerate(o["art"]):
            shutil.copyfile(work / f"art-{n}.png", here / f"art-{n}.png")
        (here / "settings.json").write_text(json.dumps({**o, "art": [f"art-{n}.png" for n, _ in enumerate(o["art"])]}, indent=1) + "\n")
        moves = [name.split("/")[1] for name, *_ in moves]
        point = o["kind"] == "point"
        files = {None: folder / f"{item.object}-{item.what}.json"} if point else {m: folder / f"{m}-{item.what}-sheet.webp" for m in moves}
        if not point and len(files) > 1 and "{move}" not in to:
            sys.exit(f"It has a sheet for each of {', '.join(moves)}, so put {{move}} in --to, such as art/{item.object}-{{move}}-{item.what}.webp.")
        out = {}
        for move, path in files.items():
            if not path.exists():
                sys.exit(f"{path.name} isn't there. Run `assetcraft overlay {item.object}`, and look at it again.")
            out[game_path(root, to.replace("{move}", move or ""), [path.suffix])] = path
        return {}, out

    if item.kind == "sequence":
        entry = logged(folder)[f"{item.what}.webp"]
        file, sheet = Path(entry.get("sequence", folder / f"{item.what}.yaml")), folder / f"{item.what}-sheet.webp"
        if not file.is_file() or not sheet.is_file():
            sys.exit(f"{file if sheet.is_file() else sheet} is gone, so {item} can't be published.")
        if entry.get("parts") != sequence.parts_of(file, yaml.safe_load(file.read_text())):
            sys.exit(f"It has changed since its sheet was made. Run `assetcraft sequence {portable(root, str(file))}`, and look at it again.")
        return {"animations": save_sequence(root, item, file, here), "sheet": entry.get("sheet")}, {game_path(root, to, [".webp"]): sheet}

    keeper = Keeper(root, folder, here, large)
    entry = logged(folder).get(item.path.name)
    if item.kind == "effect":
        path = game_path(root, to, [".webp"])
        how, side = {k: entry.get(k) for k in ("opts", "fps", "start", "seconds", "fade", "on")}, a.size or before.get("size")
        if how["on"]:
            here.mkdir(parents=True, exist_ok=True)
            # A frame of an animation is kept as a picture, since the animation can change.
            sprite = sprite_of(str(keeper.open(how["on"]) or how["on"]))
            sprite = sprite.crop(sprite.getbbox())
            # With a clear edge, or a square one would look like a picture whose background is still there.
            sprite.crop((-1, -1, sprite.width + 1, sprite.height + 1)).save(here / "sprite.png")
            how["on"], keeper.files = str(here / "sprite.png"), {"sprite.png": {"sha1": digest(here / "sprite.png")}}
        own = {}
        if is_own(entry["effect"]):
            if not (code := folder / entry["code"]).is_file():
                sys.exit(f"The code {item.path.name} was made with is gone. Preview it again, and publish that one.")
            own = {"code": Path(entry["effect"]).name}
            here.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(code, here / own["code"])
            keeper.files = {**keeper.files, own["code"]: {"sha1": digest(code)}}
        facts = write_sheet(entry["effect"], made / path.name, path.relative_to(root), code=here / own["code"] if own else None, size=side, **how)
        step = {k: v for k, v in entry.items() if k != "time"} | {"on": "sprite.png" if how["on"] else None, "sheet": facts} | own
        return {"file": item.path.name, "size": side, "recipe": [step], "files": keeper.files}, {path: made / path.name}

    steps = keeper.recipe(item.path.name)
    if not steps:
        print(f"note: nothing says how {item.path.name} was made, so it can be put back, and not made again")
    # The game's file is the sound or the picture itself, so there's no second copy.
    new = item.path
    if item.kind in SOUNDS:
        path = game_path(root, to, [item.path.suffix.lower()])
        if any(s.get("profile") for s in steps):
            print("note: its saved voice is only on this computer, in", HOME / "voices")
    elif (path := game_path(root, to, [".png", ".webp"])).suffix != item.path.suffix:
        new = made / path.name
        Image.open(item.path).save(new, **({"lossless": True, "method": 6, "exact": True} if path.suffix == ".webp" else {}))
    return {"file": item.path.name, "recipe": steps, "files": keeper.files}, {path: new}


def put(new, place):
    """A folder in the place of another, whole."""
    place.parent.mkdir(parents=True, exist_ok=True)
    if place.exists():
        shutil.rmtree(place)
    shutil.move(new, place)


def publish(root, a):
    item = find(root, a.what, a.kind)
    name = a.name or item.what
    if not re.fullmatch(r"[a-z0-9-]+", name):
        sys.exit("--as is one short name, such as growl-low.")
    if a.name and item.kind in ("animation", "overlay", "sequence"):
        sys.exit(f"--as is for a picture, an effect or a sound. Make this {item.kind} under the other name.")
    place = home_of(root, item.object, item.kind, name)
    before = json.loads((place / "source.json").read_text()) if (place / "source.json").exists() else {}
    if not a.to and "to" not in before:
        sys.exit("Say where the project loads it from, with --to, such as --to art/troll-club.webp.")
    to = str(Path(a.to).resolve() if a.to else root / before["to"])
    if "to" in before and to != str(root / before["to"]) and any((root / p).exists() for p in before["game"]):
        sys.exit(f"{item.object}/{name} is already in the project, as {before['to']}. To replace it, use that --to or none. "
                 "To have both, give this one its own name with --as. If it has moved, delete the old file first.")
    if a.size and item.kind != "effect":
        sys.exit("--size is only for an effect.")
    with tempfile.TemporaryDirectory() as tmp:
        here, large, made = (Path(tmp) / n for n in ("here", "large", "made"))
        for d in (here, large, made):
            d.mkdir()
        extra, files = stage(root, item, to, a, here, large, made, before)
        for path, new in files.items():
            replaceable(root, path, new, before.get("game", {}))
        # A sequence can only be made again with the animations it plays.
        also = []
        for played in extra.get("animations", []):
            object, what = played.split("/")
            kept = home_of(root, object, "animation", what)
            if not kept.exists():
                save_animation(root, played, Path(tmp) / f"also{len(also)}")
                also.append((played, Path(tmp) / f"also{len(also)}", kept))
            elif not same_take(clips.open_take(played)[0], kept):
                sys.exit(f"The sequence plays {played} as it is now, which isn't the published version. Publish that first.")
        today = datetime.date.today().isoformat()
        record = {"name": f"{item.object}/{name}", "kind": item.kind, "published": today, "to": str(Path(to).relative_to(root)), "from": item.what,
                  "game": {str(p.relative_to(root)): digest(new) for p, new in files.items()}, **{k: v for k, v in extra.items() if v}}
        (here / "source.json").write_text(json.dumps(record, indent=1) + "\n")
        for played, folder, _ in also:
            (folder / "source.json").write_text(json.dumps({"name": played, "kind": "animation", "published": today, "game": {}}, indent=1) + "\n")
        kept = [p for d in (here, *(f for _, f, _ in also)) for p in d.rglob("*") if p.is_file()]
        if sum(p.stat().st_size for p in kept) > MOST and not a.big:
            sys.exit(f"What it's made from is {size(kept)}, which git would keep for good:\n  " +
                     "\n  ".join(f"{p.name}, {size([p])}" for p in sorted(kept, key=lambda p: -p.stat().st_size)[:8]) +
                     "\nNothing was published. Ask the user, then add --big if that's fine.")
        added = size(kept)
        for path, new in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(new, path)
            print("in the project:", path.relative_to(root), size([path]))
        put(here, place)
        for played, folder, kept in also:
            put(folder, kept)
            print(f"{played}, which it plays, isn't published itself, so what it's made from is kept for the sequence")
        mine = originals(root, item.object, name)
        shutil.rmtree(mine, ignore_errors=True)  # of the version published before
        if any(large.iterdir()):
            put(large, mine)
            print(f"too large for the repository, so kept on this computer only: {', '.join(p.name for p in mine.iterdir())}, {size(list(mine.iterdir()))}")
    print(f"made from: {place.relative_to(root)}, {added}")
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(place / "source.json")]).returncode == 0:
        print("WARNING: git ignores .assetcraft/, so this won't be committed. Take it out of the repository's .gitignore.")
    kind = type_of(root, item)
    going = [item.path] if name != item.what else [*files_of(root, item.object, item.kind, item.what), *drawn_for(root, item, record)]
    # Code that was changed since the picked one was made isn't a version of it, but the start of another.
    going = [p for p in going if p.suffix != ".js" or any(digest(p) == digest(q) for q in place.rglob("*.js"))]
    gone, stay, room = remove(root, going)
    list_in_doc(root, item.object, name, kind)
    print(f"cleared away: {show(root, gone)}, {room}")
    print("to share it: commit what's in the project with .assetcraft/, and push")
    if stay:
        print(f"still here, since another draft is made from it: {show(root, stay)}")
    if name != item.what and (left := [i.path for i in items(root, item.object) if (i.kind, i.what) == (item.kind, item.what) and i.path]):
        print(f"still here, since this one has a name of its own: {show(root, left)}. `assetcraft clean {item.object}/{item.what} --yes` deletes them")


def drawn_for(root, item, record):
    """The pictures it was drawn from, with their other versions: those no doc has as an asset, and no model's finished ones but its own."""
    if not item.path:
        return []
    log_of, doc = logged(assets(root) / item.object), read(root).object(item.object)
    listed = {e["id"] for e in doc.assets} if doc else set()
    drawn = {Path(f).name for step in record.get("recipe", []) if step["kind"] in ("pixelate", "cutout", "repeat", "ui", "cut") for f in step["from"]}
    rough = {(i.kind, i.what) for i in items(root, item.object) if i.path and i.path.name in drawn and i.what not in listed
             and (log_of.get(i.path.name, {}).get("kind") in ("image", "cutout", "repeat") or i.what.startswith(f"{item.what}-"))}
    return [p for kind, what in rough for p in files_of(root, item.object, kind, what)]
