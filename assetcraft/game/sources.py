"""What published assets are made from, in the game's .assetcraft/sources/<object>/<kind>/<asset>/, for git to keep."""
import copy
import json
import re
import shutil
from pathlib import Path

import yaml

from ..animation.sequence import sequence_pictures
from ..animation.takes import sprite_of
from ..effects.own import code_of, is_own
from ..shared.files import digest, is_file, kept_here, portable, sources_in
from .made import items, logged

SMALL = 100_000  # bytes. A larger picture that something was drawn from isn't for git


def home_of(root, object, kind, what):
    return sources_in(root) / object / kind / what


def records(root, object=None):
    """Each published asset's source.json, and the folder it's in."""
    return [(p.parent, json.loads(p.read_text())) for p in sorted(sources_in(root).glob(f"{object or '*'}/*/*/source.json"))]


def is_published(root, object, kind, what):
    """Whether it's published itself. One that's only kept for a sequence that plays it has no finished file."""
    path = home_of(root, object, kind, what) / "source.json"
    return path.is_file() and bool(json.loads(path.read_text())["finished"])


def originals(root, object, what):
    return kept_here("originals", root) / object / what


def kept_code(root):
    """The sha1 of each effect's code that's kept with whatever was published that uses it."""
    return {digest(p) for record in sources_in(root).glob("*/*/*/source.json") for p in record.parent.rglob("*.js")}


def drafts_of(root, object, codes=None):
    """What's being worked on, by kind and name, with its files. `codes` is what `kept_code` says, when that's known already."""
    found = {}
    for i in items(root, object):
        if i.path and i.path.suffix == ".js":
            codes = kept_code(root) if codes is None else codes
            if digest(i.path) in codes:  # an effect's code is kept with whatever was published that uses it
                continue
        found.setdefault((i.kind, i.what), []).extend([i.path] if i.path else [])
    return found


class Keeper:
    """The files that something is made from: small ones for the repository, and large ones for this computer."""

    def __init__(self, root, folder, here, large):
        self.root, self.folder, self.here, self.large, self.files, self.known = root, folder, here, large, {}, {}

    def open(self, text):
        """A path from prompts.jsonl, which is from where the command ran: most often the repository's root."""
        return next((p for p in (self.root / text, self.folder / text, self.folder / Path(text).name) if is_file(p)), None)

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
            for key in ("together", "time", "stays", "sha1"):
                entry.pop(key, None)
            for key in ("from", "refs", "keep_mask", "palette", "code"):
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
                        sha1 = log_of[text].get("sha1")  # what it was, for `remake` to know it by
                        self.files.setdefault(text, ({"sha1": sha1} if sha1 else {}) | {"only": "on the computer it was made on"})
                    elif key != "palette":  # which can be colors
                        print(f"note: {text}, which {name} was made from, is gone")
                        text = portable(self.root, text)
                    kept.append(text)
                entry[key] = kept if isinstance(value, list) else kept[0]
            steps.append(entry)
        return steps


def rewritten(text, names, spec):
    """The sequence's file with other paths in it, and its comments, or without them if that can't be done safely."""
    for old in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?<![\w./@-]){re.escape(old)}(?![\w./@-])", lambda _, new=names[old]: new, text)
    try:
        if yaml.safe_load(text) == spec:
            return text
    except yaml.YAMLError:
        pass
    print("note: the sequence's comments aren't kept, since its paths had to change")
    return yaml.safe_dump(spec, sort_keys=False)


def save_sequence(root, item, path, here):
    """Its file, and every picture in it in a folder of the sequence's name. Returns the animations it plays."""
    spec = yaml.safe_load(path.read_text())
    names, pictures = {}, here / item.what
    for t, key in sequence_pictures(spec):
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
