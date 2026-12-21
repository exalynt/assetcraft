"""What the project has: its collections, objects, assets and scenes, as the docs in .assetcraft/ and the files say."""
from typing import Annotated, Literal

import typer

from ..project import init, rename, show, validate
from ..project.assets import STATUSES
from ..shared.docs import TYPES
from . import command

app = command.app()
Json = Annotated[bool, typer.Option("--json", help="for a program to read")]


@app.command("init", help="set up .assetcraft/ in a project, with its project.md to fill in")
def init_command(
    name: Annotated[str | None, typer.Argument(help="the project's name (default: its folder's)", show_default=False)] = None,
    here: Annotated[bool, typer.Option("--here", help="in this folder, for one of several projects in a repository")] = False,
):
    command.run(init.init, locals())


@app.command("list", help="every object with its assets, whether each is published, a draft or neither, and its states. And the scenes")
def list_command(
    collection: Annotated[str | None, typer.Option("--collection", metavar="ID")] = None,
    type: Annotated[Literal[(*TYPES, "scene")] | None, typer.Option("--type", help="of an asset, or scene for only the scenes")] = None,
    status: Annotated[Literal[STATUSES] | None, typer.Option("--status", help="draft has those with newer drafts than what's published too")] = None,
    json: Json = False,
):
    command.run(show.list_all, locals())


@app.command("show", help="one object, with all it has to fit from the project and its collections. Or the project, a collection, asset, state or scene")
def show_command(
    what: Annotated[str, typer.Argument(help="such as object:toad, object:toad#croak, collection:swamp, scene:pond or project. toad and toad/croak work too",
                                        show_default=False)],
    json: Json = False,
    published: Annotated[bool, typer.Option("--published", help="a state as it is with only what's published, which the project has "
                                                                "(default: with the newest drafts)")] = False,
):
    command.run(show.show, locals())


@app.command("validate", help="find what's wrong in the docs, and where the files don't agree with them. Exits 1 when something is")
def validate_command(json: Json = False):
    command.run(validate.validate, locals())


@app.command("rename", help="change an ID everywhere: in the docs, and an object's in its files too")
def rename_command(
    old: Annotated[str, typer.Argument(help="such as object:toad", show_default=False)],
    new: Annotated[str, typer.Argument(help="such as object:bog-toad", show_default=False)],
):
    command.run(rename.rename, locals())
