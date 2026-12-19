"""Put sprites, animations, effects and loose parts on one timeline, and make one animation and its sheet of them.

A scene is a YAML file that says what's in it, from back to front, and when. The assetcraft-pixel-animation skill has an example.
It knows nothing about what the scene is for. Pixels are never scaled, and what's thrown turns only by quarters, so they stay whole.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..animation.scene import make_all
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def scene(
    scene: Annotated[list[Path], typer.Argument(help="the scene's YAML file. The pictures it names are found from its folder. "
                                              "Or an accepted one's name, such as robot/smash, which puts its file back to change", show_default=False)],
    out: Annotated[Path | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/assets/<object>)")] = None,
):
    command.run(make_all, locals())


def main():
    command.start(app, "scene")
