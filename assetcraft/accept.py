"""Puts a finished asset in the game, and keeps what it's made from in the repository, so it can be changed later.

  assetcraft accept                                     what's accepted, and what's made and isn't
  assetcraft accept <thing>/<what> --to <game's file>   an animation, overlay or scene, or anything else there's one version of
  assetcraft accept <file in .assets/> --to ...         that version of a picture, effect or sound
  assetcraft reopen <thing>[/<what>]                    bring it back to .assets/ as it was accepted, to change it and accept it again

What it's made from goes to .assetcraft/sources/<thing>/<kind>/<what>/, for git to keep. Large pictures it was drawn from stay on this
computer, in ~/.local/share/assetcraft/originals. accept then lists the versions that weren't picked, and deletes them with --yes.
"""
import argparse
import copy
import datetime
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import typer
import yaml
from PIL import Image

from . import animate, command, effect, overlay
from .animate import repo
from .assets import HOME, SIZES, asset_folder, free_name, log, size

KINDS = ("animation", "overlay", "scene", "picture", "effect", "sfx", "music", "voice", "sound")  # sound: nothing says how it was made
SOUNDS = ("sfx", "music", "voice", "sound")
LOGGED = dict.fromkeys(("image", "pixelate", "cutout", "repeat", "scroll", "ui"), "picture")  # the others are called the same in prompts.jsonl
PICTURES = (".png", ".webp", ".jpg", ".jpeg", ".gif")
AUDIO = (".mp3", ".opus", ".ogg", ".flac", ".wav")
OURS = ("prompts.jsonl", "plan.md")
SMALL = 100_000  # bytes. A larger picture that something was drawn from isn't for git
MOST = 1_000_000  # bytes of sources for one asset, without --big
COLUMNS = 7


@dataclass(frozen=True)
class Item:
    """One file in .assets/, or everything an animation, an overlay or a scene has there."""
    thing: str
    kind: str
    what: str
    path: Path | None = None

    def __str__(self):
        return f"{self.kind} {self.thing}/{self.what}"


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- what's in .assets/

def logged(folder):
    """What prompts.jsonl says of each file, the last time it was made."""
    path = folder / "prompts.jsonl"
    return {e["file"]: e for line in path.read_text().splitlines() if line.strip() and "file" in (e := json.loads(line))} if path.exists() else {}


def overlays_of(thing):
    return [p.parent.name for p in sorted((overlay.WORK / repo().name / thing).glob("*/settings.json"))]


def moves_of(thing):
    return [d.name for d in sorted((animate.WORK / repo().name / thing).glob("*"))
            if re.fullmatch(r"[a-z0-9-]+", d.name) and animate.takes(f"{thing}/{d.name}")]


def items(root, thing):
    """What each file in .assets/<thing>/ is. One that can't be told, such as a scene's YAML, isn't here."""
    folder = root / ".assets" / thing
    log_of, moves = logged(folder), moves_of(thing)
    worn = {f"{m}-{o}": o for m in moves for o in overlays_of(thing)} | {f"{thing}-{o}": o for o in overlays_of(thing)}
    found = []
    for path in sorted(p for p in folder.glob("*") if p.is_file() and p.name not in OURS):
        base = path.stem.removesuffix("-sheet") if path.suffix == ".webp" else path.stem
        entry = log_of.get(path.name) or log_of.get(f"{base}.webp")
        if path.suffix == ".webp" and base in moves:
            kind, what = "animation", base
        elif path.suffix in (".webp", ".json") and base in worn:
            kind, what = "overlay", worn[base]
        elif entry:
            kind = LOGGED.get(entry["kind"], entry["kind"])
            # Before these had a `what`, the name of the file was all there was.
            what = entry.get("what") or re.sub(r"-\d+$" if kind == "effect" else r"-s\d+(-\d+)?$", "", path.stem)
        elif path.suffix.lower() in PICTURES:
            # An animation that isn't from here, beside its sheet, is one thing.
            kind, what = "picture", base if (folder / f"{base}.webp").exists() else re.sub(r"-choices(-\d+)?$", "", path.stem)
        elif path.suffix.lower() in AUDIO:
            kind, what = "sound", path.stem
        else:
            continue
        found.append(Item(thing, kind, what, path))
    # Its clip or its settings are enough, when its files were cleaned away.
    found += [Item(thing, "animation", m) for m in moves if not any(i.kind == "animation" and i.what == m for i in found)]
    return found


