"""Takes in a finished picture or sheet that was made somewhere else, as it is, so it's published and loaded like the rest."""
import shutil
import sys

import numpy as np
from PIL import Image

from ..animation.takes import animations
from ..shared.files import digest, log, out_dir

TYPES = ("sprite", "animation", "effect", "backdrop", "ui")
ENDINGS = (".png", ".webp")


def filled(sheet, w, h):
    """How many frames there are, up to the last one with anything in it. They go left to right, and then down."""
    cells = np.asarray(sheet.convert("RGBA"))[..., 3].reshape(sheet.height // h, h, sheet.width // w, w)
    seen = np.flatnonzero(cells.any((1, 3)))
    return int(seen[-1]) + 1 if len(seen) else 0


def facts_of(a, sheet):
    """What's needed to play it, after checking that it can be cut like that."""
    w, h = a.frame
    if min(w, h) < 1 or sheet.width % w or sheet.height % h:
        sys.exit(f"{a.picture} is {sheet.width}x{sheet.height}, which can't be cut into frames of {w}x{h}.")
    most = (sheet.width // w) * (sheet.height // h)
    frames = a.frames or filled(sheet, w, h)
    if not 0 < frames <= most:
        sys.exit(f"{a.picture} has room for {most} frames of {w}x{h}, not {frames}." if frames else f"{a.picture} is empty.")
    if frames > 1 and not a.ms:
        sys.exit("Say how long each frame is shown: --ms 80, or --ms 80,80,200 with one for each.")
    ms = a.ms or [100]
    if len(ms) not in (1, frames):
        sys.exit(f"--ms has {len(ms)} times, and there are {frames} frames. Give one for all of them, or one for each.")
    facts = {"w": w, "h": h, "frames": frames, "ms": ms if len(ms) > 1 else ms[0], "loop": a.loop}
    if a.origin:
        if a.origin[0] >= w or a.origin[1] >= h:
            sys.exit(f"--origin is a place in a frame, and {a.origin[0]},{a.origin[1]} is outside {w}x{h}.")
        facts |= {"origin": list(a.origin), "own": [0, 0, w, h]}
    return facts


def place_for(d, stem, end, picture):
    """Another picture for the same asset is another version of it, and the same one again takes its own place."""
    n, sha1 = 1, digest(picture)
    while (to := d / f"{stem if n == 1 else f'{stem}-{n}'}{end}").exists() and digest(to) != sha1:
        n += 1
    return to


# docqet:implements rule:changed-picture-is-another-version
def places_for(d, stem, end, look, picture):
    """The same for one that's written with a second picture to look at, which ends in `look`: both places, by one number."""
    n, sha1 = 1, digest(picture)
    while True:
        sheet, page = (d / f"{stem if n == 1 else f'{stem}-{n}'}{e}" for e in (end, look))
        if digest(sheet) == sha1 if sheet.exists() else not page.exists():
            return sheet, page
        n += 1


# docqet:implements capability:add-outside-art
# docqet:gap gap:outside-sound-not-taken-in
def add(a):
    if a.picture.suffix.lower() not in ENDINGS:
        sys.exit(f"{a.picture} isn't a .png or a .webp.")
    try:
        with Image.open(a.picture) as sheet:
            sheet.load()
            moves = getattr(sheet, "n_frames", 1) > 1
    except OSError:
        sys.exit(f"{a.picture} isn't a picture.")
    if moves:
        sys.exit(f"{a.picture} moves by itself. Put its frames beside each other in one still picture, and say their size with --frame.")
    if not a.frame and (extra := next((k for k in ("frames", "ms", "loop", "origin") if getattr(a, k)), None)):
        sys.exit(f"--{extra} is for a sheet, so say how big one frame of it is with --frame.")
    type = a.type or ("animation" if a.frame else "sprite")
    if a.origin and type != "effect":
        sys.exit("--origin is only for --type effect.")
    facts = a.frame and facts_of(a, sheet)
    d, what = out_dir(a.name)
    if what in animations(d.name):
        sys.exit(f"{a.name} is an animation that was made here. Give this one another name.")
    # What it's called says that it's a sheet, as for one that's made here.
    to = place_for(d, what, f"{'-sheet' if facts else ''}{a.picture.suffix.lower()}", a.picture)
    if not to.exists():
        shutil.copyfile(a.picture, to)
    log(d, {"kind": "added", "what": what, "type": type, "file": to.name, **({"sheet": facts} if facts else {})})
    print(to, f"{facts['frames']} frames of {facts['w']}x{facts['h']}" if facts else f"{sheet.width}x{sheet.height}")
