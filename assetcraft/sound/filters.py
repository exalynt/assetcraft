"""Filters, which change how a sound sounds: a robot's voice, a radio's, a cave's. A sound goes through each one in the order given.

Each has a `mix`, from 0 for none of it to 1 for all of it, and settings of its own, which `assetcraft filter --list` has. Whatever was made with
filters keeps each of them with all of its settings, so that it comes out the same again. So the math of a filter never changes once it's here:
a better one is a new setting, whose default sounds as it did, or a new filter.
"""
import shlex
import sys
from dataclasses import dataclass
from fractions import Fraction
from math import ceil, log

import numpy as np
from scipy import signal

from . import layers

QUIET = 1e-3  # of its peak, -60 dB: where what rings on after a sound is cut
LONGEST = 10.0  # seconds that it rings on at most
FADE = 0.01  # seconds of the fade where it's cut while it still rings


# ---------------------------------------------------------------- what the filters share

def times(n, rate):
    return np.arange(n) / rate


def peak(x):
    return float(np.abs(x).max()) if x.size else 0.0


def rms(x):
    return float(np.sqrt((x ** 2).mean())) if x.size else 0.0


def fed_back(y, delay, gain):
    """z[n] = y[n] + gain * z[n - delay], a block of `delay` samples at a time."""
    z = y.copy()
    for start in range(delay, len(z), delay):
        end = min(start + delay, len(z))
        z[start:end] += gain * z[start - delay:end - delay]
    return z


def ringing(delay, gain):
    """How many samples it takes something fed back by `gain` every `delay` samples to fade under QUIET."""
    return delay * ceil(log(QUIET) / log(gain)) if 0 < gain < 1 else delay


def padded(x, samples, rate):
    """With silence after it, for what rings on, but no more than LONGEST."""
    return np.pad(x, ((0, min(samples, round(LONGEST * rate))), (0, 0)))


def cut(z, n, rate):
    """Without what rang on after its first n samples once that's too quiet to hear. Where there wasn't room for all of it, it fades out."""
    loud = np.nonzero(np.abs(z).max(1) > QUIET * max(peak(z), 1e-12))[0]
    end = max(n, int(loud[-1]) + 1 if len(loud) else n)
    if end == len(z) and end > n:
        fade = min(end - n, round(FADE * rate))
        z = z.copy()
        z[end - fade:] *= np.linspace(1, 0, fade)[:, None]
    return z[:end]


def delayed(x, d):
    """Each sample from `d[n]` samples before, which can be between two of them."""
    at = np.arange(len(x)) - d
    i = np.floor(at).astype(int)
    f = (at - i)[:, None]

    def take(j):
        out, ok = np.zeros_like(x), (j >= 0) & (j < len(x))
        out[ok] = x[j[ok]]
        return out
    return take(i) * (1 - f) + take(i + 1) * f


def below_top(hz, rate):
    return min(hz, 0.49 * rate)


def mixed(dry, wet, mix):
    """The two together, the shorter one with silence after it. All of one is as long as it is."""
    if mix in (0, 1):
        return wet if mix else dry
    n = max(len(dry), len(wet))
    dry, wet = (np.pad(s, ((0, n - len(s)), (0, 0))) for s in (dry, wet))
    return (1 - mix) * dry + mix * wet


# ---------------------------------------------------------------- the filters

def lowpass(x, rate, hz):
    return signal.sosfilt(signal.butter(4, below_top(hz, rate), "lowpass", fs=rate, output="sos"), x, axis=0)


def highpass(x, rate, hz):
    return signal.sosfilt(signal.butter(4, below_top(hz, rate), "highpass", fs=rate, output="sos"), x, axis=0)


def eq(x, rate, hz, db, q):
    """More or less of what's around hz, by db: the peaking filter of Robert Bristow-Johnson's cookbook."""
    gain, w = 10 ** (db / 40), 2 * np.pi * below_top(hz, rate) / rate
    alpha = np.sin(w) / (2 * q)
    b = [1 + alpha * gain, -2 * np.cos(w), 1 - alpha * gain]
    a = [1 + alpha / gain, -2 * np.cos(w), 1 - alpha / gain]
    return signal.lfilter(b, a, x, axis=0)


def ring(x, rate, hz):
    return x * np.sin(2 * np.pi * hz * times(len(x), rate))[:, None]


