"""Turns a large picture into true pixels, at a standard size."""
import re
import sys
from pathlib import Path
from types import SimpleNamespace

from ..shared.files import log_made
from ..shared.palette import nearest, oklab, pick_palette, read_palette
from ..shared.sizes import SCENES
from .cutout import cut_out, outputs_for

FAR = 0.11  # in OKLab, from the nearest color there is: another color, and not another shade of it
MUCH = 0.08  # of what changed, that's so far off that it gets colors of its own
NEW = 3  # of those: a shade for the light, one for the dark and one between
LARGE = ("image", "cutout", "repeat")  # what the log says made a large picture, which a small one is never written over


# docqet:implements capability:turn-into-pixel-art rule:finished-art-is-true-pixels
def pixelate_all(args):
    """Each grid cell takes the palette color most of it has, instead of a blend of them all, so edges stay crisp.

    Several inputs share one palette and one pixel size, so a character keeps its colors from frame to frame. With --each they share nothing,
    since they're versions to choose from.
    """
    import numpy as np

    if bool(args.width) == bool(args.size):
        sys.exit("Pass --size for a sprite, or -w for a whole scene.")
    if args.tall and not args.size:
        sys.exit("--tall goes with --size.")
    if args.each:
        outs = versions_for(args.input, args.output)
        not_over(args.input, outs, args.output)
        for source, out in zip(args.input, outs):
            pixelate_all(SimpleNamespace(**{**vars(args), "input": [source], "output": str(out), "each": False}))
        return
    outs = outputs_for(args.input, args.output, f"-{args.size or args.width}")
    not_over(args.input, outs, args.output)
    pictures = [cut(path, args.transparent, args.tolerance, args.crop) for path in args.input]
    if args.palette:
        palette = read_palette(args.palette)
    else:
        palette = pick_palette(np.concatenate([rgb[sure] for rgb, _, sure in pictures]), args.colors)
    cell = cell_of(pictures[0], args.size, args.tall, args.width, cut_off(pictures[0], args.crop))
    for source, picture, out in zip(args.input, pictures, outs):
        small = gridded(picture, cell, palette)
        at = standing(small, args.size, cut_off(picture, args.crop)) if args.size else None
        finish(args, source, placed(small, args.size, at), out, cell, at, {"palette": args.palette})


def finish(args, source, done, out, cell, at, more):
    """Write it, and say in the log all that's needed to make another that lines up with it."""
    import numpy as np
    from PIL import Image

    h, w = done.shape[:2]
    if not args.size and (w, h) not in SCENES:
        print(f"note: {w}x{h} isn't a standard size. Sprites take --size, and scenes are", ", ".join(f"{x}x{y}" for x, y in SCENES))
    Image.fromarray(done).resize((w * args.scale, h * args.scale), Image.NEAREST).save(out)
    log_made(out, {"kind": "pixelate", "what": re.sub(r"-s\d+(-\d+)?$", "", Path(out).stem), "from": [source],
                   "together": args.input if len(args.input) > 1 else None, "size": args.size, "tall": args.tall, "width": args.width, "colors": args.colors,
                   "scale": args.scale, "transparent": args.transparent, "tolerance": args.tolerance, "crop": args.crop,
                   "cell": cell, "at": at, **more})
    colors = len(np.unique(done[done[..., 3] > 0][:, :3], axis=0))
    print(out, f"{w}x{h}", f"{colors} colors", f"x{args.scale}" if args.scale > 1 else "")


def versions_for(inputs, output):
    """A file for each, numbered as the pictures they're from: robot.png is robot-s2.png for idea-s2.png. Or a folder, as without --each."""
    out = Path(output)
    if not out.suffix or len(inputs) == 1:
        return outputs_for(inputs, output, "")
    out.parent.mkdir(parents=True, exist_ok=True)
    numbers = [m[1] if (m := re.search(r"-s(\d+(?:-\d+)?)$", Path(i).stem)) else str(n) for n, i in enumerate(inputs, 1)]
    if len(set(numbers)) < len(numbers):
        numbers = [str(n) for n, _ in enumerate(inputs, 1)]
    return [out.with_name(f"{out.stem}-s{n}{out.suffix}") for n in numbers]


