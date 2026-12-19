"""Find pixelfx's pixel-art effects, look at them, and export them as sheets for a game.

pixelfx is a fixed copy in ~/pixelfx. Its code runs in a Node that can only read that folder and write to a temporary
one, with no other programs.
"""
import json
import math
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Annotated

import numpy as np
import typer
from PIL import Image

from . import command
from .assets import HOME, SCENES, SIZES, fit_size, free_name, log, out_dir
from .install import PIXELFX

STILLS = HOME / "previews"  # for the agent to look at


def node(tool, *args, write=None, read=()):
    """Run one of pixelfx's tools, or a script of ours by its whole path."""
    if not (PIXELFX / "tools").is_dir():
        sys.exit(f"pixelfx isn't in {PIXELFX}. To get it, run: assetcraft install")
    allow = [f"--allow-fs-read={p}" for p in (PIXELFX, *read)]
    if write:
        allow += [f"--allow-fs-read={write}", f"--allow-fs-write={write}"]
    r = subprocess.run(["node", "--permission", *allow, str(PIXELFX / "tools" / tool), *args], capture_output=True, text=True)
    if r.returncode or "no effect matches" in r.stderr:
        sys.exit((r.stderr or r.stdout).strip()[-2000:])
    return r.stdout


def uses_sprite(effect):
    """Whether it draws on the character itself, by its outline and its colors, and not only beside it."""
    code = PIXELFX / "src" / "fx" / f"{effect}.js"
    return code.is_file() and "o.actor" in code.read_text()


