"""Gets the published files that aren't on this computer from where they went: the project's own copies, or a bucket in `destinations`.

  assetcraft pull                       all that's missing
  assetcraft pull troll                 an object's. Also one asset, troll/club, or collection:swamp
  assetcraft pull --check               see that every published file can be had back from each bucket. It gets them all, and writes nothing

It's for a project whose .gitignore leaves .assetcraft/published/ out. Each file is checked to be the same as what was published, and one that's here
is never touched. It needs the keys of the bucket, or its `url`. See `assetcraft export --help`.
"""
from typing import Annotated

import typer

from ..game.pull import pull
from . import command

app = command.app()


# With nothing after it, it gets everything, so that isn't a call for help.
@app.command(help=command.text(__doc__), no_args_is_help=False)
def pull_command(
    what: Annotated[list[str] | None, typer.Argument(help="<object>/<asset>, an <object>, or collection:<id>. Without it, everything that's published",
                                                     show_default=False)] = None,
    check: Annotated[bool, typer.Option("--check", help="only see that all of it can be had back")] = False,
):
    command.run(pull, locals())


def main():
    command.start(app, "pull")
