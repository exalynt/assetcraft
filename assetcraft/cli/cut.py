"""Keeps a part of a sound: one word of a line, a hit without the silence before it, a tail that's too long.

  assetcraft cut .assetcraft/drafts/guide/hello-s1.mp3 --from 665 --to 1420        hello-s1-cut.mp3, beside it
  assetcraft cut .assetcraft/drafts/guide/hello-s1.mp3 --to 900 --fade 0,200       its first 900 ms, fading out over the last 200

Times are in ms from the sound's start. `assetcraft level` says when a sound is heard, and `assetcraft look` shows its wave. What's made is another
version of the same asset, at the same loudness as everything else. The sound it's from stays as it is.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from ..sound.cut import cut_file
from . import command
from .options import lufs

app = command.app()


def fades(text):
    """What --fade takes: ms in and ms out, such as 10,10."""
    into, comma, away = text.partition(",")
    if not comma or not into.strip().isdecimal() or not away.strip().isdecimal():
        raise ValueError("it's the ms in and the ms out, such as 10,10")
    return int(into), int(away)


@app.command(help=command.text(__doc__))
def cut(
    input: Annotated[Path, typer.Argument(help="any sound file, also one that isn't from here", show_default=False)],
    start: Annotated[int, typer.Option("--from", min=0, metavar="MS", help="where the part that's kept starts")] = 0,
    end: Annotated[int | None, typer.Option("--to", min=1, metavar="MS", help="where it ends (default: at the sound's end)")] = None,
    fade: Annotated[str, typer.Option("--fade", parser=command.parser(fades), metavar="IN,OUT",
                                      help="ms that it fades in and out over, within that part. A few keep a cut from clicking")] = "5,5",
    level: Annotated[float | None, typer.Option("--level", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"how loud it comes out, in LUFS (default: {LEVEL:g}, the same for every sound), or off, "
                                                     "for as loud as it was")] = LEVEL,
    format: Annotated[Literal["mp3", "opus", "flac"] | None, typer.Option("--format", help="default: the same as the input")] = None,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="default: the input's name with -cut, beside it, or among "
                                                                         "the drafts for one that's published")] = None,
):
    command.run(cut_file, locals())


def main():
    command.start(app, "cut")
