"""For a project's own code that draws its art: `from assetcraft import draw`, in <object>/<name>.py among the drafts, run by
`assetcraft draw <object>/<name>.py`.

What it reads:
    draw.draft("robot-big.png")         a picture beside the code, among the object's drafts
    draw.picture("troll/club", 5)      a published picture, or a frame of a published sheet, counted from 0
    draw.frames("effects/boom")         each frame of a published sheet, with how long it's shown: [(picture, ms), ...]
    draw.args                           what's after the code's name on the command line

What it makes, which is written once the code is done, with its copy of the code:
    draw.sprite("lantern", picture)                                 also type="backdrop" or "ui"
    draw.animation("fly", frames, ms=80, loop=True)                 ms: one for all, or one for each frame
    draw.effect("sparks", frames, ms=42, origin=(128, 128))         the place in a frame that goes where it happens
    draw.layer("fly-hurt-1", frames, ms=80, over="fly")             goes over another animation, frame for frame
    draw.changed(clean, hurt)                                       what `hurt` has where it isn't `clean`, for a layer's frame

What it draws with, none of which mixes colors:
    draw.color("#14182a"), draw.hexed(c), draw.blank(w, h), draw.image(array), draw.pixels(picture)
    draw.cut(picture, shape=, colors=, where=), draw.without(...), draw.box(picture), draw.pieces(picture), draw.mask(shape, w, h)
    draw.put(onto, part, x, y, turn=, pivot=, flip=)                turned about a point of its own, clockwise
    draw.turned(picture, turn, pivot=), draw.flip(picture, down=False)
    draw.stretch(picture, rows=(a, b) or cols=(a, b), by=n)         a band repeated, or taken out when n < 0
    draw.shear(picture, per_row, about=), draw.seat(picture, size=, gap=, middle=), draw.framed(picture, size, at=)
    draw.recolor(picture, {"#ff8022": "#5a9de0"}), draw.ramp(picture, colors, among=), draw.outline(picture, ink, corners=, grow=)
    draw.rows(text, {"#": "#14182a", "o": "#b8c2dc"})               a picture drawn as text, a character for each pixel

A shape is [left, top, right, bottom], a list of points, or a list of either. `where(x, y, (r, g, b, a))` says of each solid pixel whether it's one.
"""
import sys

from .game import drawn
from .game.drawn import draft, frames, picture
from .pictures.drawing import (
    blank,
    box,
    changed,
    color,
    cut,
    flip,
    framed,
    hexed,
    image,
    mask,
    outline,
    pieces,
    pixels,
    put,
    ramp,
    recolor,
    rows,
    seat,
    shear,
    stretch,
    turned,
    without,
)

__all__ = ["animation", "blank", "box", "changed", "color", "cut", "draft", "effect", "flip", "frames", "framed", "hexed", "image",
           "layer", "mask", "outline", "picture", "pieces", "pixels", "put", "ramp", "recolor", "rows", "seat", "shear", "sprite", "stretch",
           "turned", "without"]


def __getattr__(name):
    if name == "args":
        return list(drawn.now().args)
    raise AttributeError(name)


def sprite(name, picture, type="sprite"):
    """One still picture: a sprite, a backdrop or a piece of the interface."""
    drawn.make(name, picture, type=type)


def animation(name, frames, ms, loop=False, columns=None):
    """A sheet of frames of one size, each shown for `ms`: one time for all, or a list with one for each. `columns`: how many go across
    (default: all, unless that's too wide for a .webp)."""
    drawn.make(name, list(frames), ms=ms, loop=loop, columns=columns)


def effect(name, frames, ms, origin=None, loop=False, columns=None):
    """An animation that's played where something happens, by its `origin` (default: its frame's middle)."""
    drawn.make(name, list(frames), ms=ms, loop=loop, type="effect", origin=origin, columns=columns)


def layer(name, frames, ms, over, loop=False, columns=None):
    """An animation that goes over another of the same object's, frame for frame, such as damage on a body that moves."""
    drawn.make(name, list(frames), ms=ms, loop=loop, over=over.split("/")[-1], columns=columns)


if __name__ == "__main__":
    sys.exit(__doc__)
