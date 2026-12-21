"""Take in a finished picture or sheet that was made somewhere else, exactly as it is. No GPU.

  assetcraft add sign.png --name shop/sign                                                  a still picture
  assetcraft add walk.webp --name cat/walk --frame 48x32 --ms 90 --loop                     a sheet, and how to play it
  assetcraft add boom.webp --name effects/boom --type effect --frame 114x114 --ms 67 --origin 57,80

It's a draft then, to look at on the canvas and to publish like the rest, and your code gets how its sheet is cut and timed the same way. A frame can
be of any size, since it isn't made here. Nothing is known of how it was made, so to change it, change it where it's from, and add it again.
"""
import argparse
import re
from pathlib import Path
from typing import Annotated

import typer

from ..pictures import add
from . import command


def two_numbers(sep, example):
    def parse(text):
        if not re.fullmatch(rf"\d+{sep}\d+", text):
            raise argparse.ArgumentTypeError(f"{text} isn't two numbers, such as {example}")
        return tuple(int(v) for v in text.split(sep))
    return parse


def times(text):
    if not re.fullmatch(r"\d+(,\d+)*", text) or min(found := [int(v) for v in text.split(",")]) < 1:
        raise argparse.ArgumentTypeError(f"{text} isn't a time in ms, such as 80, or one for each frame, such as 80,80,200")
    return found


def one_type(text):
    if text not in add.TYPES:
        raise argparse.ArgumentTypeError(f"{text} isn't one of {', '.join(add.TYPES)}")
    return text


app = command.app()


@app.command(help=command.text(__doc__))
def take_in(
    picture: Annotated[Path, typer.Argument(help="a .png or a .webp, which stays where it is", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<object>/<asset>, such as shop/sign")],
    type: Annotated[str | None, typer.Option("--type", parser=command.parser(one_type), metavar="|".join(add.TYPES),
                                             help="what it is (default: a sprite, or an animation with --frame)")] = None,
    frame: Annotated[str | None, typer.Option("--frame", parser=command.parser(two_numbers("x", "48x32")), metavar="WxH",
                                              help="for a sheet, the size of one frame. They go left to right, and then down")] = None,
    frames: Annotated[int | None, typer.Option("--frames", min=1, help="how many there are (default: up to the last with anything in it)")] = None,
    ms: Annotated[str | None, typer.Option("--ms", parser=command.parser(times), metavar="MS[,MS...]",
                                           help="how long each frame is shown, or a time for each")] = None,
    loop: Annotated[bool, typer.Option("--loop", help="it goes on and on")] = False,
    origin: Annotated[str | None, typer.Option("--origin", parser=command.parser(two_numbers(",", "57,80")), metavar="X,Y",
                                               help="for an effect, the place in a frame that goes where it happens (default: the middle)")] = None,
):
    command.run(add.add, locals())


def main():
    command.start(app, "add")
