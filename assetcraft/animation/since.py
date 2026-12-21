"""What has changed about a character since an animation of it was made. `animate again` goes by the words and the sprite of back then, so it says so."""
import json

import numpy as np
from PIL import Image

from ..shared.docs import read
from ..shared.files import repo, sources_in
from .takes import is_draft, kept_of, open_take


def look_in_doc(character):
    """What its own doc says it looks like, in one line."""
    doc = read(repo()).object(character)
    return plain(doc.data.get("look")) if doc else ""


def plain(text):
    return " ".join(str(text or "").split()).rstrip(".")


def changed_since(name, s, sprite):
    """A line for each thing that isn't as it was, with what to do about it. Without `sprite`, it says nothing about that: another was just picked."""
    character = name.split("/")[0]
    now, was, words = look_in_doc(character), s.get("look"), plain(s.get("character"))
    # One from before that was kept has only the words it was made with, which the skill takes from the look.
    if now and words and now not in (words, was):
        yield (f"object:{character}'s look has changed since {name} was made, or it was made with other words. It goes by these: {words}. "
               f"The look is: {now}. To go by that, give it as --character, and check what --does calls each part")
    if sprite and "@" not in str(s.get("sprite", "@")) and (new := newer_sprite(character, sprite)):
        yield f"{name} was made from another picture than {new}, which is published now. To make it from that: assetcraft animate again {name} --sprite {new}"


def newer_sprite(character, sprite):
    """The character's published sprite, if it has just one and this isn't it."""
    root, doc = repo(), read(repo()).object(character)
    sprites = {e["id"] for e in doc.assets if e.get("type") == "sprite"} if doc else set()
    found = [f for p in (sources_in(root) / character / "picture").glob("*/source.json") if p.parent.name in sprites
             for f in json.loads(p.read_text())["finished"] if (root / f).is_file()]
    return found[0] if len(found) == 1 and not same_picture(Image.open(root / found[0]), sprite) else None


def same_picture(a, b):
    """Whether two sprites are the same, wherever they stand in their frames."""
    a, b = (np.asarray(im.crop(im.getbbox())) for im in (a.convert("RGBA"), b.convert("RGBA")))
    return a.shape == b.shape and bool(((a == b) | ((a[..., 3:] == 0) & (b[..., 3:] == 0))).all())


def said_of(name):
    """The same for one that's there, without opening it as a draft."""
    folder = kept_of(name) if not is_draft(name) else None
    if folder:
        s = json.loads((folder / "settings.json").read_text())
    else:
        folder, s = open_take(name)
    return list(changed_since(name, s, Image.open(folder / "sprite.png")))
