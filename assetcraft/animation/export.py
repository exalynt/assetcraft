"""What comes out of a take: the animation with its effects, its sheet, and the page of frames to choose from."""
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from ..effects.effect import frames_of
from ..effects.own import found, kept_in
from ..shared.docs import working_on
from ..shared.files import HOME, asset_folder, assets, repo
from ..shared.sizes import fit_size
from .pixels import AROUND, brightness
from .takes import TICK, keep_take, kept_order, look_of, open_take
from .timing import auto_plan, changed, moment

GREY = (198, 200, 204)  # behind the sprite in what Wan sees
SHOWN = 512  # the preview is enlarged by a whole number, to about this


def effect_frames(d, e):
    code = kept_in(d, [e]).get(e["effect"])  # as it was when it was put on this
    return frames_of(e["effect"], code=code, opts=e["opts"], fps=e["fps"], start=e["start"], seconds=e["seconds"], fade=e.get("fade"))


def compose(d, s, frames):
    """Every tick of the animation, with its effects."""
    size, loop = s["size"], s["kind"] == "loop"
    body = [Image.fromarray(frames[f]) for f, ticks in s["plan"] for _ in range(ticks)]
    total = len(body)
    layers = []
    for e in s["effects"]:
        pics, origin, endless = effect_frames(d, e)
        each = 1000 / e["fps"] / TICK
        start, length = moment(s["plan"], e["at"]), math.ceil(len(pics) * each)
        corner = (e["pos"][0] - round(origin[0]), e["pos"][1] - round(origin[1]))
        shown = {}
        if endless and loop:  # whole turns of it, so the loop still closes
            turns = max(1, round(total / length))
            shown = {t: [pics[int(t * turns * len(pics) / total) % len(pics)]] for t in range(total)}
        elif endless:
            shown = {t: [pics[int((t - start) / each) % len(pics)]] for t in range(start, total)}
        else:
            for k in range(length):
                t = start + k
                shown.setdefault(t % total if loop else t, []).append(pics[min(len(pics) - 1, int(k / each))])
        layers.append((e["behind"], corner, shown, pics[0].size))
    ticks = max([total] + [max(shown) + 1 for _, _, shown, _ in layers])
    # An effect that goes past the sprite's frame gets a bigger standard square, with the sprite still in its middle.
    left = min([0] + [c[0] for _, c, _, _ in layers])
    right = max([size] + [c[0] + wh[0] for _, c, _, wh in layers])
    top = min([0] + [c[1] for _, c, _, _ in layers])
    bottom = max([size] + [c[1] + wh[1] for _, c, _, wh in layers])
    side = fit_size(2 * max(size // 2 - left, right - size // 2), bottom - top)
    left, top = size // 2 - side // 2, bottom - side
    out = []
    for t in range(ticks):
        page = Image.new("RGBA", (side, side))
        for behind in (True, False):
            for where, corner, shown, _ in layers:
                if where == behind:
                    for pic in shown.get(t, []):
                        page.alpha_composite(pic, (corner[0] - left, corner[1] - top))
            if behind:
                page.alpha_composite(body[min(t, total - 1)], (-left, -top))
        out.append(page)
    return out


def frame_page(d, s, frames):
    """Every frame with its number, the kept ones marked, for choosing from."""
    kept = {f for f, _ in s["plan"]}
    k = max(1, 192 // s["size"])
    w, cols = s["size"] * k + 8, 7
    page = Image.new("RGB", (cols * w, math.ceil(len(frames) / cols) * (w + 14)), GREY)
    draw = ImageDraw.Draw(page)
    for i, f in enumerate(frames):
        x, y = i % cols * w, i // cols * (w + 14)
        big = Image.fromarray(f).resize((w - 8, w - 8), Image.NEAREST)
        page.paste(big, (x + 4, y + 14), big)
        draw.text((x + 6, y + 2), f"{i} kept" if i in kept else str(i), fill=(170, 0, 0) if i in kept else (60, 60, 60))
        draw.rectangle((x + 3, y + 13, x + w - 4, y + w + 6), outline=(170, 0, 0) if i in kept else (150, 150, 155))
    page.save(d / "frames.png")


def write_sheet(s, frames, path):
    """The drawings in order at 1x, as a game loads them, without the effects. Returns how many there are."""
    order, size = kept_order(s), s["size"]
    cols = min(len(order), 2048 // size)
    sheet = Image.new("RGBA", (cols * size, math.ceil(len(order) / cols) * size))
    for i, f in enumerate(order):
        sheet.paste(Image.fromarray(frames[f]), (i % cols * size, i // cols * size))
    sheet.save(path, lossless=True, method=6)
    return f"{len(order)} frames of {size}x{size}, {cols} to a row"


def finish(d, s, frames=None):
    """Write the animation, its sheet, the page of frames and the settings, and say what to check."""
    if frames is None:
        frames = np.load(d / "drawings.npy")
    if not s.get("plan"):
        s["plan"] = auto_plan(s, frames)
    shown = compose(d, s, frames)
    k = max(1, SHOWN // s["size"])
    pics, lengths = [], []
    for im in shown:
        if pics and im.tobytes() == pics[-1].tobytes():
            lengths[-1] += TICK
        else:
            pics.append(im)
            lengths.append(TICK)
    real = sum(lengths)
    if s["kind"] != "loop":
        lengths[-1] += 600  # a pause, so each time it plays is clear
    pics = [im.resize((im.width * k, im.height * k), Image.NEAREST) for im in pics]
    folder = asset_folder(s["name"].split("/")[0])
    target = folder / (s["name"].split("/")[1] + ".webp")
    pics[0].save(target, save_all=True, append_images=pics[1:], duration=lengths, loop=0, lossless=True, method=4)
    sheet = target.with_name(target.stem + "-sheet.webp")
    laid_out = write_sheet(s, frames, sheet)
    frame_page(d, s, frames)
    keep_take(d, s)
    working_on(repo(), *s["name"].split("/"), "animation")

    kept = [frames[f] for f, _ in s["plan"]]
    tall = [int(np.ptp(np.nonzero(f[..., 3].any(1))[0])) + 1 if f[..., 3].any() else 0 for f in kept]
    pieces = [ndimage.label(f[..., 3], AROUND)[1] for f in kept]
    cut = [f for (f, _), a in zip(s["plan"], kept) if a[0, :, 3].any() or a[:, 0, 3].any() or a[:, -1, 3].any() or a[-1, :, 3].any()]
    steps = [changed(a, b) for a, b in zip(kept, kept[1:] + (kept[:1] if s["kind"] == "loop" else []))]
    print(target, f"take {d.name}, {len(kept)} drawings, {real} ms, {target.stat().st_size // 1024} KB")
    print(sheet, laid_out)
    print("plan:", ",".join(f"{f}:{t}" for f, t in s["plan"]))
    print(f"height {min(tall)}-{max(tall)} of {s['size']}, biggest change {max(steps, default=0)} px, pieces {min(pieces)}-{max(pieces)}")
    light = np.array([brightness(f)[f[..., 3] > 0].mean() if f[..., 3].any() else 0 for f in frames])
    flashes = [i for i in dict(s["plan"]) if abs(light[i] / np.median(light) - 1) > 0.25]
    if flashes:
        print(f"FLASHES dark or bright in frames {flashes}: skip them with --drop.")
    if cut:
        print(f"CUT OFF at the edge in frames {cut}: skip them with --drop, or make it again at a bigger --size.")
    print("look at:", d / "frames.png")
    for name, code in kept_in(d, s["effects"]).items():
        if (now := found(name)) and now.read_bytes() != code.read_bytes():
            print(f"note: {name} has changed since it was put on this. To have it as it is now: assetcraft animate fx {s['name']} --clear, and add it again")
    character, move = s["name"].split("/")
    places = [*(HOME / "overlays" / repo().name / character).glob("*/made.json"), *(assets(repo()) / character / "overlay").glob("*/made.json")]
    if any(json.loads(p.read_text()).get(move) != look_of(s, frames) for p in places):
        print(f"its overlays are for the animation as it was: run `assetcraft overlay {character}` again")


def game_sheet(name, path, shown):
    """That file, at `path`, and what the game needs to know to play it. `shown` is where it's going to be, to print."""
    d, s = open_take(name)
    frames = np.load(d / "drawings.npy")
    order = kept_order(s)
    laid_out = write_sheet(s, frames, path)
    print(shown, f"{path.stat().st_size / 1024:.0f} KB, {laid_out}")
    print("frames:", json.dumps([{"frame": order.index(f), "duration": t * TICK} for f, t in s["plan"]]))
    for e in s["effects"]:
        print("effect:", json.dumps({**e, "at": moment(s["plan"], e["at"]) * TICK}), "(`at` in ms; make its sheet with assetcraft-pixel-effects)")
