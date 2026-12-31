"""A layer: another sound put on a sound, such as beeps between a droid's words, a hum under all of it, or a chirp before a call on a radio.

It's a filter, so it goes where it's put among the others, and a voice can have it too. What it puts there is a sound that's published, so that git
has it, or a tone that's made here. What's made with one keeps the sha1 of each file it layered, to tell when that was published again since. With
several sounds to choose from, each place has one of them, by the line's words and seed, so that lines differ and each comes out the same again.
"""
import zlib

import numpy as np
from scipy import signal

from ..shared.files import NAME, digest, published_in, repo
from .audio import SOUNDS
from .heard import heard

PLACES = ("under", "before", "after", "start", "end", "pauses", "at")  # the first is the default
WAVES = ("sine", "square", "saw", "triangle")
SETTINGS = {"mix": (0.5, 0.0, 1.0), "gap": (200.0, 0.0, 5000.0), "fade": (10.0, 0.0, 2000.0), "duck": (0.0, 0.0, 1.0)}
TONE = {"hz": (1000.0, 20.0, 20000.0), "to": (0.0, 0.0, 20000.0), "ms": (100.0, 5.0, 5000.0)}
PART = 0.005  # seconds that it's measured over, to find its pauses
QUIET = -40  # dB under its loudest that a pause is, as `heard` has it
EDGE = 0.005  # seconds that a tone fades in and out over


# ---------------------------------------------------------------- what it's told

def settled(given, number):
    """A layer with all of its settings. `number` checks one as it does every filter's. ValueError for what it doesn't have."""
    sound = given.get("sound")
    names = sound if isinstance(sound, list) else sound.split(",") if isinstance(sound, str) and sound else []
    tone = names == ["tone"]
    if not names or not tone and not all(isinstance(n, str) and NAME.fullmatch(n) for n in names):
        raise ValueError("a layer is `tone`, or a sound that's published, as <object>/<asset>, or several of them, such as drone/beep,drone/beep-2")
    has, words = {**SETTINGS, **(TONE if tone else {})}, {"place": PLACES, **({"wave": WAVES} if tone else {})}
    if wrong := sorted(set(given) - {"sound", "at", *has, *words, *(() if tone else ("sha1",))}):
        raise ValueError(f"a layer of {'a tone' if tone else 'a sound'} has no {', '.join(wrong)}")
    out = {"sound": "tone" if tone else names}
    for key, choices in words.items():
        if (value := given.get(key, choices[0])) not in choices:
            raise ValueError(f"a layer's {key} is one of {', '.join(choices)}")
        out[key] = value
    out |= {key: number("layer", key, spec, given) for key, spec in has.items()}
    if out["place"] == "at":
        out["at"] = moments(given.get("at"))
    elif "at" in given:
        raise ValueError("at= goes with place=at")
    if "sha1" in given:
        if not isinstance(given["sha1"], dict) or set(given["sha1"]) != set(names) or not all(isinstance(v, str) for v in given["sha1"].values()):
            raise ValueError("a layer's sha1 is that of each of its sounds")
        out["sha1"] = given["sha1"]
    return out


def moments(at):
    """The ms that place=at puts it at, such as 500,1200."""
    try:
        times = [float(t) for t in (at if isinstance(at, list) else str(at).split(",") if at is not None else [])]
    except (TypeError, ValueError):
        times = []
    if not times or not all(0 <= t <= 600_000 for t in times):
        raise ValueError("place=at goes with at=, the ms after the start that it's at, such as at=500,1200")
    return times


# ---------------------------------------------------------------- the sounds it layers

def where(name):
    """The file of a published sound, or None."""
    return next((p for s in SOUNDS if (p := published_in(repo()) / f"{name}{s}").is_file()), None)


def layered(chain):
    """Every published sound that it layers."""
    return [n for step in chain for name, s in step.items() if name == "layer" and s["sound"] != "tone" for n in s["sound"]]


def resolved(chain):
    """With the sha1 of each sound that it layers, as it's published now. ValueError for one that isn't."""
    if missing := [n for n in layered(chain) if not where(n)]:
        raise ValueError(f"{', '.join(missing)} isn't published, and git wouldn't have it. Publish it first, or layer a tone")
    return [{name: {**s, "sha1": {n: digest(where(n)) for n in s["sound"]}} if name == "layer" and s["sound"] != "tone" else s}
            for step in chain for name, s in step.items()]


def without_files(chain):
    """As it's told, without what it found of the files."""
    return [{name: {k: v for k, v in s.items() if k != "sha1"}} for step in chain for name, s in step.items()]


def changed(chain):
    """The sounds that it layered that are published differently now, or not at all."""
    return [n for step in chain for name, s in step.items() if name == "layer" and s["sound"] != "tone"
            for n in s["sound"] if (p := where(n)) is None or digest(p) != s.get("sha1", {}).get(n)]


