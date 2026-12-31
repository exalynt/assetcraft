"""A project's own code that draws its art: <object>/<name>.py among the drafts, which `assetcraft draw` runs, and `assetcraft.draw` is for.

What the code makes goes through `assetcraft.draw`, which keeps it until the code is done, and only then writes it, with a line in the log that says
which code made it, what it read and what it was run with. A copy of the code, and of the files beside it that it imports, is kept in `.code/`
among the drafts, so changing the code later changes nothing that was made. Once something is published, that copy is kept with it for git,
and `assetcraft draw <object>/<asset>` puts it back among the drafts, to change and to run again. Code that was put back only runs once it's asked for by
its own name, since it can come from anybody's repository, and it can do all that the user can.
"""
import ast
import hashlib
import os
import re
import runpy
import shlex
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from ..animation.takes import animations
from ..effects.own import CODES
from ..pictures.add import TYPES, place_for
from ..pictures.drawing import image, pixels
from ..shared.files import NAME, asset_folder, digest, draft_folder_of, drafts_in, log, repo
from ..shared.kept import record_at, records, source_file

CODE = (".py", ".yaml", ".yml")  # code that draws, or a rig of `assetcraft parts`
WIDEST = 4096  # pixels across: any GPU takes a picture this wide, and a .webp can be no wider than 16383
SHA = re.compile(r"-[0-9a-f]{10}(?=\.\w+$)")
NOW = None  # the code that's running


class Run:
    def __init__(self, root, script, args, read=()):
        self.root, self.script, self.args = root, script, list(args)
        self.folder, self.object = script.parent, script.parent.name
        files = modules_of(script) if script.suffix == ".py" else [script]  # a rig is one file
        self.sources = [(p, p.read_bytes()) for p in files]  # as they were when it started
        self.code = None
        self.read, self.used, self.made = list(read), [], {}


def modules_of(script):
    """The code and each file beside it that it imports, and those that they import, the code first."""
    found, todo = [], [script.resolve()]
    while todo:
        path = todo.pop(0)
        if path in found:
            continue
        found.append(path)
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and not node.level and node.module else []
            todo += [p for n in names if (p := path.parent / f"{n.split('.')[0]}.py").is_file()]
    return found


def snapshot(folder, sources):
    """A copy of each in `.code/`, by its name and what's in it, and where those are in the folder."""
    (folder / CODES).mkdir(exist_ok=True)
    kept = []
    for path, data in sources:
        place = Path(CODES) / f"{path.stem}-{hashlib.sha1(data).hexdigest()[:10]}{path.suffix}"
        if not (folder / place).is_file():
            (folder / place).write_bytes(data)
        kept.append(place.as_posix())
    return kept


def original(name):
    """What a kept copy was called."""
    return SHA.sub("", Path(name).name)


def now():
    return NOW or sys.exit("This only works in code that `assetcraft draw <object>/<name>.py` runs.")


# ---------------------------------------------------------------- what the code reads

def draft(name):
    """A picture among the object's drafts, by its name there."""
    run = now()
    path = (run.folder / name).resolve()
    if not path.is_file() or path.parent != run.folder:
        sys.exit(f"There's no {name} among the drafts of {run.object}. A file the code reads is beside it, so that it's kept with what it makes.")
    if path.name not in run.read:
        run.read.append(path.name)
    return Image.open(path).convert("RGBA")


def published(root, name):
    """A published asset's picture, and how its sheet is cut and timed, if it is one."""
    from ..canvas.game import finished_moves, published_of
    from ..canvas.shown import shown
    from ..project.assets import all_of

    if not NAME.fullmatch(name):
        sys.exit(f"{name} isn't a name, such as troll/club.")
    object, what = name.split("/")
    asset = next((a for o in all_of(root)[1] if o.id == object for a in o.assets if a.id == what and a.published), None)
    if not asset:
        sys.exit(f"{name} isn't published. The code can read what's published, and pictures beside it among the drafts with `draw.draft`.")
    path, facts, _ = next(published_of(root, asset, finished_moves(root, object)))
    return path, (shown(path, facts) or {}).get("picture")