def tremolo(x, rate, hz):
    return x * (0.5 + 0.5 * np.cos(2 * np.pi * hz * times(len(x), rate)))[:, None]


def vibrato(x, rate, hz, cents):
    """Its pitch up and down by as many cents, from a delay that grows and shrinks."""
    most = (2 ** (cents / 1200) - 1) / (2 * np.pi * hz) * rate
    return delayed(x, most * (1 - np.cos(2 * np.pi * hz * times(len(x), rate))))


def chorus(x, rate, voices, ms, depth, hz):
    """Several copies, each a little later and swaying at a speed of its own."""
    t, out = times(len(x), rate), np.zeros_like(x)
    for k in range(voices):
        sway = np.sin(2 * np.pi * hz * (1 + 0.3 * k / voices) * t + 2 * np.pi * k / voices)
        out += delayed(x, np.maximum(0, (ms + depth * sway) * rate / 1000))
    return out / voices


def flanger(x, rate, ms, hz):
    return delayed(x, ms / 2 * (1 - np.cos(2 * np.pi * hz * times(len(x), rate))) * rate / 1000)


def comb(x, rate, ms, feedback):
    """Itself again every few ms, each time quieter, which rings like metal."""
    delay = max(1, int(rate * ms / 1000))
    return cut(fed_back(padded(x, ringing(delay, feedback), rate), delay, feedback), len(x), rate)


def echo(x, rate, ms, feedback):
    return comb(x, rate, ms, feedback)


COMBS, PASSES = (1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617), (556, 441, 341, 225)  # Freeverb's, in samples at 44100 a second


def damped(y, delay, gain, damp):
    """One of Freeverb's combs, whose highs fade sooner than its lows."""
    buf, out, last = np.zeros_like(y), np.zeros_like(y), np.zeros(y.shape[1])
    for start in range(0, len(y), delay):
        end = min(start + delay, len(y))
        if start >= delay:
            out[start:end] = buf[start - delay:end - delay]
        softer, _ = signal.lfilter([1 - damp], [1, -damp], out[start:end], axis=0, zi=(damp * last)[None, :])
        last = softer[-1]
        buf[start:end] = y[start:end] + gain * softer
    return out


def reverb(x, rate, room, damp):
    """Freeverb, by Jezar at Dreampoint: eight combs side by side, then four all-pass filters one after the other."""
    gain, damp = 0.7 + 0.28 * room, 0.4 * damp
    delays = [round(c * rate / 44100) for c in COMBS]
    y = padded(x, ringing(max(delays), gain), rate) * 0.015
    out = sum(damped(y, d, gain, damp) for d in delays)
    for p in PASSES:
        d = round(p * rate / 44100)
        later = np.pad(fed_back(out, d, 0.5), ((d, 0), (0, 0)))[:len(out)]
        out = later - out
    return cut(3 * out, len(x), rate)


def drive(x, rate, db):
    top = peak(x)
    if not top:
        return x
    gain = 10 ** (db / 20)
    return np.tanh(gain * x / top) / np.tanh(gain) * top


def crush(x, rate, bits, hz):
    """Fewer steps between quiet and loud, and each sample held for as long as at hz a second."""
    top = peak(x)
    if not top:
        return x
    if hz < rate:
        x = x[np.floor(np.floor(np.arange(len(x)) * hz / rate) * rate / hz).astype(int)]
    steps = 2 ** (bits - 1)
    return np.round(x / top * steps) / steps * top


def static(x, rate):
    return np.random.default_rng(0).uniform(-1, 1, x.shape) * peak(x)


def speed(x, rate, by):
    by = Fraction(by).limit_denominator(64)
    return signal.resample_poly(x, by.denominator, by.numerator, axis=0)


