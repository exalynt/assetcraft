"""Animate a character from one picture: cut it into parts, put them on joints, and play ready-made movements.

A rig is a YAML file that says where the joints and parts are, in pixels of the finished sprite. The assetcraft-pixel-animation skill has an example.
Colors are never mixed: every pixel of a frame is a color the picture has, so nothing blurs as a part turns.
"""
from pathlib import Path
from typing import Annotated, Literal

import typer

from ..pictures.parts import run
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def parts(
    cmd: Annotated[Literal["rig", "make", "cut"], typer.Argument(
        help="rig: show how it's cut. make: the sheets, previews and checks. cut: each part as a picture, and the rest without them", show_default=False)],
    rig: Annotated[Path, typer.Argument(help="the rig's YAML file. `cut` needs no joints in it", show_default=False)],
    only: Annotated[list[str] | None, typer.Option("--only", metavar="PART", help="cut: take only these off")] = None,
    out: Annotated[Path | None, typer.Option("-o", "--out", help="output folder (default: the rig's)")] = None,
    replace: Annotated[bool, typer.Option("--replace",
                                               help="cut: also over pictures that aren't from here, or were changed since, and git doesn't have")] = False,
    scale: Annotated[int, typer.Option("--scale", help="of the previews")] = 5,
):
    command.run(run, locals())


def main():
    command.start(app, "parts", ["--only"])
