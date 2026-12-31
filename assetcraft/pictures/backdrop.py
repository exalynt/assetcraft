"""Makes a large picture repeat sideways, and shows layers going by."""
import re
import sys

import numpy as np
from PIL import Image

from ..shared.files import free_name, log, log_made, out_dir
from ..shared.palette import oklab
from ..shared.sizes import SCENES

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


def repeating(path):
    """The large picture as one that repeats, and how far apart its two sides are at the cut."""
    picture = Image.open(path).convert("RGB")
    if picture.width < 600:
        sys.exit(f"{path} is only {picture.width} wide. This takes the large picture, before pixelate.")
    out, apart = repeated(np.asarray(picture))
    # It can start anywhere, so the cut goes in the middle, where it's easily seen.
    return Image.fromarray(np.roll(out, out.shape[1] // 2, 1)), apart


def same(path, picture):
    """Whether that file has this very picture, from the last time it was made."""
    try:
        with Image.open(path) as there:
            return there.size == picture.size and there.convert("RGBA").tobytes() == picture.convert("RGBA").tobytes()
    except OSError:
        return False


# docqet:implements capability:make-scrolling-background rule:changed-picture-is-another-version
def repeat(a):
    for path in a.input:
        out, apart = repeating(path)
        to = a.output or free_name(path.parent, f"{path.stem}-repeat", ".png")
        w, h = out.size
        if to.exists() and not same(to, out):
            sys.exit(f"{to} is there already, and it's another picture. Give -o another name.")
        out.save(to)
        log_made(to, {"kind": "repeat", "from": [str(path)]})
        print(to, f"{w}x{h}, its two sides are {apart:.3f} apart at the cut, which starts {w // 2} from the left")


# docqet:implements capability:make-scrolling-background
def scroll(a):
    d, a.name = out_dir(a.name, a.out)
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
