"""Copies what's published to where the project loads it.

  assetcraft export                                        all of it
  assetcraft export troll/club                             one asset. Also an object, troll, or collection:swamp
  assetcraft export troll/club --to art/troll-club.webp    one asset, to a place of its own, which is remembered

Where that is, `export` in .assetcraft/project.md says for everything, such as public/assets/{object}/{asset}, from the project's folder. A
collection or an object can have another in its own doc. It can be anywhere in the repository. `assetcraft publish` does this by itself, so
it's for when that place has changed, or for what was published before there was one.

It never writes over a file that was changed there, unless git has it, or one asset is exported with --replace. What's still where it went before is
only listed, until it's run with --yes.

`destinations` in project.md can have more places: other folders, and buckets of the user's own at any S3-compatible provider. Each asset goes to all of
them, and what's wrong with one keeps nothing from the others. Run it again to go on. The user saves a bucket's keys with
`assetcraft login <id>`, or has them in the environment: ASSETCRAFT_CDN_ACCESS_KEY_ID and ASSETCRAFT_CDN_SECRET_ACCESS_KEY for `cdn`.
Nothing in a bucket is ever written over or deleted.
"""
from typing import Annotated, Literal

import typer

from ..game.export import export
from ..project.manifest import write_manifest
from ..shared.files import KINDS
from . import command

app = command.app()


# With nothing after it, it exports everything, so that isn't a call for help.
@app.command(help=command.text(__doc__), no_args_is_help=False)
def export_command(
    what: Annotated[list[str] | None, typer.Argument(help="<object>/<asset>, an <object>, or collection:<id>. Without it, everything that's published",
                                                     show_default=False)] = None,
    to: Annotated[str | None, typer.Option("--to", help="the file the project loads, for one asset. For an overlay on several animations, "
                                                        "with {move} in it")] = None,
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")] = None,
    yes: Annotated[bool, typer.Option("--yes", help="delete the copies that are still where they went before")] = False,
    again: Annotated[bool, typer.Option("--again", help="also ask each bucket for what was put there before, and send what it has lost. It reads "
                                                    "them all, to see that they're the same")] = False,
    replace: Annotated[bool, typer.Option("--replace", help="for one asset, also over a copy that was changed by hand, and there's no way back to that. "
                                                             "Only once the user has said yes to it")] = False,
):
    try:
        command.run(export, locals())
    finally:  # one destination can have it when another doesn't
        write_manifest(asked=True)


def main():
    command.start(app, "export")