# docqet:implements rule:changed-picture-is-another-version
def not_over(inputs, outs, output):
    """Refuse to write over what it reads, or over any large picture in the log, which whatever came next would be made from without a word."""
    from ..game.made import logged

    read = {Path(i).resolve() for i in inputs}
    for out in map(Path, outs):
        kind = logged(out.parent).get(out.name, {}).get("kind")
        if out.resolve() in read or kind in LARGE:
            what = "one of the pictures it reads" if out.resolve() in read else f"a large picture that {kind} made"
            other = Path(output).with_stem(re.sub(r"-s\d+(-\d+)?$", "", Path(output).stem) + "-pixels") if Path(output).suffix else "another folder"
            sys.exit(f"{out} is {what}, and pixelate would write over it. Give -o another name, such as {other}.")


# ---------------------------------------------------------------- the steps

def cut(path, transparent, tolerance, crop=None):
    """Its colors, what of it isn't background, and what's surely the subject's own color. With `crop`, only what's in that box, before
    the background goes, so that the model never sees what's outside it."""
    import tempfile

    import numpy as np
    from PIL import Image
    from scipy import ndimage

    img = Image.open(path).convert("RGBA")
    if crop:
        img = cropped(img, crop, path)
    if transparent == "model" and crop:
        with tempfile.TemporaryDirectory() as tmp:
            img.save(Path(tmp) / "crop.png")
            img = cut_out(Path(tmp) / "crop.png")
    elif transparent == "model":
        img = cut_out(path)
    elif transparent:
        img = key_out(img, transparent, tolerance)
    a = np.asarray(img)
    solid = a[..., 3] >= 128
    if not solid.any():
        sys.exit(f"Nothing is left of {path} once its background is gone. Try another --transparent.")
    # The outermost pixels are mixed with the background, so they don't get a say in the colors.
    sure = ndimage.binary_erosion(solid, iterations=2, border_value=1)
    return a[..., :3], solid, sure if sure.any() else solid


def cropped(img, crop, path):
    x, y, w, h = crop
    if x + w > img.width or y + h > img.height:
        sys.exit(f"--crop {x},{y},{w},{h} goes past the edge of {path}, which is {img.width}x{img.height}.")
    return img.crop((x, y, x + w, y + h))


def cut_off(picture, crop):
    """Whether the crop cut through the subject at the bottom, so that it sits on the frame's bottom edge, as a bust or a portrait does."""
    return bool(crop) and bool(picture[1][-1].any())


