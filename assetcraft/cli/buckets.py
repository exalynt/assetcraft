"""The keys of the buckets that a project's files go to."""
from typing import Annotated

import typer

from ..game import login as keys
from . import command

app = command.app()
Where = Annotated[str, typer.Argument(help="the bucket's `id` in `destinations`, such as cdn", show_default=False)]


@app.command("login", help="save a bucket's keys on this computer. It asks for them, so it's for the user to run, in a terminal")
def login_command(where: Where):
    command.run(keys.login, locals())


@app.command("logout", help="forget a bucket's keys on this computer")
def logout_command(where: Where):
    command.run(keys.logout, locals())
