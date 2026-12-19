"""Says how loud sounds are, and makes a copy of one at another loudness.

  assetcraft level art/*.mp3                              how loud each one is, and its peak. It changes nothing
  assetcraft level .assets/swamp/splash-s2.mp3 --to -30   splash-s2-level.mp3, at that loudness

Every sound, spoken line and piece of music made here comes out at LEVEL, so a game that plays two of them at the same volume hears them equally
loud. How loud each one should be in the game is the game's to say. The scale is LUFS, where 0 is as loud as a file can be, and 6 less is clearly
quieter. A sound effect goes by its loudest moment, or the silence after it would count. Speech and music go by all of it.
"""
import sys
import tempfile
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import typer
from scipy import signal

from . import command
from .assets import LEVEL, free_name, generated_entry, log_made, lufs
from .loop import SOUNDS, read, write

PEAK = -1.0  # dB that no peak goes over, since an MP3's come out a little higher than they went in
MOMENT = 0.4  # seconds that loudness is measured over
SHORT = 5.0  # seconds up to which a sound that isn't from here goes by its loudest moment
STEP = 20 * np.log10(2) / 4  # dB, the steps that an MP3's volume can be changed in without encoding it again


# ---------------------------------------------------------------- how loud it is, by ITU-R BS.1770

def weighted(sound, rate):
    """As the ear hears it: less of the low notes, more of the high ones."""
    for kind, freq, q, gain in (("shelf", 1681.974450955533, 0.7071752369554196, 3.999843853973347), ("high", 38.13547087602444, 0.5003270373238773, 0)):
        k = np.tan(np.pi * freq / rate)
        a = [1 + k / q + k * k, 2 * (k * k - 1), 1 - k / q + k * k]
        if kind == "shelf":
            top = 10 ** (gain / 20)
            mid = top ** 0.4996667741545416
            b = [top + mid * k / q + k * k, 2 * (k * k - top), top - mid * k / q + k * k]
        else:
            b = [a[0], -2 * a[0], a[0]]
        sound = signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], sound, axis=0)
    return sound


def loudness(sound, rate, moment):
    """In LUFS: its loudest moment, or all of it without the pauses. None for silence."""
    power = (weighted(sound, rate) ** 2).sum(1)
    if sound.shape[1] == 1:
        power = power * 2  # it comes out of both speakers, so beside a stereo one it's twice as much
    long = round(MOMENT * rate)
    total = np.concatenate([[0], np.cumsum(np.pad(power, (0, max(0, long - len(power)))))])
    hop = max(1, rate // 100 if moment else long // 4)
    blocks = np.maximum(total[long:] - total[:-long], 0)[::hop] / long

    def db(p):
        return -0.691 + 10 * np.log10(np.maximum(p, 1e-12))

    heard = blocks[db(blocks) > -70]
    if not len(heard):
        return None
    if moment:
        return float(db(heard.max()))
    return float(db(heard[db(heard) > db(heard.mean()) - 10].mean()))


def peak(sound):
    """In dB, also between the samples, where a speaker goes higher than any of them."""
    top = max(max(np.abs(c).max(), np.abs(signal.resample_poly(c, 4, 1)).max()) for c in sound.T.astype("float32"))
    return float(20 * np.log10(max(top, 1e-6)))


def gain_for(loud, top, to):
    """How many dB to change it by, and whether its peak keeps it from getting there."""
    return min(to - loud, PEAK - top), to - loud > PEAK - top + 0.05


# ---------------------------------------------------------------- an MP3's volume, without encoding it again

RATES = {3: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320), 2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)}


def frames(blob):
    """Each frame of an MP3 that has sound: where it starts, whether it's MPEG 1, and how many channels it has."""
    at = 0
    if blob[:3] == b"ID3":
        at = 10 + (blob[6] << 21 | blob[7] << 14 | blob[8] << 7 | blob[9]) + (10 if blob[5] & 16 else 0)
    first = True
    while at + 4 <= len(blob):
        if blob[at] != 0xFF or blob[at + 1] & 0xE0 != 0xE0:
            if first or blob[at:at + 3] == b"TAG" or blob[at:at + 8] == b"APETAGEX" or not any(blob[at:]):
                break
            raise ValueError("lost the place in the file")
        version, layer = blob[at + 1] >> 3 & 3, blob[at + 1] >> 1 & 3
        rate, speed = blob[at + 2] >> 4, blob[at + 2] >> 2 & 3
        if version == 1 or layer != 1 or rate in (0, 15) or speed == 3:
            raise ValueError("it has a frame of an unknown kind")
        full = version == 3
        hertz = (44100, 48000, 32000)[speed] // (1 if full else 2 if version == 2 else 4)
        size = (144 if full else 72) * RATES[3 if full else 2][rate] * 1000 // hertz + (blob[at + 2] >> 1 & 1)
        if not blob[at + 1] & 1:
            raise ValueError("its frames have checksums")
        if at + size > len(blob):
            break
        channels = 1 if blob[at + 3] >> 6 == 3 else 2
        side = (17 if channels == 1 else 32) if full else (9 if channels == 1 else 17)
        if not (first and blob[at + 4 + side:at + 8 + side] in (b"Xing", b"Info")):  # that one says how long the file is, and has no sound
            yield at, full, channels
        first = False
        at += size


