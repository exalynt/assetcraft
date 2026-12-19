"""Makes pictures, and turns them into pixel art."""
from typing import Annotated

import typer

from ..pictures.cutout import cut_out_all
from ..pictures.image import make_images
from ..pictures.pixelate import pixelate_all
from ..shared.sizes import SIZES
from . import command
from .options import N, Name, Out, Seed

app = command.app()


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
    threshold: Annotated[int, typer.Option("--threshold", help="with --keep-*, how much a pixel must change to be taken from the edit (0-255)")] = 40,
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
    colors: Annotated[int, typer.Option("--colors")] = 32,
    palette: Annotated[str | None, typer.Option("--palette", help="use these instead: comma-separated hex colors, or a finished sprite's file")] = None,
    scale: Annotated[int, typer.Option("--scale", help="enlarge the result by whole pixels")] = 1,
    transparent: Annotated[str | None, typer.Option("--transparent", help="remove the background: model (BiRefNet), auto "
                                                                          "(the corners' color) or #rrggbb")] = None,
    tolerance: Annotated[float, typer.Option("--tolerance", help="with auto or a color, the distance counted as background")] = 40,
):
    command.run(pixelate_all, locals())
