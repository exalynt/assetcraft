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
Out = Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/drafts/<object>)")]
N = Annotated[int, typer.Option("-n", help="how many to make")]
Seed = Annotated[int, typer.Option("--seed", help="first seed; the rest count up")]
Format = Annotated[Literal["mp3", "flac", "opus"], typer.Option("--format", help="mp3 plays in VS Code, and is what most projects ship (default)")]


def a_filter(text):
    """What --filter takes, such as `ring hz=55 mix=0.85`."""
    from ..sound.filters import parse
    return parse(text)


Filters = Annotated[list[str] | None, typer.Option("--filter", parser=command.parser(a_filter), metavar="'NAME SETTING=VALUE ...'",
                                                   help="put it through a filter, such as 'reverb room=0.8', 'pitch semitones=-5' or "
                                                        "'layer drone/beep place=before', after it's made. Give it again for each filter, "
                                                        "in the order they go on. To see them: assetcraft filter --list",
                                                   show_default=False)]
Level = Annotated[float | None, typer.Option("--level", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"how loud it comes out, in LUFS (default: {LEVEL:g}, the same for every sound), or off, "
                                                     "for as loud as the model made it")]
