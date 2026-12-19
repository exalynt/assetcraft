"""What each file in .assets/ is, by prompts.jsonl, the animations and the overlays."""
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from ..animation import overlay
from ..animation.takes import WORK, takes
from ..effects.own import CODES
from ..shared.files import repo

KINDS = ("animation", "overlay", "scene", "picture", "effect", "sfx", "music", "voice", "sound")  # sound: nothing says how it was made
SOUNDS = ("sfx", "music", "voice", "sound")
LOGGED = dict.fromkeys(("image", "pixelate", "cutout", "repeat", "scroll", "ui"), "picture")  # the others are called the same in prompts.jsonl
PICTURES = (".png", ".webp", ".jpg", ".jpeg", ".gif")
AUDIO = (".mp3", ".opus", ".ogg", ".flac", ".wav")
OURS = ("prompts.jsonl", "plan.md")
NO_CODE = "That's an effect's code. Accept a preview of it, from `assetcraft effect preview`: its code is kept with it."


@dataclass(frozen=True)
class Item:
    """One file in .assets/, or everything an animation, an overlay or a scene has there."""
    thing: str
    kind: str
    what: str
    path: Path | None = None

    def __str__(self):
        return f"{self.kind} {self.thing}/{self.what}"


def logged(folder):
    """What prompts.jsonl says of each file, the last time it was made."""
    path = folder / "prompts.jsonl"
    return {e["file"]: e for line in path.read_text().splitlines() if line.strip() and "file" in (e := json.loads(line))} if path.exists() else {}


def drop_codes(folder):
    """Delete the copies of effects' code that were kept for previews that are gone."""
    used = {e.get("code") for name, e in logged(folder).items() if (folder / name).exists()}
    for path in (folder / CODES).glob("*.js"):
        if path.relative_to(folder).as_posix() not in used:
            path.unlink()


def overlays_of(thing):
    return [p.parent.name for p in sorted((overlay.WORK / repo().name / thing).glob("*/settings.json"))]


def moves_of(thing):
    return [d.name for d in sorted((WORK / repo().name / thing).glob("*"))
            if re.fullmatch(r"[a-z0-9-]+", d.name) and takes(f"{thing}/{d.name}")]


def items(root, thing):
    """What each file in .assets/<thing>/ is. One that can't be told, such as a scene's YAML, isn't here."""
    folder = root / ".assets" / thing
    log_of, moves = logged(folder), moves_of(thing)
    worn = {f"{m}-{o}": o for m in moves for o in overlays_of(thing)} | {f"{thing}-{o}": o for o in overlays_of(thing)}
    found = []
    for path in sorted(p for p in folder.glob("*") if p.is_file() and p.name not in OURS):
        base = path.stem.removesuffix("-sheet") if path.suffix == ".webp" else path.stem
        entry = log_of.get(path.name) or log_of.get(f"{base}.webp")
        if path.suffix == ".webp" and base in moves:
            kind, what = "animation", base
        elif path.suffix in (".webp", ".json") and base in worn:
            kind, what = "overlay", worn[base]
        elif entry:
            kind = LOGGED.get(entry["kind"], entry["kind"])
            # Before these had a `what`, the name of the file was all there was.
            what = entry.get("what") or re.sub(r"-\d+$" if kind == "effect" else r"-s\d+(-\d+)?$", "", path.stem)
        elif path.suffix.lower() in PICTURES:
            # An animation that isn't from here, beside its sheet, is one thing.
            kind, what = "picture", base if (folder / f"{base}.webp").exists() else re.sub(r"-choices(-\d+)?$", "", path.stem)
        elif path.suffix.lower() in AUDIO:
            kind, what = "sound", path.stem
        elif path.suffix == ".js" and "export const meta" in path.read_text():
            kind, what = "effect", path.stem  # the code of one of the game's own
        else:
            continue
        found.append(Item(thing, kind, what, path))
    # Its clip or its settings are enough, when its files were cleaned away.
    found += [Item(thing, "animation", m) for m in moves if not any(i.kind == "animation" and i.what == m for i in found)]
    return found


def find(root, text, kind=None):
    """The one asset that's meant, by its name or by one of its files."""
    path = Path(text)
    if path.suffix == ".js":
        sys.exit(NO_CODE)
    if path.is_file():
        path = path.resolve()
        if path.parent.parent != root / ".assets":
            sys.exit(f"{text} isn't in .assets/<thing>/, so assetcraft didn't make it.")
        return next((i for i in items(root, path.parent.name) if i.path == path), None) or sys.exit(f"{text} isn't something to accept.")
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", text):
        sys.exit(f"There's no file {text}. It's one in .assets/, or a name such as troll/club.")
    thing, what = text.split("/")
    hits = [i for i in items(root, thing) if i.what == what and kind in (None, i.kind)]
    kinds = sorted({i.kind for i in hits})
    if not hits:
        sys.exit(f"There's no {text} here. `assetcraft accept` lists what there is.")
    if len(kinds) > 1:
        sys.exit(f"{text} is {' and '.join(kinds)}. Say which with --kind.")
    if kinds[0] in ("animation", "overlay", "scene"):
        return Item(thing, kinds[0], what)
    files = [i for i in hits if not re.search(r"-choices(-\d+)?$", i.path.stem) and i.path.suffix != ".js"]
    if not files and any(i.path.suffix == ".js" for i in hits):
        sys.exit(NO_CODE)
    if len(files) != 1:
        sys.exit(f"There are {len(files)} versions of {text}. Name the one that's accepted:\n  " + "\n  ".join(str(i.path.relative_to(root)) for i in files))
    return files[0]
