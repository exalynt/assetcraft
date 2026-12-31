"""What every assetcraft command is made with: a Typer app that reads the line, and the function that does the
work, given the line's values by the names it always had."""
import argparse
import re
import sys
from types import SimpleNamespace

import typer
from rich.markup import escape


def text(doc):
    """Help as it's written: [ ] never taken as Rich's markup, and the indent of a table's lines kept, which Rich takes off
    the first line of a paragraph unless the spaces don't break."""
    return doc and re.sub(r"(?m)^ +", lambda m: "\u00a0" * len(m[0]), escape(doc))


def app(help=None, epilog=None, context_settings=None, **more):
    return typer.Typer(help=text(help), epilog=text(epilog), add_completion=False, rich_markup_mode="rich", pretty_exceptions_enable=False,
                       no_args_is_help=True, context_settings={"help_option_names": ["-h", "--help"], **(context_settings or {})}, **more)


def run(fn, values, **more):
    """Call fn with the command's values as attributes, the way the work has always read them."""
    return fn(SimpleNamespace(**values, **more))


class UsageError(typer.BadParameter):
    """BadParameter is the only one of Click's usage errors that Typer offers. This one says only its message."""
    def format_message(self):
        return self.message


def wrong(message):
    """Stop, as a mistake in the command line: with its usage, and exit 2."""
    raise UsageError(message)


def parser(fn):
    """A type, such as lufs, for Typer: what it says is wrong goes in the error."""
    def parse(text):
        if not isinstance(text, str):
            return text
        try:
            return fn(text)
        except (ValueError, argparse.ArgumentTypeError) as e:
            raise typer.BadParameter(str(e)) from None
    return parse


def one_of(values):
    """For an int option with set values, such as the standard sizes."""
    def parse(text):
        if isinstance(text, int):
            return text
        if not text.lstrip("-").isdigit() or int(text) not in values:
            raise typer.BadParameter(f"{text} isn't one of {', '.join(map(str, values))}")
        return int(text)
    return parse


def numbers(count, example):
    """That many whole numbers with commas between them, such as a place."""
    def parse(text):
        if not re.fullmatch(",".join([r"-?\d+"] * count), text):
            raise argparse.ArgumentTypeError(f"{text} isn't {count} whole numbers, such as {example}")
        return [int(v) for v in text.split(",")]
    return parse


def several(args, options):
    """Lets an option take several values after it, as `--paint a.png b.png` always has: each is given its own option."""
    out, taking = [], None
    for arg in args:
        if arg == "--":
            taking = None
        elif arg.startswith("-") and not arg.lstrip("-").replace(".", "").replace(",", "").isdigit():
            taking = arg if arg in options else None
            out.append(arg)
            continue
        elif taking and out[-1] != taking:
            out.append(taking)
        out.append(arg)
    return out


def start(application, name, options=()):
    """Run a module's app as `assetcraft <name>`, on the rest of the command line."""
    args = several(sys.argv[1:], set(options))
    return application(args=args, prog_name=f"assetcraft {name}".strip())
