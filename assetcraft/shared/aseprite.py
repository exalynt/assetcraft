"""Aseprite, when the user has it. Nothing here needs it (see docs/aseprite.md)."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STEAM = "steamapps/common/Aseprite"


def places():
    """Where it's usually installed: on Windows, also as it's reached from WSL, on a Mac and on Linux."""
    home = Path.home()
    for drive in ("/mnt/c", "C:/"):
        yield Path(drive, "Program Files/Aseprite/Aseprite.exe")
        yield Path(drive, "Program Files (x86)/Steam", STEAM, "Aseprite.exe")
    yield Path("/Applications/Aseprite.app/Contents/MacOS/aseprite")
    yield home / "Library/Application Support/Steam" / STEAM / "Aseprite.app/Contents/MacOS/aseprite"
    yield home / ".steam/steam" / STEAM / "aseprite"
    yield home / ".local/share/Steam" / STEAM / "aseprite"


def find():
    """Its program, or None. ASEPRITE_PATH says where it is, as it does for its MCP server."""
    if said := os.environ.get("ASEPRITE_PATH"):
        return Path(found) if (found := shutil.which(said)) else None
    if found := shutil.which("aseprite"):
        return Path(found)
    return next((p for p in places() if p.is_file()), None)


def summary():
    """One line for `assetcraft status`."""
    if program := find():
        return f"Aseprite: {program}"
    said = os.environ.get("ASEPRITE_PATH")
    return "Aseprite: " + (f"not at {said}, where ASEPRITE_PATH says" if said else "not here") + ". It's optional: touching up makes a PNG instead"


def windows_path(program, path):
    """A path as the Windows Aseprite names it, when it's run from WSL. None when this computer's own is right."""
    if program.suffix.lower() != ".exe" or os.name == "nt":
        return None
    return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()  # it only knows files that exist


def write_frames(program, strip, out, w, h, seconds, layer):
    """An Aseprite file with a frame for each of the pictures side by side in `strip`, on one layer, each shown for so many seconds."""
    out.touch()  # for its Windows path
    run(program, f"""
local strip = Image{{ fromFile = app.params.file0 }}
local sprite = Sprite({w}, {h}, ColorMode.RGB)
local times = {{ {", ".join(map(str, seconds))} }}
sprite.layers[1].name = "{layer}"
for i, seconds in ipairs(times) do
  if i > 1 then sprite:newEmptyFrame(i) end
  sprite.frames[i].duration = seconds
  local cel = Image({w}, {h}, ColorMode.RGB)
  cel:drawImage(strip, Point(-(i - 1) * {w}, 0))
  sprite:newCel(sprite.layers[1], i, cel, Point(0, 0))
end
sprite:saveAs(app.params.file1)
""", strip, out)


def read_frames(program, file, strip, w, h, count):
    """Its frames side by side in `strip` again, with whatever layers it has by now as one."""
    run(program, f"""
local sprite = app.open(app.params.file1)
if #sprite.frames ~= {count} or sprite.width ~= {w} or sprite.height ~= {h} then
  error("it has to stay {count} frame{'s' if count != 1 else ''} of {w}x{h}")
end
local strip = Image({w * count}, {h}, ColorMode.RGB)
for i = 1, #sprite.frames do
  local page = Image({w}, {h}, ColorMode.RGB)
  page:drawSprite(sprite, i)
  strip:drawImage(page, Point((i - 1) * {w}, 0))
end
strip:saveAs(app.params.file0)
""", strip, file)


def run(program, script, *files):
    """Run a Lua script in it, with these files as its params file0, file1 and so on."""
    with tempfile.TemporaryDirectory(dir=files[0].parent) as tmp:
        lua = Path(tmp) / "run.lua"
        lua.write_text(script)
        lua, *names = (windows_path(program, f) or str(f) for f in (lua, *files))
        params = [x for i, name in enumerate(names) for x in ("--script-param", f"file{i}={name}")]
        r = subprocess.run([str(program), "-b", *params, "--script", lua], capture_output=True, text=True)
    if r.returncode or "rror" in r.stdout + r.stderr:
        sys.exit(f"Aseprite: {(r.stdout + r.stderr).strip()[-1500:]}")
