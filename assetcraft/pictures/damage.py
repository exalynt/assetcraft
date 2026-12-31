"""Stages of damage for one finished sprite, and where it broke.

It's all drawn by code from the sprite's own pixels, so every stage is the same thing, a little worse. Unlike an overlay it can take pixels
away too, so each stage is the whole sprite.
"""
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from ..shared.files import log, out_dir, portable, repo
from .add import places_for

SPOTS = 7
# How damaged it is when each spot breaks. Every break is a new stage, and so is the last stretch before it breaks up.
BREAKS = [0.12 + 0.6 * i / SPOTS for i in range(SPOTS)]
STAGES = [0.0, *BREAKS, 0.8]
WRECKED = 0.97  # how damaged the last stage is drawn
LEAST = 200  # solid pixels. With fewer, the damage is all there is to see
ACROSS = 2048  # pixels. A wider sheet goes on in another row, as every graphics card can load it then
MS = 500  # for each stage, when it's only looked at


def rgb(color):
    return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)


HOLE = rgb("#0b0710")
SOOT = rgb("#241b26")
RIBS = (70, 62, 78)
GLOW = ("#ffd98a", "#ff7a1a")


@dataclass(frozen=True)
class Look:
    """How it breaks."""
    glow: tuple = GLOW  # the colors around a hole, the hottest first
    cracks: tuple | None = None  # the colors of the cracks from each hole, when it has any
    marks: bool = False  # dark marks instead of holes, and it keeps its shape