def find(root, text, kind=None):
    """The one asset that's meant, by its name or by one of its files."""
    path = Path(text)
    if path.is_file():
        path = path.resolve()
        if path.parent.parent != root / ".assets":
            sys.exit(f"{text} isn't in .assets/<thing>/, so assetcraft didn't make it.")
        return next((i for i in items(root, path.parent.name) if i.path == path), None) or sys.exit(f"{text} isn't something to accept.")
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", text):
        sys.exit(f"There's no file {text}. It's one in .assets/, or a name such as troll/club.")
    thing, what = text.split("/")
    hits = [i for i in items(root, thing) if i.what == what and kind in (None, i.kind)]
    kinds = sorted({i.kind for i in hits})
    if not hits:
        sys.exit(f"There's no {text} here. `assetcraft accept` lists what there is.")
    if len(kinds) > 1:
        sys.exit(f"{text} is {' and '.join(kinds)}. Say which with --kind.")
    if kinds[0] in ("animation", "overlay", "scene"):
        return Item(thing, kinds[0], what)
    files = [i for i in hits if not re.search(r"-choices(-\d+)?$", i.path.stem)]
    if len(files) != 1:
        sys.exit(f"There are {len(files)} versions of {text}. Name the one that's accepted:\n  " + "\n  ".join(str(i.path.relative_to(root)) for i in files))
    return files[0]


# ---------------------------------------------------------------- what's accepted

def sources(root, thing=None):
    return root / ".assetcraft" / "sources" / (thing or "")


def home_of(root, thing, kind, what):
    return sources(root, thing) / kind / what


def records(root, thing=None):
    """Each accepted asset's source.json, and the folder it's in."""
    return [(p.parent, json.loads(p.read_text())) for p in sorted(sources(root).glob(f"{thing or '*'}/*/*/source.json"))]


def originals(root, thing, what):
    return HOME / "originals" / root.name / thing / what


def save_plan(root, thing):
    """The plan's decisions outlast .assets/."""
    plan = root / ".assets" / thing / "plan.md"
    if plan.is_file() and sources(root, thing).is_dir():
        shutil.copyfile(plan, sources(root, thing) / "plan.md")


def waiting(root, thing):
    """What's made and not accepted, by kind and name, with its files."""
    taken = {(r["kind"], r["name"].split("/")[1]) for _, r in records(root, thing)} | {(r["kind"], r.get("from")) for _, r in records(root, thing)}
    used = {f for _, r in records(root, thing) for f in r.get("files", {})}
    left = {}
    for i in items(root, thing):
        if (i.kind, i.what) not in taken and not (i.path and i.path.name in used):
            left.setdefault((i.kind, i.what), []).append(i.path)
    # The versions that a picked one was drawn beside aren't waiting for anything.
    beside = {i.what for i in items(root, thing) if i.path and i.path.name in used and i.kind == "picture"}
    return {k: v for k, v in left.items() if not (k[0] == "picture" and k[1] in beside)}


# ---------------------------------------------------------------- the sources of an animation

def packed(frames):
    """All of the drawings on one page, which is half the size of any other way, and can be looked at."""
    n, h, w = frames.shape[:3]
    page = np.zeros((math.ceil(n / COLUMNS) * h, COLUMNS * w, 4), "uint8")
    for i, f in enumerate(frames):
        y, x = i // COLUMNS * h, i % COLUMNS * w
        page[y:y + h, x:x + w] = f
    return page


def save_animation(root, name, to):
    d, s = animate.open_take(name)
    frames = np.load(d / "drawings.npy")
    s = {k: v for k, v in s.items() if k != "touching"}
    s["sprite"] = portable(root, s["sprite"])
    to.mkdir(parents=True, exist_ok=True)
    Image.fromarray(packed(frames)).save(to / "drawings.webp", lossless=True, method=6, exact=True)
    shutil.copyfile(d / "sprite.png", to / "sprite.png")
    (to / "settings.json").write_text(json.dumps({**s, "drawn": len(frames)}, indent=1) + "\n")
    if not (load_animation(to)[1] == frames).all():
        sys.exit(f"The drawings of {name} didn't come back the same, so nothing was accepted.")


