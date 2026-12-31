"""How one file is shown: a sheet at its true size with the time of each frame, or a sound with its waveform."""
import json
import os

import numpy as np
from PIL import Image

from ..animation.takes import TICK, kept_order
from ..game.made import AUDIO, PICTURES
from ..shared.files import HOME, kept_here, name_here
from ..shared.sizes import SIZES
from ..sound.samples import read

COLORS = 64  # a picture with more isn't finished pixel art, or has glows, so its colors say nothing
BARS = 60  # in a waveform
REST = 600  # ms that something which plays once stays still before it plays again, so each time is clear


KNOWN = {}  # what's worked out of each file that's shown, by its path: its time and size then, and what it was
WRITTEN = {}  # what was last kept of KNOWN, by the file it's kept in


def known_file(root):
    """Where the canvas keeps KNOWN between one start and the next, since it takes seconds to decode each sound again."""
    return HOME / "canvas" / f"{name_here(root)}.shown.json"


def recall(root):
    try:
        KNOWN.update(said := json.loads(known_file(root).read_text()))
        WRITTEN[known_file(root)] = said
    except (OSError, ValueError):  # there's none yet, or it was being written
        pass


def keep(root, files):
    """What's known of these files, and of no others, for the next start. What's known of the others is forgotten."""
    said = {name: KNOWN[name] for name in sorted(str(root / f) for f in files) if name in KNOWN}
    KNOWN.clear()
    KNOWN.update(said)
    path = known_file(root)
    if WRITTEN.get(path) == said:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".new").write_text(json.dumps(said))
    os.replace(path.with_suffix(".new"), path)
    WRITTEN[path] = said


def worked_out(path, work):
    """What `work` says of a file, worked out again only once it changed."""
    at = path.stat()
    stamp, had = [at.st_mtime_ns, at.st_size], KNOWN.get(str(path))
    if had and had[0] == stamp:
        return had[1]
    KNOWN[str(path)] = [stamp, found := list(work(path))]
    return found


def picture_of(path):
    """Its size and its colors, the most used first."""
    a = np.asarray(Image.open(path).convert("RGBA"))
    rgb = a[a[..., 3] >= 128][:, :3].astype(np.uint32)
    found, count = np.unique(rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2], return_counts=True)
    colors = [f"#{c:06x}" for c in found[np.argsort(-count, kind="stable")]] if len(found) <= COLORS else []
    return a.shape[1], a.shape[0], colors


def sound_of(path):
    sound, rate = read(path)
    parts = np.array_split(np.abs(sound).max(1), BARS)
    tops = np.array([p.max() if len(p) else 0 for p in parts])
    return round(len(sound) / rate, 2), [round(float(t), 2) for t in tops / max(tops.max(), 1e-6)]


def steps_of(facts):
    """Each frame that's shown, and for how many ms."""
    ms = facts["ms"] if isinstance(facts["ms"], list) else [facts["ms"]] * facts["frames"]
    steps = facts.get("steps") or list(zip(range(facts["frames"]), ms))
    if not facts.get("loop"):
        steps = [*steps[:-1], (steps[-1][0], steps[-1][1] + REST)]
    return [list(s) for s in steps]


def animation_facts(folder):
    """What's needed to play an animation's sheet, from the settings of its take, or of what's kept of it."""
    s = json.loads((folder / "settings.json").read_text())
    order = kept_order(s)
    return {"w": s["size"], "h": s["size"], "frames": len(order), "ms": TICK, "loop": s["kind"] == "loop",
            "steps": [(order.index(f), t * TICK) for f, t in s["plan"]], "drawn": [f for f, _ in s["plan"]]}


def take_of(root, name):
    """The folder of the take that's being worked on."""
    folder = kept_here("takes", root) / name
    numbers = sorted(int(p.parent.name) for p in folder.glob("[0-9]*/settings.json"))
    current = folder / "current"
    number = int(current.read_text()) if current.is_file() else numbers[-1] if numbers else None
    return folder / str(number) if number in numbers else None


def worn_facts(facts, width):
    """An overlay's sheet has the frames of the animation it's on. They're bigger when it sticks out."""
    side = next((s for s in SIZES if min(facts["frames"], 2048 // s) * s == width), None)
    return facts | {"w": side, "h": side} if side else None


# docqet:gap gap:cue-fits-one-version
def cues_of(cues, facts, steps):
    """When each moment that the doc names comes, in ms: the frame's number is the one in an animation's frames.png, or counted from 0."""
    found = {}
    for name, frame in (cues if isinstance(cues, dict) else {}).items():
        drawn = facts.get("drawn", range(facts.get("frames") or len(steps)))
        if not isinstance(frame, int) or frame > max(drawn, default=-1):
            continue
        if tick := facts.get("tick"):  # a sequence's, whose frames are all as long
            found[name] = frame * tick
        else:
            found[name] = sum(ms for f, (_, ms) in zip(drawn, steps) if f < frame)
    return found


# docqet:implements rule:close-look-numbers-can-be-used
def numbers_of(facts, steps):
    """What a doc calls each frame that's shown, which is what a cue names it by. See `cues_of`."""
    if tick := facts.get("tick"):
        return [round(sum(ms for _, ms in steps[:n]) / tick) for n in range(len(steps))]
    return list(facts.get("drawn", range(len(steps))))[:len(steps)]


def cue_at(item, number):
    """When the frame with this number comes, in one of the files as the page has it."""
    return sum(ms for n, (_, ms) in zip(item.get("numbers", []), item.get("picture", {}).get("steps", [])) if n < number)


def guessed(width, height, fps):
    """For an effect from before its sheet's facts were kept: frames in one row, if that's what it can be."""
    if height in SIZES and width % height == 0 and fps:
        return {"w": height, "h": height, "frames": width // height, "ms": round(1000 / fps), "loop": True}
    return None


def shown(path, facts=None):
    """What the page needs to show a file, or None for one it can't. `facts` can be a function of the picture's size."""
    if path.suffix.lower() in AUDIO:
        seconds, wave = worked_out(path, sound_of)
        return {"sound": {"seconds": seconds, "wave": wave}, "colors": []}
    if path.suffix.lower() not in PICTURES:
        return None
    width, height, colors = worked_out(path, picture_of)
    facts = facts(width, height) if callable(facts) else facts
    if facts and (width < facts["w"] or height < facts["h"]):
        facts = None  # it isn't the sheet that these are for
    if not facts:
        return {"picture": {"w": width, "h": height, "cols": 1, "rows": 1, "steps": []}, "colors": colors}
    # An overlay's versions are one under the other, so it can have more rows than one of them takes.
    picture = {"w": facts["w"], "h": facts["h"], "cols": width // facts["w"], "rows": height // facts["h"], "steps": steps_of(facts),
               "loop": bool(facts.get("loop"))}
    return {"picture": picture, "colors": colors, **{k: facts[k] for k in ("own", "origin") if k in facts}}
