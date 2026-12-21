"""Each clip Wan made and what was done with it, in ~/.local/share/assetcraft/takes/<project>/<character>/<move>/<take>/.

A published animation has none left. What's kept of it in the game's .assetcraft/ makes one again, whenever something needs it.
"""
import hashlib
import json
import math
import re
import shutil
import sys

import numpy as np
from PIL import Image

from ..effects.own import copy_codes, kept_in
from ..shared.files import NAME, drafts_in, kept_here, portable, repo, sources_in

COLUMNS = 7  # of drawings, on the page that's kept
TICK = 31  # ms: half of one of Wan's frames, and the unit of every length here


def home(name):
    if not NAME.fullmatch(name):
        sys.exit("A name is <character>/<move>, such as wrecker/smash.")
    return kept_here("takes", repo()) / name


def takes(name):
    return sorted(int(p.name) for p in home(name).glob("[0-9]*") if (p / "settings.json").exists())


def kept_of(name):
    """The folder with what's kept of it, if it's published."""
    object, move = name.split("/")
    folder = sources_in(repo()) / object / "animation" / move
    return folder if (folder / "settings.json").is_file() else None


def animations(object):
    """The names of all its animations: those being tried, and those published."""
    places = [p.parent.parent for p in (kept_here("takes", repo()) / object).glob("*/*/settings.json") if p.parent.name.isdigit()]
    places += [p.parent for p in (sources_in(repo()) / object / "animation").glob("*/settings.json")]
    return sorted({p.name for p in places if re.fullmatch(r"[a-z0-9-]+", p.name)})


def is_draft(name):
    """Whether it's being worked on. Everything that changes an animation writes its preview."""
    return (drafts_in(repo()) / f"{name}.webp").is_file()


def as_published(name, folder):
    """Make the take that was published the current one, from what's kept of it if it isn't here."""
    have = takes(name)
    number = next((n for n in reversed(have) if same_take(home(name) / str(n), folder)), None)
    if number is None:
        s, frames = load_animation(folder)
        number = have[-1] + 1 if have else 1
        d = home(name) / str(number)
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        shutil.copyfile(folder / "sprite.png", d / "sprite.png")
        np.save(d / "drawings.npy", frames)
        copy_codes(s["effects"], folder, d)
        (d / "settings.json").write_text(json.dumps(s, indent=1))
    (home(name) / "current").write_text(str(number))


def open_take(name, number=None):
    home(name)  # which says so when it isn't a name
    if (folder := kept_of(name)) and not is_draft(name):
        as_published(name, folder)
    have = takes(name)
    if not have:
        sys.exit(f"There's no {name} yet. `list` has what there is.")
    current = home(name) / "current"
    number = number or (int(current.read_text()) if current.exists() else have[-1])
    if number not in have:
        sys.exit(f"{name} has takes {', '.join(map(str, have))}.")
    d = home(name) / str(number)
    return d, json.loads((d / "settings.json").read_text())


def keep_take(d, s):
    (d / "settings.json").write_text(json.dumps(s, indent=1))
    (d.parent / "current").write_text(d.name)


def kept_order(s):
    return list(dict.fromkeys(f for f, _ in s["plan"]))


def look_of(s, frames):
    """The same for two animations whose sheets are the same."""
    return hashlib.sha1(np.ascontiguousarray(frames[kept_order(s)]).tobytes()).hexdigest()


# ---------------------------------------------------------------- what's kept of one that's published

def packed(frames):
    """All of the drawings on one page, which is half the size of any other way, and can be looked at."""
    n, h, w = frames.shape[:3]
    page = np.zeros((math.ceil(n / COLUMNS) * h, COLUMNS * w, 4), "uint8")
    for i, f in enumerate(frames):
        y, x = i // COLUMNS * h, i % COLUMNS * w
        page[y:y + h, x:x + w] = f
    return page


def save_animation(root, name, to):
    d, s = open_take(name)
    frames = np.load(d / "drawings.npy")
    s = {k: v for k, v in s.items() if k != "touching"}
    s["sprite"] = portable(root, s["sprite"])
    to.mkdir(parents=True, exist_ok=True)
    Image.fromarray(packed(frames)).save(to / "drawings.webp", lossless=True, method=6, exact=True)
    shutil.copyfile(d / "sprite.png", to / "sprite.png")
    copy_codes(s["effects"], d, to)
    (to / "settings.json").write_text(json.dumps({**s, "drawn": len(frames)}, indent=1) + "\n")
    if not (load_animation(to)[1] == frames).all():
        sys.exit(f"The drawings of {name} didn't come back the same, so nothing was published.")


def load_animation(folder):
    s = json.loads((folder / "settings.json").read_text())
    page = np.asarray(Image.open(folder / "drawings.webp").convert("RGBA"))
    n, side = s.pop("drawn"), page.shape[1] // COLUMNS
    return s, np.array([page[i // COLUMNS * side:(i // COLUMNS + 1) * side, i % COLUMNS * side:(i % COLUMNS + 1) * side] for i in range(n)])


def same_take(d, folder):
    """Whether this take is what's kept in that folder."""
    root, s = repo(), json.loads((d / "settings.json").read_text())
    s = {k: portable(root, v) if k == "sprite" else v for k, v in s.items() if k != "touching"}
    kept, frames = load_animation(folder)
    if s != kept or [p.read_bytes() for p in kept_in(d, s["effects"]).values()] != [p.read_bytes() for p in kept_in(folder, s["effects"]).values()]:
        return False
    now = np.load(d / "drawings.npy")
    return now.shape == frames.shape and bool((now == frames).all())


# ---------------------------------------------------------------- the sprite it starts from


def read_sprite(path, crop):
    im = Image.open(path).convert("RGBA")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    a = np.asarray(im).copy()
    a[a[..., 3] < 128] = 0
    a[a[..., 3] > 0, 3] = 255
    if not a[..., 3].any():
        sys.exit("There's nothing in that part of the picture.")
    if a[..., 3].all():
        sys.exit("The sprite needs a transparent background. `assetcraft cutout` or `assetcraft pixelate --transparent model` makes one.")
    return Image.fromarray(a).crop(Image.fromarray(a).getbbox())


def sprite_of(source, crop=None):
    """A picture of a sprite, or a frame of an animation, such as goblin/turn@24."""
    if m := re.fullmatch(r"([a-z0-9-]+/[a-z0-9-]+)@(\d+)", source):
        d, _ = open_take(m[1])
        frames = np.load(d / "drawings.npy")
        if int(m[2]) >= len(frames):
            sys.exit(f"{m[1]} has frames 0 to {len(frames) - 1}.")
        return Image.fromarray(frames[int(m[2])])
    return read_sprite(source, crop)
