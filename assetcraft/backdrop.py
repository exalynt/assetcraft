"""Backgrounds in layers that scroll past at different speeds, and start over without a seam.

  assetcraft backdrop repeat .assets/swamp/hills-s2.png      hills-s2-repeat.png, whose right edge runs on into its left. The cut is in its middle
  assetcraft backdrop scroll sky.png:0.1 hills.png:0.4 reeds.png:1 --name swamp/parallax     watch finished layers go by, the farthest first

`repeat` takes the large picture, before pixelate. Draw it a fifth wider than it has to be, such as 2304x1088 for 1920x1088: it keeps the stretch
whose two ends are most alike, and cuts along the line between them that shows the least.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from .assets import SCENES, free_name, log, log_made, oklab, out_dir

KEEP = 5 / 6  # of the width
BAND = 1 / 24  # of the width, where the two ends lie over each other and the cut runs


def seam(cost):
    """The path from top to bottom that costs the least: a column for each row, one step aside at most."""
    h, w = cost.shape
    total = cost.copy()
    for y in range(1, h):
        before = np.pad(total[y - 1], 1, constant_values=np.inf)
        total[y] += np.minimum(np.minimum(before[:-2], before[1:-1]), before[2:])
    path = np.empty(h, int)
    path[-1] = total[-1].argmin()
    for y in range(h - 2, -1, -1):
        lo = max(0, path[y + 1] - 1)
        path[y] = lo + total[y, lo:path[y + 1] + 2].argmin()
    return path


def repeated(rgb):
    """The part that repeats, and how much its ends differ along the cut, where 1 is black beside white."""
    h, w = rgb.shape[:2]
    keep, band = round(w * KEEP), round(w * BAND)
    lab = oklab(rgb.reshape(-1, 3)).reshape(h, w, 3).astype("float32")
    best = None
    for x in range(0, w - keep - band + 1, 4):
        apart = np.sqrt(((lab[:, x + keep:x + keep + band] - lab[:, x:x + band])**2).sum(-1))
        if best is None or apart.mean() < best[0]:
            best = apart.mean(), x, apart
    _, x, apart = best
    path = seam(apart.astype(float))
    out = rgb[:, x:x + keep].copy()
    end = np.arange(band)[None] < path[:, None]  # left of the cut it's still the far end, going on
    out[:, :band][end] = rgb[:, x + keep:x + keep + band][end]
    return out, float(apart[np.arange(h), path].mean())


def cmd_repeat(a):
    for path in a.input:
        picture = Image.open(path).convert("RGB")
        if picture.width < 600:
            sys.exit(f"{path} is only {picture.width} wide. This takes the large picture, before pixelate.")
        out, apart = repeated(np.asarray(picture))
        to = a.output or free_name(path.parent, f"{path.stem}-repeat", ".png")
        # It can start anywhere, so the cut goes in the middle, where it's easily seen.
        h, w = out.shape[:2]
        Image.fromarray(np.roll(out, w // 2, 1)).save(to)
        log_made(to, {"kind": "repeat", "from": [str(path)]})
        print(to, f"{w}x{h}, its two sides are {apart:.3f} apart at the cut, which starts {w // 2} from the left")


def cmd_scroll(a):
    d = out_dir(a)
    layers, files = [], []
    for text in a.layers:
        if not (m := re.fullmatch(r"(.+?):(\d*\.?\d+)(?::(-?\d+))?", text)):
            sys.exit(f"{text} has to be a finished layer and its speed, such as hills.png:0.4.")
        picture, down = np.asarray(Image.open(m[1]).convert("RGBA")), int(m[3] or 0)
        moved = np.zeros_like(picture)
        moved[max(0, down):len(picture) + min(0, down)] = picture[max(0, -down):len(picture) - max(0, down)]
        layers.append((moved, float(m[2])))
        files.append(m[1])
    sizes = {p.shape[0] for p, _ in layers}
    if len(sizes) > 1:
        sys.exit(f"The layers are {', '.join(map(str, sorted(sizes)))} tall. They have to be as tall as each other.")
    tall = sizes.pop()
    wide = next((w for w, h in SCENES if h == tall), None) or sys.exit(f"The layers are {tall} tall, and a scene is {', '.join(str(h) for _, h in SCENES)}.")
    frames = []
    count = round(a.seconds * a.fps)
    for n in range(count):
        page = np.zeros((tall, wide, 4), "uint8")
        for picture, speed in layers:
            # Halfway through, the middle of every layer, where `repeat` made its cut, is in the middle of the view.
            left = round((n - count / 2) * a.step * speed) + (picture.shape[1] - wide) // 2
            part = picture[:, (np.arange(wide) + left) % picture.shape[1]]
            page = np.where(part[..., 3:] >= 128, part, page)
        frames.append(Image.fromarray(page, "RGBA"))
    to = d / f"{a.name}.webp"
    frames[0].save(to, save_all=True, append_images=frames[1:], duration=round(1000 / a.fps), loop=0, lossless=True, method=3)
    log(d, {"kind": "scroll", "what": a.name, "file": to.name, "from": files, "layers": a.layers})
    print(to, f"{wide}x{tall}, {a.seconds:g}s. Halfway through, every layer's cut is in the middle of the view")


def main():
    p = argparse.ArgumentParser(prog="assetcraft backdrop", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    r = sub.add_parser("repeat", help="make a large picture's right edge run on into its left")
    r.add_argument("input", type=Path, nargs="+")
    r.add_argument("-o", "--output", type=Path, help="default: the input's name with -repeat, beside it")
    r.set_defaults(fn=cmd_repeat)
    s = sub.add_parser("scroll", help="watch finished layers go by")
    s.add_argument("layers", nargs="+", metavar="LAYER:SPEED[:DOWN]",
                   help="from far to near, such as hills.png:0.4. 1 moves with the ground. DOWN is how many pixels lower it stands")
    s.add_argument("--name", required=True, help="<thing>/<what>, such as swamp/parallax")
    s.add_argument("-o", "--out", help="another folder (default: <repo>/.assets/<thing>)")
    s.add_argument("--seconds", type=float, default=6)
    s.add_argument("--fps", type=int, default=15)
    s.add_argument("--step", type=int, default=8, help="pixels that speed 1 moves in each frame")
    s.set_defaults(fn=cmd_scroll)
    a = p.parse_args()
    if getattr(a, "input", None) and len(a.input) > 1 and a.output:
        p.error("-o is for one picture.")
    a.fn(a)
