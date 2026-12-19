"""Buttons, panels and shines from one finished drawing, all in code, so every state is the same button.

  assetcraft ui button button.png --name menu/button      a sheet of normal, hover, pressed and disabled, which stretches to any size
  assetcraft ui panel panel.png --name menu/panel         a panel, a frame or a bar, which stretches to any size
  assetcraft ui shine logo.png --name menu/logo-shine     light runs over it, as a sheet and an animation

What stretches has corners that never change, and one column and one row between them that repeat, so no pixel is ever scaled. Each game engine
calls it nine-slice.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Annotated

import numpy as np
import typer
from PIL import Image, ImageDraw

from . import command
from .assets import log, oklab, out_dir

STATES = ("normal", "hover", "pressed", "disabled")
DIFFERENT = 0.07  # between two colors that are clearly not the same, in Oklab
SOME = 0.08  # of a column: this much may differ, such as a crack or a nail
INK = 0.32  # how light the darkest lines are at most. They stay as they are when the rest is lit


def piece_of(path):
    """A finished drawing, without the empty space around it."""
    picture = Image.open(path).convert("RGBA")
    if len(picture.getcolors(1 << 24)) > 257:
        sys.exit(f"{path} isn't finished pixel art. Pixelate it first, such as with --size 256 --tall 32 --transparent model.")
    box = picture.getchannel("A").getbbox() or sys.exit(f"{path} is empty.")
    return np.asarray(picture.crop(box))


def rgb_of(lab):
    """Back from Oklab."""
    l, a, b = np.moveaxis(lab, -1, 0)
    lms = np.stack([l + 0.3963377774 * a + 0.2158037573 * b, l - 0.1055613458 * a - 0.0638541728 * b, l - 0.0894841775 * a - 1.2914855480 * b], -1)**3
    linear = np.clip(lms @ np.array([[4.0767416621, -1.2684380046, -0.0041960863], [-3.3077115913, 2.6097574011, -0.7034186147],
                                     [0.2309699292, -0.3413193965, 1.7076147010]]), 0, 1)
    return np.round(np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear**(1 / 2.4) - 0.055) * 255).astype("uint8")


def recolored(piece, change):
    """`change` gets the solid pixels in Oklab."""
    out, solid = piece.copy(), piece[..., 3] > 0
    out[solid, :3] = rgb_of(change(oklab(piece[solid, :3])))
    return out


def lighter(lab, by):
    lab = lab.copy()
    lab[:, 0] = np.where(lab[:, 0] > INK, np.clip(lab[:, 0] + by, 0, 1), lab[:, 0])
    return lab


def faded(lab):
    """Grayer, and with less between light and dark."""
    return np.column_stack([lab[:, 0] * 0.6 + 0.22, lab[:, 1:] * 0.25])


def middle(piece):
    """The column that's most like the others in the middle, and how far in from the left and the right it starts to look like it."""
    h, w = piece.shape[:2]
    look = np.dstack([oklab(piece[..., :3].reshape(-1, 3)).reshape(h, w, 3), piece[..., 3:] / 128.0])  # solid or not counts most
    look[piece[..., 3] == 0, :3] = 0
    columns = look.transpose(1, 0, 2)
    inner = range(w // 4, w - w // 4)
    differs = {c: (np.sqrt(((columns - columns[c])**2).sum(-1)) > DIFFERENT).mean(1) for c in inner}
    c = min(inner, key=lambda c: differs[c][w // 4:w - w // 4].sum())
    other = np.flatnonzero(differs[c] > max(SOME, 1.5 / h))
    left = max((int(x) + 1 for x in other if x < c), default=0)
    right = max((w - int(x) for x in other if x > c), default=0)
    # A corner ends in small things too, such as a light edge that starts a pixel later. A crack farther on doesn't belong to it.
    for _ in range(max(2, w // 16)):
        left += int(left < c and differs[c][left] > 0)
        right += int(w - 1 - right > c and differs[c][w - 1 - right] > 0)
    return c, left, right


def stretchable(piece, corners):
    """Only its corners, with one column and one row between them, and how big those corners are: left, right, top, bottom."""
    h, w = piece.shape[:2]
    across, left, right = middle(piece)
    down, top, bottom = middle(piece.transpose(1, 0, 2))
    if corners:
        left, right, top, bottom = corners
        if left + right >= w or top + bottom >= h:
            sys.exit(f"Those corners leave nothing between them: it's {w}x{h}.")
        across, down = min(max(across, left), w - right - 1), min(max(down, top), h - bottom - 1)
    small = np.concatenate([piece[:, :left], piece[:, across:across + 1], piece[:, w - right:]], 1)
    small = np.concatenate([small[:top], small[down:down + 1], small[h - bottom:]], 0)
    return small, (left, right, top, bottom)


def stretched(small, corners, w, h):
    """As the game will draw it at this size."""
    left, right, top, bottom = corners
    if w < left + right + 1 or h < top + bottom + 1:
        sys.exit(f"{w}x{h} is too small: its corners alone take {left + right + 1}x{top + bottom + 1}.")
    across = np.r_[np.arange(left), np.full(w - left - right, left), np.arange(small.shape[1] - right, small.shape[1])]
    down = np.r_[np.arange(top), np.full(h - top - bottom, top), np.arange(small.shape[0] - bottom, small.shape[0])]
    return small[down][:, across]


def pressed(piece, row, drop):
    """Its top moves down and its bottom stays, so it's `drop` shorter. It loses that much of `row`, which repeats."""
    empty = np.zeros((drop, *piece.shape[1:]), "uint8")
    return np.concatenate([empty, piece[:row], piece[row + drop:]])


def states(piece, row, drop):
    return [piece, recolored(piece, lambda lab: lighter(lab, 0.07)), recolored(pressed(piece, row, drop), lambda lab: lighter(lab, -0.07)),
            recolored(piece, faded)]


def save_sheet(path, frames):
    Image.fromarray(np.concatenate(frames, 1), "RGBA").save(path, lossless=True, method=6, exact=True)


def preview(path, rows, names):
    """Each row of pictures on a dark and on a light ground, enlarged by whole pixels."""
    gap = 8
    wide = max(sum(p.shape[1] + gap for p in row) for row in rows) + gap
    tall = sum(max(p.shape[0] for p in row) + gap for row in rows) + gap
    page = Image.new("RGBA", (wide, tall * 2), "#1b1d2a")
    page.paste("#cfd6df", (0, tall, wide, tall * 2))
    for ground in (0, tall):
        y = ground + gap
        for row in rows:
            x = gap
            for p in row:
                page.alpha_composite(Image.fromarray(p, "RGBA"), (x, y))
                x += p.shape[1] + gap
            y += max(p.shape[0] for p in row) + gap
    k = max(1, min(4, 1600 // wide))
    page = page.resize((page.width * k, page.height * k), Image.NEAREST)
    if names:
        draw, x = ImageDraw.Draw(page), gap * k
        for p, name in zip(rows[0], names):
            draw.text((x, 0), name, fill="#9aa3b5")
            x += (p.shape[1] + gap) * k
    page.save(path)


def made(a, d, sheet, look, facts, **settings):
    entry = {"kind": "ui", "what": a.name, "from": [str(a.input)], "ui": a.cmd, **settings}
    log(d, {**entry, "file": sheet.name})
    log(d, {**entry, "file": look.name, "preview": True})
    print(sheet, json.dumps(facts))
    print(look, "to look at")


def cmd_button(a):
    d, piece = out_dir(a), piece_of(a.input)
    drop = a.press if a.press is not None else max(1, piece.shape[0] // 14)
    sheet, look = d / f"{a.name}.webp", d / f"{a.name}-preview.png"
    if a.whole:
        row = middle(piece.transpose(1, 0, 2))[0]
        frames = states(piece, min(row, piece.shape[0] - drop), drop)
        save_sheet(sheet, frames)
        preview(look, [frames], STATES)
        corners = None
    else:
        small, (left, right, top, bottom) = stretchable(piece, a.corners)
        # The row that repeats is there `drop` more times, so that pressed has the same corners as the others.
        small = np.concatenate([small[:top], np.repeat(small[top:top + 1], drop, 0), small[top:]])
        corners = (left, right, top + drop, bottom)
        frames = states(small, top, drop)
        save_sheet(sheet, frames)
        h, w = piece.shape[:2]
        h = max(h, small.shape[0])
        widths = sorted({max(small.shape[1], round(w * f)) for f in (0.5, 1, 1.6)})
        preview(look, [[stretched(f, corners, w, h) for f in frames] for w in widths], None)
    h, w = frames[0].shape[:2]
    made(a, d, sheet, look, {"w": w, "h": h, "frames": STATES, "corners": corners and dict(zip(("left", "right", "top", "bottom"), corners)), "press": drop,
                             "drawn": list(piece.shape[1::-1])}, whole=a.whole, press=drop, corners=a.corners)


def cmd_panel(a):
    d, piece = out_dir(a), piece_of(a.input)
    small, corners = stretchable(piece, a.corners)
    sheet, look = d / f"{a.name}.webp", d / f"{a.name}-preview.png"
    save_sheet(sheet, [small])
    h, w = piece.shape[:2]
    least_h, least_w = small.shape[:2]
    sizes = [(max(least_w, round(w * x)), max(least_h, round(h * y))) for x, y in ((1, 1), (1.8, 0.7), (0.6, 1.2))]
    preview(look, [[piece, *(stretched(small, corners, *s) for s in sizes)]], None)
    made(a, d, sheet, look, {"w": least_w, "h": least_h, "corners": dict(zip(("left", "right", "top", "bottom"), corners)), "drawn": [w, h]}, corners=a.corners)


def cmd_shine(a):
    d, piece = out_dir(a), piece_of(a.input)
    if a.size:
        piece = stretched(*stretchable(piece, a.corners), *a.size)
    h, w = piece.shape[:2]
    band = a.band or max(3, w // 10)
    y, x = np.mgrid[:h, :w]
    place = x + (h - 1 - y) // 2  # it leans, as light does on a blade
    frames = [piece]
    for n in range(1, a.frames):
        start = round((w + h / 2 + band) * n / a.frames) - band
        near = (place >= start) & (place < start + band)
        core = near & (place >= start + band // 4) & (place < start + band - band // 4)
        out = piece.copy()
        for part, by in ((near & ~core, 0.10), (core, 0.22)):
            use = part & (piece[..., 3] > 0)
            if use.any():
                out[use, :3] = rgb_of(lighter(oklab(piece[use, :3]), by))
        frames.append(out)
    sheet, look = d / f"{a.name}-sheet.webp", d / f"{a.name}.webp"
    save_sheet(sheet, frames)
    big = [Image.fromarray(f, "RGBA").resize((w * 3, h * 3), Image.NEAREST) for f in frames]
    durations = [a.rest, *[60] * (len(big) - 1)]
    big[0].save(look, save_all=True, append_images=big[1:], duration=durations, loop=0, lossless=True)
    made(a, d, sheet, look, {"w": w, "h": h, "frames": len(frames), "durations": durations}, frames=a.frames, band=band, rest=a.rest, size=a.size)


def four(text):
    if not re.fullmatch(r"\d+,\d+,\d+,\d+", text):
        raise argparse.ArgumentTypeError("left,right,top,bottom, such as 6,6,5,8")
    return tuple(map(int, text.split(",")))


def two(text):
    if not re.fullmatch(r"\d+x\d+", text):
        raise argparse.ArgumentTypeError("such as 160x32")
    return tuple(map(int, text.split("x")))


app = command.app(__doc__)
Input = Annotated[Path, typer.Argument(help="a finished drawing, from pixelate", show_default=False)]
Name = Annotated[str, typer.Option("--name", help="<thing>/<what>, such as menu/button")]
Out = Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assets/<thing>)")]
Corners = Annotated[str | None, typer.Option("--corners", parser=command.parser(four), metavar="L,R,T,B",
                                                help="how many pixels of each side never stretch (default: it finds them)")]


@app.command("button", help="its four states, on one sheet")
def button(
    input: Input, name: Name, out: Out = None, corners: Corners = None,
    whole: Annotated[bool, typer.Option("--whole", help="keep its size and shape, for a round or an icon button")] = False,
    press: Annotated[int | None, typer.Option("--press", help="how many pixels it goes down when pressed")] = None,
):
    command.run(cmd_button, locals(), cmd="button")


@app.command("panel", help="a panel, a frame or a bar that stretches")
def panel(input: Input, name: Name, out: Out = None, corners: Corners = None):
    command.run(cmd_panel, locals(), cmd="panel")


@app.command("shine", help="light that runs over a button, a logo or an icon")
def shine(
    input: Input, name: Name, out: Out = None, corners: Corners = None,
    size: Annotated[str | None, typer.Option("--size", parser=command.parser(two), metavar="WxH", help="stretch it to this first")] = None,
    frames: Annotated[int, typer.Option("--frames")] = 10,
    band: Annotated[int | None, typer.Option("--band", help="how wide the light is, in pixels")] = None,
    rest: Annotated[int, typer.Option("--rest", help="ms before it comes again")] = 1500,
):
    command.run(cmd_shine, locals(), cmd="shine")


def main():
    command.start(app, "ui")
