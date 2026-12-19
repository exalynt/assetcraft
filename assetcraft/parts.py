"""Animate a character from one picture: cut it into parts, put them on joints, and play ready-made movements.

A rig is a YAML file that says where the joints and parts are, in pixels of the finished sprite. The assetcraft-pixel-animation skill has an example.
Colors are never mixed: every pixel of a frame is a color the picture has, so nothing blurs as a part turns.
"""
import math
import sys
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import typer
import yaml
from PIL import Image, ImageDraw
from scipy import ndimage

from . import command
from .assets import HOME, nearest, pick_palette

FINE = 8  # parts are moved on a grid this much finer than the sprite's, then each pixel takes what most of it has
EMPTY = -1
SIDES = ("near", "far")
AROUND = np.ones((3, 3))


# ---------------------------------------------------------------- the rig

class Part:
    def __init__(self, name, spec, pixels):
        self.name, self.pixels = name, pixels
        self.follows = spec.get("follows", name)
        self.hang = spec.get("hang", False)
        self.closed = spec.get("closed")


class Rig:
    def __init__(self, path):
        spec = yaml.safe_load(Path(path).read_text())
        img = Image.open(Path(path).parent / spec["image"]).convert("RGBA")
        self.name = spec.get("name", Path(path).stem)
        self.w = spec.get("width", img.width)
        self.h = round(img.height * self.w / img.width)
        self.facing = {"left": -1, "right": 1}[spec.get("facing", "right")]
        if "joints" not in spec:
            sys.exit("The rig has no joints, which `rig` and `make` need. `cut` works without them.")
        self.joints = {k: np.array(v, float) for k, v in spec["joints"].items()}
        self.need("the rig", ["neck"])
        for whole in (("hip", "knee", "ankle"), ("shoulder", "hand")):
            for side in SIDES:
                names = [f"{j}_{side}" for j in whole]
                if any(n in self.joints for n in names):
                    self.need(f"the {side} {'leg' if 'hip' in whole else 'arm'}", names)
        self.motions = spec.get("motions") or {"walk": {}, "idle": {}}
        finished = self.w == img.width
        if not finished:  # a raw picture: straight to the fine grid, which keeps its detail while parts turn
            img = img.resize((self.w * FINE, self.h * FINE), Image.LANCZOS)
        a = np.asarray(img)
        solid = a[..., 3] >= 128
        if finished:
            self.palette, index = np.unique(a[solid][:, :3], axis=0, return_inverse=True)
            if len(self.palette) > 256:
                sys.exit(f"{spec['image']} has {len(self.palette)} colors, so it isn't a finished sprite. Give the rig a `width`.")
        else:
            sure = ndimage.binary_erosion(solid, iterations=2, border_value=1)
            self.palette = pick_palette(a[sure][:, :3], spec.get("colors", 32))
            index = nearest(a[solid][:, :3], self.palette)
        self.image = np.full(solid.shape, EMPTY)
        self.image[solid] = index.ravel()
        self.unit = 1 if finished else FINE
        self.parts = self.cut(spec["parts"])
        known = places(self, Pose())
        for part in self.parts:
            if part.follows not in known:
                sys.exit(f"The part {part.name} follows {part.follows}, which isn't one of {', '.join(known)}.")

    def cut(self, specs):
        """Each part, front to back. What a part in front covers takes the part's `fill`, or the nearest of its own pixels."""
        parts, taken = [], np.zeros(self.image.shape, bool)
        self.owner = np.full(self.image.shape, EMPTY)
        for i, (name, spec) in enumerate(specs.items()):
            inside = mask(spec["shape"], self.w, self.h, self.unit)
            own = inside & ~taken & (self.image != EMPTY)
            if not own.any():
                sys.exit(f"The part {name} has nothing in it that isn't in a part in front of it.")
            self.owner[own] = i
            pixels = np.where(own, self.image, EMPTY)
            hidden = inside & taken & (self.image != EMPTY)
            if "fill" in spec:
                pixels[hidden] = self.color_at(spec["fill"])
            elif hidden.any():
                _, (y, x) = ndimage.distance_transform_edt(~own, return_indices=True)
                pixels[hidden] = self.image[y, x][hidden]
            taken |= inside
            while self.unit * (pixels.shape[1] // self.image.shape[1]) < FINE:
                pixels = smooth_double(pixels)
            parts.append(Part(name, spec, pixels))
        self.left_out = int(((self.image != EMPTY) & ~taken).sum() / self.unit**2)
        return parts

    def need(self, what, names):
        missing = [n for n in names if n not in self.joints]
        if missing:
            sys.exit(f"For {what}, the rig needs these joints: {', '.join(missing)}.")

    def color_at(self, point):
        x, y = (int((v + 0.5) * self.unit) for v in point)
        if self.image[y, x] == EMPTY:
            sys.exit(f"There's no color to take at {point}, where the picture is empty.")
        return self.image[y, x]

    def leg(self, side):
        hip, knee, ankle = (self.joints[f"{j}_{side}"] for j in ("hip", "knee", "ankle"))
        return hip, math.dist(hip, knee), math.dist(knee, ankle), ankle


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


def smooth_double(a):
    """Twice the size, with diagonals kept smooth (Scale2x), so a turned part has no stair steps of big blocks."""
    p = np.pad(a, 1, constant_values=EMPTY)
    up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = a.repeat(2, 0).repeat(2, 1)
    for dy, dx, v, h, v2, h2 in ((0, 0, up, left, down, right), (0, 1, up, right, down, left),
                                 (1, 0, down, left, up, right), (1, 1, down, right, up, left)):
        out[dy::2, dx::2] = np.where((v == h) & (v != h2) & (h != v2), v, a)
    return out


# ---------------------------------------------------------------- movements

class Pose:
    """How far everything is from the picture. Angles are in degrees, and positive is forward and up."""

    def __init__(self):
        self.body = [0, 0]
        self.chest = 0  # up, with the head and arms but not the legs
        self.head = [0, 0]
        self.hip = {s: 0 for s in SIDES}  # forward
        self.foot = {s: [0, 0, 0] for s in SIDES}  # forward, up, toes up
        self.arm = {s: [0, 0] for s in SIDES}  # at the shoulder, and more at the elbow
        self.sway = 0  # of what hangs
        self.blink = False


def walk(rig, t, stride=0.42, lift=0.16, swing=22, narrow=0.5, steady=None, **_):
    """In place, for the game to move. Each foot is planted for half of it and goes back evenly, so it doesn't slide."""
    rig.need("a walk", [f"hip_{s}" for s in SIDES])
    pose = Pose()
    legs = {s: rig.leg(s) for s in SIDES}
    long = sum(a + b for _, a, b, _ in legs.values()) / 2
    # Seen from the side, legs are closer together than in a picture that's partly from the front.
    closer = {s: [(legs[o][i][0] - legs[s][i][0]) / 2 * narrow * rig.facing for i in (0, 3)] for s, o in (SIDES, SIDES[::-1])}
    for side, start in (("near", 0), ("far", 0.5)):
        u = (t + start) % 1
        if u < 0.5:
            forward, up, toes = 1 - 4 * u, 0, 15 * max(0, 1 - 12 * u)
        else:
            v = 2 * u - 1
            forward, up = -math.cos(math.pi * v), math.sin(math.pi * v)
            toes = -28 * math.sin(math.pi * min(1, v * 1.6)) if v < 0.625 else 10 * v
        pose.hip[side], inward = closer[side]
        pose.foot[side] = [inward + forward * stride * long, up * lift * long, toes]
        # An arm goes with the other leg.
        a = -math.cos(2 * math.pi * u) * swing * (0.3 if side == steady else 1)
        pose.arm[side] = [a, max(0, a) * 0.6]
    pose.sway = 10 * math.sin(2 * math.pi * (2 * t - 0.15))
    # The body sinks as far as it has to for both feet to reach the ground.
    drop = 0
    for side, (hip, a, b, ankle) in legs.items():
        forward, up, _ = pose.foot[side]
        across = ankle[0] - hip[0] + rig.facing * (forward - pose.hip[side])
        reach = math.sqrt(max(0, ((a + b) * 0.998) ** 2 - across**2))
        drop = max(drop, ankle[1] - up - reach - hip[1])
    pose.body = [0, -math.ceil(drop - 0.25)]
    return pose


def idle(rig, t, breath=1, swing=3, blink=True, **_):
    pose = Pose()
    def breathed(t):
        return round(breath * (0.5 - 0.5 * math.cos(2 * math.pi * t)))

    pose.chest = breathed(t)
    pose.head = [0, breathed(t - 0.12) - pose.chest]
    for side in SIDES:
        pose.arm[side] = [swing * math.sin(2 * math.pi * t), 0]
    pose.sway = 5 * math.sin(2 * math.pi * (t - 0.1))
    pose.blink = blink and 0.6 <= t < 0.7
    return pose


def wave(rig, t, arm="near", raised=100, bend=30, swing=18, **_):
    rig.need("a wave", [f"shoulder_{arm}"])
    pose = idle(rig, t, swing=0)
    s = math.sin(2 * math.pi * t)
    if f"elbow_{arm}" in rig.joints:
        pose.arm[arm] = [raised + swing * 0.4 * s, bend + swing * s]
    else:
        pose.arm[arm] = [raised + swing * s, 0]
    pose.sway = 16 * math.cos(2 * math.pi * t)
    return pose


MOTIONS = {"walk": walk, "idle": idle, "wave": wave}


# ---------------------------------------------------------------- posing

def turned(v, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])


def angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def places(rig, pose):
    """For each thing a part can follow: the point it turns about in the picture, where that goes, and how far it turns."""
    j, f = rig.joints, rig.facing
    body = np.array([pose.body[0] * f, -pose.body[1]], float)
    chest = body + [0, -pose.chest]
    head = chest + [pose.head[0] * f, -pose.head[1]]
    out = {"body": (j["neck"], j["neck"] + chest, 0), "head": (j["neck"], j["neck"] + head, 0)}
    for side in SIDES:
        if f"hip_{side}" in j:
            hip0, a, b, ankle0 = rig.leg(side)
            knee0 = j[f"knee_{side}"]
            forward, up, toes = pose.foot[side]
            hip, ankle = hip0 + body + [f * pose.hip[side], 0], ankle0 + [f * forward, -up]
            d = min(math.dist(hip, ankle), a + b - 1e-6)
            along = (a * a - b * b + d * d) / (2 * d)
            side_of = math.sqrt(max(0, a * a - along * along))
            u = (ankle - hip) / math.dist(hip, ankle)
            ways = [hip + u * along + np.array([-u[1], u[0]]) * side_of * k for k in (1, -1)]
            knee = max(ways, key=lambda p: p[0] * f)
            out[f"thigh_{side}"] = (hip0, hip, angle(hip, knee) - angle(hip0, knee0))
            out[f"shin_{side}"] = (knee0, knee, angle(knee, ankle) - angle(knee0, ankle0))
            out[f"foot_{side}"] = (ankle0, ankle, -f * toes)
        if f"shoulder_{side}" in j:
            shoulder0, hand0 = j[f"shoulder_{side}"], j[f"hand_{side}"]
            elbow0 = j.get(f"elbow_{side}", hand0)
            upper, more = pose.arm[side]
            lower = upper + more
            shoulder = shoulder0 + chest
            elbow = shoulder + turned(elbow0 - shoulder0, -f * upper)
            hand = elbow + turned(hand0 - elbow0, -f * lower)
            out[f"upper_arm_{side}"] = (shoulder0, shoulder, -f * upper)
            out[f"lower_arm_{side}"] = (elbow0, elbow, -f * lower)
            out[f"hand_{side}"] = (hand0, hand, -f * lower)
    return out


