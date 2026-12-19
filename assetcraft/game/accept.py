"""Puts a finished asset in the game, and keeps what it's made from in the repository."""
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

from ..animation import overlay
from ..animation.export import game_sheet
from ..animation.takes import WORK, home, open_take, sprite_of, takes
from ..effects.effect import write_sheet
from ..effects.own import code_of, is_own
from ..shared.files import HOME, repo, size
from .made import KINDS, SOUNDS, drop_codes, find, items, logged, moves_of
from .sources import (
    Keeper,
    changed_since,
    digest,
    home_of,
    originals,
    portable,
    records,
    same_take,
    save_animation,
    save_plan,
    save_scene,
    scene_pictures,
    sources,
    waiting,
)

MOST = 1_000_000  # bytes of sources for one asset, without --big


def game_path(root, text, suffixes):
    path = Path(text).resolve()
    if not path.is_relative_to(root) or path.relative_to(root).parts[0] in (".git", ".assets", ".assetcraft"):
        sys.exit(f"{text} isn't a place in the game. --to is the file it loads, such as art/troll-club.webp.")
    if path.suffix.lower() not in suffixes or path.is_dir():
        sys.exit(f"--to has to be a {' or '.join(suffixes)} file.")
    return path


def replaceable(root, path, new, before):
    """Never write over something that can't be had back: it's new, it's the version accepted before, or git has it."""
    if not path.exists() or digest(path) in (digest(new), before.get(str(path.relative_to(root)))):
        return
    name = str(path.relative_to(root))
    git = ["git", "-C", str(root)]
    tracked = subprocess.run([*git, "ls-files", "--error-unmatch", "--", name], capture_output=True).returncode == 0
    if not tracked or subprocess.run([*git, "status", "--porcelain", "--", name], capture_output=True, text=True, check=True).stdout:
        sys.exit(f"{name} is in the game already, and git doesn't have it as it is now, so replacing it would lose it. "
                 "Commit it first, or give another --to.")


def stage(root, item, to, a, here, large, made, before):
    """Make the game's files in `made`, and the sources in `here` and `large`. Returns what to record, and each file's place in the game."""
    folder = root / ".assets" / item.thing
    if item.kind == "animation":
        path = game_path(root, to, [".webp"])
        game_sheet(f"{item.thing}/{item.what}", made / path.name, path.relative_to(root))
        save_animation(root, f"{item.thing}/{item.what}", here)
        return {}, {path: made / path.name}

    if item.kind == "overlay":
        work = overlay.WORK / root.name / item.thing / item.what
        o = json.loads((work / "settings.json").read_text())
        here.mkdir(parents=True, exist_ok=True)
        for n, _ in enumerate(o["art"]):
            shutil.copyfile(work / f"art-{n}.png", here / f"art-{n}.png")
        (here / "settings.json").write_text(json.dumps({**o, "art": [f"art-{n}.png" for n, _ in enumerate(o["art"])]}, indent=1) + "\n")
        moves = moves_of(item.thing)
        point = o["kind"] == "point"
        files = {None: folder / f"{item.thing}-{item.what}.json"} if point else {m: folder / f"{m}-{item.what}-sheet.webp" for m in moves}
        if not point and len(files) > 1 and "{move}" not in to:
            sys.exit(f"It has a sheet for each of {', '.join(moves)}, so put {{move}} in --to, such as art/{item.thing}-{{move}}-{item.what}.webp.")
        out = {}
        for move, path in files.items():
            newest = max(((home(f"{item.thing}/{m}") / "current") for m in ([move] if move else moves)), key=lambda p: p.exists() and p.stat().st_mtime)
            if not path.exists() or newest.exists() and path.stat().st_mtime < newest.stat().st_mtime:
                sys.exit(f"{path.name} isn't there, or is from before the animation last changed. Run `assetcraft overlay {item.thing}`, and look at it again.")
            out[game_path(root, to.replace("{move}", move or ""), [path.suffix])] = path
        return {}, out

    if item.kind == "scene":
        entry = logged(folder)[f"{item.what}.webp"]
        file, sheet = Path(entry["scene"]), folder / f"{item.what}-sheet.webp"
        if not file.is_file() or not sheet.is_file():
            sys.exit(f"{file if sheet.is_file() else sheet} is gone, so {item} can't be accepted.")
        codes = [code_of(t[key], file.parent) for t, key in scene_pictures(yaml.safe_load(file.read_text())) if is_own(t[key])]
        if changed := [p for p in (file, *codes) if p.stat().st_mtime > sheet.stat().st_mtime]:
            sys.exit(f"{changed[0].name} has changed since its sheet was made. Run `assetcraft scene {portable(root, str(file))}`, and look at it again.")
        return {"animations": save_scene(root, item, file, here)}, {game_path(root, to, [".webp"]): sheet}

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
                sys.exit(f"The code {item.path.name} was made with is gone. Preview it again, and accept that one.")
            own = {"code": Path(entry["effect"]).name}
            here.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(code, here / own["code"])
            keeper.files = {**keeper.files, own["code"]: {"sha1": digest(code)}}
        write_sheet(entry["effect"], made / path.name, path.relative_to(root), code=here / own["code"] if own else None, size=side, **how)
        step = {k: v for k, v in entry.items() if k != "time"} | {"on": "sprite.png" if how["on"] else None} | own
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


