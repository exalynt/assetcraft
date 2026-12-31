"""Takes an asset, a state, a scene or a whole object out of the project for good. It only says what would go, until it's run again with --yes.

What's published of it goes, with what it's made from, its drafts, the project's copy and its entry in its object's doc. It's refused while a
state, a scene or a sequence still uses it, anything takes its colors from it, or code drew something published from it. An object goes with
all of its assets. A state or a scene has only what's written of it, so nothing else goes. Git has what was committed. To throw away only an
asset's drafts, `assetcraft clean`.
"""
from typing import Annotated, Literal

import typer

from ..project.delete import delete
from ..project.manifest import write_manifest
from ..shared.files import KINDS
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def delete_command(
    asset: Annotated[str, typer.Argument(help="such as troll/tongue, troll/roaring for a state, object:troll for all of it, or scene:bridge",
                                         show_default=False)],
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")] = None,
    yes: Annotated[bool, typer.Option("--yes", help="delete it")] = False,
):
    command.run(delete, locals())
    if yes:
        write_manifest()


def main():
    command.start(app, "delete")