def play_on(effect, args):
    """Every frame of the effect on a sprite of the game's, with the sprite in it. Its origin is the middle of the sprite's feet."""
    from .animate import sprite_of  # which uses this module
    if not uses_sprite(effect):
        sys.exit(f"{effect} doesn't draw on a character. `assetcraft effect list --on` has those that do, and `assetcraft animate fx` adds any other.")
    sprite = sprite_of(args.on) if isinstance(args.on, str) else args.on.pic  # a scene has the picture itself
    a = np.asarray(sprite.crop(sprite.getbbox())).astype("uint32")
    h, w = a.shape[:2]
    colors = np.where(a[..., 3] > 0, 255 << 24 | a[..., 2] << 16 | a[..., 1] << 8 | a[..., 0], 0)
    with tempfile.TemporaryDirectory() as tmp:
        # As pixelfx describes its own character, which is 24x38: from the middle of its feet, with its chest at 26 of the 38.
        (Path(tmp) / "actor.json").write_text(json.dumps({
            "pixels": colors.ravel().tolist(), "x": -(w // 2), "y": -h, "w": w, "h": h, "k": 2, "head": [0, -h], "chest": [0, -round(h * 26 / 38)]}))
        script = Path(__file__).resolve().with_name("on_sprite.mjs")
        node(script, str(PIXELFX), effect, tmp, str(args.fps), *([args.opts] if args.opts else []), write=tmp, read=[script])
        info = json.loads((Path(tmp) / "frames.json").read_text())
        pixels = np.frombuffer((Path(tmp) / "frames.raw").read_bytes(), "uint8").reshape(info["count"], info["h"], info["w"], 4)
    if info["cut"]:
        print("CUT OFF: it goes past the largest frame.")
    return [Image.fromarray(f) for f in pixels], info["pivot"], info["loop"]


def play(effect, args):
    """Every frame of the effect, where its origin is, and whether it's a loop."""
    with tempfile.TemporaryDirectory() as tmp:
        extra = ["--opts", args.opts] if args.opts else []
        node("render.mjs", effect, "--sheet", "--fps", str(args.fps), "--out", tmp, *extra, write=tmp)
        made = list(Path(tmp).rglob("*.json"))
        if len(made) != 1:
            sys.exit(f"{effect} is {len(made)} effects. Name one, such as pickups/coin-spin.")
        info = json.loads(made[0].read_text())
        sheet = Image.open(made[0].with_suffix(".png")).convert("RGBA")
        rects = [f["frame"] for f in info["frames"]]
        frames = [sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])) for r in rects]
    return frames, info["meta"]["pixelfx"]["pivot"], info["meta"]["pixelfx"]["loop"]


def ending(frames, end, count, loop):
    """What comes after a cut, so it doesn't stop dead: the rest of the effect, hurried into this many frames, with less of it in each."""
    if loop:  # it has no end of its own, so it goes on as it was
        rest = [frames[(end + i) % len(frames)] for i in range(count)]
    else:
        rest = frames[end:]
        if len(rest) <= count:
            return rest
        rest = [rest[round((i + 1) * len(rest) / (count + 1))] for i in range(count)]
    out = []
    order = np.random.default_rng(0).random(rest[0].size[::-1]) if rest else None
    for i, f in enumerate(rest):
        left = 1 - (i + 1) / (count + 1)
        a = np.asarray(f).copy()
        faint = a[..., 3] < 250  # dust, smoke and glow get thinner
        a[faint, 3] = a[faint, 3] * left
        if loop:  # and what's solid goes pixel by pixel. An effect that ends breaks it up by itself
            a[~faint & (order >= left)] = 0
        out.append(Image.fromarray(a))
    return out


def frames_of(effect, args):
    """The effect's frames on transparency, cut to the part and the size that's asked for, and where its origin is."""
    fade = getattr(args, "fade", None)
    if fade and not args.seconds:
        sys.exit("--fade is for an effect that's cut short, so it needs --seconds: when the fade starts.")
    frames, pivot, loop = play_on(effect, args) if getattr(args, "on", None) else play(effect, args)
    whole = frames
    if not loop:
        while len(whole) > 1 and not whole[-1].getchannel("A").getbbox():
            whole = whole[:-1]
    start = round(args.start * args.fps)
    end = start + round(args.seconds * args.fps) if args.seconds else None
    frames = frames[start:end]
    if fade:
        frames += ending(whole, end, max(1, round(fade * args.fps)), loop)
        loop = False
    boxes = [box for f in frames if (box := f.getchannel("A").getbbox())]
    if not boxes:
        sys.exit("There's nothing to see in that part of it.")
    if (fade or not args.seconds) and not loop:
        while not frames[-1].getchannel("A").getbbox():
            frames.pop()
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    return [f.crop(box) for f in frames], (pivot[0] - box[0], pivot[1] - box[1]), loop


def cmd_list(args):
    found = node("list.mjs", *args.words)
    if args.on:
        lines = [line for line in found.splitlines() if line.strip() and uses_sprite(line.split()[0])]
        found = "\n".join([*lines, "", f"{len(lines)} effects that draw on the character", ""])
    print(found, end="")


def cmd_preview(args):
    if args.scale < 1:
        sys.exit("--scale is 1 or more.")
    d = out_dir(args)
    STILLS.mkdir(parents=True, exist_ok=True)
    for effect in args.effect:
        frames, pivot, loop = frames_of(effect, args)
        w, h = frames[0].size
        if Path(args.bg).is_file():
            # Over a picture of the game, at the picture's own size, with the effect in its middle.
            back = Image.open(args.bg).convert("RGBA")
            at = ((back.width - w * args.scale) // 2, (back.height - h * args.scale) // 2)
        else:
            back = Image.new("RGBA", ((w + 16) * args.scale, (h + 16) * args.scale), args.bg)
            at = (8 * args.scale, 8 * args.scale)
        shown = []
        for f in frames:
            big = Image.new("RGBA", back.size)
            big.paste(f.resize((w * args.scale, h * args.scale), Image.NEAREST), at)
            shown.append(Image.alpha_composite(back, big).convert("RGB"))
        stem = args.name + (f"-{effect.split('/')[-1]}" if len(args.effect) > 1 else "")
        moving = free_name(d, stem, ".webp")
        still = STILLS / f"{d.name}-{moving.stem}-frames.png"
        shown[0].save(moving, save_all=True, append_images=shown[1:], duration=round(1000 / args.fps), loop=0, lossless=True)
        picks = [shown[round(i * (len(shown) - 1) / 11)] for i in range(12)] if len(shown) > 12 else shown
        tw = min(400, back.width)
        th = round(back.height * tw / back.width)
        contact = Image.new("RGB", (4 * (tw + 4), math.ceil(len(picks) / 4) * (th + 4)), "white")
        for i, f in enumerate(picks):
            contact.paste(f.resize((tw, th), Image.NEAREST), (i % 4 * (tw + 4), i // 4 * (th + 4)))
        contact.save(still)
        log(d, {"kind": "effect", "what": args.name, "file": moving.name, "effect": effect, "opts": args.opts, "fps": args.fps,
                "start": args.start, "seconds": args.seconds, "fade": args.fade, "on": args.on})
        print(moving, f"{len(frames)} frames of {w}x{h},", "a loop" if loop else "plays once")
        print(still)


def cmd_sheet(args):
    if args.output.suffix != ".webp":
        sys.exit("-o is a .webp file.")
    write_sheet(args, args.output, args.output)
    print("made with: assetcraft effect", shlex.join(sys.argv[1:]))


def write_sheet(args, path, shown):
    """The game's sheet, at `path`. `shown` is where it's going to be, to print."""
    frames, pivot, loop = frames_of(args.effect, args)
    w, h = frames[0].size
    if args.size or (w, h) not in SCENES:
        size = args.size or fit_size(w, h)
        if size < max(w, h):
            sys.exit(f"It's {w}x{h}, so --size is {fit_size(w, h)} or more. --start, --seconds and --opts can make it smaller.")
        dx, dy = (size - w) // 2, (size - h) // 2
        frames = [f.crop((-dx, -dy, size - dx, size - dy)) for f in frames]
        pivot, w, h = (pivot[0] + dx, pivot[1] + dy), size, size
    cols = min(len(frames), args.max_width // w)
    if not cols:
        sys.exit(f"One frame is {w} wide, more than --max-width.")
    sheet = Image.new("RGBA", (cols * w, math.ceil(len(frames) / cols) * h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i % cols * w, i // cols * h))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, lossless=True, method=6)
    print(shown, f"{path.stat().st_size / 1024:.0f} KB, {sheet.width}x{sheet.height}")
    print(json.dumps({"w": w, "h": h, "frames": len(frames)}), f"duration {round(len(frames) * 1000 / args.fps)} ms,",
          f"origin ({pivot[0] / w:.3f}, {pivot[1] / h:.3f}),", "a loop" if loop else "plays once")


app = command.app(__doc__)
Opts = Annotated[str | None, typer.Option("--opts", help='the effect\'s options as JSON, e.g. {"palette": ["#102", "#43a", "#fff"], "seed": 4}')]
Fps = Annotated[int, typer.Option("--fps")]
Start = Annotated[float, typer.Option("--start", help="seconds to skip")]
Seconds = Annotated[float | None, typer.Option("--seconds", help="how much of it to take (default: all)")]
Fade = Annotated[float | None, typer.Option("--fade", help="after --seconds, hurry through the rest in this many more, thinning out, instead of stopping dead")]
On = Annotated[str | None, typer.Option("--on", metavar="SPRITE", help="play it on this sprite, which is then in the frames: a picture on "
                                                                          "transparency, or a frame of an animation, such as goblin/turn@24")]


@app.command("list", help="effects whose name, tags or description have these words")
def list_command(
    words: Annotated[list[str] | None, typer.Argument(show_default=False)] = None,
    on: Annotated[bool, typer.Option("--on", help="only those that can play on a sprite of the game's")] = False,
):
    command.run(cmd_list, {**locals(), "words": words or []}, cmd="list")


@app.command("preview", help="a moving .webp and a sheet of stills, to look at and choose from")
def preview(
    effect: Annotated[list[str], typer.Argument(help="such as pickups/coin-spin", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<thing>/<what>, such as robot/dust")],
    out: Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assets/<thing>)")] = None,
    bg: Annotated[str, typer.Option("--bg", help="a color, or a picture of the game to show it over")] = "#16141f",
    scale: Annotated[int, typer.Option("--scale", help="how many pixels of the preview one of the effect's takes")] = 3,
    opts: Opts = None, fps: Fps = 15, start: Start = 0, seconds: Seconds = None, fade: Fade = None, on: On = None,
):
    command.run(cmd_preview, locals(), cmd="preview")


@app.command("sheet", help="the game's file: a lossless .webp of equal frames on transparency")
def sheet(
    effect: Annotated[str, typer.Argument(show_default=False)],
    output: Annotated[Path, typer.Option("-o", "--output")],
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="the square frame (default: the smallest standard one it fits)")] = None,
    max_width: Annotated[int, typer.Option("--max-width", help="the frames go on to another row past this")] = 2048,
    opts: Opts = None, fps: Fps = 15, start: Start = 0, seconds: Seconds = None, fade: Fade = None, on: On = None,
):
    command.run(cmd_sheet, locals(), cmd="sheet")


def main():
    command.start(app, "effect")
