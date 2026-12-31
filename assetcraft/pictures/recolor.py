"""Gives a finished picture's colors others, an outline, or its place on the bottom edge of its frame, and nothing else. Colors are never mixed.

A sheet stays a sheet, cut and timed as it was, and each change is made to all of it, but for seating it, which is for one picture."""
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

from ..game.made import logged
from ..shared.files import draft_folder_of, log, out_dir, portable, published_in, repo
from .add import place_for
from .drawing import outline, ramp, recolor, seat

KEPT = ("type", "sheet", "slices", "damage", "over")  # what's said of a picture that still goes for it in other colors


def said_of(path):
    """What's known of a draft or a published picture: how it's cut, timed and stretched."""
    if draft_folder_of(path):
        return logged(path.parent).get(path.name, {})
    root = repo()
    return said_of_published(root, path) if path.is_relative_to(published_in(root).resolve()) else {}


def said_of_published(root, path):
    from ..canvas.game import finished_moves, published_of
    from ..project.assets import all_of

    object = path.parent.name
    for asset in (x for o in all_of(root)[1] if o.id == object for x in o.assets if x.published):
        for file, facts, _ in published_of(root, asset, finished_moves(root, object)):
            if file.resolve() == path:
                facts = facts(*Image.open(path).size) if callable(facts) else facts
                return (asset.published.get("recipe") or [{}])[0] | {"type": asset.type} | ({"sheet": facts} if facts else {})
    return {}


def in_order(picture, sheet):
    """A sheet that shows each of its frames once, one after the other. One made with Wan can hold a drawing twice, or show it again later."""
    from ..game.drawn import laid_out

    if not (steps := sheet.get("steps")):
        return picture, sheet
    w, h = sheet["w"], sheet["h"]
    cols = picture.width // w
    frames = [picture.crop((n % cols * w, n // cols * h, n % cols * w + w, n // cols * h + h)) for n, _ in steps]
    return laid_out(frames), {"w": w, "h": h, "frames": len(frames), "ms": [ms for _, ms in steps], "loop": bool(sheet.get("loop"))}


# docqet:implements capability:recolor-picture rule:finished-art-is-true-pixels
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
    source = said_of(a.picture.resolve())
    if a.seat and (source.get("sheet") or source.get("slices")):
        sys.exit(f"{a.picture.name} is a sheet, and --seat is for one picture.")
    if source.get("sheet"):
        picture, sheet = in_order(picture, source["sheet"])
        source = source | {"sheet": sheet}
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
            **{k: v for k, v in settings.items() if v}, **{k: source[k] for k in KEPT if source.get(k)}})
    print(to, "x".join(map(str, picture.size)))
