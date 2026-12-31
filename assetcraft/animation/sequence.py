"""Puts sprites, animations, effects and loose parts on one timeline, and makes one animation and its sheet of them.

It knows nothing about what the sequence is for. Pixels are never scaled, and colors never mixed: what's thrown turns by quarters, or by any
angle with `turn`, which takes for each pixel the color that most of it has. What has `glow` is on a sheet of its own, which goes over the other
frame for frame, for code to draw lighter.
"""
import functools
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw

from ..effects.effect import frames_of
from ..effects.own import code_of, is_own
from ..effects.pixelfx import uses_sprite
from ..pictures.drawing import turned
from ..shared.files import HOME, NAME, asset_folder, digest, drafts_in, log_made, repo
from ..shared.kept import home_of
from ..shared.sizes import SIZES
from ..shared.written import refuse_taken, remember
from .export import SHOWN
from .takes import TICK, open_take, sprite_of

KINDS = ("sprite", "chips", "animation", "effect", "sheet")  # what a thing is: one of these, and where it comes from
WHEN = {"at", "until", "fade", "then", "count"}
WHERE = {"pos", "throw", "lands", "path", "drift"}
LOOK = {"glow"}
OWN = {"sprite": set(), "chips": {"chip"}, "animation": {"grounded"}, "effect": {"opts", "start", "seconds", "fade_out"},
       "sheet": {"frame", "use", "ms", "loop", "origin"}}
THROW = {"to", "high", "spin", "turn", "bounce", "pull", "flat"}
KNOWN = {"name", "things", "frames", "ms", "size", "ground", "seed", "drift"}
MS = 2 * TICK  # a frame, unless the sequence says: one of Wan's
PULL = 1.1  # how much faster something falls with each frame of that length, in pixels a frame
LONGEST = 400  # frames


def only(what, given, known):
    if not isinstance(given, dict):
        sys.exit(f"{what} has to be settings, each with a name, such as {{{sorted(known)[0]}: ...}}.")
    if odd := set(given) - known:
        sys.exit(f"{what} has {', '.join(sorted(odd))}, which isn't one of {', '.join(sorted(known))}.")
    return given


def number(v, whole=False):
    return isinstance(v, int if whole else (int, float)) and not isinstance(v, bool)


def pair(v, whole=False):
    return isinstance(v, list) and len(v) == 2 and all(number(n, whole) for n in v)


def some(v, whole=False):
    """A number, or one between two."""
    return number(v, whole) or pair(v, whole)


def check(what, settings, table):
    """Stop at a setting that isn't what it has to be, by a table of what each has to be and how that's said. An empty one says nothing."""
    for key, (right, said) in table.items():
        if settings.get(key) is not None and not right(settings[key]):
            sys.exit(f"{what} has `{key}: {settings[key]}`, and it has to be {said}.")


SPEC = {"ms": (lambda v: number(v) and v > 0, "a time in ms, such as 62"), "frames": (lambda v: number(v, True) and v > 0, "a number of frames, such as 45"),
        "seed": (lambda v: number(v, True) and v >= 0, "a whole number, from 0"), "ground": (number, "a row of pixels, such as 60")}
FRAME = (lambda v: some(v, True), "a frame, such as 12, or one between two, such as [10, 14]")
THING = {"at": (some, FRAME[1]), "until": FRAME, "fade": (lambda v: number(v, True) and v >= 0, "a number of frames, such as 6"),
         "count": (lambda v: number(v, True) and v >= 0, "a whole number, such as 5"),
         "pos": (lambda v: isinstance(v, list) and len(v) == 2 and all(some(n) for n in v), "a place, such as [30, 40], where each can be one between two"),
         "chip": (lambda v: pair(v, True), "how small and how large, such as [2, 5]"),
         "frame": (lambda v: (number(v, True) and v > 0) or (pair(v, True) and min(v) > 0), "how big one frame is, such as 64 or [64, 48]"),
         "use": (lambda v: pair(v, True), "the first and the last frame, such as [0, 7]"), "origin": (pair, "a place in the frame, such as [32, 60]"),
         "ms": (lambda v: number(v) and v > 0, "a time in ms, such as 80"), "start": (number, "a time in seconds"),
         "seconds": (number, "a time in seconds"), "fade_out": (number, "a time in seconds")}