def frames(name):
    """Each frame of a published asset, as it's played: the picture, and how many ms it's shown. A still picture is one frame."""
    run = now()
    path, p = published(run.root, name)
    if name not in run.used:
        run.used.append(name)
    whole = Image.open(path).convert("RGBA")
    if not p or not p["steps"]:
        return [(whole, 100)]
    w, h, cols = p["w"], p["h"], p["cols"]
    from ..canvas.shown import REST

    steps = [list(s) for s in p["steps"]]
    if not p.get("loop"):
        steps[-1][1] -= REST  # what the canvas adds after it, to show where it starts again
    return [(whole.crop((cell % cols * w, cell // cols * h, cell % cols * w + w, cell // cols * h + h)), ms) for cell, ms in steps]


def picture(name, frame=None):
    """A published picture, or one frame of a published sheet, counted from 0 as it's played."""
    if frame is None:
        run = now()
        if name not in run.used:
            run.used.append(name)
        return Image.open(published(run.root, name)[0]).convert("RGBA")
    found = frames(name)
    if not 0 <= frame < len(found):
        sys.exit(f"{name} has {len(found)} frames, counted from 0, so it has no frame {frame}.")
    return found[frame][0]


# ---------------------------------------------------------------- what it makes

def make(name, frames, ms=None, loop=False, type=None, origin=None, over=None, columns=None, spots=None):
    """Keep one asset that the code made, to write once it's done."""
    run = now()
    what = name.split("/")[-1] if "/" in name else name
    if "/" in name and name.split("/")[0] != run.object:
        sys.exit(f"{name} is another object's. What {run.script.name} makes is {run.object}'s, so that its code is kept with it.")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", what):
        sys.exit(f"{what} isn't an asset's name, such as fly or fly-hurt-1.")
    if type is not None and type not in TYPES:
        sys.exit(f"{type} isn't one of {', '.join(TYPES)}.")
    if what in run.made:
        sys.exit(f"The code makes {run.object}/{what} twice.")
    if what in animations(run.object):
        sys.exit(f"{run.object}/{what} is an animation that was made with Wan. Give this one another name.")
    sheet = isinstance(frames, (list, tuple))
    pictures = [image(f) for f in frames] if sheet else [image(frames)]
    if not pictures:
        sys.exit(f"{run.object}/{what} has no frames.")
    if len({p.size for p in pictures}) > 1:
        sys.exit(f"The frames of {run.object}/{what} aren't all of one size: {sorted({p.size for p in pictures})}.")
    facts = None
    if sheet:
        times = [ms] * len(pictures) if isinstance(ms, (int, float)) else list(ms or [])
        if len(times) != len(pictures) or min(times, default=0) < 1:
            sys.exit(f"{run.object}/{what} has {len(pictures)} frames, so it needs `ms`: one time for all of them, or one for each.")
        w, h = pictures[0].size
        facts = {"w": w, "h": h, "frames": len(pictures), "ms": int(times[0]) if len(set(times)) == 1 else [int(t) for t in times], "loop": bool(loop)}
        if origin is not None:
            facts |= {"origin": [int(v) for v in origin], "own": [0, 0, w, h]}
    elif ms or loop or origin is not None:
        sys.exit(f"{run.object}/{what} is one picture, so it has no `ms`, `loop` or `origin`.")
    type = type or ("animation" if sheet else "sprite")
    if origin is not None and type != "effect":
        sys.exit("`origin` is only for an effect.")
    if over is not None and not sheet:
        sys.exit("`over` is for a sheet that goes over an animation, frame for frame.")
    if spots and not all(len(where) == len(pictures) for where in spots.values()):
        sys.exit(f"Each spot of {run.object}/{what} needs a place for each of its {len(pictures)} frames.")
    run.made[what] = {"pictures": pictures, "facts": facts, "type": type, "over": over, "columns": columns, "spots": spots}


def laid_out(pictures, columns=None):
    w, h = pictures[0].size
    cols = min(len(pictures), columns or max(1, WIDEST // w))
    out = Image.new("RGBA", (w * cols, h * -(-len(pictures) // cols)))
    for i, p in enumerate(pictures):
        out.paste(p, (i % cols * w, i // cols * h))
    return out


def same_as_published(root, object, what, picture, facts):
    """Whether the code drew it as it's published already: the same pixels, cut and timed the same way."""
    if not (record := record_at(root, object, "picture", what)):
        return False
    step = (record.get("recipe") or [{}])[0]
    if step.get("kind") != "drawn" or step.get("sheet") != facts or not record["finished"]:
        return False
    finished = root / next(iter(record["finished"]))
    return finished.is_file() and np.array_equal(pixels(finished), pixels(picture))


def write(run):
    """Everything it made, as drafts, but for what's published as it is."""
    for what, m in run.made.items():
        if f"{run.object}/{what}" in run.used:
            sys.exit(f"{run.object}/{what} is drawn from what's published of it, so drawing it again would change it again. Put the picture it "
                     f"starts from beside the code, under another name, and read that with draw.draft.")
        if m["over"] and (under := run.made.get(m["over"])) and under["facts"] and under["facts"]["frames"] != m["facts"]["frames"]:
            sys.exit(f"{what} goes over {m['over']}, frame for frame, and has {m['facts']['frames']} frames to its {under['facts']['frames']}.")
    made, kept = [], []
    for what, m in run.made.items():
        picture = laid_out(m["pictures"], m["columns"]) if m["facts"] else m["pictures"][0]
        if same_as_published(run.root, run.object, what, picture, m["facts"]):
            kept.append(what)
            continue
        folder = asset_folder(run.object)
        run.code = run.code or snapshot(folder, run.sources)
        with tempfile.TemporaryDirectory() as tmp:
            made_now = Path(tmp) / "made.png"
            picture.save(made_now, optimize=True)
            to = place_for(folder, what, "-sheet.png" if m["facts"] else ".png", made_now)
            if not to.exists():
                shutil.copyfile(made_now, to)
        entry = {"kind": "drawn", "what": what, "type": m["type"], "file": to.name, "code": run.code, "from": run.read, "uses": run.used,
                 "args": run.args, "sheet": m["facts"], "over": m["over"], "spots": m["spots"]}
        log(folder, {k: v for k, v in entry.items() if v not in ([], None)} | {"code": run.code})
        f = m["facts"]
        made.append((to, f"{f['frames']} frames of {f['w']}x{f['h']}" if f else "x".join(map(str, picture.size))))
    return made, kept


# ---------------------------------------------------------------- running it

def script_of(root, text):
    """The code that's meant: a file among the drafts, by its path or as <object>/<name>.py."""
    path = Path(text)
    for p in (path, drafts_in(root) / text):
        if p.suffix in CODE and p.is_file() and draft_folder_of(p.resolve()):
            return p.resolve()
    if path.suffix in CODE:
        sys.exit(f"There's no {text} among the drafts. Code that draws is .assetcraft/drafts/<object>/<name>.py, and what it makes is that object's.")
    return None


def bring_back(root, name):
    """The newest code that was published with what this was drawn by, among the drafts again, with the files it read. Returns the code and
    what it was run with, and whether any code was put back."""
    object, what = name.split("/")
    step = ((record_at(root, object, "picture", what) or {}).get("recipe") or [{}])[0]
    if step.get("kind") != "drawn":
        sys.exit(f"{name} isn't published as drawn by code. `assetcraft show {name}` says how it was made.")
    script = original(step["code"][0])
    found = []  # every published one drawn by code of that name, the newest first
    for record in records(root, object, "picture"):
        s = (record.get("recipe") or [{}])[0]
        if s.get("kind") == "drawn" and original(s["code"][0]) == script:
            found.append((record.get("published", ""), record["name"] == name, record, s))
    _, _, kept, step = max(found, key=lambda f: f[:2])
    folder, back = asset_folder(object), False
    for name_there in [*step["code"], *step.get("from", [])]:
        source, to = source_file(root, kept, Path(name_there).name), folder / original(name_there)
        if not source.is_file():
            sys.exit(f"{source.relative_to(root)} isn't there, so the code can't be put back.")
        if to.is_file() and digest(to) != digest(source):
            sys.exit(f"{to.relative_to(root)} is among the drafts already, and isn't what {name} was drawn with. Move it away, or run it: "
                     f"assetcraft draw {object}/{to.name}")
        if not to.is_file():
            shutil.copyfile(source, to)
            print("put back:", to.relative_to(root))
            back = back or to.suffix == ".py"
            if to.suffix not in CODE:  # only there for the code to read, and no draft of its own
                log(folder, {"kind": "added", "what": to.stem, "file": to.name, "stays": digest(to)})
    return folder / script, step.get("args", []), back


# docqet:implements capability:draw-with-own-code
# docqet:gap gap:drawing-code-is-not-confined
def run(a):
    global NOW
    root = repo()
    script = script_of(root, a.code)
    args = a.args or []
    if not script:
        if not NAME.fullmatch(a.code):
            sys.exit(f"{a.code} is code that draws, <object>/<name>.py among the drafts, or the name of something it drew, such as robot/fly.")
        script, said, back = bring_back(root, a.code)
        args = args or said
        if back:
            return print("It wasn't run: this code came with the project, and it can do anything on this computer that you can. Read it, and then run it:\n"
                         f"  assetcraft draw {shlex.join([f'{script.parent.name}/{script.name}', *args])}")
    if script.suffix != ".py":
        from types import SimpleNamespace

        from ..pictures.parts import Rig
        from ..pictures.parts import make as make_rig
        return make_rig(Rig(script), None, SimpleNamespace(out=None, scale=5))
    NOW = Run(root, script, args)
    here, path, argv, bytecode = Path.cwd(), list(sys.path), list(sys.argv), sys.dont_write_bytecode
    sys.dont_write_bytecode = True  # no __pycache__ among the drafts
    os.chdir(NOW.folder)
    sys.path.insert(0, str(NOW.folder))
    sys.argv = [str(script), *args]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            print(f"{script.name} stopped: {e.code}" if isinstance(e.code, str) else f"{script.name} stopped with {e.code}. Nothing was written.",
                  file=sys.stderr)
            sys.exit(1)
    except Exception:  # the project's own code: what went wrong in it is for whoever wrote it
        lines = traceback.format_exc().splitlines()[1:]
        sys.exit("\n".join([f"{script.name} stopped with an error, so nothing was written:", *lines]))
    finally:
        os.chdir(here)
        sys.path[:], sys.argv[:], sys.dont_write_bytecode = path, argv, bytecode
    if not NOW.made:
        return print(f"{script.name} made nothing that assetcraft knows of. What it makes goes through draw.sprite, draw.animation and the rest.")
    made, kept = write(NOW)
    for path, facts in made:
        print(path.relative_to(root), facts)
    if kept:
        print(f"the same as what's published, so not a draft: {', '.join(kept)}")
    if made:
        print(f"to look at one: assetcraft look {NOW.object}/{made[0][0].stem.removesuffix('-sheet')}")