def turned(blob, steps):
    """The same MP3, louder or quieter by so many STEPs. Each frame says how loud it is, in one number for each part."""
    out, n = bytearray(blob), 0
    for at, full, channels in frames(blob):
        n += 1
        start = (at + 4) * 8 + ((9 + (5 if channels == 1 else 3) + 4 * channels) if full else (8 + channels))
        for part in range((2 if full else 1) * channels):
            bit = start + part * (59 if full else 63)
            if not int.from_bytes(blob[bit // 8:bit // 8 + 3], "big") >> (12 - bit % 8) & 0xFFF:
                continue  # silence
            bit += 12 + 9
            byte, shift = bit // 8, 8 - bit % 8
            pair = int.from_bytes(out[byte:byte + 2], "big")
            value = min(255, max(0, (pair >> shift & 0xFF) + steps))
            out[byte:byte + 2] = (pair & ~(0xFF << shift) | value << shift).to_bytes(2, "big")
    if not n:
        raise ValueError("there's no sound in it")
    return bytes(out)


# ---------------------------------------------------------------- the command

def by_moment(kind, seconds):
    return kind == "sfx" or kind not in ("music", "voice") and seconds <= SHORT


def save(path, flac, kind, to):
    """Writes the FLAC of what a model made, at this loudness, and returns what to say of it."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "made.flac"
        raw.write_bytes(flac)
        sound, rate = read(raw)
    loud = loudness(sound, rate, by_moment(kind, len(sound) / rate))
    if loud is None:
        gain, said = 0, "silent"
    else:
        gain, held = gain_for(loud, peak(sound), to)
        said = f"{loud + gain:.1f} LUFS" + (f", since its peak would clip at {to:g}" if held else "")
    write(path, sound * 10 ** (gain / 20), rate)
    return said


app = command.app()


@app.command(help=command.text(__doc__))
def level(
    input: Annotated[list[Path], typer.Argument(help="any sound files, also those that aren't from here", show_default=False)],
    to: Annotated[float | None, typer.Option("--to", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"write a copy of each at this loudness, such as -30. What's made here is at {LEVEL:g}")] = None,
    by: Annotated[Literal["moment", "whole"] | None, typer.Option("--by", help="how to measure: its loudest moment, or all of "
                                                                               "it (default: by what it is)")] = None,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="with --to and one input (default: its name with -level, beside it)")] = None,
):
    command.run(measure, locals())


def main():
    command.start(app, "level")


def measure(a):
    if a.output and (a.to is None or len(a.input) > 1):
        sys.exit("-o goes with --to and one input.")
    if a.output and a.output.exists():
        sys.exit(f"{a.output} is there already. This never writes over a file.")
    if wrong := [str(f) for f in a.input if not f.is_file() or f.suffix.lower() not in SOUNDS]:
        sys.exit(f"{', '.join(wrong)}: not a sound here.")
    for path in a.input:
        sound, rate = read(path)
        made = generated_entry(path) or {}
        moment = a.by == "moment" if a.by else by_moment(made.get("kind"), len(sound) / rate)
        loud, top, how = loudness(sound, rate, moment), peak(sound), "loudest moment" if moment else "all of it"
        if loud is None:
            print(f"{path}  silent")
            continue
        print(f"{path}  {loud:.1f} LUFS ({how}), peak {top:.1f} dB")
        if a.to is None:
            continue
        gain, held = gain_for(loud, top, a.to)
        suffix = path.suffix.lower() if path.suffix.lower() in (".mp3", ".opus", ".flac") else ".mp3"
        out = a.output or free_name(path.parent, f"{path.stem}-level", suffix)
        if out.suffix.lower() not in (".mp3", ".opus", ".flac"):
            sys.exit("-o is an .mp3, .opus or .flac file.")
        blob = None
        if path.suffix.lower() == out.suffix.lower() == ".mp3":
            steps = min(round(gain / STEP), int(np.floor((PEAK - top) / STEP)))
            try:
                blob = turned(path.read_bytes(), steps)
            except ValueError as e:
                print(f"note: {path.name} has to be encoded again, since {e}")
            else:
                gain = steps * STEP
        if blob:
            out.write_bytes(blob)
        else:
            write(out, sound * 10 ** (gain / 20), rate)
        log_made(out, {"kind": made.get("kind", "sound"), "what": made.get("what") or path.stem, "from": [str(path)], "level": a.to})
        print(f"  {out}  {loud + gain:.1f} LUFS" + (f", since its peak would clip at {a.to:g}" if held else ""))