THROWN = {key: (some, "a number, or one between two, such as [4, 20]") for key in sorted(THROW - {"flat"})}


class Track:
    """What one thing shows: a picture and its left top corner for each frame since it came on, or nothing."""

    def __init__(self, show, length=None):
        self.show, self.length = show, length  # without a length, it stays
        self.settled, self.hits, self.glow = length, [], False


class Sequence:
    def __init__(self, path, spec):
        check("The sequence", only("The sequence", spec, KNOWN), SPEC)
        self.folder, self.spec = path.parent, spec
        self.ms, self.seed = spec.get("ms", MS), spec.get("seed", 1)
        self.things = spec.get("things") or sys.exit("The sequence has no things.")
        for i, t in enumerate(self.things, 1):
            kind = [k for k in KINDS if k in only(f"Thing {i}", t, set(KINDS) | WHEN | WHERE | LOOK | set().union(*OWN.values()))]
            if len(kind) != 1:
                sys.exit(f"Thing {i} has to be one of {', '.join(KINDS)}.")
            only(f"Thing {i}, {t[kind[0]]},", t, {kind[0]} | WHEN | WHERE | LOOK | OWN[kind[0]])
            if "path" in t and "throw" in t:
                sys.exit(f"Thing {i}, {t[kind[0]]}, has a `path` and a `throw`. Give it one.")
            check(f"Thing {i}, {t[kind[0]]},", t, THING)
        self.stills = [self.picture(t[k]) for t in self.things for k in ("sprite", "chips") if k in t]
        # Every position is in the pixels of the sprite's own frame, so that's what the sequence is built around.
        self.frame = self.stills[0].size if self.stills else next(
            (f[0].size for t in self.things if "animation" in t for f in [self.take(t["animation"])[0]]), (0, 0))
        self.ground = spec.get("ground", self.stills[0].getbbox()[3] if self.stills else self.frame[1] - self.frame[1] // 16)
        self.layers = []  # back to front: what it's called, its first frame, the frame it's gone, and its track
        for i, t in enumerate(self.things):
            rng = np.random.default_rng([self.seed, i])
            for _ in range(t.get("count", 1)):
                self.add(t, rng)
        ends = [at + t.settled for _, at, gone, t in self.layers if t.settled is not None and gone is None] + [g for _, _, g, _ in self.layers if g]
        self.length = spec.get("frames") or max(ends, default=0) or sys.exit("Nothing in the sequence ends, so say how many `frames` it has.")
        if "frames" not in spec and not any(True for _ in self.drawn(self.length)):
            self.length += 1  # when everything's gone, it ends on an empty frame, since a game may hold the last one
        if not isinstance(self.length, int):
            sys.exit("The sequence ends partway through a frame. Give its things whole frames in `at` and `until`.")
        if self.length > LONGEST:
            sys.exit(f"The sequence is {self.length} frames long. {LONGEST} is the most.")

    # ---------------------------------------------------------------- where the pictures come from

    @functools.cache  # noqa: B019 (there's one sequence to a run)
    def picture(self, source):
        """A picture where it lies in its own frame, so what `assetcraft parts cut` made fits together again."""
        if "@" in source:
            return sprite_of(source)
        path = self.folder / source
        if not path.is_file():
            sys.exit(f"There's no {path}.")
        im = Image.open(path).convert("RGBA")
        a = np.asarray(im)
        if ((a[..., 3] > 0) & (a[..., 3] < 255)).any():
            sys.exit(f"Some pixels of {path} are half clear. Make each solid or empty.")
        return im if im.getbbox() else sys.exit(f"{path} is empty.")

    @functools.cache  # noqa: B019
    def take(self, name):
        """An animation's drawings, frame by frame of the sequence, how far it is from the picture it was made from, and whether it's a loop."""
        d, s = open_take(name)
        drawings = np.load(d / "drawings.npy")
        ticks = [f for f, n in s["plan"] for _ in range(n)]
        count = max(1, round(len(ticks) * TICK / self.ms))
        pics = [Image.fromarray(drawings[ticks[min(len(ticks) - 1, int(i * self.ms / TICK))]]) for i in range(count)]
        # `animate make` puts its sprite in the middle. If that's a picture of this sequence, the animation goes where the picture is.
        first = Image.open(d / "sprite.png").convert("RGBA")
        box = first.getbbox()
        for still in self.stills:
            own = still.getbbox()
            if first.crop(box).tobytes() == still.crop(own).tobytes():
                return pics, (own[0] - box[0], own[1] - box[1]), s["kind"] == "loop"
        return pics, (0, 0), s["kind"] == "loop"

    def code(self, name):
        return code_of(name, self.folder) if is_own(name) else None

    @functools.cache  # noqa: B019
    def effect(self, name, opts, start, seconds, fade, on=None):
        return frames_of(name, code=self.code(name), opts=opts, fps=1000 / self.ms, start=start, seconds=seconds, fade=fade, on=on)

    def effect_of(self, t, on=None):
        opts = json.dumps(t["opts"]) if t.get("opts") else None
        return self.effect(t["effect"], opts, t.get("start", 0), t.get("seconds"), t.get("fade_out"), on)

    @functools.cache  # noqa: B019
    def sheet(self, source, w, h):
        path = self.folder / source
        if not path.is_file():
            sys.exit(f"There's no {path}.")
        im = Image.open(path).convert("RGBA")
        if im.width % w or im.height % h:
            sys.exit(f"{path} is {im.width}x{im.height}, which isn't whole frames of {w}x{h}.")
        return [im.crop((x, y, x + w, y + h)) for y in range(0, im.height, h) for x in range(0, im.width, w)]

    def source(self, t, pos, rng):
        """Its pictures, all one size, the first one's left top corner, whether they start over, and whether it's gone after the last."""
        if "animation" in t:
            pics, (dx, dy), loop = self.take(t["animation"])
            if t.get("grounded"):
                low = [(p.getbbox() or (0, 0, 0, self.ground - dy))[3] for p in pics]
                pics = [p.transform(p.size, Image.AFFINE, (1, 0, 0, 0, 1, b + dy - self.ground)) for p, b in zip(pics, low)]
            corner, size, gone = (dx, dy), pics[0].size, False
        elif "effect" in t:
            pics, origin, loop = self.effect_of(t)
            if not pos:
                sys.exit(f"{t['effect']} needs a `pos`: where its origin goes.")
            return pics, (pos[0] - round(origin[0]), pos[1] - round(origin[1])), loop, True
        elif "sheet" in t:
            if not pos or "frame" not in t:
                sys.exit(f"{t['sheet']} needs a `pos`, and `frame`: how big one is, such as 64 or [64, 48].")
            w, h = t["frame"] if isinstance(t["frame"], list) else (t["frame"], t["frame"])
            pics, loop = self.sheet(t["sheet"], w, h), t.get("loop", False)
            first, last = t.get("use", (0, len(pics) - 1))
            pics = pics[first:last + 1] or sys.exit(f"{t['sheet']} has frames 0 to {len(pics) - 1}.")
            each = t.get("ms", self.ms)
            count = max(1, round(len(pics) * each / self.ms))
            pics = [pics[min(len(pics) - 1, int(i * self.ms / each))] for i in range(count)]
            x, y = t.get("origin", (w / 2, h / 2))
            return pics, (round(pos[0] - x), round(pos[1] - y)), loop, True
        else:
            still = self.picture(t.get("sprite") or t["chips"])
            if "chips" in t:  # a few pixels of it, from anywhere on it
                a = np.asarray(still)
                y, x = (int(v) for v in rng.choice(np.argwhere(a[..., 3] > 0)))
                low, high = t.get("chip", (2, 5))
                w, h = (int(v) for v in rng.integers(low, high + 1, 2))
                box = (x, y, min(x + w, still.width), min(y + h, still.height))
            else:
                box = still.getbbox()
            pics, corner, loop, gone = [still.crop(box)], box[:2], False, False
            size = pics[0].size
        if pos:
            corner = (round(pos[0] - size[0] / 2), round(pos[1] - size[1] / 2))
        return pics, corner, loop, gone

    # ---------------------------------------------------------------- what becomes of them

    def add(self, t, rng):
        def pick(v):
            """A number, or one between these two."""
            if isinstance(v, list):
                low, high = v
                return int(rng.integers(low, high + 1)) if isinstance(low, int) and isinstance(high, int) else float(rng.uniform(low, high))
            return v

        name = Path(str(next(t[k] for k in KINDS if k in t))).name
        check(name, t, THING)  # also what comes of another thing, by `then` or `lands`
        at, until = pick(t.get("at", 0)), pick(t["until"]) if "until" in t else None
        if until is not None and until <= at:
            sys.exit(f"{name} is gone in frame {until}, before it comes on in frame {at}.")
        if until is None and (t.get("then") or t.get("fade")):
            sys.exit(f"{name} needs `until`: the frame it's gone, for `then` or `fade`.")
        pics, corner, loop, gone = self.source(t, [pick(v) for v in t["pos"]] if "pos" in t else None, rng)
        if "throw" in t:
            check(f"The throw of {name}", only(f"The throw of {name}", t["throw"], THROW), THROWN)
            how = {k: pick(v) for k, v in t["throw"].items()}
            track = self.thrown(name, pics, corner, loop, how)
        else:
            def show(k):
                return pics[k % len(pics) if loop else min(k, len(pics) - 1)], *corner

            track = Track(show, None if loop or (len(pics) == 1 and not gone) else len(pics))
            if "path" in t:
                track.show = along(track.show, keys_of(name, t["path"]))
        drift = t.get("drift", self.spec.get("drift"))
        if drift:
            vx, vy = (float(v) for v in drift) if pair(drift) else sys.exit(
                f"`drift` is how far it moves in a second, such as [-46, 0], and {name} has {drift}.")
            track.show, track.hits = drifted(track.show, vx, vy, self.ms), [(k, x + round(vx * k * self.ms / 1000)) for k, x in track.hits]
        track.glow = bool(t.get("glow"))
        if gone and not loop and until is None:
            until = at + len(pics)  # an effect is over when it's over
        if t.get("fade"):
            track.show = faded(track.show, until - at, t["fade"], int(rng.integers(1 << 30)))
        self.layers.append((name, at, until, track))
        for k, x in track.hits:
            if t.get("lands") and (until is None or at + k < until):
                self.follow(t["lands"], at + k, x, self.ground, rng)
        if t.get("then"):
            pic, x, y = track.show(until - at - 1) if not t.get("fade") else sys.exit(f"{name} has both `fade` and `then`. Give it one.")
            self.follow(t["then"], until, x, y, rng, pic)

    def follow(self, t, at, x, y, rng, pic=None):
        """What comes of something: an effect or a sheet, where it is. One that draws on a sprite gets its picture."""
        t = {"effect": t} if isinstance(t, str) else dict(t)
        if "effect" in t and pic is not None and uses_sprite(t["effect"], self.code(t["effect"])):
            only("`then`", t, {"effect", "until"} | OWN["effect"])
            frames, origin, loop = self.effect_of(t, Sprite(pic))
            left, top, right, bottom = pic.getbbox()
            corner = (x + left + (right - left) // 2 - round(origin[0]), y + bottom - round(origin[1]))

            def show(k):
                return frames[k % len(frames) if loop else min(k, len(frames) - 1)], *corner

            track = Track(show, None if loop else len(frames))
            self.layers.append((Path(t["effect"]).name, at, t.get("until") or (None if loop else at + len(frames)), track))
            return
        if pic is not None:  # its feet, or its middle for a sheet
            left, top, right, bottom = pic.getbbox() or (0, 0, *pic.size)
            x, y = x + (left + right) / 2, y + (bottom if "effect" in t else (top + bottom) / 2)
        if not {"effect", "sheet"} & set(t):
            sys.exit("`then` and `lands` are an effect's name, or the settings of an effect or a sheet.")
        self.add({**t, "at": at, "pos": [round(x), round(y)]}, rng)

    def thrown(self, name, pics, corner, loop, how):
        """It goes up, comes down, bounces and lies still."""
        a = self.ms / MS  # a sequence with shorter frames moves less in each
        pull, bounce, spin = how.get("pull", PULL) * a * a, how.get("bounce", 0.38), how.get("spin", 0)
        turn = how.get("turn", 0) * a  # degrees a frame, clockwise, instead of quarters
        if turn and spin:
            sys.exit(f"The throw of {name} has `spin`, by quarters, and `turn`, by degrees. Give it one.")
        boxes = [b for p in pics if (b := p.getbbox())]  # what's seen of it lands, not the empty frame around it
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        x, y = corner[0] + (box[0] + box[2]) / 2, corner[1] + (box[1] + box[3]) / 2
        pics = [p.crop(box) for p in pics]
        size = pics[0].size
        if pull <= 0 or not 0 <= bounce < 1:
            sys.exit(f"The throw of {name} needs a `pull` over 0, and a `bounce` from 0 to under 1.")

        def tall(degrees):
            if degrees % 90 == 0:
                return size[(degrees // 90) % 2 == 0]
            r = math.radians(degrees)
            return abs(size[0] * math.sin(r)) + abs(size[1] * math.cos(r))

        def angle(frames, quarters=0):
            return quarters * 90 if not turn else frames * turn

        up = math.sqrt(2 * pull * max(0, how.get("high", 0)))
        # How long it's in the air the first time, to come down where it should.
        air, fall, v = 0, y, -up
        while air < LONGEST:
            air, v = air + 1, v + pull
            fall += v
            if fall >= self.ground - tall(angle(air, air // abs(spin) * (1 if spin > 0 else -1) if spin else 0)) / 2:
                break
        else:
            sys.exit(f"{name} never lands. Give it more `pull`, or throw it less `high`.")
        vx, vy, quarters, degrees, where, hits = (how.get("to", x) - x) / air, -up, 0, 0.0, [(x, y, 0)], []
        while len(where) < LONGEST:
            vy += pull
            x, y = x + vx, y + vy
            if spin and len(where) % abs(spin) == 0:
                quarters += 1 if spin > 0 else -1
            degrees += turn
            now = angle(1, quarters) if not turn else degrees
            floor = self.ground - tall(now) / 2
            if y >= floor:
                if vy > 3 * a or not hits:
                    hits.append((len(where), round(x)))
                y, vx, vy, turn = floor, vx * 0.55, -vy * bounce, turn * 0.55
                if -vy < 1.6 * a:
                    now = 90 * round(now / 90)  # it comes to lie on a side
                    if how.get("flat") and tall(now) > tall(now + 90):
                        now += 90
                    where.append((x, self.ground - tall(now) / 2, now))
                    break
            where.append((x, y, now))

        def show(k):
            x, y, now = where[min(k, len(where) - 1)]
            pic = pics[k % len(pics) if loop else min(k, len(pics) - 1)]
            if now % 90:
                pic = turned(pic, now)[0]
            elif quarter := int(now // 90) % 4:
                pic = pic.transpose((Image.ROTATE_270, Image.ROTATE_180, Image.ROTATE_90)[quarter - 1])
            return pic, round(x - pic.width / 2), round(y - pic.height / 2)

        track = Track(show)
        track.settled, track.hits = len(where), hits
        return track

    def drawn(self, t, glow=False):
        """What's on in one frame, back to front: what glows, or the rest."""
        for _, at, gone, track in self.layers:
            if at <= t and (gone is None or t < gone) and track.glow == glow:
                pic, x, y = track.show(t - at)
                if box := pic.getbbox():
                    yield pic.crop(box), x + box[0], y + box[1]


class Sprite:
    """A picture for an effect to play on. Two with the same pixels are the same, so the effect is made once."""

    def __init__(self, pic):
        self.pic = pic.crop(pic.getbbox())
        self.key = (self.pic.size, self.pic.tobytes())

    def __eq__(self, other):
        return self.key == other.key

    def __hash__(self):
        return hash(self.key)


def keys_of(name, path):
    """The keys of a path: [frame, x, y], or with how far it's turned, [frame, x, y, degrees], from where it'd be without one."""
    if not isinstance(path, list) or not path or not all(isinstance(k, list) and len(k) in (3, 4) and all(map(number, k)) for k in path):
        sys.exit(f"The path of {name} is keys, each [frame, x, y] or [frame, x, y, degrees], such as [[0, 0, 0], [12, 30, -8, 90]].")
    keys = sorted([float(v) for v in (*k, 0)[:4]] for k in path)
    return keys if keys[0][0] == 0 else [[0, 0, 0, 0], *keys]


def along(show, keys):
    """It moves from key to key, evenly between them, and stays at the last."""
    def shown(k):
        pic, x, y = show(k)
        before = max((key for key in keys if key[0] <= k), key=lambda key: key[0])
        after = next((key for key in keys if key[0] > k), before)
        t = 0 if after is before else (k - before[0]) / (after[0] - before[0])
        dx, dy, degrees = (b + (c - b) * t for b, c in zip(before[1:], after[1:]))
        if abs(degrees) >= 0.5:
            middle = (x + pic.width / 2, y + pic.height / 2)
            pic = turned(pic, degrees)[0]
            x, y = middle[0] - pic.width / 2, middle[1] - pic.height / 2
        return pic, round(x + dx), round(y + dy)
    return shown


def drifted(show, vx, vy, ms):
    """It moves along by so many pixels a second, whatever else it does."""
    def shown(k):
        pic, x, y = show(k)
        return pic, x + round(vx * k * ms / 1000), y + round(vy * k * ms / 1000)
    return shown


def faded(show, length, count, seed):
    """It breaks up in clumps of four pixels over its last frames."""
    def shown(k):
        pic, x, y = show(k)
        left = (length - k) / (count + 1)
        if left >= 1:
            return pic, x, y
        a = np.asarray(pic).copy()
        order = np.random.default_rng(seed).random((a.shape[0] // 2 + 1, a.shape[1] // 2 + 1)).repeat(2, 0).repeat(2, 1)
        a[order[:a.shape[0], :a.shape[1]] >= left] = 0
        return Image.fromarray(a), x, y
    return shown


# ---------------------------------------------------------------- what comes out

def room(sequence, shown):
    """The standard square it all fits, around the middle of the sprite's frame, so a game can line the two up and flip them."""
    boxes = [(x, y, x + p.width, y + p.height) for frame in shown for p, x, y in frame]
    if not boxes:
        sys.exit("There's nothing to see in the sequence.")
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    w, h = sequence.frame
    middle = w // 2 if w else (left + right) // 2
    wide, tall = 2 * max(middle - left, right - middle), bottom - top
    side = sequence.spec.get("size") or next((s for s in SIZES if s >= max(wide, tall)), SIZES[-1])
    if side not in SIZES:
        sys.exit(f"`size` is one of {', '.join(map(str, SIZES))}.")
    # The sprite's frame stays whole if there's room, and what's under its feet is in.
    low = max(bottom, h) if max(bottom, h) - top <= side else bottom
    return side, middle - side // 2, low - side, (left, top, right, bottom)


def own_frame(path):
    """Where the sprite's own frame is in the sequence's, or None when there's no sprite in it."""
    sequence = Sequence(path, yaml.safe_load(path.read_text()))
    _, left, top, _ = room(sequence, [list(sequence.drawn(t, glow)) for glow in (False, True) for t in range(sequence.length)])
    return [-left, -top, *sequence.frame] if sequence.frame[0] else None


def refuse_other(object, what, targets):
    """Stop when another asset among the drafts has one of these files, or is called the same and would lose its own."""
    from ..game.made import items

    for i in items(repo(), object):
        if i.kind != "sequence" and (i.path in targets or (i.kind == "animation" and i.what == what)):
            sys.exit(f"{object}/{i.what} is another asset among the drafts, {i.kind}, which the sequence would be written over. Give it another `name`.")


# docqet:implements capability:put-on-one-timeline rule:same-request-same-art
def make(path, out=None, replace=False):
    try:
        spec = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as e:
        sys.exit(f"{path}: {e}")
    if not isinstance(spec, dict) or not NAME.fullmatch(str(spec.get("name"))):
        sys.exit("The sequence needs a `name`, <object>/<asset>, such as robot/smash.")
    object, what = spec["name"].split("/")
    folder = out or drafts_in(repo()) / object
    targets = [folder / f"{what}{end}.webp" for end in ("", "-sheet", "-glow", "-glow-sheet")]
    refuse_taken(targets, replace) if out else refuse_other(object, what, targets)
    sequence = Sequence(path, spec)
    shown, glows = ([list(sequence.drawn(t, glow)) for t in range(sequence.length)] for glow in (False, True))
    side, left, top, reach = room(sequence, shown + glows)
    cut = []
    pages, lit = (paged(frames, side, left, top, cut) for frames in (shown, glows))
    glowing = any(p.getbbox() for p in lit)
    drawings, lengths, lights = [], [], []
    for page, light in zip(pages, lit):
        if drawings and page.tobytes() == drawings[-1].tobytes() and light.tobytes() == lights[-1].tobytes():
            lengths[-1] += 1
        else:
            drawings.append(page)
            lights.append(light)
            lengths.append(1)

    folder = out or asset_folder(object)
    folder.mkdir(parents=True, exist_ok=True)
    times = [n * sequence.ms for n in lengths]
    facts = {"w": side, "h": side, "frames": len(drawings), "ms": times, "loop": False, "tick": sequence.ms,
             **({"own": [-left, -top, *sequence.frame]} if sequence.frame[0] else {})}
    cols = min(len(drawings), 2048 // side)
    for name, made, more in [(what, drawings, {}), *([(f"{what}-glow", lights, {"over": what})] if glowing else [])]:
        target, sheet = folder / f"{name}.webp", folder / f"{name}-sheet.webp"
        saved(made, side, times, target, sheet, cols)
        log_made(target, {"kind": "sequence", "sequence": str(path.resolve()), "parts": parts_of(path, spec), "sheet": facts, **more})
    target, sheet = folder / f"{what}.webp", folder / f"{what}-sheet.webp"
    if out:
        remember(targets)
    look = HOME / "previews" / f"{object}-{what}-frames.png"
    look.parent.mkdir(parents=True, exist_ok=True)
    numbered(pages, reach, (left, top)).save(look)

    print(target, f"{sequence.length} frames of {sequence.ms} ms, {sequence.length * sequence.ms} ms, {target.stat().st_size // 1024} KB")
    print(sheet, f"{len(drawings)} frames of {side}x{side}, {cols} to a row, {sheet.stat().st_size // 1024} KB")
    if glowing:
        print(folder / f"{what}-glow-sheet.webp", "what glows, frame for frame over it, for your code to draw lighter")
    print("durations:", json.dumps(times))
    if sequence.frame[0]:
        print(f"the sprite's own {sequence.frame[0]}x{sequence.frame[1]} frame is at {-left},{-top} in it")
    landed = {}
    for name, at, gone, track in sequence.layers:
        landed.setdefault(name, []).append([at + k for k, _ in track.hits if gone is None or at + k < gone])
    for name, each in landed.items():
        hits = [k for one in each for k in one]
        if hits:
            print(name, f"lands in frames {', '.join(map(str, hits))}" if len(each) < 3 else f"lands {len(hits)} times, in frames {min(hits)} to {max(hits)}")
    if cut:
        print(f"CUT OFF in frames {sorted(set(cut))}: things reach from {reach[0]},{reach[1]} to {reach[2]},{reach[3]}, and the frame from {left},{top} "
              f"to {left + side},{top + side}.")
    if not pages[-1].getbbox():
        print("it ends empty")
    print("look at:", look)


def paged(frames, side, left, top, cut):
    """Each frame on a page of the standard square, and the frames where something goes past its edge."""
    pages = []
    for t, frame in enumerate(frames):
        page = Image.new("RGBA", (side, side))
        for pic, x, y in frame:
            x, y = x - left, y - top
            inside = (max(0, -x), max(0, -y), min(pic.width, side - x), min(pic.height, side - y))
            if inside != (0, 0, *pic.size):
                cut.append(t)
            if inside[2] > inside[0] and inside[3] > inside[1]:
                page.alpha_composite(pic.crop(inside), (x + inside[0], y + inside[1]))
        pages.append(page)
    return pages


def saved(drawings, side, times, target, sheet, cols):
    """It moving, larger, and its sheet."""
    k = max(1, SHOWN // side)
    big = [p.resize((side * k, side * k), Image.NEAREST) for p in drawings]
    big[0].save(target, save_all=True, append_images=big[1:], duration=[*times[:-1], times[-1] + 600], loop=0, lossless=True, method=4)
    grid = Image.new("RGBA", (cols * side, math.ceil(len(drawings) / cols) * side))
    for i, p in enumerate(drawings):
        grid.paste(p, (i % cols * side, i // cols * side))
    grid.save(sheet, lossless=True, method=6)


def numbered(pages, reach, corner):
    """Every frame with its number, cut to what's used of it."""
    box = (reach[0] - corner[0], reach[1] - corner[1], reach[2] - corner[0], reach[3] - corner[1])
    box = (max(0, box[0]), max(0, box[1]), min(pages[0].width, box[2]), min(pages[0].height, box[3]))
    w, h = box[2] - box[0], box[3] - box[1]
    k = max(1, 240 // max(w, h))
    cols = max(1, min(len(pages), 1800 // (w * k + 4)))
    sheet = Image.new("RGB", (cols * (w * k + 4), math.ceil(len(pages) / cols) * (h * k + 16)), "white")
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(pages):
        x, y = i % cols * (w * k + 4), i // cols * (h * k + 16)
        back = Image.new("RGBA", (w, h), (90, 100, 120, 255))
        back.alpha_composite(p.crop(box))
        sheet.paste(back.convert("RGB").resize((w * k, h * k), Image.NEAREST), (x, y + 13))
        d.text((x + 3, y + 1), str(i), fill="black")
    return sheet


# ---------------------------------------------------------------- its file

def sequence_pictures(spec):
    """Each place in a sequence that names a picture, or the code of an effect of the game's own: the settings it's in, and the key."""
    todo = [*spec.get("things", [])]
    while todo:
        t = todo.pop()
        yield from ((t, key) for key in ("sprite", "chips", "sheet") if key in t)
        yield from ((t, key) for key in ("effect", "then", "lands") if isinstance(t.get(key), str) and is_own(t[key]))
        todo += [t[key] for key in ("then", "lands") if isinstance(t.get(key), dict)]


def parts_of(path, spec):
    """The sequence's file and the effects' code, as they were when it was made: changed since, it's another sequence."""
    codes = {t[key] for t, key in sequence_pictures(spec) if is_own(t[key])}
    return {"sequence": digest(path), **{code: digest(code_of(code, path.parent)) for code in sorted(codes)}}


def back_to_drafts(name):
    """The file of a sequence by its name: the one being worked on, or the published one, with its pictures beside it."""
    object, what = name.split("/")
    path, kept = drafts_in(repo()) / object / f"{what}.yaml", home_of(repo(), object, "sequence", what)
    if path.is_file():
        return path
    if not (kept / f"{what}.yaml").is_file():
        sys.exit(f"There's no sequence {name}. `assetcraft list` has what there is.")
    folder = asset_folder(object)
    files = [p.relative_to(kept) for p in kept.rglob("*") if p.is_file()]
    if taken := [f for f in files if (folder / f).exists() and (folder / f).read_bytes() != (kept / f).read_bytes()]:
        sys.exit(f"{', '.join(str(folder / f) for f in taken)} would be written over. Move it away first.")
    for f in files:
        (folder / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(kept / f, folder / f)
        remember([folder / f])
    print("the sequence's file, to change:", path)
    return path


def make_all(a):
    for path in a.sequence:
        make(back_to_drafts(str(path)) if NAME.fullmatch(str(path)) and not path.is_file() else path, a.out, a.replace)
