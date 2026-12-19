"""An animation's drawings, out to Aseprite to be fixed by hand, and back."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from .export import finish
from .takes import TICK, keep_take, kept_order, open_take

ASEPRITE = Path("/mnt/c/Program Files/Aseprite/Aseprite.exe")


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


def touch_up(a):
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
