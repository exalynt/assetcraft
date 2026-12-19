"""Makes music or ambience play round and round without a gap or a jump.

  assetcraft loop .assetcraft/assets/swamp/battle-s1.mp3            battle-s1-loop.mp3, and battle-s1-loop-join.mp3 to hear where it starts again
  assetcraft loop .assetcraft/assets/swamp/battle-s1.mp3 --pick 2   the next best place, when the first can be heard

It looks for two moments that sound alike, and keeps what's between them. Just before the second, it fades into what came before the first, so
the end runs into the start as it did in the whole piece.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..sound.loop import make_loop
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def loop(
    input: Annotated[Path, typer.Argument(help="a piece of music, or a sound that goes on, such as rain", show_default=False)],
    pick: Annotated[int, typer.Option("--pick", help="1 is the best place to join, 2 the next, and so on")] = 1,
    min: Annotated[float | None, typer.Option("--min", help="seconds it lasts at least (default: half of what can be heard)")] = None,
    fade: Annotated[float | None, typer.Option("--fade", help="seconds of the fade at the join (default: 0.25 for music, 1.5 for a sound)")] = None,
    format: Annotated[Literal["mp3", "opus", "flac"] | None, typer.Option("--format", help="default: the same as the input")] = None,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="default: the input's name with -loop, beside it")] = None,
):
    command.run(make_loop, locals())


def main():
    command.start(app, "loop")
