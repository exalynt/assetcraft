"""Where files go: in the game's .assetcraft/, and what's kept on this computer.

`drafts/<object>/` has every version that's being tried, with the log of how each was made, and git leaves it out. `published/<object>/` has
the finished file of each asset that's published, and `sources/<object>/` what those are made from, as kept.py has it. Git keeps both.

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
import unicodedata
from pathlib import Path

# What's kept between runs: saved voices, each clip Wan made, and pages of frames for an agent to look at.
HOME = Path(os.environ.get("ASSETCRAFT_HOME", Path.home() / ".local" / "share" / "assetcraft"))


NAME = re.compile(r"[a-z0-9-]+/[a-z0-9-]+")  # <object>/<asset>
KINDS = ("animation", "overlay", "sequence", "picture", "effect", "sfx", "music", "voice", "sound")  # sound: nothing says how it was made
NAME_FILE = ".name-here"  # among the drafts, which are only on this computer too
IGNORE = "# Drafts stay on the computer they're made on. Git keeps the rest.\n/drafts/\n"


def game_here():
    """The game's folder: the nearest with a .assetcraft in it, so a repository can have several, or else the whole repository. None outside of one."""
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode:
        return None
    top, here = Path(r.stdout.strip()), Path.cwd().resolve()
    inside = [d for d in (here, *here.parents) if d.is_relative_to(top)]
    return next((d for d in inside if (d / ".assetcraft").is_dir()), top)


@functools.cache  # it's asked for each asset, and a project never moves to another repository
def git_top(root):
    """The top of the repository that a project is in."""
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip())


@functools.cache  # it's asked for many times, and a command never leaves the folder it runs in
def repo():
    root = game_here() or sys.exit("Run this in the project's repository.")
    if not (root / ".assetcraft").is_dir() and (others := games_in(root)):
        sys.exit("This folder isn't in a project, and the repository has some, each in a folder of its own:\n  " + "\n  ".join(others) +
                 "\nRun it in one of those. To start another one in this folder: assetcraft init --here")
    from .kept import refuse_old  # here, since it uses this file
    refuse_old(root)
    return root


def games_in(top):
    """The folders in a repository that have a .assetcraft, by what's in git or could be."""
    r = subprocess.run(["git", "-C", str(top), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ":(glob)**/.assetcraft/**"],
                       capture_output=True, text=True)
    return sorted({f.partition("/.assetcraft/")[0] for f in r.stdout.split("\0") if "/.assetcraft/" in f})


def drafts_in(root):
    return root / ".assetcraft" / "drafts"


def published_in(root):
    return root / ".assetcraft" / "published"


def sources_in(root):
    return root / ".assetcraft" / "sources"


def voices_in(root):
    """The saved voices that the project keeps, for git."""
    return root / ".assetcraft" / "voices"


def kept_here(kind, root):
    """The game's own folder for what's kept on this computer: its `takes`, `overlays`, `touchups` or `originals`."""
    return HOME / kind / name_here(root)


def name_here(root):
    """What this copy of the game is called in HOME. Two copies of a repository have the same name and IDs, and must never get each other's files."""
    path = drafts_in(root) / NAME_FILE
    if path.is_file():
        return path.read_text().strip()
    if next(path.parent.glob("*/prompts.jsonl"), None):  # drafts from before 0.4.0, when it was only the folder's name
        path.write_text(root.name + "\n")  # now, since that's not to be seen anymore once those drafts are gone
        return root.name
    return f"{root.name}-{hashlib.sha1(str(root.resolve()).encode()).hexdigest()[:8]}"


def keep_name(root):
    """Write that name down beside the drafts that need it, so they still find their files when the folder is moved or renamed. Git ignores it."""
    path = drafts_in(root) / NAME_FILE
    if not path.is_file():
        name = name_here(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name + "\n")


def ignore_drafts(root):
    """Have git leave the drafts out, for everyone who has the repository."""
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(drafts_in(root) / "x")]).returncode:
        path = root / ".assetcraft" / ".gitignore"
        path.parent.mkdir(exist_ok=True)
        before = path.read_text() if path.exists() else ""
        path.write_text(before + ("\n" if before and not before.endswith("\n") else "") + IGNORE)
        print(f"note: {path.relative_to(root)} has git leave out what's being tried. Commit it with the project")


def asset_folder(object):
    """Every version that's being tried for one character, place or other object, whichever skill makes it. Git ignores it."""
    root = repo()
    ignore_drafts(root)
    keep_name(root)
    d = drafts_in(root) / object
    d.mkdir(parents=True, exist_ok=True)
    return d


def draft_folder_of(path):
    """The object's folder, if this file is one of the drafts."""
    d = path.resolve().parent
    return d if d.parts[-3:-1] == (".assetcraft", "drafts") else None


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


def plain(name):
    """A name in only a to z, 0 to 9 and dashes, for a file or an address. Any other letter is in it by its number, so that two names in
    Japanese differ. "" for one with nothing to go by."""
    spelled = re.sub(r"[^\x00-\x7f]", lambda c: f"-{ord(c[0]):x}-", unicodedata.normalize("NFC", name).lower())
    return re.sub(r"[^a-z0-9]+", "-", spelled).strip("-")


def free_name(d, stem, ext):
    """A file that's free to write in d. Makers take a while, and another command may have cleared the empty folder meanwhile, so it's made again here."""
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{stem}{ext}"
    i = 2
    while p.exists():
        p = d / f"{stem}-{i}{ext}"
        i += 1
    return p


def log(d, entry):
    if draft_folder_of(d / "prompts.jsonl"):  # also when the user chose the file's place with -o
        keep_name(d.resolve().parents[2])
    entry["time"] = datetime.datetime.now().isoformat(timespec="seconds")
    with (d / "prompts.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")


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


def is_file(path):
    """Whether it's there. What names a palette can be its colors instead, and a line of many is too long to be a file's name, which is an error."""
    try:
        return path.is_file()
    except OSError:
        return False


def portable(root, text):
    """A path as it's written in the repository: from its root, and never with the folders of this computer."""
    path = Path(text)
    if not path.is_absolute():
        return text
    return str(path.relative_to(root)) if path.is_relative_to(root) else path.name


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def files_told(names, most=5):
    """A few of them, and how many more."""
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def size(paths):
    return in_words(sum(p.stat().st_size for p in paths))


def in_words(n):
    """So many bytes."""
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"
