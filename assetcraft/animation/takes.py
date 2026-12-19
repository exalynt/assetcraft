"""Each clip Wan made and what was done with it, in ~/.local/share/assetcraft/takes/<repo>/<character>/<move>/<take>/."""
import json
import re
import sys

import numpy as np
from PIL import Image

from ..shared.files import HOME, repo

WORK = HOME / "takes"
TICK = 31  # ms: half of one of Wan's frames, and the unit of every length here


def home(name):
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", name):
        sys.exit("A name is <character>/<move>, such as wrecker/smash.")
    return WORK / repo().name / name


def takes(name):
    return sorted(int(p.name) for p in home(name).glob("[0-9]*") if (p / "settings.json").exists())


def open_take(name, number=None):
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
