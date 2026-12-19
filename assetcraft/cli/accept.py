"""Puts a finished asset in the game, and keeps what it's made from in the repository, so it can be changed later.

  assetcraft accept                                     what's accepted, and what's made and isn't
  assetcraft accept <thing>/<what> --to <game's file>   an animation, overlay or scene, or anything else there's one version of
  assetcraft accept <file in .assets/> --to ...         that version of a picture, effect or sound
  assetcraft reopen <thing>[/<what>]                    bring it back to .assets/ as it was accepted, to change it and accept it again

What it's made from goes to .assetcraft/sources/<thing>/<kind>/<what>/, for git to keep. Large pictures it was drawn from stay on this
computer, in ~/.local/share/assetcraft/originals. accept then lists the versions that weren't picked, and deletes them with --yes.
"""
import sys
from typing import Annotated, Literal

import typer

from ..game.accept import MOST, accept_all
from ..game.made import KINDS
from ..game.reopen import reopen_all
from ..shared.sizes import SIZES
from . import command

Kind = Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")]
accept_app, reopen_app = command.app(), command.app()


@accept_app.command(help=command.text(__doc__))
def accept_command(
    what: Annotated[str | None, typer.Argument(help="<thing>/<what>, such as troll/club, or a file in .assets/. Without it, lists everything",
                                                  show_default=False)] = None,
    to: Annotated[str | None, typer.Option("--to", help="the game's file. For an overlay on several animations, with {move} in it. "
                                                           "Not needed to replace the one accepted before")] = None,
    name: Annotated[str | None, typer.Option("--as", help="another name for it, to have two versions in the game, such as growl-low")] = None,
    kind: Kind = None,
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="an effect's square frame (default: the smallest standard one it fits)")] = None,
    big: Annotated[bool, typer.Option("--big", help=f"even if what it's made from is over {MOST // 1_000_000} MB")] = False,
    yes: Annotated[bool, typer.Option("--yes", help="also delete the versions that weren't picked")] = False,
):
    if not what and (to or yes):
        command.wrong("say what's accepted.")
    command.run(accept_all, locals())


@reopen_app.command(help=command.text(__doc__))
def reopen_command(
    what: Annotated[str, typer.Argument(help="<thing>/<what>, such as troll/club, or only the thing, for all of it", show_default=False)],
    kind: Kind = None,
):
    command.run(reopen_all, locals())


def main():
    name = sys.argv[0].removeprefix("assetcraft ")
    command.start(reopen_app if name == "reopen" else accept_app, name)
