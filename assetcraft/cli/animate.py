"""Animate a pixel-art sprite with Wan 2.2 in ComfyUI: one clip at a time, and for each the animation and its sheet.

<repo>/.assetcraft/drafts/<character>/ gets <move>.webp, the sprite alone and moving, and <move>-sheet.webp. Everything else
(Wan's frames, the settings, a numbered page of drawings) goes to ~/.local/share/assetcraft/takes/<project>/<character>/<move>/<take>/.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..animation import animate
from ..animation.takes import TICK
from ..animation.touchup import touch_up
from ..animation.wan import KINDS, SIZES
from . import command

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
    command.run(animate.make, locals(), cmd="make")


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
    sprite: Annotated[str | None, typer.Option("--sprite", help="start from this picture instead, such as the character's newer sprite")] = None,
):
    command.run(animate.make, locals(), cmd="again")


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
    command.run(animate.retime, locals())


@app.command("touchup", help="the drawings out to be fixed by hand, in Aseprite if it's here or else as a PNG, and back")
def touchup(
    name: Annotated[str, typer.Argument(show_default=False)],
    done: Annotated[bool, typer.Option("--done", help="take the fixed file back")] = False,
    png: Annotated[bool, typer.Option("--png", help="as a PNG, even with Aseprite here")] = False,
):
    if done and png:
        command.wrong("--done takes back whichever file it wrote, so it goes without --png.")
    command.run(touch_up, locals())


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
    command.run(animate.fx, locals())


@app.command("sheet", help="the approved animation as a sprite sheet, at 1x")
def sheet(
    name: Annotated[str, typer.Argument(show_default=False)],
    output: Annotated[Path, typer.Option("-o", "--output")],
):
    command.run(animate.sheet, locals())


@app.command("list", help="what's been made for this repository")
def list_command():
    animate.show_all()


def main():
    command.start(app, "animate")
