"""Runs pixelfx, in a Node that can only read its folder and write to a temporary one, with no other programs.

An effect of the game's own runs in a copy of pixelfx in a temporary folder, since its tools only run what's in
their own, and nothing is ever written to the one that's installed.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from ..animation.takes import sprite_of
from ..install.pixelfx import PIXELFX

OWN = "game"  # the category of the game's own in that copy. pixelfx has none called that
# The code can come from any repository, and Node 24 doesn't keep it off the network, so it gets none of the user's variables.
NO_ENV = "data:text/javascript,for (const name in process.env) delete process.env[name]"


def there():
    if not (PIXELFX / "tools").is_dir():
        sys.exit(f"pixelfx isn't in {PIXELFX}. To get it, run: assetcraft install")
    return PIXELFX


# docqet:implements rule:effect-code-is-confined
# docqet:gap gap:effect-code-can-use-network
def node(tool, *args, write=None, read=(), pixelfx=None, code=None):
    """Run one of pixelfx's tools, or a script of ours by its whole path. `code` is an effect of the game's own that it runs."""
    pixelfx = pixelfx or there()
    allow = [f"--allow-fs-read={p}" for p in (pixelfx, *read)]
    if write:
        allow += [f"--allow-fs-read={write}", f"--allow-fs-write={write}"]
    r = subprocess.run(["node", "--permission", *allow, "--import", NO_ENV, str(pixelfx / "tools" / tool), *args], capture_output=True, text=True)
    if r.returncode or "no effect matches" in r.stderr:
        wrong = (r.stderr or r.stdout).strip()
        if code:  # where it is, and not where it ran
            ran = pixelfx / "src" / "fx" / OWN / code.name
            if "SyntaxError" in wrong:  # which doesn't say its line until it's only checked
                wrong = subprocess.run(["node", "--check", str(ran)], capture_output=True, text=True).stderr.partition("\n    at ")[0] or wrong
            wrong = wrong.replace(f"file://{ran}", str(code)).replace(str(ran), str(code))
        sys.exit(wrong[-2000:])
    return r.stdout


def copied(to):
    """What's needed of pixelfx to run an effect of the game's own, in a folder where one can be put."""
    to = to.resolve()  # Node's limits are on real paths, and a temporary folder can be a link
    for part in ("src", "tools"):
        shutil.copytree(there() / part, to / part)
    shutil.copyfile(PIXELFX / "package.json", to / "package.json")
    (to / "src" / "fx" / OWN).mkdir()
    return to


def placed(effect, code, tmp):
    """The pixelfx to run it in, and what it's called there."""
    if not code:
        return there(), effect
    pixelfx = copied(tmp / "pixelfx")
    shutil.copyfile(code, pixelfx / "src" / "fx" / OWN / code.name)
    return pixelfx, f"{OWN}/{code.stem}"


def uses_sprite(effect, code=None):
    """Whether it draws on the character itself, by its outline and its colors, and not only beside it."""
    code = code or PIXELFX / "src" / "fx" / f"{effect}.js"
    return code.is_file() and "o.actor" in code.read_text()


def play_on(effect, on, fps, opts, code=None):
    """Every frame of the effect on a sprite of the game's, with the sprite in it. Its origin is the middle of the sprite's feet."""
    if not uses_sprite(effect, code):
        sys.exit(f"{effect} doesn't draw on a character. `assetcraft effect list --on` has those that do, and `assetcraft animate fx` adds any other.")
    sprite = sprite_of(on) if isinstance(on, str) else on.pic  # a sequence has the picture itself
    a = np.asarray(sprite.crop(sprite.getbbox())).astype("uint32")
    h, w = a.shape[:2]
    colors = np.where(a[..., 3] > 0, 255 << 24 | a[..., 2] << 16 | a[..., 1] << 8 | a[..., 0], 0)
    with tempfile.TemporaryDirectory() as tmp:
        pixelfx, name = placed(effect, code, Path(tmp))
        out = Path(tmp) / "out"
        out.mkdir()
        # As pixelfx describes its own character, which is 24x38: from the middle of its feet, with its chest at 26 of the 38.
        (out / "actor.json").write_text(json.dumps({
            "pixels": colors.ravel().tolist(), "x": -(w // 2), "y": -h, "w": w, "h": h, "k": 2, "head": [0, -h], "chest": [0, -round(h * 26 / 38)]}))
        script = Path(__file__).resolve().with_name("on_sprite.mjs")
        node(script, str(pixelfx), name, str(out), str(fps), *([opts] if opts else []), write=out, read=[script], pixelfx=pixelfx, code=code)
        info = json.loads((out / "frames.json").read_text())
        pixels = np.frombuffer((out / "frames.raw").read_bytes(), "uint8").reshape(info["count"], info["h"], info["w"], 4)
    if info["cut"]:
        print("CUT OFF: it goes past the largest frame.")
    return [Image.fromarray(f) for f in pixels], info["pivot"], info["loop"]


def play(effect, fps, opts, code=None):
    """Every frame of the effect, where its origin is, and whether it's a loop."""
    with tempfile.TemporaryDirectory() as tmp:
        pixelfx, name = placed(effect, code, Path(tmp))
        out = Path(tmp) / "out"
        out.mkdir()
        extra = ["--opts", opts] if opts else []
        node("render.mjs", name, "--sheet", "--fps", str(fps), "--out", str(out), *extra, write=out, pixelfx=pixelfx, code=code)
        made = list(out.rglob("*.json"))
        if len(made) != 1:
            sys.exit(f"{effect} is {len(made)} effects. Name one, such as pickups/coin-spin.")
        info = json.loads(made[0].read_text())
        sheet = Image.open(made[0].with_suffix(".png")).convert("RGBA")
        rects = [f["frame"] for f in info["frames"]]
        frames = [sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])) for r in rects]
    return frames, info["meta"]["pixelfx"]["pivot"], info["meta"]["pixelfx"]["loop"]


def template(object, what, loop):
    """The code pixelfx starts a new effect with."""
    with tempfile.TemporaryDirectory() as tmp:
        pixelfx = copied(Path(tmp) / "pixelfx")
        folder = pixelfx / "src" / "fx" / OWN
        node("new.mjs", f"{OWN}/{what}", *(["--loop"] if loop else []), write=folder, pixelfx=pixelfx)
        return (folder / f"{what}.js").read_text().replace(f'tags: ["{OWN}"]', f'tags: ["{object}"]')
