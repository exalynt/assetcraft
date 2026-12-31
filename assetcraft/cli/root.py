"""Pictures, sounds, voices and music from your ComfyUI (see docs/comfyui.md).

What's made goes to <repo>/.assetcraft/drafts/<object>/ for --name <object>/<asset>,
with every request logged to prompts.jsonl beside them.
"""
from . import OWN, buckets, comfyui, command, pictures, project, sounds, voices

app = command.app(__doc__)
# These have their own files, which main goes to before this app sees the line. They're here to be in the help.
for name, what in {**OWN, "install": "copy the skills to your agents; also update, remove, check, agents and version"}.items():
    app.command(name, help=what, rich_help_panel="More, each with its own --help", add_help_option=False)(lambda: None)
for part in (project, comfyui, buckets, pictures, sounds, voices):
    app.add_typer(part.app)


def main():
    command.start(app, "")
