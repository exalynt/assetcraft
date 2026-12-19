"""Where files go: <repo>/.assets/<thing>/ with its log of what was made, and what's kept on this computer.

Only Python's standard library, since installing uses it too.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# What's kept between runs: saved voices, each clip Wan made, and pages of frames for an agent to look at.
HOME = Path(os.environ.get("ASSETCRAFT_HOME", Path.home() / ".local" / "share" / "assetcraft"))


def repo():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else sys.exit("Run this in the game's repository.")


def asset_folder(thing):
    """<repo>/.assets/<thing>: everything made for one character, place or object, whichever skill makes it. Git ignores it."""
    try:
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True,
                                            stderr=subprocess.DEVNULL).strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("Run this in the game's repository.")
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".assets/x"]).returncode:
        exclude = Path(subprocess.check_output(["git", "-C", str(root), "rev-parse", "--git-path", "info/exclude"],
                                               text=True).strip())
        exclude = exclude if exclude.is_absolute() else root / exclude
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a") as f:
            f.write("/.assets/\n")
        print(f"note: added /.assets/ to {exclude} so git ignores it")
    d = root / ".assets" / thing
    d.mkdir(parents=True, exist_ok=True)
    return d


def out_dir(name, out=None):
    """The folder for --name <thing>/<what>, or the one that's asked for instead, and <what>, which its files are called."""
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", name):
        sys.exit("--name is <thing>/<what>, such as robot/smash. Use the same <thing> for everything that belongs to it.")
    thing, what = name.split("/")
    if not out:
        return asset_folder(thing), what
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


def log_made(path, entry):
    """The same for a file whose place the user chose, if it's one of those in .assets/."""
    if path.resolve().parent.parent.name == ".assets":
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


def size(paths):
    n = sum(p.stat().st_size for p in paths)
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"
