"""Makes the skills in each target the same as this assetcraft's, and changes nothing that isn't its own."""
import shutil
from pathlib import Path

from .report import fail
from .skills import digest, kit, read_folder, write_lock
from .targets import ordered, target
from .version import version


def old_link(place):
    """A link that an assetcraft from before made to a skill in its clone."""
    return place.is_symlink() and place.name.startswith("assetcraft-")


def write_skill(place, files, report):
    have = read_folder(place)
    if have == files:
        return report.file("ok", place)
    was_link = place.is_symlink()
    new, old = place.with_name(f".{place.name}.new"), place.with_name(f".{place.name}.old")
    for p in (new, old):
        shutil.rmtree(p, ignore_errors=True)
    for path, data in files.items():
        (new / path).parent.mkdir(parents=True, exist_ok=True)
        (new / path).write_bytes(data)
    # Moved into place once it's whole, so that stopping halfway doesn't leave a skill that looks finished.
    if was_link:
        place.unlink()
    elif have is not None:
        place.rename(old)
    new.rename(place)
    shutil.rmtree(old, ignore_errors=True)
    report.file("updated" if have is not None or was_link else "added", place, "it was a link to a clone" if was_link else "")


def take_away(place, report):
    if place.is_symlink():
        place.unlink()
    elif place.is_dir():
        shutil.rmtree(place)
    else:
        return
    report.file("removed", place)


def apply(names, lock, report):
    """Make the skills in these targets match this assetcraft, and take them out of the others the lock has."""
    skills = kit()
    lock = lock or {"targets": {}}
    had = lock["targets"]
    # Look before changing anything, so a folder that isn't ours stops it with nothing done.
    taken = []
    for t in map(target, names):
        before = had.get(t.name)
        ours = set(before["installed"]) if before and Path(before["skills"]) == t.skills() else set()
        taken += [str(t.skills() / s) for s in skills if (t.skills() / s).exists() and not old_link(t.skills() / s) and s not in ours]
    if taken:
        fail("These are already there, and assetcraft didn't put them there. Move them away, then run this again:\n  "
             + "\n  ".join(sorted(set(taken))))

    targets = {}
    for t in map(target, ordered(names)):
        folder = t.skills()
        before = had.get(t.name, {})
        for name in skills:
            write_skill(folder / name, skills[name], report)
        # What an earlier assetcraft installed and this one doesn't have, or what's in a folder the target has moved from.
        for name in before.get("installed", []):
            old = Path(before["skills"]) / name
            if name not in skills or old.parent != folder:
                take_away(old, report)
        for place in sorted(folder.glob("assetcraft-*")):
            if old_link(place) and place.name not in skills:
                take_away(place, report)
        targets[t.name] = {"skills": str(folder), "installed": sorted(skills)}
    for name, before in had.items():
        if name not in targets:
            for skill in before.get("installed", []):
                take_away(Path(before["skills"]) / skill, report)
    twice_note(targets, report)
    write_lock({"version": version(), "kit": digest(skills), "targets": targets})
    return targets


def twice_note(targets, report):
    twice = [a.label for t in map(target, targets) for a in t.agents if a.twice]
    if twice and "claude" in targets:
        report.note(f"{' and '.join(twice)} read ~/.claude/skills as well as ~/.agents/skills, so they can list each skill twice. "
                    "Cursor can turn that off in its settings.")
