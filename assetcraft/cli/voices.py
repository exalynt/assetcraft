"""Makes spoken lines, and keeps the voices that say them."""
from typing import Annotated

import typer

from ..sound.audio import LEVEL
from ..sound.voices import create_profile, delete_profile, keep_profile, make_voice, show_profiles
from . import command
from .options import Format, Level, N, Name, Out, Seed

app = command.app()
voice_profile = command.app("save, list, keep and delete character voices")
app.add_typer(voice_profile, name="voice-profile")


@app.command("voice", help="speech: a described voice, a saved voice profile, or else the `voice` in the object's doc")
def voice(
    text: Annotated[list[str], typer.Argument(help="what to say; several lines make several files", show_default=False)],
    name: Name,
    voice: Annotated[str | None, typer.Option("--voice", help="description of the speaker (Qwen3-TTS VoiceDesign; varies per request)")] = None,
    profile: Annotated[str | None, typer.Option("--profile", help="saved voice profile name (Qwen3-TTS Base; the same voice every time). "
                                                "Default: the `voice` in the object's doc")] = None,
    language: Annotated[str, typer.Option("--language", help="English (default), Auto, or another Qwen3-TTS language")] = "English",
    keep_loaded: Annotated[bool, typer.Option("--keep-loaded", help="keep the voice model in memory after this run")] = False,
    out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
):
    command.run(make_voice, locals())


@voice_profile.command("create", help="save a voice from a clip made by `voice --voice`")
def profile_create(
    name: Annotated[str, typer.Argument(help="character name, e.g. 'Wizard shopkeeper'", show_default=False)],
    source: Annotated[str, typer.Option("--from", help="the picked audition clip")],
    transcript: Annotated[str | None, typer.Option("--transcript", help="exact words in the clip (default: read from prompts.jsonl)")] = None,
    consented: Annotated[bool, typer.Option("--consented", help="the clip is a real person who agreed in writing to being cloned")] = False,
):
    command.run(create_profile, locals())


@voice_profile.command("list")
def profile_list():
    show_profiles()


@voice_profile.command("keep", help="have the project keep a voice, for git. Publishing a line in one does this by itself")
def profile_keep(name: Annotated[str, typer.Argument(show_default=False)]):
    keep_profile(name)


@voice_profile.command("delete", help="from this computer, and from the project unless something there speaks in it")
def profile_delete(name: Annotated[str, typer.Argument(show_default=False)]):
    delete_profile(name)
