"""Moves the parts of one picture, by a rig that says where they and their joints are, or takes them off it.

A rig has `joints`, for a person, whose movements are made here, such as a walk. Or it has `bones`, for anything else, such as a machine, an animal
or a door, each with a point it turns about and the bone it follows, and its movements are poses written in the rig, frame by frame, with how long
each is shown. Colors are never mixed: every pixel of a frame is a color the picture has, so nothing blurs as a part turns.

A rig among an object's drafts makes drafts: each movement is an animation of the object's, and each of the rig's `looks` a layer that goes over it,
frame for frame, with the rig kept as the code they're drawn by.
"""
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy import ndimage

from ..shared.files import HOME, draft_folder_of, log_made
from ..shared.palette import nearest, pick_palette
from ..shared.written import refuse_taken, remember
from .drawing import AROUND, EMPTY, FINE, changed, mask, most, smooth_double

SIDES = ("near", "far")
BODY = "body"  # the bone everything else is on, which is the whole picture
IN_A_KEY = ("ms", "tween", "ease", "blink", "show", "hide")


# ---------------------------------------------------------------- the rig

def inside_of(name, spec, w, h, unit=1):
    """Where a part is."""
    try:
        return mask(spec["shape"], w, h, unit)
    except (KeyError, IndexError, TypeError, ValueError):
        sys.exit(f"The part {name} needs a `shape`: a box [left, top, right, bottom], three points or more, or a list of either.")


class Part:
    def __init__(self, name, spec, pixels, looks):
        self.name, self.pixels, self.looks = name, pixels, looks
        self.follows = spec.get("follows", name)
        self.hang = spec.get("hang", False)
        self.closed = spec.get("closed")


class Bone:
    def __init__(self, name, spec):
        spec = {"at": spec} if isinstance(spec, list) else spec or {}
        if not isinstance(spec, dict) or "at" not in spec:
            sys.exit(f"The bone {name} needs `at`, the point of the picture it turns about, such as [20, 30].")
        self.name, self.at = name, np.array(spec["at"], float)
        self.on = spec.get("follows", BODY if name != BODY else None)  # `on` would be read as yes, by YAML
        self.stretches = None  # which way, and the band that's repeated: (axis, first, past the last)
        if band := spec.get("stretches"):
            if not isinstance(band, dict) or len(band) != 1 or next(iter(band)) not in ("rows", "cols"):
                sys.exit(f"The bone {name} stretches `rows: [first, past the last]` of its parts, or `cols: [...]`.")
            way, (first, past) = next(iter(band.items()))
            self.stretches = (0 if way == "rows" else 1, int(first), int(past))


