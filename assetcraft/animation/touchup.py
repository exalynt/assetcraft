"""An animation's drawings, out to be fixed by hand, and back: in an Aseprite file if it's here, or else in a PNG."""
import sys

import numpy as np
from PIL import Image

from ..shared import aseprite
from ..shared.files import digest
from .export import finish
from .takes import TICK, keep_take, kept_order, open_take


# docqet:implements capability:touch-up-animation
def touch_up(a):
    d, s = open_take(a.name)
    return bring_back(d, s) if a.done else hand_out(d, s, None if a.png else aseprite.find(), a.png, a.over)


# docqet:implements rule:hand-changes-not-lost
def hand_out(d, s, program, asked, over):
    """One frame of Aseprite's for each drawing, or all of them side by side in a PNG."""
    out = s.get("touching")
    if not over and isinstance(out, dict) and "sha1" in out and (file := d / out["file"]).is_file() and digest(file) != out["sha1"]:
        sys.exit(f"{file} has changes in it that weren't taken back. --done does that, and --over starts over without them.")
    frames, order, size = np.load(d / "drawings.npy"), kept_order(s), s["size"]
    page = Image.fromarray(np.concatenate([frames[f] for f in order], 1))
    if program:
        strip, out = d / "strip.png", d / "touchup.aseprite"
        page.save(strip)
        ticks = {}
        for f, t in s["plan"]:
            ticks.setdefault(f, t)
        aseprite.write_frames(program, strip, out, size, size, [ticks[f] * TICK / 1000 for f in order], "character")
        print(out)
        if windows := aseprite.windows_path(program, out):
            print("the same, for a program on Windows:", windows)
    else:
        out = d / "touchup.png"
        page.save(out)
        print(out)
        print(("" if asked else "Aseprite isn't here, so it's a PNG: ") + f"{len(order)} drawings of {size}x{size} side by side, at their real size")
    s["touching"] = {"order": order, "file": out.name, "sha1": digest(out)}
    keep_take(d, s)
    print("its frames are these of Wan's:", ", ".join(f"{i}={f}" for i, f in enumerate(order, 1)))


def bring_back(d, s):
    out = s.get("touching") or sys.exit("Nothing is out for touching up. Run it without --done first.")
    if isinstance(out, list):  # from before it could be a PNG
        out = {"order": out, "file": "touchup.aseprite"}
    frames, order, size = np.load(d / "drawings.npy"), out["order"], s["size"]
    strip = file = d / out["file"]
    if not file.is_file():
        sys.exit(f"{file} is gone. Run it without --done to have it again.")
    if file.suffix == ".aseprite":
        program = aseprite.find() or sys.exit("It went out to Aseprite, which isn't here now. To start over with a PNG: run it with --png --over")
        strip = d / "strip.png"
        aseprite.read_frames(program, file, strip, size, size, len(order))
    page = np.asarray(Image.open(strip).convert("RGBA")).copy()
    if page.shape[:2] != (size, size * len(order)):
        sys.exit(f"It has to stay {len(order)} drawings of {size}x{size} side by side, {size * len(order)}x{size}. It's {page.shape[1]}x{page.shape[0]}.")
    if ((page[..., 3] > 0) & (page[..., 3] < 255)).any():
        sys.exit("Some pixels are half clear. Make each solid or empty, then run it again.")
    page[page[..., 3] == 0] = 0  # an empty pixel can have kept a color that nobody sees
    known = {tuple(c) for c in frames[frames[..., 3] > 0][:, :3]}
    got = {tuple(c) for c in page[page[..., 3] > 0][:, :3]}
    if got - known:
        print("note: new colors:", ", ".join("#%02x%02x%02x" % c for c in sorted(got - known)[:12]))
    for i, f in enumerate(order):
        new = page[:, i * size:(i + 1) * size]
        if (new != frames[f]).any():
            print(f"frame {f}: {int((new != frames[f]).any(-1).sum())} pixels touched up")
            frames[f] = new
    np.save(d / "drawings.npy", frames)
    s["touching"] = {**out, "sha1": digest(file)}  # it has nothing more to take back
    finish(d, s, frames)
