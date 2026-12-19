"""Which of Wan's frames are kept, and how long each is shown. A plan is a list of [frame, ticks]."""
import re
import sys

import numpy as np

from .takes import TICK


def changed(a, b):
    """How many pixels differ."""
    return int((np.abs(a.astype(int) - b).sum(-1) > 60).sum())


def spread(track, start, end, count):
    """This many frames from start to end, both included, with about as much movement between each two."""
    if count <= 1 or end <= start:
        return [end]
    goals = np.linspace(track[start], track[end], count)
    return sorted({start, end, *(start + int(np.abs(track[start:end + 1] - g).argmin()) for g in goals)})


def time_attack(frames, count):
    """Long holds on the wind-up and the hit, with one drawing between them at most."""
    step = np.array([changed(a, b) for a, b in zip(frames, frames[1:])], float)
    track = np.r_[0, step.cumsum()]
    n = len(frames)
    rest = np.array([changed(frames[0], f) for f in frames], float)
    # The blow is the fastest three frames in the part where it's far from standing still.
    burst = np.convolve(step, np.ones(3), "valid") * (0.3 + rest[1:n - 2] / max(rest.max(), 1))
    blow = int(burst[2:max(3, n - 6)].argmax()) + 2
    calm = step.max() * 0.45
    up = blow
    while up > 2 and step[up - 1] > calm:
        up -= 1
    # The hit is the pose soon after it that's least like the wind-up.
    near = range(blow + 1, min(blow + 7, n - 3))
    hit = max(near, key=lambda i: changed(frames[up], frames[i]))
    before = spread(track, 0, up, max(2, round((count - 3) * 0.45)) + 1)
    after = spread(track, hit, n - 1, count - len(before) - 1)
    middle = (up + hit + 1) // 2
    plan = [[f, 2 if f == 0 else 3] for f in before]
    plan[-1][1] = 9
    if up < middle < hit:
        plan.append([middle, 2])
    plan += [[f, 3] for f in after]
    plan[len(plan) - len(after)][1] = 9
    plan[-1][1] = 4
    return plan


def time_loop(frames, count):
    """The stretch that closes on itself best, with its drawings evenly spread."""
    n = len(frames)
    step = [changed(a, b) for a, b in zip(frames, frames[1:])]
    _, a, b = min((changed(frames[a], frames[b]) / max(np.mean(step[a:b]), 1), a, b)
                  for a in range(min(3, n - 13), n - 12) for b in range(a + 12, n))
    return [[a + round(k * (b - a) / count), max(1, round(2 * (b - a) / count))] for k in range(count)]


def time_even(frames, count):
    track = np.r_[0, np.cumsum([changed(a, b) for a, b in zip(frames, frames[1:])])]
    picks = spread(track, 0, len(frames) - 1, count)
    gaps = [min(6, max(2, 2 * (b - a))) for a, b in zip(picks, picks[1:])]
    return [[f, t] for f, t in zip(picks, gaps + [4])]


def auto_plan(s, frames):
    return {"attack": time_attack, "loop": time_loop}.get(s["kind"], time_even)(frames, s["drawings"])


def parse_plan(text, count):
    plan = []
    for part in text.split(","):
        m = re.fullmatch(r"(\d+)(?::(\d+))?", part.strip())
        if not m or int(m[1]) >= count:
            sys.exit(f"--keep is FRAME:TICKS,..., such as 0:2,3:3,9:9, with frames from 0 to {count - 1}. A tick is {TICK} ms.")
        plan.append([int(m[1]), max(1, int(m[2] or 3))])
    return plan


def moment(plan, frame):
    """The tick at which the animation shows this one of Wan's frames, or the next one it keeps."""
    t = 0
    for f, ticks in plan:
        if f >= frame:
            return t
        t += ticks
    sys.exit(f"The animation is over before frame {frame}.")
