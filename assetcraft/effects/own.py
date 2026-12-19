"""The game's own effects: one file each, .assets/<thing>/<what>.js, written as pixelfx's are.

One is named <thing>/<what>.js wherever an effect is. The ending tells it from pixelfx's, such as fire/campfire.
What's made with one keeps a copy of its code, so changing the code later doesn't change what was made.
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from ..install.pixelfx import PIXELFX
from ..shared.files import asset_folder, repo

NAME = re.compile(r"[a-z0-9-]+/[a-z0-9-]+\.js")
CODES = ".code"  # in .assets/<thing>/. No scene can have a folder called that


def is_own(effect):
    return effect.endswith(".js")


def named(text):
    """An effect by its name, also when its file was given by a path."""
    if not is_own(text) or NAME.fullmatch(text) and (repo() / ".assets" / text).is_file():
        return text
    path = Path(text).resolve()
    if path.is_file() and path.is_relative_to(fx := PIXELFX.resolve() / "src" / "fx"):
        return path.relative_to(fx).with_suffix("").as_posix()
    if path.is_file() and path.parent.parent == repo() / ".assets" and NAME.fullmatch(name := f"{path.parent.name}/{path.name}"):
        return name
    sys.exit(f"There's no effect {text}. One of the game's own is .assets/<thing>/<what>.js, in lower case, and is called <thing>/<what>.js. "
             "To start one: assetcraft effect new <thing>/<what>")


def code_of(effect, beside=None):
    """The file with its code. A scene names one as it does its pictures too: by where it is from the scene's own folder."""
    if beside and (beside / effect).is_file():
        return beside / effect
    return repo() / ".assets" / named(effect)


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


def put_back(effect, code):
    """Its code in .assets/ again, beside what has its name there now if that's something else. Returns what it's called."""
    thing, file = effect.split("/")
    folder, blob = asset_folder(thing), code.read_bytes()
    stem, n, path = Path(file).stem, 2, folder / file
    while path.exists() and path.read_bytes() != blob:
        path, n = folder / f"{stem}-{n}.js", n + 1
    if not path.exists():
        path.write_bytes(blob)
        print("its code:", path)
    return f"{thing}/{path.name}"


def own_effects():
    """All of this game's, and nothing outside a game."""
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    made = Path(r.stdout.strip()) / ".assets"
    return {} if r.returncode else {name: p for p in sorted(made.glob("*/*.js")) if NAME.fullmatch(name := f"{p.parent.name}/{p.name}")}
