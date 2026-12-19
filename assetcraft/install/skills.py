"""The skills in this assetcraft, and the lock of those that were copied."""
import hashlib
import json

from ..shared.files import HOME
from .report import fail
from .version import PACKAGE, ROOT, version

# In the package once it's built, and beside it in a clone. The package's own comes first, since anything can be beside an installed one.
SKILLS = next((p for p in (PACKAGE / "kit", ROOT / "kit") if p.is_dir()), PACKAGE / "kit")
LOCK = HOME / "install.json"


def read_folder(folder):
    """Each file in a skill's folder, by its path in it, or None when there's no folder."""
    if folder.is_symlink() or not folder.is_dir():
        return None
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def kit():
    """The skills this assetcraft has, by name."""
    return {s.parent.name: read_folder(s.parent) for s in sorted(SKILLS.glob("*/SKILL.md"))}


def digest(skills):
    h = hashlib.sha256()
    for name, files in sorted(skills.items()):
        for path, data in files.items():
            h.update(f"{name}/{path}\0{len(data)}\0".encode())
            h.update(data)
    return h.hexdigest()


def read_lock():
    try:
        return json.loads(LOCK.read_text())
    except FileNotFoundError:
        return None
    except ValueError:
        fail(f"{LOCK} isn't what assetcraft wrote. Move it away, then run: assetcraft install")


def write_lock(lock):
    if not lock["targets"]:
        return LOCK.unlink(missing_ok=True)
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    new = LOCK.with_suffix(".new")
    new.write_text(json.dumps(lock, indent=2) + "\n")
    new.replace(LOCK)


def stale():
    """What to run, when the skills installed are from another assetcraft, or nothing."""
    try:
        lock = read_lock()
        return "assetcraft update --skills-only" if lock and lock.get("kit") != digest(kit()) else None
    except (OSError, SystemExit):
        return None


def summary():
    """One line about the skills, for `assetcraft status`."""
    lock = read_lock()
    if not lock:
        return "skills: not installed. Run: assetcraft install"
    where = ", ".join(lock["targets"])
    run = stale()
    return f"skills: for {where}, " + (f"from assetcraft {lock['version']}, not this one. Run: {run}" if run else f"current ({version()})")