def stretched(c, by, size):
    """One channel, longer by `by` at the same pitch: a phase vocoder."""
    hop, window = size // 4, signal.get_window("hann", size)
    c = np.pad(c, size)
    count = 1 + (len(c) - size) // hop
    frames = np.stack([np.fft.rfft(window * c[i * hop:i * hop + size]) for i in range(count)])
    turns = 2 * np.pi * hop * np.arange(size // 2 + 1) / size
    phase, at = np.angle(frames[0]), np.arange(0, count - 1, 1 / by)
    out = np.zeros(len(at) * hop + size)
    for k, t in enumerate(at):
        i, f = int(t), t - int(t)
        loud = (1 - f) * np.abs(frames[i]) + f * np.abs(frames[i + 1])
        out[k * hop:k * hop + size] += window * np.fft.irfft(loud * np.exp(1j * phase), size)
        step = np.angle(frames[i + 1]) - np.angle(frames[i]) - turns
        phase = phase + turns + step - 2 * np.pi * np.round(step / (2 * np.pi))
    out /= (window ** 2).sum() / hop
    start = round(size * by)
    return out[start:start + round((len(c) - 2 * size) * by)]


def pitch(x, rate, semitones):
    """Higher or lower by as many semitones, and as long as it was."""
    by, size = 2 ** (semitones / 12), 2 ** round(np.log2(rate * 0.046))
    return np.stack([signal.resample(stretched(c, by, size), len(c)) for c in x.T], axis=1)


def reverse(x, rate):
    return x[::-1]


def vocoder(x, rate, hz, bands):
    """A buzzing tone at hz that says what the sound says: how loud each band of it is, at each moment."""
    carrier = signal.sawtooth(2 * np.pi * hz * times(len(x), rate))
    follow = signal.butter(2, 50, "lowpass", fs=rate, output="sos")
    edges, out = np.geomspace(100, min(8000, 0.45 * rate), bands + 1), np.zeros_like(x)
    for low, high in zip(edges, edges[1:]):
        band = signal.butter(2, [low, high], "bandpass", fs=rate, output="sos")
        level = signal.sosfilt(follow, np.abs(signal.sosfilt(band, x, axis=0)), axis=0)
        out += signal.sosfilt(band, carrier)[:, None] * level
    return out * (rms(x) / rms(out) if rms(out) else 0)


@dataclass(frozen=True)
class Filter:
    does: object
    what: str
    settings: dict  # each one's default, lowest and highest. An int's is a whole number


def mix(default):
    return {"mix": (default, 0.0, 1.0)}


FILTERS = {
    "lowpass": Filter(lowpass, "only what's lower than hz: through a wall, under water, muffled", {"hz": (3400.0, 20.0, 20000.0), **mix(1.0)}),
    "highpass": Filter(highpass, "only what's higher than hz: thin, a small speaker. With a lowpass: a radio, a phone",
                       {"hz": (300.0, 20.0, 20000.0), **mix(1.0)}),
    "eq": Filter(eq, "more or less of what's around hz, by db: boomy, nasal, tinny", {"hz": (1000.0, 20.0, 20000.0), "db": (6.0, -24.0, 24.0),
                                                                                    "q": (1.0, 0.1, 10.0), **mix(1.0)}),
    "ring": Filter(ring, "times a tone at hz: a robot, a droid", {"hz": (55.0, 1.0, 5000.0), **mix(0.85)}),
    "tremolo": Filter(tremolo, "louder and quieter, hz times a second: a ghost, shivering, a signal that comes and goes",
                      {"hz": (6.0, 0.1, 50.0), **mix(0.5)}),
    "vibrato": Filter(vibrato, "higher and lower by cents, hz times a second: old tape, uneasy", {"hz": (5.0, 0.1, 20.0), "cents": (30.0, 1.0, 200.0),
                                                                                                 **mix(1.0)}),
    "chorus": Filter(chorus, "several copies, each a little later and swaying: an alien, a swarm, a choir",
                     {"voices": (3, 1, 8), "ms": (20.0, 5.0, 50.0), "depth": (3.0, 0.1, 10.0), "hz": (0.8, 0.05, 5.0), **mix(0.5)}),
    "flanger": Filter(flanger, "a sweep, from a copy up to ms later: a jet, a warp, a psychic voice", {"ms": (3.0, 0.5, 10.0), "hz": (0.25, 0.05, 5.0),
                                                                                                      **mix(0.5)}),
    "comb": Filter(comb, "itself again every ms, quieter each time by feedback: metal, inside a tin, a robot",
                   {"ms": (9.0, 1.0, 50.0), "feedback": (0.6, 0.0, 0.95), **mix(1.0)}),
    "echo": Filter(echo, "itself again every ms, quieter each time by feedback: a canyon, a loudspeaker",
                   {"ms": (300.0, 50.0, 2000.0), "feedback": (0.4, 0.0, 0.9), **mix(1.0)}),
    "reverb": Filter(reverb, "a room, from small at 0 to huge at 1, whose highs fade sooner by damp: a cave, a hall, a god",
                     {"room": (0.5, 0.0, 1.0), "damp": (0.5, 0.0, 1.0), **mix(0.3)}),
    "drive": Filter(drive, "louder by db, and rounded off at the top: a megaphone, a broken speaker", {"db": (12.0, 0.0, 40.0), **mix(1.0)}),
    "crush": Filter(crush, "fewer bits, and fewer samples a second: old hardware, a glitch, 8-bit", {"bits": (8, 1, 16), "hz": (8000.0, 500.0, 48000.0),
                                                                                                     **mix(1.0)}),
    "static": Filter(static, "hiss under it, as loud as mix: a radio, a transmission", mix(0.05)),
    "speed": Filter(speed, "faster and higher, or slower and lower, by: a chipmunk, a slowed-down monster", {"by": (1.25, 0.25, 4.0), **mix(1.0)}),
    "pitch": Filter(pitch, "higher or lower by semitones, as long as it was: a giant, an imp", {"semitones": (-5.0, -24.0, 24.0), **mix(1.0)}),
    "reverse": Filter(reverse, "backwards: a spell, a ghost", mix(1.0)),
    "layer": Filter(layers.layer, "another sound on it: tone, or one that's published, such as drone/beep, or several, which each place has "
                    "one of. place is under all of it, before, after, at its start or end, in its pauses, or at= ms. mix is how loud it is beside "
                    "the sound, gap the ms between them or the shortest pause, fade its fade in and out, and duck how much quieter it is while "
                    "the sound is loud. A tone is hz, to another hz, for ms, as a sine, square, saw or triangle wave",
                    {**layers.SETTINGS, **layers.TONE}),
    "vocoder": Filter(vocoder, "a buzzing tone at hz that says the words, in so many bands: a synth robot",
                      {"hz": (100.0, 20.0, 1000.0), "bands": (16, 4, 48), **mix(1.0)}),
}


# ---------------------------------------------------------------- what they're told, and what's kept of them

def number(name, key, spec, given):
    """One setting, as it's given or else at its default. ValueError for what isn't one."""
    default, low, high = spec
    value = given.get(key, default)
    try:
        number = float(value) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else None
    except ValueError:
        number = None
    if number is None or not low <= number <= high:
        raise ValueError(f"{name}'s {key} is a number from {low:g} to {high:g}")
    if isinstance(default, int):
        if number != int(number):
            raise ValueError(f"{name}'s {key} is a whole number")
        number = int(number)
    return number


def full(name, given):
    """A filter with all of its settings, those that aren't given at their defaults. ValueError for one it doesn't have."""
    if name not in FILTERS:
        raise ValueError(f"there's no filter {name!r}. See: assetcraft filter --list")
    if name == "layer":
        return {name: layers.settled(given, number)}
    has = FILTERS[name].settings
    if wrong := sorted(set(given) - set(has)):
        raise ValueError(f"{name} has no {', '.join(wrong)}. It has {', '.join(has)}")
    return {name: {key: number(name, key, spec, given) for key, spec in has.items()}}


def parse(text):
    """What --filter takes: a filter's name and any of its settings, such as `ring hz=55 mix=0.85`. None for `none`."""
    name, *pairs = text.split() or [""]
    if name == "none" and not pairs:
        return None
    given = {}
    if name == "layer" and pairs and "=" not in pairs[0]:  # the sound it layers comes first
        given["sound"] = pairs.pop(0)
    for pair in pairs:
        key, equals, value = pair.partition("=")
        if not equals or not key or not value:
            raise ValueError(f"{pair!r} isn't a setting, which is written as hz=55")
        given[key] = value
    return full(name, given)


def checked(chain):
    """Filters as they're kept, with all of their settings. ValueError for what isn't one."""
    if not isinstance(chain, list):
        raise ValueError("filters are a list")
    out = []
    for step in chain:
        if not isinstance(step, dict) or len(step) != 1 or not isinstance(next(iter(step.values())), dict):
            raise ValueError(f"{step!r} isn't a filter, which is kept as {{name: {{setting: value}}}}")
        (name, settings), = step.items()
        out.append(full(name, settings))
    return out


def told(values):
    """The filters of the command line, without `none`."""
    return [f for f in values or [] if f]


def said(step):
    """One filter as --filter takes it."""
    (name, settings), = step.items()

    def value(v):
        return ",".join(map(value, v)) if isinstance(v, list) else v if isinstance(v, str) else f"{v:g}"
    return " ".join([name, *(value(v) if k == "sound" else f"{k}={value(v)}" for k, v in settings.items() if k != "sha1")])


def resolved(chain):
    """The filters, with the sha1 of each sound that they layer. Each of those has to be published, for git to have it."""
    try:
        return layers.resolved(chain)
    except ValueError as e:
        sys.exit(str(e)[0].upper() + str(e)[1:] + ".")


def options(chain):
    return " ".join(f"--filter {shlex.quote(said(step))}" for step in chain)


def apply(sound, rate, chain, key=""):
    """The sound through each filter, as loud at its peak as it was. `key` chooses among the sounds that a layer has, such as a line's seed and words."""
    x, top = sound.astype(float), peak(sound)
    for step in chain:
        (name, settings), = step.items()
        if name == "layer":  # which mixes itself, since it can make it longer at the start
            x = layers.layer(x, rate, key, **settings)
            continue
        settings = dict(settings)
        amount = settings.pop("mix")
        x = mixed(x, FILTERS[name].does(x, rate, **settings), amount)
    return x * (top / peak(x)) if peak(x) else x


# ---------------------------------------------------------------- assetcraft filter

def listed():
    for name, f in FILTERS.items():
        print(f"{name}{' <tone, or <object>/<asset>,...>' if name == 'layer' else ''}: {f.what}")
        words = [f"place={layers.PLACES[0]} ({', '.join(layers.PLACES)})", "at=MS,MS (with place=at)",
                 f"wave={layers.WAVES[0]} ({', '.join(layers.WAVES)}, for a tone)"] if name == "layer" else []
        print("  " + "  ".join([*words, *(f"{k}={d:g} ({lo:g} to {hi:g})" for k, (d, lo, hi) in f.settings.items())]))


# docqet:implements capability:filter-sound rule:sound-edits-make-another-version
def filter_files(a):
    from ..shared.files import free_name, generated_entry, log_made
    from . import level
    from .audio import SOUNDS, audio_seconds, folder_for
    from .like import how_made
    from .samples import read, write
    if a.list:
        return listed()
    chain = resolved(told(a.filter))
    if not a.input:
        sys.exit("Give it the sounds to put through filters. To see them: assetcraft filter --list")
    if not chain:
        sys.exit("Give it a --filter, such as --filter reverb. To see them all: assetcraft filter --list")
    if a.output and len(a.input) > 1:
        sys.exit("-o goes with one input.")
    if a.output and (a.output.exists() or a.output.suffix.lower() not in (".mp3", ".opus", ".flac")):
        sys.exit("-o is an .mp3, .opus or .flac file that isn't there yet. This never writes over a file.")
    if wrong := [str(f) for f in a.input if not f.is_file() or f.suffix.lower() not in SOUNDS]:
        sys.exit(f"{', '.join(wrong)}: not a sound here.")
    for path in a.input:
        sound, rate = read(path)
        made = generated_entry(path, ("sfx", "music", "voice", "sound")) or how_made(path.resolve())
        suffix = f".{a.format}" if a.format else path.suffix.lower() if path.suffix.lower() in (".mp3", ".opus", ".flac") else ".mp3"
        out = a.output or free_name(folder_for(path), f"{path.stem}-filtered", suffix)
        through, kind = apply(sound, rate, chain, key=f"{made.get('seed')}:{made.get('text')}" if made else path.stem), made.get("kind", "sound")
        if a.level is None:
            write(out, through, rate)
            how = ""
        else:
            how = level.save(out, through, rate, kind, a.level)
        from ..game.made import what_of  # here, since publishing uses this folder
        log_made(out, {"kind": kind, "what": what_of(made, path.stem) if made else path.stem, "from": [str(path)], "filters": chain, "level": a.level})
        secs = audio_seconds(out)
        print(out, ", ".join(filter(None, (f"{secs:.1f}s" if secs else "", how))))
