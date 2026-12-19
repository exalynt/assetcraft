"""Clears away what's left once something is finished. It only lists what would go, until it's run again with --yes.

  <thing>         .assets/<thing>/ in this repository: every version, preview, sheet and sound made for it
  <thing>/<what>  only that one, such as a sound the user doesn't want after all
  --takes         also the clips, overlays and large pictures in ~/.local/share/assetcraft. What's accepted can still be changed after that, with
                  `assetcraft reopen`. The rest can only be made again
  --comfyui       the copies ComfyUI keeps of what assetcraft sent it and got back, for every repository, and those jobs in its history

Without any of these, it lists what there is. Saved voices, the models, what's kept in .assetcraft/, the game's own files and what others
made in ComfyUI are never touched.
"""
from typing import Annotated, Literal

import typer

from ..game.clean import clean_all
from ..game.made import KINDS
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def clean(
    thing: Annotated[list[str] | None, typer.Argument(help="a folder in .assets/, such as robot, or one "
                                                           "thing in it, such as robot/jump", show_default=False)] = None,
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="with robot/jump, when two have that name, such "
                                                                              "as an animation and its sound")] = None,
    takes: Annotated[bool, typer.Option("--takes", help="also delete its clips, overlays and large pictures, for when it's final")] = False,
    comfyui: Annotated[bool, typer.Option("--comfyui", help="the copies in ComfyUI, for every repository")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="delete it. There's no way back, since git has none of it")] = False,
):
    if takes and not thing:
        command.wrong("--takes goes with a <thing>.")
    if yes and not thing and not comfyui:
        command.wrong("--yes goes with a <thing> or --comfyui.")
    command.run(clean_all, {**locals(), "thing": thing or []})


def main():
    command.start(app, "clean")
