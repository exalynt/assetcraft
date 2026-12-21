"""Pictures that only a scene needs, kept on this computer and made again whenever they're gone: an animation's own effects, which
its sheet leaves out, and UI at the size it has there."""
import hashlib
import json
import sys

import numpy as np
from PIL import Image

from ..animation.export import effect_frames
from ..animation.sequence import own_frame
from ..animation.takes import TICK
from ..animation.timing import moment
from ..effects.effect import cut_to, framed, sheet_of
from ..effects.own import kept_in
from ..game.made import logged
from ..game.sources import home_of
from ..install.pixelfx import PIXELFX_COMMIT
from ..pictures.ui import stretched
from ..shared.files import HOME, digest, drafts_in

MADE = HOME / "scenes"
FILE = ".scene/"  # what their names start with where a file of the game's would be


def kept(key, make):
    """The picture that was made for this key, and what's known of it."""
    name = hashlib.sha1(json.dumps([PIXELFX_COMMIT, *key], sort_keys=True, default=str).encode()).hexdigest()[:20]
    path, about = MADE / f"{name}.webp", MADE / f"{name}.json"
    if not path.is_file() or not about.is_file():
        picture, facts = make()
        MADE.mkdir(parents=True, exist_ok=True)
        picture.save(path, lossless=True)
        about.write_text(json.dumps(facts))
    return {"file": FILE + path.name, "stamp": "", **json.loads(about.read_text())}


def place_of(root, file):
    """Where a file that a scene shows is."""
    return MADE / file.removeprefix(FILE) if file.startswith(FILE) else root / file


def effects_on(folder):
    """The effects that `assetcraft animate fx` put on the animation in this folder: the picture, when it comes on, and where in the sprite's frame."""
    s = json.loads((folder / "settings.json").read_text())
    for e in s["effects"]:
        code = kept_in(folder, [e]).get(e["effect"])

        def make(e=e):
            frames, origin, loop = effect_frames(folder, e)
            sheet, facts = sheet_of(frames, loop, e["fps"])
            return sheet, facts | {"origin": [round(v) for v in origin]}
        made = kept(["fx", code.read_text() if code else None, {k: v for k, v in e.items() if k not in ("at", "pos", "behind")}], make)
        try:
            at = moment(s["plan"], e["at"]) * TICK
        except SystemExit:  # its frame was dropped, with all that came after
            at = sum(ticks for _, ticks in s["plan"]) * TICK
        yield {**made, "at": at, "corner": [e["pos"][0] - made["origin"][0], e["pos"][1] - made["origin"][1]], "behind": e["behind"]}


def entry_of(root, asset, item):
    """How one version was made, and the folder with what it was made with."""
    if item["draft"]:
        folder = drafts_in(root) / asset["object"]
        return folder, next((e for name, e in logged(folder).items() if e.get("what") == asset["name"] and name.rpartition(".")[0] == item["name"]), {})
    folder = home_of(root, asset["object"], asset["kind"], asset["name"])
    record = json.loads((folder / "source.json").read_text())
    return folder, (record.get("recipe") or [{}])[0]


def origin_of(root, asset, item):
    """Where an effect's origin and its whole picture are in its frame. One from before that was written down is played again to see."""
    if "origin" in item:
        return item["origin"], item["own"]
    w, h = item["picture"]["w"], item["picture"]["h"]
    folder, entry = entry_of(root, asset, item)
    if not entry.get("effect") or not item["picture"]["steps"]:
        return [w // 2, h // 2], [0, 0, w, h]
    code = folder / entry["code"] if entry.get("code") else None

    def make():
        how = {k: entry.get(k) for k in ("opts", "fps", "start", "seconds", "fade", "on")}
        if how["on"]:
            how["on"] = str(next((p for p in (folder / how["on"], root / how["on"]) if p.is_file()), how["on"]))
        frames, pivot, _, whole = cut_to(entry["effect"], code=code, **how)
        frames, at = framed(frames, pivot, w if w == h else None)
        dx, dy = at[0] - pivot[0], at[1] - pivot[1]
        return frames[0], {"origin": [round(v) for v in at], "own": [whole[0] + dx, whole[1] + dy, *whole[2:]]}
    made = kept(["origin", w, code.read_text() if code else None, {k: v for k, v in entry.items() if k not in ("time", "file", "what", "sheet")}], make)
    return made["origin"], made["own"]


def own_of(root, asset, item):
    """Where the sprite's own frame is in a sequence's. One from before that was written down is put together again to see."""
    folder, _ = entry_of(root, asset, item)
    path = folder / f"{asset['name']}.yaml"
    if not path.is_file():
        return None
    return kept(["own", asset["id"], digest(path), item["stamp"]], lambda: (Image.new("RGBA", (1, 1)), {"own": own_frame(path)}))["own"]


def at_size(root, asset, item, size):
    """UI that stretches as the game will draw it at this size, or at the size it was drawn at. None if it doesn't stretch."""
    slices = entry_of(root, asset, item)[1].get("slices")
    if not slices:
        return None
    w, h = size or (max(a, b) for a, b in zip(slices["drawn"], (slices["w"], slices["h"])))

    def make():
        sheet = np.asarray(Image.open(root / item["file"]).convert("RGBA"))[:slices["h"], :slices["w"]]  # its first state is the normal one
        corners = tuple(slices["corners"][k] for k in ("left", "right", "top", "bottom"))
        return Image.fromarray(stretched(sheet, corners, w, h)), {"w": w, "h": h}
    return kept(["ui", item["file"], item["stamp"], w, h], make)


def or_why(make):
    """What it makes, or why it can't, such as that pixelfx isn't here. A scene is still shown then."""
    out, sys.stdout = sys.stdout, sys.stderr  # an effect can have something to say, which isn't the command's to print
    try:
        return make(), None
    except SystemExit as e:
        return None, str(e.code).strip().splitlines()[0]
    finally:
        sys.stdout = out
