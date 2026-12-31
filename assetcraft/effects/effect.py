"""Finds, shows and exports effects, pixelfx's and the game's own, each as frames on transparency."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor

from ..shared.files import HOME, NAME, asset_folder, draft_folder_of, free_name, log, out_dir
from ..shared.sizes import SCENES, SIZES, fit_size
from .own import code_of, found, is_own, named, own_effects, snapshot
from .pixelfx import node, play, play_on, template, there, uses_sprite

STILLS = HOME / "previews"  # for the agent to look at


def ending(frames, end, count, loop):
    """What comes after a cut, so it doesn't stop dead: the rest of the effect, hurried into this many frames, with less of it in each."""
    if loop:  # it has no end of its own, so it goes on as it was
        rest = [frames[(end + i) % len(frames)] for i in range(count)]
    else:
        rest = frames[end:]
        if len(rest) <= count:
            return rest
        rest = [rest[round((i + 1) * len(rest) / (count + 1))] for i in range(count)]
    out = []
    order = np.random.default_rng(0).random(rest[0].size[::-1]) if rest else None
    for i, f in enumerate(rest):
        left = 1 - (i + 1) / (count + 1)
        a = np.asarray(f).copy()
        faint = a[..., 3] < 250  # dust, smoke and glow get thinner
        a[faint, 3] = a[faint, 3] * left
        if loop:  # and what's solid goes pixel by pixel. An effect that ends breaks it up by itself
            a[~faint & (order >= left)] = 0
        out.append(Image.fromarray(a))
    return out


def frames_of(effect, *, code=None, opts=None, fps=15, start=0, seconds=None, fade=None, on=None):
    """The effect's frames on transparency, cut to the part and the size that's asked for, and where its origin is."""
    return cut_to(effect, code=code, opts=opts, fps=fps, start=start, seconds=seconds, fade=fade, on=on)[:3]


def cut_to(effect, *, code=None, opts=None, fps=15, start=0, seconds=None, fade=None, on=None):
    """The same, and where its whole picture is, before it was cut to what there is to see: left, top, width and height.

    `code` is the file of one of the game's own, when it isn't the one in the drafts as it is now.
    """
    if fade and not seconds:
        sys.exit("--fade is for an effect that's cut short, so it needs --seconds: when the fade starts.")
    if is_own(effect) and not code:
        code = code_of(effect)
    frames, pivot, loop = play_on(effect, on, fps, opts, code) if on else play(effect, fps, opts, code)
    whole = frames
    if not loop:
        while len(whole) > 1 and not whole[-1].getchannel("A").getbbox():
            whole = whole[:-1]
    first = round(start * fps)
    end = first + round(seconds * fps) if seconds else None
    frames = frames[first:end]
    if fade:
        frames += ending(whole, end, max(1, round(fade * fps)), loop)
        loop = False
    boxes = [box for f in frames if (box := f.getchannel("A").getbbox())]
    if not boxes:
        sys.exit("There's nothing to see in that part of it.")
    if (fade or not seconds) and not loop:
        while not frames[-1].getchannel("A").getbbox():
            frames.pop()
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    return [f.crop(box) for f in frames], (pivot[0] - box[0], pivot[1] - box[1]), loop, (-box[0], -box[1], *frames[0].size)


# docqet:implements capability:use-ready-made-effect
def find(words, on=False):
    found = node("list.mjs", *words)
    if on:
        lines = [line for line in found.splitlines() if line.strip() and uses_sprite(line.split()[0])]
        found = "\n".join([*lines, "", f"{len(lines)} effects that draw on the character", ""])
    print(found, end="")
    for name, code in own_effects().items():
        about = " ".join([name, *re.findall(r"(?m)^\s*(?:name|desc|tags):.*", code.read_text())]).lower()
        if all(w.lower() in about for w in words) and (not on or uses_sprite(name, code)):
            print("this project's own:", name)


def where(effect=None):
    """The folder pixelfx is in, or the file with an effect's code."""
    if not effect:
        return print(there())
    code = code_of(effect) if is_own(effect) else there() / "src" / "fx" / f"{effect}.js"
    print(code if code.is_file() else sys.exit(f"There's no effect {effect}. `assetcraft effect list` has them."))


# docqet:implements capability:write-own-effect
def new(name, loop=False):
    """Start an effect of the game's own, from pixelfx's template, or from the one that's published under that name."""
    if not NAME.fullmatch(name):
        sys.exit("A new effect is <object>/<effect>, such as slime/burst. Use the same <object> for everything that belongs to it.")
    object, what = name.split("/")
    before = found(f"{name}.js")
    if before and draft_folder_of(before):
        sys.exit(f"{before} is there already.")
    code = before.read_text() if before else template(object, what, loop)
    path = asset_folder(object) / f"{what}.js"
    path.write_text(code)
    print(path, "as it was published, to change" if before else "")
    print("how to write one:", there() / "docs" / "AUTHORING.md")
    print(f"to see it: assetcraft effect preview {name}.js --name {name}")


