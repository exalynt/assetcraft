"""Find pixelfx's pixel-art effects, write new ones, look at them, and export them as sprite sheets.

pixelfx is a fixed copy, in the folder that `where` prints. An effect of the project's own is .assetcraft/drafts/<object>/<effect>.js, which `new`
starts, and <object>/<effect>.js is its name wherever an effect goes. Their code runs in a Node that can only read those and write to a
temporary folder, with no other programs.
"""
import shlex
import sys
from pathlib import Path
from typing import Annotated

import typer

from ..effects.effect import find, make_previews, new, where, write_sheet
from ..shared.sizes import SIZES
from ..shared.written import refuse_taken, remember
from . import command

app = command.app(__doc__)
Opts = Annotated[str | None, typer.Option("--opts", help='the effect\'s options as JSON, e.g. {"palette": ["#102", "#43a", "#fff"], "seed": 4}')]
Fps = Annotated[int, typer.Option("--fps", min=1)]
Start = Annotated[float, typer.Option("--start", help="seconds to skip")]
Seconds = Annotated[float | None, typer.Option("--seconds", help="how much of it to take (default: all)")]
Fade = Annotated[float | None, typer.Option("--fade", help="after --seconds, hurry through the rest in this many more, thinning out, instead of stopping dead")]
On = Annotated[str | None, typer.Option("--on", metavar="SPRITE", help="play it on this sprite, which is then in the frames: a picture on "
                                                                          "transparency, or a frame of an animation, such as goblin/turn@24")]


@app.command("list", help="effects whose name, tags or description have these words")
def list_command(
    words: Annotated[list[str] | None, typer.Argument(show_default=False)] = None,
    on: Annotated[bool, typer.Option("--on", help="only those that can play on a sprite of the project's")] = False,
):
    find(words or [], on)


@app.command("where", help="the folder pixelfx is in, or the file with an effect's code, with its options at the top")
def where_command(effect: Annotated[str | None, typer.Argument(help="such as pickups/coin-spin", show_default=False)] = None):
    where(effect)


@app.command("new", help="start an effect of the project's own, in .assetcraft/drafts/<object>/<effect>.js")
def new_command(
    name: Annotated[str, typer.Argument(help="<object>/<asset>, such as slime/burst", show_default=False)],
    loop: Annotated[bool, typer.Option("--loop", help="one that goes on, without a seam")] = False,
):
    new(name, loop)


@app.command("preview", help="a moving .webp and a sheet of stills, to look at and choose from")
def preview(
    effect: Annotated[list[str], typer.Argument(help="such as pickups/coin-spin, or slime/burst.js for the project's own", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<object>/<asset>, such as robot/dust")],
    out: Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/drafts/<object>)")] = None,
    bg: Annotated[str, typer.Option("--bg", help="a color, or a picture from the project to show it over")] = "#16141f",
    scale: Annotated[int, typer.Option("--scale", help="how many pixels of the preview one of the effect's takes")] = 3,
    opts: Opts = None, fps: Fps = 15, start: Start = 0, seconds: Seconds = None, fade: Fade = None, on: On = None,
):
    make_previews(effect, name, out=out, bg=bg, scale=scale, opts=opts, fps=fps, start=start, seconds=seconds, fade=fade, on=on)


@app.command("sheet", help="the project's file: a lossless .webp of equal frames on transparency")
def sheet(
    effect: Annotated[str, typer.Argument(show_default=False)],
    output: Annotated[Path, typer.Option("-o", "--output")],
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="the square frame (default: the smallest standard one it fits)")] = None,
    max_width: Annotated[int, typer.Option("--max-width", help="the frames go on to another row past this")] = 2048,
    replace: Annotated[bool, typer.Option("--replace", help="also over a file that isn't from here, or was changed since, and git doesn't have")] = False,
    opts: Opts = None, fps: Fps = 15, start: Start = 0, seconds: Seconds = None, fade: Fade = None, on: On = None,
):
    if output.suffix != ".webp":
        sys.exit("-o is a .webp file.")
    refuse_taken([output], replace)
    write_sheet(effect, output, output, size=size, max_width=max_width, opts=opts, fps=fps, start=start, seconds=seconds, fade=fade, on=on)
    remember([output])
    print("made with: assetcraft effect", shlex.join(sys.argv[1:]))


def main():
    command.start(app, "effect")
