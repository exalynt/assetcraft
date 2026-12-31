"""What each draft in .assetcraft/drafts/ is, by prompts.jsonl, the animations and the overlays."""
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from ..animation.takes import animations, takes
from ..effects.own import CODES
from ..shared.docs import LOGGED, TYPES_OF
from ..shared.files import KINDS, NAME, digest, draft_folder_of, drafts_in, kept_here, log, repo
from ..shared.kept import home_of, record_at
from ..shared.sizes import SCENES

SOUNDS = ("sfx", "music", "voice", "sound")
PICTURES = (".png", ".webp", ".jpg", ".jpeg", ".gif")
AUDIO = (".mp3", ".opus", ".ogg", ".flac", ".wav")
LOG = "prompts.jsonl"
NO_CODE = "That's an effect's code. Publish a preview of it, from `assetcraft effect preview`: its code is kept with it."
# What a version can be called: a few words, but no / or @, which name it in `<object>/<asset>@<label>`, and not only a number, which is a frame.
LABEL = re.compile(r"(?!\d+$)[^\s/@](?:[^/@\n]{0,38}[^\s/@])?")


@dataclass(frozen=True)
class Item:
    """One draft's file, or everything an animation, an overlay or a sequence has."""
    object: str
    kind: str
    what: str
    path: Path | None = None

    def __str__(self):
        return f"{self.kind} {self.object}/{self.what}"


def logged(folder):
    """What prompts.jsonl says of each file, the last time it was made."""
    path = folder / "prompts.jsonl"
    return {e["file"]: e for line in path.read_text().splitlines() if line.strip() and "file" in (e := json.loads(line))} if path.exists() else {}


def drop_codes(folder):
    """Delete the copies of code that were kept for previews and drawings that are gone."""
    used = set()
    for name, entry in logged(folder).items():
        if (folder / name).exists():
            code = entry.get("code")  # one effect's, or the code that drew it with each file beside it that it imports
            used |= set(code) if isinstance(code, list) else {code}
    for path in [*(folder / CODES).glob("*.js"), *(folder / CODES).glob("*.py")]:
        if path.relative_to(folder).as_posix() not in used:
            path.unlink()


def stays_for_others(folder, path, log_of):
    """Whether it's only still here because another draft is made from it: what it was for is published, or was thrown away."""
    sha1 = log_of.get(path.name, {}).get("stays")
    return bool(sha1) and digest(path) == sha1


def to_look_at(path, log_of):
    """Whether a file only shows something to the user, and isn't a version the game could have."""
    entry = log_of.get(path.name) or {}
    if not entry and path.stem.endswith("-sheet") and log_of.get(path.name.replace("-sheet.", "."), {}).get("kind") == "effect":
        return True
    return only_shows(entry, path.stem)


def only_shows(entry, stem):
    return bool(entry.get("preview") or entry.get("join") or entry.get("kind") == "scroll" or re.search(r"-choices(-\d+)?$", stem))


def what_of(entry, stem):
    """The asset that a logged file is a version of."""
    kind = LOGGED.get(entry["kind"], entry["kind"]) if "kind" in entry else None
    # Before these had a `what`, the name of the file was all there was.
    return entry.get("what") or re.sub(r"-\d+$" if kind == "effect" else r"-s\d+(-\d+)?$", "", stem)


