"""Sound effects from Stable Audio and music from ACE-Step, and one kind of sound file from another."""
import re
from pathlib import Path

from ..shared.comfyui import MUSIC_MODEL, SFX_MODEL, SFX_TEXT, run, upload_hashed
from ..shared.files import free_name, generated_entry, log, log_made, out_dir
from .audio import audio_out, audio_seconds


def made_as(args):
    """What a model's sound is fetched as: without loss when its level is still to be set, so it's only encoded once."""
    return args.format if args.level is None else "flac"


def save_audio(args, d, kind, stem, files, entry):
    from . import level  # here, since it loads scipy, which --help and status do without
    for _, blob in files:
        p = free_name(d, stem, "." + args.format)
        if args.level is None:
            p.write_bytes(blob)
            said = ""
        else:
            said = level.save(p, blob, kind, args.level)
        secs = audio_seconds(p)
        log(d, dict(entry, kind=kind, what=re.sub(r"-s\d+$", "", stem), file=p.name, seconds=round(secs, 2) if secs else None, level=args.level))
        print(p, ", ".join(filter(None, (f"{secs:.1f}s" if secs else "", said))))


def make_sfx(args):
    d, args.name = out_dir(args.name, args.out)
    for i in range(args.n):
        seed = args.seed + i
        g = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": SFX_MODEL}},
            "clip": {"class_type": "CLIPLoader",
                     "inputs": {"clip_name": SFX_TEXT, "type": "stable_audio", "device": "default"}},
            "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": args.text, "clip": ["clip", 0]}},
            "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["clip", 0]}},
            "latent": {"class_type": "EmptyLatentAudio", "inputs": {"seconds": args.duration, "batch_size": 1}},
            "sample": {"class_type": "KSampler",
                       "inputs": {"model": ["ckpt", 0], "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "lcm",
                                  "scheduler": "simple", "positive": ["pos", 0], "negative": ["neg", 0],
                                  "latent_image": ["latent", 0], "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        }
        audio_out(g, "out", ["decode", 0], made_as(args))
        save_audio(args, d, "sfx", f"{args.name}-s{seed}", run(g),
                   {"text": args.text, "seed": seed, "duration": args.duration, "model": SFX_MODEL})


def make_music(args):
    d, args.name = out_dir(args.name, args.out)
    lyrics = Path(args.lyrics).read_text() if args.lyrics and Path(args.lyrics).is_file() else args.lyrics
    for i in range(args.n):
        seed = args.seed + i
        g = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MUSIC_MODEL}},
            "shift": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["ckpt", 0], "shift": 3.0}},
            "pos": {"class_type": "TextEncodeAceStepAudio1.5",
                    "inputs": {"clip": ["ckpt", 1], "tags": args.text, "lyrics": lyrics or "[Instrumental]",
                               "seed": seed, "bpm": args.bpm, "duration": args.duration, "timesignature": "4",
                               "language": "en", "keyscale": args.key, "generate_audio_codes": True,
                               "cfg_scale": 2.0, "temperature": 0.85, "top_p": 0.9, "top_k": 0, "min_p": 0.0}},
            "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
            "latent": {"class_type": "EmptyAceStep1.5LatentAudio",
                       "inputs": {"seconds": args.duration, "batch_size": 1}},
            "sample": {"class_type": "KSampler",
                       "inputs": {"model": ["shift", 0], "seed": seed, "steps": 8, "cfg": 1.0,
                                  "sampler_name": "euler", "scheduler": "simple", "positive": ["pos", 0],
                                  "negative": ["neg", 0], "latent_image": ["latent", 0], "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        }
        audio_out(g, "out", ["decode", 0], made_as(args))
        save_audio(args, d, "music", f"{args.name}-s{seed}", run(g),
                   {"text": args.text, "lyrics": lyrics, "bpm": args.bpm, "key": args.key, "seed": seed,
                    "duration": args.duration, "model": MUSIC_MODEL})


def encode_file(args):
    """Re-encode an audio file through ComfyUI (WSL has no ffmpeg)."""
    src = Path(args.input)
    g = {"in": {"class_type": "LoadAudio", "inputs": {"audio": upload_hashed(src, "encode")}}}
    audio_out(g, "out", ["in", 0], args.format)
    (_, blob), = run(g)
    dest = Path(args.output) if args.output else src.with_suffix("." + args.format)
    dest.write_bytes(blob)
    if made := generated_entry(src):
        log_made(dest, {**made, "what": dest.stem})
    print(dest)