def cell_of(picture, size, tall, width, seated=False):
    """How many of the large picture's pixels go in one of the finished one's. By itself it fills the frame but for a sixteenth on each side,
    and none at the bottom when it's `seated`."""
    import numpy as np

    solid = picture[1]
    if not size:
        return solid.shape[1] / width
    if solid.all():
        sys.exit("A sprite needs its background gone: add --transparent model.")
    rows, cols = (int(np.ptp(np.nonzero(solid.any(axis))[0])) + 1 for axis in (1, 0))
    room = size - 2 * (size // 16)
    return rows / tall if tall else max(rows / (room + size // 16 * seated), cols / room)


def cells(shape, cell):
    """Which cell each pixel of the large picture is in, counted along the rows, and how many cells there are down and across."""
    import numpy as np

    h, w = shape
    gw, gh = max(1, round(w / cell)), max(1, round(h / cell))
    return (np.arange(h) * gh // h)[:, None] * gw + np.arange(w) * gw // w, gh, gw


def gridded(picture, cell, palette):
    """The whole large picture as true pixels, where they are in it."""
    import numpy as np
    from scipy import ndimage

    rgb, solid, sure = picture
    where, gh, gw = cells(solid.shape, cell)
    if gh > solid.shape[0] or gw > solid.shape[1]:
        sys.exit("It's smaller than what it should become, and pixelate only makes a picture smaller. Give it the large picture, or a smaller size.")
    votes = np.bincount((where * len(palette) + nearest(rgb, palette)).ravel(),
                        weights=np.where(sure, 1, solid * 0.01).ravel(), minlength=gw * gh * len(palette))
    index = votes.reshape(gh, gw, -1).argmax(-1)
    share = np.bincount(where.ravel(), weights=solid.ravel(), minlength=gw * gh) / np.bincount(where.ravel())
    alpha = share.reshape(gh, gw) >= 0.5
    # A pixel on its own is dirt left from the background.
    alpha &= ndimage.convolve(alpha.astype(int), np.ones((3, 3), int), mode="constant") > 1
    return np.dstack([palette[index] * alpha[..., None], alpha * 255]).astype("uint8")


def standing(small, size, seated=False):
    """Where the grid's corner goes on a standard square, so that the sprite stands where `on_square` puts it, or on the bottom edge when it's `seated`."""
    import numpy as np

    rows, cols = (np.nonzero(small[..., 3].any(axis))[0] for axis in (1, 0))
    if not len(rows):
        sys.exit("Nothing is left of it at that size. Use a bigger --tall.")
    x, y = spot((int(np.ptp(cols)) + 1, int(np.ptp(rows)) + 1), size, seated)
    return [x - int(cols[0]), y - int(rows[0])]


def placed(small, size, at):
    """The grid on its square, or a scene without the few rows that are too many."""
    import numpy as np

    h, w = small.shape[:2]
    if not size:
        # Pictures are multiples of 16 tall, so a 16:9 one is a little too tall.
        over = next((h - y for x, y in SCENES if x == w and 0 < h - y <= 3), 0)
        return small[over // 2:h - (over - over // 2)]
    (x, y), page = at, np.zeros((size, size, *small.shape[2:]), small.dtype)
    top, left, bottom, right = max(0, y), max(0, x), min(size, y + h), min(size, x + w)
    if top < bottom and left < right:
        page[top:bottom, left:right] = small[top - y:bottom - y, left - x:right - x]
    return page


def spot(wide_and_tall, size, seated=False):
    """In the middle, standing a sixteenth above the bottom, as every frame of it will, or on the bottom edge."""
    (w, h), floor = wide_and_tall, size if seated else size - size // 16
    if w > size or h > floor:
        sys.exit(f"The sprite is {w}x{h}, too big for {size}x{size}. Use a bigger --size.")
    return (size - w) // 2, floor - h


def on_square(sprite, size):
    """Pixel for pixel on a standard square."""
    from PIL import Image

    sprite = sprite.crop(sprite.getbbox())
    page = Image.new("RGBA", (size, size))
    page.paste(sprite, spot(sprite.size, size))
    return page


def key_out(img, color, tolerance):
    import numpy as np

    a = np.asarray(img).astype(int)
    if color == "auto":
        corners = np.array([a[0, 0, :3], a[0, -1, :3], a[-1, 0, :3], a[-1, -1, :3]])
        key, top = np.median(corners, axis=0), corners[:2].mean(0)
        far = np.sqrt(((corners - top) ** 2).sum(-1)) > tolerance
        # A layer of a background, such as hills, fills the bottom corners, so there only the top ones count.
        if far[2:].all() and not far[:2].any():
            key = top
    else:
        c = color.lstrip("#")
        key = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)])
    dist = np.sqrt(((a[..., :3] - key) ** 2).sum(-1))
    a[..., 3] = np.where(dist <= tolerance, 0, a[..., 3])
    from PIL import Image
    return Image.fromarray(a.astype("uint8"), "RGBA")


# ---------------------------------------------------------------- a change to one that's finished

# docqet:implements capability:redraw-part-of-picture
def pixelate_onto(args, like):
    """Changed versions of a finished one's large picture, in its size, its place and its colors. A pixel whose part of the large picture is as
    it was stays as it is in the finished one, so nothing moves or shifts but what was changed, and what was touched up by hand is kept.

    `like` has the finished one's settings, and `before`, the large picture that the changed ones were drawn from.
    """
    import numpy as np
    from PIL import Image

    own = colors_of(like.finished)
    settings = SimpleNamespace(**{**like.settings, "input": args.input[:1]})
    before = np.asarray(Image.open(like.before).convert("RGB")).astype(int)
    outs = versions_for(args.input, args.output) if len(args.input) > 1 else outputs_for(args.input, args.output, "")
    not_over(args.input, outs, args.output)
    x, y, w, h = like.settings.get("crop") or (0, 0, before.shape[1], before.shape[0])
    for source, out in zip(args.input, outs):
        now = np.asarray(Image.open(source).convert("RGB")).astype(int)
        if now.shape != before.shape:
            sys.exit(f"{source} is {now.shape[1]}x{now.shape[0]}, and {like.before} is {before.shape[1]}x{before.shape[0]}. Draw it from that one, with --ref, "
                     f"and -W {before.shape[1]} -H {before.shape[0]}.")
        differs = (now != before).any(-1)[y:y + h, x:x + w]
        picture = cut(source, settings.transparent, settings.tolerance, like.settings.get("crop"))
        where, gh, gw = cells(differs.shape, like.cell)
        changed = np.bincount(where.ravel(), weights=differs.ravel(), minlength=gw * gh).reshape(gh, gw) > 0
        new = read_palette(args.new_colors) if args.new_colors else None if args.same_colors else new_colors(picture, changed.ravel()[where], own)
        palette = own if new is None else np.unique(np.vstack([own, new]), axis=0)
        settings.colors = len(palette)
        small = gridded(picture, like.cell, palette)
        if settings.size and small[..., 3].any():
            solid = small[..., 3] > 0
            if placed(solid, settings.size, like.at).sum() < solid.sum():
                print(f"CUT OFF: {source} goes past the {settings.size}x{settings.size} frame. Without --like, give it a bigger --size")
        mask = placed(changed, settings.size, like.at)
        done = np.where(mask[..., None], placed(small, settings.size, like.at), like.finished).astype("uint8")
        finish(settings, source, done, out, like.cell, like.at, {"palette": hexes(palette), "like": like.name})
        say_changes(done, like, mask)
        if len(added := [c for c in colors_of(done) if not (own == c).all(1).any()]):
            print(f"  it has colors that {like.name} doesn't: {hexes(added)}. Without them: --same-colors")


def colors_of(pixels):
    import numpy as np

    return np.unique(pixels[pixels[..., 3] > 0][:, :3], axis=0).astype(float)


def say_changes(done, like, mask):
    import numpy as np

    moved = (done != like.finished).any(-1)
    if not moved.any():
        return print(f"  the same as {like.name}, to the pixel")
    rows, cols = (np.nonzero(moved.any(axis))[0] for axis in (1, 0))
    print(f"  {int(moved.sum())} pixels are different from {like.name}, all from {cols[0]},{rows[0]} to {cols[-1]},{rows[-1]}")
    if lost := int((like.touched & mask).sum()):
        print(f"  {lost} of them had been touched up by hand, and that's gone where it was drawn again. Look there")


def hexes(colors):
    return ",".join("#%02x%02x%02x" % tuple(int(v) for v in c) for c in colors)


def new_colors(picture, changed, palette):
    """A few for what the finished one has no color for, such as a blue eye on a red robot, which would come out as the nearest one there is."""
    import numpy as np

    rgb, _, sure = picture
    pixels = rgb[sure & changed]
    if not len(pixels):
        return None
    off = oklab(pixels) - oklab(palette)[nearest(pixels, palette)]
    far = pixels[np.sqrt((off ** 2).sum(-1)) > FAR]
    return pick_palette(far, NEW) if len(far) > MUCH * len(pixels) else None
