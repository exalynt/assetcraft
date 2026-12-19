"""Turns a large picture into true pixels, at a standard size."""
import sys

from ..shared.files import log_made
from ..shared.palette import nearest, pick_palette, read_palette
from ..shared.sizes import SCENES
from .cutout import cut_out, outputs_for


def pixelate_all(args):
    """Each grid cell takes the palette color most of it has, instead of a blend of them all, so edges stay crisp.

    Several inputs share one palette and one pixel size, so a character keeps its colors from frame to frame.
    """
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    if bool(args.width) == bool(args.size):
        sys.exit("Pass --size for a sprite, or -w for a whole scene.")
    if args.tall and not args.size:
        sys.exit("--tall goes with --size.")
    outs = outputs_for(args.input, args.output, f"-{args.size or args.width}")
    pictures = []
    for path in args.input:
        if args.transparent == "model":
            img = cut_out(path)
        else:
            img = Image.open(path).convert("RGBA")
            if args.transparent:
                img = key_out(img, args.transparent, args.tolerance)
        a = np.asarray(img)
        solid = a[..., 3] >= 128
        if not solid.any():
            sys.exit(f"Nothing is left of {path} once its background is gone. Try another --transparent.")
        # The outermost pixels are mixed with the background, so they don't get a say in the colors.
        sure = ndimage.binary_erosion(solid, iterations=2, border_value=1)
        pictures.append((a[..., :3], solid, sure if sure.any() else solid))

    if args.palette:
        palette = read_palette(args.palette)
    else:
        palette = pick_palette(np.concatenate([rgb[sure] for rgb, _, sure in pictures]), args.colors)

    if args.size:
        if pictures[0][1].all():
            sys.exit("A sprite needs its background gone: add --transparent model.")
        rows, cols = (np.ptp(np.nonzero(pictures[0][1].any(axis))[0]) + 1 for axis in (1, 0))
        room = args.size - 2 * (args.size // 16)
        cell = rows / args.tall if args.tall else max(rows, cols) / room
    else:
        cell = pictures[0][0].shape[1] / args.width
    for source, (rgb, solid, sure), out in zip(args.input, pictures, outs):
        h, w = solid.shape
        gw, gh = max(1, round(w / cell)), max(1, round(h / cell))
        where = (np.arange(h) * gh // h)[:, None] * gw + np.arange(w) * gw // w
        votes = np.bincount((where * len(palette) + nearest(rgb, palette)).ravel(),
                            weights=np.where(sure, 1, solid * 0.01).ravel(), minlength=gw * gh * len(palette))
        index = votes.reshape(gh, gw, -1).argmax(-1)
        share = np.bincount(where.ravel(), weights=solid.ravel(), minlength=gw * gh) / np.bincount(where.ravel())
        alpha = share.reshape(gh, gw) >= 0.5
        # A pixel on its own is dirt left from the background.
        alpha &= ndimage.convolve(alpha.astype(int), np.ones((3, 3), int), mode="constant") > 1
        small = np.dstack([palette[index] * alpha[..., None], alpha * 255]).astype("uint8")
        done = Image.fromarray(small, "RGBA")
        if args.size:
            done = on_square(done, args.size)
            gw = gh = args.size
        elif over := next((gh - y for x, y in SCENES if x == gw and 0 < gh - y <= 3), 0):
            # Pictures are multiples of 16 tall, so a 16:9 one is a little too tall.
            gh -= over
            done = done.crop((0, over // 2, gw, over // 2 + gh))
        if not args.size and (gw, gh) not in SCENES:
            print(f"note: {gw}x{gh} isn't a standard size. Sprites take --size, and scenes are", ", ".join(f"{x}x{y}" for x, y in SCENES))
        done.resize((gw * args.scale, gh * args.scale), Image.NEAREST).save(out)
        log_made(out, {"kind": "pixelate", "from": [source], "together": args.input if len(args.input) > 1 else None, "size": args.size, "tall": args.tall,
                       "width": args.width, "colors": args.colors, "palette": args.palette, "scale": args.scale, "transparent": args.transparent,
                       "tolerance": args.tolerance})
        print(out, f"{gw}x{gh}", f"{len(np.unique(index[alpha]))} colors", f"x{args.scale}" if args.scale > 1 else "")


def on_square(sprite, size):
    """Pixel for pixel on a standard square: in the middle, standing a sixteenth above the bottom, as every frame of it will."""
    sprite = sprite.crop(sprite.getbbox())
    floor = size - size // 16
    if sprite.width > size or sprite.height > floor:
        sys.exit(f"The sprite is {sprite.width}x{sprite.height}, too big for {size}x{size}. Use a bigger --size.")
    from PIL import Image
    page = Image.new("RGBA", (size, size))
    page.paste(sprite, ((size - sprite.width) // 2, floor - sprite.height))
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