# docqet:implements capability:use-ready-made-effect
def make_previews(effects, name, *, out=None, bg="#16141f", scale=3, **how):
    """Each effect moving, and a page of stills. `how` is what `frames_of` takes."""
    if scale < 1:
        sys.exit("--scale is 1 or more.")
    if not Path(bg).is_file():
        try:
            ImageColor.getrgb(bg)
        except ValueError:
            sys.exit(f"--bg {bg} is no picture that's there, and no color, such as #16141f.")
    d, name = out_dir(name, out)
    STILLS.mkdir(parents=True, exist_ok=True)
    for effect in map(named, effects):
        frames, pivot, loop, whole = cut_to(effect, **how)
        own = {"code": snapshot(d, code_of(effect))} if is_own(effect) else {}
        w, h = frames[0].size
        if Path(bg).is_file():
            # Over a picture of the game, at the picture's own size, with the effect in its middle.
            back = Image.open(bg).convert("RGBA")
            at = ((back.width - w * scale) // 2, (back.height - h * scale) // 2)
        else:
            back = Image.new("RGBA", ((w + 16) * scale, (h + 16) * scale), bg)
            at = (8 * scale, 8 * scale)
        shown = []
        for f in frames:
            big = Image.new("RGBA", back.size)
            big.paste(f.resize((w * scale, h * scale), Image.NEAREST), at)
            shown.append(Image.alpha_composite(back, big).convert("RGB"))
        stem = name + (f"-{Path(effect).stem}" if len(effects) > 1 else "")
        moving = free_name(d, stem, ".webp")
        still = STILLS / f"{d.name}-{moving.stem}-frames.png"
        shown[0].save(moving, save_all=True, append_images=shown[1:], duration=round(1000 / how["fps"]), loop=0, lossless=True)
        picks = [shown[round(i * (len(shown) - 1) / 11)] for i in range(12)] if len(shown) > 12 else shown
        tw = min(400, back.width)
        th = round(back.height * tw / back.width)
        contact = Image.new("RGB", (4 * (tw + 4), math.ceil(len(picks) / 4) * (th + 4)), "white")
        for i, f in enumerate(picks):
            contact.paste(f.resize((tw, th), Image.NEAREST), (i % 4 * (tw + 4), i // 4 * (th + 4)))
        contact.save(still)
        # What the game would have, which `assetcraft canvas` shows. `publish` makes it again.
        facts = None
        if draft_folder_of(moving) and max(w, h) <= SIZES[-1]:
            sheet, facts = game_sheet(frames, pivot, loop, whole, how["fps"])
            sheet.save(moving.with_name(f"{moving.stem}-sheet.webp"), lossless=True)
        log(d, {"kind": "effect", "what": name, "file": moving.name, "effect": effect, **own, **how, "sheet": facts})
        print(moving, f"{len(frames)} frames of {w}x{h},", "a loop" if loop else "plays once")
        print(still)


def framed(frames, pivot, size=None):
    """The same in the standard frame that's asked for, or the smallest it fits. A whole screen stays as it is."""
    w, h = frames[0].size
    if not size and (w, h) in SCENES:
        return frames, pivot
    size = size or fit_size(w, h)
    if size < max(w, h):
        sys.exit(f"It's {w}x{h}, so --size is {fit_size(w, h)} or more. --start, --seconds and --opts can make it smaller.")
    dx, dy = (size - w) // 2, (size - h) // 2
    return [f.crop((-dx, -dy, size - dx, size - dy)) for f in frames], (pivot[0] + dx, pivot[1] + dy)


def sheet_of(frames, loop, fps, max_width=2048):
    """Its frames in rows, and what has to be known to play them."""
    w, h = frames[0].size
    cols = min(len(frames), max_width // w)
    if not cols:
        sys.exit(f"One frame is {w} wide, more than --max-width.")
    sheet = Image.new("RGBA", (cols * w, math.ceil(len(frames) / cols) * h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i % cols * w, i // cols * h))
    return sheet, {"w": w, "h": h, "frames": len(frames), "ms": round(1000 / fps), "loop": loop}


def game_sheet(frames, pivot, loop, whole, fps, size=None, max_width=2048):
    """The same in a standard frame, and where its origin and its whole picture are in that."""
    frames, at = framed(frames, pivot, size)
    sheet, facts = sheet_of(frames, loop, fps, max_width)
    dx, dy = at[0] - pivot[0], at[1] - pivot[1]
    return sheet, facts | {"origin": [round(at[0]), round(at[1])], "own": [whole[0] + dx, whole[1] + dy, *whole[2:]]}


def write_sheet(effect, path, shown, *, code=None, size=None, max_width=2048, **how):
    """The game's sheet, at `path`. `shown` is where it's going to be, to print. Returns what has to be known to play it."""
    frames, pivot, loop, whole = cut_to(effect, code=code, **how)
    sheet, facts = game_sheet(frames, pivot, loop, whole, how["fps"], size, max_width)
    (w, h), pivot = (facts["w"], facts["h"]), facts["origin"]
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, lossless=True, method=6)
    print(shown, f"{path.stat().st_size / 1024:.0f} KB, {sheet.width}x{sheet.height}")
    lasts = round(len(frames) * 1000 / how["fps"])
    print(json.dumps({"w": w, "h": h, "frames": len(frames)}), f"duration {lasts} ms,",
          f"origin ({pivot[0] / w:.3f}, {pivot[1] / h:.3f}),", "a loop" if loop else "plays once")
    return facts
