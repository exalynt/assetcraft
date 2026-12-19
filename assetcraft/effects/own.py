"""The game's own effects: one file each, <object>/<effect>.js in the drafts, written as pixelfx's are.

One is named <object>/<effect>.js wherever an effect is. The ending tells it from pixelfx's, such as fire/campfire.
What's made with one keeps a copy of its code, so changing the code later doesn't change what was made. Once it's accepted, its code
is with what's kept of it, and is used from there.
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from ..install.pixelfx import PIXELFX
from ..shared.files import assets, draft_folder_of, repo

NAME = re.compile(r"[a-z0-9-]+/[a-z0-9-]+\.js")
CODES = ".code"  # in the object's drafts. No scene can have a folder called that


def is_own(effect):
    return effect.endswith(".js")


def found(name):
    """The file with the code of the game's own effect that's called this: the one being worked on, or the one that's accepted."""
    object, file = name.split("/")
    folder = assets(repo()) / object
    return next((p for p in (folder / file, *sorted((folder / "effect").glob(f"*/{file}"))) if p.is_file()), None)


def named(text):
    """An effect by its name, also when its file was given by a path."""
    if not is_own(text) or NAME.fullmatch(text) and found(text):
        return text
    path = Path(text).resolve()
    if path.is_file() and path.is_relative_to(fx := PIXELFX.resolve() / "src" / "fx"):
        return path.relative_to(fx).with_suffix("").as_posix()
    if path.is_file() and draft_folder_of(path) and NAME.fullmatch(name := f"{path.parent.name}/{path.name}"):
        return name
    sys.exit(f"There's no effect {text}. One of the game's own is called <object>/<effect>.js, in lower case, as its file in the drafts is. "
             "To start one: assetcraft effect new <object>/<effect>")


def code_of(effect, beside=None):
    """The file with its code. A scene names one as it does its pictures too: by where it is from the scene's own folder."""
    if beside and (beside / effect).is_file():
        return beside / effect
    name = named(effect)
    return found(name) if NAME.fullmatch(name) else Path(effect)


def kept_in(folder, effects):
    """The game's own among these, each with the copy of its code that a take, or what's accepted, has."""
    return {e["effect"]: folder / "effects" / e["effect"] for e in effects if is_own(e["effect"])}


def copy_codes(effects, old, new):
    """From a take to what's accepted, or back."""
    for name, code in kept_in(old, effects).items():
        (to := new / "effects" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(code, to)


def snapshot(folder, code):
    """Keep this code beside a preview made with it. Returns its place in the folder."""
    place = Path(CODES) / f"{code.stem}-{hashlib.sha1(code.read_bytes()).hexdigest()[:10]}.js"
    (folder / CODES).mkdir(exist_ok=True)
    shutil.copyfile(code, folder / place)
    return place.as_posix()


def own_effects():
    """All of this game's, and nothing outside a game."""
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode:
        return {}
    root = Path(r.stdout.strip())
    # The ones being worked on last, since those are used when there are both.
    codes = [(f"{p.parents[2].name}/{p.name}", p) for p in sorted(assets(root).glob("*/effect/*/*.js"), reverse=True)]
    codes += [(f"{p.parent.name}/{p.name}", p) for p in assets(root).glob("*/*.js")]
    return dict(sorted((name, p) for name, p in dict(codes).items() if NAME.fullmatch(name)))
