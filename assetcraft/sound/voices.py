"""Spoken lines from Qwen3-TTS, and the voices that are saved to be used again.

A saved voice is a clip, the words in it, and any filters that every line in it goes through, such as a robot's. The clip is cloned without them,
and each line goes through them after it's spoken. It's saved on this computer, for any project, and a project keeps its own copy of each that something
published speaks in, in .assetcraft/voices/, so that the next line can be made anywhere. The project's own goes before this computer's.
"""
import datetime
import json
import shlex
import sys
from pathlib import Path

from ..shared.comfyui import CLONE_NODE, VOICE_NODE, upload_hashed
from ..shared.docs import read
from ..shared.files import HOME, digest, draft_folder_of, game_here, generated_entry, out_dir, plain, size, voices_in
from ..shared.kept import records
from ..shared.rewrite import write_data
from . import filters, layers
from .audio import LEVEL, audio_out, audio_seconds
from .generate import saved

VOICES = HOME / "voices"
MOST = 1_000_000  # bytes of a clip that publishing puts in git by itself


# docqet:implements capability:speak-line rule:character-keeps-its-voice
def make_voice(args):
    if args.voice and args.profile:
        sys.exit("Give either --voice DESCRIPTION (a new voice each time) or --profile NAME (a saved voice).")
    root, object = project_here(), args.name.partition("/")[0]
    own = voice_of(read(root).object(object)) if root else None
    if not args.voice and not args.profile and not own:
        sys.exit(f"Give --voice DESCRIPTION (a new voice each time) or --profile NAME (a saved voice), since object:{object} has no `voice` in its doc.")
    prof = None if args.voice else find_profile(args.profile or own, root)
    if prof and own and slug(prof["name"]) != slug(own):
        print(f"note: object:{object} speaks in {own!r}, by its doc, and this is in {prof['name']!r}")
    elif prof and not args.profile:
        print(f"in the voice of object:{object}, {prof['name']!r}")
    own, plain = filters_of(prof) if prof else [], any(f is None for f in args.filter or [])
    chain = filters.resolved(([] if plain else own) + filters.told(args.filter))
    if own and not plain:
        print(f"through the filters of {prof['name']!r}: {', '.join(map(filters.said, own))}")
    how = {**({"filters": chain} if chain else {}), **({"language": args.language} if args.language != "English" else {})}
    d, args.name = out_dir(args.name, args.out)
    if prof:
        ref_name = upload_hashed(prof["audio"], "voice")
    jobs, made = [(line, t, args.seed + i) for line, t in enumerate(args.text, 1) for i in range(args.n)], []
    for k, (line, text, seed) in enumerate(jobs):
        stem = f"{args.name}{f'-{line}' if len(args.text) > 1 else ''}-s{seed}"
        last = k == len(jobs) - 1 and not args.keep_loaded
        # Not "auto": the node keeps the model by what that picked, and throws it away when it's told "auto" again.
        common = {"model_choice": "1.7B", "device": "auto", "precision": "bf16", "language": args.language,
                  "seed": seed, "attention": "sdpa", "unload_model_after_generate": last}
        if prof:
            g = {"ref": {"class_type": "LoadAudio", "inputs": {"audio": ref_name}},
                 "tts": {"class_type": CLONE_NODE,
                         "inputs": {"target_text": text, "ref_audio": ["ref", 0], "ref_text": prof["transcript"],
                                    "x_vector_only": False, **common}}}
            entry = {"text": text, "profile": prof["name"], "profile_sha1": digest(Path(prof["audio"])), "consented": bool(prof.get("consented")),
                     "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-Base",
                     **({"profile_filters": own} if own and not plain else {}), **({"without_profile_filters": True} if own and plain else {}), **how}
        else:
            g = {"tts": {"class_type": VOICE_NODE, "inputs": {"text": text, "instruct": args.voice, **common}}}
            entry = {"text": text, "voice": args.voice, "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-VoiceDesign", **how}
        audio_out(g, "out", ["tts", 0])
        made.append((g, stem, entry))
    saved(args, d, "voice", made)


# ---------------------------------------------------------------- saved voices

def slug(name):
    return plain(name)


def project_here():
    """The project that this runs in, if it's in one. Voices can be saved anywhere."""
    root = game_here()
    return root if root and (root / ".assetcraft").is_dir() else None


def saved_in(folder):
    out = []
    for meta in sorted(folder.glob("*.json")):
        p = json.loads(meta.read_text())
        p["audio"], p["meta"] = str(meta.with_name(p["audio_file"])), str(meta)
        out.append(p)
    return out


