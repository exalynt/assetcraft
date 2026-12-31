"""Run the project's own code that draws its art, and keep that code with what it makes. No GPU.

  assetcraft draw robot/spin.py                 .assetcraft/drafts/robot/spin.py: what it makes are the robot's drafts
  assetcraft draw robot/spin.py fast            with `draw.args` ["fast"]
  assetcraft draw robot/fly                    the code that drew a published one, back among the drafts, to read and to run

The code is Python that imports `from assetcraft import draw`, and it runs in the object's drafts folder, with numpy, scipy and PIL. It reads
pictures beside it with draw.draft and published ones with draw.picture, and what it makes goes through draw.sprite, draw.animation, draw.effect
and draw.layer, which write each one once the code is done, with the frames cut and timed for your code, as below. Each is a draft then, to
look at and publish like the rest, and a copy of the code, with the files beside it that it imports, is kept with it, so
it can be drawn again from what git has. What it draws as it's published already isn't a draft again.

Look for an assetcraft command that does it before writing code: parts, sequence, overlay, damage, recolor and ui draw in code too.
"""
from typing import Annotated

import typer

from .. import draw as library
from ..game.drawn import run
from . import command

app = command.app(context_settings={"ignore_unknown_options": True})
LIBRARY = library.__doc__.split("\n\n", 1)[1]  # all that it has, but the first paragraph, which the help says already


@app.command(help=command.text(__doc__), epilog=command.text(LIBRARY))
def draw(
    code: Annotated[str, typer.Argument(help="<object>/<name>.py among the drafts, or its path. Or the name of something it drew, such as robot/fly",
                                        show_default=False)],
    args: Annotated[list[str] | None, typer.Argument(help="for the code, as `draw.args` (default: what it was run with before)",
                                                     show_default=False)] = None,
):
    command.run(run, locals())


def main():
    command.start(app, "draw")
