"""When a sound is heard: a file can start with a moment of nothing, and be at its loudest later still. It says nothing of what a sound should go with."""
from functools import lru_cache

import numpy as np

from .samples import read

PART = 0.005  # seconds that each part of it is measured over
STARTS, ENDS = -30, -40  # dB under its loudest part that it can first, and still, be heard at


# docqet:implements capability:check-sound-timing
def heard(sound, rate):
    """When it starts to be heard, when it's loudest and when it's over, in ms. None for silence."""
    long = max(1, round(PART * rate))
    power = np.pad((sound ** 2).mean(1), (0, -len(sound) % long)).reshape(-1, long).mean(1)
    if power.max() < 1e-10:
        return None
    level = 10 * np.log10(np.maximum(power / power.max(), 1e-12))
    first, last = np.flatnonzero(level > STARTS)[0], np.flatnonzero(level > ENDS)[-1] + 1
    return {name: round(float(part) * long / rate * 1000) for name, part in (("starts", first), ("loudest", level.argmax()), ("ends", last))}


@lru_cache(1024)
def _heard_in(path, _stamp):
    return heard(*read(path))


def heard_in(path):
    """The same of a file."""
    return _heard_in(path, path.stat().st_mtime_ns)


def said(found):
    return f"heard from {found['starts']} to {found['ends']} ms, loudest at {found['loudest']}" if found else "silent"