def profiles(root=None):
    """The project's own, and those of this computer that it has none of the same name as."""
    kept = saved_in(voices_in(root)) if root else []
    names = {slug(p["name"]) for p in kept}
    return kept + [p for p in saved_in(VOICES) if slug(p["name"]) not in names]


def named(name, those):
    return next((p for p in those if slug(p["name"]) == slug(name)), None)


def find_profile(name, root=None):
    places = f"{VOICES} or in the project" if root else VOICES
    return named(name, profiles(root)) or sys.exit(f"No voice profile named {name!r} in {places}. See: voice-profile list")


def filters_of(prof):
    """The filters that every line in a saved voice goes through, with all of their settings."""
    try:
        return layers.without_files(filters.checked(prof.get("filters", [])))
    except ValueError as e:
        sys.exit(f"The filters of the voice {prof['name']!r} can't be used: {e}. "
                 f"To give it others: assetcraft voice-profile change {slug(prof['name'])} --filter ...")


def through(prof):
    """Its filters, in words, if it has any."""
    chain = filters_of(prof)
    return f"through {', '.join(map(filters.said, chain))}" if chain else ""


def made_through(step):
    """The filters of the voice that a line was made through, or None when it was made without them."""
    if step.get("without_profile_filters"):
        return None
    try:
        return layers.without_files(filters.checked(step.get("profile_filters", [])))
    except ValueError:
        return []


def stale(step, now):
    """Whether a line was made through other filters than its voice has now, or with what they layer as it was published before."""
    had = made_through(step)
    return had is not None and (had != now or bool(layers.changed(step.get("filters", [])[:len(had)])))


def again(name, step, steps, prof):
    """The command that makes a published line again, through the filters that its voice has now."""
    line = ["assetcraft voice", shlex.quote(step["text"]), "--name", name, "--profile", slug(prof["name"]), "--seed", str(step["seed"])]
    if step.get("language"):
        line += ["--language", shlex.quote(step["language"])]
    if (kind := Path(step.get("file", "")).suffix[1:]) and kind != "mp3":
        line += ["--format", kind]
    if (level := step.get("level", LEVEL)) != LEVEL:
        line += ["--level", "off" if level is None else f"{level:g}"]
    if extra := step.get("filters", [])[len(step.get("profile_filters", [])):]:
        line.append(filters.options(extra))
    then = f", and then what was done with it after that, which `assetcraft show {name}` says" if steps[0] is not step or "cut" in step else ""
    return " ".join(line) + then


def out_of_date(root, prof):
    """The published lines in this voice that weren't made through the filters it has now, each with the command that makes it again."""
    now = filters_of(prof)
    for record in records(root, kind="voice"):
        steps = record.get("recipe", [])
        step = next((s for s in reversed(steps) if s.get("profile") and slug(s["profile"]) == slug(prof["name"])), None)
        if step and stale(step, now):
            yield record["name"], again(record["name"], step, steps, prof)


def voice_of(doc):
    """The name of the saved voice that an object speaks in, by its doc."""
    said = doc.data.get("voice") if doc else None
    return said if isinstance(said, str) and slug(said) else None


def where(name, root):
    """Where a voice is, in words. None when it's nowhere here."""
    if named(name, saved_in(voices_in(root))):
        return "kept in the project"
    return "only on this computer" if named(name, saved_in(VOICES)) else None


def spoken(root):
    """The saved voices that published lines are in, by object, each once."""
    out = {}
    for record in records(root, kind="voice"):
        for step in record.get("recipe", []):
            those = out.setdefault(record["name"].split("/")[0], [])
            if step.get("profile") and not named(step["profile"], [{"name": n} for n in those]):
                those.append(step["profile"])
    return {object: names for object, names in out.items() if names}


def users_of(root, name):
    """The objects that speak in this voice, by their docs or by what's published."""
    said = {d.id for d in read(root).of("object") if (own := voice_of(d)) and slug(own) == slug(name)}
    return sorted(said | {object for object, names in spoken(root).items() if named(name, [{"name": n} for n in names])})


