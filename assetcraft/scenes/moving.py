"""Where a track's picture is at a moment, with all that sways, turns and scrolls. player.ts does the same on the canvas."""
import math
from itertools import product, zip_longest

from .script import EASES

PHASES = {1: 64, 2: 16}  # moments in a sway that are looked at, to see how far it goes, and in each of two at once


def half_up(value):
    """The nearest whole pixel, as the page rounds too."""
    return math.floor(value + .5)


def value_at(parts, t):
    """What goes from one value to another, or from one place to another: each part has when it starts, for how long, from where to where, and its ease."""
    at, ms, *values, ease = next((p for p in reversed(parts) if p[0] <= t), parts[0])
    f = min(1, max(0, (t - at) / ms)) if ms else 1
    f = EASES[ease][0](f) if ease else f
    half = len(values) // 2
    return [a + (b - a) * f for a, b in zip(values[:half], values[half:])]


def point_at(points, t):
    return next((p[1:] for p in reversed(points) if p[0] <= t), points[0][1:])


def turned(x, y, degrees, around):
    """A place after it's turned to the right around another."""
    if not degrees:
        return x, y
    sin, cos = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
    dx, dy = x - around[0], y - around[1]
    return around[0] + dx * cos - dy * sin, around[1] + dx * sin + dy * cos


def moved_by(move, t, phase=None):
    """How far one of a track's `moves` has it at this moment, and how many degrees it's turned. With a `phase`, that's how far along its sway is."""
    x, y = map(half_up, value_at(move["view"], t)) if "view" in move else (0, 0)
    turn = value_at(move["turns"], t)[0] if "turns" in move else 0
    if s := move.get("sway"):
        out = math.sin(2 * math.pi * ((t - s["after"]) / s["ms"] if phase is None else phase))
        x, y, turn = x + half_up(s["by"][0] * out), y + half_up(s["by"][1] * out), turn + s["turn"] * out
    return x, y, turn


def place_at(track, t, phases=()):
    """Where its left top corner is, and how many degrees all of it is turned around that. `phases` are for its `moves`, as in `moved_by`."""
    around = t % track["round"] if track.get("round") else t
    (x, y), degrees = point_at(track["points"], around), 0
    for move, phase in zip_longest(track.get("moves", []), phases):
        dx, dy, turn = moved_by(move, t, phase)
        if turn:
            x, y = turned(x, y, turn, point_at(move["around"], around))
        x, y, degrees = x + dx, y + dy, degrees + turn
    return x, y, degrees


def corners(track, x, y, degrees):
    """The left, top, right and bottom of its picture there."""
    places = [turned(x + dx, y + dy, degrees, (x, y)) for dx in (0, track["w"]) for dy in (0, track["h"])]
    xs, ys = zip(*places)
    return min(xs), min(ys), max(xs), max(ys)


def reach(track):
    """The left, top, right and bottom of all that it ever takes, wherever its sways are by then."""
    moves = track.get("moves", [])
    count = PHASES[max(1, sum("sway" in m for m in moves))]
    phases = list(product(*([n / count for n in range(count)] if "sway" in m else [0] for m in moves)))
    boxes = {corners(track, *place_at(track, t, those)) for t in {p[0] for p in track["points"]} for those in phases}
    lefts, tops, rights, bottoms = zip(*boxes)
    return math.floor(min(lefts)), math.floor(min(tops)), math.ceil(max(rights)), math.ceil(max(bottoms))


def places_of(track, t):
    """The same as `place_at`, once for each time that it's there in the picture."""
    x, y, degrees = place_at(track, t)
    if "repeats" not in track:
        return [(x, y, degrees)]
    every, wide = track["repeats"]
    left, _, right, _ = corners(track, x, y, degrees)
    return [(x + n * every, y, degrees) for n in range(math.floor(-right / every) + 1, math.ceil((wide - left) / every))]
