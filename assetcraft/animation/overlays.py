"""An object's overlays: which there are, what each goes on, and what's asked for of one. `overlay.py` makes one for animations, and `still.py` for a
still picture."""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

from ..shared.files import drafts_in, kept_here, repo
from ..shared.kept import home_of, homes
from . import still
from .overlay import looks, make, moves_of, origins
from .takes import animations

KINDS = ("paint", "attach", "point")


def made_for(character, o):
    """What an overlay with these settings goes on, as that is now, for `made.json`."""
    return still.look(character, o["on"]) if o.get("on") else looks(moves_of(character))


def files_of(character, what):
    """What one overlay has in the drafts, whichever animations there are now, and the folder it's made again from."""
    folder, work = drafts_in(repo()) / character, kept_here("overlays", repo()) / character / what
    moves = set(animations(character)) | (set(json.loads((work / "made.json").read_text())) if (work / "made.json").is_file() else set())
    names = [f"{move}-{what}{end}" for move in sorted(moves) for end in (".webp", "-sheet.webp")] + [f"{character}-{what}.json"]
    return [p for p in (*(folder / name for name in names), work) if p.exists()]


def back_to_drafts(character, what):
    """The settings and the art of one that's published, to change it or make it again."""
    work, kept = kept_here("overlays", repo()) / character / what, home_of(repo(), character, "overlay", what)
    if (work / "settings.json").exists() or not (kept / "settings.json").is_file():
        return
    o = json.loads((kept / "settings.json").read_text())
    work.mkdir(parents=True, exist_ok=True)
    for art in o["art"]:
        shutil.copyfile(kept / art, work / art)
    (work / "settings.json").write_text(json.dumps({**o, "art": [str(work / art) for art in o["art"]]}, indent=1))
    if o["art"]:
        print(f"{character}/{what} is being worked on again. Its art, to change:", ", ".join(str(work / art) for art in o["art"]))


# docqet:implements rule:outdated-art-is-told
def on_another(character, id):
    """The overlays on a still picture, published or not, that were made for another version of it."""
    places = [*(kept_here("overlays", repo()) / character).glob("*/made.json"), *(d / "made.json" for d in homes(repo(), character, "overlay", "made.json"))]
    those = [p for p in places if json.loads(p.with_name("settings.json").read_text()).get("on") == id]
    return sorted({p.parent.name for p in those if json.loads(p.read_text()) != still.look(character, id)})


# docqet:implements rule:outdated-art-is-told
def out_of_date(character, moves):
    """The published overlays that were made for other animations than there are now, or for another still picture."""
    return [p.parent.name for p in (d / "settings.json" for d in homes(repo(), character, "overlay", "settings.json"))
            if not (made := p.with_name("made.json")).is_file()
            or json.loads(made.read_text()) != (made_for(character, o) if (o := json.loads(p.read_text())).get("on") else looks(moves))]


# ---------------------------------------------------------------- what's asked for

def position(text, option):
    if not re.fullmatch(r"\d+,\d+", text):
        sys.exit(f"{option} is x,y in pixels, such as 63,45.")
    return [int(v) for v in text.split(",")]


def settings(path, a):
    """What was asked for before, with what's asked for now."""
    kind = next((k for k in KINDS if getattr(a, k)), None)
    before = json.loads(path.read_text()) if path.exists() else {}
    if kind:
        o = {"kind": kind, "art": [], "at": None, "grip": None, "behind": False, "upright": False}
        if kind == "point":
            o["at"] = position(a.point, "--point")
        else:
            o["art"] = [str(Path(p).resolve()) for p in getattr(a, kind)]
    elif before:
        o = before
    else:
        sys.exit(f"There's no overlay {a.what} yet. Give it --paint, --attach or --point.")
    given = {"at": a.at and position(a.at, "--at"), "grip": a.grip and position(a.grip, "--grip"), "behind": a.behind, "upright": a.upright}
    given = {k: v for k, v in given.items() if v is not None}
    if given and o["kind"] != "attach":
        sys.exit(f"--{next(iter(given))} is only for --attach.")
    o.update(given)
    if o["kind"] == "attach" and not o["at"]:
        sys.exit("--attach needs --at x,y: the spot of start.png it sits on.")
    if on := a.on or before.get("on"):  # it stays on the picture that it was on
        o["on"] = on
    return o


# docqet:implements capability:put-art-on-character capability:follow-spot
def overlay_all(a):
    if not (m := re.fullmatch(r"([a-z0-9-]+)(?:/([a-z0-9-]+))?", a.what)):
        sys.exit("It's <character>/<overlay>, such as wrecker/hat, or only <character>.")
    character, what = m.groups()
    work = kept_here("overlays", repo()) / character
    moves = moves_of(character)
    if a.remove:
        if not what or not (work / what / "settings.json").exists():
            sys.exit(f"There's no overlay {a.what}.")
        for path in files_of(character, what):
            shutil.rmtree(path) if path.is_dir() else path.unlink()
        return print(f"removed {a.what}")
    if a.on and not what:
        if any(getattr(a, k) for k in (*KINDS, "at", "grip")):
            sys.exit(f"Give the overlay a name, such as {character}/hat.")
        return still.start_picture(character, a.on)
    if what:
        back_to_drafts(character, what)
        file = work / what / "settings.json"
        if not file.exists() and what in animations(character):
            sys.exit(f"{character}/{what} is an animation already. Call the overlay something else.")
        before = json.loads(file.read_text()).get("on") if file.exists() else a.on
        wanted = {what: settings(file, a)}
        if before != wanted[what].get("on"):  # nothing of it is on the one from before anymore
            for path in files_of(character, what):
                if path.is_file():
                    path.unlink()
    else:
        if any(getattr(a, k) for k in (*KINDS, "at", "grip")) or a.behind is not None or a.upright is not None:
            sys.exit(f"Give the overlay a name, such as {character}/hat.")
        for old in out_of_date(character, moves):
            back_to_drafts(character, old)
        wanted = {d.parent.name: json.loads(d.read_text()) for d in sorted(work.glob("*/settings.json"))}
    stills = {name: o for name, o in wanted.items() if o.get("on")}
    if not moves and (not stills or len(stills) < len(wanted)):
        sys.exit(f"{character} has no animations made here. `assetcraft animate list` has what there is. For a still picture, say which with --on.")
    for on in dict.fromkeys(o["on"] for o in stills.values()):
        still.start_picture(character, on)
    for name, o in stills.items():
        still.make(character, name, o)
    if not moves or what and stills:
        return
    work.mkdir(parents=True, exist_ok=True)
    Image.fromarray(moves[0][3]).save(work / "start.png")
    print("start.png, to draw on or to read positions off:", work / "start.png")
    if not wanted:
        return print(f"{character} has no overlays to make again")
    done = origins(moves)
    for name, o in wanted.items():
        if name not in stills:
            make(character, name, o, moves, done)
