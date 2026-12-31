"""Sound effects from Stable Audio and music from ACE-Step, and one kind of sound file from another."""
import re
import sys
from pathlib import Path

from ..shared.comfyui import MUSIC_MODEL, SFX_MODEL, SFX_TEXT, run_all
from ..shared.files import free_name, generated_entry, log, log_made, out_dir
from .audio import audio_out, audio_seconds, folder_for


# docqet:implements rule:sounds-made-equally-loud
def save_audio(args, d, kind, stem, files, entry):
    """Each file that a model made, through the entry's filters and at the loudness asked for."""
    from . import filters, level, samples  # here, since they load scipy and av, which --help and status do without
    chain = entry.get("filters")
    for _, blob in files:
        p = free_name(d, stem, "." + args.format)
        if args.level is None and args.format == "flac" and not chain:
            p.write_bytes(blob)
            said = ""
        else:
            sound, rate = samples.read_made(blob)
            if chain:
                sound = filters.apply(sound, rate, chain, key=f"{entry.get('seed')}:{entry.get('text')}")
            if args.level is None:
                samples.write(p, sound, rate)
                said = ""
            else:
                said = level.save(p, sound, rate, kind, args.level)
        secs = audio_seconds(p)
        log(d, dict(entry, kind=kind, what=re.sub(r"-s\d+$", "", stem), file=p.name, seconds=round(secs, 2) if secs else None, level=args.level))
        print(p, ", ".join(filter(None, (f"{secs:.1f}s" if secs else "", said))))


def saved(args, d, kind, made):
    """Each request in `made`, with the name and the entry of what it makes, all queued at once, and saved as each is done."""
    for (_, stem, entry), files in zip(made, run_all(g for g, _, _ in made)):
        save_audio(args, d, kind, stem, files, entry)


def through(args):
    """What the entry says of the filters that the command line gives, without `none`, with the sha1 of each sound that they layer."""
    from . import filters
    chain = filters.resolved(filters.told(getattr(args, "filter", None)))
    return {"filters": chain} if chain else {}


# docqet:implements capability:make-sound-effect
# docqet:tradeoff tradeoff:sound-effects-license-has-a-limit
def make_sfx(args):
    text, seconds, start, more = args.text, args.duration or 2.0, None, {}
    if args.like:
        from . import like  # here too, for numpy
        path, made = like.original(args.like)
        text = text or made.get("text") or sys.exit(f"Nothing says how {args.like} was made, so say what it sounds like: assetcraft sfx \"...\" --like ...")
        (start, seconds), more = like.sent(path), like.said_of(path)
    d, args.name, how = *out_dir(args.name, args.out), through(args)
    made = []
    for i in range(args.n):
        seed = args.seed + i
        g = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": SFX_MODEL}},
            "clip": {"class_type": "CLIPLoader",
                     "inputs": {"clip_name": SFX_TEXT, "type": "stable_audio", "device": "default"}},
            "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": text, "clip": ["clip", 0]}},
            "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["clip", 0]}},
            "latent": {"class_type": "EmptyLatentAudio", "inputs": {"seconds": seconds, "batch_size": 1}},
            "sample": {"class_type": "KSampler",
                       "inputs": {"model": ["ckpt", 0], "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "lcm",
                                  "scheduler": "simple", "positive": ["pos", 0], "negative": ["neg", 0],
                                  "latent_image": ["latent", 0], "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        }
        audio_out(g, "out", ["decode", 0])
        made.append((like.varied(g, start, seed) if start else g, f"{args.name}-s{seed}",
                     {"text": text, "seed": seed, "duration": seconds, "model": SFX_MODEL, **more, **how}))
    saved(args, d, "sfx", made)


# docqet:implements capability:make-music
# docqet:gap gap:lyrics-always-english
def make_music(args):
    d, args.name, how = *out_dir(args.name, args.out), through(args)
    lyrics = Path(args.lyrics).read_text() if args.lyrics and Path(args.lyrics).is_file() else args.lyrics
    made = []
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
        audio_out(g, "out", ["decode", 0])
        made.append((g, f"{args.name}-s{seed}", {"text": args.text, "lyrics": lyrics, "bpm": args.bpm, "key": args.key, "seed": seed,
                                                 "duration": args.duration, "model": MUSIC_MODEL, **how}))
    saved(args, d, "music", made)


# docqet:implements rule:sound-edits-make-another-version
def encode_file(args):
    from ..game.made import what_of  # here, since publishing uses this folder
    from . import samples
    from .like import how_made
    src, suffix = Path(args.input), "." + args.format
    if args.output and Path(args.output).exists():
        sys.exit(f"{args.output} is there already. This never writes over a file.")
    if not args.output and src.suffix.lower() == suffix:
        sys.exit(f"{src} is {args.format} already. For another copy of it, say where with -o.")
    sound = samples.read(src)
    dest = Path(args.output) if args.output else free_name(folder_for(src), src.stem, suffix)
    samples.write(dest, *sound, args.format)
    if made := generated_entry(src):
        log_made(dest, {**made, "what": what_of(made, src.stem)})
    elif made := how_made(src.resolve()):
        log_made(dest, {"kind": made["kind"], "what": what_of(made, src.stem), "from": [str(src)]})
    print(dest)
