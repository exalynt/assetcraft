"""Overlays on a still picture, or on a sheet that isn't an animation from here, such as one of damage. Nothing in it moves, so there's nothing to
follow: the art is at the same place in every frame."""
import hashlib
import json
import sys

import numpy as np
from PIL import Image

from ..game.made import items, logged, to_look_at
from ..shared.files import asset_folder, drafts_in, kept_here, repo, sources_in
from ..shared.sizes import SIZES, fit_size
from .overlay import grip_of, marker, over, painted, picture, pictures, reach, stacked, stuck_out, turned
from .takes import animations

GONE = 0.25  # a spot with less than this of what was around it is gone
ACROSS = 1200  # pixels of the preview, about


def open_still(object, id):
    """Its frames, and what's known of its sheet: the draft when there's one, or else what's published."""
    root = repo()
    log_of = logged(drafts_in(root) / object)
    drafts = [i.path for i in items(root, object) if (i.kind, i.what) == ("picture", id) and i.path and not to_look_at(i.path, log_of)]
    record = sources_in(root) / object / "picture" / id / "source.json"
    finished = json.loads(record.read_text()) if record.is_file() else {}
    if len(drafts) == 1:
        path, facts = drafts[0], log_of.get(drafts[0].name, {}).get("sheet")
    elif finished.get("finished"):
        path, facts = root / next(iter(finished["finished"])), (finished.get("recipe") or [{}])[0].get("sheet")
    elif drafts:
        sys.exit(f"{object}/{id} has {len(drafts)} versions, and an overlay goes on one. Publish the one that's wanted, or delete the others first.")
    elif id in animations(object):
        sys.exit(f"{object}/{id} is an animation. An overlay goes on all of those, without --on.")
    else:
        sys.exit(f"There's no still picture {object}/{id}. `assetcraft list` has what there is.")
    page = np.asarray(Image.open(path).convert("RGBA"))
    facts = facts or {"w": page.shape[1], "h": page.shape[0], "frames": 1, "ms": 100, "loop": True}
    w, h, cols = facts["w"], facts["h"], page.shape[1] // facts["w"]
    return np.array([page[i // cols * h:i // cols * h + h, i % cols * w:i % cols * w + w] for i in range(facts["frames"])]), facts


def look(object, id):
    """The same for two whose frames are the same, for made.json."""
    frames, _ = open_still(object, id)
    return {id: hashlib.sha1(f"{frames.shape}".encode() + np.ascontiguousarray(frames).tobytes()).hexdigest()}


def there(frames, at):
    """For each frame, whether what was around a spot in the first one is still there. One that's beside the picture is never gone."""
    y, x = np.indices(frames.shape[1:3])
    near = (np.hypot(y - at[1], x - at[0]) <= reach(max(frames.shape[1:3])))[None] & (frames[..., 3] > 0)
    left = near.sum((1, 2))
    return [bool(n >= GONE * left[0]) for n in left]


def show(frames, tops, pad, path):
    """The overlay on every frame, with a row or more for each version."""
    wide = np.pad(frames, ((0, 0), (pad, pad), (pad, pad), (0, 0)))
    h, w = wide.shape[1:3]
    cols = min(len(frames), max(1, ACROSS // w))
    page, _ = stacked([[np.asarray(over(f, top)) for f, top in zip(wide, version)] for version in tops], cols)
    k = max(1, min(8, ACROSS // page.width))
    page.resize((page.width * k, page.height * k), Image.NEAREST).save(path, lossless=True, method=6)


def make(object, what, o):
    on = o["on"]
    frames, facts = open_still(object, on)
    first, (h, w) = frames[0], frames.shape[1:3]
    if any((i.kind != "overlay" and i.what == f"{on}-{what}") for i in items(repo(), object)):
        sys.exit(f"{object} has a {on}-{what} already, whose files would have the same name. Call the overlay something else.")
    work, folder = kept_here("overlays", repo()) / object / what, asset_folder(object)
    pad, at, start = 0, o["at"], work.parent / f"start-{on}.png"
    if at and (at[0] >= w or at[1] >= h):
        sys.exit(f"{at[0]},{at[1]} isn't in {object}/{on}, which is {w}x{h}.")
    if o["kind"] == "paint":
        tops = [[np.where(f[..., 3:] > 0, art, 0).astype("uint8") for f in frames] for art in (painted(first, p, start.name) for p in pictures(work, o))]
    else:
        arts = [marker(max(w, h))] if o["kind"] == "point" else [picture(p) for p in pictures(work, o)]
        grips = [[arts[0].shape[1] // 2] * 2] if o["kind"] == "point" else [o["grip"] or grip_of(art, first, at) for art in arts]
        if o["kind"] == "attach":
            far = max(stuck_out(art, grip, [(at, 0, True)], w, h) for art, grip in zip(arts, grips))
            # A picture of a standard size keeps to those, and any other is only as much bigger as it has to be.
            pad = (fit_size(w + 2 * far) - w) // 2 if w == h and w in SIZES else far
        tops = [[turned(art, grip, at, 0, w + 2 * pad, pad, h + 2 * pad)] * len(frames) for art, grip in zip(arts, grips)]
        if o["behind"]:
            solid = np.pad(frames[..., 3:] > 0, ((0, 0), (pad, pad), (pad, pad), (0, 0)))
            tops = [[np.where(s, 0, top).astype("uint8") for s, top in zip(solid, version)] for version in tops]
    side, tall = w + 2 * pad, h + 2 * pad
    # How its own sheet is cut and timed, since there's no animation to tell that from.
    o["sheet"] = None if o["kind"] == "point" else {"w": side, "h": tall, "frames": len(frames), "ms": facts["ms"], "loop": facts["loop"]}
    work.mkdir(parents=True, exist_ok=True)
    (work / "settings.json").write_text(json.dumps(o, indent=1))
    stem = f"{on}-{what}"
    if o["kind"] == "point":
        path = folder / f"{object}-{what}.json"
        path.write_text(json.dumps({on: [{"x": at[0], "y": at[1], "turn": 0, "seen": seen} for seen in there(frames, at)]}))
        print(path, "where it is, from the picture's top left" + (", in each frame" if len(frames) > 1 else ""))
    else:
        sheet, each = stacked(tops, min(len(frames), max(1, 2048 // side)))
        sheet.save(folder / f"{stem}-sheet.webp", lossless=True, method=6)
        print(folder / f"{stem}-sheet.webp", f"{len(frames)} frame{'s' * (len(frames) > 1)} of {side}x{tall}" +
              (f" for each of {len(tops)} versions. Version n's frame i, both from 0, is n * {each} + i" if len(tops) > 1 else ""))
        if pad:
            print(f"  it sticks out, so it's bigger: the picture's own {w}x{h} is in the middle, {pad} pixels in")
    if o["kind"] != "paint" and (gone := [i for i, seen in enumerate(there(frames, at)) if not seen]):
        print(f"what it's on is gone in frames {gone}, from 0. Look at them.")
    show(frames, tops, pad, folder / f"{stem}.webp")
    print("  look at:", folder / f"{stem}.webp")
    (work / "made.json").write_text(json.dumps(look(object, on), indent=1) + "\n")


def start_picture(object, id):
    """Its first frame, to draw on or to read positions off."""
    path = kept_here("overlays", repo()) / object / f"start-{id}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(open_still(object, id)[0][0]).save(path)
    print(f"{path.name}, to draw on or to read positions off:", path)
