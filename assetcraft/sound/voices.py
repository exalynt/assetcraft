"""Spoken lines from Qwen3-TTS, and the voices that are saved to be used again."""
import datetime
import json
import re
import sys
from pathlib import Path

from ..shared.comfyui import CLONE_NODE, VOICE_NODE, run, upload_hashed
from ..shared.files import HOME, generated_entry, out_dir
from .audio import audio_out, audio_seconds
from .generate import made_as, save_audio

VOICES = HOME / "voices"


def make_voice(args):
    if bool(args.voice) == bool(args.profile):
        sys.exit("Give either --voice DESCRIPTION (a new voice each time) or --profile NAME (a saved voice).")
    d, args.name = out_dir(args.name, args.out)
    prof = find_profile(args.profile) if args.profile else None
    if prof:
        ref_name = upload_hashed(prof["audio"], "voice")
    jobs = [(line, t, args.seed + i) for line, t in enumerate(args.text, 1) for i in range(args.n)]
    for k, (line, text, seed) in enumerate(jobs):
        stem = f"{args.name}{f'-{line}' if len(args.text) > 1 else ''}-s{seed}"
        last = k == len(jobs) - 1 and not args.keep_loaded
        common = {"model_choice": "1.7B", "device": "auto", "precision": "bf16", "language": args.language,
                  "seed": seed, "attention": "auto", "unload_model_after_generate": last}
        if prof:
            g = {"ref": {"class_type": "LoadAudio", "inputs": {"audio": ref_name}},
                 "tts": {"class_type": CLONE_NODE,
                         "inputs": {"target_text": text, "ref_audio": ["ref", 0], "ref_text": prof["transcript"],
                                    "x_vector_only": False, **common}}}
            entry = {"text": text, "profile": prof["name"], "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-Base"}
        else:
            g = {"tts": {"class_type": VOICE_NODE, "inputs": {"text": text, "instruct": args.voice, **common}}}
            entry = {"text": text, "voice": args.voice, "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-VoiceDesign"}
        audio_out(g, "out", ["tts", 0], made_as(args))
        save_audio(args, d, "voice", stem, run(g), entry)


# ---------------------------------------------------------------- saved voices

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def profiles():
    out = []
    for meta in sorted(VOICES.glob("*.json")):
        p = json.loads(meta.read_text())
        p["audio"] = str(meta.with_name(p["audio_file"]))
        out.append(p)
    return out


def find_profile(name):
    hits = [p for p in profiles() if p["name"].lower() == name.lower() or slug(p["name"]) == slug(name)]
    if not hits:
        sys.exit(f"No voice profile named {name!r} in {VOICES}. See: voice-profile list")
    return hits[0]


def create_profile(args):
    clip = Path(args.source)
    entry = generated_entry(clip, ("voice",))
    if entry is None and not args.consented:
        sys.exit(f"{clip} isn't in a prompts.jsonl as made by the voice model here. Only clone voices made here, "
                 "or a real person's voice they've agreed to in writing (then pass --consented).")
    transcript = args.transcript or (entry or {}).get("text")
    if not transcript:
        sys.exit("Pass --transcript: the exact words spoken in the clip.")
    if any(slug(p["name"]) == slug(args.name) for p in profiles()):
        sys.exit(f"A voice profile named {args.name!r} exists already; delete it first or pick another name.")
    secs = audio_seconds(clip)
    if secs is not None and not 1 <= secs <= 120:
        sys.exit(f"The clip is {secs:.1f}s; it must be 1-120 s, ideally 6-30 s.")
    VOICES.mkdir(parents=True, exist_ok=True)
    s = slug(args.name)
    audio_file = f"{s}{clip.suffix.lower()}"
    (VOICES / audio_file).write_bytes(clip.read_bytes())
    meta = {"name": args.name, "transcript": transcript, "audio_file": audio_file,
            "description": (entry or {}).get("voice"), "source": str(clip.resolve()),
            "consented": bool(args.consented), "created": datetime.date.today().isoformat()}
    (VOICES / f"{s}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"saved voice profile {args.name!r} to {VOICES / audio_file}" + (f", {secs:.1f}s" if secs else ""))


def show_profiles():
    items = profiles()
    for p in items:
        print(f"{p['name']}\t{p['audio']}\t{p.get('description') or ''}")
    if not items:
        print(f"no voice profiles in {VOICES}")


def delete_profile(name):
    prof = find_profile(name)
    Path(prof["audio"]).unlink(missing_ok=True)
    (VOICES / f"{slug(prof['name'])}.json").unlink(missing_ok=True)
    print("deleted voice profile", prof["name"])
