"""Keeps a part of a sound, as another version of the same asset."""
import sys

import numpy as np

from ..shared.files import drafts_in, free_name, generated_entry, log_made
from .audio import SOUNDS
from .level import save
from .like import how_made
from .samples import read, write

MADE = (".mp3", ".opus", ".flac")
# What the log says of the sound that's true of a part of it too, besides its kind and its asset. How the whole was put together, such as a loop, isn't.
KEPT = ("text", "lyrics", "voice", "profile", "profile_sha1", "profile_filters", "without_profile_filters", "language", "filters", "seed", "model",
        "bpm", "key")


def span(start, end, seconds):
    """What's kept, in ms, of a sound this long. An end after its own is its own. ValueError for what isn't in it."""
    whole = round(seconds * 1000)
    end = whole if end is None else min(end, whole)
    if not 0 <= start < end:
        raise ValueError(f"it's {whole} ms long, and --from comes before --to in it")
    return start, end


def part(sound, rate, start, end, fade):
    """From `start` to `end`, fading in and out, all in ms. ValueError when the fades don't fit."""
    if sum(fade) > end - start:
        raise ValueError(f"the fades are longer than the {end - start} ms that are kept")
    out = sound[round(start * rate / 1000):round(end * rate / 1000)].astype(float)
    into, away = (round(ms * rate / 1000) for ms in fade)
    if into:
        out[:into] *= np.linspace(0, 1, into, endpoint=False)[:, None]
    if away:
        out[-away:] *= np.linspace(0, 1, away, endpoint=False)[::-1, None]
    return out


def folder_for(path):
    """Beside it, but for one that's published: a new version of that is a draft."""
    path = path.resolve()
    return drafts_in(path.parents[3]) / path.parent.name if path.parts[-4:-2] == (".assetcraft", "published") else path.parent


def cut_file(a):
    if not a.input.is_file() or a.input.suffix.lower() not in SOUNDS:
        sys.exit(f"{a.input} isn't a sound here.")
    if not a.start and a.end is None:
        sys.exit("Say which part to keep, in ms: --from, --to or both. `assetcraft level` says when a sound is heard.")
    if a.output and (a.output.exists() or a.output.suffix.lower() not in MADE):
        sys.exit("-o is an .mp3, .opus or .flac file that isn't there yet. This never writes over a file.")
    sound, rate = read(a.input)
    try:
        start, end = span(a.start, a.end, len(sound) / rate)
        kept = part(sound, rate, start, end, a.fade)
    except ValueError as e:
        sys.exit(f"{a.input.name}: {e}.")
    # A filtered or louder copy has no words of its own in the log, only those of the sound it's from.
    made = {**how_made(a.input.resolve()), **(generated_entry(a.input, ("sfx", "music", "voice", "sound")) or {})}
    kind = made.get("kind", "sound")
    suffix = f".{a.format}" if a.format else a.input.suffix.lower() if a.input.suffix.lower() in MADE else ".mp3"
    out = a.output or free_name(folder_for(a.input), f"{a.input.stem}-cut", suffix)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.level is None:
        write(out, kept, rate)
        how = ""
    else:
        how = save(out, kept, rate, kind, a.level)
    from ..game.made import what_of  # here, since publishing uses this folder
    log_made(out, {**{k: made[k] for k in KEPT if k in made}, "kind": kind, "what": what_of(made, a.input.stem) if made else a.input.stem,
                   "from": [str(a.input)], "cut": [start, end], "fade": list(a.fade), "seconds": round(len(kept) / rate, 3), "level": a.level})
    print(out, ", ".join(filter(None, (f"{end - start} ms, from {start} to {end} of {a.input.name}", how))))