class Rig:
    def __init__(self, path):
        self.path = Path(path)
        spec = yaml.safe_load(self.path.read_text()) or {}
        self.folder = self.path.parent
        img = self.open(spec.get("image") or sys.exit("The rig needs `image`, the picture it's cut from."))
        self.name = spec.get("name", self.path.stem)
        self.w = spec.get("width", img.width)
        self.h = round(img.height * self.w / img.width)
        self.facing = {"left": -1, "right": 1}[spec.get("facing", "right")]
        self.joints, self.bones = spec.get("joints"), None
        if self.joints and spec.get("bones"):
            sys.exit("A rig has `joints`, for a person, or `bones`, for anything else, and not both.")
        if spec.get("bones"):
            self.bones = {BODY: Bone(BODY, [self.w / 2, self.h / 2])} | {n: Bone(n, s) for n, s in spec["bones"].items()}
            for bone in self.bones.values():
                seen = {bone.name}
                b = bone
                while b.on:
                    if b.on not in self.bones:
                        sys.exit(f"The bone {b.name} follows {b.on}, which isn't one of {', '.join(self.bones)}.")
                    if b.on in seen:
                        sys.exit(f"The bones {', '.join(seen)} follow each other round.")
                    seen.add(b.on)
                    b = self.bones[b.on]
            self.motions = spec.get("motions") or sys.exit("A rig with bones needs `motions`, each with its `keys`.")
        elif self.joints:
            self.joints = {k: np.array(v, float) for k, v in self.joints.items()}
            self.need("the rig", ["neck"])
            for whole in (("hip", "knee", "ankle"), ("shoulder", "hand")):
                for side in SIDES:
                    names = [f"{j}_{side}" for j in whole]
                    if any(n in self.joints for n in names):
                        self.need(f"the {side} {'leg' if 'hip' in whole else 'arm'}", names)
            self.motions = spec.get("motions") or {"walk": {}, "idle": {}}
        else:
            sys.exit("The rig has no joints, for a person, or bones, for anything else, which `rig` and `make` need. `cut` works without them.")
        self.frame = tuple(int(v) for v in spec.get("frame", (self.w, self.h)))  # how large each frame is
        self.place = np.array(spec.get("place", (0, 0)), float)  # where the picture's top left is in it
        self.files = [spec["image"]]
        looks = {name: self.open(file) for name, file in (spec.get("looks") or {}).items()}
        part_looks = {(part, look): self.open(file) for part, s in spec["parts"].items() for look, file in (s.get("looks") or {}).items()}
        self.files += [*(spec.get("looks") or {}).values(), *(f for s in spec["parts"].values() for f in (s.get("looks") or {}).values())]
        for name, other in [*looks.items(), *((f"{p} {lk}", o) for (p, lk), o in part_looks.items())]:
            if other.size != img.size:
                sys.exit(f"The look {name} is {other.width}x{other.height}, and the picture is {img.width}x{img.height}. A look is the same picture, changed.")
        finished = self.w == img.width
        pictures = [img, *looks.values(), *part_looks.values()]
        if not finished:  # a raw picture: straight to the fine grid, which keeps its detail while parts turn
            pictures = [p.resize((self.w * FINE, self.h * FINE), Image.LANCZOS) for p in pictures]
        arrays = [np.asarray(p) for p in pictures]
        solids = [a[..., 3] >= 128 for a in arrays]
        if finished:
            self.palette = np.unique(np.concatenate([a[s][:, :3] for a, s in zip(arrays, solids)]), axis=0)
            if len(self.palette) > 256:
                sys.exit(f"{spec['image']} has {len(self.palette)} colors with its looks, so it isn't a finished sprite. Give the rig a `width`.")
        else:
            sure = ndimage.binary_erosion(solids[0], iterations=2, border_value=1)
            self.palette = pick_palette(arrays[0][sure][:, :3], spec.get("colors", 32))
        indexed = []
        for a, solid in zip(arrays, solids):
            index = np.full(solid.shape, EMPTY)
            index[solid] = nearest(a[solid][:, :3], self.palette).ravel()
            indexed.append(index)
        self.image = indexed[0]
        self.unit = 1 if finished else FINE
        self.part_looks = dict(zip(part_looks, indexed[1 + len(looks):]))
        self.parts = self.cut(spec["parts"], self.image, own=True)
        self.looks = {name: self.cut(spec["parts"], index) for name, index in zip(looks, indexed[1:1 + len(looks)])}
        self.spots = {n: (s.get("follows", BODY), np.array(s["at"], float)) for n, s in (spec.get("spots") or {}).items()}
        known = places(self, Pose())
        for part in self.parts:
            if part.follows not in known:
                sys.exit(f"The part {part.name} follows {part.follows}, which isn't one of {', '.join(known)}.")
        for name, (on, _) in self.spots.items():
            if on not in known:
                sys.exit(f"The spot {name} follows {on}, which isn't one of {', '.join(known)}.")

    def open(self, file):
        path = self.folder / str(file)
        try:
            return Image.open(path).convert("RGBA")
        except OSError:
            sys.exit(f"There's no picture {file} beside the rig.")

    def cut(self, specs, image, own=False):
        """Each part, front to back. What a part in front covers takes the part's `fill`, or the nearest of its own pixels."""
        parts, taken = [], np.zeros(image.shape, bool)
        if own:
            self.owner = np.full(image.shape, EMPTY)
        for i, (name, spec) in enumerate(specs.items()):
            inside = inside_of(name, spec, self.w, self.h, self.unit)
            looks = {}
            for (part, look), other in self.part_looks.items():
                if part == name:
                    looks[look] = self.part_pixels(spec, inside, taken, other)
            pixels = self.part_pixels(spec, inside, taken, image, name if own else None)
            if own:
                self.owner[inside & ~taken & (image != EMPTY)] = i
            taken |= inside
            parts.append(Part(name, spec, pixels, looks))
        if own:
            self.left_out = int(((image != EMPTY) & ~taken).sum() / self.unit**2)
        return parts

    def part_pixels(self, spec, inside, taken, image, name=None):
        own = inside & ~taken & (image != EMPTY)
        if name and not own.any():
            sys.exit(f"The part {name} has nothing in it that isn't in a part in front of it.")
        pixels = np.where(own, image, EMPTY)
        hidden = inside & taken & (image != EMPTY)
        if "fill" in spec:
            pixels[hidden] = self.color_at(spec["fill"])
        elif hidden.any() and own.any():
            _, (y, x) = ndimage.distance_transform_edt(~own, return_indices=True)
            pixels[hidden] = image[y, x][hidden]
        while self.unit * (pixels.shape[1] // image.shape[1]) < FINE:
            pixels = smooth_double(pixels)
        return pixels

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

    def points(self):
        """Its joints, or the points its bones turn about, by name."""
        return {n: b.at for n, b in self.bones.items()} if self.bones else self.joints


# ---------------------------------------------------------------- movements

class Pose:
    """How far everything is from the picture. For a person, angles are in degrees, and positive is forward and up. For bones, each one's
    turn is clockwise as it's seen, and its move and stretch in pixels."""

    def __init__(self):
        self.body = [0, 0]
        self.chest = 0  # up, with the head and arms but not the legs
        self.head = [0, 0]
        self.hip = {s: 0 for s in SIDES}  # forward
        self.foot = {s: [0, 0, 0] for s in SIDES}  # forward, up, toes up
        self.arm = {s: [0, 0] for s in SIDES}  # at the shoulder, and more at the elbow
        self.sway = 0  # of what hangs
        self.blink = False
        self.bones = {}  # name: [turn, x, y, stretch]
        self.show, self.hide = {}, set()  # a look of a part's, and parts that aren't there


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


def bone_values(rig, value, name):
    """What a key says of one bone: a turn, a move [x, y], or {turn, move, stretch}."""
    if isinstance(value, (int, float)):
        value = {"turn": value}
    elif isinstance(value, list):
        value = {"move": value}
    if not isinstance(value, dict) or set(value) - {"turn", "move", "stretch"}:
        sys.exit(f"In a key, {name} is a turn in degrees, a move such as [1, -2], or {{turn, move, stretch}}.")
    if "stretch" in value and not rig.bones[name].stretches:
        sys.exit(f"The bone {name} doesn't stretch: give it `stretches: {{rows: [first, past the last]}}`, or cols.")
    x, y = value.get("move", (0, 0))
    return [float(value.get("turn", 0)), float(x), float(y), float(value.get("stretch", 0))]


def key_pose(rig, key, motion):
    pose = Pose()
    for name, value in key.items():
        if name in IN_A_KEY:
            continue
        if name not in rig.bones:
            sys.exit(f"A key of {motion} moves {name}, which isn't a bone. They're {', '.join(rig.bones)}, and a key also has {', '.join(IN_A_KEY)}.")
        pose.bones[name] = bone_values(rig, value, name)
    pose.blink = bool(key.get("blink"))
    pose.show = dict(key.get("show") or {})
    pose.hide = set(key.get("hide") or [])
    parts = {p.name: p for p in rig.parts}
    for part, look in pose.show.items():
        if part not in parts or look not in parts[part].looks:
            sys.exit(f"A key of {motion} shows {part} as {look}, and {part} has {', '.join(parts[part].looks) if part in parts else 'no looks'}.")
    if unknown := pose.hide - set(parts):
        sys.exit(f"A key of {motion} hides {', '.join(sorted(unknown))}, which isn't a part.")
    return pose


def between(a, b, t):
    """A pose part of the way from one to the next. What's shown and hidden is the first one's."""
    pose = Pose()
    pose.blink, pose.show, pose.hide = a.blink, a.show, a.hide
    for name in {*a.bones, *b.bones}:
        x, y = a.bones.get(name, [0, 0, 0, 0]), b.bones.get(name, [0, 0, 0, 0])
        pose.bones[name] = [p + (q - p) * t for p, q in zip(x, y)]
    return pose


def keyed(rig, motion, options):
    """The frames of a movement that's written as keys: each key's pose, and `tween` more on the way to the next, with its `ms` each."""
    keys = options.get("keys") or sys.exit(f"{motion} has no `keys`: a list of poses, each with its `ms`.")
    loop = bool(options.get("loop", False))
    poses = [key_pose(rig, k, motion) for k in keys]
    frames = []
    for i, (key, pose) in enumerate(zip(keys, poses)):
        ms = key.get("ms", options.get("ms")) or sys.exit(f"Key {i + 1} of {motion} has no `ms`, and the movement has none for all of them.")
        frames.append((pose, int(ms)))
        n = int(key.get("tween", 0))
        if n and (i + 1 < len(keys) or loop):
            after = poses[(i + 1) % len(poses)]
            for k in range(1, n + 1):
                t = k / (n + 1)
                if key.get("ease"):  # slow out of one and into the next
                    t = t * t * (3 - 2 * t)
                frames.append((between(pose, after, t), int(ms)))
    return frames, loop


# ---------------------------------------------------------------- posing

def turned(v, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])


def angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def places(rig, pose):
    """For each thing a part can follow: the point it turns about in the picture, where that goes, and how far it turns."""
    return bone_places(rig, pose) if rig.bones else person_places(rig, pose)


def bone_places(rig, pose):
    """Each bone turns about its point, after the one it follows has, and moves with it: past the end of that one's band, as far as it stretches."""
    out = {}

    def place(name):
        if name not in out:
            bone = rig.bones[name]
            turn, x, y, _ = pose.bones.get(name, [0, 0, 0, 0])
            if not bone.on:
                out[name] = (bone.at, bone.at + (x, y), turn)
            else:
                pivot, to, over = place(bone.on)
                base = bone.at + (x, y)
                under = rig.bones[bone.on]
                if under.stretches and (by := round(pose.bones.get(bone.on, [0, 0, 0, 0])[3])):
                    axis, _, past = under.stretches
                    if bone.at[1 - axis] >= past:
                        base = base + ((0, by) if axis == 0 else (by, 0))
                out[name] = (bone.at, to + turned(base - pivot, over), over + turn)
        return out[name]

    for name in rig.bones:
        place(name)
    return out


def person_places(rig, pose):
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


def stretched(pixels, axis, first, past, by):
    """A part's fine pixels with the rows (or columns) from `first` up to `past` repeated, `by` more of them, or taken out."""
    if by > 0:
        band = np.take(pixels, range(first, past), axis)
        more = np.take(band, np.arange(by) % (past - first), axis)
        return np.concatenate([np.take(pixels, range(past), axis), more, np.take(pixels, range(past, pixels.shape[axis]), axis)], axis)
    return np.delete(pixels, range(past + max(by, first - past), past), axis)


