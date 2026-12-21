"""How loud the project's sounds are beside each other: the sound balance, which goes for each sound wherever it's played.

  assetcraft balance                                  every sound with its volume in it. It changes nothing
  assetcraft balance toad/croak=0.5 swamp/music=0.3   change these, and leave the rest

A volume is from 0 to 1, and 1 is as the sound was made. All of them are made equally loud, so this is where footsteps get to be quieter
than a hit, and the music quieter than both. What a state or a scene says of a sound itself comes on top: at 0.5 in a state, a sound
that's at 0.6 here plays at 0.3. It's written in each object's doc, and the files stay as they are. The manifest has it for the project's code.
"""
from typing import Annotated

import typer

from ..project import manifest
from ..project.balance import balance as work
from ..project.balance import volume_said
from . import command

app = command.app()


@app.command(help=command.text(__doc__), no_args_is_help=False)
def balance(
    sounds: Annotated[list[str] | None, typer.Argument(parser=command.parser(volume_said), metavar="[SOUND=VOLUME]...",
                                                       help="such as toad/croak=0.5 (default: say what they all are)", show_default=False)] = None,
):
    command.run(work, locals())
    if sounds:
        manifest.write_manifest()


def main():
    command.start(app, "balance")