def noise(h, w, size, seed):
    """Soft blobs about `size` pixels across, from 0 to 1."""
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w))
    for k in (size, max(1, size // 2), max(1, size // 4)):
        grid = rng.random((h // k + 3, w // k + 3))
        total += ndimage.zoom(grid, k, order=1)[:h, :w] * k
    return (total - total.min()) / np.ptp(total)


class Damaged:
    """A sprite, and the spots where it breaks."""

    def __init__(self, sprite, look, seed):
        self.sprite, self.look = sprite, look
        self.h, self.w = sprite.shape[:2]
        solid = sprite[..., 3] > 0
        ys, xs = np.where(solid)
        # By how big it's drawn, whatever empty space its frame has.
        self.radius = max(3.2, min(8, float((np.ptp(ys) + 1) * (np.ptp(xs) + 1)) ** 0.5 / 17))
        depth = ndimage.distance_transform_edt(np.pad(solid, 1))[1:-1, 1:-1]
        rng = np.random.default_rng(seed)

        # They're away from the edge and spread out: each is the farthest of a few spots from those there are.
        ys, xs = np.where(depth > min(self.radius * 1.1, depth.max() * 0.55))
        inside = np.c_[xs, ys].astype(float)
        self.spots = []
        for _ in range(SPOTS):
            tries = inside[rng.choice(len(inside), min(60, len(inside)), False)]
            if self.spots:
                apart = [min(np.hypot(*((one - other) * (1, 1.25))) for other in self.spots) + rng.random() * 8 for one in tries]
                self.spots.append(tries[np.argmax(apart)])
            else:
                self.spots.append(tries[0])

        ys, xs = np.where(solid & (depth <= 1.5))
        self.bites = [(xs[i], ys[i]) for i in rng.choice(len(xs), 5, False)]

        self.cracks = []
        for spot, (x0, y0) in enumerate(self.spots):
            for k in range(4):
                angle, x, y, line = k * 1.57 + rng.random() * 1.2, x0, y0, []
                for _ in range(int(self.radius * 4.5)):
                    x += np.cos(angle)
                    y += np.sin(angle)
                    angle += (rng.random() - 0.5) * 0.9
                    line.append((int(x), int(y)))
                self.cracks.append((spot, line))

        self.coarse, self.fine = noise(self.h, self.w, 7, seed), noise(self.h, self.w, 5, seed + 1)

    def severity(self, spot, damage):
        """How bad a spot is, 0 to 1, or None before it breaks."""
        since = damage - BREAKS[spot]
        return min(1, since / 0.4) if since >= 0 else None

    def at(self, damage):
        """The sprite with this much damage, 0 to 1."""
        out = self.sprite.copy()
        if damage < BREAKS[0]:
            return out
        color = out[..., :3].astype(float)
        yy, xx = np.mgrid[:self.h, :self.w]
        self._grime(color, damage)
        if not self.look.marks:
            self._bite(out, color, damage, xx, yy)
        if self.look.cracks:
            self._crack(out, color, damage)
        for i in range(SPOTS):
            if (severity := self.severity(i, damage)) is not None:
                self._hole(color, i, severity, xx, yy)
        if not self.look.marks:
            self._drop_crumbs(out)
        out[..., :3] = color.clip(0, 255).astype(np.uint8)
        out[out[..., 3] == 0] = 0
        return out

    def stages(self):
        """The sprite as it is, and then each stage, drawn halfway to the next, so that a spot can be seen as soon as it breaks."""
        return [self.sprite, *(self.at((start + end) / 2 if end else WRECKED) for start, end in zip(STAGES[1:], [*STAGES[2:], None]))]

    def _grime(self, color, damage):
        dirt = self.coarse * 0.55 + self.fine * 0.45
        spread = min(1, (damage - BREAKS[0]) / 0.75)
        for reach, soot in ((0.5, 0.1), (0.28, 0.2)):
            where = dirt < spread * reach
            color[where] = color[where] * 0.6 + SOOT * soot

    def _bite(self, out, color, damage, xx, yy):
        """Pieces gone from the edge."""
        for i, (x, y) in enumerate(self.bites):
            since = damage - (0.42 + i * 0.11)
            if since <= 0:
                continue
            r = self.radius * (0.8 + min(1, since * 2.2))
            d = np.hypot(xx - x, yy - y) + (self.fine - 0.5) * r * 0.9
            out[d < r, 3] = 0
            color[(d >= r) & (d < r + 1.6)] = HOLE if i % 2 else rgb(self.look.glow[1])
            color[(d >= r + 1.6) & (d < r + 4)] *= 0.45

    def _crack(self, out, color, damage):
        hot, cool = (rgb(c) for c in self.look.cracks)
        for spot, line in self.cracks:
            if (severity := self.severity(spot, damage)) is None:
                continue
            for i, (x, y) in enumerate(line[:int(len(line) * (0.3 + 0.7 * severity))]):
                if not (0 <= x < self.w and 0 <= y < self.h and out[y, x, 3]):
                    continue
                color[y, x] = hot if i < len(line) * 0.35 else cool
                if severity > 0.45 and y + 1 < self.h and i < len(line) * 0.6:
                    color[y + 1, x] = cool

    def _hole(self, color, i, severity, xx, yy):
        x, y = self.spots[i]
        hot, warm = (rgb(c) for c in self.look.glow)
        r = self.radius * (0.6 + 0.62 * severity)
        d = np.hypot(xx - x, (yy - y) * 1.2) + (self.fine - 0.5) * r * 0.8
        dither = (xx + yy) % 2 == 0

        scorched = (d < r * 2.3) & (dither | (d < r * 1.7))
        color[scorched] = color[scorched] * 0.5 + SOOT * 0.12
        if self.look.marks:
            color[(d >= r) & (d < r + 1.1) & ((xx + yy * 2) % 5 > 0)] = warm
            color[d < r] = color[d < r] * 0.42 + SOOT * 0.25
            deep = (d < r * 0.6) & dither
            color[deep] = color[deep] * 0.6
            return
        color[d < r + 1.7] = warm
        color[(d < r + 1.0) & (yy > y - r * 0.3)] = hot
        color[d < r] = HOLE
        color[(d < r * 0.8) & ((xx * 2 + yy + i) % 7 == 0)] = RIBS
        if severity > 0.3:  # embers
            color[(d < r * 0.5) & ((self.coarse * 13).astype(int) % 2 == 0)] = warm * 0.8

    def _drop_crumbs(self, out):
        """Take out bits the bites cut off."""
        pieces, count = ndimage.label(out[..., 3] > 0, np.ones((3, 3)))
        if count > 1:
            sizes = ndimage.sum(pieces > 0, pieces, range(1, count + 1))
            out[np.isin(pieces, 1 + np.flatnonzero(sizes < sizes.max() * 0.05)), 3] = 0


def sprite_from(path):
    try:
        sprite = np.asarray(Image.open(path).convert("RGBA"))
    except OSError:
        sys.exit(f"{path} isn't a picture.")
    clear = sprite[..., 3]
    if ((clear > 0) & (clear < 255)).any():
        sys.exit(f"Some pixels of {path} are half clear, so it isn't finished pixel art. Pixelate it first.")
    if (clear > 0).sum() < LEAST:
        sys.exit(f"{path} has {(clear > 0).sum()} solid pixels, which is too small for damage to show.")
    return sprite


def rows_of(frames, across):
    """Frames side by side, and on in another row where they don't fit. The rest of the last row is empty."""
    h, w = frames[0].shape[:2]
    cols = min(len(frames), max(1, across // w))
    sheet = np.zeros((-(-len(frames) // cols) * h, cols * w, 4), np.uint8)
    for n, frame in enumerate(frames):
        y, x = n // cols * h, n % cols * w
        sheet[y:y + h, x:x + w] = frame
    return sheet


def page_of(frames):
    """Every stage, enlarged by whole pixels, on a ground that a dark hole can be told from."""
    page = Image.fromarray(rows_of([np.pad(f, ((2, 2), (2, 2), (0, 0))) for f in frames], max(480, frames[0].shape[1] * 3 + 12)))
    ground = Image.new("RGBA", page.size, "#6b7f93")
    ground.alpha_composite(page)
    k = max(1, min(4, 1600 // page.width))
    return ground.resize((page.width * k, page.height * k), Image.NEAREST)


# docqet:implements capability:break-picture-in-stages rule:same-request-same-art
def make(a):
    it = Damaged(sprite_from(a.sprite), Look(a.glow, a.cracks, a.marks), a.seed)
    frames = it.stages()
    d, what = out_dir(a.name, a.out)
    stem = f"{what}-s{a.seed}"
    with tempfile.TemporaryDirectory() as tmp:
        made = Path(tmp) / "made.webp"
        Image.fromarray(rows_of(frames, ACROSS)).save(made, lossless=True, method=6)
        sheet, look = places_for(d, stem, "-sheet.webp", "-stages.png", made)
        shutil.copyfile(made, sheet)
    page_of(frames).save(look)
    facts = {"stages": [round(s, 2) for s in STAGES], "radius": round(it.radius, 2),
             "spots": [{"x": int(x), "y": int(y), "at": round(at, 2)} for (x, y), at in zip(it.spots, BREAKS)]}
    entry = {"kind": "damage", "what": what, "from": [portable(repo(), str(a.sprite))], "glow": a.glow, "cracks": a.cracks, "marks": a.marks, "seed": a.seed}
    log(d, {**entry, "file": sheet.name, "sheet": {"w": it.w, "h": it.h, "frames": len(frames), "ms": MS, "loop": False}, "damage": facts})
    log(d, {**entry, "file": look.name, "preview": True})
    print(sheet, f"{len(frames)} stages of {it.w}x{it.h}")
    print(look, "to look at")
