"""An object speaks in one saved voice, and the project keeps it, so that its next line sounds like its last."""
import json
import shutil

import pytest
from stand_ins import Speaker

WIZARD = """---
assetcraft: object
id: wizard
name: The wizard
description: He keeps the shop.  # and the cat
sound: Dry and slow.
{more}---
"""
KEPT = ["wizard-voice.json", "wizard-voice.mp3"]


@pytest.fixture
def speaker():
    with Speaker() as server:
        yield server


@pytest.fixture
def shop(game, speaker):
    """A wizard with a voice that's saved, and nothing published."""
    game.env["COMFYUI_URL"] = f"http://{speaker.address}"
    game.write(".assetcraft/objects/wizard.md", WIZARD.format(more=""))
    game.run('voice "Welcome, traveller." --voice "an old man" --name wizard/audition')
    game.said = game.run('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/audition-s1.mp3')
    return game


def speak(game, line="hello", more=""):
    return game.run(f'voice "Hello." --name wizard/{line} {more}')


def names(game, voice):
    game.write(".assetcraft/objects/wizard.md", WIZARD.format(more=f"voice: {voice}\n"))


def test_saving_one_says_how_to_have_the_object_speak_in_it(shop):
    line = shop.said.partition("from now on: assetcraft ")[2].strip()
    shop.run(line)
    assert "voice: Wizard voice\n" in shop.read(".assetcraft/objects/wizard.md")


def test_a_line_is_in_the_voice_that_its_object_has(shop, speaker):
    assert "Give --voice" in shop.refuses('voice "Hello." --name wizard/hello')
    names(shop, "Wizard voice")
    assert "'Wizard voice'" in speak(shop)
    assert speaker.asked[-1]["tts"]["inputs"]["ref_text"] == "Welcome, traveller."


def test_a_line_in_another_voice_is_told(shop):
    names(shop, "Somebody else")
    assert "speaks in 'Somebody else'" in speak(shop, more="--profile wizard-voice")


def test_publishing_a_line_keeps_its_voice_and_says_whose_it_is(shop):
    speak(shop, more="--profile wizard-voice")
    assert not shop.files("voices")
    shop.run("publish wizard/hello")
    assert shop.files("voices") == KEPT
    assert set(json.loads(shop.read(".assetcraft/voices/wizard-voice.json"))) == {"name", "transcript", "audio_file", "description", "consented", "created"}
    doc = shop.read(".assetcraft/objects/wizard.md")
    assert "sound: Dry and slow.\nvoice: Wizard voice\nassets:" in doc and "shop.  # and the cat" in doc
    assert "voice:  Wizard voice  (object:wizard), kept in the project" in shop.run("show wizard")


def test_another_computer_makes_the_next_line_in_the_same_voice(shop, speaker, tmp_path):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    shop.commit()
    there = shop.elsewhere(tmp_path / "there")
    there.env["COMFYUI_URL"] = shop.env["COMFYUI_URL"]
    speak(there, "bye")
    assert speaker.asked[-1]["ref"] == speaker.asked[-2]["ref"], "the same clip was sent"
    assert "in the project" in there.run("show wizard") and "`voice`" not in there.run("validate")


def test_a_published_voice_outlives_the_one_on_this_computer(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    assert "the project still has it, since it's the voice of object:wizard" in shop.run("voice-profile delete wizard-voice")
    assert shop.files("voices") == KEPT and not list((shop.data / "voices").iterdir())
    shop.run('voice "Hm." --voice "a young man" --name wizard/other')
    assert "exists already" in shop.refuses('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/other-s1.mp3')
    speak(shop, "bye")


def test_one_that_was_replaced_since_is_not_kept_for_an_old_line(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("voice-profile delete wizard-voice")
    shop.run('voice "Hm." --voice "a young man" --name wizard/other')
    shop.run('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/other-s1.mp3')
    assert "made with another voice" in shop.run("publish wizard/hello") and not shop.files("voices")


def test_a_real_persons_voice_is_only_shared_when_that_is_asked_for(shop):
    shutil.copy(shop.draft_folder("wizard") / "audition-s1.mp3", shop.root / "me.mp3")
    shop.run('voice-profile create "Me" --from me.mp3 --transcript "Welcome." --consented')
    speak(shop, more="--profile me")
    assert "a real person's" in shop.run("publish wizard/hello") and not shop.files("voices")
    shop.run("voice-profile keep me")
    assert shop.files("voices") == ["me.json", "me.mp3"]


def test_validate_says_what_an_older_project_lacks(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    shutil.rmtree(shop.root / ".assetcraft" / "voices")
    shop.replace(".assetcraft/objects/wizard.md", "^voice: .*\n", "")
    said = shop.run("validate")
    assert "it has no `voice` that says so" in said and "assetcraft voice-profile keep wizard-voice" in said
    shop.run("voice-profile keep wizard-voice")
    names(shop, "[Wizard voice]")
    assert "`voice` is the name of the saved voice" in shop.refuses("validate")


def test_one_that_nothing_speaks_in_can_go(shop):
    shop.run("voice-profile keep wizard-voice")
    assert "nothing speaks in this voice" in shop.run("validate")
    shop.run("voice-profile delete wizard-voice")
    assert not shop.files("voices")