def accept(root, a):
    item = find(root, a.what, a.kind)
    name = a.name or item.what
    if not re.fullmatch(r"[a-z0-9-]+", name):
        sys.exit("--as is one short name, such as growl-low.")
    if a.name and item.kind in ("animation", "overlay", "scene"):
        sys.exit(f"--as is for a picture, an effect or a sound. Make this {item.kind} under the other name.")
    place = home_of(root, item.thing, item.kind, name)
    before = json.loads((place / "source.json").read_text()) if (place / "source.json").exists() else {}
    if not a.to and "to" not in before:
        sys.exit("Say where the game loads it from, with --to, such as --to art/troll-club.webp.")
    to = str(Path(a.to).resolve() if a.to else root / before["to"])
    if "to" in before and to != str(root / before["to"]) and any((root / p).exists() for p in before["game"]):
        sys.exit(f"{item.thing}/{name} is already in the game, as {before['to']}. To replace it, use that --to or none. "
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
        # A scene can only be made again with the animations it plays.
        also = []
        for played in extra.get("animations", []):
            thing, what = played.split("/")
            kept = home_of(root, thing, "animation", what)
            if not kept.exists():
                save_animation(root, played, Path(tmp) / f"also{len(also)}")
                also.append((played, Path(tmp) / f"also{len(also)}", kept))
            elif not same_take(root, played, None, kept):
                sys.exit(f"The scene plays {played} as it is now, which isn't the accepted version. Accept that first.")
        today = datetime.date.today().isoformat()
        record = {"name": f"{item.thing}/{name}", "kind": item.kind, "accepted": today, "to": str(Path(to).relative_to(root)), "from": item.what,
                  "game": {str(p.relative_to(root)): digest(new) for p, new in files.items()}, **{k: v for k, v in extra.items() if v}}
        (here / "source.json").write_text(json.dumps(record, indent=1) + "\n")
        for played, folder, _ in also:
            (folder / "source.json").write_text(json.dumps({"name": played, "kind": "animation", "accepted": today, "game": {}}, indent=1) + "\n")
        kept = [p for d in (here, *(f for _, f, _ in also)) for p in d.rglob("*") if p.is_file()]
        if sum(p.stat().st_size for p in kept) > MOST and not a.big:
            sys.exit(f"What it's made from is {size(kept)}, which git would keep for good:\n  " +
                     "\n  ".join(f"{p.name}, {size([p])}" for p in sorted(kept, key=lambda p: -p.stat().st_size)[:8]) +
                     "\nNothing was accepted. Ask the user, then add --big if that's fine.")
        added = size(kept)
        for path, new in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(new, path)
            print("in the game:", path.relative_to(root), size([path]))
        put(here, place)
        for played, folder, kept in also:
            put(folder, kept)
            print(f"{played}, which it plays, isn't accepted itself, so what it's made from is kept for the scene")
        if any(large.iterdir()):
            mine = originals(root, item.thing, name)
            put(large, mine)
            print(f"too large for the repository, so kept on this computer only: {', '.join(p.name for p in mine.iterdir())}, {size(list(mine.iterdir()))}")
    save_plan(root, item.thing)
    print(f"made from: {place.relative_to(root)}, {added}")
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(place / "source.json")]).returncode == 0:
        print("WARNING: git ignores .assetcraft/, so this won't be committed. Take it out of .gitignore.")
    turned_down(root, item, record, a.yes)


def turned_down(root, item, record, yes):
    """The versions that weren't picked."""
    if item.kind == "animation":
        name = f"{item.thing}/{item.what}"
        current, _ = open_take(name)
        raw = current / "raw"
        gone = [d for n in takes(name) if (d := home(name) / str(n)) != current] + ([raw] if raw.is_dir() else [])
        files = {d: [p for p in d.rglob("*") if p.is_file()] for d in gone}
        lines = [f"{'the frames from Wan' if d == raw else f'take {d.name}'}, {size(files[d])}" for d in gone]
    elif item.path:
        used = {f for _, r in records(root, item.thing) for f in (r.get("file"), *r.get("files", {}))}
        all_of = [i for i in items(root, item.thing) if i.path]
        # A sprite's other versions are those of the large picture it was made from. What it only looked at is something else.
        drawn = {f for step in record.get("recipe", []) if step["kind"] in ("pixelate", "cutout") for f in step["from"]}
        same = {(item.kind, item.what)} | {(i.kind, i.what) for i in all_of if i.path.name in drawn}
        gone = [i.path for i in all_of if (i.kind, i.what) in same and i.path.name not in used and i.path.suffix != ".js"]
        lines = [f"{p.relative_to(root)}, {size([p])}" for p in gone]
    else:
        return
    if not gone:
        return
    print("\nnot picked:\n  " + "\n  ".join(lines))
    if not yes:
        return print("Run it again with --yes to delete these.")
    for path in gone:
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    drop_codes(root / ".assets" / item.thing)
    print("deleted them")


def show_all(root):
    made = root / ".assets"
    places = [made, sources(root), WORK / root.name]
    things = sorted({d.name for p in places if p.is_dir() for d in p.iterdir() if d.is_dir() and not d.is_symlink()})
    if not things:
        print(f"Nothing is made for {root.name} yet.")
    for thing in things:
        print(thing)
        for folder, r in records(root, thing):
            missing = [p for p in r["game"] if not (root / p).exists()]
            state = r.get("to") or "kept for a scene"
            state += f". {', '.join(missing)} isn't in the game now" if missing else ""
            state += ". Changed here since" if changed_since(root, folder, r) else ""
            print(f"  accepted  {r['kind']} {r['name'].split('/')[1]}: {state}")
        left = waiting(root, thing)
        for kind in KINDS:
            if names := [what + (f" ({len(files)} files)" if kind in ("picture", "effect", *SOUNDS) and len(files) > 1 else "")
                         for (k, what), files in left.items() if k == kind]:
                print(f"  not yet   {kind} {', '.join(names)}")


def accept_all(a):
    root = repo()
    if a.what:
        return accept(root, a)
    show_all(root)
