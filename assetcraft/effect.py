"""Find pixelfx's pixel-art effects, look at them, and export them as sheets for a game.

pixelfx is a fixed copy in ~/pixelfx. Its code runs in a Node that can only read that folder and write to a temporary
one, with no other programs.
"""
import argparse
import json
import math
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from .assets import HOME, SCENES, SIZES, fit_size, free_name, log, out_dir

STILLS = HOME / "previews"  # for the agent to look at
PIXELFX = Path(os.environ.get("PIXELFX_DIR", Path.home() / "pixelfx"))


def node(tool, *args, write=None):
    if not (PIXELFX / "tools").is_dir():
        sys.exit(f"pixelfx isn't in {PIXELFX}. assetcraft's install.sh gets it.")
    allow = [f"--allow-fs-read={PIXELFX}"]
    if write:
        allow += [f"--allow-fs-read={write}", f"--allow-fs-write={write}"]
    r = subprocess.run(["node", "--permission", *allow, str(PIXELFX / "tools" / tool), *args], capture_output=True, text=True)
    if r.returncode or "no effect matches" in r.stderr:
        sys.exit((r.stderr or r.stdout).strip()[-2000:])
    return r.stdout


def frames_of(effect, args):
    """The effect's frames on transparency, cut to the part and the size that's asked for, and where its origin is."""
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
    start = round(args.start * args.fps)
    end = start + round(args.seconds * args.fps) if args.seconds else None
    frames = frames[start:end]
    boxes = [box for f in frames if (box := f.getchannel("A").getbbox())]
    if not boxes:
        sys.exit("There's nothing to see in that part of it.")
    if not args.seconds and not info["meta"]["pixelfx"]["loop"]:
        while not frames[-1].getchannel("A").getbbox():
            frames.pop()
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    pivot = info["meta"]["pixelfx"]["pivot"]
    return [f.crop(box) for f in frames], (pivot[0] - box[0], pivot[1] - box[1]), info["meta"]["pixelfx"]["loop"]


def cmd_list(args):
    print(node("list.mjs", *args.words), end="")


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
        log(d, {"kind": "effect", "file": moving.name, "effect": effect, "opts": args.opts, "fps": args.fps,
                "start": args.start, "seconds": args.seconds})
        print(moving, f"{len(frames)} frames of {w}x{h},", "a loop" if loop else "plays once")
        print(still)


def cmd_sheet(args):
    if args.output.suffix != ".webp":
        sys.exit("-o is a .webp file.")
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
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output, lossless=True, method=6)
    print(args.output, f"{args.output.stat().st_size / 1024:.0f} KB, {sheet.width}x{sheet.height}")
    print(json.dumps({"w": w, "h": h, "frames": len(frames)}), f"duration {round(len(frames) * 1000 / args.fps)} ms,",
          f"origin ({pivot[0] / w:.3f}, {pivot[1] / h:.3f}),", "a loop" if loop else "plays once")
    print("made with: assetcraft effect", shlex.join(sys.argv[1:]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("list", help="effects whose name, tags or description have these words")
    sp.add_argument("words", nargs="*")
    sp.set_defaults(fn=cmd_list)

    def part(sp):
        sp.add_argument("--opts", help='the effect\'s options as JSON, e.g. {"palette": ["#102", "#43a", "#fff"], "seed": 4}')
        sp.add_argument("--fps", type=int, default=15)
        sp.add_argument("--start", type=float, default=0, help="seconds to skip")
        sp.add_argument("--seconds", type=float, help="how much of it to take (default: all)")

    sp = sub.add_parser("preview", help="a moving .webp and a sheet of stills, to look at and choose from")
    sp.add_argument("effect", nargs="+", help="such as pickups/coin-spin")
    sp.add_argument("-o", "--out", help="another folder (default: <repo>/.assets/<thing>)")
    sp.add_argument("--name", required=True, help="<thing>/<what>, such as robot/dust")
    sp.add_argument("--bg", default="#16141f", help="a color, or a picture of the game to show it over")
    sp.add_argument("--scale", type=int, default=3, help="how many pixels of the preview one of the effect's takes")
    part(sp)
    sp.set_defaults(fn=cmd_preview)

    sp = sub.add_parser("sheet", help="the game's file: a lossless .webp of equal frames on transparency")
    sp.add_argument("effect")
    sp.add_argument("-o", "--output", type=Path, required=True)
    sp.add_argument("--size", type=int, choices=SIZES, help="the square frame (default: the smallest standard one it fits)")
    sp.add_argument("--max-width", type=int, default=2048, help="the frames go on to another row past this")
    part(sp)
    sp.set_defaults(fn=cmd_sheet)

    args = p.parse_args()
    args.fn(args)