def draw(rig, pose, look=None):
    """One frame: the color of each pixel, and which part it's from. With a look, its parts are cut from that picture instead."""
    where = places(rig, pose)
    W, H = rig.frame
    ys, xs = np.mgrid[0:H * FINE, 0:W * FINE]
    xs, ys = xs + 0.5, ys + 0.5
    color, owner = np.full(xs.shape, EMPTY), np.full(xs.shape, EMPTY)
    for i, part in reversed(list(enumerate(rig.looks[look] if look else rig.parts))):
        if part.name in pose.hide:
            continue
        pixels = part.looks[pose.show[part.name]] if part.name in pose.show else part.pixels
        if part.closed and pose.blink:  # in the color the picture has at that point
            pixels = np.where(pixels != EMPTY, rig.color_at(part.closed), EMPTY)
        bone = rig.bones and rig.bones.get(part.follows)
        if bone and bone.stretches and (by := round(pose.bones.get(part.follows, [0, 0, 0, 0])[3])):
            axis, first, past = bone.stretches
            pixels = stretched(pixels, axis, first * FINE, past * FINE, by * FINE)
        pivot, to, turn = where[part.follows]
        to = to + rig.place
        if part.hang:
            turn = -rig.facing * pose.sway
        if abs(turn) < 1:  # not turned, so on whole pixels, where it's exactly as it was drawn
            turn, to = 0, pivot + np.round(to - pivot)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        dx, dy = xs - to[0] * FINE, ys - to[1] * FINE
        sx = np.floor(dx * c + dy * s + pivot[0] * FINE).astype(int)
        sy = np.floor(-dx * s + dy * c + pivot[1] * FINE).astype(int)
        h, w = pixels.shape
        ok = (sx >= 0) & (sy >= 0) & (sx < w) & (sy < h)
        got = np.where(ok, pixels[sy.clip(0, h - 1), sx.clip(0, w - 1)], EMPTY)
        color, owner = np.where(got != EMPTY, got, color), np.where(got != EMPTY, i, owner)
    color = most(color, len(rig.palette))
    return color, np.where(color == EMPTY, EMPTY, most(owner, len(rig.parts)))


