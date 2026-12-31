"""A scene, or a state of an object, as pictures, for an agent to look at: the whole of it moving, and a page of moments. There's no sound in either."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from ..shared.docs import read
from ..shared.files import HOME, repo
from .moving import places_of, turned
from .pictures import place_of
from .scene import is_state, the_scene, the_state, worked_out

FPS = 15
MOST = 60_000  # ms of it in one picture
MOMENTS = 24  # on a page
APART = {True: 120, False: 500}  # ms that nothing is shown of, at most, while there's room: in a state, and in a scene
BACK = "#101722"


def cell_at(track, t):
    """Which of its frames a track shows at this moment, or None when it shows nothing."""
    if t < track["at"] or track["until"] is not None and t >= track["until"]:
        return None
    if not track["steps"]:
        return 0
    since = t - track["from"]
    if track["every"]:
        since %= track["every"]
    for cell, ms in track["steps"]:
        if since < ms:
            return cell
        since -= ms
    return track["steps"][-1][0] if track["hold"] else None


class Painter:
    def __init__(self, root, size):
        self.root, self.size, self.sheets, self.cells = root, tuple(size), {}, {}

    def picture(self, track, cell):
        key = track.get("file"), track["w"], cell, track["flip"]
        if key not in self.cells:
            w, h = track["w"], track["h"]
            if "todo" in track:
                pic = Image.new("RGBA", (w, h), (122, 166, 243, 40))
                draw = ImageDraw.Draw(pic)
                draw.rectangle((0, 0, w - 1, h - 1), outline=(122, 166, 243, 255))
                draw.text((2, 1), track["todo"], fill=(230, 237, 247, 255))
            else:
                if track["file"] not in self.sheets:
                    self.sheets[track["file"]] = Image.open(place_of(self.root, track["file"])).convert("RGBA")
                x, y = cell % track["cols"] * w, cell // track["cols"] * h
                pic = self.sheets[track["file"]].crop((x, y, x + w, y + h))
                pic = ImageOps.mirror(pic) if track["flip"] else pic
            self.cells[key] = pic
        return self.cells[key]

    def at(self, tracks, t, back=BACK):
        page = Image.new("RGBA", self.size, back)
        for track in tracks:
            if (cell := cell_at(track, t)) is not None:
                for place in places_of(track, t):
                    layer = Image.new("RGBA", self.size)
                    layer.paste(*turned_to(self.picture(track, cell), *place))
                    page = lit(page, layer) if track.get("light") else Image.alpha_composite(page, layer)
        return page


def turned_to(picture, x, y, degrees):
    """It as it's drawn, by whole pixels, and where its left top corner goes."""
    if not degrees:
        return picture, (x, y)
    w, h = picture.size
    xs, ys = zip(*(turned(x + dx, y + dy, degrees, (x, y)) for dx in (0, w) for dy in (0, h)))
    left, top, right, bottom = math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys))
    # For each pixel of what comes of it, where in the picture that is.
    (ox, oy), (ax, ay), (bx, by) = (turned(px, py, -degrees, (0, 0)) for px, py in ((left - x, top - y), (1, 0), (0, 1)))
    return picture.transform((right - left, bottom - top), Image.Transform.AFFINE, (ax, bx, ox, ay, by, oy), Image.Resampling.NEAREST), (left, top)


def lit(page, light):
    """The page with light on it, which is added to what's there."""
    a, b = (np.asarray(p, dtype=np.uint16) for p in (page, light))
    rgb = np.minimum(255, a[..., :3] + b[..., :3] * b[..., 3:] // 255)
    return Image.fromarray(np.dstack([rgb, a[..., 3]]).astype(np.uint8), "RGBA")


def moments_of(scene):
    """When to look at it: whenever something starts, at each drawing of what leads a state, and in between when nothing starts for long, since that's
    where things fly, burn out and fall apart."""
    script = scene.get("script")
    if not script:
        return [0]
    last, leads = script["length"] - 1, scene.get("pieces", [])[:1]
    times = sorted({0, last} | {min(t, last) for t, _ in script["says"]} | {t for p in leads for t in p["starts"] if t < last})
    if len(times) > MOMENTS:
        return [times[round(i * (len(times) - 1) / (MOMENTS - 1))] for i in range(MOMENTS)]
    while len(times) < MOMENTS:
        wide, start = max((b - a, a) for a, b in zip(times, [*times[1:], times[-1]]))
        if wide <= APART[bool(leads)]:
            break
        times = sorted([*times, start + wide // 2])
    return times


def page_of(pictures, times):
    """Moments of it, each with its time."""
    cols = 3 if len(pictures) > 4 else 2 if len(pictures) > 1 else 1
    w, h = pictures[0].size
    page = Image.new("RGB", (cols * (w + 6), math.ceil(len(pictures) / cols) * (h + 18)), "white")
    draw = ImageDraw.Draw(page)
    for i, (picture, t) in enumerate(zip(pictures, times)):
        x, y = i % cols * (w + 6), i // cols * (h + 18)
        page.paste(picture.convert("RGB"), (x, y + 14))
        draw.text((x + 2, y + 1), f"{t} ms", fill="black")
    return page


# docqet:implements capability:play-scene
def preview(a):
    root = repo()
    one = the_state(read(root), a.scene) if is_state(a.scene) else the_scene(read(root), a.scene)
    name = one.name.replace("/", "-") if is_state(a.scene) else one.id
    scene = worked_out(root, one, "published" if a.published else "newest")
    if scene["wrong"]:
        sys.exit("\n".join([f"{one.ref} can't be played:", *(f"  {w}" for w in scene["wrong"])]))
    script = scene.get("script")
    tracks, length = (script["tracks"], script["length"]) if script else (scene["still"], 2000)
    if a.at and (late := [t for t in a.at if t >= length]):
        sys.exit(f"It's {length} ms long, so there's no moment at {late[0]}.")
    painter = Painter(root, scene["size"])
    folder = a.out or HOME / "previews"
    folder.mkdir(parents=True, exist_ok=True)
    times = sorted(set(a.at or moments_of(scene)))
    page = folder / f"{root.name}-{name}-moments.png"
    page_of([painter.at(tracks, t) for t in times], times).save(page)
    if not a.at:
        moving = folder / f"{root.name}-{name}.webp"
        count = max(1, min(length, MOST) * FPS // 1000)
        shown = [painter.at(tracks, round(i * 1000 / FPS)).convert("RGB") for i in range(count)]
        shown[0].save(moving, save_all=True, append_images=shown[1:], duration=round(1000 / FPS), loop=0, lossless=True, method=0)
        print(moving, f"{length} ms, without its sounds")
    print("look at:", page)
    for note in scene["notes"]:
        print("note:", note)
