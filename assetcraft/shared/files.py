"""Where files go: in the game's .assetcraft/assets/<object>/, and what's kept on this computer.

Every version that's being tried is right in that folder, with the log of how each was made, and git ignores those. What an accepted
asset is made from is in <kind>/<asset>/ there, and git keeps that.

Only Python's standard library, since installing uses it too.
"""
import datetime
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# What's kept between runs: saved voices, each clip Wan made, and pages of frames for an agent to look at.
HOME = Path(os.environ.get("ASSETCRAFT_HOME", Path.home() / ".local" / "share" / "assetcraft"))


NAME = re.compile(r"[a-z0-9-]+/[a-z0-9-]+")  # <object>/<asset>
KINDS = ("animation", "overlay", "sequence", "picture", "effect", "sfx", "music", "voice", "sound")  # sound: nothing says how it was made
WAS_SEQUENCE = "scene"  # what a sequence was called
IGNORE = "\n".join(["# What's being tried. The folders have what accepted assets are made from, for git to keep.", "/assets/*/*",
                    *(f"!/assets/*/{kind}/" for kind in KINDS)]) + "\n"


def game_here():
    """The game's folder: the nearest with a .assetcraft in it, so a repository can have several, or else the whole repository. None outside of one."""
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode:
        return None
    top, here = Path(r.stdout.strip()), Path.cwd().resolve()
    inside = [d for d in (here, *here.parents) if d.is_relative_to(top)]
    return next((d for d in inside if (d / ".assetcraft").is_dir()), top)


@functools.cache  # it's asked for many times, and a command never leaves the folder it runs in
def repo():
    return game_here() or sys.exit("Run this in the project's repository.")


def assets(root):
    return root / ".assetcraft" / "assets"


def older(root):
    """The folders from an older assetcraft, which `assetcraft init` moves: from before 0.3, and from when a sequence was called a scene."""
    return [d for d in (root / ".assets", root / ".assetcraft" / "sources", *sorted(assets(root).glob(f"*/{WAS_SEQUENCE}"))) if d.is_dir()]


def ignore_drafts(root):
    """Have git leave the drafts out, for everyone who has the repository."""
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(assets(root) / "x" / "x")]).returncode:
        path = root / ".assetcraft" / ".gitignore"
        path.parent.mkdir(exist_ok=True)
        before = path.read_text() if path.exists() else ""
        path.write_text(before + ("\n" if before and not before.endswith("\n") else "") + IGNORE)
        print(f"note: {path.relative_to(root)} has git leave out what's being tried. Commit it with the project")
    path, was = root / ".assetcraft" / ".gitignore", f"!/assets/*/{WAS_SEQUENCE}/"
    if path.is_file() and was in (lines := path.read_text().splitlines()):
        path.write_text("\n".join(line.replace(was, "!/assets/*/sequence/") for line in lines) + "\n")
        print(f"note: {path.relative_to(root)} has git keep what sequences are made from, which were called scenes. Commit it with the project")


def asset_folder(object):
    """Every version that's being tried for one character, place or other object, whichever skill makes it. Git ignores it."""
    root = repo()
    ignore_drafts(root)
    if old := older(root):
        print(f"note: {' and '.join(str(d.relative_to(root)) for d in old)} is from an older assetcraft, and isn't read anymore. "
              "`assetcraft init` moves what's in it", file=sys.stderr)
    d = assets(root) / object
    d.mkdir(parents=True, exist_ok=True)
    return d


def draft_folder_of(path):
    """The object's folder, if this file is one of the drafts."""
    d = path.resolve().parent
    return d if d.parts[-3:-1] == (".assetcraft", "assets") else None


def out_dir(name, out=None):
    """The folder for --name <object>/<asset>, or the one that's asked for instead, and <asset>, which its files are called."""
    if not NAME.fullmatch(name):
        sys.exit("--name is <object>/<asset>, such as robot/smash. Use the same <object> for everything that belongs to it.")
    object, what = name.split("/")
    if not out:
        return asset_folder(object), what
    d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    return d, what


def free_name(d, stem, ext):
    p = d / f"{stem}{ext}"
    i = 2
    while p.exists():
        p = d / f"{stem}-{i}{ext}"
        i += 1
    return p


def log(d, entry):
    entry["time"] = datetime.datetime.now().isoformat(timespec="seconds")
    with (d / "prompts.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")
    if d.resolve().parts[-3:-1] == (".assetcraft", "assets"):
        from .docs import working_on  # which reads YAML, and installing can't count on that
        working_on(d.resolve().parents[2], d.name, entry["what"], entry["kind"])


def log_made(path, entry):
    """The same for a file whose place the user chose, if it's one of the drafts."""
    if draft_folder_of(path):
        log(path.parent, {"what": path.stem, **entry, "file": path.name})


def generated_entry(clip, kinds=("sfx", "music", "voice")):
    """The prompts.jsonl entry that says one of our own models made this file, if any."""
    log_file = clip.parent / "prompts.jsonl"
    if not log_file.exists():
        return None
    for line in log_file.read_text().splitlines():
        e = json.loads(line)
        if e.get("file") == clip.name and e.get("kind") in kinds:
            return e
    return None


def portable(root, text):
    """A path as it's written in the repository: from its root, and never with the folders of this computer."""
    path = Path(text)
    if not path.is_absolute():
        return text
    return str(path.relative_to(root)) if path.is_relative_to(root) else path.name


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def size(paths):
    n = sum(p.stat().st_size for p in paths)
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"