def draw(rig, pose):
    """One frame: the color of each pixel, and which part it's from."""
    where = places(rig, pose)
    ys, xs = np.mgrid[0:rig.h * FINE, 0:rig.w * FINE]
    xs, ys = xs + 0.5, ys + 0.5
    color, owner = np.full(xs.shape, EMPTY), np.full(xs.shape, EMPTY)
    for i, part in reversed(list(enumerate(rig.parts))):
        pixels = part.pixels
        if part.closed and pose.blink:  # in the color the picture has at that point
            pixels = np.where(pixels != EMPTY, rig.color_at(part.closed), EMPTY)
        pivot, to, turn = where[part.follows]
        if part.hang:
            turn = -rig.facing * pose.sway
        if abs(turn) < 1:  # not turned, so on whole pixels, where it's exactly as it was drawn
            turn, to = 0, pivot + np.round(to - pivot)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        dx, dy = xs - to[0] * FINE, ys - to[1] * FINE
        sx = np.floor(dx * c + dy * s + pivot[0] * FINE).astype(int)
        sy = np.floor(-dx * s + dy * c + pivot[1] * FINE).astype(int)
        ok = (sx >= 0) & (sy >= 0) & (sx < xs.shape[1]) & (sy < xs.shape[0])
        got = np.where(ok, pixels[sy.clip(0, xs.shape[0] - 1), sx.clip(0, xs.shape[1] - 1)], EMPTY)
        color, owner = np.where(got != EMPTY, got, color), np.where(got != EMPTY, i, owner)
    color = most(color, len(rig.palette))
    return color, np.where(color == EMPTY, EMPTY, most(owner, len(rig.parts)))


