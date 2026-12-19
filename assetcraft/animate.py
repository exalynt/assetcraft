"""Animate a pixel-art sprite with Wan 2.2 in ComfyUI: one clip at a time, and for each the animation and its sheet.

<repo>/.assets/<character>/ gets <move>.webp, the sprite alone and moving, and <move>-sheet.webp. Everything else
(Wan's frames, the settings, a numbered page of drawings) goes to ~/.local/share/assetcraft/takes/<repo>/<character>/<move>/<take>/.
"""
import argparse
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import typer
from PIL import Image, ImageDraw
from scipy import ndimage

from . import assets, command, effect, parts
from .assets import asset_folder, fit_size, nearest, on_square, pick_palette, run, upload_hashed

WORK = assets.HOME / "takes"
GREY = (198, 200, 204)  # behind the sprite in what Wan sees
SIZES = [s for s in assets.SIZES if 32 <= s <= 256]
VIDEO = 640  # about how wide the picture Wan works on is. At 768x768 the character flashed dark and bright
ASEPRITE = Path("/mnt/c/Program Files/Aseprite/Aseprite.exe")
TICK = 31  # ms: half of one of Wan's frames, and the unit of every length here
EMPTY = parts.EMPTY
SHOWN = 512  # the preview is enlarged by a whole number, to about this
AROUND = np.ones((3, 3))

LOOK = "Pixel art game sprite, crisp dark outlines, flat colors, plain flat grey background, fixed camera, full body in view."
KEEP = "It keeps the same size and the same parts. No smoke, no fire, no sparks, no dust."
KINDS = {
    # what Wan is told before the movement, and how it has to end
    "attack": ("Fast, snappy game attack animation with strong exaggerated poses.", "and it is back in its starting pose at the end"),
    "action": ("Snappy game animation with clear, exaggerated poses.", "and it is back in its starting pose at the end"),
    "change": ("Snappy game animation with clear, exaggerated poses.", "and it holds its final pose at the end"),
    "loop": ("Seamless looping game animation, on the spot, staying in the middle of the picture.", "repeating at a steady pace"),
}
DRAWINGS = {"attack": 12, "action": 12, "change": 12, "loop": 8}


# ---------------------------------------------------------------- takes

def repo():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else sys.exit("Run this in the game's repository.")


def home(name):
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", name):
        sys.exit("A name is <character>/<move>, such as wrecker/smash.")
    return WORK / repo().name / name


def takes(name):
    return sorted(int(p.name) for p in home(name).glob("[0-9]*") if (p / "settings.json").exists())


def open_take(name, number=None):
    have = takes(name)
    if not have:
        sys.exit(f"There's no {name} yet. `list` has what there is.")
    current = home(name) / "current"
    number = number or (int(current.read_text()) if current.exists() else have[-1])
    if number not in have:
        sys.exit(f"{name} has takes {', '.join(map(str, have))}.")
    d = home(name) / str(number)
    return d, json.loads((d / "settings.json").read_text())


def keep_take(d, s):
    (d / "settings.json").write_text(json.dumps(s, indent=1))
    (d.parent / "current").write_text(d.name)


# ---------------------------------------------------------------- what Wan gets

def read_sprite(path, crop):
    im = Image.open(path).convert("RGBA")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    a = np.asarray(im).copy()
    a[a[..., 3] < 128] = 0
    a[a[..., 3] > 0, 3] = 255
    if not a[..., 3].any():
        sys.exit("There's nothing in that part of the picture.")
    if a[..., 3].all():
        sys.exit("The sprite needs a transparent background. `assets.py cutout` or `pixelate --transparent model` makes one.")
    return Image.fromarray(a).crop(Image.fromarray(a).getbbox())


def sprite_of(source, crop=None):
    """A picture of a sprite, or a frame of an animation, such as goblin/turn@24."""
    if m := re.fullmatch(r"([a-z0-9-]+/[a-z0-9-]+)@(\d+)", source):
        d, _ = open_take(m[1])
        frames = np.load(d / "drawings.npy")
        if int(m[2]) >= len(frames):
            sys.exit(f"{m[1]} has frames 0 to {len(frames) - 1}.")
        return Image.fromarray(frames[int(m[2])])
    return read_sprite(source, crop)