def spots(rig, pose):
    """Where each of its spots is in the frame, and how far it's turned."""
    where = places(rig, pose)
    out = {}
    for name, (on, at) in rig.spots.items():
        pivot, to, turn = where[on]
        x, y = to + turned(at - pivot, turn) + rig.place
        out[name] = [round(float(x), 1), round(float(y), 1), round(float(turn), 1)]
    return out


def picture(rig, color):
    solid = color != EMPTY
    return Image.fromarray(np.dstack([rig.palette[color] * solid[..., None], solid * 255]).astype("uint8"), "RGBA")


# ---------------------------------------------------------------- checks

def pieces(a):
    return ndimage.label(a != EMPTY, AROUND)[1]


def check(rig, motion, frames, poses, loop=True):
    notes = []
    colors = [c for c, _ in frames]
    owners = [o for _, o in frames]
    for i, c in enumerate(colors):
        edge = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
        if (edge != EMPTY).any():
            notes.append(f"frame {i + 1} touches the edge, so it may be cut off. `frame` and `place` give it more room")
    changes = [(colors[i - 1] != c).sum() for i, c in enumerate(colors)]
    same = [i + 1 for i, n in enumerate(changes) if n == 0 and i]
    if same:
        notes.append(f"frames {same} are the same as the one before")
    if loop and len(changes) > 2 and changes[0] > 2 * max(1, np.median(changes[1:])):
        notes.append("it jumps as it starts over")
    still = draw(rig, Pose())[1]
    for i, part in enumerate(rig.parts):
        usual = max(1, (still == i).sum())
        gone = [n + 1 for n, o in enumerate(owners) if (o == i).sum() < usual * 0.25 and part.name not in poses[n].hide]
        if len(gone) > len(frames) / 2:  # a leg is hidden for a moment as it passes the other
            notes.append(f"{part.name} is mostly hidden in frames {gone}")
    for n, o in enumerate(owners):
        if pieces(o) > pieces(still):
            notes.append(f"something has come apart in frame {n + 1}")
    if motion == "walk":
        planted = [poses[i].foot["near"][0] - poses[i + 1].foot["near"][0] for i in range(len(poses) // 2)]
        notes.append(f"moves {np.mean(planted):.1f} px a frame: your code has to move it as fast, or its feet slide")
    return notes


# ---------------------------------------------------------------- commands

def grown(img, k, back=(70, 74, 96)):
    out = Image.new("RGB", (img.width * k, img.height * k), back)
    big = img.resize(out.size, Image.NEAREST)
    out.paste(big, (0, 0), big)
    return out


def show_rig(rig, out, args):
    """The picture as it was cut, to see that every part and joint is where it should be."""
    k = max(4, min(16, 900 // rig.w))
    still = Image.new("RGBA", (rig.w, rig.h))
    still.paste(picture(rig, draw(rig, Pose())[0]), tuple(-int(v) for v in rig.place))
    base = grown(still, k)
    tint = np.array([[230, 60, 60], [60, 200, 90], [70, 120, 255], [240, 200, 40], [200, 80, 220], [40, 210, 210],
                     [255, 140, 40], [150, 255, 120], [255, 130, 180], [150, 150, 255]])
    size = (rig.w * k, rig.h * k)
    owner = np.asarray(Image.fromarray(rig.owner.astype("int32")).resize(size, Image.NEAREST))
    shown = np.asarray(base).astype(float)
    shown = np.where((owner != EMPTY)[..., None], shown * 0.45 + tint[owner % len(tint)] * 0.55, shown)
    cut = Image.fromarray(shown.astype("uint8"))
    d = ImageDraw.Draw(cut)
    for name, (x, y) in [*rig.points().items(), *((n, at) for n, (_, at) in rig.spots.items())]:
        d.ellipse([x * k - 4, y * k - 4, x * k + 4, y * k + 4], fill="white", outline="black")
        d.text((x * k + 6, y * k - 6), name, fill="white", stroke_width=2, stroke_fill="black")
    both = Image.new("RGB", (size[0] * 2 + 8, size[1]), "white")
    both.paste(base, (0, 0))
    both.paste(cut, (size[0] + 8, 0))
    p = (HOME / "previews" if draft_folder_of(rig.path.resolve()) and not args.out else out) / f"{rig.name}-rig.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    both.save(p)
    print(p)
    if rig.unit == 1:
        x, y = (int(v) for v in rig.place)
        here = draw(rig, Pose())[0][y:y + rig.h, x:x + rig.w]
        off = int((here != rig.image).sum()) if here.shape == rig.image.shape else int((rig.image != EMPTY).sum())
        print("standing still, it's the same as the picture" if not off else f"standing still, {off} pixels differ from the picture")
    if rig.left_out:
        print(f"{rig.left_out} pixels of the picture are in no part, so they're left out")


def movements(rig):
    """Each movement's frames: its poses with their ms, and whether it goes on and on."""
    for motion, options in rig.motions.items():
        options = options or {}
        if rig.bones:
            yield motion, *keyed(rig, motion, options)
            continue
        kind = options.get("kind", motion)
        if kind not in MOTIONS:
            sys.exit(f"There's no movement called {kind}. There are {', '.join(MOTIONS)}, and a rig with bones has its own, written as keys.")
        count, ms = options.get("frames", 8), options.get("ms", {"walk": 90, "idle": 160}.get(kind, 100))
        settings = {k: v for k, v in options.items() if k not in ("kind", "frames", "ms")}
        yield motion, [(MOTIONS[kind](rig, i / count, **settings), ms) for i in range(count)], True


def previews(rig, stem, pictures, times, scale):
    """It moving, larger, and every frame on one page with all of them faintly over each other."""
    big = [grown(p, scale) for p in pictures]
    big[0].save(f"{stem}-moving.webp", save_all=True, append_images=big[1:], duration=times, loop=0, lossless=True)
    ghosts = Image.new("RGBA", pictures[0].size, (0, 0, 0, 0))
    for p in pictures:
        faint = p.copy()
        faint.putalpha(p.getchannel("A").point(lambda v: v // 4))
        ghosts.alpha_composite(faint)
    w, h = big[0].size
    row = Image.new("RGB", (4 * (w + 4), math.ceil((len(big) + 1) / 4) * (h + 4)), "white")
    for i, p in enumerate([*big, grown(ghosts, scale)]):
        row.paste(p, (i % 4 * (p.width + 4), i // 4 * (p.height + 4)))
    row.save(f"{stem}-frames.png")
    return f"{stem}-frames.png"


# docqet:implements capability:move-parts-of-picture
def make(rig, out, args):
    """Each movement, and each look over it. Among an object's drafts, they're drafts of its, drawn by the rig."""
    from ..game import drawn

    drafted = draft_folder_of(rig.path.resolve()) and not args.out
    if drafted:
        for file in rig.files:
            if (rig.folder / str(file)).resolve().parent != rig.folder.resolve():
                sys.exit(f"{file} isn't beside the rig, among the drafts. Copy it there, so it's kept with what the rig draws.")
        drawn.NOW = drawn.Run(drawn.repo(), rig.path, [], read=[Path(str(f)).name for f in rig.files])
        out = HOME / "previews"
        out.mkdir(parents=True, exist_ok=True)
    for motion, frames, loop in movements(rig):
        poses, times = [p for p, _ in frames], [ms for _, ms in frames]
        drawings = [draw(rig, p) for p in poses]
        pictures = [picture(rig, c) for c, _ in drawings]
        layers = {look: [changed(pictures[i], picture(rig, draw(rig, p, look)[0])) for i, p in enumerate(poses)] for look in rig.looks}
        where = {name: [spots(rig, p)[name] for p in poses] for name in rig.spots}
        stem = out / f"{rig.name}-{motion}"
        look_at = previews(rig, stem, pictures, times, args.scale)
        if drafted:
            drawn.make(motion, pictures, ms=times, loop=loop, spots=where or None)
            for look, frames_of in layers.items():
                drawn.make(f"{motion}-{look}", frames_of, ms=times, loop=loop, over=motion)
            print(f"{motion}: {len(pictures)} frames of {rig.frame[0]}x{rig.frame[1]}, look at: {look_at}")
        else:
            for name, made in [(stem, pictures), *((out / f"{rig.name}-{motion}-{look}", f) for look, f in layers.items())]:
                sheet = Image.new("RGBA", (rig.frame[0] * len(made), rig.frame[1]))
                for i, p in enumerate(made):
                    sheet.paste(p, (i * rig.frame[0], 0))
                sheet.save(f"{name}.webp", lossless=True, method=6)
            say = f"{times[0]} ms each" if len(set(times)) == 1 else f"{sum(times)} ms in all"
            print(f"{stem}.webp", f"{len(pictures)} frames of {rig.frame[0]}x{rig.frame[1]}, {say}")
        for note in check(rig, motion if not rig.bones else None, drawings, poses, loop):
            print("  -", note)
    if drafted:
        made, kept = drawn.write(drawn.NOW)
        for path, facts in made:
            print(path.relative_to(drawn.NOW.root), facts)
        if kept:
            print(f"the same as what's published, so not a draft: {', '.join(kept)}")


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


def cut_off(args):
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
        inside = inside_of(name, part, w, h) & solid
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
    refuse_taken([out / f"{stem}-{name}.png" for name in (*names, "rest")], args.replace)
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
        remember([out / f"{stem}-{name}.png"])
        log_made(out / f"{stem}-{name}.png", {"kind": "cut", "from": [str(args.rig.parent / spec["image"])]})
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


def run(args):
    if args.cmd == "cut":
        return cut_off(args)
    out = args.out or Path(args.rig).parent
    out.mkdir(parents=True, exist_ok=True)
    {"rig": show_rig, "make": make}[args.cmd](Rig(args.rig), out, args)
