"""One picture of an asset, a state, a scene or a whole object, for an agent to look at.

  assetcraft look troll/club            every version of an asset, the published one and the drafts, with each of their frames
  assetcraft look troll/clubbing        a state as it plays, and when each of its sounds is really heard
  assetcraft look scene:pond-fight      a scene, moment by moment
  assetcraft look troll                 one frame of everything there is of an object, all at the same size
  assetcraft look collection:swamp      one picture of each object in it. `project` is all of them
  assetcraft look troll/roar            a sound: its wave, when it's first heard and when it's loudest

It's as large as fits, by a whole number, without the empty room around it. A frame's number is the one that `cues`, `--drop` and `--keep` take, and
a cue is in red. With --grid, a place is as `at`, `--at` and `--pos` take it. The user sees it all move, with its sounds, in `assetcraft canvas`:
the last line is the link to it there. When the canvas isn't running, it's started, and opened at it, as `assetcraft link` does.
"""
import re
from pathlib import Path
from typing import Annotated

import typer

from ..canvas.link import tell
from ..project.look import look as work
from . import command
from .scene import moments

app = command.app()


def spot(text):
    if not re.fullmatch(r"-?\d+,-?\d+", text):
        raise ValueError(f"{text} isn't a place in pixels, such as 96,60")
    return tuple(int(n) for n in text.split(","))


@app.command(help=command.text(__doc__))
def look(
    what: Annotated[str, typer.Argument(help="such as toad/croak, toad, scene:pond, collection:swamp or project, or a version's file", show_default=False)],
    frame: Annotated[int | None, typer.Option("--frame", metavar="N", help="only this frame of it, by its number, with the grid", show_default=False)] = None,
    at: Annotated[str | None, typer.Option("--at", parser=command.parser(moments), metavar="MS", show_default=False,
                                           help="only these moments of a state or a scene, such as 0,400,1200")] = None,
    grid: Annotated[bool, typer.Option("--grid", help="lines with numbers, to read places off")] = False,
    mark: Annotated[str | None, typer.Option("--mark", parser=command.parser(spot), metavar="X,Y", help="put a cross there", show_default=False)] = None,
    on: Annotated[str | None, typer.Option("--on", metavar="ANIMATION", help="an overlay on only this one, with all its versions", show_default=False)] = None,
    published: Annotated[bool, typer.Option("--published", help="only what's published (default: the drafts too, or the newest)")] = False,
    out: Annotated[Path | None, typer.Option("-o", "--out", help="a folder (default: ~/.local/share/assetcraft/previews)", show_default=False)] = None,
):
    command.run(work, locals())
    tell(what)


def main():
    command.start(app, "look")