def video_pixels(size):
    """How many of the video's pixels one of the sprite's takes. Wan needs sides that divide by 16."""
    return next(k for k in range(VIDEO // size, 0, -1) if k * size % 16 == 0)


def graph(s, first):
    strong, steps, cut = s["strong"], 8 if s["strong"] else 4, 4 if s["strong"] else 2
    side = s["size"] * s["fine"]
    picture = upload_hashed(first, "motion")
    g = {
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": assets.WAN_TEXT, "type": "wan", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": assets.WAN_VAE}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": s["prompt"], "clip": ["clip", 0]}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text":
                "blurry, smooth shading, photo, 3d render, camera movement, zoom, pan, background change, extra limbs, deformed, text, "
                "watermark, static, morphing"}},
        "first": {"class_type": "LoadImage", "inputs": {"image": picture}},
    }
    cond = {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0], "width": side, "height": side,
            "length": s["frames"], "batch_size": 1, "start_image": ["first", 0]}
    returns = s["kind"] in ("attack", "action")
    if returns:
        cond["end_image"] = ["first", 0]
    g["cond"] = {"class_type": "WanFirstLastFrameToVideo" if returns else "WanImageToVideo", "inputs": cond}
    latent = ["cond", 2]
    for part, start, end in (("high", 0, cut), ("low", cut, steps)):
        high = part == "high"
        g[part] = {"class_type": "UNETLoader", "inputs": {"unet_name": assets.WAN_MODEL.format(part), "weight_dtype": "default"}}
        g[part + "-pixel"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": [part, 0], "lora_name": assets.WAN_PIXEL, "strength_model": 1.0}}
        model = [part + "-pixel", 0]
        if not (strong and high):  # the speed LoRA makes the movement small and smooth
            g[part + "-fast"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
                "model": model, "lora_name": assets.WAN_FAST.format(part), "strength_model": 1.0}}
            model = [part + "-fast", 0]
        g[part + "-shift"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": model, "shift": 5.0}}
        g[part + "-steps"] = {"class_type": "KSamplerAdvanced", "inputs": {
            "model": [part + "-shift", 0], "add_noise": "enable" if high else "disable", "noise_seed": s["seed"], "steps": steps,
            "cfg": 3.5 if strong and high else 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["cond", 0],
            "negative": ["cond", 1], "latent_image": latent, "start_at_step": start, "end_at_step": end,
            "return_with_leftover_noise": "enable" if high else "disable"}}
        latent = [part + "-steps", 0]
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": latent, "vae": ["vae", 0]}}
    g["out"] = {"class_type": "PreviewImage", "inputs": {"images": ["decode", 0]}, "_meta": {"title": f"{s['name']}, {s['frames']} frames"}}
    return g


# ---------------------------------------------------------------- back to true pixels

def brightness(rgb):
    return rgb[..., :3].astype(int) @ np.array([3, 6, 1]) / 10


def rim_of(solid):
    return solid & ~ndimage.binary_erosion(solid)


def to_pixels(picture, pal, accents, outlined, whole, fine):
    """One of Wan's frames as a sprite: true pixels, only the sprite's own colors, and nothing half clear."""
    a = np.asarray(picture).astype(int)
    edge = np.r_[a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3)]
    off = np.abs(a - np.median(edge, 0)).max(2)
    label, _ = ndimage.label(off < 26)
    outside = np.unique(np.r_[label[0], label[-1], label[:, 0], label[:, -1]])
    solid = ~np.isin(label, outside[outside > 0])
    label, count = ndimage.label((off < 16) & solid)  # background caught between arms or legs
    if count:
        solid &= ~np.isin(label, 1 + np.nonzero(ndimage.sum(label > 0, label, range(1, count + 1)) >= 1.5 * fine**2)[0])
    q = np.full(solid.shape, EMPTY)
    if solid.any():
        q[solid] = nearest(a[solid], pal)
    for channel, colors in accents:  # a small lamp's color only where Wan drew it, not on a pale edge
        others = [c for c in range(3) if c != channel]
        wrong = solid & np.isin(q, colors) & (a[..., channel] <= a[..., others].max(-1) + 18)
        rest = np.setdiff1d(np.arange(len(pal)), colors)
        if wrong.any():
            q[wrong] = rest[nearest(a[wrong], pal[rest])]
    parts.FINE = fine
    g = parts.most(q, len(pal))
    solid = g != EMPTY
    label, count = ndimage.label(solid, AROUND)
    if count > 1:
        sizes = ndimage.sum(solid, label, range(1, count + 1))
        # Wan draws a shadow under whatever leaves the ground.
        solid &= label == 1 + sizes.argmax() if whole else np.isin(label, 1 + np.nonzero(sizes >= 12)[0])
    out = np.zeros((*g.shape, 4), "uint8")
    out[solid, :3], out[solid, 3] = pal[g[solid]], 255
    if outlined:  # where the outline mixed with the grey it came out pale, so it takes the darkest pixel beside it
        light = np.where(solid, brightness(out), 999)
        for y, x in zip(*np.nonzero(rim_of(solid) & (light > 60))):
            near = light[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            v, u = np.unravel_index(near.argmin(), near.shape)
            out[y, x, :3] = pal[g[max(0, y - 1) + v, max(0, x - 1) + u]]
    return out


def clean(d, s):
    """Every frame of the clip as a sprite, kept in drawings.npy."""
    first = np.asarray(Image.open(d / "sprite.png").convert("RGBA"))
    solid = first[..., 3] > 0
    pal = np.asarray(pick_palette(first[solid][:, :3], 40)).astype(int)
    own = nearest(first[solid][:, :3], pal)
    accents = []
    for channel in (1, 2):
        others = [c for c in range(3) if c != channel]
        colors = np.nonzero(pal[:, channel] > pal[:, others].max(1) + 15)[0]
        if len(colors) and np.isin(own, colors).mean() < 0.05:
            accents.append((channel, colors))
    outlined = (brightness(first)[rim_of(solid)] <= 60).mean() > 0.6
    whole = ndimage.label(solid, AROUND)[1] == 1 and not s["pieces"]
    files = sorted((d / "raw").glob("*.png"))
    frames = np.array([to_pixels(Image.open(f).convert("RGB"), pal, accents, outlined, whole, s["fine"]) for f in files])
    np.save(d / "drawings.npy", frames)
    return frames


# ---------------------------------------------------------------- timing

def changed(a, b):
    """How many pixels differ."""
    return int((np.abs(a.astype(int) - b).sum(-1) > 60).sum())


def spread(track, start, end, count):
    """This many frames from start to end, both included, with about as much movement between each two."""
    if count <= 1 or end <= start:
        return [end]
    goals = np.linspace(track[start], track[end], count)
    return sorted({start, end, *(start + int(np.abs(track[start:end + 1] - g).argmin()) for g in goals)})


def time_attack(frames, count):
    """Long holds on the wind-up and the hit, with one drawing between them at most."""
    step = np.array([changed(a, b) for a, b in zip(frames, frames[1:])], float)
    track = np.r_[0, step.cumsum()]
    n = len(frames)
    rest = np.array([changed(frames[0], f) for f in frames], float)
    # The blow is the fastest three frames in the part where it's far from standing still.
    burst = np.convolve(step, np.ones(3), "valid") * (0.3 + rest[1:n - 2] / max(rest.max(), 1))
    blow = int(burst[2:max(3, n - 6)].argmax()) + 2
    calm = step.max() * 0.45
    up = blow
    while up > 2 and step[up - 1] > calm:
        up -= 1
    # The hit is the pose soon after it that's least like the wind-up.
    near = range(blow + 1, min(blow + 7, n - 3))
    hit = max(near, key=lambda i: changed(frames[up], frames[i]))
    before = spread(track, 0, up, max(2, round((count - 3) * 0.45)) + 1)
    after = spread(track, hit, n - 1, count - len(before) - 1)
    middle = (up + hit + 1) // 2
    plan = [[f, 2 if f == 0 else 3] for f in before]
    plan[-1][1] = 9
    if up < middle < hit:
        plan.append([middle, 2])
    plan += [[f, 3] for f in after]
    plan[len(plan) - len(after)][1] = 9
    plan[-1][1] = 4
    return plan


def time_loop(frames, count):
    """The stretch that closes on itself best, with its drawings evenly spread."""
    n = len(frames)
    step = [changed(a, b) for a, b in zip(frames, frames[1:])]
    _, a, b = min((changed(frames[a], frames[b]) / max(np.mean(step[a:b]), 1), a, b)
                  for a in range(min(3, n - 13), n - 12) for b in range(a + 12, n))
    return [[a + round(k * (b - a) / count), max(1, round(2 * (b - a) / count))] for k in range(count)]


def time_even(frames, count):
    track = np.r_[0, np.cumsum([changed(a, b) for a, b in zip(frames, frames[1:])])]
    picks = spread(track, 0, len(frames) - 1, count)
    gaps = [min(6, max(2, 2 * (b - a))) for a, b in zip(picks, picks[1:])]
    return [[f, t] for f, t in zip(picks, gaps + [4])]


def auto_plan(s, frames):
    return {"attack": time_attack, "loop": time_loop}.get(s["kind"], time_even)(frames, s["drawings"])


def parse_plan(text, count):
    plan = []
    for part in text.split(","):
        m = re.fullmatch(r"(\d+)(?::(\d+))?", part.strip())
        if not m or int(m[1]) >= count:
            sys.exit(f"--keep is FRAME:TICKS,..., such as 0:2,3:3,9:9, with frames from 0 to {count - 1}. A tick is {TICK} ms.")
        plan.append([int(m[1]), max(1, int(m[2] or 3))])
    return plan


# ---------------------------------------------------------------- effects

def effect_frames(e):
    part = argparse.Namespace(opts=e["opts"], fps=e["fps"], start=e["start"], seconds=e["seconds"], fade=e.get("fade"))
    return effect.frames_of(e["effect"], part)


def moment(plan, frame):
    """The tick at which the animation shows this one of Wan's frames, or the next one it keeps."""
    t = 0
    for f, ticks in plan:
        if f >= frame:
            return t
        t += ticks
    sys.exit(f"The animation is over before frame {frame}.")


def compose(s, frames):
    """Every tick of the animation, with its effects."""
    size, loop = s["size"], s["kind"] == "loop"
    body = [Image.fromarray(frames[f]) for f, ticks in s["plan"] for _ in range(ticks)]
    total = len(body)
    layers = []
    for e in s["effects"]:
        pics, origin, endless = effect_frames(e)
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


# ---------------------------------------------------------------- what comes out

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
    shown = compose(s, frames)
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
    character = s["name"].split("/")[0]
    if any((assets.HOME / "overlays" / repo().name / character).glob("*/settings.json")):
        print(f"its overlays are for the animation as it was: run `assetcraft overlay {character}` again")


def cmd_make(a):
    again = a.cmd == "again"
    if again:
        old_dir, old = open_take(a.name)
        for key in ("kind", "character", "does", "facing", "size", "frames", "seed", "strong", "pieces", "drawings"):
            if getattr(a, key) is None:
                setattr(a, key, old[key])
        sprite, a.sprite = Image.open(old_dir / "sprite.png").convert("RGBA"), old["sprite"]
    else:
        sprite = sprite_of(a.sprite, tuple(int(v) for v in a.crop.split(",")) if a.crop else None)
    if a.frames % 4 != 1:
        sys.exit("--frames is 25, 29 or 33 (Wan needs 4n+1).")
    if not 25 <= a.frames <= 33:
        print("note: 17 frames cut the movement short and 41 made it too smooth. 25 to 33 works.")
    sprite = on_square(sprite, a.size)
    have = takes(a.name)
    d = home(a.name) / str(have[-1] + 1 if have else 1)
    shutil.rmtree(d, ignore_errors=True)  # only ever a take that failed, since it has no settings
    (d / "raw").mkdir(parents=True)
    intro, ending = KINDS[a.kind]
    limit = (f"The complete movement, from start to finish, happens within this one short shot of {a.frames} frames, about "
             f"{a.frames / 16:.1f} seconds: it starts at once, {ending}.")
    character, does = (t.strip().rstrip(".") for t in (a.character, a.does))
    s = {"name": a.name, "kind": a.kind, "size": a.size, "fine": video_pixels(a.size), "frames": a.frames, "seed": a.seed,
         "strong": a.kind == "attack" if a.strong is None else a.strong, "pieces": a.pieces, "drawings": a.drawings or DRAWINGS[a.kind],
         "prompt": f"{LOOK} {character}, facing {a.facing}. {intro} {does}. {limit} {KEEP}",
         "sprite": a.sprite, "character": a.character, "does": a.does, "facing": a.facing, "effects": []}
    sprite.save(d / "sprite.png")
    flat = Image.new("RGBA", sprite.size, GREY)
    flat.alpha_composite(sprite)
    side = a.size * s["fine"]
    flat.convert("RGB").resize((side, side), Image.NEAREST).save(d / "first.png")
    start = time.time()
    for i, (_, data) in enumerate(run(graph(s, d / "first.png"), timeout=1200)):
        Image.open(io.BytesIO(data)).convert("RGB").save(d / "raw" / f"{i:03}.png")
    made = time.time()
    finish(d, s, clean(d, s))
    print(f"Wan took {made - start:.0f} s at {side}x{side}, the rest {time.time() - made:.0f} s")


def cmd_retime(a):
    d, s = open_take(a.name, a.take)
    frames = np.load(d / "drawings.npy")
    if a.auto or a.drawings:
        s["drawings"] = a.drawings or s["drawings"]
        s["plan"] = auto_plan(s, frames)
    if a.keep:
        s["plan"] = parse_plan(a.keep, len(frames))
    if a.drop:
        gone = {int(f) for f in a.drop.split(",")}
        s["plan"] = [p for p in s["plan"] if p[0] not in gone]
        if not s["plan"]:
            sys.exit("That drops every drawing.")
    if a.speed:
        s["plan"] = [[f, max(1, round(t / a.speed))] for f, t in s["plan"]]
    finish(d, s, frames)


def aseprite(script, *files):
    """Run a Lua script in Aseprite, with these files as its params."""
    with tempfile.TemporaryDirectory(dir=files[0].parent) as tmp:
        lua = Path(tmp) / "run.lua"
        lua.write_text(script)
        windows = [subprocess.check_output(["wslpath", "-w", str(f)], text=True).strip() for f in (lua, *files)]
        params = [x for i, f in enumerate(windows[1:]) for x in ("--script-param", f"file{i}={f}")]
        r = subprocess.run([str(ASEPRITE), "-b", *params, "--script", windows[0]], capture_output=True, text=True)
    if r.returncode or "rror" in r.stdout + r.stderr:
        sys.exit(f"Aseprite: {(r.stdout + r.stderr).strip()[-1500:]}")


def kept_order(s):
    return list(dict.fromkeys(f for f, _ in s["plan"]))


def cmd_touchup(a):
    """Out to Aseprite, one of its frames for each drawing, and back."""
    d, s = open_take(a.name)
    frames, order, size = np.load(d / "drawings.npy"), kept_order(s), s["size"]
    strip, project = d / "strip.png", d / "touchup.aseprite"
    if not a.done:
        page = Image.new("RGBA", (size * len(order), size))
        for i, f in enumerate(order):
            page.paste(Image.fromarray(frames[f]), (i * size, 0))
        page.save(strip)
        project.touch()  # wslpath only knows files that exist
        ticks = {}
        for f, t in s["plan"]:
            ticks.setdefault(f, t)
        aseprite(f"""
local strip = Image{{ fromFile = app.params.file0 }}
local sprite = Sprite({size}, {size}, ColorMode.RGB)
local times = {{ {", ".join(str(ticks[f] * TICK / 1000) for f in order)} }}
sprite.layers[1].name = "character"
for i, seconds in ipairs(times) do
  if i > 1 then sprite:newEmptyFrame(i) end
  sprite.frames[i].duration = seconds
  local cel = Image({size}, {size}, ColorMode.RGB)
  cel:drawImage(strip, Point(-(i - 1) * {size}, 0))
  sprite:newCel(sprite.layers[1], i, cel, Point(0, 0))
end
sprite:saveAs(app.params.file1)
""", strip, project)
        s["touching"] = order
        keep_take(d, s)
        print(subprocess.check_output(["wslpath", "-w", str(project)], text=True).strip())
        print("its frames are these of Wan's:", ", ".join(f"{i}={f}" for i, f in enumerate(order, 1)))
        return
    order = s.get("touching") or sys.exit("Nothing is out for touching up. Run it without --done first.")
    aseprite(f"""
local sprite = app.open(app.params.file1)
if #sprite.frames ~= {len(order)} or sprite.width ~= {size} or sprite.height ~= {size} then
  error("it has to stay {len(order)} frames of {size}x{size}")
end
local strip = Image({size * len(order)}, {size}, ColorMode.RGB)
for i = 1, #sprite.frames do
  local page = Image({size}, {size}, ColorMode.RGB)
  page:drawSprite(sprite, i)
  strip:drawImage(page, Point((i - 1) * {size}, 0))
end
strip:saveAs(app.params.file0)
""", strip, project)
    page = np.asarray(Image.open(strip).convert("RGBA"))
    known = {tuple(c) for c in frames[frames[..., 3] > 0][:, :3]}
    got = {tuple(c) for c in page[page[..., 3] > 0][:, :3]}
    if ((page[..., 3] > 0) & (page[..., 3] < 255)).any():
        sys.exit("Some pixels are half clear. Make each solid or empty, then run it again.")
    if got - known:
        print("note: new colors:", ", ".join("#%02x%02x%02x" % c for c in sorted(got - known)[:12]))
    for i, f in enumerate(order):
        new = page[:, i * size:(i + 1) * size]
        if (new != frames[f]).any():
            print(f"frame {f}: {int((new != frames[f]).any(-1).sum())} pixels touched up")
            frames[f] = new
    np.save(d / "drawings.npy", frames)
    finish(d, s, frames)


def cmd_fx(a):
    d, s = open_take(a.name)
    if a.clear:
        s["effects"] = []
    if a.effect:
        if a.at is None or not a.pos:
            sys.exit("An effect needs --at and --pos.")
        x, y = (int(v) for v in a.pos.split(","))
        s["effects"].append({"effect": a.effect, "at": a.at, "pos": [x, y], "behind": a.behind, "opts": a.opts, "fps": a.fps,
                             "start": a.start, "seconds": a.seconds, "fade": a.fade})
    elif not a.clear:
        sys.exit("Name an effect, or --clear.")
    finish(d, s)


def cmd_sheet(a):
    """The game's file. Effects stay out of it, since the game plays them as sheets of their own."""
    if a.output.suffix != ".webp":
        sys.exit("-o is a .webp file.")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    game_sheet(a.name, a.output, a.output)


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


def cmd_list(a):
    root = WORK / repo().name
    for d in sorted(root.glob("*/*")):
        name = f"{d.parent.name}/{d.name}"
        if takes(name):
            now, s = open_take(name)
            print(f"{name}: take {now.name} of {len(takes(name))}, {s['kind']}, {s['size']}x{s['size']}, seed {s['seed']}. {s['does']}")


app = command.app(__doc__)
Kind = Literal[tuple(KINDS)]
Size = Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE", help="the finished frame, with room for the movement")]
Strong = Annotated[bool | None, typer.Option("--strong/--no-strong", help="bigger, snappier movement, and slower to make (default: only attacks)")]


@app.command("make", help="one clip from Wan, cleaned and timed")
def make_command(
    sprite: Annotated[str, typer.Argument(help="a finished sprite on transparency, or a frame of "
                                               "another animation, such as goblin/turn@24", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<character>/<move>, such as wrecker/smash")],
    kind: Annotated[Kind, typer.Option("--kind", help="attack: wind-up, hit and back. action: back to the start, such as a wave. "
                                                       "change: ends in another pose, such as a turn. loop: a walk or a hover")],
    character: Annotated[str, typer.Option("--character", help="what it looks like, with each part that has to stay")],
    does: Annotated[str, typer.Option("--does", help="the whole movement, step by step")],
    facing: Annotated[str, typer.Option("--facing", help='such as left, or "us"')] = "left",
    crop: Annotated[str | None, typer.Option("--crop", help="x,y,w,h of one frame, when the picture is a sheet")] = None,
    size: Size = 128,
    frames: Annotated[int, typer.Option("--frames", help="how many Wan draws: 25, 29 or 33")] = 25,
    drawings: Annotated[int | None, typer.Option("--drawings", help="how many are kept (default: 12, or 8 for a loop)")] = None,
    seed: Annotated[int, typer.Option("--seed")] = 1,
    strong: Strong = None,
    pieces: Annotated[bool, typer.Option("--pieces", help="keep what comes off it, such as something thrown")] = False,
):
    command.run(cmd_make, locals(), cmd="make")


@app.command("again", help="another take of the same animation, changing only what's given")
def again(
    name: Annotated[str, typer.Argument(show_default=False)],
    character: Annotated[str | None, typer.Option("--character")] = None,
    does: Annotated[str | None, typer.Option("--does")] = None,
    facing: Annotated[str | None, typer.Option("--facing")] = None,
    kind: Annotated[Kind | None, typer.Option("--kind")] = None,
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE")] = None,
    frames: Annotated[int | None, typer.Option("--frames")] = None,
    drawings: Annotated[int | None, typer.Option("--drawings")] = None,
    seed: Annotated[int | None, typer.Option("--seed")] = None,
    strong: Annotated[bool | None, typer.Option("--strong/--no-strong")] = None,
    pieces: Annotated[bool | None, typer.Option("--pieces/--no-pieces")] = None,
):
    command.run(cmd_make, locals(), cmd="again")


@app.command("retime", help="other drawings or lengths from the same clip, in a second or two")
def retime(
    name: Annotated[str, typer.Argument(show_default=False)],
    keep: Annotated[str | None, typer.Option("--keep", help=f"FRAME:TICKS,... in order. A tick is {TICK} ms")] = None,
    drop: Annotated[str | None, typer.Option("--drop", help="frames to leave out, such as 14,15")] = None,
    speed: Annotated[float | None, typer.Option("--speed", help="1.25 is a quarter faster")] = None,
    drawings: Annotated[int | None, typer.Option("--drawings", help="choose this many again")] = None,
    auto: Annotated[bool, typer.Option("--auto", help="back to the timing it chose itself")] = False,
    take: Annotated[int | None, typer.Option("--take", help="go back to an earlier clip")] = None,
):
    command.run(cmd_retime, locals(), cmd="retime")


@app.command("touchup", help="the drawings as an Aseprite file, to fix by hand or with its MCP, and back")
def touchup(
    name: Annotated[str, typer.Argument(show_default=False)],
    done: Annotated[bool, typer.Option("--done", help="take the fixed file back")] = False,
):
    command.run(cmd_touchup, locals(), cmd="touchup")


@app.command("fx", help="add an effect from assetcraft-pixel-effects")
def fx(
    name: Annotated[str, typer.Argument(show_default=False)],
    effect: Annotated[str | None, typer.Argument(help="such as impacts/blunt-hit", show_default=False)] = None,
    at: Annotated[int | None, typer.Option("--at", help="Wan's frame that it starts on, as numbered in frames.png")] = None,
    pos: Annotated[str | None, typer.Option("--pos", help="x,y of its origin, in the sprite's pixels")] = None,
    behind: Annotated[bool, typer.Option("--behind", help="behind the character")] = False,
    opts: Annotated[str | None, typer.Option("--opts", help="the effect's options as JSON")] = None,
    fps: Annotated[int, typer.Option("--fps")] = 12,
    start: Annotated[float, typer.Option("--start", help="seconds of it to skip")] = 0,
    seconds: Annotated[float | None, typer.Option("--seconds", help="how much of it to take")] = None,
    fade: Annotated[float | None, typer.Option("--fade", help="after --seconds, hurry through the rest in this many "
                                                              "more, thinning out, instead of stopping dead")] = None,
    clear: Annotated[bool, typer.Option("--clear", help="take off the effects it has")] = False,
):
    command.run(cmd_fx, locals(), cmd="fx")


@app.command("sheet", help="the approved animation as a game's sheet, at 1x")
def sheet(
    name: Annotated[str, typer.Argument(show_default=False)],
    output: Annotated[Path, typer.Option("-o", "--output")],
):
    command.run(cmd_sheet, locals(), cmd="sheet")


@app.command("list", help="what's been made for this repository")
def list_command():
    command.run(cmd_list, {}, cmd="list")


def main():
    command.start(app, "animate")
