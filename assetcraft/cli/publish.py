"""Settles on a version of an asset, and clears its other versions away.

  assetcraft publish <object>/<asset>                      an animation, overlay or sequence, or anything else there's one version of
  assetcraft publish <file in .assetcraft/drafts/>         that version of a picture, effect or sound
  assetcraft publish "<object>/<asset>@<label>"            the same, by what it's called, such as "troll/roar@low growl"
  assetcraft publish .. --to art/troll-club.webp           and it's copied there, now and each time it's published
  assetcraft publish <object> --ready                      what it has one draft of, with what its states use. Also a state's, <object>/<state>
  assetcraft publish scene:<id> --ready                    what there's one draft of in that scene, whichever objects it belongs to
  assetcraft publish                                       what there is, as `assetcraft list` says it

The finished file goes in .assetcraft/published/<object>/, and what it's made from in .assetcraft/sources/<object>/, for git to keep: with
that it can be changed whenever you like. It's copied to where the project loads it too, if --to or an `export` in the docs says where that
is. See `assetcraft export --help`.

Its other versions are deleted at once, with its clips, so there's no way back to them. It commits and pushes nothing: do that to share it.
Large pictures it was drawn from stay on this computer, in ~/.local/share/assetcraft/originals.
"""
from typing import Annotated, Literal

import typer

from ..game.publish import MOST, publish
from ..project.manifest import write_manifest
from ..project.ready import publish_ready
from ..project.show import list_all
from ..shared.files import KINDS, repo
from ..shared.sizes import SIZES
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def publish_command(
    what: Annotated[str | None, typer.Argument(help="<object>/<asset>, such as troll/club, one of the files in .assetcraft/drafts/, "
                                                    "or one by its label, such as troll/club@B. "
                                                    "With --ready, an object, a state or a scene. Without it, lists everything", show_default=False)] = None,
    to: Annotated[str | None, typer.Option("--to", help="the file the project loads, if it isn't where `export` in the docs says. For an overlay on "
                                                        "several animations, with {move} in it. It's remembered")] = None,
    no_export: Annotated[bool, typer.Option("--no-export", help="leave the project's copy as it is")] = False,
    name: Annotated[str | None, typer.Option("--as", help="another name for it, to have two versions in the project, such as growl-low. "
                                                          "The other versions stay then, to choose the next from")] = None,
    kind: Annotated[Literal[KINDS] | None, typer.Option("--kind", help="when two have the same name, such as an animation and its sound")] = None,
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                             help="an effect's square frame (default: the smallest standard one it fits)")] = None,
    big: Annotated[bool, typer.Option("--big", help=f"even if what it's made from is over {MOST // 1_000_000} MB")] = False,
    ready: Annotated[bool, typer.Option("--ready", help="everything of an object, a state or a scene that there's one draft of. "
                                                         "It leaves what has several, to pick from")] = False,
    yes: Annotated[bool, typer.Option("--yes", hidden=True)] = False,  # before 0.3, deleting the other versions needed it
):
    if ready:
        if not what:
            command.wrong("--ready goes with an <object>, one of its states, or scene:<id>.")
        if to or name or kind or size:
            command.wrong("--ready publishes several, so it doesn't go with --to, --as, --kind or --size.")
        try:
            return command.run(publish_ready, locals())
        finally:  # some can be published when others can't
            write_manifest()
    if not what:
        if to or no_export:
            command.wrong("say what's published.")
        return command.run(list_all, {}, collection=None, type=None, status=None, json=False)
    if to and no_export:
        command.wrong("--to says where it's copied to, and --no-export that it isn't.")
    command.run(lambda a: publish(repo(), a), locals())
    write_manifest()


def main():
    command.start(app, "publish")
