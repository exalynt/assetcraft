"""Makes pictures, and turns them into pixel art."""
import argparse
import re
from typing import Annotated

import typer

from ..game.remake import pixelate_like, remake
from ..game.touchup import touch_up
from ..pictures.cutout import cut_out_all
from ..pictures.image import THRESHOLD, make_images
from ..pictures.pixelate import pixelate_all
from ..shared.sizes import SIZES
from . import command
from .options import N, Name, Out, Seed

app = command.app()


def box(text):
    if not re.fullmatch(r"\d+,\d+,[1-9]\d*,[1-9]\d*", text):
        raise argparse.ArgumentTypeError("x,y,w,h in the large picture's own pixels, such as 0,0,1024,880")
    return tuple(map(int, text.split(",")))


@app.command("image", help="FLUX.2 klein 4B, with the pixel-art LoRA by default")
def image(
    prompt: Annotated[str, typer.Argument(show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1,
    width: Annotated[int | None, typer.Option("-W", "--width")] = None,
    height: Annotated[int | None, typer.Option("-H", "--height")] = None,
    lora: Annotated[float, typer.Option("--lora", help="pixel-art LoRA strength, 0 turns it off")] = 1.0,
    ref: Annotated[list[str], typer.Option("--ref", help="reference image; repeat for image 1, image 2...")] = [],  # noqa: B006
    keep_box: Annotated[str | None, typer.Option("--keep-box", help="x,y,w,h: change only this box of the first --ref")] = None,
    keep_mask: Annotated[str | None, typer.Option("--keep-mask", help="image, white where the first --ref may change")] = None,
    threshold: Annotated[int, typer.Option("--threshold", help="with --keep-*, how much a pixel must change to be taken from the edit (0-255)")] = THRESHOLD,
):
    command.run(make_images, locals())


@app.command("cutout", help="make an image's background transparent (BiRefNet)")
def cutout(
    input: Annotated[list[str], typer.Argument(show_default=False)],
    output: Annotated[str, typer.Option("-o", "--output", help="a file, or a folder for several inputs")],
):
    command.run(cut_out_all, locals())


@app.command("pixelate", help="snap images to a true pixel grid; several share one palette")
def pixelate(
    input: Annotated[list[str], typer.Argument(show_default=False)],
    output: Annotated[str, typer.Option("-o", "--output", help="a file, or a folder for several inputs")],
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="for a sprite: the finished square frame, with the subject standing in its middle")] = None,
    tall: Annotated[int | None, typer.Option("--tall", help="with --size, how many pixels tall the (first) subject is (default: it fills the frame)")] = None,
    width: Annotated[int | None, typer.Option("-w", "--width", help="for a whole scene: how many pixels wide it becomes")] = None,
    each: Annotated[bool, typer.Option("--each", help="the inputs are versions to choose from: each gets a palette and a size of its own. "
                                                      "-o robot.png makes robot-s1.png, robot-s2.png and so on")] = False,
    like: Annotated[str | None, typer.Option("--like", metavar="NAME", help="for changed versions of a published picture's large one, from `remake`: its "
                                                                          "size, place and colors, and its own pixels wherever nothing changed")] = None,
    new_colors: Annotated[str | None, typer.Option("--new-colors", help="with --like, the hex colors that it may have besides those, "
                                                                          "separated by commas (default: up to 3, when what changed needs them)")] = None,
    same_colors: Annotated[bool, typer.Option("--same-colors", help="with --like, only the colors that one has")] = False,
    colors: Annotated[int, typer.Option("--colors")] = 32,
    palette: Annotated[str | None, typer.Option("--palette", help="use these instead: comma-separated hex colors, or a finished sprite's file")] = None,
    scale: Annotated[int, typer.Option("--scale", help="enlarge the result by whole pixels")] = 1,
    transparent: Annotated[str | None, typer.Option("--transparent", help="remove the background: model (BiRefNet), auto "
                                                                          "(the corners' color) or #rrggbb")] = None,
    tolerance: Annotated[float, typer.Option("--tolerance", help="with auto or a color, the distance counted as background")] = 40,
    crop: Annotated[str | None, typer.Option("--crop", parser=command.parser(box), metavar="X,Y,W,H",
                                             help="only this box of each input, in its own pixels, before the background goes and the size "
                                                  "is worked out. A subject it cuts off at the bottom sits on the frame's bottom edge")] = None,
):
    if like and (size or tall or width or palette or crop):  # and --each is how it does several anyway
        command.wrong("--like has the size, the crop and the colors already. Only --new-colors goes with it.")
    if (new_colors or same_colors) and not like:
        command.wrong("--new-colors and --same-colors go with --like. Without that, it's --palette.")
    if new_colors and same_colors:
        command.wrong("Give --new-colors or --same-colors.")
    command.run(pixelate_like if like else pixelate_all, locals())


@app.command("remake", help="bring back the large picture that a published one was made from, to change a part of it")
def remake_command(name: Annotated[str, typer.Argument(help="a published picture, <object>/<asset>, such as robot/robot", show_default=False)]):
    """It's drawn again from what git has, when it isn't on this computer, and says whether it's the same."""
    command.run(remake, locals())


@app.command("touchup", help="a finished picture out to be fixed by hand, in Aseprite if it's here or else as a PNG, and back. An animation: animate touchup")
def touchup(
    what: Annotated[str, typer.Argument(help="a draft's file, or a published picture's name, such as robot/robot", show_default=False)],
    done: Annotated[bool, typer.Option("--done", help="take the fixed file back, as a new draft")] = False,
    png: Annotated[bool, typer.Option("--png", help="as a PNG, even with Aseprite here")] = False,
    over: Annotated[bool, typer.Option("--over", help="start over, without the changes that weren't taken back")] = False,
):
    if done and (png or over):
        command.wrong("--done takes back whichever file it wrote, so it goes alone.")
    command.run(touch_up, locals())
