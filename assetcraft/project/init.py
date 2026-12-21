"""Sets a game up for assetcraft, and moves what an older assetcraft left in it."""
import os
import re
import shutil
import sys

import yaml

from ..animation import overlay
from ..animation.takes import WORK
from ..game.sources import rewritten
from ..shared.docs import drop_statuses, files, new_doc, read
from ..shared.files import WAS_SEQUENCE, assets, ignore_drafts, older, repo

# What can be said of everything in a collection. It's all optional, so it starts as comments.
STYLE = """# Any of these that say something, without the #:
# theme: a sleepy bog that's up to something. Funny and a little creepy, never scary
# look: fat, round shapes with dark outlines, 2 to 3 shades each
# colors: art/toad.webp
# move: long, lazy waits, then one sudden snap
# sound: mud, skin, reeds and air
# music: slow and plucky, with bass clarinet and wood blocks, about 80 bpm
# never: blood, neon, anything sleek
"""


def init(a):
    root = repo()
    for place in older(root):
        renamed_kind(root, place) if place.name == WAS_SEQUENCE else bring_over(root, place)
    ignore_drafts(root)
    docs = read(root)
    if had := [str(d.path.relative_to(root)) for d in docs.of("object") if drop_statuses(d)]:
        print("took out each asset's status, which its files say now:", ", ".join(had))
    if have := docs.of("collection"):
        print("its collection:" if len(have) == 1 else "its collections:", ", ".join(str(d.path.relative_to(root)) for d in have))
    else:
        name = a.name or re.sub(r"[-_]+", " ", root.name).strip().capitalize()
        id = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or sys.exit(f"{name} has no letters to make an ID of. Give another name.")
        print("its collection:", new_doc(root, "collection", id, name, STYLE).relative_to(root))
        print("  Say in it what the project is, and how everything in it should look and sound. An agent can draft it, with assetcraft-organize")
    docs = read(root)
    if plain := [p for p in files(root) if p not in {d.path for d in docs.all.values()} | {p for p, _ in docs.wrong}]:
        print("not docs yet, since they have no frontmatter:", ", ".join(str(p.relative_to(root)) for p in plain))
    if plans := sorted(assets(root).rglob("plan.md")):
        print("plans from an older assetcraft, for an agent to move into each object's doc:", ", ".join(str(p.relative_to(root)) for p in plans))


def bring_over(root, place):
    """.assets/<object>/ and .assetcraft/sources/<object>/ are one folder now."""
    if taken := [p for p in place.glob("*/*") if (assets(root) / p.relative_to(place)).exists()]:
        names = ", ".join(str(p.relative_to(root)) for p in taken[:5])
        sys.exit(f"{names} can't move to {assets(root).relative_to(root)}, which has that already. Nothing was moved.")
    for folder in sorted(p for p in place.iterdir() if p.is_dir()):
        to = assets(root) / folder.name
        for path in folder.rglob("*.yaml"):
            say_where(root, place, path, assets(root) / path.parent.relative_to(place))
        to.mkdir(parents=True, exist_ok=True)
        for path in list(folder.iterdir()):
            shutil.move(path, to / path.name)
        folder.rmdir()
        print(f"moved: {to.relative_to(root)}, from {folder.relative_to(root)}")
    if not any(place.iterdir()):
        place.rmdir()
    home = [WORK / root.name, overlay.WORK / root.name]
    for path in [*assets(root).rglob("prompts.jsonl"), *assets(root).rglob("source.json"), *(p for h in home for p in h.rglob("settings.json"))]:
        text = path.read_text()
        if (now := re.sub(r"(?<![\w-])\.assets/", ".assetcraft/assets/", text)) != text:
            path.write_text(now)


def renamed_kind(root, place):
    """What's kept of an object's sequences, from when they were called scenes."""
    to = place.with_name("sequence")
    if taken := [p.name for p in place.iterdir() if (to / p.name).exists()]:
        sys.exit(f"{', '.join(taken)} can't move to {to.relative_to(root)}, which has that already.")
    to.mkdir(exist_ok=True)
    for path in list(place.iterdir()):
        shutil.move(path, to / path.name)
    place.rmdir()
    for path in to.glob("*/source.json"):
        path.write_text(path.read_text().replace(f'"kind": "{WAS_SEQUENCE}"', '"kind": "sequence"'))
    print(f"moved: {to.relative_to(root)}, from {place.relative_to(root)}")


def say_where(root, place, path, to):
    """A sequence's or a rig's paths are from its own folder, which is going somewhere else."""
    try:
        spec = yaml.safe_load(path.read_text())
    except yaml.YAMLError:
        return
    names = {}

    def moved(value):
        if isinstance(value, dict):
            return {k: moved(v) for k, v in value.items()}
        if isinstance(value, list):
            return [moved(v) for v in value]
        if isinstance(value, str) and value.startswith("../") and (path.parent / value).is_file():
            there = (path.parent / value).resolve()
            there = assets(root) / there.relative_to(place) if there.is_relative_to(place) else there
            names[value] = os.path.relpath(there, to)
            return names[value]
        return value
    spec = moved(spec)
    if names:
        path.write_text(rewritten(path.read_text(), names, spec))
