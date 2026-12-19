"""Whether everything's there, and the GPU back."""
from ..install.status import status as show_status
from ..shared import comfyui
from . import command

app = command.app()


@app.command("status", help="are the skills current, is ComfyUI up, GPU memory, are the models there")
def status():
    show_status()


@app.command("unload", help="free the GPU now")
def unload():
    comfyui.unload()
