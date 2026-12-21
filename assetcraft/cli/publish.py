"""Puts a finished asset in the project, and clears its other versions away.

  assetcraft publish <object>/<asset> --to <project file>  an animation, overlay or sequence, or anything else there's one version of
  assetcraft publish <file in .assetcraft/assets/> --to .. that version of a picture, effect or sound
  assetcraft publish                                       what there is, as `assetcraft list` says it

Its other versions are deleted at once, with its clips, so there's no way back to them. What it's made from stays, in
.assetcraft/assets/<object>/<kind>/<asset>/, for git to keep: with that it can be changed whenever you like, and the project has
this one until you publish another. It commits and pushes nothing: do that to share it. Large pictures it was drawn from stay on this
computer, in ~/.local/share/assetcraft/originals.
"""
from typing import Annotated, Literal

import typer

from ..game.publish import MOST, publish
from ..project.show import list_all
from ..shared.files import KINDS, repo
from ..shared.sizes import SIZES
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def publish_command(
    what: Annotated[str | None, typer.Argument(help="<object>/<asset>, such as troll/club, or one of the files in .assetcraft/assets/. "
                                                    "Without it, lists everything", show_default=False)] = None,
    to: Annotated[str | None, typer.Option("--to", help="the project's file. For an overlay on several animations, with {move} in it. "
                                                           "Not needed to replace the one published before")] = None,
    name: Annotated[str | None, typer.Option("--as", help="another name for it, to have two versions in the project, such as growl-low. "
                                                             "The other versions stay then, to choose the next from")] = None,
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")] = None,
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="an effect's square frame (default: the smallest standard one it fits)")] = None,
    big: Annotated[bool, typer.Option("--big", help=f"even if what it's made from is over {MOST // 1_000_000} MB")] = False,
    yes: Annotated[bool, typer.Option("--yes", hidden=True)] = False,  # before 0.3, deleting the other versions needed it
):
    if not what:
        if to:
            command.wrong("say what's published.")
        return command.run(list_all, {}, collection=None, group=None, type=None, status=None, json=False)
    command.run(lambda a: publish(repo(), a), locals())


def main():
    command.start(app, "publish")
