"""What drawing pixel art in code needs, for `assetcraft draw`, `parts`, `sequence` and `recolor`: changes to a finished picture that never mix
colors, so every pixel of what comes out is a color the picture had, or one that was asked for.

A picture is a PIL image in RGBA, and every function takes a NumPy array of one too. Places are in the picture's own pixels, x to the right and y down,
and a turn is in degrees, clockwise as it's seen.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FINE = 8  # a part is turned on a grid this much finer than its pixels, then each pixel takes what most of it has
EMPTY = -1
AROUND = np.ones((3, 3))
HEXED = re.compile(r"#?([0-9a-fA-F]{6})([0-9a-fA-F]{2})?")


# ---------------------------------------------------------------- colors and pictures

def color(text):
    """#rrggbb, or #rrggbbaa, as (r, g, b, a). A color that's one already is left as it is."""
    if not isinstance(text, str):
        return tuple(int(v) for v in text) + (255,) * (4 - len(text))
    m = HEXED.fullmatch(text.strip()) or sys.exit(f"{text} isn't a color, such as #14182a")
    rgb = tuple(int(m[1][i:i + 2], 16) for i in (0, 2, 4))
    return rgb + (int(m[2], 16) if m[2] else 255,)


def hexed(c):
    r, g, b, *a = color(c)
    return f"#{r:02x}{g:02x}{b:02x}" + (f"{a[0]:02x}" if a and a[0] != 255 else "")


def image(picture):
    """A PIL picture in RGBA, from one, a file or an array."""
    if isinstance(picture, (str, Path)):
        return Image.open(picture).convert("RGBA")
    if isinstance(picture, Image.Image):
        return picture if picture.mode == "RGBA" else picture.convert("RGBA")
    a = np.asarray(picture)
    if a.ndim == 2 or a.shape[-1] != 4:
        a = np.dstack([a if a.ndim == 3 else np.repeat(a[..., None], 3, -1), np.full(a.shape[:2], 255)])
    return Image.fromarray(a.astype("uint8"), "RGBA")


def pixels(picture):
    return np.asarray(image(picture)).copy()


def blank(w, h):
    return Image.new("RGBA", (int(w), int(h)))


def indexed(picture):
    """Its colors, and which of them each pixel has, or EMPTY."""
    a = pixels(picture)
    solid = a[..., 3] > 0
    palette, index = np.unique(a[solid].reshape(-1, 4), axis=0, return_inverse=True)
    out = np.full(solid.shape, EMPTY)
    out[solid] = index.ravel()
    return palette.astype("uint8"), out


def from_index(palette, index):
    a = np.zeros((*index.shape, 4), "uint8")
    a[index != EMPTY] = palette[index[index != EMPTY]]
    return Image.fromarray(a, "RGBA")


# ---------------------------------------------------------------- where things are

