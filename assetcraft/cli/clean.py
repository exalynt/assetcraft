"""Throws drafts away. It only lists what would go, until it's run again with --yes.

  <object>/<asset>   one asset's drafts, with its clips. If it was published before, it's the published one again
  <object>           all of the object's drafts
  <file in .assetcraft/drafts/>   only that version of a picture, effect or sound. The others stay, to choose from
  <object>/<asset>@<label>        the same, by what it's called, such as "troll/roar@low growl"
  --comfyui          the copies ComfyUI keeps of what assetcraft sent it and got back, for every repository, and those jobs in its history

`assetcraft publish` already clears away the versions that weren't picked, so this is for what isn't wanted after all. Without any of
these, it lists the drafts there are. What's published, the project's own files, saved voices, the models and what others made in ComfyUI
are never touched.
"""
from typing import Annotated, Literal

import typer

from ..game.clean import clean_all
from ..shared.files import KINDS
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def clean(
    object: Annotated[list[str] | None, typer.Argument(show_default=False, help="an object, such as robot, one of its assets, such as robot/jump, "
                                                                                "a file in .assetcraft/drafts/, "
                                                                                "or one by its label, such as robot/jump@B")] = None,
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="with robot/jump, when two have that name, such "
                                                                              "as an animation and its sound")] = None,
    comfyui: Annotated[bool, typer.Option("--comfyui", help="the copies in ComfyUI, for every repository")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="delete it. There's no way back, since git has none of it")] = False,
    takes: Annotated[bool, typer.Option("--takes", hidden=True)] = False,  # before 0.3, an animation's clips stayed without it
):
    if yes and not object and not comfyui:
        command.wrong("--yes goes with an <object> or --comfyui.")
    command.run(clean_all, locals())


def main():
    command.start(app, "clean")
