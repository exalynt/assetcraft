"""Puts sounds through filters, which change how they sound: a robot's voice, a radio's, a cave's. A layer puts another sound on it.

  assetcraft filter .assetcraft/drafts/drone/hello-s1.mp3 --filter 'ring hz=55' --filter 'comb ms=9'   hello-s1-filtered.mp3, beside it
  assetcraft filter .assetcraft/drafts/drone/hello-s1.mp3 --filter 'layer drone/beep place=pauses'     a published beep in each pause
  assetcraft filter .assetcraft/drafts/drone/hello-s1.mp3 --filter 'layer tone hz=1800 ms=60 place=after'   a beep made here, after it
  assetcraft filter --list                                       every filter, with its settings

The sound goes through each filter in the order given. Each has a mix, from 0 for none of it to 1 for all of it, and any setting that isn't given
is at its default. What's made is another version of the same asset, at the same loudness as everything else.

voice, sfx and music take --filter too, and a voice profile can have filters of its own, which every line made in it goes through.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from ..sound.filters import filter_files
from . import command
from .options import Filters, lufs

app = command.app()


@app.command(help=command.text(__doc__), no_args_is_help=True)
def filter(
    input: Annotated[list[Path] | None, typer.Argument(help="any sound files, also those that aren't from here", show_default=False)] = None,
    filter: Filters = None,
    list: Annotated[bool, typer.Option("--list", help="every filter, what it's for, and its settings")] = False,
    level: Annotated[float | None, typer.Option("--level", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"how loud it comes out, in LUFS (default: {LEVEL:g}, the same for every sound), or off, "
                                                     "for as loud at its peak as it was")] = LEVEL,
    format: Annotated[Literal["mp3", "opus", "flac"] | None, typer.Option("--format", help="default: the same as the input")] = None,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="with one input (default: its name with -filtered, beside it)")] = None,
):
    command.run(filter_files, locals())


def main():
    command.start(app, "filter")