def mask(shape, w, h, unit=1):
    """Where a shape is: [left, top, right, bottom], a list of points, or a list of either."""
    if isinstance(shape[0], (int, float)):
        shapes = [shape]
    elif isinstance(shape[0][0], (int, float)) and len(shape[0]) == 2:
        shapes = [shape]
    else:
        shapes = shape
    k = FINE
    m = Image.new("1", (w * k, h * k))
    draw = ImageDraw.Draw(m)
    for s in shapes:
        if isinstance(s[0], (int, float)):
            x0, y0, x1, y1 = s
            s = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        draw.polygon([(x * k, y * k) for x, y in s], fill=1)
    step = FINE // unit
    return np.asarray(m)[step // 2::step, step // 2::step]


def chosen(picture, shape=None, colors=None, where=None):
    """Which of its solid pixels these say: in the shape, of one of the colors, and those that `where(x, y, color)` is true of. Each that's given."""
    a = pixels(picture)
    h, w = a.shape[:2]
    out = a[..., 3] > 0
    if shape is not None:
        out &= mask(shape, w, h)
    if colors is not None:
        wanted = np.array([color(c)[:3] for c in ([colors] if isinstance(colors, str) else colors)])
        out &= (a[..., None, :3] == wanted).all(-1).any(-1)
    if where is not None:
        for y, x in zip(*np.nonzero(out)):
            out[y, x] = bool(where(int(x), int(y), tuple(int(v) for v in a[y, x])))
    return out


def cut(picture, shape=None, colors=None, where=None):
    """Only those pixels, at the size and place they were, as `chosen` says which."""
    a = pixels(picture)
    a[~chosen(a, shape, colors, where)] = 0
    return image(a)


def without(picture, shape=None, colors=None, where=None):
    """All but those pixels."""
    a = pixels(picture)
    a[chosen(a, shape, colors, where)] = 0
    return image(a)


def box(picture):
    """Its solid pixels' left, top, right and bottom, the last two past them, or None when it's empty."""
    return image(picture).getchannel("A").getbbox()


def pieces(picture):
    """How many bits that don't touch it's in, corners too."""
    return ndimage.label(pixels(picture)[..., 3] > 0, AROUND)[1]


# ---------------------------------------------------------------- putting one on another

def smooth_double(a):
    """Twice the size, with diagonals kept smooth (Scale2x), so a turned part has no stair steps of big blocks."""
    p = np.pad(a, 1, constant_values=EMPTY)
    up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = a.repeat(2, 0).repeat(2, 1)
    for dy, dx, v, h, v2, h2 in ((0, 0, up, left, down, right), (0, 1, up, right, down, left),
                                 (1, 0, down, left, up, right), (1, 1, down, right, up, left)):
        out[dy::2, dx::2] = np.where((v == h) & (v != h2) & (h != v2), v, a)
    return out


def most(grid, count, fine=FINE):
    """What most of each pixel has, or nothing if over half of it is empty."""
    h, w = grid.shape[0] // fine, grid.shape[1] // fine
    cell = np.arange(h * fine)[:, None] // fine * w + np.arange(w * fine) // fine
    votes = np.bincount((cell * (count + 1) + grid + 1).ravel(), minlength=h * w * (count + 1)).reshape(h, w, -1)
    best = votes[..., 1:].argmax(-1)
    return np.where(votes[..., 0] > fine * fine / 2, EMPTY, best)


def finer(index):
    """FINE times the size, smoothly, for turning."""
    k = 1
    while k < FINE:
        index, k = smooth_double(index), k * 2
    return index


def turned(picture, turn, pivot=None):
    """The picture turned about a point of its own (default: its middle), on a canvas that fits it, and where its top left was on that canvas.
    It has only colors that it had: a pixel takes the color that most of it turned over, and none when most of it is empty."""
    picture = image(picture)
    w, h = picture.size
    px, py = pivot if pivot is not None else (w / 2, h / 2)
    if abs(turn) < 0.5:
        return picture.copy(), (0, 0)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    corners = [((x - px) * c - (y - py) * s + px, (x - px) * s + (y - py) * c + py) for x, y in ((0, 0), (w, 0), (0, h), (w, h))]
    left, top = math.floor(min(x for x, _ in corners)) - 1, math.floor(min(y for _, y in corners)) - 1
    right, bottom = math.ceil(max(x for x, _ in corners)) + 1, math.ceil(max(y for _, y in corners)) + 1
    palette, index = indexed(picture)
    fine = finer(index)
    ys, xs = np.mgrid[0:(bottom - top) * FINE, 0:(right - left) * FINE]
    dx, dy = (xs + 0.5) / FINE + left - px, (ys + 0.5) / FINE + top - py
    sx = np.floor((dx * c + dy * s + px) * FINE).astype(int)
    sy = np.floor((-dx * s + dy * c + py) * FINE).astype(int)
    ok = (sx >= 0) & (sy >= 0) & (sx < w * FINE) & (sy < h * FINE)
    got = np.where(ok, fine[sy.clip(0, h * FINE - 1), sx.clip(0, w * FINE - 1)], EMPTY)
    return from_index(palette, most(got, len(palette))), (-left, -top)


def put(onto, part, x=0, y=0, turn=0, pivot=None, flip=False):
    """Draw a part on a picture, which changes: its top left at x, y, as it would be without turning, and then turned about its pivot, a point
    of the part (default: its middle). Its solid pixels take the place of what's under them, so nothing is blended. Returns the picture."""
    onto = onto if isinstance(onto, Image.Image) and onto.mode == "RGBA" else image(onto)
    part = image(part)
    if flip:
        part = part.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        pivot = pivot and (part.width - pivot[0], pivot[1])
    piece, (ox, oy) = turned(part, turn, pivot)
    at = (round(x) - ox, round(y) - oy)
    a, b = pixels(onto), pixels(piece)
    H, W = a.shape[:2]
    x0, y0 = max(0, at[0]), max(0, at[1])
    x1, y1 = min(W, at[0] + b.shape[1]), min(H, at[1] + b.shape[0])
    if x0 < x1 and y0 < y1:
        src = b[y0 - at[1]:y1 - at[1], x0 - at[0]:x1 - at[0]]
        here = a[y0:y1, x0:x1]
        here[src[..., 3] > 0] = src[src[..., 3] > 0]
        onto.paste(image(a))
    return onto


def flip(picture, down=False):
    return image(picture).transpose(Image.Transpose.FLIP_TOP_BOTTOM if down else Image.Transpose.FLIP_LEFT_RIGHT)


# ---------------------------------------------------------------- changing its shape

def stretch(picture, rows=None, cols=None, by=0):
    """Taller or wider by `by` pixels, by repeating the rows (or columns) from the first of `rows` up to the second, as a tube or a post would
    go on. A negative `by` takes that many of them out instead. Everything after them moves along."""
    if (rows is None) == (cols is None):
        sys.exit("Stretch either rows or cols, as (first, past the last).")
    a = pixels(picture)
    axis, (start, end) = (0, rows) if rows is not None else (1, cols)
    band = np.take(a, range(start, end), axis)
    if end <= start or end > a.shape[axis]:
        sys.exit(f"{start} to {end} isn't a band of the picture, which is {a.shape[axis]} across that way.")
    if by >= 0:
        more = np.take(band, np.arange(by) % (end - start), axis)
        a = np.concatenate([np.take(a, range(end), axis), more, np.take(a, range(end, a.shape[axis]), axis)], axis)
    else:
        if -by > end - start:
            sys.exit(f"The band is {end - start} pixels, so it can't lose {-by}.")
        a = np.delete(a, range(end + by, end), axis)
    return image(a)


def shear(picture, per_row, about=None):
    """Each row moved sideways by `per_row` pixels for each row it is above `about` (default: the bottom), rounded, as something that leans."""
    a = pixels(picture)
    h = a.shape[0]
    about = h - 1 if about is None else about
    out = np.zeros_like(a)
    w = a.shape[1]
    for y in range(h):
        shift = round((about - y) * per_row)
        if abs(shift) < w:
            out[y, max(0, shift):w + min(0, shift)] = a[y, max(0, -shift):w - max(0, shift)]
    return image(out)


def seat(picture, size=None, gap=0, middle=False):
    """On the bottom edge of a frame of `size` (default: its own): its lowest solid pixel `gap` rows above it. With `middle`, in the
    middle across too. Its pixels stay as they are."""
    picture = image(picture)
    found = box(picture)
    w, h = size or picture.size
    out = blank(w, h)
    if not found:
        return out
    left, top, right, bottom = found
    x = (w - (right - left)) // 2 - left if middle else 0
    out.paste(picture, (x, h - gap - bottom))
    return out


def framed(picture, size, at=(0, 0)):
    """On a frame of another size, its top left at `at`. What's outside it is cut off."""
    out = blank(*size)
    out.paste(image(picture), tuple(int(v) for v in at))
    return out


# ---------------------------------------------------------------- changing its colors

def recolor(picture, changes):
    """Every pixel of a color given another, by {from: to}. What a pixel is in between, or isn't in there, stays. Alpha is kept."""
    a = pixels(picture)
    rgb = a[..., :3].copy()
    for old, new in changes.items():
        here = (rgb == color(old)[:3]).all(-1) & (a[..., 3] > 0)
        a[here, :3] = color(new)[:3]
    return image(a)


def lightness(a):
    return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11


def ramp(picture, colors, shape=None, among=None, where=None):
    """Those pixels (default: all) in the colors of a ramp, from the darkest to the lightest: the darkest of them get the first, the
    lightest the last, and the rest by how light they are between. `among` limits it to pixels of these colors."""
    a = pixels(picture)
    here = chosen(a, shape, among, where)
    if not here.any():
        return image(a)
    ramp = np.array([color(c) for c in colors])
    light = lightness(a.astype(float))
    low, high = light[here].min(), light[here].max()
    step = np.zeros(light.shape, int) if high == low else np.rint((light - low) / (high - low) * (len(ramp) - 1)).astype(int)
    a[here, :3] = ramp[step[here], :3]
    return image(a)


def outline(picture, ink, corners=False, grow=False):
    """A line of one color around it, a pixel wide, just outside its solid pixels: beside them, and with `corners` diagonally too. With `grow`,
    the picture gets a pixel more at each side first, so the line is never cut off."""
    a = pixels(picture)
    if grow:
        a = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    solid = a[..., 3] > 0
    near = ndimage.binary_dilation(solid, AROUND if corners else ndimage.generate_binary_structure(2, 1))
    a[near & ~solid] = color(ink)
    return image(a)


def rows(text, legend):
    """A picture drawn as text: a row of characters for each row of pixels, and what color each character is. `.` and a space are empty."""
    lines = [line for line in text.strip("\n").splitlines()]
    w = max(len(line) for line in lines)
    out = np.zeros((len(lines), w, 4), "uint8")
    inks = {k: color(v) for k, v in legend.items()}
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            if ch in ". ":
                continue
            if ch not in inks:
                sys.exit(f"{ch!r}, in row {y + 1} of the drawing, has no color in its legend.")
            out[y, x] = inks[ch]
    return image(out)


def changed(a, b):
    """What `b` has where it isn't `a`: a layer that goes over `a` to make `b`, frame for frame."""
    a, b = pixels(a), pixels(b)
    out = b.copy()
    out[(a == b).all(-1)] = 0
    return image(out)
