"""What the project has: its collections, objects, assets and scenes, as the docs in .assetcraft/ and the files say."""
from typing import Annotated, Literal

import typer

from ..project import change, convert, init, left, manifest, rename, show, validate
from ..project.assets import STATUSES
from ..shared.docs import TYPES
from . import command

app = command.app()
Says = typer.Argument(parser=command.parser(change.fields), metavar="FIELDS", show_default=False,
                      help="as in its frontmatter: '{name: The toad, description: It hops.}'. JSON works too")
At = Annotated[int | None, typer.Option("--at", metavar="N", show_default=False,
                                        help="a state's place among its object's, from 1. The first is how the object is when nothing else is said")]
Json = Annotated[bool, typer.Option("--json", help="for a program to read")]
All = Annotated[bool, typer.Option("--all", help="every asset, however many there are. Without it, a long list has some of each object's, and counts the rest")]


@app.command("init", help="set up .assetcraft/ in a project, with its project.md to fill in")
def init_command(
    name: Annotated[str | None, typer.Argument(help="the project's name (default: its folder's)", show_default=False)] = None,
    here: Annotated[bool, typer.Option("--here", help="in this folder, for one of several projects in a repository")] = False,
):
    command.run(init.init, locals())


@app.command("list", help="every object with its assets, whether each is published, a draft or neither, and its states. And the scenes")
def list_command(
    object: Annotated[str | None, typer.Argument(help="only this one's, such as toad (default: every object's)", show_default=False)] = None,
    find: Annotated[str | None, typer.Option("--find", metavar="WORDS", show_default=False,
                                             help="those with all of these words in their name, their description, or the words they were made with, "
                                                  "such as what a line says or a picture's prompt")] = None,
    collection: Annotated[str | None, typer.Option("--collection", metavar="ID")] = None,
    type: Annotated[Literal[(*TYPES, "scene")] | None, typer.Option("--type", help="of an asset, or scene for only the scenes")] = None,
    status: Annotated[Literal[STATUSES] | None, typer.Option("--status", help="draft has those with newer drafts than what's published too")] = None,
    json: Json = False,
    all: All = False,
):
    if find is not None and not find.strip():
        command.wrong("--find needs a word to look for")
    command.run(show.list_all, locals())


@app.command("show", help="one object, with all it has to fit from the project and its collections. Or the project, a collection, asset, state or scene")
def show_command(
    what: Annotated[str, typer.Argument(help="such as object:toad, object:toad#croak, collection:swamp, scene:pond or project. toad and toad/croak work too",
                                        show_default=False)],
    json: Json = False,
    published: Annotated[bool, typer.Option("--published", help="a state as it is with only what's published, which the project has "
                                                                "(default: with the newest drafts)")] = False,
    all: All = False,
):
    command.run(show.show, locals())


@app.command("validate", help="find what's wrong in the docs, and where the files don't agree with them. Exits 1 when something is")
def validate_command(json: Json = False):
    command.run(validate.validate, locals())


@app.command("convert", help="lay out what the assets are made from in far fewer files, once, for a project that an older assetcraft was used in")
def convert_command(
    yes: Annotated[bool, typer.Option("--yes", help="do it. Without it, it's only tried and checked, and nothing is changed")] = False,
):
    command.run(convert.convert, locals())


@app.command("left", help="what's left to do until it's a finished set, and how: of the project, or an object, a state or a scene. It changes nothing")
def left_command(
    what: Annotated[str | None, typer.Argument(help="such as toad, toad/croaking or scene:pond (default: the whole project)", show_default=False)] = None,
    json: Json = False,
):
    command.run(left.left, locals())


@app.command("new", help="start a doc, or a state in its object's, or with a type, an asset that's still to be made. Refused if anything in it is wrong")
def new_command(
    what: Annotated[str, typer.Argument(help="such as object:toad, scene:pond, collection:swamp or object:toad#croaking", show_default=False)],
    says: Annotated[dict, Says],
    at: At = None,
):
    command.run(change.new, locals())
    manifest.write_manifest()


@app.command("change", help="change what a doc, a state or an asset's entry says, and leave the rest of the file as it is. Refused if that breaks anything")
def change_command(
    what: Annotated[str, typer.Argument(help="such as object:toad, object:toad#croaking or scene:pond", show_default=False)],
    says: Annotated[dict, Says],
    at: At = None,
):
    """Only the fields that are given change, each to all of its new value: '{pieces: [{shows: object:toad#croak}]}'. One that's null is taken out."""
    command.run(change.change, locals())
    manifest.write_manifest()


@app.command("rename", help="change an ID everywhere: in the docs, and an object's in its files too")
def rename_command(
    old: Annotated[str, typer.Argument(help="such as object:toad, or object:toad#croaking for a state", show_default=False)],
    new: Annotated[str, typer.Argument(help="such as object:bog-toad", show_default=False)],
):
    command.run(rename.rename, locals())
    manifest.write_manifest()
