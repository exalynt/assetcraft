"""Where ComfyUI is, whether everything's there, and the GPU back."""
from typing import Annotated

import typer

from ..install.status import status as show_status
from ..shared import comfyui
from . import command

app = command.app()


@app.command("status", help="are the skills current, is ComfyUI up, GPU memory, are the models there")
def status():
    show_status()


@app.command("connect", help="say where ComfyUI is, when it isn't on this computer")
def connect(
    address: Annotated[str | None, typer.Argument(help="such as http://192.168.1.50:8188. It's saved once ComfyUI answers there. "
                                                       "Without one, this says where it's looked for", show_default=False,
                                                  parser=command.parser(comfyui.as_url), metavar="ADDRESS")] = None,
    here: Annotated[bool, typer.Option("--here", help=f"back to this computer, at {comfyui.HERE}")] = False,
):
    if address and here:
        command.wrong("Give an address or --here.")
    command.run(comfyui.connect, locals())


@app.command("unload", help="free the GPU now")
def unload():
    comfyui.unload()
