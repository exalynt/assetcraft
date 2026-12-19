"""Runs pixelfx, in a Node that can only read its folder and write to a temporary one, with no other programs."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from ..animation.takes import sprite_of
from ..install.pixelfx import PIXELFX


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


def play_on(effect, on, fps, opts):
    """Every frame of the effect on a sprite of the game's, with the sprite in it. Its origin is the middle of the sprite's feet."""
    if not uses_sprite(effect):
        sys.exit(f"{effect} doesn't draw on a character. `assetcraft effect list --on` has those that do, and `assetcraft animate fx` adds any other.")
    sprite = sprite_of(on) if isinstance(on, str) else on.pic  # a scene has the picture itself
    a = np.asarray(sprite.crop(sprite.getbbox())).astype("uint32")
    h, w = a.shape[:2]
    colors = np.where(a[..., 3] > 0, 255 << 24 | a[..., 2] << 16 | a[..., 1] << 8 | a[..., 0], 0)
    with tempfile.TemporaryDirectory() as tmp:
        # As pixelfx describes its own character, which is 24x38: from the middle of its feet, with its chest at 26 of the 38.
        (Path(tmp) / "actor.json").write_text(json.dumps({
            "pixels": colors.ravel().tolist(), "x": -(w // 2), "y": -h, "w": w, "h": h, "k": 2, "head": [0, -h], "chest": [0, -round(h * 26 / 38)]}))
        script = Path(__file__).resolve().with_name("on_sprite.mjs")
        node(script, str(PIXELFX), effect, tmp, str(fps), *([opts] if opts else []), write=tmp, read=[script])
        info = json.loads((Path(tmp) / "frames.json").read_text())
        pixels = np.frombuffer((Path(tmp) / "frames.raw").read_bytes(), "uint8").reshape(info["count"], info["h"], info["w"], 4)
    if info["cut"]:
        print("CUT OFF: it goes past the largest frame.")
    return [Image.fromarray(f) for f in pixels], info["pivot"], info["loop"]


def play(effect, fps, opts):
    """Every frame of the effect, where its origin is, and whether it's a loop."""
    with tempfile.TemporaryDirectory() as tmp:
        extra = ["--opts", opts] if opts else []
        node("render.mjs", effect, "--sheet", "--fps", str(fps), "--out", tmp, *extra, write=tmp)
        made = list(Path(tmp).rglob("*.json"))
        if len(made) != 1:
            sys.exit(f"{effect} is {len(made)} effects. Name one, such as pickups/coin-spin.")
        info = json.loads(made[0].read_text())
        sheet = Image.open(made[0].with_suffix(".png")).convert("RGBA")
        rects = [f["frame"] for f in info["frames"]]
        frames = [sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])) for r in rects]
    return frames, info["meta"]["pixelfx"]["pivot"], info["meta"]["pixelfx"]["loop"]