def letter(n):
    """A, B, ... Z, AA, AB and so on."""
    return (letter(n // 26 - 1) if n >= 26 else "") + chr(ord("A") + n % 26)


def labels(folder):
    """What each version is called, by its file's name: what it was called since, or else a letter by when it was first made, which it keeps,
    so that the others keep theirs when one goes. A letter that another is called by then is left out. Only the drafts' log has them, so they're
    of this computer, and go when the drafts do."""
    path = folder / LOG
    lines = [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []
    first, given, counted, asset = {}, {}, {}, {}
    for e in lines:
        if "label" in e and "for" in e:
            given[e["for"]] = e["label"]
        elif (name := e.get("file")) and name not in first and not e.get("stays") and not only_shows(e, Path(name).stem):
            what = asset[name] = what_of(e, Path(name).stem)
            taken, n = {label.casefold() for file, label in given.items() if asset.get(file) == what}, counted.get(what, 0)
            while letter(n).casefold() in taken:
                n += 1
            first[name], counted[what] = letter(n), n + 1
    return first | given


def made_from_version(folder, name, log_of, names):
    """The label of the other version of the same asset that this one was made from, such as one that was touched up, if it's still there."""
    entry = log_of.get(name, {})
    what = what_of(entry, Path(name).stem) if entry else None
    for source in entry.get("from") or []:
        path = (folder.parents[2] / str(source)).resolve()  # it's said from the project's folder, which a command runs in
        other = path.name
        if path.parent == folder.resolve() and other != name and other in names and path.is_file() and what_of(log_of.get(other, {}), Path(other).stem) == what:
            return names[other]
    return None


def relabel(root, text, label):
    """Call a version something else, which it's named by from then on, wherever it's shown."""
    label = " ".join(label.split())
    if not LABEL.fullmatch(label):
        sys.exit("A label is a few words, up to 40 letters, without / or @, and not only a number, such as \"big ears\".")
    item = find(root, text)
    if item.kind in ("animation", "overlay", "sequence"):
        sys.exit(f"{item} has only one draft at a time, so there's nothing to tell it from.")
    folder = item.path.parent
    names = labels(folder)
    others = [i.path.name for i in items(root, item.object) if (i.kind, i.what) == (item.kind, item.what) and i.path and i.path != item.path]
    if any(names.get(o, "").casefold() == label.casefold() for o in others):
        sys.exit(f"Another version of {item.object}/{item.what} is called {label} already.")
    if names.get(item.path.name) != label:
        log(folder, {"for": item.path.name, "label": label})
    print(f"{item.object}/{item.what}@{label}")


def type_of(root, item):
    """Which of the docs' types it is, as far as that can be told. Its doc can say better."""
    if item.kind != "picture":
        return TYPES_OF[item.kind][0]
    entry = logged(drafts_in(root) / item.object).get(item.path.name, {})
    if entry.get("type"):  # one from elsewhere can be any of them
        return entry["type"]
    made = entry.get("kind")
    if made == "ui":
        return "ui"
    return "backdrop" if made in ("repeat", "scroll") or Image.open(item.path).size in SCENES else "sprite"


def overlays_of(object):
    """Each one's name, and the still picture that it's on, if it isn't on the animations."""
    return {p.parent.name: json.loads(p.read_text()).get("on") for p in sorted((kept_here("overlays", repo()) / object).glob("*/settings.json"))}


def items(root, object):
    """What each of an object's drafts is. A file that can't be told, such as a sequence's YAML, isn't here."""
    folder = drafts_in(root) / object
    log_of, moves = logged(folder), animations(object)
    worn = {f"{m}-{o}": o for o, on in overlays_of(object).items() for m in ([on] if on else moves)} | {f"{object}-{o}": o for o in overlays_of(object)}
    found = []
    for path in sorted(p for p in folder.glob("*") if p.is_file() and p.name != LOG):
        if stays_for_others(folder, path, log_of):
            continue
        base = path.stem.removesuffix("-sheet") if path.suffix == ".webp" else path.stem
        entry = log_of.get(path.name) or log_of.get(f"{base}.webp")
        if path.suffix == ".webp" and base in moves:
            kind, what = "animation", base
        elif path.suffix in (".webp", ".json") and base in worn:
            kind, what = "overlay", worn[base]
        elif entry:
            kind, what = LOGGED.get(entry["kind"], entry["kind"]), what_of(entry, path.stem)
        elif path.suffix.lower() in PICTURES:
            # An animation that isn't from here, beside its sheet, is one thing.
            kind, what = "picture", base if (folder / f"{base}.webp").exists() else re.sub(r"-choices(-\d+)?$", "", path.stem)
        elif path.suffix.lower() in AUDIO:
            kind, what = "sound", path.stem
        elif path.suffix == ".js" and "export const meta" in path.read_text():
            kind, what = "effect", path.stem  # the code of one of the game's own
        else:
            continue
        found.append(Item(object, kind, what, path))
    # Its clip is enough, when its files are gone. A published one's was made again from what's kept of it.
    found += [Item(object, "animation", m) for m in moves if takes(f"{object}/{m}") and not home_of(root, object, "animation", m).is_dir()
              and not any(i.kind == "animation" and i.what == m for i in found)]
    return found


# docqet:implements rule:several-versions-need-one-named
def find(root, text, kind=None):
    """The one asset that's meant, by its name or by one of its files."""
    path = Path(text)
    if path.suffix == ".js":
        sys.exit(NO_CODE)
    if path.is_file():
        path = path.resolve()
        if not draft_folder_of(path):
            sys.exit(f"{text} isn't in .assetcraft/drafts/<object>/, so it isn't one of the drafts.")
        item = next((i for i in items(root, path.parent.name) if i.path == path), None) or sys.exit(f"{text} isn't something to publish.")
        if to_look_at(path, logged(path.parent)):
            sys.exit(f"{path.name} is only to look at. Publish the one it shows: `assetcraft show {item.object}/{item.what}` has its files.")
        return item
    if "@" in text and NAME.fullmatch(text.partition("@")[0]):
        return by_label(root, *text.partition("@")[::2], kind)
    if not NAME.fullmatch(text):
        sys.exit(f"There's no file {text}. It's one of the drafts in .assetcraft/drafts/, its <object>/<asset>@<label>, or a name such as troll/club.")
    object, what = text.split("/")
    hits = [i for i in items(root, object) if i.what == what and kind in (None, i.kind)]
    kinds = sorted({i.kind for i in hits})
    if not hits:
        if any(record_at(root, object, k, what) for k in KINDS if kind in (None, k)):
            sys.exit(f"{text} is published, and nothing new has been made of it since.")
        sys.exit(f"There's no {text} here. `assetcraft list` has what there is.")
    if len(kinds) > 1:
        sys.exit(f"{text} is {' and '.join(kinds)}. Say which with --kind.")
    if kinds[0] in ("animation", "overlay", "sequence"):
        return Item(object, kinds[0], what)
    log_of = logged(drafts_in(root) / object)
    files = [i for i in hits if not to_look_at(i.path, log_of) and i.path.suffix != ".js"]
    if not files and any(i.path.suffix == ".js" for i in hits):
        sys.exit(NO_CODE)
    if len(files) != 1:
        names = labels(drafts_in(root) / object)
        sys.exit(f"There are {len(files)} versions of {text}. Name the one that's meant:\n  " +
                 "\n  ".join(f"{text}@{names[i.path.name]}" if i.path.name in names else str(i.path.relative_to(root)) for i in files))
    return files[0]


def by_label(root, name, label, kind=None):
    """The version of an asset that's called this, or whose file is."""
    object, what = name.split("/")
    folder = drafts_in(root) / object
    log_of, names = logged(folder), labels(folder)
    hits = [i for i in items(root, object) if i.what == what and kind in (None, i.kind) and i.path and not to_look_at(i.path, log_of)
            and i.path.suffix != ".js"]
    if not hits:
        sys.exit(f"{name} has no drafts. `assetcraft list` has what there is.")
    said = " ".join(label.split()).casefold()
    found = [i for i in hits if names.get(i.path.name, "").casefold() == said] or [i for i in hits if i.path.stem == label]
    if len(found) != 1:
        sys.exit(f"{name} has no version called {label}. There are: " + ", ".join(names.get(i.path.name, i.path.stem) for i in hits))
    return found[0]
