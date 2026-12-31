"""Joins a sound's end to its start, where two moments of it sound alike."""
import sys

import numpy as np
from scipy import signal

from ..shared.files import free_name, generated_entry, log_made
from .audio import SOUNDS, folder_for
from .like import how_made
from .samples import read, write

HOP = 1024  # samples from one look at the sound to the next, about 20 ms
AROUND = 2.0  # seconds before and after the two moments that have to sound alike
EDGE = 5.0  # seconds of each side of the join to listen to
SILENCE = 20  # dB apart that it counts as
APART = 1.0  # seconds between two places to choose from


def loudness(mono, rate):
    """How loud each of 48 bands is at each moment, in dB: what the ear compares, near enough."""
    freq, _, z = signal.stft(mono, rate, nperseg=4 * HOP, noverlap=3 * HOP, boundary=None, padded=False)
    power = np.abs(z) ** 2
    edges = np.geomspace(50, min(14000, rate / 2), 49)
    bands = np.array([power[(freq >= lo) & (freq < max(hi, lo + rate / HOP / 4))].sum(0) for lo, hi in zip(edges, edges[1:])])
    db, level = 10 * np.log10(bands + 1e-12), 10 * np.log10(bands.sum(0) + 1e-12)
    return np.maximum(db, db.max() - 60).T.astype("float32"), level < np.percentile(level, 75) - 30


def places(bands, silent, shortest, around, lead):
    """Pairs of moments, best first: (how many dB apart they sound, the first, the second), in hops."""
    n, found = len(bands), []
    for lag in range(shortest, n - 2 * around):
        # Two silences are alike too, but the music would stop there.
        apart = np.where(silent[lag:] | silent[:-lag], SILENCE, np.abs(bands[lag:] - bands[:-lag]).mean(1))
        total = np.concatenate([[0], np.cumsum(apart, dtype=float)])
        near = (total[2 * around:] - total[:-2 * around]) / (2 * around)  # near[i] is centered on i + around
        near = near[max(0, lead - around):]
        if len(near):
            i = int(near.argmin())
            found.append((float(near[i]), i + max(lead, around), lag))
    if not found:
        return []
    longest = max(lag for _, _, lag in found)
    # A longer loop is worth a little: its repeats are noticed later.
    found.sort(key=lambda f: f[0] + 1.0 * (1 - f[2] / longest))
    return [(d, i, i + lag) for d, i, lag in found]


def aligned(mono, rate, first, second):
    """The second moment, moved by some milliseconds so that the beats fall together, and then the waves."""
    def shift(a, b, reach):
        """Where `a` fits best in `b`, which is `reach` longer on both sides."""
        a, b = a - a.mean(), b - b.mean()
        scores = signal.correlate(b, a, "valid")
        energy = np.sqrt(np.maximum(signal.correlate(b * b, np.ones_like(a), "valid"), 1e-9) * max((a * a).sum(), 1e-9))
        return int((scores / energy).argmax()) - reach

    ms = rate // 1000
    hits = np.abs(np.diff(mono, prepend=mono[:1]))
    beats = np.sqrt(hits[:len(hits) // ms * ms].reshape(-1, ms).mean(1))
    a, b, w, r = first // ms, second // ms, int(AROUND * 500), 3 * HOP // ms
    w = min(w, a, len(beats) - b - r, b - r)
    second += shift(beats[a - w:a + w], beats[b - w - r:b + w + r], r) * ms
    w, r = min(rate // 2, first, len(mono) - second - 3 * ms), 3 * ms
    return second + shift(mono[first - w:first + w].astype(float), mono[second - w - r:second + w + r].astype(float), r)


def joined(sound, first, second, fade):
    """What's between the two, its last `fade` samples fading into those before the first."""
    out = sound[first:second].astype(float)
    if fade:
        end, lead = out[-fade:], sound[first - fade:first].astype(float)
        power = (end**2).mean() * (lead**2).mean()
        alike = float(np.clip((end * lead).mean() / np.sqrt(power), 0, 1)) if power else 0
        t = np.linspace(0, 1, fade, endpoint=False)[:, None]
        # Two sounds that are alike add up to more than two that aren't, so this keeps it equally loud all the way.
        out[-fade:] = (end * (1 - t) + lead * t) / np.sqrt((1 - t)**2 + t**2 + 2 * alike * t * (1 - t))
    return out


# docqet:implements capability:loop-sound rule:sound-edits-make-another-version
def make_loop(a):
    if not a.input.is_file() or a.input.suffix.lower() not in SOUNDS:
        sys.exit(f"{a.input} isn't a sound here.")
    if a.output and (a.output.exists() or a.output.suffix.lower() not in (".mp3", ".opus", ".flac")):
        sys.exit("-o is an .mp3, .opus or .flac file that isn't there yet. This never writes over a file.")
    made = generated_entry(a.input) or how_made(a.input.resolve())
    fade = a.fade if a.fade is not None else 1.5 if made.get("kind") == "sfx" else 0.25

    sound, rate = read(a.input)
    mono = sound.mean(1)
    bands, silent = loudness(mono, rate)
    heard = len(silent) - int((~silent[::-1]).argmax())  # a piece often stops before its file does
    bands, silent, seconds = bands[:heard], silent[:heard], heard * HOP / rate
    around = round(min(AROUND, seconds / 10) * rate / HOP)
    shortest = round((a.min or seconds / 2) * rate / HOP)
    found = []
    for d, i, j in places(bands, silent, shortest, around, int(np.ceil(fade * rate / HOP)) + 1):
        if all(abs(j - i - (y - x)) * HOP > APART * rate for _, x, y in found):
            found.append((d, i, j))
        if len(found) == a.pick:
            break
    if len(found) < a.pick:
        sys.exit(f"There are only {len(found)} places to join it. A longer piece, or a smaller --min, has more.")
    apart, first, second = found[-1]
    first, second = (x * HOP + 2 * HOP for x in (first, second))  # the middle of what each look covers
    second = aligned(mono, rate, first, second)
    loop = joined(sound, first, second, round(fade * rate))

    suffix = f".{a.format}" if a.format else a.input.suffix.lower() if a.input.suffix.lower() in (".mp3", ".opus", ".flac") else ".mp3"
    out = a.output or free_name(folder_for(a.input), f"{a.input.stem}-loop", suffix)
    join = free_name(out.parent, f"{out.stem}-join", ".mp3")
    write(out, loop, rate)
    edge = min(round(EDGE * rate), len(loop) // 2)
    write(join, np.concatenate([loop[-edge:], loop[:edge]]), rate)

    entry = {"kind": made.get("kind", "sound"), "what": made.get("what") or a.input.stem}
    log_made(out, {**entry, "from": [str(a.input)], "seconds": round(len(loop) / rate, 3),
                   "loop": {"first": round(first / rate, 4), "second": round(second / rate, 4), "fade": fade}})
    log_made(join, {**entry, "from": [str(out)], "join": True})
    bars = f", {len(loop) / rate * made['bpm'] / 240:.2f} bars at {made['bpm']} bpm" if made.get("bpm") else ""
    print(out, f"{len(loop) / rate:.3f}s{bars}, from {first / rate:.2f}s to {second / rate:.2f}s of {a.input.name}")
    print(join, f"its end and then its start: the join is {edge / rate:.0f}s in")
    i, j = np.random.default_rng(0).integers(around, heard - around, (2, 200))
    usual = np.median([np.abs(bands[x - around:x + around] - bands[y - around:y + around]).mean() for x, y in zip(i, j)])
    print(f"join: its two sides are {apart:.1f} dB apart. Any two places are {usual:.1f}")