def most(fine, count):
    """What most of each pixel has, or nothing if over half of it is empty."""
    h, w = fine.shape[0] // FINE, fine.shape[1] // FINE
    cell = np.arange(h * FINE)[:, None] // FINE * w + np.arange(w * FINE) // FINE
    votes = np.bincount((cell * (count + 1) + fine + 1).ravel(), minlength=h * w * (count + 1)).reshape(h, w, -1)
    best = votes[..., 1:].argmax(-1)
    return np.where(votes[..., 0] > FINE * FINE / 2, EMPTY, best)


def picture(rig, color):
    solid = color != EMPTY
    return Image.fromarray(np.dstack([rig.palette[color] * solid[..., None], solid * 255]).astype("uint8"), "RGBA")


# ---------------------------------------------------------------- checks

def pieces(a):
    return ndimage.label(a != EMPTY, AROUND)[1]


def check(rig, motion, frames, poses):
    notes = []
    colors = [c for c, _ in frames]
    owners = [o for _, o in frames]
    for i, c in enumerate(colors):
        edge = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
        if (edge != EMPTY).any():
            notes.append(f"frame {i + 1} touches the edge, so it may be cut off")
    changes = [(colors[i - 1] != c).sum() for i, c in enumerate(colors)]
    same = [i + 1 for i, n in enumerate(changes) if n == 0]
    if same:
        notes.append(f"frames {same} are the same as the one before")
    if changes[0] > 2 * max(1, np.median(changes[1:])):
        notes.append("it jumps as it starts over")
    still = draw(rig, Pose())[1]
    for i, part in enumerate(rig.parts):
        usual = max(1, (still == i).sum())
        gone = [n + 1 for n, o in enumerate(owners) if (o == i).sum() < usual * 0.25]
        if len(gone) > len(frames) / 2:  # a leg is hidden for a moment as it passes the other
            notes.append(f"{part.name} is mostly hidden in frames {gone}")
    for n, o in enumerate(owners):
        if pieces(o) > pieces(still):
            notes.append(f"something has come apart in frame {n + 1}")
    if motion == "walk":
        planted = [poses[i][0].foot["near"][0] - poses[i + 1][0].foot["near"][0] for i in range(len(poses) // 2)]
        notes.append(f"moves {np.mean(planted):.1f} px a frame: the game has to move it as fast, or its feet slide")
    return notes


# ---------------------------------------------------------------- commands

def grown(img, k, back=(70, 74, 96)):
    out = Image.new("RGB", (img.width * k, img.height * k), back)
    big = img.resize(out.size, Image.NEAREST)
    out.paste(big, (0, 0), big)
    return out


def cmd_rig(rig, out, args):
    """The picture as it was cut, to see that every part and joint is where it should be."""
    k = max(4, min(16, 900 // rig.w))
    base = grown(picture(rig, draw(rig, Pose())[0]), k)
    tint = np.array([[230, 60, 60], [60, 200, 90], [70, 120, 255], [240, 200, 40], [200, 80, 220], [40, 210, 210],
                     [255, 140, 40], [150, 255, 120], [255, 130, 180], [150, 150, 255]])
    size = (rig.w * k, rig.h * k)
    owner = np.asarray(Image.fromarray(rig.owner.astype("int32")).resize(size, Image.NEAREST))
    shown = np.asarray(base).astype(float)
    shown = np.where((owner != EMPTY)[..., None], shown * 0.45 + tint[owner % len(tint)] * 0.55, shown)
    cut = Image.fromarray(shown.astype("uint8"))
    d = ImageDraw.Draw(cut)
    for name, (x, y) in rig.joints.items():
        d.ellipse([x * k - 4, y * k - 4, x * k + 4, y * k + 4], fill="white", outline="black")
        d.text((x * k + 6, y * k - 6), name, fill="white", stroke_width=2, stroke_fill="black")
    both = Image.new("RGB", (size[0] * 2 + 8, size[1]), "white")
    both.paste(base, (0, 0))
    both.paste(cut, (size[0] + 8, 0))
    p = out / f"{rig.name}-rig.png"
    both.save(p)
    print(p)
    if rig.unit == 1:
        off = int((draw(rig, Pose())[0] != rig.image).sum())
        print("standing still, it's the same as the picture" if not off else f"standing still, {off} pixels differ from the picture")
    if rig.left_out:
        print(f"{rig.left_out} pixels of the picture are in no part, so they're left out")


def cmd_make(rig, out, args):
    for motion, options in rig.motions.items():
        options = options or {}
        kind = options.get("kind", motion)
        if kind not in MOTIONS:
            sys.exit(f"There's no movement called {kind}. There are {', '.join(MOTIONS)}.")
        count, ms = options.get("frames", 8), options.get("ms", {"walk": 90, "idle": 160}.get(kind, 100))
        settings = {k: v for k, v in options.items() if k not in ("kind", "frames", "ms")}
        poses = [(MOTIONS[kind](rig, i / count, **settings), i) for i in range(count)]
        frames = [draw(rig, p) for p, _ in poses]
        pictures = [picture(rig, c) for c, _ in frames]
        stem = out / f"{rig.name}-{motion}"
        sheet = Image.new("RGBA", (rig.w * count, rig.h))
        for i, p in enumerate(pictures):
            sheet.paste(p, (i * rig.w, 0))
        sheet.save(f"{stem}.webp", lossless=True, method=6)
        big = [grown(p, args.scale) for p in pictures]
        big[0].save(f"{stem}-moving.webp", save_all=True, append_images=big[1:], duration=ms, loop=0, lossless=True)
        ghosts = Image.new("RGBA", (rig.w, rig.h), (0, 0, 0, 0))
        for p in pictures:
            faint = p.copy()
            faint.putalpha(p.getchannel("A").point(lambda v: v // 4))
            ghosts.alpha_composite(faint)
        row = Image.new("RGB", (4 * (rig.w * args.scale + 4), math.ceil((count + 1) / 4) * (rig.h * args.scale + 4)), "white")
        for i, p in enumerate([*big, grown(ghosts, args.scale)]):
            row.paste(p, (i % 4 * (p.width + 4), i // 4 * (p.height + 4)))
        row.save(f"{stem}-frames.png")
        print(f"{stem}.webp", f"{count} frames of {rig.w}x{rig.h}, {ms} ms each")
        for note in check(rig, kind, frames, poses):
            print("  -", note)


def tidy(solid, owner):
    """A cut leaves crumbs and slivers of a part on the rest. Each goes with the part it touches. Returns how many pixels that was."""
    def give(bits, wanted):
        given = 0
        for n in wanted:
            beside = owner[ndimage.binary_dilation(bits == n, AROUND) & (owner != EMPTY)]
            if len(beside):
                owner[bits == n] = np.bincount(beside).argmax()
                given += int((bits == n).sum())
        return given

    rest = solid & (owner == EMPTY)
    near = ndimage.binary_dilation(owner != EMPTY, AROUND, iterations=2)
    thin, count = ndimage.label(rest & ~ndimage.binary_opening(rest, np.ones((2, 2))), AROUND)
    given = give(thin, [n for n in range(1, count + 1) if near[thin == n].mean() >= 0.5])  # one pixel wide, and along the cut
    loose, _ = ndimage.label(solid & (owner == EMPTY), AROUND)
    sizes = np.bincount(loose.ravel())[1:]
    return given + give(loose, np.flatnonzero(sizes < 0.02 * sizes.sum()) + 1)


def cmd_cut(args):
    """Each part as a picture of its own, and what's left without them. All are the sprite's size, so they lie where they were."""
    spec = yaml.safe_load(args.rig.read_text())
    a = np.asarray(Image.open(args.rig.parent / spec["image"]).convert("RGBA"))
    h, w = a.shape[:2]
    if spec.get("width", w) != w or ((a[..., 3] > 0) & (a[..., 3] < 255)).any():
        sys.exit(f"{spec['image']} isn't a finished sprite, with every pixel solid or empty. `assetcraft pixelate` makes one.")
    names = args.only or list(spec["parts"])
    if unknown := [n for n in names if n not in spec["parts"]]:
        sys.exit(f"There's no part called {', '.join(unknown)}. There are {', '.join(spec['parts'])}.")
    solid, owner, filled = a[..., 3] > 0, np.full((h, w), EMPTY), {}
    for i, (name, part) in enumerate(spec["parts"].items()):  # front to back, so a pixel is the first part's that has it
        inside = mask(part["shape"], w, h) & solid
        if not (inside & (owner == EMPTY)).any():
            sys.exit(f"The part {name} has nothing in it that isn't in a part in front of it.")
        if "fill" in part:
            x, y = (int(v) for v in part["fill"])
            if not solid[y, x]:
                sys.exit(f"There's no color to take at {part['fill']}, where the picture is empty.")
            filled[name] = (inside & (owner != EMPTY), a[y, x])
        owner[inside & (owner == EMPTY)] = i
    kept = [list(spec["parts"]).index(n) for n in names]
    owner[~np.isin(owner, kept)] = EMPTY
    crumbs = tidy(solid, owner)
    out = args.out or args.rig.parent
    out.mkdir(parents=True, exist_ok=True)
    stem, made = spec.get("name", args.rig.stem), []
    for name, i in [*zip(names, kept), ("rest", EMPTY)]:
        own = solid & (owner == i)
        piece = np.where(own[..., None], a, 0).astype("uint8")
        if name in filled:
            under, color = filled[name]
            piece[under & ~own] = color
        if not own.any():
            print("nothing is left without them, so there's no picture of the rest")
            continue
        im = Image.fromarray(piece)
        im.save(out / f"{stem}-{name}.png")
        left, top, right, bottom = im.getbbox()
        bits = np.sort(np.bincount(ndimage.label(piece[..., 3], AROUND)[0].ravel())[1:])[::-1]
        apart = f", in {len(bits)} bits of {', '.join(map(str, bits[:6]))} pixels" if len(bits) > 1 else ""
        print(out / f"{stem}-{name}.png", f"{right - left}x{bottom - top} at {left},{top}, middle {(left + right) / 2:g},{(top + bottom) / 2:g}{apart}")
        made.append((name, im))
    if crumbs:
        print(f"{crumbs} pixels of crumbs along the cuts went with the part they touch")
    k = max(1, 384 // max(w, h))
    cell = (w * k + 6, h * k + 20)
    page = Image.new("RGB", (4 * cell[0], math.ceil(len(made) / 4) * cell[1]), "white")
    d = ImageDraw.Draw(page)
    for i, (name, im) in enumerate(made):
        x, y = i % 4 * cell[0], i // 4 * cell[1]
        page.paste(grown(im, k), (x, y + 14))
        d.text((x + 4, y + 1), name, fill="black")
    look = HOME / "previews" / f"{stem}-cut.png"
    look.parent.mkdir(parents=True, exist_ok=True)
    page.save(look)
    print("look at:", look)


app = command.app()


@app.command(help=command.text(__doc__))
def parts(
    cmd: Annotated[Literal["rig", "make", "cut"], typer.Argument(
        help="rig: show how it's cut. make: the sheets, previews and checks. cut: each part as a picture, and the rest without them", show_default=False)],
    rig: Annotated[Path, typer.Argument(help="the rig's YAML file. `cut` needs no joints in it", show_default=False)],
    only: Annotated[list[str] | None, typer.Option("--only", metavar="PART", help="cut: take only these off")] = None,
    out: Annotated[Path | None, typer.Option("-o", "--out", help="output folder (default: the rig's)")] = None,
    scale: Annotated[int, typer.Option("--scale", help="of the previews")] = 5,
):
    command.run(do, locals())


def main():
    command.start(app, "parts", ["--only"])


def do(args):
    if args.cmd == "cut":
        return cmd_cut(args)
    out = args.out or Path(args.rig).parent
    out.mkdir(parents=True, exist_ok=True)
    {"rig": cmd_rig, "make": cmd_make}[args.cmd](Rig(args.rig), out, args)
