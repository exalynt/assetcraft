"""Look at a scene, and say where things stand in it.

A scene shows some part of the project with its objects in it, and can play a short script, such as two robots trading blows. It's a Markdown
file in .assetcraft/scenes/, beside the docs of the project's objects, and `assetcraft canvas` plays it. The assetcraft-scenes skill says how
to write one. An object's states, the ways that its assets are put together, are in its own doc: `preview` shows one of those by itself too, and
`tune` moves its pieces.
`assetcraft show scene:<id>` says what's in it and what happens when, and `assetcraft validate` finds what's wrong.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..project.manifest import write_manifest
from ..scenes import place, preview, tune
from . import command

app = command.app(__doc__)
Scene = Annotated[str, typer.Argument(help="its ID, such as rooftop-fight", show_default=False)]
Seen = Annotated[str, typer.Argument(help="its ID, such as rooftop-fight, or an object's state, such as volt/heavy-attack", show_default=False)]


def moments(text):
    try:
        found = [int(t) for t in str(text).split(",")]
    except ValueError:
        found = [-1]
    if min(found) < 0:
        raise ValueError(f"{text} isn't milliseconds, such as 0,400,1200")
    return found


@app.command("preview", help="the whole of it as a moving .webp, without its sounds, and a page of its moments, to look at")
def preview_command(
    scene: Seen,
    at: Annotated[str | None, typer.Option("--at", parser=command.parser(moments), metavar="MS", show_default=False,
                                           help="only the page, with these moments, such as 0,400,1200 (default: at each start, and between)")] = None,
    published: Annotated[bool, typer.Option("--published", help="only with what's published, as the project has it (default: the newest drafts)")] = False,
    out: Annotated[Path | None, typer.Option("-o", "--out", help="a folder (default: ~/.local/share/assetcraft/previews)", show_default=False)] = None,
):
    command.run(preview.preview, locals())


@app.command("place", help="write where things stand when it starts. The rest of its file stays as it is")
def place_command(
    scene: Scene,
    places: Annotated[list[str], typer.Argument(metavar="OBJECT=X,Y...", help="such as volt=140,226, the middle of where it stands", show_default=False)],
):
    command.run(place.place, locals())


@app.command("tune", help="write where and when the pieces of an object's state come on. The rest of its file stays as it is")
def tune_command(
    state: Annotated[str, typer.Argument(help="such as volt/heavy-attack", show_default=False)],
    settings: Annotated[list[str], typer.Argument(metavar="PIECE.SETTING=VALUE...", show_default=False, help=(
        "a piece by its asset's ID, and by step:2 for the second of one: spark.at=96,93, spark.after='kick.hit - 40', step.volume=0.5, spark.ms=400, "
        "spark.flip=true or spark.behind=true. hand.turn=30 turns it that many degrees to the right, and pod.sways.by=0,2 pod.sways.ms=2600 has it go 2 "
        "pixels up and down over and over: sways.turn and sways.after are the others. Both are for the first piece too, with all that goes with it. "
        "flash.follows=muzzle has it go along with a spot, and flash.offset=4,-2 is for one that follows a spot. "
        "kick.cues.hit=9 moves the cue itself, and all that waits for it. With nothing after the =, the setting is taken out"))],
):
    command.run(tune.tune, locals())
    write_manifest()  # code goes by where and when they come on


def main():
    command.start(app, "scene")
