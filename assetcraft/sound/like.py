"""Variations of a sound effect: the same one again, a little different, for what's heard so often that it shouldn't be the same each time.

It starts from the sound itself with some noise over it, and the model takes that away again. It's near that one sound, and not near whatever else
belongs with it, so it's no way to have a new sound fit the others.
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

from ..shared.comfyui import upload_hashed
from ..shared.files import NAME, digest, generated_entry, portable, published_in, repo, sources_in
from .audio import SOUNDS

RATE = 44100  # what the model hears and makes
BLOCK, LEAST = 8192, 6  # samples that it makes at a time, and how many of those at least: with fewer, it only makes noise
PEAK = 0.89  # as loud as what it was trained on, or thereabouts
# How much noise there is at the start, of 1. At 0.1 it's a copy, and from 0.45 nothing is left of it but the words. A KSampler's `denoise` can't
# be used for this: with this model's steps, even 0.4 of that starts with more noise than there may be.
NOISE, STEPS = 0.25, 8


def original(text):
    """The sound that's meant, by its file or its name, and what's known of how it was made."""
    path = Path(text)
    if path.is_file():
        if path.suffix.lower() not in SOUNDS:
            sys.exit(f"{text} isn't a sound here.")
    elif not NAME.fullmatch(text):
        sys.exit(f"There's no file {text}. --like is a sound's file, or its name, such as robot/step.")
    else:
        from ..game.made import find  # here, since publishing uses this folder
        path = next((p for s in SOUNDS if (p := published_in(repo()) / f"{text}{s}").is_file()), None) or find(repo(), text).path
        if not path or path.suffix.lower() not in SOUNDS:
            sys.exit(f"{text} isn't a sound.")
    made = how_made(path.resolve())
    if made.get("kind") in ("music", "voice"):
        sys.exit(f"{text} is {'music' if made['kind'] == 'music' else 'a spoken line'}, and --like is only for sound effects.")
    return path.resolve(), made


def how_made(path):
    """The log's entry of a draft, or the same of what's published. One that's a loop or a louder copy has the words of the one it's from."""
    if entry := generated_entry(path, ("sfx", "music", "voice", "sound")):
        before = [p for f in entry.get("from", []) if (p := path.parent / Path(f).name).is_file() and p != path]
        return entry if entry.get("text") or not before else {**how_made(before[0]), "kind": entry["kind"]}
    if path.parents[1].name != "published":
        return {}
    root = path.parents[3]
    for file in sources_in(root).glob(f"{path.parent.name}/*/*/source.json"):
        record = json.loads(file.read_text())
        if record["finished"].get(path.relative_to(root).as_posix()) == digest(path):
            return {**next((s for s in record.get("recipe", []) if s.get("text")), {}), "kind": record["kind"], "what": file.parent.name}
    return {}


def whole(sound, rate):
    """In stereo, at the model's own rate, and with silence after it up to what it can make."""
    if rate != RATE:
        from scipy import signal
        sound = signal.resample_poly(sound, RATE // math.gcd(RATE, rate), rate // math.gcd(RATE, rate), axis=0)
    sound = np.repeat(sound, 2, axis=1) if sound.shape[1] == 1 else sound[:, :2]
    long = max(LEAST, math.ceil(len(sound) / BLOCK)) * BLOCK
    return np.pad(sound, ((0, long - len(sound)), (0, 0))) * (PEAK / max(np.abs(sound).max(), 1e-6))


def sent(path):
    """Give it to ComfyUI. Returns what it's called there, and how many seconds the variations are."""
    from .samples import read, write
    sound = whole(*read(path))
    if len(sound) > 120 * RATE:
        sys.exit(f"{path.name} is too long. It's up to 120 s.")
    with tempfile.TemporaryDirectory() as tmp:
        write(Path(tmp) / "like.flac", sound, RATE)
        return upload_hashed(Path(tmp) / "like.flac", "ref"), round(len(sound) / RATE, 2)


def varied(graph, name, seed):
    """The same request, but from that sound instead of from nothing."""
    levels = ", ".join(f"{NOISE * (1 - i / STEPS):.4f}" for i in range(STEPS + 1))
    return graph | {
        "sound": {"class_type": "LoadAudio", "inputs": {"audio": name}},
        "latent": {"class_type": "VAEEncodeAudio", "inputs": {"audio": ["sound", 0], "vae": ["ckpt", 2]}},
        "noise": {"class_type": "ManualSigmas", "inputs": {"sigmas": levels}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "lcm"}},
        "sample": {"class_type": "SamplerCustom",
                   "inputs": {"model": ["ckpt", 0], "add_noise": True, "noise_seed": seed, "cfg": 1.0, "positive": ["pos", 0], "negative": ["neg", 0],
                              "sampler": ["sampler", 0], "sigmas": ["noise", 0], "latent_image": ["latent", 0]}},
    }


def said_of(path):
    """What the log says of it: which sound it's from, by its place in the repository, and how much noise there was."""
    return {"from": [portable(repo(), str(path)) if path.is_relative_to(repo()) else str(path)], "like": NOISE}