def loaded(name, rate, channels):
    from .samples import read
    sound, was = read(where(name))
    if was != rate:
        g = np.gcd(rate, was)
        sound = signal.resample_poly(sound, rate // g, was // g, axis=0)
    return fitted(sound, channels)


def fitted(sound, channels):
    if sound.shape[1] == channels:
        return sound
    return np.repeat(sound.mean(1, keepdims=True), channels, axis=1)


def trimmed(sound, rate):
    """Only what's heard of it: a model's sound often starts with a moment of nothing, and has more after it."""
    found = heard(sound, rate)
    return sound[round(found["starts"] * rate / 1000):round(found["ends"] * rate / 1000)] if found else sound


def toned(rate, channels, wave, hz, to, ms):
    """A beep, or from one pitch to another: a chirp, a whir."""
    n = max(2, round(ms * rate / 1000))
    phase = 2 * np.pi * np.cumsum(np.linspace(hz, to or hz, n)) / rate
    shape = {"sine": np.sin, "square": lambda p: np.where(np.sin(p) >= 0, 1.0, -1.0), "saw": signal.sawtooth,
             "triangle": lambda p: signal.sawtooth(p, 0.5)}[wave](phase)
    return faded(np.repeat(shape[:, None] * 0.5, channels, axis=1), round(EDGE * rate))


def faded(sound, samples):
    samples = min(samples, len(sound) // 2)
    if samples:
        sound = sound.copy()
        ramp = np.linspace(0, 1, samples)[:, None]
        sound[:samples] *= ramp
        sound[-samples:] *= ramp[::-1]
    return sound


def looped(sound, n, fade):
    """Over and over for n samples, each time fading into the next."""
    fade = min(fade, len(sound) // 2)
    piece, out = faded(sound, fade), np.zeros((n, sound.shape[1]))
    for at in range(0, n, max(1, len(sound) - fade)):
        out[at:at + len(sound)] += piece[:n - at]
    return faded(out, fade)


# ---------------------------------------------------------------- where it goes

def pauses(x, rate, shortest):
    """Where nobody speaks, between the first word and the last, for at least `shortest` samples: each one's start and end."""
    long = max(1, round(PART * rate))
    power = np.pad((x ** 2).mean(1), (0, -len(x) % long)).reshape(-1, long).mean(1)
    if power.max() < 1e-10:
        return []
    quiet = 10 * np.log10(np.maximum(power / power.max(), 1e-12)) < QUIET
    loud = np.flatnonzero(~quiet)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet[loud[0]:loud[-1]].astype(int), [0]])))
    return [(int(a + loud[0]) * long, int(b + loud[0]) * long) for a, b in zip(edges[::2], edges[1::2]) if (b - a) * long >= shortest]


def envelope(x, rate):
    """How loud it is at each moment, from 0 to 1, without the shape of each wave."""
    smooth = signal.sosfiltfilt(signal.butter(2, 10, "lowpass", fs=rate, output="sos"), np.abs(x).mean(1))
    return np.clip(smooth / max(smooth.max(), 1e-12), 0, 1)


def as_loud(sound, x, rate, mix):
    """Scaled to be `mix` as loud as x: its loudest moment beside all of x."""
    from . import level
    to, own = level.loudness(x, rate, False), level.loudness(sound, rate, True)
    if to is None or own is None:
        return sound * mix * (np.abs(x).max() / max(np.abs(sound).max(), 1e-12))
    return sound * 10 ** ((to + 20 * np.log10(mix) - own) / 20)


# docqet:implements capability:layer-sound
def layer(x, rate, key, sound, place, mix, gap, fade, duck, at=None, sha1=None, wave=None, hz=None, to=None, ms=None):
    """x with the layer on it, where it's put. `key` chooses which of several sounds is at each place, the same each time."""
    if not mix:
        return x
    channels = x.shape[1]
    sounds = [toned(rate, channels, wave, hz, to, ms)] if sound == "tone" else [trimmed(loaded(n, rate, channels), rate) for n in sound]
    sounds = [as_loud(s, x, rate, mix) for s in sounds]

    def pick(k):
        return sounds[zlib.crc32(f"{key}:{k}".encode()) % len(sounds)]

    n, gap, fade, said = len(x), round(gap * rate / 1000), round(fade * rate / 1000), heard(x, rate)
    starts, ends = (round(said[k] * rate / 1000) for k in ("starts", "ends")) if said else (0, n)
    offset, pieces = 0, []
    if place == "under":
        pieces = [(0, looped(pick(0), n, fade))]
    elif place == "before":
        first = pick(0)
        offset = len(first) + gap
        pieces = [(-offset, faded(first, fade))]
    elif place == "after":
        pieces = [(n + gap, faded(pick(0), fade))]
    elif place in ("start", "end"):
        pieces = [(starts if place == "start" else ends, faded(pick(0), fade))]
    elif place == "at":
        pieces = [(round(t * rate / 1000), faded(pick(k), fade)) for k, t in enumerate(at)]
    else:  # pauses: in the middle of each
        pieces = [((a + b) // 2 - len(pick(k)) // 2, faded(pick(k), fade)) for k, (a, b) in enumerate(pauses(x, rate, gap))]
    pieces = [(max(0, offset + at), s) for at, s in pieces]  # where each starts in what comes out
    total = max(offset + n, *(at + len(s) for at, s in pieces)) if pieces else offset + n
    out, track = np.zeros((total, channels)), np.zeros((total, channels))
    out[offset:offset + n] += x
    for at, s in pieces:
        track[at:at + len(s)] += s
    if duck:
        down = np.zeros(total)
        down[offset:offset + n] = envelope(x, rate)
        track *= (1 - duck * down)[:, None]
    return out + track
