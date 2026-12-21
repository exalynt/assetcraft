"""Damage a finished sprite in stages, all in code. No GPU.

  assetcraft damage crate.png --name crate/damaged                               a sheet of 9 stages, from whole to nearly gone
  assetcraft damage crate.png --name crate/damaged --cracks "#ffffff,#2f7fd0"    with cracks from each hole too, in these colors
  assetcraft damage pear.png --name pear/damaged --marks                         dark marks, and no holes

Each stage is the whole sprite, a little worse: soot, then holes that open one by one and grow, and pieces gone from its edge. It says where each
hole is, for your code to put something there, such as smoke. Another --seed puts them elsewhere.

It's for a sprite that stands still, or that your code moves as a whole. For a character with animations, `assetcraft overlay --paint` puts damage
that you draw on all of them.
"""
import argparse
from pathlib import Path
from typing import Annotated

import typer

from ..pictures import damage
from ..shared.docs import HEX
from . import command


def two_colors(text):
    colors = tuple(c.strip() for c in text.split(","))
    if len(colors) != 2 or not all(HEX.fullmatch(c) for c in colors):
        raise argparse.ArgumentTypeError(f"{text} isn't two colors, such as {','.join(damage.GLOW)}")
    return colors


app = command.app()


@app.command(help=command.text(__doc__))
def make(
    sprite: Annotated[Path, typer.Argument(help="a finished sprite on transparency, from pixelate", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<object>/<asset>, such as crate/damaged")],
    glow: Annotated[str, typer.Option("--glow", parser=command.parser(two_colors), metavar="HEX,HEX", help="around each hole, the brighter first"
                                      )] = ",".join(damage.GLOW),
    cracks: Annotated[str | None, typer.Option("--cracks", parser=command.parser(two_colors), metavar="HEX,HEX",
                                               help="cracks from each hole, and their colors, from the hole outward (default: none)")] = None,
    marks: Annotated[bool, typer.Option("--marks", help="dark marks instead of holes, and it keeps its shape")] = False,
    seed: Annotated[int, typer.Option("--seed", min=0, help="where the damage is")] = 1,
    out: Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/drafts/<object>)")] = None,
):
    command.run(damage.make, locals())


def main():
    command.start(app, "damage")