def load_animation(folder):
    s = json.loads((folder / "settings.json").read_text())
    page = np.asarray(Image.open(folder / "drawings.webp").convert("RGBA"))
    n, side = s.pop("drawn"), page.shape[1] // COLUMNS
    return s, np.array([page[i // COLUMNS * side:(i // COLUMNS + 1) * side, i % COLUMNS * side:(i % COLUMNS + 1) * side] for i in range(n)])


def same_take(root, name, number, folder):
    """Whether this take is what's in the sources."""
    d, s = animate.open_take(name, number)
    kept, frames = load_animation(folder)
    now = np.load(d / "drawings.npy")
    s = {k: portable(root, v) if k == "sprite" else v for k, v in s.items() if k != "touching"}
    return s == kept and now.shape == frames.shape and bool((now == frames).all())


def changed_since(root, folder, record):
    name = record["name"]
    return record["kind"] == "animation" and bool(animate.takes(name)) and not same_take(root, name, None, folder)


# ---------------------------------------------------------------- the rest of the sources

def portable(root, text):
    """A path as it's written in the repository: from its root, and never with the folders of this computer."""
    path = Path(text)
    if not path.is_absolute():
        return text
    return str(path.relative_to(root)) if path.is_relative_to(root) else path.name


class Keeper:
    """The files that something is made from: small ones for the repository, and large ones for this computer."""

    def __init__(self, root, folder, here, large):
        self.root, self.folder, self.here, self.large, self.files, self.known = root, folder, here, large, {}, {}

    def open(self, text):
        """A path from prompts.jsonl, which is from where the command ran: most often the repository's root."""
        return next((p for p in (self.root / text, self.folder / text, self.folder / Path(text).name) if p.is_file()), None)

    def keep(self, path):
        path = path.resolve()
        if path in self.known:
            return self.known[path]
        name, n, sha1 = path.name, 2, digest(path)
        while name in self.files and self.files[name].get("sha1") != sha1:
            name, n = f"{path.stem}-{n}{path.suffix}", n + 1
        small = path.stat().st_size <= SMALL
        to = self.here if small else self.large
        to.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, to / name)
        self.known[path], self.files[name] = name, {"sha1": sha1} | ({} if small else {"only": "on the computer it was made on"})
        return name

    def recipe(self, name):
        """The log's entries that lead to this file, the last step first, with the pictures they used kept."""
        log_of, steps, todo, seen = logged(self.folder), [], [name], set()
        while todo:
            name = todo.pop(0)
            if name in seen or not (entry := copy.deepcopy(log_of.get(name))):
                continue
            seen.add(name)
            for key in ("together", "time"):
                entry.pop(key, None)
            for key in ("from", "refs", "keep_mask", "palette"):
                value = entry.get(key)
                if not value:
                    continue
                kept = []
                for text in value if isinstance(value, list) else [value]:
                    if path := self.open(text):
                        if path.parent == self.folder:
                            todo.append(path.name)
                        text = self.keep(path)
                    elif Path(text).name in log_of:  # gone, but not how it was made
                        text = Path(text).name
                        todo.append(text)
                        self.files.setdefault(text, {"only": "on the computer it was made on"})
                    elif key != "palette":  # which can be colors
                        print(f"note: {text}, which {name} was made from, is gone")
                        text = portable(self.root, text)
                    kept.append(text)
                entry[key] = kept if isinstance(value, list) else kept[0]
            steps.append(entry)
        return steps


def scene_pictures(spec):
    """Each place in a scene that names a picture: the settings it's in, and the key."""
    todo = [*spec.get("things", [])]
    while todo:
        t = todo.pop()
        yield from ((t, key) for key in ("sprite", "chips", "sheet") if key in t)
        todo += [t[key] for key in ("then", "lands") if isinstance(t.get(key), dict)]


def rewritten(text, names, spec):
    """The scene's file with other paths in it, and its comments, or without them if that can't be done safely."""
    for old in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?<![\w./@-]){re.escape(old)}(?![\w./@-])", lambda _, new=names[old]: new, text)
    try:
        if yaml.safe_load(text) == spec:
            return text
    except yaml.YAMLError:
        pass
    print("note: the scene's comments aren't kept, since its paths had to change")
    return yaml.safe_dump(spec, sort_keys=False)


def save_scene(root, item, path, here):
    """Its file, and every picture in it in a folder of the scene's name. Returns the animations it plays."""
    spec = yaml.safe_load(path.read_text())
    names, pictures = {}, here / item.what
    for t, key in scene_pictures(spec):
        old = t[key]
        if old in names.values():  # settings used twice, with a YAML alias
            continue
        if old not in names:
            pictures.mkdir(parents=True, exist_ok=True)
            if "@" in old:
                blob = None
                new = re.sub(r"[/@]", "-", old) + ".png"
            else:
                blob, new = (path.parent / old).read_bytes(), Path(old).name
            n = 2
            while (pictures / new).exists() and (pictures / new).read_bytes() != blob:
                new, n = f"{Path(new).stem}-{n}{Path(new).suffix}", n + 1
            if blob is None:
                animate.sprite_of(old).save(pictures / new)
            else:
                (pictures / new).write_bytes(blob)
            names[old] = f"{item.what}/{new}"
        t[key] = names[old]
    here.mkdir(parents=True, exist_ok=True)
    (here / f"{item.what}.yaml").write_text(rewritten(path.read_text(), names, spec))
    return sorted({t["animation"] for t in spec["things"] if "animation" in t})


# ---------------------------------------------------------------- accepting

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
        animate.game_sheet(f"{item.thing}/{item.what}", made / path.name, path.relative_to(root))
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
            newest = max(((animate.home(f"{item.thing}/{m}") / "current") for m in ([move] if move else moves)), key=lambda p: p.exists() and p.stat().st_mtime)
            if not path.exists() or newest.exists() and path.stat().st_mtime < newest.stat().st_mtime:
                sys.exit(f"{path.name} isn't there, or is from before the animation last changed. Run `assetcraft overlay {item.thing}`, and look at it again.")
            out[game_path(root, to.replace("{move}", move or ""), [path.suffix])] = path
        return {}, out

    if item.kind == "scene":
        entry = logged(folder)[f"{item.what}.webp"]
        file, sheet = Path(entry["scene"]), folder / f"{item.what}-sheet.webp"
        if not file.is_file() or not sheet.is_file():
            sys.exit(f"{file if sheet.is_file() else sheet} is gone, so {item} can't be accepted.")
        if file.stat().st_mtime > sheet.stat().st_mtime:
            sys.exit(f"{file.name} has changed since its sheet was made. Run `assetcraft scene {portable(root, str(file))}`, and look at it again.")
        return {"animations": save_scene(root, item, file, here)}, {game_path(root, to, [".webp"]): sheet}

    keeper = Keeper(root, folder, here, large)
    entry = logged(folder).get(item.path.name)
    if item.kind == "effect":
        path = game_path(root, to, [".webp"])
        args = argparse.Namespace(**{k: entry.get(k) for k in ("effect", "opts", "fps", "start", "seconds", "fade", "on")},
                                  size=a.size or before.get("size"), max_width=2048)
        if args.on:
            here.mkdir(parents=True, exist_ok=True)
            # A frame of an animation is kept as a picture, since the animation can change.
            sprite = animate.sprite_of(str(keeper.open(args.on) or args.on))
            sprite = sprite.crop(sprite.getbbox())
            # With a clear edge, or a square one would look like a picture whose background is still there.
            sprite.crop((-1, -1, sprite.width + 1, sprite.height + 1)).save(here / "sprite.png")
            args.on, keeper.files = str(here / "sprite.png"), {"sprite.png": {"sha1": digest(here / "sprite.png")}}
        effect.write_sheet(args, made / path.name, path.relative_to(root))
        step = {k: v for k, v in entry.items() if k != "time"} | {"on": "sprite.png" if args.on else None}
        return {"file": item.path.name, "size": args.size, "recipe": [step], "files": keeper.files}, {path: made / path.name}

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
        current, _ = animate.open_take(name)
        raw = current / "raw"
        gone = [d for n in animate.takes(name) if (d := animate.home(name) / str(n)) != current] + ([raw] if raw.is_dir() else [])
        files = {d: [p for p in d.rglob("*") if p.is_file()] for d in gone}
        lines = [f"{'the frames from Wan' if d == raw else f'take {d.name}'}, {size(files[d])}" for d in gone]
    elif item.path:
        used = {f for _, r in records(root, item.thing) for f in (r.get("file"), *r.get("files", {}))}
        all_of = [i for i in items(root, item.thing) if i.path]
        # A sprite's other versions are those of the large picture it was made from. What it only looked at is something else.
        drawn = {f for step in record.get("recipe", []) if step["kind"] in ("pixelate", "cutout") for f in step["from"]}
        same = {(item.kind, item.what)} | {(i.kind, i.what) for i in all_of if i.path.name in drawn}
        gone = [i.path for i in all_of if (i.kind, i.what) in same and i.path.name not in used]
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
    print("deleted them")


# ---------------------------------------------------------------- bringing it back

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


def put_back(folder, name, blob):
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
        have = animate.takes(name)
        number = next((n for n in reversed(have) if same_take(root, name, n, folder)), None)
        d = animate.home(name) / str(number or (have[-1] + 1 if have else 1))
        if number is None:
            d.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / "sprite.png", d / "sprite.png")
            np.save(d / "drawings.npy", frames)
        return animate.finish(d, s, frames)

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
        from . import scene
        file = to / f"{folder.name}.yaml"
        files = [] if as_it_was(root, folder, thing, file) else [p for p in folder.rglob("*") if p.is_file() and p.name != "source.json"]
        if taken := [p for f in files if (p := to / f.relative_to(folder)).exists() and p.read_bytes() != f.read_bytes()]:
            sys.exit(f"{', '.join(str(p.relative_to(root)) for p in taken)} has been changed here since, and this would lose that. Move it away first.")
        if missing := [n for n in record.get("animations", []) if not animate.takes(n)]:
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
        for name, made in logged(to).items():
            if made.get("what") == what and (to / name).exists() and all(made.get(k) == e.get(k) for k in same):
                return print(to / name, "is here already")
        return effect.cmd_preview(argparse.Namespace(
            **{k: e.get(k) for k in ("opts", "fps", "start", "seconds", "fade")}, effect=[e["effect"]], name=record["name"], out=None, bg="#16141f", scale=3,
            on=on))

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
    placed = {name: put_back(to, name, blob) for name, blob in blobs.items()}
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


