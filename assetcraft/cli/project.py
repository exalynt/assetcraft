"""What the project has: its collections, groups, objects, assets and scenes, as the docs in .assetcraft/ and the files say."""
from typing import Annotated, Literal

import typer

from ..project import init, rename, show, validate
from ..project.assets import STATUSES
from ..shared.docs import TYPES
from . import command

app = command.app()
Json = Annotated[bool, typer.Option("--json", help="for a program to read")]


@app.command("init", help="set up .assetcraft/ in a project, with its collection to fill in, and move what an older assetcraft left")
def init_command(
    name: Annotated[str | None, typer.Argument(help="the collection's name (default: the repository's)", show_default=False)] = None,
):
    command.run(init.init, locals())


@app.command("list", help="every object with its assets, whether each is published, a draft or neither, and its states. And the scenes")
def list_command(
    collection: Annotated[str | None, typer.Option("--collection", metavar="ID")] = None,
    group: Annotated[str | None, typer.Option("--group", metavar="ID")] = None,
    type: Annotated[Literal[(*TYPES, "scene")] | None, typer.Option("--type", help="of an asset, or scene for only the scenes")] = None,
    status: Annotated[Literal[STATUSES] | None, typer.Option("--status", help="draft has those with newer drafts than what's published too")] = None,
    json: Json = False,
):
    command.run(show.list_all, locals())


@app.command("show", help="one object, with everything from its collection and groups that it has to fit. Or a collection, group, asset, state or scene")
def show_command(
    what: Annotated[str, typer.Argument(help="such as object:toad, object:toad#croak, group:swamp, scene:pond or collection:bog. toad and toad/croak work too",
                                        show_default=False)],
    json: Json = False,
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
