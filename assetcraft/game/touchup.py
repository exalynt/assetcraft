"""A finished picture, out to be fixed by hand, and back: in an Aseprite file if it's here, or else in a PNG. An animation's drawings are
animation/touchup.py's."""
import json
import re
import shutil
import sys
from pathlib import Path

from ..shared import aseprite
from ..shared.files import NAME, digest, draft_folder_of, drafts_in, free_name, kept_here, log, repo
from .made import items, logged, to_look_at
from .remake import reopened

MOST = 256  # colors in finished pixel art
SHEETS = ("sheet", "slices", "damage")  # what an entry says of one that's cut up when it's shown


# docqet:implements capability:touch-up-picture
def touch_up(a):
    root = repo()
    path = picture_of(root, a.what)
    work = kept_here("touchups", root) / path.parent.name / path.stem
    return bring_back(root, path, work) if a.done else hand_out(path, work, None if a.png else aseprite.find(), a.png, a.over)


def picture_of(root, what):
    """The draft that's meant, or the published one among the drafts."""
    if not NAME.fullmatch(what):
        path = Path(what).resolve()
        if not path.is_file():
            sys.exit(f"There's no file {what}. It's one of the pictures in .assetcraft/drafts/, or a name such as robot/robot.")
        if not draft_folder_of(path):
            sys.exit(f"{what} isn't in .assetcraft/drafts/<object>/. A published one goes by its name, such as robot/robot.")
        return path
    object, id = what.split("/")
    log_of = logged(drafts_in(root) / object)
    drafts = [i.path for i in items(root, object) if i.kind == "picture" and i.what == id and not to_look_at(i.path, log_of)]
    if len(drafts) > 1:
        sys.exit(f"There are {len(drafts)} versions of {what}. Name the one to touch up:\n  " + "\n  ".join(str(p.relative_to(root)) for p in drafts))
    return drafts[0] if drafts else reopened(root, what)


# docqet:implements rule:finished-art-is-true-pixels
def opened(path):
    """Its pixels, if it's finished: every one solid or empty, and few colors."""
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(path).convert("RGBA")).copy()
    if ((a[..., 3] > 0) & (a[..., 3] < 255)).any() or len(np.unique(a[a[..., 3] > 0][:, :3], axis=0)) > MOST:
        sys.exit(f"{path.name} isn't finished pixel art. Run it through `assetcraft pixelate` first, and touch up what comes out.")
    a[a[..., 3] == 0] = 0  # an empty pixel can have kept a color that nobody sees
    return a


def hand_out(path, work, program, asked, over):
    from PIL import Image

    entry = logged(path.parent).get(path.name, {})
    if any(entry.get(k) for k in SHEETS):
        sys.exit(f"{path.name} is made of several pictures by code. Touch up the one it's made from, and make it again: `assetcraft show` has which that is.")
    picture = opened(path)
    out = next((p for name in ("touchup.aseprite", "touchup.png") if (p := work / name).is_file()), None)
    if out and not over and digest(out) != json.loads((work / "given.json").read_text())["sha1"]:
        sys.exit(f"{out} has changes in it that weren't taken back. --done does that, and --over starts over without them.")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    h, w = picture.shape[:2]
    if program:
        strip, out = work / "strip.png", work / "touchup.aseprite"
        Image.fromarray(picture).save(strip)
        aseprite.write_frames(program, strip, out, w, h, [0.1], "picture")
    else:
        out = work / "touchup.png"
        Image.fromarray(picture).save(out)
    (work / "given.json").write_text(json.dumps({"sha1": digest(out)}))
    print(out)
    if program and (windows := aseprite.windows_path(program, out)):
        print("the same, for a program on Windows:", windows)
    print(("" if program or asked else "Aseprite isn't here, so it's a PNG: ") + f"{w}x{h}, at its real size. Then: assetcraft touchup {said(path)} --done")


def said(path):
    return path.relative_to(repo()) if path.is_relative_to(repo()) else path


def bring_back(root, path, work):
    import numpy as np
    from PIL import Image

    before = opened(path)
    h, w = before.shape[:2]
    if (file := work / "touchup.aseprite").is_file():
        program = aseprite.find() or sys.exit("It went out to Aseprite, which isn't here now. To start over with a PNG: run it with --png --over")
        aseprite.read_frames(program, file, strip := work / "strip.png", w, h, 1)
    elif not (strip := work / "touchup.png").is_file():
        sys.exit("It isn't out for touching up. Run it without --done first.")
    now = np.asarray(Image.open(strip).convert("RGBA")).copy()
    if now.shape != before.shape:
        sys.exit(f"It has to stay {w}x{h}. It's {now.shape[1]}x{now.shape[0]}.")
    if ((now[..., 3] > 0) & (now[..., 3] < 255)).any():
        sys.exit("Some pixels are half clear. Make each solid or empty, then run it again.")
    now[now[..., 3] == 0] = 0
    count = int((now != before).any(-1).sum())
    if not count:
        sys.exit("Nothing in it is different. Save it first, or leave it: there's nothing to take back.")
    new = {tuple(c) for c in now[now[..., 3] > 0][:, :3]} - {tuple(c) for c in before[before[..., 3] > 0][:, :3]}
    entry = logged(path.parent).get(path.name, {})
    stem = re.sub(r"-touched(-\d+)?$", "", path.stem)
    out = free_name(path.parent, f"{stem}-touched", ".png")
    Image.fromarray(now).save(out)
    log(path.parent, {"kind": "touchup", "what": entry.get("what") or stem, "file": out.name, "from": [str(path.relative_to(root))],
                      **({"type": entry["type"]} if entry.get("type") else {})})
    shutil.rmtree(work)
    print(said(out), f"{count} pixels touched up")
    if new:
        print("note: new colors:", ", ".join("#%02x%02x%02x" % c for c in sorted(new)[:12]))
