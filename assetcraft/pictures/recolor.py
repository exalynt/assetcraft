"""Gives a finished picture's colors others, an outline, or its place on the bottom edge of its frame, and nothing else. Colors are never mixed.

A sheet stays a sheet, cut and timed as it was, and each change is made to all of it, but for seating it, which is for one picture."""
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

from ..game.made import logged
from ..shared.files import draft_folder_of, log, out_dir, portable, repo
from .add import place_for
from .drawing import outline, ramp, recolor, seat


def run(a):
    if not a.picture.is_file():
        sys.exit(f"There's no {a.picture}.")
    if not (a.map or a.ramp or a.outline or a.seat):
        sys.exit("Say what to change: --map, --ramp, --outline or --seat.")
    if a.among and not a.ramp:
        sys.exit("--among says which pixels --ramp is for.")
    try:
        picture = Image.open(a.picture).convert("RGBA")
    except OSError:
        sys.exit(f"{a.picture} isn't a picture.")
    alpha = picture.getchannel("A")
    if any(0 < v < 255 for v in set(alpha.getdata())):
        sys.exit(f"{a.picture} has pixels that are partly see-through, so it isn't finished pixel art. `assetcraft pixelate` makes it that.")
    source = logged(a.picture.resolve().parent).get(a.picture.name, {}) if draft_folder_of(a.picture.resolve()) else {}
    if a.seat and source.get("sheet"):
        sys.exit(f"{a.picture.name} is a sheet, and --seat is for one picture.")
    if a.map:
        picture = recolor(picture, dict(a.map))
    if a.ramp:
        picture = ramp(picture, a.ramp, among=a.among)
    if a.outline:
        picture = outline(picture, a.outline, corners=a.corners)
    if a.seat:
        picture = seat(picture, gap=a.gap)
    d, what = out_dir(a.name)
    with tempfile.TemporaryDirectory() as tmp:
        made = Path(tmp) / "made.png"
        picture.save(made, optimize=True)
        to = place_for(d, what, "-sheet.png" if source.get("sheet") else ".png", made)
        if not to.exists():
            shutil.copyfile(made, to)
    settings = {"map": {k: v for k, v in a.map} if a.map else None, "ramp": a.ramp, "among": a.among, "outline": a.outline,
                "corners": a.corners or None, "seat": a.seat or None, "gap": a.gap or None}
    log(d, {"kind": "recolor", "what": what, "file": to.name, "from": [portable(repo(), str(a.picture.resolve()))],
            **{k: v for k, v in settings.items() if v}, **{k: source[k] for k in ("type", "sheet") if k in source}})
    print(to, "x".join(map(str, picture.size)))
