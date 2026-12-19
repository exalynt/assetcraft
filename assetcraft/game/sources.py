"""What accepted assets are made from, in the game's .assetcraft/sources/<thing>/<kind>/<what>/, for git to keep."""
import copy
import hashlib
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from ..animation.takes import open_take, sprite_of, takes
from ..effects.own import code_of, copy_codes, is_own, kept_in
from ..shared.files import HOME
from .made import items, logged

SMALL = 100_000  # bytes. A larger picture that something was drawn from isn't for git
COLUMNS = 7


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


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
    left, codes = {}, {digest(p) for p in sources(root).rglob("*.js")}
    for i in items(root, thing):
        if i.path and i.path.suffix == ".js":  # an effect's code is kept with whatever was accepted that uses it
            if digest(i.path) not in codes:
                left.setdefault((i.kind, i.what), []).append(i.path)
        elif (i.kind, i.what) not in taken and not (i.path and i.path.name in used):
            left.setdefault((i.kind, i.what), []).append(i.path)
    # The versions that a picked one was drawn beside aren't waiting for anything.
    beside = {i.what for i in items(root, thing) if i.path and i.path.name in used and i.kind == "picture"}
    return {k: v for k, v in left.items() if not (k[0] == "picture" and k[1] in beside)}


# ---------------------------------------------------------------- an animation

def packed(frames):
    """All of the drawings on one page, which is half the size of any other way, and can be looked at."""
    n, h, w = frames.shape[:3]
    page = np.zeros((math.ceil(n / COLUMNS) * h, COLUMNS * w, 4), "uint8")
    for i, f in enumerate(frames):
        y, x = i // COLUMNS * h, i % COLUMNS * w
        page[y:y + h, x:x + w] = f
    return page


def save_animation(root, name, to):
    d, s = open_take(name)
    frames = np.load(d / "drawings.npy")
    s = {k: v for k, v in s.items() if k != "touching"}
    s["sprite"] = portable(root, s["sprite"])
    to.mkdir(parents=True, exist_ok=True)
    Image.fromarray(packed(frames)).save(to / "drawings.webp", lossless=True, method=6, exact=True)
    shutil.copyfile(d / "sprite.png", to / "sprite.png")
    copy_codes(s["effects"], d, to)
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
    d, s = open_take(name, number)
    kept, frames = load_animation(folder)
    now = np.load(d / "drawings.npy")
    s = {k: portable(root, v) if k == "sprite" else v for k, v in s.items() if k != "touching"}
    codes = [[p.read_bytes() for p in kept_in(f, s.get("effects", [])).values()] for f in (d, folder)] if s == kept else []
    return s == kept and codes[0] == codes[1] and now.shape == frames.shape and bool((now == frames).all())


def changed_since(root, folder, record):
    name = record["name"]
    return record["kind"] == "animation" and bool(takes(name)) and not same_take(root, name, None, folder)


# ---------------------------------------------------------------- the rest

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
    """Each place in a scene that names a picture, or the code of an effect of the game's own: the settings it's in, and the key."""
    todo = [*spec.get("things", [])]
    while todo:
        t = todo.pop()
        yield from ((t, key) for key in ("sprite", "chips", "sheet") if key in t)
        yield from ((t, key) for key in ("effect", "then", "lands") if isinstance(t.get(key), str) and is_own(t[key]))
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
                blob, new = (code_of(old, path.parent) if is_own(old) else path.parent / old).read_bytes(), Path(old).name
            n = 2
            while (pictures / new).exists() and (pictures / new).read_bytes() != blob:
                new, n = f"{Path(new).stem}-{n}{Path(new).suffix}", n + 1
            if blob is None:
                sprite_of(old).save(pictures / new)
            else:
                (pictures / new).write_bytes(blob)
            names[old] = f"{item.what}/{new}"
        t[key] = names[old]
    here.mkdir(parents=True, exist_ok=True)
    (here / f"{item.what}.yaml").write_text(rewritten(path.read_text(), names, spec))
    return sorted({t["animation"] for t in spec["things"] if "animation" in t})
