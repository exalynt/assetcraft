"""Makes sound effects and music, and changes what kind of file a sound is."""
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from ..sound.generate import encode_file, make_music, make_sfx
from . import command
from .options import Format, Level, N, Name, Out, Seed

app = command.app()


@app.command("sfx", help="Stable Audio 3 Small SFX")
def sfx(
    text: Annotated[str, typer.Argument(show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
    duration: Annotated[float, typer.Option("-d", "--duration", help="seconds, from 1 to 120")] = 2.0,
):
    command.run(make_sfx, locals())


@app.command("music", help="ACE-Step 1.5 Turbo")
def music(
    text: Annotated[str, typer.Argument(help="style, instruments, mood", show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
    duration: Annotated[float, typer.Option("-d", "--duration", help="seconds")] = 30.0,
    lyrics: Annotated[str | None, typer.Option("--lyrics", help="lyrics text or a file of them; without, it's instrumental")] = None,
    bpm: Annotated[int, typer.Option("--bpm")] = 110,
    key: Annotated[str, typer.Option("--key", help='e.g. "A minor"')] = "C major",
):
    command.run(make_music, locals())


@app.command("encode", help="re-encode audio, e.g. a WAV or FLAC to MP3")
def encode(
    input: Annotated[str, typer.Argument(show_default=False)],
    format: Annotated[Literal["mp3", "opus", "flac"], typer.Option("--format")] = "mp3",
    output: Annotated[str | None, typer.Option("-o", "--output", help="default: the input with the new extension")] = None,
):
    command.run(encode_file, locals())