def keep(root, prof):
    """Put a voice in the project, for git, without what's only true of this computer."""
    folder, clip = voices_in(root), Path(prof["audio"])
    folder.mkdir(parents=True, exist_ok=True)
    s = slug(prof["name"])
    audio = folder / f"{s}{clip.suffix}"
    audio.write_bytes(clip.read_bytes())
    meta = {k: v for k, v in prof.items() if k not in ("audio", "meta", "source")} | {"audio_file": audio.name}
    (folder / f"{s}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"kept the voice {prof['name']!r}: {audio.relative_to(root)}, {size([audio])}, for git")


# docqet:implements rule:character-keeps-its-voice rule:real-voice-only-with-agreement
def keep_for(root, steps, line):
    """Have the project keep the voice that a line was made with, when it's published. What only the user can decide is said."""
    for step in {s["profile"]: s for s in steps if s.get("profile")}.values():
        name, sha1 = step["profile"], step.get("profile_sha1")
        prof = named(name, profiles(root))
        if prof and sha1 and digest(Path(prof["audio"])) != sha1:
            print(f"note: this line was made with another voice that was called {name!r} then, so the next ones will sound different. "
                  "To have them all in one voice, make this one again")
            continue
        if prof and stale(step, filters_of(prof)):
            print(f"note: this line was made through other filters than {name!r} has now, or what they layer was published again since. "
                  f"To make it again through those: {again(line, step, steps, prof)}")
        if named(name, saved_in(voices_in(root))):
            continue
        by_hand = f"To put it in git all the same: assetcraft voice-profile keep {slug(name)}"
        if not prof:
            print(f"note: its saved voice, {name!r}, isn't on this computer, so the project can't keep it")
        elif prof.get("consented"):
            print(f"note: its saved voice, {name!r}, is a real person's, so it's only on this computer. Ask whether they agree to the clip "
                  f"being shared with the project. {by_hand}")
        elif Path(prof["audio"]).stat().st_size > MOST:
            print(f"note: its saved voice, {name!r}, is {size([Path(prof['audio'])])}, so it's only on this computer. {by_hand}")
        else:
            keep(root, prof)


def say_voice(root, object, steps):
    """See that an object's doc names the voice that its published line is in, so that the next one is in the same. One that it names already stays."""
    name, doc = next((s["profile"] for s in steps if s.get("profile")), None), read(root).object(object)
    if not name or not doc:
        return
    if own := voice_of(doc):
        if slug(own) != slug(name):
            print(f"note: {doc.ref} speaks in {own!r}, by its doc, and this line is in {name!r}")
        return
    if "voice" not in doc.data:
        said = list(doc.data.items())
        n = next((n for n, (key, _) in enumerate(said) if key in ("assets", "states")), len(said))
        if write_data(doc, dict([*said[:n], ("voice", name), *said[n:]])):
            print(f"its voice, {name!r}, is in {doc.path.relative_to(root)}")


def keep_profile(name):
    root = project_here() or sys.exit("Run this in the project that should keep it.")
    if prof := named(name, saved_in(voices_in(root))):
        return print(f"the project has {prof['name']!r} already: {Path(prof['audio']).relative_to(root)}")
    keep(root, find_profile(name))


def steps_of(clip):
    """What the log says of how a spoken line came to be, the last step first, through each file that it's from."""
    steps, path, seen = [], clip, set()
    while path not in seen and (entry := generated_entry(path, ("voice",))):
        steps, seen = [*steps, entry], {*seen, path}
        path = next((path.parent / Path(f).name for f in entry.get("from", [])), path)
    return steps


# docqet:implements rule:real-voice-only-with-agreement
def of_a_person(steps, root):
    """Whether a line was spoken in a real person's voice, so that a voice saved from it is theirs too. None when nothing says."""
    if not any(s.get("text") for s in steps):
        return None
    said = next((s for s in steps if s.get("profile")), None)
    if not said or "consented" in said:
        return bool(said and said["consented"])
    those = [p for p in [*(saved_in(voices_in(root)) if root else []), *saved_in(VOICES)] if digest(Path(p["audio"])) == said.get("profile_sha1")]
    return any(p.get("consented") for p in those) if those else None


# docqet:implements capability:give-character-voice rule:real-voice-only-with-agreement
def create_profile(args):
    if not slug(args.name):
        sys.exit(f"{args.name!r} has no letter or number to call a voice by.")
    clip, root = Path(args.source), project_here()
    steps = steps_of(clip)
    entry = next((s for s in steps if s.get("text")), None)
    if any(s.get("filters") for s in steps):
        sys.exit(f"{clip} went through filters, and a clone of it would be poor. Save the voice from the line as it was spoken, and give the "
                 "voice those filters: voice-profile create ... --filter ...")
    if entry is None and not args.consented:
        sys.exit(f"{clip} isn't in a prompts.jsonl as made by the voice model here. Only clone voices made here, "
                 "or a real person's voice they've agreed to in writing (then pass --consented).")
    person = args.consented or of_a_person(steps, root)
    if person is None:
        sys.exit(f"Nothing here says anymore whose voice {clip} is in. If it's a real person's, and they've agreed to it in writing, pass --consented. "
                 "If not, save the voice from its audition.")
    if any(s.get("cut") for s in steps) and not args.transcript:
        sys.exit(f"{clip} is a part of a line, so pass --transcript: the exact words that are left in it.")
    transcript = args.transcript or (entry or {}).get("text")
    if not transcript:
        sys.exit("Pass --transcript: the exact words spoken in the clip.")
    if named(args.name, profiles(root)):
        sys.exit(f"A voice profile named {args.name!r} exists already; delete it first or pick another name.")
    secs = audio_seconds(clip)
    if secs is not None and not 1 <= secs <= 120:
        sys.exit(f"The clip is {secs:.1f}s; it must be 1-120 s, ideally 6-30 s.")
    VOICES.mkdir(parents=True, exist_ok=True)
    s = slug(args.name)
    audio_file = f"{s}{clip.suffix.lower()}"
    (VOICES / audio_file).write_bytes(clip.read_bytes())
    chain = layers.without_files(filters.resolved(filters.told(args.filter)))
    meta = {"name": args.name, "transcript": transcript, "audio_file": audio_file,
            "description": (entry or {}).get("voice"), **({"filters": chain} if chain else {}), "source": str(clip.resolve()),
            "consented": person, "created": datetime.date.today().isoformat()}
    (VOICES / f"{s}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"saved voice profile {args.name!r} to {VOICES / audio_file}" + (f", {secs:.1f}s" if secs else "") + (f", {through(meta)}" if chain else ""))
    if root and (d := draft_folder_of(clip)) and (doc := read(root).object(d.name)) and slug(voice_of(doc) or "") != s:
        says = shlex.quote(json.dumps({"voice": args.name}, ensure_ascii=False))
        print(f"to have {doc.ref} speak in it from now on: assetcraft change {doc.ref} {says}")


def show_profiles():
    root = project_here()
    items = profiles(root)
    for p in items:
        print(f"{p['name']}\t{p['audio']}\t{p.get('description') or ''}" + (f"\t{where(p['name'], root)}" if root else "")
              + (f"\t{through(p)}" if p.get("filters") else ""))
    if not items:
        print(f"no voice profiles in {VOICES}")


# docqet:implements capability:give-character-voice
def change_profile(args):
    """Give a saved voice other filters: the project's copy, for git, and this computer's."""
    root = project_here()
    chain = layers.without_files(filters.resolved(filters.told(args.filter)))
    places = [p for p in (named(args.name, saved_in(voices_in(root))) if root else None, named(args.name, saved_in(VOICES))) if p]
    prof = places[0] if places else find_profile(args.name, root)
    for p in places:
        meta = Path(p["meta"])
        said = {k: v for k, v in json.loads(meta.read_text()).items() if k != "filters"}
        said = {**said, "filters": chain} if chain else said
        meta.write_text(json.dumps(said, indent=2) + "\n")
    kept = ["in the project, for git" if root and p["audio"].startswith(str(voices_in(root))) else "on this computer" for p in places]
    print(f"{prof['name']!r} now goes {through({**prof, 'filters': chain}) or 'through no filters'}: {', and '.join(kept)}")
    stale = list(out_of_date(root, {**prof, "filters": chain})) if root else []
    if stale:
        print("its published lines that were made through other filters, or with sounds that were published again since, and how to make each again:")
    for name, command in stale:
        print(f"  {name}: {command}")


def delete_profile(name):
    """From this computer, and from the project too, unless something there speaks in it."""
    root = project_here()
    prof = find_profile(name, root)
    users = users_of(root, name) if root else []
    kept = named(name, saved_in(voices_in(root))) if root else None
    gone = [p for p in (named(name, saved_in(VOICES)), None if users else kept) if p]
    for p in gone:
        Path(p["audio"]).unlink(missing_ok=True)
        Path(p["meta"]).unlink(missing_ok=True)
    if gone:
        print("deleted voice profile", prof["name"])
    if kept and users:
        print(f"the project still has it, since it's the voice of {', '.join(f'object:{u}' for u in users)}")
