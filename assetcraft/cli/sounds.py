"""Makes sound effects and music, and changes what kind of file a sound is."""
from typing import Annotated, Literal

import typer

from ..sound.audio import LEVEL
from ..sound.generate import encode_file, make_music, make_sfx
from . import command
from .options import Filters, Format, Level, N, Name, Out, Seed

app = command.app()


@app.command("sfx", help="Stable Audio 3 Small SFX")
def sfx(
    name: Name, text: Annotated[str | None, typer.Argument(help="what makes the sound, what it does, and how it ends", show_default=False)] = None,
    out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL, filter: Filters = None,
    duration: Annotated[float | None, typer.Option("-d", "--duration", help="seconds, from 1 to 120 (default: 2)", show_default=False)] = None,
    like: Annotated[str | None, typer.Option("--like", metavar="SOUND", help="variations of this sound effect, a file or <object>/<asset>, for one that's "
                                             "heard often: the same sound, a little different. As long as that one, and in its words without others")] = None,
):
    if not text and not like:
        command.wrong("Say what makes the sound, or which one it's a variation of, with --like.")
    if like and duration:
        command.wrong("With --like, it's as long as that sound, so leave out -d.")
    command.run(make_sfx, locals())


@app.command("music", help="ACE-Step 1.5 Turbo")
def music(
    text: Annotated[str, typer.Argument(help="style, instruments, mood", show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL, filter: Filters = None,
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
    output: Annotated[str | None, typer.Option("-o", "--output", help="default: the input with the new extension, and for one that's "
                                                                       "published, among the drafts. It never writes over a file")] = None,
):
    command.run(encode_file, locals())