# ---------------------------------------------------------------- the commands

def show_all(root):
    made = root / ".assets"
    places = [made, sources(root), animate.WORK / root.name]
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


Kind = Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")]
accept_app, reopen_app = command.app(), command.app()


@accept_app.command(help=command.text(__doc__))
def accept_command(
    what: Annotated[str | None, typer.Argument(help="<thing>/<what>, such as troll/club, or a file in .assets/. Without it, lists everything",
                                                  show_default=False)] = None,
    to: Annotated[str | None, typer.Option("--to", help="the game's file. For an overlay on several animations, with {move} in it. "
                                                           "Not needed to replace the one accepted before")] = None,
    name: Annotated[str | None, typer.Option("--as", help="another name for it, to have two versions in the game, such as growl-low")] = None,
    kind: Kind = None,
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="an effect's square frame (default: the smallest standard one it fits)")] = None,
    big: Annotated[bool, typer.Option("--big", help=f"even if what it's made from is over {MOST // 1_000_000} MB")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="also delete the versions that weren't picked")] = False,
):
    command.run(accept_all, locals())


@reopen_app.command(help=command.text(__doc__))
def reopen_command(
    what: Annotated[str, typer.Argument(help="<thing>/<what>, such as troll/club, or only the thing, for all of it", show_default=False)],
    kind: Kind = None,
):
    command.run(reopen_all, locals())


def main():
    name = sys.argv[0].removeprefix("assetcraft ")
    command.start(reopen_app if name == "reopen" else accept_app, name)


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


def accept_all(a):
    root = repo()
    if a.what:
        return accept(root, a)
    if a.to or a.yes:
        command.wrong("say what's accepted.")
    show_all(root)
