"""Says how loud sounds are, and makes a copy of one at another loudness.

  assetcraft level art/*.mp3                              how loud each one is, and its peak. It changes nothing
  assetcraft level .assetcraft/assets/swamp/splash-s2.mp3 --to -30   splash-s2-level.mp3, at that loudness

Every sound, spoken line and piece of music made here comes out at LEVEL, so a game that plays two of them at the same volume hears them equally
loud. How loud each one should be in the game is the game's to say. The scale is LUFS, where 0 is as loud as a file can be, and 6 less is clearly
quieter. A sound effect goes by its loudest moment, or the silence after it would count. Speech and music go by all of it.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from ..sound.level import measure
from . import command
from .options import lufs

app = command.app()


@app.command(help=command.text(__doc__))
def level(
    input: Annotated[list[Path], typer.Argument(help="any sound files, also those that aren't from here", show_default=False)],
    to: Annotated[float | None, typer.Option("--to", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"write a copy of each at this loudness, such as -30. What's made here is at {LEVEL:g}")] = None,
    by: Annotated[Literal["moment", "whole"] | None, typer.Option("--by", help="how to measure: its loudest moment, or all of "
                                                                               "it (default: by what it is)")] = None,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="with --to and one input (default: its name with -level, beside it)")] = None,
):
    command.run(measure, locals())


def main():
    command.start(app, "level")
