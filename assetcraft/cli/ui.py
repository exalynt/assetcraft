"""Buttons, panels and shines from one finished drawing, all in code, so every state is the same button.

  assetcraft ui button button.png --name menu/button      a sheet of normal, hover, pressed and disabled, which stretches to any size
  assetcraft ui panel panel.png --name menu/panel         a panel, a frame or a bar, which stretches to any size
  assetcraft ui shine logo.png --name menu/logo-shine     light runs over it, as a sheet and an animation

What stretches has corners that never change, and one column and one row between them that repeat, so no pixel is ever scaled. Each game engine
calls it nine-slice.
"""
import argparse
import re
from pathlib import Path
from typing import Annotated

import typer

from ..pictures import ui
from . import command


def four(text):
    if not re.fullmatch(r"\d+,\d+,\d+,\d+", text):
        raise argparse.ArgumentTypeError("left,right,top,bottom, such as 6,6,5,8")
    return tuple(map(int, text.split(",")))


def two(text):
    if not re.fullmatch(r"\d+x\d+", text):
        raise argparse.ArgumentTypeError("such as 160x32")
    return tuple(map(int, text.split("x")))


app = command.app(__doc__)
Input = Annotated[Path, typer.Argument(help="a finished drawing, from pixelate", show_default=False)]
Name = Annotated[str, typer.Option("--name", help="<object>/<asset>, such as menu/button")]
Out = Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/assets/<object>)")]
Corners = Annotated[str | None, typer.Option("--corners", parser=command.parser(four), metavar="L,R,T,B",
                                                help="how many pixels of each side never stretch (default: it finds them)")]


@app.command("button", help="its four states, on one sheet")
def button(
    input: Input, name: Name, out: Out = None, corners: Corners = None,
    whole: Annotated[bool, typer.Option("--whole", help="keep its size and shape, for a round or an icon button")] = False,
    press: Annotated[int | None, typer.Option("--press", help="how many pixels it goes down when pressed")] = None,
):
    command.run(ui.button, locals(), cmd="button")


@app.command("panel", help="a panel, a frame or a bar that stretches")
def panel(input: Input, name: Name, out: Out = None, corners: Corners = None):
    command.run(ui.panel, locals(), cmd="panel")


@app.command("shine", help="light that runs over a button, a logo or an icon")
def shine(
    input: Input, name: Name, out: Out = None, corners: Corners = None,
    size: Annotated[str | None, typer.Option("--size", parser=command.parser(two), metavar="WxH", help="stretch it to this first")] = None,
    frames: Annotated[int, typer.Option("--frames")] = 10,
    band: Annotated[int | None, typer.Option("--band", help="how wide the light is, in pixels")] = None,
    rest: Annotated[int, typer.Option("--rest", help="ms before it comes again")] = 1500,
):
    command.run(ui.shine, locals(), cmd="shine")


def main():
    command.start(app, "ui")
