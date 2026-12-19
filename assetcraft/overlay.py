"""Put your own art on a character, so it moves with all of its animations. No GPU.

  --paint     flat on the body, such as clothes, dirt, a badge or damage: draw it over start.png
  --attach    something that sits on one spot and can stick out, such as a hat, a flag or a backpack
  --point     no art, only where one spot is in every frame, for the game to put something of its own there

Every pixel of the body is followed through each animation, and the art goes along. <repo>/.assets/<character>/ gets
<move>-<overlay>-sheet.webp, a layer with the same frames as the animation's own sheet, for the game to draw on top,
and <move>-<overlay>.webp, to see it moving. The animations themselves don't change.
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path
from typing import Annotated

import numpy as np
import typer
from PIL import Image
from scipy import ndimage

from . import animate, assets, command
from .animate import AROUND, GREY, TICK
from .assets import asset_folder, fit_size

WORK = assets.HOME / "overlays"
SURE = 10  # how much better the longer way round has to look. At 0 a fast blow lost marks, and at 20 an arm did
TURN = 7.5  # degrees. What's attached turns in steps of this, or it would shiver
TORN = 0.065  # drawings that looked smeared had 0.07 or more of their neighbors from far apart, and clean ones 0.05 or less
KINDS = ("paint", "attach", "point")


# ---------------------------------------------------------------- following the body

def colors(frame):
    """The colors as numbers to compare, with what's empty far from all of them."""
    a = frame[..., :3].astype(np.float32)
    a[frame[..., 3] == 0] = (255, 0, 255)
    return a


def blurred(cost, sigma):
    return ndimage.gaussian_filter(cost, sigma, truncate=2)


def best_shift(new, old, at, reach, sigma, pull):
    """For each pixel of `new`, where in `old` it looks the same, at most `reach` from `at`."""
    h, w = new.shape[:2]
    least = np.full((h, w), np.inf, np.float32)
    found = np.array(at)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            y, x = np.clip(at[0] + dy, 0, old.shape[0] - 1), np.clip(at[1] + dx, 0, old.shape[1] - 1)
            cost = blurred(np.minimum(np.abs(new - old[y, x]).sum(-1), 200), sigma) + pull * math.hypot(dy, dx)
            better = cost < least
            least[better] = cost[better]
            found[0][better], found[1][better] = y[better], x[better]
    return found, least


def smoothed(found, grid, size=5):
    return np.array([ndimage.median_filter(f - g, size) + g for f, g in zip(found, grid)])


def halved(a):
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).mean((1, 3))


def best_step(new, old, at, reach, sigma, pull):
    """As best_shift, from one drawing to the one before, where most of the body moves as what's around it.

    In one flat color, or along a straight edge, many places look the same. So each pixel is asked how sure it is, which
    is how much worse the places further off look, and the unsure ones go along with the sure ones near them."""
    side, grid = new.shape[0], np.indices(new.shape[:2])
    steps = [(dy, dx) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)]
    costs = np.empty((len(steps), side, side), np.float32)
    for cost, (dy, dx) in zip(costs, steps):
        y, x = np.clip(at[0] + dy, 0, side - 1), np.clip(at[1] + dx, 0, side - 1)
        cost[:] = blurred(np.minimum(np.abs(new - old[y, x]).sum(-1), 200), sigma)
    steps = np.array(steps, np.float32)
    first = (costs + pull * np.hypot(*steps.T)[:, None, None]).argmin(0)
    least = np.take_along_axis(costs, first[None], 0)[0]
    other = np.full((side, side), np.inf, np.float32)
    for cost, step in zip(costs, steps):
        far = np.abs(steps[first] - step).max(-1) >= 2
        other[far] = np.minimum(other, cost)[far]
    body = new.sum(-1) != 510  # what's empty has the color (255, 0, 255), and doesn't move
    sure = np.clip((other - least) / 20, 0, 1) ** 2 * body * np.exp(-least / 20)
    field = steps[first].transpose(2, 0, 1) + at - grid
    around, weight = np.zeros_like(field), np.full((side, side), 1e-6, np.float32)
    for wide, share in ((side / 32, 1), (side / 12, 0.05), (side / 4, 0.002)):  # the nearest sure ones count most
        weight += share * ndimage.gaussian_filter(sure, wide)
        around += share * np.array([ndimage.gaussian_filter(f * sure, wide) for f in field])
    around = around / weight + grid - at
    again = costs + pull * np.hypot(steps[:, 0, None, None] - around[0], steps[:, 1, None, None] - around[1])
    return np.clip(steps[again.argmin(0)].transpose(2, 0, 1).astype(int) + at, 0, side - 1)


