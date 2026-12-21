"""The options that several commands share."""
import argparse
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from . import command


def lufs(text):
    """What --level and --to take: LUFS, or None for `off`."""
    if text == "off":
        return None
    if not -60 <= float(text) <= -5:
        raise argparse.ArgumentTypeError("it's from -60 to -5")
    return float(text)


Name = Annotated[str, typer.Option("--name", help="<object>/<asset>, such as robot/smash")]
Out = Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/assets/<object>)")]
N = Annotated[int, typer.Option("-n", help="how many to make")]
Seed = Annotated[int, typer.Option("--seed", help="first seed; the rest count up")]
Format = Annotated[Literal["mp3", "flac", "opus"], typer.Option("--format", help="mp3 plays in VS Code, and is what most projects ship (default)")]
Level = Annotated[float | None, typer.Option("--level", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"how loud it comes out, in LUFS (default: {LEVEL:g}, the same for every sound), or off, "
                                                     "for as loud as the model made it")]