def step_back(new, old, size=5):
    """Where each pixel of one drawing was in the one before: roughly at a small size first, then exactly."""
    side = new.shape[0]
    grid = np.indices((side, side))
    if side <= 64:
        found = best_step(new, old, grid, max(6, side // 7), 1.5, 0.8)
    else:
        rough = step_back(halved(new), halved(old), 3) - np.indices((side // 2, side // 2))
        found = best_step(new, old, rough.repeat(2, 1).repeat(2, 2) * 2 + grid, 2, 2.0, 0.3)
    return smoothed(found, grid, size)


def best_of(look, start, found, cost, others, margin):
    """Take one of the other answers wherever it looks clearly more alike than the one that's there."""
    h, w = start.shape[:2]
    for other in others:
        y, x = other
        inside = (y >= 0) & (y < h) & (x >= 0) & (x < w)
        new = blurred(np.minimum(np.abs(look - start[np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)]).sum(-1), 200), 2.0)
        better = inside & (new + margin < cost)
        found = np.where(better, other, found)
        cost = np.where(better, new, cost)
    return found, cost


def moved(field, dy, dx):
    """The same answer as the neighbor that far away, carried on to here."""
    return ndimage.shift(field, (0, dy, dx), order=0, mode="nearest") + np.array([dy, dx])[:, None, None]


def set_right(look, start, came, others):
    """Correct where a drawing's pixels came from against the starting picture itself, or small errors would add up."""
    grid = np.indices(look.shape[:2])
    limit = np.array(start.shape[:2])[:, None, None] - 1
    found, cost = best_shift(look, start, np.clip(came, 0, limit), 2, 2.0, 1.5)
    # What was hidden and comes back has lost its place. The body next to it knows, or one of the others does.
    found, cost = best_of(look, start, found, cost, others, 0)
    for far in (8, 4, 2):
        beside = [moved(found, dy * far, dx * far) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
        found, cost = best_of(look, start, found, cost, beside, 3)
    return np.clip(smoothed(found, grid), 0, limit), cost


def chain(looks, start, origin):
    """Follow the drawings one after another, from one whose pixels came from `origin`, or nearly."""
    out = []
    for i, look in enumerate(looks):
        came = origin
        if i:
            y, x = np.clip(step_back(look, looks[i - 1]), 0, look.shape[0] - 1)
            came = out[-1][0][:, y, x]
        out.append(set_right(look, start, came, [origin]))
    return out


def follow(frames, first, origin, returns=False):
    """For each drawing, where each of its pixels was in the starting picture, and how well it looks the same.

    `origin` is where the pixels of the first drawing were. One that `returns` ends in that pose as well, so it's also
    followed from its end: a blow can be too fast to follow, but the way back up from it is slow."""
    start, looks = colors(first), [colors(f) for f in frames]
    out = chain(looks, start, origin)
    if returns:
        back = chain(looks[::-1], start, origin)[::-1]
        for i, (look, ahead, behind) in enumerate(zip(looks, out, back)):
            # The one that has come the shorter way is trusted more, as it has had less time to go wrong.
            least, other = (ahead, behind) if i < len(looks) / 2 else (behind, ahead)
            found, cost = best_of(look, start, *least, [other[0]], SURE)
            out[i] = np.clip(smoothed(found, np.indices(look.shape[:2])), 0, np.array(start.shape[:2])[:, None, None] - 1), cost
    return out


# ---------------------------------------------------------------- the art

def picture(path):
    try:
        a = np.asarray(Image.open(path).convert("RGBA"))
    except OSError:
        sys.exit(f"{path} isn't a picture.")
    if ((a[..., 3] > 0) & (a[..., 3] < 255)).any():
        sys.exit(f"Some pixels of {path} are half clear. Make each solid or empty.")
    if not a[..., 3].any():
        sys.exit(f"{path} is empty.")
    return a


def painted(first, path):
    """What's drawn in a picture: on an empty one of start.png's size, or on a copy of start.png."""
    a = picture(path)
    if a.shape != first.shape:
        sys.exit(f"{path} is {a.shape[1]}x{a.shape[0]}. Paint over start.png, which is {first.shape[1]}x{first.shape[0]}.")
    solid, drawn = first[..., 3] > 0, a[..., 3] > 0
    same = drawn & (a == first).all(-1)
    if outside := int((drawn & ~solid).sum()):
        print(f"note: {outside} pixels of {path} are outside the sprite, with no body to follow, so they're left out. --attach can stick out.")
    if same.sum() > solid.sum() / 2 and (erased := int((solid & ~drawn).sum())):
        print(f"note: {erased} pixels are erased in {path}. An overlay can't take pixels away, so they stay.")
    if not (drawn & solid & ~same).any():
        sys.exit(f"{path} has nothing drawn on the sprite.")
    return np.where((drawn & solid & ~same)[..., None], a, 0).astype("uint8")


def carried(art, came, frame):
    """The art on one drawing, whose pixels came from there. And how torn it is: the share of neighbors that came from far apart."""
    here = (frame[..., 3] > 0) & (art[came[0], came[1], 3] > 0)
    pairs = torn = 0
    for axis in (1, 2):
        a, b = (np.take(came, range(*cut), axis) for cut in ((1, came.shape[axis]), (0, came.shape[axis] - 1)))
        both = np.take(here, range(1, here.shape[axis - 1]), axis - 1) & np.take(here, range(here.shape[axis - 1] - 1), axis - 1)
        pairs, torn = pairs + both.sum(), torn + (both & (np.abs(a - b).max(0) > 2)).sum()
    # A few pixels that went astray would flicker, but what was drawn that small has to stay.
    pieces, _ = ndimage.label(art[..., 3] > 0, AROUND)
    label, count = ndimage.label(here, AROUND)
    if count:
        every = range(1, count + 1)
        size, whole = ndimage.sum(here, label, every), np.bincount(pieces.ravel())[ndimage.maximum(pieces[came[0], came[1]], label, every).astype(int)]
        here &= ~np.isin(label, 1 + np.nonzero(size < np.minimum(0.05 * whole, 12))[0])
    return np.where(here[..., None], art[came[0], came[1]], 0).astype("uint8"), torn / max(pairs, 1)


# ---------------------------------------------------------------- a spot on the body

def best_turn(p, q):
    """The turn and the move that best take points p to q, whatever a few of them say."""
    w = np.ones(len(p))
    for _ in range(9):
        w /= w.sum()
        a, b = w @ p, w @ q
        x, y = (p - a) @ [1j, 1], (q - b) @ [1j, 1]
        turn = (w * np.conj(x) * y).sum()
        turn = turn / abs(turn) if abs(turn) > 1e-6 else 1 + 0j
        off = np.abs(x * turn - y)
        w = 1 / (1 + (off / 2) ** 2) ** 2
    return turn, a, b


def reach(size):
    return max(4, size * 9 / 128)


def spot(at, came, frames, order, size):
    """For each drawing, where a spot of the starting picture is, how far it has turned in degrees, and if it's in sight.

    While it's hidden, it stays as it was last seen."""
    r, out, last = reach(size), [], ((at[0], at[1]), 0.0)
    for f in order:
        m = came[f][0]
        p = np.argwhere((frames[f][..., 3] > 0) & (np.hypot(m[0] - at[1], m[1] - at[0]) <= r))
        seen = len(p) >= max(8, 0.1 * math.pi * r * r)
        if seen:
            turn, a, b = best_turn(p.astype(float), m[:, p[:, 0], p[:, 1]].T.astype(float))
            z = ((np.array([at[1], at[0]]) - b) @ [1j, 1]) / turn
            last = (round(z.real + a[1]), round(z.imag + a[0])), -math.degrees(np.angle(turn))
        out.append((*last, bool(seen)))
    return out


def turned(item, grip, at, degrees, side, pad):
    """An item on a frame of that size, with its grip on a spot. `pad` is how much the frame was widened on each side."""
    y, x = np.indices((side, side)) - pad
    z = ((x - at[0]) + 1j * (y - at[1])) * np.exp(-1j * math.radians(degrees))
    u, v = (np.floor(part + 0.5 + 1e-6).astype(int) + g for part, g in zip((z.real, z.imag), grip))
    inside = (u >= 0) & (v >= 0) & (u < item.shape[1]) & (v < item.shape[0])
    return np.where(inside[..., None], item[np.clip(v, 0, item.shape[0] - 1), np.clip(u, 0, item.shape[1] - 1)], 0).astype("uint8")


def stuck_out(item, grip, path, size):
    """How far an item goes past a frame of that size, at most."""
    v, u = np.nonzero(item[..., 3])
    far = 0
    for at, degrees, _ in path:
        z = ((u - grip[0]) + 1j * (v - grip[1])) * np.exp(1j * math.radians(degrees))
        x, y = np.round(z.real + at[0]), np.round(z.imag + at[1])
        far = max(far, -x.min(), -y.min(), x.max() - size + 1, y.max() - size + 1)
    return int(far)


def marker(size):
    """What shows a point in the preview."""
    r = max(2, size // 32)
    a = np.zeros((2 * r + 1, 2 * r + 1, 4), "uint8")
    a[r], a[:, r] = (255, 0, 200, 255), (255, 0, 200, 255)
    return a


# ---------------------------------------------------------------- a character's animations

def in_place(size, to):
    """Where each pixel of a standard square goes in one of another size. The sprite stands in the middle of both."""
    y, x = np.indices((size, size))
    return np.array([y + (to - to // 16) - (size - size // 16), x + (to - size) // 2])


def moves_of(character):
    """Each animation as it is now, those made from the character's own picture first."""
    found = []
    for d in sorted(animate.home(f"{character}/x").parent.glob("*")):
        name = f"{character}/{d.name}"
        if re.fullmatch(r"[a-z0-9-]+", d.name) and animate.takes(name):
            take, s = animate.open_take(name)
            found.append((name, s, np.load(take / "drawings.npy"), np.asarray(Image.open(take / "sprite.png").convert("RGBA"))))
    return sorted(found, key=lambda m: "@" in m[1]["sprite"])


def origins(moves):
    """For each animation, where every pixel of its drawings was in the first one's starting picture."""
    start, done, drawn = moves[0][3], {}, {}
    waiting = list(moves)
    while waiting:
        names = {m[0] for m in waiting}
        # One that starts from a frame of another animation has to wait for that one.
        now = next((m for m in waiting if m[1]["sprite"].split("@")[0] not in names - {m[0]}), waiting[0])
        waiting.remove(now)
        name, s, frames, sprite = now
        origin, known = in_place(len(sprite), len(start)), True
        source, _, number = s["sprite"].partition("@")
        if number:
            known = False
            before, drawings = done.get(source, (None,))[0], drawn.get(source)
            if before and int(number) < len(before):
                # That frame was put in the middle of its square, so find how far it moved.
                a, b = (Image.fromarray(f).getbbox() for f in (drawings[int(number)], sprite))
                if known := a is not None and (a[2] - a[0], a[3] - a[1]) == (b[2] - b[0], b[3] - b[1]):
                    y, x = np.indices(sprite.shape[:2]) + np.array([a[1] - b[1], a[0] - b[0]])[:, None, None]
                    last = len(drawings[0]) - 1
                    origin = before[int(number)][0][:, np.clip(y, 0, last), np.clip(x, 0, last)]
        done[name] = follow(frames, start, origin, s["kind"] in ("attack", "action")), known
        drawn[name] = frames
    return done


def pages(shown, k, gap=4):
    """Pictures of one size side by side, enlarged."""
    w, h = shown[0].size
    page = Image.new("RGBA", (len(shown) * (w * k + gap) - gap, h * k))
    for i, im in enumerate(shown):
        page.paste(im.resize((w * k, h * k), Image.NEAREST), (i * (w * k + gap), 0))
    return page


def over(frame, top):
    im = Image.fromarray(frame)
    im.alpha_composite(Image.fromarray(top))
    return im


def stacked(tops, cols):
    """Every version's layers in the order of the animation's own sheet, one version under the other."""
    h, w = tops[0][0].shape[:2]
    rows = math.ceil(len(tops[0]) / cols)
    sheet = Image.new("RGBA", (cols * w, rows * h * len(tops)))
    for n, version in enumerate(tops):
        for i, top in enumerate(version):
            sheet.paste(Image.fromarray(top), (i % cols * w, (n * rows + i // cols) * h))
    return sheet, cols * rows


def widened(frame, side):
    pad = (side - len(frame)) // 2
    return np.pad(frame, ((pad, pad), (pad, pad), (0, 0)))


def show(s, frames, tops, moving, page):
    """The overlay on the animation: moving, with its versions side by side, and every drawing on one page."""
    order, side = animate.kept_order(s), len(tops[0][0])
    full = [[over(widened(frames[f], side), top) for f, top in zip(order, version)] for version in tops]
    k = max(1, 1200 // (side * len(tops)))
    lengths = [t * TICK for _, t in s["plan"]]
    if s["kind"] != "loop":
        lengths[-1] += 600  # so each time it plays is clear
    shown = [pages([version[order.index(f)] for version in full], k) for f, _ in s["plan"]]
    shown[0].save(moving, save_all=True, append_images=shown[1:], duration=lengths, loop=0, lossless=True, method=4)
    k, cols = max(1, 256 // side), min(6, len(order))
    rows = math.ceil(len(order) / cols)
    still = Image.new("RGB", (cols * side * k, rows * len(tops) * side * k), GREY)
    for n, version in enumerate(full):
        for i, im in enumerate(version):
            im = im.resize((side * k, side * k), Image.NEAREST)
            still.paste(im, (i % cols * side * k, (n * rows + i // cols) * side * k), im)
    still.save(page)


def make(character, what, o, moves, done):
    """One overlay, for every animation."""
    first, names = moves[0][3], [name.split("/")[1] for name, *_ in moves]
    if clash := [m for m in names if f"{m}-{what}" in names]:
        sys.exit(f"{character} has an animation called {clash[0]}-{what}, whose files would have the same name. Call the overlay something else.")
    work, folder = WORK / animate.repo().name / character / what, asset_folder(character)
    paths, side_of = {}, {}
    if o["kind"] == "paint":
        arts = [painted(first, p) for p in pictures(work, o)]
    else:
        at = o["at"]
        y, x = np.indices(first.shape[:2])
        if ((first[..., 3] > 0) & (np.hypot(y - at[1], x - at[0]) <= reach(len(first)) / 2)).sum() < 6:
            sys.exit(f"{at[0]},{at[1]} isn't on the sprite, so there's nothing there to follow.")
        if o["kind"] == "point":
            items = [marker(len(first))]
            grips = [[items[0].shape[1] // 2] * 2]
        else:
            items = [picture(p) for p in pictures(work, o)]
            grips = [o["grip"] or grip_of(item, first, at) for item in items]
        for name, s, frames, _ in moves:
            path = spot(at, done[name][0], frames, animate.kept_order(s), len(first))
            paths[name] = [(to, 0 if o["upright"] else round(d / TURN) * TURN if o["kind"] == "attach" else round(d), seen) for to, d, seen in path]
        if o["kind"] == "attach":  # as much room in every animation, so the game has one size to deal with
            far = max(stuck_out(i, g, paths[name], s["size"]) for i, g in zip(items, grips) for name, s, *_ in moves)
            side_of = {name: fit_size(s["size"] + 2 * far) for name, s, *_ in moves}
    work.mkdir(parents=True, exist_ok=True)
    (work / "settings.json").write_text(json.dumps(o, indent=1))
    for name, s, frames, _ in moves:
        move, order, (came, known) = name.split("/")[1], animate.kept_order(s), done[name]
        side = side_of.get(name, s["size"])
        pad = (side - s["size"]) // 2
        stem, page = f"{move}-{what}", work / f"{move}.png"
        if o["kind"] == "paint":
            made = [[carried(art, came[f][0], frames[f]) for f in order] for art in arts]
            tops = [[top for top, _ in version] for version in made]
        else:
            tops = [[turned(item, grip, to, d, side, pad) for to, d, _ in paths[name]] for item, grip in zip(items, grips)]
            if o["behind"]:
                tops = [[np.where((widened(frames[f], side)[..., 3] > 0)[..., None], 0, top).astype("uint8") for f, top in zip(order, v)] for v in tops]
        show(s, frames, tops, folder / f"{stem}.webp", page)
        print(folder / f"{stem}.webp")
        if o["kind"] != "point":
            sheet, each = stacked(tops, min(len(order), 2048 // side))
            sheet.save(folder / f"{stem}-sheet.webp", lossless=True, method=6)
            print(folder / f"{stem}-sheet.webp", f"{len(order)} frames of {side}x{side}" +
                  (f" for each of {len(tops)} versions. Version n's frame i, both from 0, is n * {each} + i" if len(tops) > 1 else ""))
            if pad:
                print(f"  it sticks out, so its frames are bigger: the animation's own {s['size']}x{s['size']} is in the middle, {pad} pixels in")
        if o["kind"] == "paint" and (bad := [i for i in range(len(order)) if max(version[i][1] for version in made) > TORN]):
            print(f"TORN in frames {bad} of the sheet, from 0, where the body turns or is covered: look at them.")
        if hidden := [i for i, (_, _, seen) in enumerate(paths.get(name, [])) if not seen]:
            print(f"OUT OF SIGHT in frames {hidden} of the sheet, from 0: there it stays where it was last seen. Look at them.")
        if not known:
            print(f"note: {name} starts from {s['sprite']}, which has changed or gone since, so check where the overlay is.")
        print("  look at:", page)
    if o["kind"] == "point":
        path = folder / f"{character}-{what}.json"
        path.write_text(json.dumps({name.split("/")[1]: [{"x": to[0], "y": to[1], "turn": d, "seen": seen} for to, d, seen in paths[name]]
                                    for name, *_ in moves}))
        print(path, "where it is in each frame, from the frame's top left, and how many degrees it has turned, clockwise")


def grip_of(item, first, at):
    """The place in an item that goes on the spot: drawn in place, it's the spot itself. Otherwise the middle of its bottom."""
    if item.shape == first.shape:
        return at
    left, _, right, bottom = Image.fromarray(item).getbbox()
    return [(left + right) // 2, bottom - 1]


def pictures(work, o):
    """The art where the user has it, so changes to it count, or our copy if it's gone."""
    work.mkdir(parents=True, exist_ok=True)
    found = []
    for n, path in enumerate(map(Path, o["art"])):
        copy = work / f"art-{n}.png"
        if path.is_file():
            picture(path)
            Image.open(path).convert("RGBA").save(copy)
        elif copy.is_file():
            print(f"note: {path} is gone, so this is as it was last time")
        else:
            sys.exit(f"There's no {path}.")
        found.append(copy if not path.is_file() else path)
    return found


# ---------------------------------------------------------------- the command

def position(text, option):
    if not re.fullmatch(r"\d+,\d+", text):
        sys.exit(f"{option} is x,y in pixels, such as 63,45.")
    return [int(v) for v in text.split(",")]


def settings(path, a):
    """What was asked for before, with what's asked for now."""
    kind = next((k for k in KINDS if getattr(a, k)), None)
    if kind:
        o = {"kind": kind, "art": [], "at": None, "grip": None, "behind": False, "upright": False}
        if kind == "point":
            o["at"] = position(a.point, "--point")
        else:
            o["art"] = [str(Path(p).resolve()) for p in getattr(a, kind)]
    elif path.exists():
        o = json.loads(path.read_text())
    else:
        sys.exit(f"There's no overlay {a.what} yet. Give it --paint, --attach or --point.")
    given = {"at": a.at and position(a.at, "--at"), "grip": a.grip and position(a.grip, "--grip"), "behind": a.behind, "upright": a.upright}
    given = {k: v for k, v in given.items() if v is not None}
    if given and o["kind"] != "attach":
        sys.exit(f"--{next(iter(given))} is only for --attach.")
    o.update(given)
    if o["kind"] == "attach" and not o["at"]:
        sys.exit("--attach needs --at x,y: the spot of start.png it sits on.")
    return o


app = command.app()


AGAIN = "It remembers each overlay. After an animation changes, `assetcraft overlay <character>` makes them all again."


@app.command(help=command.text(__doc__), epilog=command.text(AGAIN))
def overlay(
    what: Annotated[str, typer.Argument(help="<character>/<overlay>, such as wrecker/hat. Only the character gives its start.png, "
                                             "and makes all its overlays again", show_default=False)],
    paint: Annotated[list[str] | None, typer.Option("--paint", metavar="PNG", help="art of start.png's size, drawn on a copy of it or on an "
                                                                                     "empty one. Several are versions of it")] = None,
    attach: Annotated[list[str] | None, typer.Option("--attach", metavar="PNG", help="an item, as small as it is or drawn in place over "
                                                                                       "start.png. Several are versions of it")] = None,
    point: Annotated[str | None, typer.Option("--point", metavar="X,Y", help="a spot of start.png")] = None,
    at: Annotated[str | None, typer.Option("--at", metavar="X,Y", help="the spot of start.png the item sits on")] = None,
    grip: Annotated[str | None, typer.Option("--grip", metavar="X,Y", help="the pixel of the item that goes on that spot "
                                                                              "(default: the middle of its bottom, or where it was drawn)")] = None,
    behind: Annotated[bool | None, typer.Option("--behind/--no-behind", help="the item is behind the character")] = None,
    upright: Annotated[bool | None, typer.Option("--upright/--no-upright", help="the item moves with the spot but doesn't turn")] = None,
    remove: Annotated[bool, typer.Option("--remove", help="forget this overlay, and delete what it made")] = False,
):
    if sum(x is not None for x in (paint, attach, point)) > 1:
        command.wrong("--paint, --attach and --point go one at a time.")
    command.run(do, locals())


def main():
    command.start(app, "overlay", ["--paint", "--attach"])


def do(a):
    if not (m := re.fullmatch(r"([a-z0-9-]+)(?:/([a-z0-9-]+))?", a.what)):
        sys.exit("It's <character>/<overlay>, such as wrecker/hat, or only <character>.")
    character, what = m.groups()
    work = WORK / animate.repo().name / character
    moves = moves_of(character)
    if a.remove:
        if not what or not (work / what / "settings.json").exists():
            sys.exit(f"There's no overlay {a.what}.")
        for path in [*(asset_folder(character) / f"{name.split('/')[1]}-{what}{end}" for name, *_ in moves for end in (".webp", "-sheet.webp")),
                     asset_folder(character) / f"{character}-{what}.json"]:
            path.unlink(missing_ok=True)
        shutil.rmtree(work / what)
        return print(f"removed {a.what}")
    if not moves:
        sys.exit(f"{character} has no animations made here. `assetcraft animate list` has what there is. A still picture needs none: draw on top of it.")
    first = moves[0][3]
    if what:
        wanted = {what: settings(work / what / "settings.json", a)}
    else:
        if any(getattr(a, k) for k in (*KINDS, "at", "grip")) or a.behind is not None or a.upright is not None:
            sys.exit(f"Give the overlay a name, such as {character}/hat.")
        wanted = {d.parent.name: json.loads(d.read_text()) for d in sorted(work.glob("*/settings.json"))}
    work.mkdir(parents=True, exist_ok=True)
    Image.fromarray(first).save(work / "start.png")
    print("start.png, to draw on or to read positions off:", work / "start.png")
    if not wanted:
        return print(f"{character} has no overlays yet")
    done = origins(moves)
    for name, o in wanted.items():
        make(character, name, o, moves, done)
